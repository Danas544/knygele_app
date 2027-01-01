// what the car has cost in a year: by month, by kind, and every record
import QtQuick 2.0
import "Words.js" as W

Item {
    id: p
    property var b: app.book
    property bool none: b === null || b.last === 0
    property int most: { var m = 1, i; if (b) for (i = 0; i < 12; i++) m = Math.max(m, b.months[i]); return m }
    property int picked: -1                       // a month, or all
    property var rows: { var o = [], i; if (b) for (i = 0; i < b.items.length; i++) if (picked < 0 || W.date(b.items[i].day).getUTCMonth() === picked) o.push(b.items[i]); return o }
    onBChanged: if (b && picked >= 0 && !b.months[picked]) picked = -1

    T { visible: p.none; anchors.centerIn: parent; width: parent.width - 120; wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter; color: app.dim; text: "Išlaidų dar nėra. Spausk „Įrašyti“ ir pasirink, už ką mokėjai." }
    Flickable {
        visible: !p.none; anchors.fill: parent; clip: true; contentHeight: col.height + 24; boundsBehavior: Flickable.StopAtBounds
        Column {
            id: col
            x: 24; width: parent.width - 48; spacing: 8
            Item {
                width: parent.width; height: 104
                Text { y: 24; font.pixelSize: 52; font.bold: true; color: app.ink; text: p.b ? W.money(p.picked < 0 ? p.b.total : p.b.months[p.picked]) : "" }
                Btn { objectName: "year:-"; anchors.right: parent.right; anchors.rightMargin: 172; y: 20; kind: "icon"; icon: "chevron_left"; on: p.b !== null && p.b.year > p.b.first; onClicked: { p.picked = -1; app.read(p.b.year - 1) } }
                T { anchors.right: parent.right; anchors.rightMargin: 72; width: 100; horizontalAlignment: Text.AlignHCenter; y: 38; kind: "head"; text: p.b ? p.b.year : "" }
                Btn { objectName: "year:+"; anchors.right: parent.right; y: 20; kind: "icon"; icon: "chevron_right"; on: p.b !== null && p.b.year < p.b.last; onClicked: { p.picked = -1; app.read(p.b.year + 1) } }
            }
            Item {
                width: parent.width; height: 178
                Repeater {
                    model: 12
                    Item {
                        property int v: p.b ? p.b.months[index] : 0
                        x: index * col.width / 12; width: col.width / 12; height: 178
                        Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: 140 - height; width: 40; height: parent.v ? Math.max(6, 132 * parent.v / p.most) : 3; radius: Math.min(8, height / 2); color: !parent.v ? "#33475a" : p.picked < 0 || p.picked === index ? app.blue : "#36597c" }
                        T { anchors.horizontalCenter: parent.horizontalCenter; y: 148; kind: "small"; color: p.picked === index ? app.ink : app.dim; text: W.SHORT[index] }
                        MouseArea { objectName: "month:" + index; anchors.fill: parent; enabled: parent.v > 0; onClicked: p.picked = p.picked === index ? -1 : index }
                    }
                }
            }
            Repeater {
                model: p.b && p.picked < 0 ? p.b.kinds.length : 0
                Item {
                    property var k: p.b.kinds[index] || null
                    visible: k !== null && k.ct > 0; width: col.width; height: visible ? 40 : 0
                    T { y: 6; width: 190; text: parent.k ? W.NAMES[parent.k.k] : "" }
                    Rectangle { x: 196; y: 15; height: 12; radius: 6; width: Math.max(12, (parent.width - 196 - 170) * (parent.k && p.b.total ? parent.k.ct / Math.max(1, p.b.kinds[0].ct) : 0)); color: "#3f7fb8" }
                    T { anchors.right: parent.right; y: 6; text: parent.k ? W.money(parent.k.ct) : "" }
                }
            }
            Rectangle {
                objectName: "burnt"; visible: p.b !== null && p.picked < 0 && (p.b.use > 0 || p.b.saved > 0); width: col.width; height: visible ? 92 : 0; radius: 18; color: app.card
                T { x: 20; y: 12; width: parent.width / 2 - 30; kind: "head"; text: p.b && p.b.use ? W.tenths(p.b.use) + " l/100 km" : "Dar nežinoma" }
                T { x: 20; y: 52; width: parent.width / 2 - 30; kind: "small"; text: p.b && p.b.use ? "tikros, per " + W.km(p.b.over) + " km" : "sąnaudos, nuo bako iki bako" }
                T { x: parent.width / 2 + 10; y: 12; width: parent.width / 2 - 30; kind: "head"; color: app.good; text: p.b ? W.money(p.b.saved) : "" }
                T { x: parent.width / 2 + 10; y: 52; width: parent.width / 2 - 30; kind: "small"; text: "sutaupyta su nuolaidomis" }
            }
            T { height: 44; verticalAlignment: Text.AlignBottom; kind: "small"; text: p.picked < 0 ? "Visi įrašai" : W.MONTHS[p.picked] }
            Repeater {
                model: p.rows.length
                Rectangle {
                    property var r: p.rows[index] || null
                    width: col.width; height: 76; radius: 18; color: app.card
                    Ic { x: 18; anchors.verticalCenter: parent.verticalCenter; name: parent.r ? parent.r.k : "" }
                    T { x: 66; y: 9; width: 340; text: parent.r ? W.NAMES[parent.r.k] + (parent.r.use ? ", " + W.tenths(parent.r.use) + " l/100 km" : "") : "" }
                    T { x: 66; y: 40; width: 340; kind: "small"; text: parent.r ? W.long_(parent.r.day, app.today) + (parent.r.typed ? ", " + W.km(parent.r.typed) + " km netinka" : parent.r.km ? ", " + (parent.r.about ? "apie " : "") + W.km(parent.r.km) + " km" : "") + (parent.r.ml ? ", " + (parent.r.ml / 1000).toFixed(1).replace(".", ",") + " l" : "") : "" }
                    T { anchors.right: parent.right; anchors.rightMargin: 88; anchors.verticalCenter: parent.verticalCenter; kind: "head"; text: parent.r && parent.r.ct ? W.money(parent.r.ct) : "" }
                    Btn { objectName: "remove:" + index; anchors.right: parent.right; anchors.rightMargin: 4; anchors.verticalCenter: parent.verticalCenter; kind: "icon"; icon: "bin"; iconSize: 28
                        onClicked: { var r = parent.r; app.sure = { text: "Ištrinti įrašą „" + W.NAMES[r.k] + "“, " + W.long_(r.day, app.today) + "?", yes: "Ištrinti", done: function () { app.send("remove?id=" + r.id, function (a) { if (a && a.ok) app.say("Ištrinta") }) } } } }
                }
            }
        }
    }
}
