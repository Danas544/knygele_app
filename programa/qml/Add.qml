// what to write down: things that come round again, and what is only paid for
import QtQuick 2.0
import "Words.js" as W

Rectangle {
    id: p
    property var jobs: { var o = [], i; for (i in W.NAMES) if (W.COSTS.indexOf(i) < 0) o.push(i); return o }
    color: "#18222b"
    MouseArea { anchors.fill: parent }
    Head { id: head; title: "Ką įrašyti?"; onBack: app.close() }
    Flickable {
        y: head.height; width: parent.width; height: parent.height - y; clip: true; contentHeight: col.height + 24; boundsBehavior: Flickable.StopAtBounds
        Column {
            id: col
            x: 24; width: parent.width - 48; spacing: 10
            T { height: 30; kind: "small"; text: "Išlaidos" }
            Grid { columns: 3; spacing: 10; Repeater { model: W.COSTS; delegate: tile } }
            T { height: 34; verticalAlignment: Text.AlignBottom; kind: "small"; text: "Darbai ir dokumentai" }
            Grid { columns: 3; spacing: 10; Repeater { model: p.jobs; delegate: tile } }
        }
    }
    Component {
        id: tile
        Rectangle {
            width: 226; height: 92; radius: 18; color: t.pressed ? app.pressed : app.card
            Ic { x: 14; anchors.verticalCenter: parent.verticalCenter; size: 34; name: modelData }
            T { x: 58; width: parent.width - 66; anchors.verticalCenter: parent.verticalCenter; font.pixelSize: 21; wrapMode: Text.Wrap; maximumLineCount: 2; text: W.NAMES[modelData] }
            MouseArea { id: t; objectName: "add:" + modelData; anchors.fill: parent; onClicked: app.open("Done", modelData) }
        }
    }
}
