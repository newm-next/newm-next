pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

// Connection to the compositor, see newm/ipc.py
Singleton {
    id: root

    property bool locked: false
    property int activeWorkspace: 0
    property var focused: null
    property var windows: []
    property var workspaces: []
    property var auth: null
    readonly property var focusedWindow: windows.find(w => w.id === focused) ?? null

    signal event(string name, var arg)

    function command(cmd: string, arg: var): void { send({ cmd: cmd, arg: arg ?? null }); }
    function reply(data: var): void { if (auth) send({ auth: auth.id, reply: data }); }
    function send(msg: var): void {
        if (!socket.connected) return;
        socket.write(JSON.stringify(msg) + "\n");
        socket.flush();
    }
    function handle(line: string): void {
        const msg = JSON.parse(line);
        if (msg.type === "state") {
            locked = msg.locked;
            activeWorkspace = msg.active_workspace;
            windows = msg.windows;
            workspaces = msg.workspaces;
            focused = msg.focused;
        } else if (msg.type === "auth") auth = msg;
        else if (msg.type === "auth_done") auth = null;
        else if (msg.type === "event") event(msg.name, msg.arg);
    }

    Socket {
        id: socket
        path: Quickshell.env("NEWM_SOCKET") ?? ""
        connected: path !== ""
        parser: SplitParser { onRead: line => root.handle(line) }
    }
    Timer {
        interval: 1000; repeat: true
        running: !socket.connected && socket.path !== ""
        onTriggered: socket.connected = true
    }
}
