// the first two questions: the odometer, and what the car shows until its service
import QtQuick 2.0
import "Words.js" as W

Item {
    id: s
    property bool one: !app.st.km.known
    Column {
        x: 40; y: app.tile ? 16 : 90; width: parent.width - 80; spacing: app.tile ? 14 : 28
        T { width: parent.width; wrapMode: Text.Wrap; kind: "title"; text: s.one ? "Kokia dabar automobilio rida?" : "Kiek km automobilis rodo iki serviso?" }
        Drums { visible: !s.one && !app.tile; value: app.st.km.now }
        T { width: parent.width; wrapMode: Text.Wrap; color: app.dim; maximumLineCount: 6
            text: s.one ? "Ją matai ekrane už vairo. Įrašyk vieną kartą, toliau knygelė skaičiuos pati pagal tai, kiek nuvažiuoji." : "Automobilis skaičiuoja nuo 30\u00a0000 km, o tepalus keisi kas 15\u00a0000 km arba kas metus. Kai jis rodys 15\u00a0000, knygelė sakys, kad tepalams jau laikas." }
        Row {
            spacing: 16
            Btn { objectName: "start"; kind: "fill"; label: "Įrašyti"; width: 260; onClicked: { if (app.tile) app.fullScreenAsked(); if (s.one) app.pad = { title: "Automobilio rida", sub: "Įrašyk visus skaitmenis", mode: "number", unit: "km", value: 0, done: function (v) { app.readKm(v) } }; else app.askVolvo() } }
            Btn { objectName: "skip"; visible: !s.one; label: "Nežinau"; width: 200; onClicked: { app.skipped = true; app.send("item?k=car&key=asked&value=1") } }
            Btn { objectName: "fromcloud"; visible: s.one; label: "Turiu kopiją internete"; onClicked: app.open("Cloud") }
        }
    }
}
