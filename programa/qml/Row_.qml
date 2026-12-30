// a value that can be touched to change it
import QtQuick 2.0

Rectangle {
    id: r
    property string title: ""
    property string value: ""
    property string icon: ""
    property bool faint: false                    // not said yet, or only reckoned
    signal clicked()
    width: parent ? parent.width : 0; height: 80; radius: 18; color: tap.pressed ? app.pressed : app.card
    Ic { x: 20; anchors.verticalCenter: parent.verticalCenter; name: r.icon; size: 32; opacity: 0.8 }
    T { x: r.icon === "" ? 22 : 70; anchors.verticalCenter: parent.verticalCenter; color: app.dim; text: r.title }
    T { anchors.right: parent.right; anchors.rightMargin: 58; anchors.verticalCenter: parent.verticalCenter; kind: "head"; color: r.faint ? app.dim : app.ink; text: r.value }
    Ic { anchors.right: parent.right; anchors.rightMargin: 16; anchors.verticalCenter: parent.verticalCenter; name: "chevron_right"; size: 28; opacity: 0.6 }
    MouseArea { id: tap; objectName: r.objectName + ":tap"; anchors.fill: parent; onClicked: r.clicked() }
}
