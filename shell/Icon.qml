import QtQuick

Text {
    property int size: 18
    property bool filled: false
    color: Theme.text
    font { family: Theme.icons; pixelSize: size; variableAxes: ({ FILL: filled ? 1 : 0 }) }
    verticalAlignment: Text.AlignVCenter
    horizontalAlignment: Text.AlignHCenter
}
