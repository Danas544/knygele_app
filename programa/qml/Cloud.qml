// the copy of the book in the owner's own private place online: how it is, and how to begin
import QtQuick 2.0
import "Words.js" as W

Rectangle {
    id: p
    property var c: app.cloud
    property string s: c ? c.state : ""
    property bool found: s === "found"
    property bool key: s !== "" && s !== "nokey"
    property int sign: c ? c.sign : 0            // 1: a code is on its way, 2: it is shown, 3: the repository is to be chosen
    property bool again: s === "badkey" || s === "norepo" || s === "nowrite"
    property bool making: false
    property var w: W.cloud(c)
    color: "#18222b"
    MouseArea { anchors.fill: parent }
    Head { id: head; title: "Kopija internete"; onBack: app.close() }
    Column {
        x: 24; y: head.height + 12; width: parent.width - 48; spacing: 18
        Rectangle {
            width: parent.width; height: words.height + 48; radius: 18; color: app.card
            Rectangle { x: 24; y: 34; width: 18; height: 18; radius: 9; color: p.w.tone === "good" ? app.good : p.w.tone === "warm" ? app.warm : p.w.tone === "late" ? app.late : app.dim }
            Column {
                id: words
                x: 62; y: 24; width: parent.width - 86; spacing: 10
                T { width: parent.width; wrapMode: Text.Wrap; kind: "head"; text: p.w.title }
                T { width: parent.width; wrapMode: Text.Wrap; visible: text !== ""; color: app.dim; text: p.w.text }
            }
        }
        Column {
            visible: p.found; width: parent.width; spacing: 14
            Btn { objectName: "restore"; visible: p.found && p.c.found.ok; width: parent.width; kind: "fill"; label: "Atkurti knygelę iš interneto"; onClicked: { if (p.c.empty) p.take(); else app.sure = { text: "Šio automobilio įrašus pakeis knygelė iš interneto. Tęsti?", yes: "Atkurti", done: p.take } } }
            Btn { objectName: "keep"; width: parent.width; label: p.c && p.c.empty ? "Pradėti naują knygelę" : "Palikti šio automobilio knygelę"; onClicked: app.sure = { text: "Kopiją internete pakeis šio automobilio knygelė. Tęsti?", yes: "Palikti šią", done: function () { app.cloudDo("keep", function () { app.close() }) } } }
        }
        Column {
            visible: p.s === "nokey" && !p.sign && !p.making; width: parent.width; spacing: 14
            Btn { objectName: "signin"; width: parent.width; kind: "fill"; label: "Prisijungti telefonu"; onClicked: app.cloudDo("signin") }
            Btn { objectName: "make"; width: parent.width; label: "Dar neturiu saugyklos"; onClicked: p.making = true }
        }
        Item {                                    // what to do on the phone, and the way there
            visible: p.sign > 0 || p.making; width: parent.width; height: Math.max(say.height, qr.height)
            Column {
                id: say
                width: parent.width - 284; spacing: 16
                T { objectName: "code"; visible: p.sign === 2; kind: "head"; font.pixelSize: 52; text: p.c ? p.c.code : "" }
                T { width: parent.width; wrapMode: Text.Wrap; text: p.making ? "Nuskenuok telefonu ir sukurk saugyklą. Ji turi likti privati (Private). Tada grįžk čia ir prisijunk." : p.sign === 2 ? "Nuskenuok telefonu, prisijunk prie GitHub ir įvesk šį kodą." : p.sign === 3 ? "Kodas priimtas. Nuskenuok dar kartą, pasirink „Only select repositories“ ir knygelės saugyklą. Jei jau pasirinkai, palauk." : "Ruošiamas kodas..." }
                T { width: parent.width; wrapMode: Text.Wrap; visible: text !== "" && !p.making; color: app.warm; text: W.why(p.c) }
                Btn { objectName: "cancel"; label: p.making ? "Jau sukūriau" : "Atšaukti"; onClicked: { if (p.making) p.making = false; else app.cloudDo("cancel") } }
            }
            Qr { id: qr; objectName: "qr"; anchors.right: parent.right; width: 264; visible: text !== ""; text: p.making ? "https://github.com/new?name=knygele-duomenys&visibility=private" : p.sign === 2 ? "https://github.com/login/device" : p.sign === 3 ? "https://github.com/apps/" + p.c.app + "/installations/new" : "" }
        }
        Switch_ { objectName: "cloud"; visible: p.key && !p.found && !p.sign; title: "Siųsti kopiją"; on: p.s !== "off"; onFlipped: app.cloudDo(on ? "off" : "on") }
        Row {
            visible: p.key && !p.found && !p.sign; spacing: 16
            Btn { objectName: "now"; visible: p.s !== "off" && p.s !== "ok" && !p.again; label: "Bandyti dabar"; busy: p.c !== null && p.c.busy; onClicked: app.cloudDo("now") }
            Btn { objectName: "signin2"; visible: p.again; kind: "fill"; label: "Prisijungti iš naujo"; onClicked: app.cloudDo("signin") }
            Btn { objectName: "forget"; label: "Atsijungti"; onClicked: app.sure = { text: "Automobilis nebesiųs kopijų. Kopija internete liks. Atsijungti?", yes: "Atsijungti", done: function () { app.cloudDo("forget") } } }
        }
        T { visible: p.key; width: parent.width; wrapMode: Text.Wrap; kind: "small"; text: p.c ? "Saugykla: " + p.c.repo : "" }
    }
    function take() { app.cloudDo("restore", function () { app.skipped = true; app.home(); app.say("Knygelė atkurta") }) }
}
