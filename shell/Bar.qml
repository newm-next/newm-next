import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Wayland
import Quickshell.Networking
import Quickshell.Services.SystemTray
import Quickshell.Services.UPower
import Quickshell.Widgets

PanelWindow {
    id: root
    signal panelRequested()
    property bool panelOpen: false
    property int unread: 0

    readonly property var battery: UPower.displayDevice
    readonly property var wifi: Networking.devices.values.find(d => d.type === DeviceType.Wifi) ?? null
    readonly property var wifiNetwork: wifi?.networks.values.find(n => n.connected) ?? null
    readonly property bool wired: Networking.devices.values.some(d => d.type === DeviceType.Wired && d.connected)

    WlrLayershell.namespace: "newm-shell-bar"
    WlrLayershell.layer: WlrLayer.Top
    anchors { top: true; left: true; right: true }
    implicitHeight: Theme.bar
    color: "transparent"

    SystemClock { id: clock; precision: SystemClock.Minutes }

    Rectangle {
        anchors { fill: parent; topMargin: 4; leftMargin: 6; rightMargin: 6 }
        radius: 12
        color: Theme.panel

        RowLayout {
            anchors { left: parent.left; leftMargin: 4; verticalCenter: parent.verticalCenter }
            width: (parent.width - time.width) / 2 - 20
            spacing: 8
            Label {
                Layout.fillWidth: true
                Layout.leftMargin: 10
                text: Newm.focusedWindow?.title ?? ""
                color: Theme.dim
            }
        }

        Label {
            id: time
            anchors.centerIn: parent
            text: Qt.formatDateTime(clock.date, "ddd d MMM   " + Config.clock)
            font { pixelSize: 13; weight: Font.DemiBold }
        }

        RowLayout {
            anchors { right: parent.right; rightMargin: 4; verticalCenter: parent.verticalCenter }
            spacing: 4

            Repeater {
                model: SystemTray.items
                Press {
                    id: item
                    required property SystemTrayItem modelData
                    implicitWidth: 28; implicitHeight: 28
                    onClicked: modelData.onlyMenu ? menu() : modelData.activate()
                    onRightClicked: menu()
                    function menu(): void {
                        const p = item.mapToItem(null, 0, item.height);
                        if (modelData.hasMenu) modelData.display(root, p.x, p.y);
                    }
                    IconImage { anchors.centerIn: parent; implicitSize: 16; source: item.modelData.icon }
                }
            }

            Press {
                id: status
                implicitHeight: 30; implicitWidth: row.implicitWidth + 20
                radius: 10
                active: root.panelOpen
                readonly property color fg: active ? Theme.onAccent : Theme.text
                onClicked: root.panelRequested()
                onScrolled: d => Audio.setVolume(Audio.volume + d * .05)

                RowLayout {
                    id: row
                    anchors.centerIn: parent
                    spacing: 10
                    Icon { visible: root.unread > 0; text: "notifications"; filled: true; color: status.active ? Theme.onAccent : Theme.accent }
                    Icon {
                        color: status.fg
                        text: root.wired ? "lan" : root.wifiNetwork ? ["wifi_1_bar", "wifi_2_bar", "wifi"][Math.min(2, Math.floor(root.wifiNetwork.signalStrength * 3))] : "wifi_off"
                    }
                    Icon { visible: Audio.available; color: status.fg; text: Audio.icon }
                    RowLayout {
                        visible: root.battery?.isLaptopBattery ?? false
                        spacing: 2
                        Icon {
                            readonly property real p: root.battery?.percentage ?? 0
                            text: !UPower.onBattery ? "battery_charging_full" : p < .15 ? "battery_alert" : p < .4 ? "battery_3_bar" : p < .8 ? "battery_5_bar" : "battery_full"
                            color: UPower.onBattery && p < .15 ? Theme.danger : status.fg
                        }
                        Label { text: Math.round((root.battery?.percentage ?? 0) * 100) + "%"; color: status.fg; font.pixelSize: 12 }
                    }
                    Icon { text: "power_settings_new"; color: status.fg }
                }
            }
        }
    }
}
