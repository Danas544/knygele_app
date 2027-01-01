// the app: asks the service, keeps what the screens show, and says which screen that is
import QtQuick 2.0
import "Words.js" as W

Item {
    id: app
    property string base: "http://127.0.0.1:47200/api/"
    property bool tile: false                     // the half screen
    property bool onScreen: true
    signal fullScreenAsked()

    property color ink: "#f3f6f7"
    property color dim: "#a9b8c3"
    property color card: "#243340"
    property color pressed: "#3a5165"
    property color good: "#5fd39a"
    property color warm: "#f3c25b"
    property color late: "#ff8f73"
    property color blue: "#6bb3f7"

    property string version_: "0.4.0"             // as in app.conf; the service may still be the one of before an update
    property bool old_: st !== null && st.version !== version_
    property var cloud: null                      // how the copy online is
    property bool told: false                     // the owner was asked about a book found there, once in each run
    property var st: null                         // the service's state, null until it answers
    property var book: null                       // the records of one year
    property int today: W.today()
    property int silent: 0
    property string tab: "Jobs"
    property string page: ""                      // "" the tab; Thing, Done, Add, Which
    property string kind: ""                      // what the page is about
    property var back: []                         // the pages below it
    property var pad: null                        // a number is asked: { title, sub, mode, value, done }
    property var cal: null                        // a day is asked: { title, value, latest, done }
    property string toast: ""
    property bool skipped: false                  // the question about the car's number, also when that cannot be written
    property string dead: "Programa neatsako. Uždaryk ją ir atidaryk iš naujo."

    function item(k) { if (st) for (var i = 0; i < st.items.length; i++) if (st.items[i].k === k) return st.items[i]; return null }
    function colour(s) { return s === "over" ? late : s === "soon" ? warm : s === "fine" ? good : dim }
    function open(p, k) { back.push([page, kind]); kind = k || ""; page = p; if (tile) fullScreenAsked() }
    function close() { var b = back.pop(); page = b ? b[0] : ""; kind = b ? b[1] : "" }
    function home() { back = []; page = ""; kind = "" }
    function askKm(title, then) { pad = { title: title || "Kokia dabar rida?", sub: "Paliesk skaitmenį, nuo kurio taisai", mode: "drums", value: st ? st.km.now : 0, done: function (v) { readKm(v, then) } } }
    // a slip of the finger is asked about: far more than it can be, or less than it was
    function far(v, reckoned, then) {
        if (st && st.km.known && v > reckoned + 5000) sure = { text: "Tai " + W.km(v - reckoned) + " km daugiau, negu turėtų būti. Tikrai " + W.km(v) + " km?", yes: "Taip", done: then }
        else then()
    }
    function readKm(v, then) { far(v, st ? st.km.now : 0, function () { putKm(v, false, then) }) }
    function putKm(v, force, then) {
        send("km?km=" + v + "&day=" + today + (force ? "&force=1" : ""), function (r) {
            if (r && r.ok) { if (then) then(); else say("Rida įrašyta") }
            else if (r && r.error.indexOf("higher") >= 0) sure = { text: "Anksčiau įrašyta didesnė rida. Tikrai " + W.km(v) + " km?", yes: "Taip, taisyti", done: function () { putKm(v, true, then) } }
        }, true)
    }
    // the car's own number is only good together with the odometer of today
    function askVolvo() { if (st.km.day !== today) askKm("Pirma patikslink ridą", askLeft); else askLeft() }
    function askLeft() {
        pad = { title: "Kiek km iki serviso?", sub: "Kiek dabar rodo pats automobilis", mode: "number", unit: "km", value: 0, done: function (v) {
            cal = { title: "Kada buvo servisas?", value: 0, latest: today, skip: "Tiksliai nežinau", done: function (d) {
                send("volvo?left=" + v + "&today=" + today + "&day=" + d, function (r) { if (r && r.ok) say("Tepalams " + W.first(item("oil") || { state: "unset" })) }) } }
        } }
    }
    // how much the car will show until its service when the oil is due: both count from the same odometer
    function shownAtOil() { var o = item("oil"), s = item("service"); return o && s && o.byKm && s.byKm && (!o.byDay || o.days < o.left) ? s.leftKm - o.leftKm : -1 }      // only when the kilometres come before the day
    property var sure: null                       // a question: { text, yes, done }; with "one" only something to be read

    function request(method, path, done) {
        var xhr = new XMLHttpRequest()
        xhr.onreadystatechange = function () {
            if (xhr.readyState !== 4) return
            var o = null
            try { o = JSON.parse(xhr.responseText) } catch (e) { o = null }
            if (done) done(o)
        }
        xhr.open(method, base + path)
        xhr.send()
    }
    // done is called when the new state is there
    function send(path, done, quiet) {
        request("POST", path, function (r) {
            if (!r) say(dead)
            else if (!r.ok && !(quiet && r.error.indexOf("higher") >= 0)) say(W.error(r.error))
            poll(function () { if (done) done(r) })
        })
    }
    function poll(then) {
        today = W.today()
        request("GET", "state?today=" + today, function (s) {
            if (!s) { silent++; if (st && silent > 1) say(dead) }
            else { silent = 0; if (s.trouble !== "" && !sure) broken(s.trouble); if (!st || JSON.stringify(s) !== JSON.stringify(st)) { var old = st ? st.stamp : -1; st = s; if (book && old !== s.stamp) read(book.year) } }
            if (then) then()
        })
    }
    function broken(what) {
        sure = { one: true, yes: "Supratau", done: function () { request("POST", "seen") },
            text: what === "copy" ? "Knygelės failas buvo sugadintas. Atkurta ankstesnė kopija, gali trūkti paskutinio pakeitimo." : "Knygelės failas buvo sugadintas ir jo atkurti nepavyko. Knygelė pradėta iš naujo, senas failas paliktas šalia." }
    }
    function cloudAsk() {
        request("GET", "cloud?look=" + (page === "Cloud" ? 1 : 0), function (c) {
            if (!c) return
            if (cloud && c.taken > cloud.taken) say("Įrašai atnaujinti iš interneto")
            if (JSON.stringify(c) !== JSON.stringify(cloud)) cloud = c
            if (c.state === "found" && !told && !tile && page === "" && !pad && !cal && !sure) { told = true; open("Cloud") }
        })
    }
    function cloudDo(what, done) { request("POST", "cloud?do=" + what, function (r) { if (!r) say(dead); else if (!r.ok) say(W.error(r.error)); else if (done) done(); cloudAsk(); poll() }) }
    function read(year) { request("GET", "records?today=" + today + "&year=" + year, function (b) { if (b) book = b }) }
    function say(text) { toast = text; toastTime.restart() }

    onTabChanged: if (tab === "Costs") read(0)
    onPadChanged: if (pad) toast = ""             // never over the keys
    onCalChanged: if (cal) toast = ""
    onPageChanged: { if (page !== "") toast = ""; if (page === "Cloud") cloudAsk() }

    Timer { interval: app.st ? 5000 : 700; repeat: true; triggeredOnStart: true; running: app.onScreen; onTriggered: app.poll() }
    Timer { interval: app.page === "Cloud" ? 1500 : 5000; repeat: true; triggeredOnStart: true; running: app.onScreen && app.st !== null; onTriggered: app.cloudAsk() }
    Timer { id: toastTime; interval: 4500; onTriggered: app.toast = "" }

    Loader { id: main; anchors.fill: parent; visible: app.page === ""; source: !app.st ? "" : !app.st.km.known || (!app.skipped && !app.st.asked && app.st.records === 0 && app.item("oil").state === "unset") ? "Start.qml" : app.tile ? "Half.qml" : "Full.qml" }
    Loader { anchors.fill: parent; source: app.page === "" ? "" : app.page + ".qml" }
    Loader { anchors.fill: parent; source: app.cal ? "Cal.qml" : "" }
    Loader { anchors.fill: parent; source: app.pad ? "Pad.qml" : "" }

    Rectangle {                                   // a question over everything
        visible: app.sure !== null; anchors.fill: parent; color: "#d0121a21"
        MouseArea { anchors.fill: parent }
        Rectangle {
            anchors.centerIn: parent; width: parent.width - 80; height: ask.height + 150; radius: 24; color: app.card
            T { id: ask; x: 32; y: 32; width: parent.width - 64; wrapMode: Text.Wrap; kind: "head"; text: app.sure ? app.sure.text : "" }
            Btn { objectName: "sure:no"; visible: app.sure !== null && !app.sure.one; x: 32; anchors.bottom: parent.bottom; anchors.bottomMargin: 24; width: (parent.width - 80) / 2; label: "Ne"; onClicked: app.sure = null }
            Btn { objectName: "sure:yes"; anchors.right: parent.right; anchors.rightMargin: 32; anchors.bottom: parent.bottom; anchors.bottomMargin: 24; width: app.sure && app.sure.one ? parent.width - 64 : (parent.width - 80) / 2; kind: "fill"; label: app.sure ? app.sure.yes : ""; onClicked: { var f = app.sure.done; app.sure = null; f() } }
        }
    }
    T {
        visible: !app.st || app.old_; anchors.centerIn: parent; width: parent.width - 80; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.Wrap
        text: app.old_ ? "" : app.silent < 20 ? "Paleidžiama..." : app.dead
    }
    Rectangle {                                   // it takes no touches: what lies under it can be used at once
        visible: app.toast !== ""; anchors.horizontalCenter: parent.horizontalCenter; y: parent.height - height - (app.tile ? 12 : 108)
        width: Math.min(parent.width - 40, said.implicitWidth + 56); height: said.height + 32; radius: 16; color: "#f03a5165"
        T { id: said; anchors.centerIn: parent; width: Math.min(implicitWidth, app.width - 96); wrapMode: Text.Wrap; maximumLineCount: 3; horizontalAlignment: Text.AlignHCenter; text: app.toast }
    }
}
