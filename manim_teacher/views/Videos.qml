import QtQuick
import QtQuick.Controls.Basic

Column {
    id: library
    required property var backend
    property var selected: ({})
    required property real scrollOffset
    property bool managing: false
    property var checkedJobs: []
    readonly property bool removing: backend.busy === "remove-videos"
    onCategoryChanged: checkedJobs = []
    onManagingChanged: checkedJobs = []
    onEntriesChanged: checkedJobs = []
    property string category: "all"
    readonly property var entries: backend.moviesList.filter(r => category === "all" || category === r.quality)
    Component.onCompleted: backend.refreshVideos()

    Item {
        width: parent.width
        height: 54
        z: 2
        Sheet {
            width: parent.width
            height: parent.height
            y: Math.max(0, library.scrollOffset - 8)
            Rectangle {
                anchors.fill: parent
                color: "white"
            }
            SelectBox {
                id: filter
                objectName: "videoFilter"
                anchors.verticalCenter: parent.verticalCenter
                width: library.managing ? 110 : 162
                options: [["all", "全部"], ["preview", "预览"], ["final", "成品"]]
                value: library.category
                enabled: !library.removing
                onPicked: choice => library.category = choice
            }
            Type {
                anchors.left: filter.right
                anchors.leftMargin: 14
                anchors.verticalCenter: parent.verticalCenter
                color: "#60797a"
                text: library.managing ? "已选 " + library.checkedJobs.length + " 项" : library.entries.length + " 个版本"
            }
            Row {
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                spacing: 6
                ActionButton {
                    visible: !library.managing
                    glyph: "refresh"
                    text: "刷新"
                    quiet: true
                    enabled: !library.removing
                    onClicked: library.backend.refreshVideos()
                }
                ActionButton {
                    objectName: "selectAllVideos"
                    visible: library.managing
                    enabled: library.entries.length > 0
                    property bool allSelected: library.checkedJobs.length === library.entries.length && enabled
                    text: allSelected ? "取消全选" : "全选"
                    quiet: true
                    onClicked: library.checkedJobs = allSelected ? [] : library.entries.map(r => r.job)
                }
                ActionButton {
                    objectName: "deleteVideos"
                    visible: library.managing
                    enabled: library.checkedJobs.length > 0 && !library.backend.busy
                    ink: "#b14442"
                    text: "删除"
                    onClicked: confirm.open()
                }
                ActionButton {
                    objectName: "manageVideos"
                    text: library.removing ? "删除中…" : library.managing ? "完成" : "管理"
                    enabled: library.managing || (!library.backend.busy && library.entries.length > 0)
                    primary: library.managing
                    onClicked: library.managing = !library.managing
                }
            }
        }
    }
    Type {
        width: parent.width
        height: 150
        visible: !library.entries.length
        horizontalAlignment: Text.AlignHCenter
        color: "#60797a"
        text: "当前分类还没有视频。"
    }
    Repeater {
        model: library.entries
        Sheet {
            id: entry
            required property var modelData
            width: library.width
            height: !library.managing && width < 660 ? 126 : 92
            property string edition: modelData.quality === "preview" ? "预览" : "成品"
            Column {
                x: library.managing ? 42 : 0
                y: entry.height === 92 ? 19 : 12
                width: library.managing || entry.width < 660 ? entry.width - x : controls.x - 10
                spacing: 8
                Row {
                    spacing: 10
                    Rectangle {
                        width: 48
                        height: 24
                        radius: 5
                        color: entry.edition === "预览" ? "#e2f2ee" : "#e6effb"
                        Type {
                            anchors.centerIn: parent
                            text: entry.edition
                            size: 14
                            strong: true
                            color: entry.edition === "预览" ? "#21746a" : "#38659a"
                        }
                    }
                    Type {
                        width: parent.parent.width - 58
                        objectName: "videoTitle_" + entry.modelData.job
                        text: entry.modelData.title
                        strong: true
                        size: 17
                    }
                }
                Type {
                    width: parent.width
                    text: entry.modelData.date + "   ·   " + entry.modelData.sound + "   ·   " + entry.modelData.size
                    color: "#60797a"
                    size: 14
                }
            }
            Row {
                id: controls
                visible: !library.managing
                y: entry.width < 660 ? 76 : 27
                anchors.right: parent.right
                spacing: 6
                ActionButton {
                    objectName: "produce_" + entry.modelData.job
                    visible: entry.modelData.quality === "preview"
                    primary: true
                    enabled: !library.backend.busy
                    text: library.backend.busy === "final-" + entry.modelData.job ? "制作中…" : "制作成品"
                    onClicked: {
                        library.selected = entry.modelData
                        produce.open()
                    }
                }
                ActionButton {
                    glyph: "play"
                    text: "播放"
                    onClicked: library.backend.video(entry.modelData.job, "play")
                }
                ActionButton {
                    glyph: "folder"
                    quiet: true
                    text: "目录"
                    onClicked: library.backend.video(entry.modelData.job, "folder")
                }
            }
            CheckBox {
                id: tick
                objectName: "select_" + entry.modelData.job
                anchors.fill: parent
                visible: library.managing
                Accessible.name: entry.modelData.title + " " + entry.modelData.date
                checked: library.checkedJobs.includes(entry.modelData.job)
                nextCheckState: () => checkState
                onClicked: {
                    const job = entry.modelData.job
                    library.checkedJobs = checked ? library.checkedJobs.filter(id => id !== job)
                                                  : library.checkedJobs.concat([job])
                }
                indicator: Rectangle {
                    x: 4
                    anchors.verticalCenter: parent.verticalCenter
                    width: 21
                    height: 21
                    radius: 5
                    color: tick.checked ? "#def3ed" : "white"
                    border.color: tick.checked || tick.hovered || tick.visualFocus ? "#288579" : "#a8bfbd"
                    border.width: tick.visualFocus ? 2 : 1
                    Image {
                        anchors.fill: parent
                        source: "icons/check.svg"
                        visible: tick.checked
                    }
                }
                HoverHandler { cursorShape: Qt.PointingHandCursor }
            }
        }
    }
    SoftDialog {
        id: produce
        title: "制作成品"
        width: 426
        enter: Transition {
            NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 150 }
            NumberAnimation {
                property: "scale"
                from: 0.92
                to: 1
                duration: 240
                easing.type: Easing.OutBack
                easing.overshoot: 0.9
            }
        }
        header: Item {
            implicitHeight: 46
            Type {
                x: 21
                anchors.bottom: parent.bottom
                text: produce.title
                strong: true
                size: 19
            }
            Rectangle {
                anchors.right: parent.right
                anchors.rightMargin: 21
                anchors.bottom: parent.bottom
                width: formatLabel.implicitWidth + 20
                height: 26
                radius: 5
                color: "#e6effb"
                Type {
                    id: formatLabel
                    anchors.centerIn: parent
                    text: "1080p · 60 帧/秒"
                    size: 14
                    strong: true
                    color: "#38659a"
                }
            }
        }
        contentItem: Column {
            spacing: 16
            Column {
                width: parent.width
                spacing: 5
                Type {
                    objectName: "finalTitle"
                    width: parent.width
                    wrapMode: Text.Wrap
                    maximumLineCount: 4
                    strong: true
                    size: 17
                    text: library.selected.title || ""
                }
                Type {
                    objectName: "previewDate"
                    width: parent.width
                    size: 14
                    color: "#60797a"
                    text: "预览时间   " + (library.selected.date || "")
                }
            }
            Type {
                width: parent.width
                size: 15
                color: "#52696c"
                wrapMode: Text.Wrap
                text: library.selected.legacyVoice ? "原配音引擎已停用。成品将使用已保存的 GPT-SoVITS 语音包和语气，沿用预览字幕设置。" : "使用最新工程，沿用预览的配音和字幕设置。"
            }
            Rectangle {
                width: parent.width
                height: policy.implicitHeight + 20
                radius: 6
                color: library.backend.keepPreview ? "#e6f4ef" : "#fff1e4"
                Type {
                    id: policy
                    objectName: "previewPolicy"
                    anchors.centerIn: parent
                    width: parent.width - 24
                    size: 15
                    strong: true
                    wrapMode: Text.Wrap
                    color: library.backend.keepPreview ? "#18695e" : "#924614"
                    text: library.backend.keepPreview
                        ? "制作成功后，预览和成品都会保留。"
                        : "制作成功后，将此预览和中间文件移入回收站。"
                }
            }
            Row {
                anchors.right: parent.right
                spacing: 10
                ActionButton { objectName: "cancelFinal"; text: "取消"; onClicked: produce.close() }
                ActionButton {
                    objectName: "startFinal"
                    primary: true
                    text: "开始制作"
                    onClicked: {
                        produce.close()
                        library.backend.video(library.selected.job, "produce")
                    }
                }
            }
        }
    }
    SoftDialog {
        id: confirm
        title: "将选中的 " + library.checkedJobs.length + " 个版本移入回收站？"
        contentItem: Column {
            spacing: 14
            Type {
                width: 440
                wrapMode: Text.Wrap
                color: "#52696c"
                text: "将移走所选版本的成片、无声视频、字幕、配音和清单。源码、素材、制作记录和其他版本都会保留。"
            }
            Row {
                anchors.right: parent.right
                spacing: 10
                ActionButton { objectName: "cancelDelete"; text: "取消"; onClicked: confirm.close() }
                ActionButton {
                    objectName: "confirmDelete"
                    text: "移入回收站"
                    ink: "#b14442"
                    onClicked: {
                        confirm.close()
                        library.backend.removeVideos(library.checkedJobs)
                        library.managing = false
                    }
                }
            }
        }
    }
}
