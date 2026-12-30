// yes or no
import QtQuick 2.0

Item {
    id: s
    property string title: ""
    property string icon: ""
    property bool on: false
    signal flipped()
    width: parent ? parent.width : 0; height: 70
    Ic { x: 20; anchors.verticalCenter: parent.verticalCenter; name: s.icon; size: 32; opacity: 0.8 }
    T { x: s.icon === "" ? 22 : 70; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 220; text: s.title }
    Rectangle {
        anchors.right: parent.right; anchors.rightMargin: 14; anchors.verticalCenter: parent.verticalCenter; width: 88; height: 48; radius: 24; color: s.on ? "#3f9d70" : "#111a21"; border.width: 2; border.color: s.on ? app.good : "#50626f"
        Behavior on color { ColorAnimation { duration: 150 } }
        Rectangle { x: s.on ? 44 : 6; y: 6; width: 36; height: 36; radius: 18; color: app.ink; Behavior on x { NumberAnimation { duration: 150 } } }
    }
    MouseArea { objectName: s.objectName + ":flip"; anchors.fill: parent; onClicked: s.flipped() }
}
