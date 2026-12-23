import QtQuick
import Quickshell
import Quickshell.Wayland

PanelWindow {
    id: root
    property var popups: []
    signal expired(var notification)

    WlrLayershell.namespace: "newm-shell-notifications"
    WlrLayershell.layer: WlrLayer.Overlay
    exclusionMode: ExclusionMode.Ignore
    anchors { top: true; right: true }
    margins { top: Theme.bar + 8; right: 8 }
    implicitWidth: 360
    implicitHeight: Math.max(1, column.implicitHeight)
    color: "transparent"

    Column {
        id: column
        width: parent.width
        spacing: 8
        Repeater {
            model: root.popups
            NotificationCard {
                required property var modelData
                width: column.width
                notification: modelData
                color: "#f51a2127"
                onDismissed: modelData.dismiss()
            }
        }
    }
}
