import QtQuick
import QtQuick.Controls.Basic

ComboBox {
    id: control
    required property var options
    required property var value
    signal picked(var choice)
    model: options
    currentIndex: options.findIndex(option => option[0] === value)
    onActivated: index => picked(options[index][0])
    width: 162
    height: 38
    leftPadding: 14
    rightPadding: 34
    hoverEnabled: true
    contentItem: Type {
        text: control.currentIndex >= 0 ? control.options[control.currentIndex][1] : ""
        color: control.enabled ? "#273136" : "#8b9295"
    }
    indicator: Item {
        x: parent.width - 27
        y: (parent.height - height) / 2
        width: 12
        height: 10
        rotation: control.popup.visible ? 180 : 0
        Behavior on rotation {
            NumberAnimation {
                duration: 120
            }
        }
        Repeater {
            model: [45, -45]
            Rectangle {
                required property int index
                required property int modelData
                x: index * 5
                y: 4
                width: 8
                height: 1.7
                radius: 1
                rotation: modelData
                color: "#637079"
            }
        }
    }
    background: Rectangle {
        radius: 6
        border.color: control.visualFocus || control.popup.visible ? "#30857c" : control.hovered ? "#a6bebb" : "#d9dfe1"
        color: control.hovered ? "#f8fbfa" : "#ffffff"
    }
    delegate: ItemDelegate {
        id: entry
        required property int index
        required property var modelData
        objectName: control.objectName + "_" + index
        width: control.popup.availableWidth
        height: 39
        highlighted: control.highlightedIndex === index
        contentItem: Type {
            text: entry.modelData[1]
            color: entry.index === control.currentIndex ? "#187569" : "#242a2d"
            strong: entry.index === control.currentIndex
        }
        background: Rectangle {
            color: entry.highlighted ? "#eaf4f2" : "transparent"
        }
    }
    popup: Popup {
        y: control.height + 4
        width: control.width
        padding: 4
        implicitHeight: contentItem.implicitHeight + 8
        margins: 30
        contentItem: ListView {
            implicitHeight: Math.min(contentHeight, 274)
            ScrollBar.vertical: ScrollBar { width: 5 }
            model: control.delegateModel
            currentIndex: control.highlightedIndex
            clip: true
        }
        background: Rectangle {
            color: "white"
            border.color: "#cad6d8"
            radius: 6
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
    HoverHandler {
        cursorShape: Qt.PointingHandCursor
    }
}
