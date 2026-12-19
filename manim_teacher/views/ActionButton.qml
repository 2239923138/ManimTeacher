import QtQuick
import QtQuick.Controls.Basic

AbstractButton {
    id: control
    property string glyph: ""
    property bool primary: false
    property bool quiet: false
    property color ink: primary ? "white" : "#3d5860"
    hoverEnabled: true
    implicitHeight: 38
    implicitWidth: contentItem.implicitWidth + (quiet ? 16 : 34)
    scale: pressed ? 0.965 : 1
    Behavior on scale {
        NumberAnimation {
            duration: 110
        }
    }
    opacity: enabled ? 1 : 0.57
    background: Rectangle {
        radius: 5
        color: control.primary ? (control.hovered ? "#216e69" : "#31847b") : control.hovered ? (control.glyph === "close" ? "#ffd9d5" : "#dcebea") : control.quiet ? "transparent" : "#caffffff"
        border.width: control.visualFocus ? 2 : (control.quiet ? 0 : 1)
        border.color: control.visualFocus ? "#57a496" : "#180b3945"
    }
    contentItem: Item {
        implicitWidth: inner.width
        Row {
            id: inner
            anchors.centerIn: parent
            spacing: 7
            Image {
                sourceSize.width: width
                sourceSize.height: height
                visible: !!control.glyph
                source: visible ? "icons/" + control.glyph + ".svg" : ""
                width: 19
                height: 19
                anchors.verticalCenter: parent.verticalCenter
            }
            Type {
                visible: !!control.text
                text: control.text
                color: control.ink
                size: 16
                strong: control.primary
                anchors.verticalCenter: parent.verticalCenter
            }
        }
    }
    HoverHandler {
        cursorShape: Qt.PointingHandCursor
    }
}
