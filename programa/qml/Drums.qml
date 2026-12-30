// the odometer, as the drums of an old one: six digits, the thousands apart; "at" is the one that is typed next
import QtQuick 2.0

Row {
    id: r
    property int value: 0
    property int at: -1
    property int high: 72
    property bool live: false                     // the digits can be touched one by one
    signal touched(int which)
    property string text: ("000000" + value).slice(-6)
    property int lead: Math.max(0, 6 - ("" + value).length)      // zeros in front are dark
    spacing: 4
    Repeater {
        model: 6
        Item {
            width: r.high * 0.68 + (index === 2 ? 12 : 0); height: r.high
            Rectangle {
                width: r.high * 0.68; height: r.high; radius: 9; clip: true; color: "#0d151b"
                border.width: index === r.at ? 3 : 1; border.color: index === r.at ? app.blue : "#3b4f5f"
                Rectangle { x: 1; y: 1; width: parent.width - 2; height: parent.height / 2 - 1; radius: 8; color: "#14212b" }
                Text { id: d; anchors.centerIn: parent; text: r.text.charAt(index); font.pixelSize: r.high * 0.68; font.bold: true; color: index < r.lead && r.at < 0 ? "#50626f" : app.ink }
                Rectangle { y: parent.height / 2; width: parent.width; height: 1; color: "#900d151b" }
            }
            MouseArea { objectName: "drum:" + index; anchors.fill: parent; enabled: r.live; onClicked: r.touched(index) }
        }
    }
}
