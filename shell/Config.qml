pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

// User settings, ~/.config/newm/shell.json - applied as soon as the file is saved
Singleton {
    readonly property string accent: adapter.accent
    readonly property string font: adapter.font
    readonly property string clock: adapter.clock
    readonly property string terminal: adapter.terminal
    readonly property int notificationTimeout: adapter.notificationTimeout

    FileView {
        path: (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/newm/shell.json"
        watchChanges: true
        printErrors: false
        blockLoading: true
        onFileChanged: reload()

        JsonAdapter {
            id: adapter
            property string accent: "#5cc8c0"
            property string font: "Inter"
            property string clock: "HH:mm"
            // Followed by the command to run in it
            property string terminal: "foot"
            property int notificationTimeout: 6000
        }
    }
}
