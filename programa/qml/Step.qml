// a number to set with - and +
import QtQuick 2.0

Item {
    id: c
    property string title: ""
    property string shown: ""
    property int value: 0
    property var values: []
    signal picked(int to)
    function next(by) { var i; if (by > 0) { for (i = 0; i < values.length; i++) if (values[i] > value) return values[i] } else for (i = values.length - 1; i >= 0; i--) if (values[i] < value) return values[i]; return -1 }
    width: parent ? parent.width : 0; height: 76
    T { x: 22; anchors.verticalCenter: parent.verticalCenter; width: parent.width - 440; color: app.dim; text: c.title }
    Btn { objectName: c.objectName + ":-"; x: parent.width - 400; anchors.verticalCenter: parent.verticalCenter; width: 92; label: "\u2212"; on: c.next(-1) >= 0; onClicked: c.picked(c.next(-1)) }
    T { x: parent.width - 304; width: 208; horizontalAlignment: Text.AlignHCenter; anchors.verticalCenter: parent.verticalCenter; kind: "head"; text: c.shown }
    Btn { objectName: c.objectName + ":+"; x: parent.width - 92; anchors.verticalCenter: parent.verticalCenter; width: 92; label: "+"; on: c.next(1) >= 0; onClicked: c.picked(c.next(1)) }
}
