import QtQuick

Text {
    property int size: 16
    property bool strong: false
    font.family: "Microsoft YaHei"
    font.pixelSize: size
    font.weight: strong ? Font.DemiBold : Font.Normal
    color: "#242a2d"
    textFormat: Text.PlainText
    renderType: Text.QtRendering
    font.hintingPreference: Font.PreferNoHinting
    elide: Text.ElideRight
    verticalAlignment: Text.AlignVCenter
}
