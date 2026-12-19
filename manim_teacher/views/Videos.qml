import QtQuick

Column {
    id: library
    required property var backend
    property var selected: ({})
    property string category: "all"
    readonly property var entries: backend.moviesList.filter(r => category === "all" || category === r.quality)
    Component.onCompleted: backend.refreshVideos()

    Sheet {
        width: parent.width
        height: 54
        SelectBox {
            id: filter
            objectName: "videoFilter"
            anchors.verticalCenter: parent.verticalCenter
            options: [["all", "全部"], ["preview", "预览"], ["final", "成品"]]
            value: library.category
            onPicked: choice => library.category = choice
        }
        Type {
            anchors.left: filter.right
            anchors.leftMargin: 14
            anchors.verticalCenter: parent.verticalCenter
            color: "#60797a"
            text: library.entries.length + " 个版本"
        }
        ActionButton {
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            glyph: "refresh"
            text: "刷新"
            quiet: true
            onClicked: library.backend.refreshVideos()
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
            height: width < 660 ? 126 : 92
            property string edition: modelData.quality === "preview" ? "预览" : "成品"
            Column {
                y: entry.width < 660 ? 12 : 19
                width: entry.width < 660 ? entry.width : controls.x - 10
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
                        text: entry.modelData.project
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
                ActionButton {
                    objectName: "delete_" + entry.modelData.job
                    quiet: true
                    text: "删除"
                    ink: "#b14442"
                    onClicked: {
                        library.selected = entry.modelData
                        confirm.open()
                    }
                }
            }
        }
    }
    SoftDialog {
        id: produce
        title: "制作成品 · 1080p 60 帧"
        contentItem: Column {
            spacing: 14
            Type {
                width: 440
                strong: true
                text: (library.selected.project || "") + "  ·  " + (library.selected.date || "")
            }
            Type {
                width: 440
                wrapMode: Text.Wrap
                text: "使用当前工程的代码、讲稿和素材，沿用该预览的配音和字幕设置。若工程有修改，成品会包含这些变化。"
            }
            Row {
                anchors.right: parent.right
                spacing: 10
                ActionButton { text: "取消"; onClicked: produce.close() }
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
        title: "将这个版本移入回收站？"
        contentItem: Column {
            spacing: 14
            Type {
                width: 440
                strong: true
                text: (library.selected.project || "") + "  ·  " + (library.selected.date || "")
            }
            Type {
                width: 440
                wrapMode: Text.Wrap
                color: "#52696c"
                text: "将移走本版成片、无声视频、字幕、配音和清单。源码、素材、制作记录和其他版本都会保留。"
            }
            Row {
                anchors.right: parent.right
                spacing: 10
                ActionButton { text: "取消"; onClicked: confirm.close() }
                ActionButton {
                    objectName: "confirmDelete"
                    text: "移入回收站"
                    ink: "#b14442"
                    onClicked: {
                        confirm.close()
                        library.backend.video(library.selected.job, "remove")
                    }
                }
            }
        }
    }
}
