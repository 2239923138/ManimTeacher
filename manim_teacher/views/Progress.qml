import QtQuick
import QtQuick.Controls.Basic

Shell {
    id: win
    compact: true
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
                width: win.ok ? track.width : win.t.total ? track.width * win.t.done / win.t.total : track.width * .24
                Behavior on width {
                    NumberAnimation {
                        duration: 200
                    }
                }
                SequentialAnimation on x {
                    running: !win.ok && !win.failed && !win.t.total
                    loops: Animation.Infinite
                    onRunningChanged: if (!running)
                        fillBar.x = 0
                    NumberAnimation {
                        from: 0
                        to: track.width * .76
                        duration: 850
                        easing.type: Easing.InOutSine
                    }
                    NumberAnimation {
                        to: 0
                        duration: 850
                        easing.type: Easing.InOutSine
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
