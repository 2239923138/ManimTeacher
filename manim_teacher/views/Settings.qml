import QtQuick
import QtQuick.Controls.Basic

Shell {
    id: win
    title: "ManimTeacher · 管理中心"
    readonly property var pages: ["视频管理", "用户偏好", "资源包", "语音", "关于"]
    readonly property var notes: ["按生成时间排列，最新版本在前。", "设置制作时的默认选项。对话中的临时要求优先。", "查看已安装的资源，右键单击资源可管理本地文件。", "展开语音引擎，选择语音包和参考语气。", "查看应用信息和本地存储空间。"]
    property int pageIndex: 0
    property bool leaving: false
    property int navWidth: surface.width < 910 ? 185 : 222
    function go(i) {
        if (pageIndex === i)
            return;
        pageIndex = i;
        scroll.contentY = 0;
        fade.restart();
        if (i === 4)
            backend.scan();
    }
    onClosing: function (ev) {
        if (backend.dirty && !leaving) {
            ev.accepted = false;
            confirmExit.open();
        }
    }
    SoftDialog {
        id: confirmExit
        title: "是否保存对偏好的修改？"
        contentItem: Row {
            spacing: 10
            ActionButton {
                text: "取消"
                onClicked: confirmExit.close()
            }
            ActionButton {
                text: "放弃修改"
                onClicked: {
                    win.leaving = true;
                    win.close();
                }
            }
            ActionButton {
                text: "保存并关闭"
                primary: true
                onClicked: if (win.backend.save())
                    win.close()
            }
        }
    }
    Rectangle {
        parent: win.surface
        width: win.navWidth
        height: parent.height
        radius: win.surface.radius
        color: "#f3f6f6"
        Rectangle {
            anchors.right: parent.right
            width: 18
            height: parent.height
            color: parent.color
        }
        Rectangle {
            anchors.right: parent.right
            width: 1
            height: parent.height
            color: "#e6ebeb"
        }
        Row {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 31
            spacing: 8
            Image {
                sourceSize.width: width
                sourceSize.height: height
                source: "mark.svg"
                width: win.navWidth > 200 ? 37 : 30
                height: width
            }
            Type {
                text: "ManimTeacher"
                font.family: "Segoe UI"
                size: win.navWidth > 200 ? 19 : 17
                strong: true
                anchors.verticalCenter: parent.verticalCenter
            }
        }
        Column {
            y: 112
            width: parent.width - 1
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 0
            Repeater {
                model: win.pages
                AbstractButton {
                    id: nav
                    required property int index
                    required property string modelData
                    property bool here: index === win.pageIndex
                    objectName: "nav" + index
                    text: modelData
                    width: parent.width
                    height: 54
                    onClicked: win.go(index)
                    background: Rectangle {
                        color: nav.here ? "#e0efec" : "transparent"
                        border.color: nav.visualFocus ? "#57a496" : "transparent"
                        Rectangle {
                            width: 3
                            height: nav.here ? parent.height : 0
                            anchors.verticalCenter: parent.verticalCenter
                            color: "#288579"
                            Behavior on height {
                                NumberAnimation {
                                    duration: 150
                                }
                            }
                        }
                    }
                    contentItem: Type {
                        text: nav.text
                        leftPadding: 32
                        size: 17
                        strong: nav.here
                        color: nav.here ? "#126f65" : "#414b50"
                    }
                    HoverHandler {
                        cursorShape: Qt.PointingHandCursor
                    }
                }
            }
        }
    }
    Item {
        parent: win.surface
        anchors.fill: parent
        anchors.leftMargin: win.navWidth
        property int inset: width < 680 ? 26 : 44
        Type {
            x: parent.inset
            y: 36
            size: 28
            strong: true
            text: win.pages[win.pageIndex]
        }
        Type {
            x: parent.inset
            y: 84
            size: 16
            color: "#686f73"
            text: win.notes[win.pageIndex]
            width: parent.width - 2 * x
        }
        Flickable {
            id: scroll
            anchors.fill: parent
            anchors.leftMargin: parent.inset - 8
            anchors.rightMargin: parent.inset - 8
            anchors.topMargin: 124
            anchors.bottomMargin: bottom.visible ? 88 : 20
            clip: true
            contentWidth: width
            contentHeight: loader.height + 22
            boundsBehavior: Flickable.StopAtBounds
            ScrollBar.vertical: ScrollBar {
                width: 7
            }
            Loader {
                id: loader
                x: 8
                y: 8
                width: scroll.width - 16
                sourceComponent: [videos, defaults, resources, sound, about][win.pageIndex]
                ParallelAnimation {
                    id: fade
                    NumberAnimation {
                        target: loader
                        property: "opacity"
                        from: 0.3
                        to: 1
                        duration: 170
                    }
                    NumberAnimation {
                        target: loader
                        property: "y"
                        from: 17
                        to: 8
                        duration: 210
                        easing.type: Easing.OutCubic
                    }
                }
            }
        }
        Item {
            id: bottom
            anchors.bottom: parent.bottom
            width: parent.width
            height: 84
            visible: win.pageIndex === 1 || win.pageIndex === 3 || win.backend.dirty
            Rectangle {
                width: parent.width - 2 * parent.parent.inset
                anchors.horizontalCenter: parent.horizontalCenter
                height: 1
                color: "#1e47656c"
            }
            Row {
                x: parent.parent.inset
                anchors.verticalCenter: parent.verticalCenter
                spacing: 9
                Rectangle {
                    width: 8
                    height: 8
                    radius: 4
                    color: win.backend.dirty ? "#d9a05e" : "#64aa95"
                    anchors.verticalCenter: parent.verticalCenter
                }
                Type {
                    text: win.backend.dirty ? "有未保存的修改" : "设置已保存"
                    size: 14
                    color: "#60797a"
                }
            }
            Row {
                anchors.verticalCenter: parent.verticalCenter
                anchors.right: parent.right
                anchors.rightMargin: parent.parent.inset
                spacing: 12
                ActionButton {
                    text: "恢复默认"

                    quiet: true
                    onClicked: win.backend.reset()
                }
                ActionButton {
                    objectName: "save"
                    text: "保存设置"
                    primary: true
                    enabled: win.backend.dirty
                    onClicked: win.backend.save()
                }
            }
        }
    }
    Component {
        id: videos
        Videos {
            backend: win.backend
            scrollOffset: scroll.contentY
        }
    }
    Component {
        id: defaults
        Column {
            Repeater {
                model: [
                    ["teaching", "讲解准备", "根据你的基础补充讲解，最多提问两轮。", [["adaptive", "按需提问"], ["direct", "直接制作"], ["script", "只写文案"]]],
                    ["voice", "讲解配音", "选择是否为视频生成中文配音。", [["ask", "每次询问"], ["off", "仅字幕"], ["on", "字幕和配音"]]],
                    ["subtitles", "字幕形式", "外挂字幕可在播放器中单独开关。", [["external", "外挂 ASS"], ["burn", "烧录到视频"]]],
                    ["progress", "制作进度窗", "显示当前制作阶段，任务完成后自动关闭。", [[true, "显示"], [false, "不显示"]]],
                    ["keep_preview", "成品制作成功后", "删除时，预览和中间文件会移入回收站。", [[true, "保留预览"], [false, "删除预览"]]]
                ]
                Column {
                    required property int index
                    required property var modelData
                    width: parent.width
                    Sheet {
                        visible: parent.index === 0 || parent.index === 2
                        width: parent.width
                        height: parent.index === 0 ? 44 : 68
                        Type {
                            anchors.bottom: parent.bottom
                            anchors.bottomMargin: 13
                            text: parent.parent.index === 0 ? "讲解设置" : "视频输出"
                            size: 18
                            strong: true
                        }
                    }
                    Choice {
                        width: parent.width
                        height: 72
                        spec: parent.modelData
                        backend: win.backend
                    }
                }
            }
        }
    }
    Component {
        id: resources
        Packs {
            backend: win.backend
        }
    }
    Component {
        id: sound
        Voices {
            backend: win.backend
        }
    }
    Component {
        id: about
        About {
            backend: win.backend
        }
    }
}
