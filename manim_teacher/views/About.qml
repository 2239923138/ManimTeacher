import QtQuick

Column {
    id: root
    required property var backend
    spacing: 0
    readonly property var tones: ["#509f96", "#ae96cd", "#7eb7db", "#e5a271", "#8092ce", "#edcb7d", "#b6c7c8"]
    readonly property real total: backend.space.reduce(function (s, e) {
        return s + e.size;
    }, 0)
    function units(bytes) {
        let i = 0;
        while (bytes >= 1024 && i < 4) {
            bytes /= 1024;
            i++;
        }
        return bytes.toFixed(i === 0 ? 0 : 2) + " " + ["B", "KiB", "MiB", "GiB", "TiB"][i];
    }
    Sheet {
        width: parent.width
        height: 105
        Column {
            x: 0
            anchors.verticalCenter: parent.verticalCenter
            spacing: 6
            Type {
                text: "ManimTeacher"
                font.family: "Segoe UI"
                strong: true
                size: 23
            }
            Type {
                text: "本地教学动画工具    /    Qt " + root.backend.qtVersion
                size: 15
                color: "#607a82"
            }
        }
        ActionButton {
            anchors.verticalCenter: parent.verticalCenter
            anchors.right: parent.right
            anchors.rightMargin: 0
            text: "GitHub"
            glyph: "arrow"
            onClicked: Qt.openUrlExternally("https://github.com/2239923138/ManimTeacher")
        }
    }
    Sheet {
        width: parent.width
        height: 375
        Type {
            x: 0
            y: 21
            text: "磁盘资源占用"
            size: 19
            strong: true
        }
        ActionButton {
            objectName: "clearCache"
            anchors.right: refresh.left
            anchors.rightMargin: 10
            y: 14
            enabled: !root.backend.busy
            text: root.backend.busy === "clear-cache" ? "清理中…" : "清除缓存"
            onClicked: clearDialog.open()
        }
        ActionButton {
            id: refresh
            anchors.right: parent.right
            anchors.rightMargin: 0
            y: 14
            quiet: true
            text: "刷新"
            glyph: "refresh"
            onClicked: root.backend.scan()
        }
        Item {
            id: chart
            x: 0
            y: 67
            width: parent.width * .43
            height: 248
            Canvas {
                id: canvas
                anchors.centerIn: parent
                width: Math.min(parent.width - 8, 226)
                height: width
                property real reveal: 0
                onRevealChanged: requestPaint()
                onWidthChanged: requestPaint()
                Connections {
                    target: root.backend
                    function onDiskChanged() {
                        sweep.restart();
                    }
                }
                NumberAnimation {
                    id: sweep
                    target: canvas
                    property: "reveal"
                    from: 0
                    to: 1
                    duration: 620
                    easing.type: Easing.OutCubic
                }
                Component.onCompleted: sweep.start()
                onPaint: {
                    let c = getContext("2d"), r = width * .5, a = -Math.PI / 2;
                    c.reset();
                    c.lineWidth = r * .27;
                    c.strokeStyle = "#e2ecec";
                    c.beginPath();
                    c.arc(r, r, r * .83, 0, 2 * Math.PI);
                    c.stroke();
                    if (!root.total)
                        return;
                    root.backend.space.forEach(function (item, i) {
                        let angle = item.size * 2 * Math.PI * reveal / root.total;
                        if (angle > 0) {
                            c.beginPath();
                            c.strokeStyle = root.tones[i];
                            c.arc(r, r, r * .83, a, a + angle - Math.min(.018, angle * .07));
                            c.stroke();
                        }
                        a += angle;
                    });
                }
            }
            Column {
                anchors.centerIn: parent
                spacing: 4
                Type {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: root.total ? root.units(root.total) : "统计中"
                    strong: true
                    size: chart.width > 232 ? 22 : 17
                }
                Type {
                    anchors.horizontalCenter: parent.horizontalCenter
                    text: "本地总计"
                    size: 15
                    color: "#6c8388"
                }
            }
        }
        Column {
            x: chart.width + 30
            width: parent.width - x
            y: 74
            spacing: 10
            Repeater {
                model: root.backend.space
                Item {
                    required property var modelData
                    required property int index
                    width: parent.width
                    height: 24
                    Rectangle {
                        width: 11
                        height: 11
                        radius: 4
                        anchors.verticalCenter: parent.verticalCenter
                        color: root.tones[parent.index]
                    }
                    Type {
                        x: 19
                        text: parent.modelData.name
                        size: 16
                    }
                    Type {
                        anchors.right: parent.right
                        anchors.rightMargin: 68
                        text: root.units(parent.modelData.size)
                        size: 15
                        color: "#637780"
                    }
                    Type {
                        anchors.right: parent.right
                        size: 15
                        strong: true
                        property real share: root.total ? 100 * parent.modelData.size / root.total : 0
                        text: share > 0 && share < 0.1 ? "<0.1%" : share.toFixed(1) + "%"
                    }
                }
            }
        }
        Type {
            x: 0
            y: 325
            width: parent.width
            size: 15
            color: "#667e86"
            text: "缓存包含依赖安装包和逐句配音。硬链接会使实际释放空间小于统计值。"
        }
    }
    SoftDialog {
        id: clearDialog
        title: "清除本地缓存？"
        contentItem: Column {
            spacing: 16
            Type {
                width: 430
                wrapMode: Text.Wrap
                text: "清除本项目的 uv 安装缓存和逐句配音缓存。下次安装依赖可能需要重新下载，配音也需要重新合成。保留运行环境、语音模型、工程和视频。"
            }
            Row {
                anchors.right: parent.right
                spacing: 10
                ActionButton { text: "取消"; onClicked: clearDialog.close() }
                ActionButton {
                    objectName: "confirmClear"
                    text: "确认清除"
                    ink: "#b14442"
                    onClicked: {
                        clearDialog.close()
                        root.backend.run("clear-cache")
                    }
                }
            }
        }
    }
}
