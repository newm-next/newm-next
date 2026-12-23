import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Widgets
import Quickshell.Services.Notifications

Rectangle {
    id: root
    required property var notification
    signal dismissed()
    implicitHeight: content.implicitHeight + 24
    radius: 14
    color: Theme.raised
    border { width: 1; color: notification?.urgency === NotificationUrgency.Critical ? Theme.danger : Theme.line }

    MouseArea { anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.MiddleButton; onClicked: root.dismissed() }

    RowLayout {
        id: content
        anchors { left: parent.left; right: parent.right; top: parent.top; margins: 12 }
        spacing: 12
        IconImage {
            readonly property string from: root.notification?.image || Quickshell.iconPath(root.notification?.appIcon ?? "", true)
            visible: from !== ""
            Layout.alignment: Qt.AlignTop
            implicitSize: 36; source: from
        }
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 3
            Label { Layout.fillWidth: true; visible: text !== ""; text: root.notification?.appName ?? ""; color: Theme.dim; font.pixelSize: 11 }
            Label { Layout.fillWidth: true; text: root.notification?.summary ?? ""; font.weight: Font.DemiBold }
            Label {
                Layout.fillWidth: true; visible: text !== ""
                text: (root.notification?.body ?? "").replace(/<[^>]*>/g, ""); color: Theme.dim
                wrapMode: Text.Wrap; maximumLineCount: 4
            }
            Flow {
                Layout.fillWidth: true
                visible: (root.notification?.actions.length ?? 0) > 0
                spacing: 6
                Repeater {
                    model: root.notification?.actions ?? []
                    Press {
                        required property var modelData
                        base: Theme.hover
                        implicitHeight: 28; implicitWidth: name.implicitWidth + 24
                        onClicked: modelData.invoke()
                        Label { id: name; anchors.centerIn: parent; text: parent.modelData.text; font.pixelSize: 12 }
                    }
                }
            }
        }
    }
}
