// the copy of the book in the owner's own private place online: how it is, and how to begin
import QtQuick 2.0
import "Words.js" as W

Rectangle {
    id: p
    property var c: app.cloud
    property string s: c ? c.state : ""
    property bool found: s === "found"
    property bool key: s !== "" && s !== "nokey"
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
            visible: p.s === "nokey"; width: parent.width; spacing: 14
            Repeater {
                model: ["GitHub paskyroje susikurk privačią saugyklą ir raktą tik jai.", "USB atmintuke padėk failą knygele-raktas.txt su eilutėmis „saugykla = vardas/saugykla“ ir „raktas = ...“.", "Įkišk USB į automobilį ir palauk šiame lange."]
                Item {
                    width: parent.width; height: step.height
                    T { x: 20; kind: "head"; color: app.blue; text: index + 1 }
                    T { id: step; x: 62; width: parent.width - 80; wrapMode: Text.Wrap; text: modelData }
                }
            }
        }
        Switch_ { objectName: "cloud"; visible: p.key && !p.found; title: "Siųsti kopiją"; on: p.s !== "off"; onFlipped: app.cloudDo(on ? "off" : "on") }
        Row {
            visible: p.key && !p.found; spacing: 16
            Btn { objectName: "now"; visible: p.s !== "off" && p.s !== "ok"; label: "Bandyti dabar"; busy: p.c !== null && p.c.busy; onClicked: app.cloudDo("now") }
            Btn { objectName: "forget"; label: "Pašalinti raktą"; onClicked: app.sure = { text: "Automobilis nebesiųs kopijų. Kopija internete liks. Pašalinti raktą?", yes: "Pašalinti", done: function () { app.cloudDo("forget") } } }
        }
        T { visible: p.key; width: parent.width; wrapMode: Text.Wrap; kind: "small"; text: p.c ? "Saugykla: " + p.c.repo : "" }
    }
    function take() { app.cloudDo("restore", function () { app.skipped = true; app.home(); app.say("Knygelė atkurta") }) }
}
