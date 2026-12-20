import QtQuick
import QtQuick.Shapes

Item {
    id: ring
    required property real value
    required property bool complete
    required property bool failed
    property real morph: 0
    property real stroke: 0
    property real reveal: 0
    readonly property color ink: failed ? "#b6574b" : "#26877c"
    readonly property real radius: width / 2 - 4
    objectName: "overallProgress"
    height: width

    SequentialAnimation {
        running: ring.complete
        PauseAnimation { duration: 100 }
        NumberAnimation {
            target: ring; property: "morph"; to: 1; duration: 220
            easing.type: Easing.InOutCubic
        }
        NumberAnimation {
            target: ring; property: "stroke"; to: 1; duration: 320
            easing.type: Easing.InOutQuad
        }
        NumberAnimation {
            target: ring; property: "reveal"; to: 1; duration: 230
            easing.type: Easing.OutCubic
        }
    }
    Item {
        anchors.fill: parent
        scale: 1 - .1 * ring.morph + .055 * Math.sin(Math.PI * ring.stroke)
        Rectangle {
            anchors.fill: parent
            anchors.margins: 1
            radius: width / 2
            border.color: "#e0eeec"
            border.width: 6
            color: "transparent"
            opacity: 1 - ring.morph
        }
        Shape {
            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer
            visible: ring.value > 0
            ShapePath {
                fillColor: "transparent"
                strokeColor: ring.ink
                strokeWidth: 6 - ring.morph * 1.5
                capStyle: ShapePath.RoundCap
                PathAngleArc {
                    centerX: ring.width / 2; centerY: ring.height / 2
                    radiusX: ring.radius; radiusY: ring.radius
                    startAngle: -90
                    sweepAngle: 360 * ring.value
                }
            }
        }
        Type {
            anchors.centerIn: parent
            strong: true
            color: ring.ink
            size: Math.round(ring.width * .236)
            text: (ring.complete ? 100 : Math.min(99, Math.floor(ring.value * 100))) + "%"
            opacity: 1 - ring.morph
            scale: 1 - .35 * ring.morph
        }
        Shape {
            anchors.fill: parent
            preferredRendererType: Shape.CurveRenderer
            visible: ring.stroke > 0
            ShapePath {
                fillColor: "transparent"
                strokeColor: ring.ink
                strokeWidth: 5
                capStyle: ShapePath.RoundCap
                joinStyle: ShapePath.RoundJoin
                startX: ring.width * .29; startY: ring.height * .51
                PathLine {
                    x: ring.width * (.29 + .14 * Math.min(1, ring.stroke * 3))
                    y: ring.height * (.51 + .14 * Math.min(1, ring.stroke * 3))
                }
                PathLine {
                    relativeX: ring.width * .28 * Math.max(0, ring.stroke * 1.5 - .5)
                    relativeY: -ring.height * .3 * Math.max(0, ring.stroke * 1.5 - .5)
                }
            }
        }
    }
    Type {
        anchors.horizontalCenter: parent.horizontalCenter
        y: ring.height + 3 + (1 - ring.reveal) * 8
        strong: true
        size: 16
        color: ring.ink
        text: "完成"
        opacity: ring.reveal
    }
}
