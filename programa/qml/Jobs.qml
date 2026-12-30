// the odometer, and under it everything that is due, the most urgent first
import QtQuick 2.0
import "Words.js" as W

Item {
    id: p
    property var k: app.st.km
    property bool sure_: k.day === app.today
    Drums { id: drums; x: 24; y: 22; value: p.k.now }
    T { x: drums.x + drums.width + 14; y: 48; kind: "head"; color: app.dim; text: "km" }
    MouseArea { objectName: "odometer"; x: 0; y: 0; width: drums.width + 80; height: 146; onClicked: app.askKm() }
    T { x: 26; y: 104; kind: "small"; width: 470; text: p.sure_ ? "Rida patikslinta šiandien" : "Spėjama rida, tikslinta " + W.long_(p.k.day, app.today) }
    Btn { objectName: "which"; anchors.right: parent.right; anchors.rightMargin: 16; y: 20; kind: "icon"; icon: "settings"; onClicked: app.open("Which") }
    Btn { objectName: "right"; visible: !p.sure_; anchors.right: parent.right; anchors.rightMargin: 104; y: 22; label: "Teisinga"; onClicked: app.readKm(p.k.now) }

    Flickable {
        y: 146; width: parent.width; height: parent.height - y; clip: true; contentHeight: list.height + 16; boundsBehavior: Flickable.StopAtBounds
        Column {
            id: list
            x: 16; width: parent.width - 32; spacing: 10
            Repeater { model: app.st.items.length; Job { width: list.width; i: app.st.items[index] || null; visible: i !== null && i.state !== "off"; height: visible ? 104 : 0 } }
        }
    }
}
