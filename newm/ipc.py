"""
Local socket used by desktop shells (see shell/) to follow and control newm.

One JSON object per line, in both directions. The path is exported as NEWM_SOCKET to
everything newm starts. Without a connected client this is only a thread blocked in select.

newm -> client
    {"type": "state", ..}                         see Layout.describe
    {"type": "auth", "id": .., "kind": "auth_request_cred" | "auth_request_user", ..}
    {"type": "auth_done"}                       the pending request is not valid any more
    {"type": "event", "name": .., "arg": ..}    see Ipc.emit
    {"type": "result", "cmd": .., "msg": ..}

client -> newm
    {"cmd": <see Layout.command>, "arg": ..}
    {"auth": <id>, "reply": {"cred": ..} | {"user": ..}}
"""
from __future__ import annotations
from typing import Any, Optional, TYPE_CHECKING

import json
import logging
import os
import selectors
import socket
from threading import Lock, Thread

if TYPE_CHECKING:
    from .dbus import AuthRequest
    from .layout import Layout

logger = logging.getLogger(__name__)

# State is compared, and sent if it changed, this often - as long as somebody is listening
INTERVAL = .1
MAX_LINE = 1 << 16
MAX_PENDING = 1 << 20


class _Client:
    def __init__(self, sock: socket.socket) -> None:
        self.sock = sock
        self.received = b""
        self.pending = b""
        self.last_state: Optional[str] = None


class Ipc(Thread):
    def __init__(self, layout: Layout) -> None:
        super().__init__(daemon=True)
        self.layout = layout

        self._selector = selectors.DefaultSelector()
        self._clients: list[_Client] = []
        self._server: Optional[socket.socket] = None
        self._path = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "newm-%d.sock" % os.getpid())

        # Written by other threads
        self._lock = Lock()
        self._queue: list[dict[str, Any]] = []
        self._auth: Optional[AuthRequest] = None
        self._auth_id = 0

        self._wake_r, self._wake_w = os.pipe()
        os.set_blocking(self._wake_w, False)
        self._running = True

    def setup(self) -> None:
        """
        Never fatal, newm is perfectly usable without
        """
        try:
            if os.path.exists(self._path):
                os.unlink(self._path)
            server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            umask = os.umask(0o177)
            try:
                server.bind(self._path)
            finally:
                os.umask(umask)
            server.listen(8)
            server.setblocking(False)
            self._server = server
            os.environ["NEWM_SOCKET"] = self._path
        except Exception:
            logger.exception("Could not open %s", self._path)
            return

        self._selector.register(self._server, selectors.EVENT_READ)
        self._selector.register(self._wake_r, selectors.EVENT_READ)
        self.start()

    def stop(self) -> None:
        self._running = False
        self._wake()
        if self._server is not None:
            try:
                os.unlink(self._path)
            except OSError:
                pass

    """
    To be called from any thread
    """

    def _wake(self) -> None:
        try:
            os.write(self._wake_w, b".")
        except OSError:
            pass

    def emit(self, name: str, arg: Any = None) -> bool:
        """
        Returns False if nobody is there to react
        """
        with self._lock:
            if len(self._clients) == 0:
                return False
            self._queue += [{"type": "event", "name": name, "arg": arg}]
        self._wake()
        return True

    def publish_auth_request(self, req: AuthRequest) -> None:
        with self._lock:
            self._auth = req
            self._auth_id += 1
            self._queue += [self._auth_message()]
        self._wake()

    def auth_done(self) -> None:
        with self._lock:
            self._auth = None
            self._queue += [{"type": "auth_done"}]
        self._wake()

    """
    Thread
    """

    def _auth_message(self) -> dict[str, Any]:
        if self._auth is None or self._auth.replied:
            return {"type": "auth_done"}
        return {"type": "auth", "id": self._auth_id, **self._auth.data}

    def run(self) -> None:
        while self._running:
            try:
                for key, events in self._selector.select(INTERVAL if len(self._clients) > 0 else None):
                    if key.fileobj == self._wake_r:
                        os.read(self._wake_r, 4096)
                    elif key.fileobj == self._server:
                        self._accept()
                    else:
                        if events & selectors.EVENT_WRITE:
                            self._flush(key.data)
                        if events & selectors.EVENT_READ:
                            self._read(key.data)

                with self._lock:
                    queue, self._queue = self._queue, []
                for msg in queue:
                    for c in list(self._clients):
                        self._send(c, msg)

                if len(self._clients) > 0:
                    self._send_state()
            except Exception:
                logger.exception("Unexpected during Ipc")

    def _accept(self) -> None:
        if self._server is None:
            return
        sock, _ = self._server.accept()
        sock.setblocking(False)
        client = _Client(sock)
        self._selector.register(sock, selectors.EVENT_READ, client)
        with self._lock:
            self._clients = self._clients + [client]
            auth = self._auth_message()
        logger.debug("Ipc: Client connected")
        self._send(client, auth)

    def _drop(self, client: _Client) -> None:
        if client not in self._clients:
            return
        logger.debug("Ipc: Client disconnected")
        with self._lock:
            self._clients = [c for c in self._clients if c is not client]
        self._selector.unregister(client.sock)
        client.sock.close()

    def _send(self, client: _Client, msg: dict[str, Any]) -> None:
        client.pending += json.dumps(msg).encode("utf-8") + b"\n"
        self._flush(client)

    def _flush(self, client: _Client) -> None:
        if client not in self._clients:
            return
        try:
            while len(client.pending) > 0:
                client.pending = client.pending[client.sock.send(client.pending):]
        except BlockingIOError:
            pass
        except OSError:
            self._drop(client)
            return

        if len(client.pending) > MAX_PENDING:
            logger.warning("Ipc: Client does not read, dropping it")
            self._drop(client)
            return
        self._selector.modify(client.sock, selectors.EVENT_READ | (
            selectors.EVENT_WRITE if len(client.pending) > 0 else 0), client)

    def _read(self, client: _Client) -> None:
        if client not in self._clients:
            return
        try:
            data = client.sock.recv(4096)
        except BlockingIOError:
            return
        except OSError:
            data = b""
        if len(data) == 0 or len(client.received) > MAX_LINE:
            self._drop(client)
            return

        *lines, client.received = (client.received + data).split(b"\n")
        for line in lines:
            if len(line.strip()) == 0:
                continue
            try:
                self._handle(client, json.loads(line))
            except Exception:
                logger.exception("Ipc: Invalid message")

    def _handle(self, client: _Client, msg: dict[str, Any]) -> None:
        if "auth" in msg:
            with self._lock:
                req = self._auth
                if req is None or req.replied or msg["auth"] != self._auth_id:
                    return
                req.replied = True
            # PAM takes its time to reject a password
            Thread(target=req.callback, args=(msg["reply"],), daemon=True).start()
        elif "cmd" in msg:
            res = self.layout.command(msg["cmd"], msg.get("arg"))
            self._send(client, {"type": "result", "cmd": msg["cmd"], "msg": res})

    def _send_state(self) -> None:
        try:
            state = json.dumps({"type": "state", **self.layout.describe()})
        except Exception:
            # Views come and go in other threads, next time then
            logger.debug("Ipc: Could not describe state", exc_info=True)
            return
        for c in list(self._clients):
            if c.last_state != state:
                c.last_state = state
                c.pending += state.encode("utf-8") + b"\n"
                self._flush(c)
