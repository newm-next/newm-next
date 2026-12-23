import QtQuick
import Quickshell
import Quickshell.Wayland

// Covers the screen, closes on Escape or on a click next to its content
PanelWindow {
    id: root
    signal closeRequested()
    default property alias content: holder.data
    WlrLayershell.namespace: "newm-shell-overlay"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.Exclusive
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"

    MouseArea { anchors.fill: parent; onClicked: root.closeRequested() }
    FocusScope {
        id: holder
        anchors.fill: parent
        focus: true
        Keys.onEscapePressed: root.closeRequested()
    }
}
