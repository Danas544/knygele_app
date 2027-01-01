// which things are kept in the list, and how far the car goes in a year
import QtQuick 2.0
import "Words.js" as W

Rectangle {
    id: p
    property var all: { var o = [], i; for (i in W.NAMES) if (W.COSTS.indexOf(i) < 0) o.push(i); return o }
    color: "#18222b"
    MouseArea { anchors.fill: parent }
    Head { id: head; title: "Nustatymai"; onBack: app.close() }
    Flickable {
        y: head.height; width: parent.width; height: parent.height - y; clip: true; contentHeight: col.height + 24; boundsBehavior: Flickable.StopAtBounds
        Column {
            id: col
            x: 24; width: parent.width - 48
            Row_ { objectName: "cloud"; title: "Kopija internete"; value: W.cloud(app.cloud).brief; onClicked: app.open("Cloud") }
            Item { width: 1; height: 16 }
            T { x: 22; kind: "head"; height: 44; text: "Ką sekti" }
            Repeater { model: p.all; Switch_ { objectName: "on:" + modelData; width: col.width; icon: modelData; title: W.NAMES[modelData]; on: { var s = app.st, i = app.item(modelData); return i !== null && i.on } onFlipped: app.send("item?k=" + modelData + "&key=on&value=" + (on ? 0 : 1)) } }
            Step { objectName: "year"; title: "Per metus nuvažiuoji"; value: app.st ? app.st.km.year : 0; shown: W.km(value) + " km"; values: [5000, 7500, 10000, 12500, 15000, 17500, 20000, 25000, 30000, 35000, 40000, 50000, 60000, 80000]; onPicked: app.send("item?k=car&key=year&value=" + to) }
            T { x: 22; width: parent.width - 44; wrapMode: Text.Wrap; maximumLineCount: 5; kind: "small"; text: "Kai ridą įrašysi bent du kartus su dviejų savaičių tarpu, knygelė skaičiuos pagal tikrą vidurkį.\nKopija siunčiama tik į tavo paties saugyklą ir tik įdėjus savo raktą. Versija " + app.version_ }
        }
    }
}
