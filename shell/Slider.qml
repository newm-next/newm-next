import QtQuick

Item {
    id: root
    property real value: 0
    property string icon: ""
    signal moved(real value)
    signal iconClicked()
    implicitHeight: 40

    Rectangle {
        anchors.fill: parent
        radius: 12
        color: Theme.raised
        clip: true
        Rectangle {
            height: parent.height
            width: Math.max(40, parent.width * root.value)
            radius: 12
            color: Theme.accent
            Behavior on width { NumberAnimation { duration: 80 } }
        }
    }
    MouseArea {
        anchors.fill: parent
        function set(x: real): void { root.moved(Math.max(0, Math.min(1, x / width))); }
        onPressed: e => { if (e.x > 40) set(e.x); }
        onPositionChanged: e => set(e.x)
        onWheel: e => root.moved(root.value + Math.sign(e.angleDelta.y) * .05)
    }
    Icon {
        width: 40; height: parent.height
        text: root.icon; color: Theme.onAccent; filled: true
        TapHandler { onTapped: root.iconClicked() }
    }
}
