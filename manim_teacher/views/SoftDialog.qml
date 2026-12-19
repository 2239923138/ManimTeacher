import QtQuick
import QtQuick.Controls.Basic

Dialog {
    parent: Overlay.overlay
    anchors.centerIn: parent
    modal: true
    padding: 21
    background: Rectangle {
        color: "#fbfdfd"
        radius: 7
        border.color: "#d1e0df"
    }
    header: Type {
        leftPadding: 21
        rightPadding: 21
        topPadding: 18
        text: parent.title
        size: 18
        strong: true
    }
    Overlay.modal: Item {
        Rectangle {
            anchors.fill: parent
            anchors.margins: Window.window ? Window.window.edge : 0
            radius: 18
            color: "#40233845"
        }
    }
}
