# newm shell

An optional desktop shell for newm, written for [Quickshell](https://quickshell.org): bar, launcher, notifications, quick settings and
lock screen. newm does not need it, `./install.sh --no-shell` leaves it out.

| Shortcut       |                                                                                  |
|----------------|----------------------------------------------------------------------------------|
| `Super+Space`  | Launcher (also: swipe with five fingers)                                          |
| `Super+a`      | Quick settings, notifications, power menu (also: click on the right of the bar)   |
| `Super+p`      | Lock                                                                              |

Right-click on Wi-Fi in the quick settings to choose a network (`nmtui`). Sound needs PipeWire with WirePlumber, Wi-Fi needs
NetworkManager, Bluetooth needs BlueZ, the battery needs UPower; whatever is not there is not shown.

## Settings

`~/.config/newm/shell.json`, applied as soon as the file is saved:

| Key                   | Default     |                                                                                       |
|-----------------------|-------------|---------------------------------------------------------------------------------------|
| `accent`              | `"#5cc8c0"` | Accent color                                                                          |
| `font`                | `"Inter"`   | Font                                                                                  |
| `clock`               | `"HH:mm"`   | [Format](https://doc.qt.io/qt-6/qml-qtqml-qt.html#formatDateTime-method) of the time  |
| `terminal`            | `"foot"`    | Prefix to run a command in a terminal, e.g. `"alacritty -e"`                          |
| `notificationTimeout` | `6000`      | Milliseconds until a notification moves to the quick settings                         |

With a mistake in the file (a missing comma, ...), the previous settings stay. A key you remove keeps its value until the shell is
started again.

The shortcuts are not part of the shell, they are in `key_bindings` in `~/.config/newm/config.py`.

## Changing more than that

The shell is a handful of short QML files. Updates replace the installed ones, so work on a copy:

```sh
cp -r ~/.local/share/newm/shell ~/.config/newm/shell
```

and have the bar started from there, in `~/.config/newm/config.py`:

```py
panels = {
    'bar': {'cmd': "quickshell -p %s/shell.qml" % os.path.expanduser("~/.config/newm/shell"), 'namespace': "newm-shell-bar"},
    ...
```

Then reload the configuration (`Super+Shift+c`) and restart the shell, newm starts it again on its own:

```sh
pkill -f shell.qml
```

From now on changes to the files show up when you save them (with some editors not every time, then use the command above again). If
there is a mistake a message tells you where, and the shell goes on as it was.

| To change                                      | File                      |
|------------------------------------------------|---------------------------|
| Colors, height of the bar, rounded corners     | `Theme.qml`               |
| What is in the bar                             | `Bar.qml`                 |
| Quick settings and power menu                  | `ControlPanel.qml`        |
| Launcher                                       | `Launcher.qml`            |
| Notifications                                  | `NotificationCard.qml`, `Popups.qml` |
| Lock screen                                    | `lock.qml`                |

For example, to remove the title of the window from the bar, delete the `Label` with `Newm.focusedWindow` in `Bar.qml`.

The `lock` panel is best left with the installed files: a mistake there means no way to enter the password. If you do change it,
set `enable_unlock_command = True` in `config.py` while you try, to be able to use `newm-cmd unlock` from another tty.

To go back, restore the `bar` line and restart the shell.

## How it works

newm starts `shell.qml` as its `bar` panel and `lock.qml` as its `lock` panel, and restarts them if they die; the screen stays locked
in the meantime. Passwords are checked by newm, not by the shell. Both talk to newm through a local socket (`$NEWM_SOCKET`), which any
other bar can use as well: the messages are described in [ipc.py](../newm/ipc.py).
