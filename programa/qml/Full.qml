// full screen: the tab, and at the bottom the way to the others with the button for writing down between them
import QtQuick 2.0

Item {
    Loader { width: parent.width; height: parent.height - 92; source: app.tab + ".qml" }
    Rectangle {
        anchors.bottom: parent.bottom; width: parent.width; height: 92; color: "#111a21"
        Repeater {
            model: 2
            Item {
                property var t: [["Jobs", "jobs", "Darbai"], ["Costs", "costs", "Išlaidos"]][index]
                property bool on: app.tab === t[0]
                x: index * (parent.width - width); width: 230; height: parent.height
                Rectangle { anchors.horizontalCenter: parent.horizontalCenter; y: 10; width: 84; height: 40; radius: 20; color: parent.on ? "#2f5f8c" : touch.pressed ? app.pressed : "transparent"; Behavior on color { ColorAnimation { duration: 160 } } }
                Ic { anchors.horizontalCenter: parent.horizontalCenter; y: 14; size: 32; name: parent.t[1]; opacity: parent.on ? 1 : 0.65 }
                T { anchors.horizontalCenter: parent.horizontalCenter; y: 54; kind: "small"; color: parent.on ? app.ink : app.dim; font.bold: parent.on; text: parent.t[2] }
                MouseArea { id: touch; objectName: "tab:" + parent.t[0]; anchors.fill: parent; onClicked: app.tab = parent.t[0] }
            }
        }
        Btn { objectName: "add"; anchors.centerIn: parent; width: 260; height: 68; kind: "fill"; label: "+  Įrašyti"; onClicked: app.open("Add") }
    }
}
