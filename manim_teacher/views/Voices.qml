import QtQuick
import QtQuick.Controls.Basic

Column {
    id: root
    required property var backend
    property bool expanded: true
    Sheet {
        width: parent.width
        height: 44
        Type {
            text: "语音包"
            strong: true
            size: 18
        }
    }
    Sheet {
        id: pack
        width: parent.width
        height: 90
        interactive: true
        objectName: "kokoro"
        Column {
            anchors.verticalCenter: parent.verticalCenter
            spacing: 6
            Type {
                text: "Kokoro 中文 1.1"
                strong: true
                size: 17
            }
            Type {
                text: root.backend.busy === "model" ? "正在下载并校验…" : root.backend.busy === "remove-model" ? "正在移除…" : root.backend.downloaded ? "已安装   ·   普通话   ·   2 个音色" : "可下载   ·   约 340 MB"
                size: 15
                color: "#646e73"
            }
        }
        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            onClicked: function (mouse) {
                if (mouse.button === Qt.RightButton)
                    menu.popup(pack, mouse.x, mouse.y);
                else
                    root.expanded = !root.expanded;
            }
        }
        Row {
            anchors.verticalCenter: parent.verticalCenter
            anchors.right: parent.right
            spacing: 12
            ActionButton {
                visible: !root.backend.downloaded
                text: "下载语音包"
                enabled: !root.backend.busy
                onClicked: confirm.open()
            }
            ActionButton {
                objectName: "expandVoice"
                text: root.expanded ? "收起" : "展开"
                quiet: true
                onClicked: root.expanded = !root.expanded
            }
        }
        SoftMenu {
            id: menu
            MenuItem {
                text: root.backend.downloaded ? "校验与修复" : "下载语音包"
                enabled: !root.backend.busy
                onTriggered: confirm.open()
            }
            MenuItem {
                text: "打开模型目录"
                enabled: root.backend.downloaded
                onTriggered: root.backend.resource("model", "open")
            }
            MenuItem {
                text: "移除共享语音包"
                enabled: root.backend.downloaded && !root.backend.busy
                onTriggered: removeModel.open()
            }
        }
    }

    Sheet {
        width: parent.width
        height: root.expanded ? details.implicitHeight + 44 : 0
        clip: true
        Behavior on height {
            NumberAnimation {
                duration: 190
                easing.type: Easing.OutCubic
            }
        }
        Rectangle {
            anchors.fill: parent
            color: "#f6f9f9"
        }
        Column {
            id: details
            x: 24
            y: 22
            width: parent.width - 48
            spacing: 20
            enabled: root.expanded
            Item {
                width: parent.width
                height: 38
                Type {
                    text: "默认音色"
                    anchors.verticalCenter: parent.verticalCenter
                    strong: true
                }
                SelectBox {
                    objectName: "speaker"
                    anchors.right: parent.right
                    options: [["zf_001", "中文女声"], ["zm_010", "中文男声"]]
                    value: root.backend.values.speaker
                    onPicked: choice => root.backend.choose("speaker", choice)
                }
            }
            Rectangle {
                width: parent.width
                height: 1
                color: "#dfe5e6"
            }
            Column {
                width: parent.width
                spacing: 10
                Type {
                    text: "试听文本"
                    strong: true
                }
                Type {
                    text: root.backend.sentence
                    width: parent.width
                    color: "#556268"
                    wrapMode: Text.Wrap
                    lineHeight: 1.3
                }
            }
            Row {
                spacing: 12
                Repeater {
                    model: ["zf_001", "zm_010"]
                    ActionButton {
                        id: sample
                        required property string modelData
                        required property int index
                        objectName: "listen_" + index
                        property bool playing: root.backend.busy === modelData
                        text: playing ? "停止试听" : index === 0 ? "试听女声" : "试听男声"
                        glyph: playing ? "stop" : "play"
                        enabled: root.backend.downloaded && (!root.backend.busy || playing)
                        onClicked: root.backend.run(modelData)
                    }
                }
            }
        }
    }
    SoftDialog {
        id: removeModel
        title: "移除共享语音包？"
        Column {
            spacing: 18
            Type {
                width: 380
                wrapMode: Text.Wrap
                text: "两种音色共用这个模型。移除后需要重新下载才能配音或试听。已有成片、缓存和偏好会保留。"
            }
            Row {
                spacing: 10
                anchors.right: parent.right
                ActionButton {
                    text: "取消"
                    onClicked: removeModel.close()
                }
                ActionButton {
                    text: "确认移除"
                    primary: true
                    onClicked: {
                        root.backend.run("remove-model");
                        removeModel.close();
                    }
                }
            }
        }
    }
    SoftDialog {
        id: confirm
        title: "安装或修复语音包"
        Column {
            spacing: 18
            Type {
                width: 380
                wrapMode: Text.Wrap
                text: "将用 uv 安装缺失的语音依赖，按需从 Hugging Face 下载约 340 MB 文件并校验。"
            }
            Row {
                spacing: 10
                anchors.right: parent.right
                ActionButton {
                    text: "取消"
                    onClicked: confirm.close()
                }
                ActionButton {
                    text: "继续"
                    primary: true
                    onClicked: {
                        root.backend.run("model");
                        confirm.close();
                    }
                }
            }
        }
    }
}
