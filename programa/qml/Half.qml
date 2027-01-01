// the half screen: the odometer, the way to the full screen, and the three most urgent
import QtQuick 2.0

Item {
    Drums { id: drums; x: 20; y: 12; high: 50; value: app.st.km.now }
    T { x: drums.x + drums.width + 10; y: 26; kind: "small"; text: app.st.km.day === app.today ? "km" : "km, spėjama" }
    MouseArea { objectName: "odometer"; width: drums.width + 60; height: 70; onClicked: { app.fullScreenAsked(); app.askKm() } }
    Btn { id: full; objectName: "full"; anchors.right: parent.right; anchors.rightMargin: 12; y: 1; kind: "icon"; icon: "fullscreen"; iconSize: 44; onClicked: app.fullScreenAsked() }
    Btn { objectName: "add"; anchors.right: full.left; anchors.rightMargin: 6; y: 6; height: 62; kind: "fill"; label: "+  Įrašyti"; onClicked: app.open("Add") }
    Column {
        id: list
        x: 16; y: 76; width: parent.width - 32; spacing: 3
        Repeater { model: 3; Job { width: list.width; i: app.st.items[index] && app.st.items[index].state !== "off" ? app.st.items[index] : null; visible: i !== null } }
    }
}
