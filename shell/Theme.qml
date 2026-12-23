pragma Singleton
import QtQuick
import Quickshell

Singleton {
    readonly property color accent: Config.accent
    readonly property color onAccent: accent.hslLightness > .55 ? "#10151a" : "#ffffff"
    readonly property color panel: "#ec12171c"
    readonly property color raised: "#ff1e262d"
    readonly property color hover: "#ff2a343d"
    readonly property color text: "#e9eef1"
    readonly property color dim: "#9aa8b1"
    readonly property color line: "#1fffffff"
    readonly property color danger: "#f0716a"

    readonly property string font: Config.font
    readonly property string icons: "Material Symbols Rounded"
    readonly property int radius: 16
    readonly property int bar: 40
    readonly property int fast: 140
}
