import QtQuick

Sheet {
    id: row
    required property var spec
    required property var backend
    implicitHeight: 88
    Column {
        anchors.verticalCenter: parent.verticalCenter
        width: parent.width - picker.width - 18
        spacing: 6
        Type {
            text: row.spec[1]
            size: 17
            strong: true
        }
        Type {
            width: parent.width
            text: row.spec[2]
            size: 15
            color: "#656e73"
            wrapMode: Text.Wrap
        }
    }
    SelectBox {
        id: picker
        anchors.verticalCenter: parent.verticalCenter
        anchors.right: parent.right
        objectName: row.spec[0]
        options: row.spec[3]
        value: row.backend.values[row.spec[0]]
        onPicked: choice => row.backend.choose(row.spec[0], choice)
    }
}
