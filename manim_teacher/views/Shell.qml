import QtQuick
import QtQuick.Window

Window {
    id: frame
    required property var backend
    property bool compact: false
    property bool full: visibility === Window.Maximized
    property int edge: full ? 0 : 29
    property alias surface: panel
    property alias tools: tools
    property string toast: ""
    flags: Qt.Window | Qt.FramelessWindowHint | Qt.WindowMinimizeButtonHint | Qt.WindowMaximizeButtonHint
    color: "transparent"
    visible: true
    width: Math.min(compact ? 582 : 1130, Screen.desktopAvailableWidth)
    height: Math.min(compact ? 312 : 764, Screen.desktopAvailableHeight)
    minimumWidth: compact ? 440 : 830
    minimumHeight: compact ? 280 : 575
    function maximize() {
        if (full)
            showNormal();
        else
            showMaximized();
    }
    // Layered shadow with a broader, lower penumbra and a close contact edge.
    Repeater {
        parent: frame.contentItem
        model: frame.full ? 0 : 21
        Rectangle {
            required property int index
            anchors.fill: panel
            anchors.margins: -index
            anchors.topMargin: -index + 4 + index * 0.23
            anchors.bottomMargin: -index - 4 - index * 0.23
            radius: panel.radius + index
            color: Qt.rgba(0.12, 0.14, 0.17, 0.022 * Math.exp(-index / 11))
        }
    }
    Rectangle {
        id: panel
        anchors.fill: parent
        anchors.margins: frame.edge
        radius: frame.full ? 0 : 18
        color: "#fcffffff"
        border.color: "#eaffffff"
        Image {
            anchors.fill: parent
            anchors.margins: 5
            fillMode: Image.Tile
            source: frame.backend.grain
            opacity: 0.009
            z: 8
        }
        Item {
            height: 57
            width: parent.width
            z: 16
            MouseArea {
                anchors.fill: parent
                onPressed: frame.startSystemMove()
                onDoubleClicked: frame.maximize()
            }
            Row {
                id: tools
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.rightMargin: 13
                anchors.topMargin: 11
                spacing: 3
                ActionButton {
                    quiet: true
                    glyph: "min"
                    width: 38
                    height: 34
                    onClicked: frame.showMinimized()
                    Accessible.name: "最小化"
                }
                ActionButton {
                    quiet: true
                    glyph: frame.full ? "restore" : "max"
                    width: 38
                    height: 34
                    onClicked: frame.maximize()
                    Accessible.name: "切换最大化"
                }
                ActionButton {
                    quiet: true
                    glyph: "close"
                    width: 38
                    height: 34
                    onClicked: frame.close()
                    Accessible.name: "关闭"
                }
            }
        }
        Rectangle {
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 85
            width: Math.min(note.implicitWidth + 40, panel.width - 48)
            height: 42
            radius: 5
            z: 99
            color: "#e7284348"
            opacity: frame.toast ? 1 : 0
            Behavior on opacity {
                NumberAnimation {
                    duration: 170
                }
            }
            Type {
                id: note
                anchors.centerIn: parent
                width: parent.width - 32
                horizontalAlignment: Text.AlignHCenter
                text: frame.toast
                color: "white"
                size: 14
            }
        }
    }
    Connections {
        target: frame.backend
        function onMessage(value) {
            frame.toast = value;
            clear.restart();
        }
    }
    Timer {
        id: clear
        interval: 2600
        onTriggered: frame.toast = ""
    }
    Repeater {
        parent: frame.contentItem
        model: frame.full ? 0 : [Qt.LeftEdge, Qt.RightEdge, Qt.TopEdge, Qt.BottomEdge, Qt.LeftEdge | Qt.TopEdge, Qt.RightEdge | Qt.TopEdge, Qt.LeftEdge | Qt.BottomEdge, Qt.RightEdge | Qt.BottomEdge]
        MouseArea {
            required property int index
            required property int modelData
            z: 80
            property bool corner: index >= 4
            width: corner ? 21 : index < 2 ? 13 : panel.width
            height: corner ? 21 : index < 2 ? panel.height : 13
            x: modelData & Qt.LeftEdge ? panel.x - 7 : modelData & Qt.RightEdge ? panel.x + panel.width - width + 7 : panel.x
            y: modelData & Qt.TopEdge ? panel.y - 7 : modelData & Qt.BottomEdge ? panel.y + panel.height - height + 7 : panel.y
            cursorShape: corner ? (index === 4 || index === 7 ? Qt.SizeFDiagCursor : Qt.SizeBDiagCursor) : index < 2 ? Qt.SizeHorCursor : Qt.SizeVerCursor
            onPressed: frame.startSystemResize(modelData)
        }
    }
}
