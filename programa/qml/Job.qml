// one thing that is due: how much is left, how much of its time is gone, and the tick that says it is done
import QtQuick 2.0
import "Words.js" as W

Rectangle {
    id: j
    property var i: null
    property color c: i ? app.colour(i.state) : app.dim
    property bool known: i !== null && i.state !== "unset"
    height: 104; radius: 20; color: tap.pressed ? app.pressed : app.card
    MouseArea { id: tap; objectName: "job:" + (j.i ? j.i.k : ""); anchors.fill: parent; onClicked: app.open("Thing", j.i.k) }
    Rectangle { x: 16; y: 18; width: 60; height: 60; radius: 30; color: "#111a21"; Ic { anchors.centerIn: parent; size: 34; name: j.i ? j.i.k : ""; opacity: j.known ? 1 : 0.6 } }
    T { x: 92; y: 13; kind: "head"; width: parent.width - 92 - 100 - left.width - 12; text: j.i ? W.NAMES[j.i.k] : "" }
    T { id: left; anchors.right: parent.right; anchors.rightMargin: 100; y: 13; kind: "head"; color: j.c; text: j.i && j.known ? W.first(j.i) : "" }
    T { x: 92; y: 46; kind: "small"; width: parent.width - 92 - 100; text: j.i ? W.second(j.i, app.today) : "" }
    Rectangle { visible: j.known; x: 92; y: 82; width: parent.width - 92 - 100; height: 8; radius: 4; color: "#111a21"
        Rectangle { width: Math.max(8, parent.width * (j.i ? j.i.used : 0) / 1000); height: 8; radius: 4; color: j.c; Behavior on width { NumberAnimation { duration: 400; easing.type: Easing.OutCubic } } } }
    Btn { objectName: "done:" + (j.i ? j.i.k : ""); visible: j.known; anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; kind: "icon"; color: down ? "#4c6a82" : "#364d60"; icon: "check"; onClicked: app.open("Done", j.i.k) }
    Ic { visible: !j.known; anchors.right: parent.right; anchors.rightMargin: 32; anchors.verticalCenter: parent.verticalCenter; name: "chevron_right"; opacity: 0.7 }
}
