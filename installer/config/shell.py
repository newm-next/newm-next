
# Desktop shell - its settings are in shell.json, next to this file
shell = "@SHELL@"

panels = {
    'bar': {'cmd': "quickshell -p %s/shell.qml" % shell, 'namespace': "newm-shell-bar"},
    'lock': {'cmd': "quickshell -p %s/lock.qml" % shell, 'w': 1., 'h': 1., 'corner_radius': 0},
    # Five finger swipe
    'launcher': {'action': lambda layout: layout.ipc.emit("launcher")},
}


def key_bindings(layout):
    emit = layout.ipc.emit
    return common_key_bindings(layout) + [
        ("L-space", lambda: emit("launcher")),
        ("L-a", lambda: emit("panel")),
        ("XF86AudioRaiseVolume", lambda: emit("volume", .05)),
        ("XF86AudioLowerVolume", lambda: emit("volume", -.05)),
        ("XF86AudioMute", lambda: emit("volume", "mute")),
        ("XF86MonBrightnessUp", lambda: emit("brightness", .05)),
        ("XF86MonBrightnessDown", lambda: emit("brightness", -.05)),
    ]
