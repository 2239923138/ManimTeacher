import QtQuick

Shell {
    id: win
    compact: true
    flags: Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowMinimizeButtonHint | Qt.WindowMaximizeButtonHint
    property bool dismissed: false
    property real zoom: .83
    property real alpha: 0
    Component.onCompleted: {
        contentItem.scale = Qt.binding(() => win.zoom)
        contentItem.opacity = Qt.binding(() => win.alpha)
        enter.start()
    }
    ParallelAnimation {
        id: enter
        NumberAnimation { target: win; property: "zoom"; to: 1; duration: 450; easing.type: Easing.OutBack; easing.overshoot: 2 }
        SequentialAnimation {
            NumberAnimation { target: win; property: "alpha"; to: 1; duration: 180 }
            ScriptAction { script: { win.ready = true; win.advance() } }
        }
    }
    onClosing: function(event) {
        if (dismissed) return
        event.accepted = false
        if (!leave.running) {
            enter.stop()
            leave.start()
        }
    }
    ParallelAnimation {
        id: leave
        NumberAnimation { target: win; property: "zoom"; to: .84; duration: 280; easing.type: Easing.InBack; easing.overshoot: 2 }
        SequentialAnimation {
            PauseAnimation { duration: 95 }
            NumberAnimation { target: win; property: "alpha"; to: 0; duration: 185 }
        }
        onFinished: {
            win.dismissed = true
            win.close()
        }
    }
    title: "ManimTeacher · 制作进度"
    height: Math.min(374, Screen.desktopAvailableHeight)
    minimumHeight: 330
    minimumWidth: 454

    // The producer never waits for us. Drain all completed steps before closing,
    // including jobs which finished before Qt created its first window.
    property var t: backend.task
    readonly property var steps: t.steps || []
    property bool ready: false
    property bool ok: false
    property bool failed: false
    property int cursor: 0
    property real turn: 0
    property real fill: 0
    readonly property bool behind: cursor < t.current
    readonly property var row: steps[cursor]
    readonly property bool counting: !!row && ["voicing", "rendering"].includes(row.key)
    readonly property int total: counting ? (behind || ok ? t.cues : t.total) || 0 : 0
    readonly property int done: behind || ok ? total : (t.done || 0)
    onTChanged: Qt.callLater(advance)

    function advance() {
        if (!ready || !row || finishStep.running || roll.running || ok || failed)
            return
        if (behind || t.state === "succeeded") {
            follow.stop()
            finishStep.start()
        } else if (t.state === "failed") {
            follow.stop()
            failed = true
        } else if (t.total) {
            const target = Math.min(1, t.done / t.total)
            if (target > fill && (!follow.running || target > follow.to)) {
                follow.to = target
                follow.restart()
            }
        }
    }
    NumberAnimation {
        id: follow
        target: win; property: "fill"; duration: 200
        easing.type: Easing.OutCubic
    }
    SequentialAnimation {
        id: finishStep
        NumberAnimation {
            target: win; property: "fill"; to: 1
            duration: 195
            easing.type: Easing.OutCubic
        }
        PauseAnimation { duration: 65 }
        onFinished: {
            if (win.behind)
                roll.start()
            else
                win.ok = true
        }
    }
    NumberAnimation {
        id: roll
        target: win; property: "turn"; from: 0; to: 1
        duration: 315
        easing.type: Easing.InOutCubic
        onFinished: {
            win.cursor++
            win.turn = 0
            win.fill = 0
            win.advance()
        }
    }
    Timer {
        running: win.ok || win.failed
        interval: win.ok ? 1660 : 4000
        onTriggered: win.close()
    }

    Item {
        parent: win.surface
        anchors.fill: parent
        Row {
            spacing: 9
            x: 26; y: 19
            Image {
                sourceSize.width: width
                sourceSize.height: height
                source: "mark.svg"
                width: 28; height: 28
            }
            Type {
                text: "ManimTeacher"
                font.family: "Segoe UI"
                size: 17
                strong: true
                anchors.verticalCenter: parent.verticalCenter
            }
        }

        ProgressRing {
            id: ring
            anchors.right: parent.right
            anchors.rightMargin: 28
            y: 64 + Math.max(0, parent.height - 280) * .18
            width: Math.min(86, parent.width * .166)
            value: win.ok ? 1 : win.row ? win.row.start + win.row.span * win.fill : 0
            complete: win.ok
            failed: win.failed
        }

        Item {
            id: drum
            x: 27; y: 52
            width: ring.x - x - 29
            height: parent.height - y - 66
            clip: true

            Repeater {
                model: win.steps.length
                delegate: Item {
                    id: section
                    required property int index
                    readonly property real distance: index - win.cursor - win.turn
                    readonly property real depth: Math.min(1, Math.abs(distance))
                    readonly property real emphasis: 1 - depth
                    readonly property bool current: index === win.cursor
                    readonly property real angle: distance * .86
                    width: drum.width
                    height: 58
                    y: (drum.height - height) / 2 + Math.sin(angle) * drum.height * .41
                    visible: Math.abs(distance) < 1.65
                    opacity: Math.max(0, 1 - .57 * Math.abs(distance))
                    scale: 1 - depth * .24
                    transform: Rotation {
                        origin.x: section.width / 2
                        origin.y: section.height / 2
                        axis { x: 1; y: 0; z: 0 }
                        angle: -section.distance * 29
                    }

                    Rectangle {
                        id: track
                        width: parent.width
                        height: 10
                        y: 2
                        radius: 5
                        color: "#dfe9e9"
                        opacity: section.emphasis
                        clip: true
                        Rectangle {
                            id: fillBar
                            objectName: section.current ? "progressFill" : ""
                            height: parent.height
                            radius: height / 2
                            color: win.failed ? "#bc6a5f" : "#4caa99"
                            width: parent.width * (section.current ? win.fill : 0)
                        }
                        // Sweep the empty track until the first unit, then only the fill.
                        Item {
                            x: 3
                            height: parent.height
                            width: Math.max(0, (fillBar.width || track.width) - 6)
                            clip: true
                            visible: section.current && !win.ok && !win.failed
                            Rectangle {
                                id: shine
                                objectName: section.current ? "progressShine" : ""
                                height: parent.height
                                width: Math.min(100, parent.width * .7)
                                property real phase: 0
                                x: phase * (parent.width + width) - width
                                gradient: Gradient {
                                    orientation: Gradient.Horizontal
                                    GradientStop { position: 0; color: "#00ffffff" }
                                    GradientStop { position: .6; color: "#dcffffff" }
                                    GradientStop { position: 1; color: "#00ffffff" }
                                }
                                NumberAnimation on phase {
                                    running: shine.visible
                                    from: 0; to: 1
                                    duration: 1400
                                    loops: Animation.Infinite
                                }
                            }
                        }
                    }
                    Type {
                        id: stageTitle
                        anchors.horizontalCenter: parent.horizontalCenter
                        anchors.horizontalCenterOffset: -Math.max(0, (implicitWidth + count.width * 2 + 12 - parent.width) / 2) * count.opacity
                        y: (parent.height - height) / 2 + section.emphasis * 10
                        size: 22
                        strong: true
                        color: section.current && win.failed ? "#ac4f44" : "#233b40"
                        text: win.steps[section.index]?.label || ""
                    }
                    Type {
                        id: count
                        anchors.right: parent.right
                        anchors.verticalCenter: stageTitle.verticalCenter
                        opacity: section.current && win.total ? section.emphasis : 0
                        size: 14
                        color: "#42786e"
                        text: win.done + " / " + win.total + " 段"
                    }
                }
            }
        }

        Type {
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 38
            x: 27
            width: parent.width - 148
            size: 15
            text: (win.t.title || win.t.project || "项目") + "    ·    " + (win.t.elapsed || 0) + " 秒"
            color: "#425d64"
        }
        Type {
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 15
            x: 27
            width: parent.width - 148
            size: 14
            text: win.ok ? "已保存到成片目录" : win.failed ? "制作未完成，请查看任务日志" : "隐藏窗口后继续制作"
            color: win.failed ? "#ac4f44" : "#6b8186"
        }
        ActionButton {
            anchors.bottom: parent.bottom
            anchors.right: parent.right
            anchors.bottomMargin: 19
            anchors.rightMargin: 27
            text: win.ok || win.failed ? "关闭" : "隐藏"
            onClicked: win.close()
        }
    }
}
