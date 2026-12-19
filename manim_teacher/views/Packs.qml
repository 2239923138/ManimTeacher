import QtQuick
import QtQuick.Controls.Basic

Column {
    id: root
    required property var backend
    property var selected: ({})
    property var choices: []
    function units(n) {
        if (n < 1024)
            return n + " B";
        return n < 1048576 ? (n / 1024).toFixed(1) + " KiB" : (n / 1048576).toFixed(1) + " MiB";
    }
    component ResourceRow: Sheet {
        id: row
        required property var entry
        objectName: "pack_" + entry.key
        width: parent.width
        height: 90
        interactive: true
        Column {
            anchors.verticalCenter: parent.verticalCenter
            spacing: 6
            width: parent.width - 100
            Type {
                text: row.entry.title
                size: 17
                strong: true
            }
            Type {
                text: row.entry.description
                size: 15
                width: parent.width
                color: "#646e73"
                wrapMode: Text.Wrap
            }
        }
        Type {
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            text: root.units(row.entry.size)
            color: "#626b71"
        }
        TapHandler {
            acceptedButtons: Qt.RightButton
            onTapped: function (point) {
                root.selected = row.entry;
                context.popup(row, point.position.x, point.position.y);
            }
        }
        TapHandler {
            onDoubleTapped: root.backend.resource(row.entry.key, "open")
        }
    }
    Sheet {
        width: parent.width
        height: 44
        Type {
            text: "基础资源"
            size: 18
            strong: true
        }
    }
    ResourceRow {
        entry: ({
                key: "base",
                title: "IP 教学示例",
                description: "包含跨网段通信第一跳的板书场景和中文讲稿。",
                size: root.backend.baseSize
            })
    }
    Sheet {
        width: parent.width
        height: 72
        Type {
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 13
            text: "附加资源"
            size: 18
            strong: true
        }
        ActionButton {
            objectName: "fetchResources"
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 7
            anchors.right: parent.right
            text: root.backend.transferring ? "正在下载…" : "安装资源"
            enabled: !root.backend.transferring
            onClicked: root.backend.fetchPack("")
        }
    }
    Repeater {
        model: root.backend.packs
        ResourceRow {
            required property var modelData
            entry: modelData
        }
    }
    Type {
        visible: root.backend.packs.length === 0
        topPadding: 24
        text: "尚未安装附加资源。"
        color: "#687378"
    }
    Connections {
        target: root.backend
        function onCatalogReady(items) {
            root.choices = items;
            catalog.open();
        }
    }
    SoftDialog {
        id: catalog
        title: "从 GitHub 安装资源"
        Column {
            width: 458
            Type {
                text: "2239923138 / ManimTeacher  ·  codex/resources"
                color: "#637177"
                size: 15
                bottomPadding: 12
            }
            Repeater {
                model: root.choices
                Sheet {
                    id: online
                    required property var modelData
                    width: 458
                    height: 88
                    Column {
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 7
                        Type {
                            text: online.modelData.title + "    " + root.units(online.modelData.size)
                            strong: true
                        }
                        Type {
                            text: online.modelData.description
                            color: "#667178"
                            size: 15
                        }
                    }
                    ActionButton {
                        objectName: "download_" + online.modelData.key
                        text: "安装"
                        anchors.right: parent.right
                        anchors.verticalCenter: parent.verticalCenter
                        onClicked: {
                            catalog.close();
                            root.backend.fetchPack(online.modelData.key);
                        }
                    }
                }
            }
            ActionButton {
                anchors.right: parent.right
                text: "关闭"
                quiet: true
                onClicked: catalog.close()
            }
        }
    }
    SoftMenu {
        id: context
        MenuItem {
            text: "打开所在文件夹"
            onTriggered: root.backend.resource(root.selected.key, "open")
        }
        MenuItem {
            text: "复制路径"
            onTriggered: root.backend.resource(root.selected.key, "copy")
        }
        MenuItem {
            objectName: "uninstall"
            text: root.selected.key === "base" ? "内置资源不可卸载" : "卸载资源"
            enabled: root.selected.key !== "base" && !root.backend.transferring
            onTriggered: confirm.open()
        }
    }
    SoftDialog {
        id: confirm
        title: "卸载「" + (root.selected.title || "") + "」？"
        Column {
            spacing: 18
            Type {
                text: "将删除本地资源文件。已导出的视频仍可播放。"
            }
            Row {
                anchors.right: parent.right
                spacing: 10
                ActionButton {
                    text: "取消"
                    onClicked: confirm.close()
                }
                ActionButton {
                    text: "确认卸载"
                    objectName: "confirmUninstall"
                    primary: true
                    onClicked: {
                        confirm.close();
                        root.backend.resource(root.selected.key, "remove");
                    }
                }
            }
        }
    }
}
