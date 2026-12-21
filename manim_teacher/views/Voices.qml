import QtQuick
import QtQuick.Window
import QtQuick.Controls.Basic
import QtQuick.Dialogs

Column {
    id: root
    required property var backend
    property bool expanded: false
    readonly property bool compact: width < 600 || Window.height < 750
    readonly property var packs: backend.voicePacks
    readonly property var ready: packs.filter(p => p.tones.length > 0)
    readonly property var selected: packs.find(p => p.name === backend.values.speaker)
    readonly property var tones: selected ? selected.tones : []
    readonly property bool valid: tones.includes(backend.values.tone)
    readonly property bool playing: backend.busy === "preview"
    readonly property string summary: !backend.downloaded ? "未配置推理环境" :
        !selected ? (ready.length ? "请选择语音包" : "请导入语音包") :
        !valid ? "请检查语音包或语气" :
        selected.name + "   ·   " + selected.version + "   ·   " + toneName(backend.values.tone)
    function toneName(key) { return key === "说话" ? "正常说话" : key }

    Component.onCompleted: backend.refreshVoices()
    Sheet {
        width: parent.width
        height: 44
        Type { text: "语音引擎"; strong: true; size: 18 }
    }
    Sheet {
        width: parent.width
        height: root.compact ? 76 : 90
        interactive: true
        objectName: "gpt-sovits"
        Column {
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width - 98
            spacing: 6
            Type { text: "GPT-SoVITS"; strong: true; size: 17 }
            Type { width: parent.width; text: root.summary; size: 15; color: "#646e73" }
        }
        MouseArea {
            anchors.fill: parent
            onClicked: root.expanded = !root.expanded
        }
        ActionButton {
            anchors.verticalCenter: parent.verticalCenter
            anchors.right: parent.right
            objectName: "expandVoice"
            text: root.expanded ? "收起" : "展开"
            quiet: true
            onClicked: root.expanded = !root.expanded
        }
    }
    Sheet {
        width: parent.width
        height: root.expanded ? details.implicitHeight + 2 * details.y : 0
        clip: true
        Behavior on height {
            NumberAnimation { duration: 190; easing.type: Easing.OutCubic }
        }
        Rectangle { anchors.fill: parent; color: "#f6f9f9" }
        Column {
            id: details
            x: 24
            y: root.compact ? 14 : 22
            width: parent.width - 48
            spacing: root.compact ? 9 : 14
            enabled: root.expanded
            Item {
                width: parent.width
                height: 38
                Type { text: "语音包"; anchors.verticalCenter: parent.verticalCenter; strong: true }
                SelectBox {
                    objectName: "speaker"
                    anchors.right: parent.right
                    width: Math.min(260, parent.width - 116)
                    options: root.ready.map(p => [p.name, p.name + "  ·  " + p.version])
                    enabled: options.length > 0 && !root.backend.busy
                    value: root.backend.values.speaker
                    onPicked: choice => root.backend.choose("speaker", choice)
                }
            }
            Item {
                width: parent.width
                height: 38
                Type { text: "参考语气"; anchors.verticalCenter: parent.verticalCenter; strong: true }
                SelectBox {
                    objectName: "tone"
                    anchors.right: parent.right
                    width: Math.min(260, parent.width - 116)
                    options: root.tones.map(t => [t, root.toneName(t)])
                    enabled: options.length > 0 && !root.backend.busy
                    value: root.backend.values.tone
                    onPicked: choice => root.backend.choose("tone", choice)
                }
            }
            Type {
                width: parent.width
                size: 14
                color: "#965526"
                wrapMode: Text.Wrap
                visible: text.length > 0
                text: root.packs.filter(p => p.error).map(p => p.name + " · " + p.error).join("\n")
            }
            Flow {
                width: parent.width
                spacing: 8
                ActionButton {
                    objectName: "importVoice"
                    text: root.backend.busy === "import" ? "正在导入…" : "导入语音包"
                    enabled: !root.backend.busy
                    onClicked: chooser.open()
                }
                ActionButton {
                    text: "打开语音包目录"
                    quiet: true
                    onClicked: root.backend.resource("model", "open")
                }
                ActionButton {
                    objectName: "refreshVoices"
                    text: "刷新"
                    quiet: true
                    onClicked: root.backend.refreshVoices()
                }
            }
            Rectangle { width: parent.width; height: 1; color: "#dfe5e6" }
            Item {
                width: parent.width
                height: 38
                Type { text: "试听文本"; strong: true; anchors.verticalCenter: parent.verticalCenter }
                ActionButton {
                    anchors.right: parent.right
                    objectName: "listen"
                    text: root.playing ? "停止试听" : root.backend.busy === "stopping" ? "正在停止…" : "试听"
                    glyph: root.playing ? "stop" : "play"
                    enabled: root.playing || (root.valid && root.backend.downloaded && !root.backend.busy)
                    onClicked: root.backend.run("preview")
                }
            }
            Type {
                text: root.backend.sentence
                width: parent.width
                color: "#556268"
                wrapMode: Text.Wrap
                lineHeight: 1.3
            }
        }
    }
    FolderDialog {
        id: chooser
        title: "选择含 .ckpt、.pth 和参考录音的语音包文件夹"
        onAccepted: root.backend.importVoice(selectedFolder)
    }
}
