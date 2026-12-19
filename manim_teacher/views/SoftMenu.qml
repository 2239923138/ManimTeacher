import QtQuick
import QtQuick.Controls.Basic

Menu {
    width: 206
    padding: 6
    margins: 32
    font.family: "Microsoft YaHei"
    font.pixelSize: 15
    palette.text: "#314f55"
    palette.windowText: "#314f55"
    palette.highlight: "#e1f2ef"
    palette.highlightedText: "#206f62"
    background: Rectangle {
        radius: 5
        color: "white"
        border.color: "#ccd6d6"
    }
    enter: Transition {
        NumberAnimation {
            property: "opacity"
            from: 0
            to: 1
            duration: 100
        }
    }
}
