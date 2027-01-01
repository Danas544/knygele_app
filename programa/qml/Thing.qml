// one thing that is due: what is left of both, when it was done, how often it is wanted
import QtQuick 2.0
import "Words.js" as W

Rectangle {
    id: p
    property string k: ""
    property var i: { var s = app.st; return k === "" ? null : app.item(k) }
    property bool known: i !== null && i.state !== "unset" && i.state !== "off"
    property var bars: p.known ? (p.i.byKm ? [["km", p.i.leftKm / Math.max(1, p.i.km), p.i.leftKm > 0 ? W.km(p.i.leftKm) + " km" : "0 km"]] : []).concat(p.i.byDay ? [["laikas", p.i.left / Math.max(1, p.i.lday && p.i.due > p.i.lday ? p.i.due - p.i.lday : 365), p.i.left > 0 ? W.span(p.i.left, p.i.guess && !p.i.turn) : "0 d."]] : []) : []
    property bool volvo: k === "oil" || k === "service"
    Component.onCompleted: k = app.kind
    function put(key, v) { app.send("item?k=" + k + "&key=" + key + "&value=" + v) }
    color: "#18222b"
    MouseArea { anchors.fill: parent }
    Flickable {
        anchors.fill: parent; contentHeight: Math.max(height, col.y + col.height + 24); boundsBehavior: Flickable.StopAtBounds
        Head { title: p.k === "" ? "" : W.NAMES[p.k]; sub: p.i ? W.every(p.i) : ""; onBack: app.close() }
        Column {
            id: col
            x: 24; y: 100; width: parent.width - 48; spacing: 12
            Rectangle {
                visible: p.known; width: parent.width; height: 130 + (p.i && p.i.byKm ? 38 : 0) + (p.i && p.i.byDay ? 38 : 0); radius: 22; color: app.card
                Text { x: 24; y: 18; font.pixelSize: 46; font.bold: true; color: p.i ? app.colour(p.i.state) : app.ink; text: p.known ? W.first(p.i).charAt(0).toUpperCase() + W.first(p.i).substr(1) : "" }
                T { x: 24; y: 76; width: parent.width - 48; text: p.known ? W.second(p.i, app.today) : "" }
                Column {
                    x: 24; y: 122; width: parent.width - 48
                    Repeater {
                        model: p.bars.length
                        Item {
                            property var b: p.bars[index] || ["", 0, ""]
                            width: parent.width; height: 38
                            T { width: 80; kind: "small"; text: parent.b[0] }
                            Rectangle { x: 80; y: 9; width: parent.width - 260; height: 10; radius: 5; color: "#111a21"; Rectangle { width: Math.max(10, parent.width * Math.min(1, Math.max(0, 1 - parent.parent.b[1]))); height: 10; radius: 5; color: app.colour(p.i.state) } }
                            T { anchors.right: parent.right; kind: "small"; color: app.ink; text: parent.b[2] }
                        }
                    }
                }
            }
            T { visible: !p.known && p.i !== null && p.k !== "erad" && p.k !== "gearbox"; width: parent.width; wrapMode: Text.Wrap; color: app.dim; maximumLineCount: 4
                text: !p.i ? "" : p.i.lday && !p.i.until ? "Nurodyk, kas kiek keisti. Tikslų skaičių rasi serviso knygelėje." : p.i.until ? "Nurodyk, iki kada galioja, arba užregistruok naują." : p.volvo ? "Įrašyk, kiek km automobilis rodo iki serviso, arba nurodyk, kada keista paskutinį kartą." : p.i.km || p.i.mo ? "Nurodyk, kada darytas paskutinį kartą." : "Nurodyk, kas kiek keisti, ir kada darytas paskutinį kartą. Tikslų skaičių rasi serviso knygelėje." }
            T { objectName: "what"; visible: text !== ""; width: parent.width; wrapMode: Text.Wrap; maximumLineCount: 4; color: app.dim; text: W.WHAT[p.k] || "" }
            T { visible: p.k === "oil" && p.known && p.i.leftKm > 0 && app.shownAtOil() > 0; width: parent.width; wrapMode: Text.Wrap; color: app.dim; text: "Tuo metu automobilis iki serviso rodys apie " + W.km(app.shownAtOil()) + " km." }
            Btn { objectName: "itemdone"; width: parent.width; height: 80; kind: p.known ? "fill" : "soft"; icon: "check"; label: p.k === "" ? "" : p.i && p.i.until ? "Užregistruoti naują" : "Atlikta"; onClicked: app.open("Done", p.k) }
            Row_ { objectName: "volvo"; visible: p.volvo; icon: "service"; title: "Automobilis rodo iki serviso"; faint: true; value: "Įrašyti"; onClicked: app.askVolvo() }
            Row_ { objectName: "until"; visible: p.i !== null && p.i.until; icon: "calendar"; title: "Galioja iki"; faint: !p.i || !p.i.due; value: p.i && p.i.due ? W.long_(p.i.due, 0) : "Nurodyti"
                onClicked: app.cal = { title: "Iki kada galioja?", value: p.i.due, done: function (d) { p.put("due", d) } } }
            Row_ { objectName: "lday"; visible: p.i !== null && !p.i.until; icon: "calendar"; title: "Paskutinį kartą"; faint: !p.i || !p.i.lday || p.i.guess; value: p.i && p.i.lday ? (p.i.guess ? "apie " : "") + W.long_(p.i.lday, 0) : "Nurodyti"
                onClicked: app.cal = { title: "Kada paskutinį kartą?", value: p.i.lday, latest: app.today, done: function (d) { p.put("lday", d) } } }
            Row_ { objectName: "lkm"; visible: p.i !== null && !p.i.until && !p.i.turn; icon: "jobs"; title: "Tada buvo rida"; faint: !p.i || !p.i.lkm || p.i.about; value: p.i && p.i.lkm ? (p.i.about ? "apie " : "") + W.km(p.i.lkm) + " km" : "Nurodyti"
                onClicked: app.pad = { title: "Kokia tada buvo rida?", sub: W.NAMES[p.k], mode: p.i.lkm ? "drums" : "number", unit: "km", value: p.i.lkm, done: function (v) { p.put("lkm", v) } } }
            Step { objectName: "km"; visible: p.i !== null && !p.i.until && !p.i.turn; title: "Kas kiek km"; value: p.i ? p.i.km : 0; shown: p.i && p.i.km ? W.km(p.i.km) + " km" : "Neskaičiuoti"; values: [0, 5000, 7500, 10000, 12000, 15000, 20000, 25000, 30000, 40000, 60000, 90000, 120000, 150000]; onPicked: p.put("km", to) }
            Step { objectName: "mo"; visible: p.i !== null && !p.i.turn; title: p.i && p.i.until ? "Paprastai galioja" : "Kas kiek laiko"; value: p.i ? p.i.mo : 0; shown: p.i && p.i.mo ? (p.i.mo % 12 ? p.i.mo + " mėn." : p.i.mo === 12 ? "Metai" : p.i.mo / 12 + " m.") : "Neskaičiuoti"; values: [0, 3, 6, 12, 18, 24, 36, 48, 60, 72, 96, 120]; onPicked: p.put("mo", to) }
        }
    }
}
