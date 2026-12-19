import QtQuick

Item {
    id: row
    property bool interactive: false
    Rectangle {
        anchors.bottom: parent.bottom
        width: parent.width
        height: 1
        color: "#e4e9eb"
        z: 1
    }
    HoverHandler {
        enabled: row.interactive
        cursorShape: Qt.PointingHandCursor
    }
}
