import QtQuick
import QtQuick.Controls.Basic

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
        NumberAnimation { target: win; property: "alpha"; to: 1; duration: 180 }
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
    Timer {
        running: win.ok || win.failed
        interval: win.ok ? 1200 : 4000
        onTriggered: win.close()
    }
    title: "ManimTeacher · 制作进度"
    property var t: backend.task
    property bool ok: t.state === "succeeded"
    property bool failed: t.state === "failed"
    Item {
        parent: win.surface
        anchors.fill: parent
        anchors.margins: 27
        Row {
            spacing: 9
            y: -7
            Image {
                sourceSize.width: width
                sourceSize.height: height
                source: "mark.svg"
                width: 28
                height: 28
            }
            Type {
                text: "ManimTeacher"
                font.family: "Segoe UI"
                size: 17
                strong: true
                anchors.verticalCenter: parent.verticalCenter
            }
        }
        Type {
            y: parent.height * .24
            size: 23
            strong: true
            text: win.ok ? "制作完成" : win.failed ? "制作未完成" : win.t.label || "准备制作"
        }
        Type {
            anchors.right: parent.right
            y: parent.height * .24 + 5
            size: 16
            color: "#42786e"
            text: win.ok ? "100%" : win.t.total ? win.t.done + " / " + win.t.total + " 段" : ""
        }
        Rectangle {
            id: track
            width: parent.width
            height: 10
            radius: 5
            y: parent.height * .51
            color: "#dfe9e9"
            clip: true
            Rectangle {
                id: fillBar
                objectName: "progressFill"
                height: parent.height
                radius: height / 2
                color: "#4caa99"
                visible: !win.failed
                // Keep the same left edge during preparation and post-production.
                readonly property real fraction: {
                    if (win.ok) return 1
                    if (["timing", "subtitling", "composing", "publishing"].includes(win.t.state)) return .96
                    if (win.t.state === "rendering" && win.t.total)
                        return Math.max(.04, Math.min(.96, win.t.done / win.t.total))
                    return .04
                }
                width: track.width * fraction
                Behavior on width {
                    NumberAnimation { duration: 230; easing.type: Easing.OutCubic }
                }
                Item {
                    anchors.fill: parent
                    anchors.leftMargin: 3
                    anchors.rightMargin: 3
                    clip: true
                    visible: !win.ok && !win.failed
                    Rectangle {
                        id: shine
                        objectName: "progressShine"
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
                            from: 0
                            to: 1
                            duration: 1400
                            loops: Animation.Infinite
                        }
                    }
                }
            }
        }
        Type {
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 14
            width: parent.width - 100
            size: 15
            text: (win.t.project || "项目") + "    ·    " + (win.t.elapsed || 0) + " 秒"
            color: "#425d64"
        }
        Type {
            anchors.bottom: parent.bottom
            anchors.bottomMargin: -9
            width: parent.width - 100
            size: 14
            color: "#6b8186"
            text: win.ok ? "已保存到成片目录" : win.failed ? "请查看任务日志" : "隐藏窗口后继续制作"
        }
        ActionButton {
            anchors.bottom: parent.bottom
            anchors.right: parent.right
            text: win.ok || win.failed ? "关闭" : "隐藏"
            onClicked: win.close()
        }
    }
}
