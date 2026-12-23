import QtQuick

// Rounded, clickable surface
Rectangle {
    id: root
    property bool active: false
    property color base: "transparent"
    signal clicked()
    signal rightClicked()
    signal scrolled(real delta)
    readonly property alias hovered: area.containsMouse

    radius: height / 2
    color: active ? Theme.accent : area.containsMouse ? Theme.hover : base
    Behavior on color { ColorAnimation { duration: Theme.fast } }

    MouseArea {
        id: area
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        onClicked: e => e.button === Qt.RightButton ? root.rightClicked() : root.clicked()
        onWheel: e => root.scrolled(e.angleDelta.y / 120)
    }
}
