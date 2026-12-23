import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Bluetooth
import Quickshell.Networking

Overlay {
    id: root
    property var notifications: []
    property string armed: ""

    // Anything ending the session needs a second click
    function session(action: string): void {
        const run = { lock: () => Newm.command("lock", "anim"), suspend: ["systemctl", "suspend"], logout: () => Newm.command("terminate"),
                      reboot: ["systemctl", "reboot"], poweroff: ["systemctl", "poweroff"] }[action];
        if (!["lock", "suspend"].includes(action) && armed !== action) { armed = action; return; }
        closeRequested();
        if (typeof run === "function") run(); else Quickshell.execDetached(run);
    }

    component Toggle: Press {
        property string icon
        property string title
        property string detail
        Layout.fillWidth: true
        implicitHeight: 54; radius: 14; base: Theme.raised
        readonly property color fg: active ? Theme.onAccent : Theme.text
        Icon { x: 14; height: parent.height; text: parent.icon; size: 20; filled: parent.active; color: parent.fg }
        Column {
            anchors { left: parent.left; leftMargin: 46; right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
            Label { width: parent.width; text: title; color: fg; font.weight: Font.DemiBold }
            Label { width: parent.width; text: detail; color: fg; opacity: .7; font.pixelSize: 11; visible: text !== "" }
        }
    }

    Rectangle {
        anchors { top: parent.top; right: parent.right; topMargin: Theme.bar + 6; rightMargin: 6 }
        width: 360; height: Math.min(column.implicitHeight + 28, parent.height - Theme.bar - 20)
        radius: Theme.radius; color: Theme.panel; border { width: 1; color: Theme.line }
        clip: true
        MouseArea { anchors.fill: parent; onClicked: root.armed = "" }

        ColumnLayout {
            id: column
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 14 }
            spacing: 10

            RowLayout {
                spacing: 10
                Toggle {
                    readonly property var device: Networking.devices.values.find(d => d.type === DeviceType.Wifi) ?? null
                    visible: device !== null
                    icon: active ? "wifi" : "wifi_off"; title: qsTr("Wi-Fi")
                    detail: device?.networks.values.find(n => n.connected)?.name ?? (active ? qsTr("Not connected") : qsTr("Off"))
                    active: Networking.wifiEnabled
                    onClicked: Networking.wifiEnabled = !Networking.wifiEnabled
                    // Choosing a network
                    onRightClicked: { root.closeRequested(); Quickshell.execDetached([...Config.terminal.split(" "), "nmtui", "connect"]); }
                }
                Toggle {
                    readonly property var adapter: Bluetooth.defaultAdapter
                    visible: adapter !== null
                    icon: active ? "bluetooth" : "bluetooth_disabled"; title: qsTr("Bluetooth")
                    detail: Bluetooth.devices.values.find(d => d.connected)?.name ?? (active ? qsTr("On") : qsTr("Off"))
                    active: adapter?.enabled ?? false
                    onClicked: adapter.enabled = !adapter.enabled
                }
            }

            Slider {
                Layout.fillWidth: true; visible: Audio.available
                icon: Audio.icon; value: Audio.muted ? 0 : Audio.volume
                onMoved: v => Audio.setVolume(v); onIconClicked: Audio.toggleMute()
            }
            Slider {
                Layout.fillWidth: true; visible: Backlight.available
                icon: "light_mode"; value: Backlight.value
                onMoved: v => Backlight.set(v)
            }

            RowLayout {
                spacing: 8
                Repeater {
                    model: [["lock", "lock", qsTr("Lock")], ["suspend", "bedtime", qsTr("Suspend")], ["logout", "logout", qsTr("Log out")],
                            ["reboot", "restart_alt", qsTr("Restart")], ["poweroff", "power_settings_new", qsTr("Shut down")]]
                    Press {
                        required property var modelData
                        readonly property bool armed: root.armed === modelData[0]
                        Layout.fillWidth: true
                        implicitHeight: 54; radius: 14
                        base: armed ? Theme.danger : Theme.raised
                        onClicked: root.session(modelData[0])
                        Column {
                            anchors.centerIn: parent; spacing: 2
                            Icon { anchors.horizontalCenter: parent.horizontalCenter; text: modelData[1]; size: 20 }
                            Label { anchors.horizontalCenter: parent.horizontalCenter; text: armed ? qsTr("Sure?") : modelData[2]; font.pixelSize: 10 }
                        }
                    }
                }
            }

            RowLayout {
                visible: root.notifications.length > 0
                Label { Layout.fillWidth: true; text: qsTr("Notifications"); font.weight: Font.DemiBold }
                Press {
                    implicitHeight: 26; implicitWidth: clear.implicitWidth + 20
                    onClicked: [...root.notifications].forEach(n => n.dismiss())
                    Label { id: clear; anchors.centerIn: parent; text: qsTr("Clear all"); color: Theme.dim; font.pixelSize: 12 }
                }
            }
            ListView {
                Layout.fillWidth: true
                visible: count > 0
                implicitHeight: Math.min(contentHeight, 380)
                clip: true; spacing: 8
                model: root.notifications
                delegate: NotificationCard {
                    required property var modelData
                    width: ListView.view.width
                    notification: modelData
                    onDismissed: modelData.dismiss()
                }
            }
        }
    }
}
