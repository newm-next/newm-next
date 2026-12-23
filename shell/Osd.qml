import QtQuick
import Quickshell
import Quickshell.Wayland

PanelWindow {
    id: root
    property string icon: ""
    property real value: 0

    WlrLayershell.namespace: "newm-shell-osd"
    WlrLayershell.layer: WlrLayer.Overlay
    exclusionMode: ExclusionMode.Ignore
    anchors.bottom: true
    margins.bottom: 60
    implicitWidth: 260; implicitHeight: 52
    color: "transparent"

    Rectangle {
        anchors.fill: parent
        radius: Theme.radius; color: Theme.panel; border { width: 1; color: Theme.line }
        Icon { x: 16; height: parent.height; text: root.icon; size: 22; filled: true }
        Rectangle {
            x: 52; anchors.verticalCenter: parent.verticalCenter
            width: parent.width - 72; height: 8; radius: 4; color: Theme.hover
            Rectangle {
                width: parent.width * Math.max(0, Math.min(1, root.value)); height: parent.height; radius: 4; color: Theme.accent
                Behavior on width { NumberAnimation { duration: 80 } }
            }
        }
    }
}
