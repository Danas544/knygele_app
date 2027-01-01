// something was done or paid for: the day and the kilometres are filled in already, the price can be left out
import QtQuick 2.0
import "Words.js" as W

Rectangle {
    id: f
    property string k: ""
    property var i: null
    property bool cost: i === null
    property int day: app.today
    property int km: 0                            // typed; 0: as reckoned for that day
    property int reckoned: app.st.km.now
    onDayChanged: app.request("GET", "at?day=" + day + "&today=" + app.today, function (r) { if (r) reckoned = r.km })
    property int cents: 0
    property int due: 0                           // chosen; 0: the months below
    property int months: 12
    property bool oil: true
    property bool filters: k === "oil" || k === "service"      // changed on the same occasion, as often as not
    property bool cabin: false
    property bool air: false
    function kept(what) { var x = app.item(what); return x !== null && x.on }
    property bool hasKm: !cost || k === "repair" || k === "parts"
    property bool busy: false
    Component.onCompleted: {
        k = app.kind; i = app.item(k); months = i && i.mo ? i.mo : 12; cabin = kept("cabin"); air = kept("air")
        if (cost) askPrice()
    }
    function askPrice() { app.pad = { title: "Kiek kainavo?", sub: W.NAMES[k], mode: "money", value: 0, empty: !cost, done: function (v) { cents = v } } }
    function save() {
        var q = "done?k=" + k + "&day=" + day + "&ct=" + cents
        if (hasKm) q += "&km=" + (km || reckoned) + "&sure=" + (km ? 1 : 0)
        if (i && i.until) q += "&due=" + (due || W.until(k, day, months))
        if (filters) q += "&with=" + ((k === "service" && oil ? 1 : 0) + (cabin ? 2 : 0) + (air ? 4 : 0))
        busy = true
        app.send(q, function (r) { busy = false; if (r && r.ok) { app.home(); app.say(cost ? "Įrašyta: " + W.NAMES[f.k] + ", " + W.money(f.cents) : "Įrašyta. " + W.NAMES[f.k] + (app.item(f.k).state === "unset" ? "" : ": " + W.first(app.item(f.k)))) } })
    }
    color: "#18222b"
    MouseArea { anchors.fill: parent }
    Flickable {
        anchors.fill: parent; contentHeight: Math.max(height, form.y + form.height + 20); boundsBehavior: Flickable.StopAtBounds
        Head { title: f.cost ? W.NAMES[f.k] || "" : W.DONE[f.k] || ""; onBack: app.close() }
        Column {
            id: form
            x: 24; y: 100; width: parent.width - 48; spacing: 14
            Bar { width: parent.width; high: 72; names: ["Šiandien", "Vakar", f.day < app.today - 1 ? W.long_(f.day, app.today) : "Kita diena"]; tags: ["day:0", "day:1", "day:2"]; chosen: f.day === app.today ? 0 : f.day === app.today - 1 ? 1 : 2
                onPicked: { if (which < 2) f.day = app.today - which; else app.cal = { title: "Kada?", value: f.day, latest: app.today, done: function (d) { f.day = d } } } }
            Row_ { objectName: "km"; visible: f.hasKm; icon: "service"; title: "Rida"; faint: !f.km; value: (f.km ? "" : "apie ") + W.km(f.km || f.reckoned) + " km"
                onClicked: app.pad = { title: "Kokia buvo rida?", sub: "Paliesk skaitmenį, nuo kurio taisai", mode: "drums", value: f.km || f.reckoned, done: function (v) { app.far(v, f.reckoned, function () { f.km = v }) } } }
            Row_ { objectName: "price"; icon: "costs"; title: "Kaina"; faint: !f.cents; value: f.cents ? W.money(f.cents) : f.cost ? "Įrašyk" : "Nebūtina"; onClicked: f.askPrice() }
            Row_ { objectName: "due"; visible: f.i !== null && f.i.until; icon: "calendar"; title: "Galioja iki"; value: W.long_(f.due || W.until(f.k, f.day, f.months), 0)
                onClicked: app.cal = { title: "Iki kada galioja?", value: f.due || W.until(f.k, f.day, f.months), done: function (d) { f.due = d } } }
            Bar { visible: f.i !== null && f.i.until; width: parent.width; high: 64; names: ["6 mėn.", "Metai", "2 metai"]; tags: ["mo:6", "mo:12", "mo:24"]; chosen: f.due ? -1 : f.months === 6 ? 0 : f.months === 12 ? 1 : f.months === 24 ? 2 : -1; onPicked: { f.due = 0; f.months = [6, 12, 24][which] } }
            Switch_ { objectName: "withoil"; visible: f.k === "service"; icon: "oil"; title: "Kartu pakeisti ir tepalai"; on: f.oil; onFlipped: f.oil = !f.oil }
            Switch_ { objectName: "withcabin"; visible: f.filters; icon: "cabin"; title: "Kartu salono filtras"; on: f.cabin; onFlipped: f.cabin = !f.cabin }
            Switch_ { objectName: "withair"; visible: f.filters; icon: "air"; title: "Kartu variklio oro filtras"; on: f.air; onFlipped: f.air = !f.air }
            Item { width: 1; height: 8 }
            Btn { objectName: "save"; width: parent.width; height: 88; kind: "fill"; label: "Įrašyti"; on: !f.busy && (!f.cost || f.cents > 0); onClicked: f.save() }
        }
    }
}
