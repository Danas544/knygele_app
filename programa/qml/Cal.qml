// a day of a calendar; the weeks begin on Monday
import QtQuick 2.0
import "Words.js" as W

Rectangle {
    id: c
    property var a: app.cal
    property int day: a && a.value ? a.value : app.today      // the month it opens with
    property int year: W.date(day).getUTCFullYear()
    property int month: W.date(day).getUTCMonth()
    property int one: W.dayOf(year, month, 1)
    property int lead: (W.date(one).getUTCDay() + 6) % 7
    property int days: W.dayOf(year, month + 1, 1) - one
    property int latest: a && a.latest ? a.latest : 0
    function go(n) { var m = year * 12 + month + n; if (m < 1990 * 12 || m > 2100 * 12) return; year = Math.floor(m / 12); month = m % 12 }
    color: "#18222b"
    MouseArea { anchors.fill: parent }
    Flickable {
        anchors.fill: parent; contentHeight: Math.max(height, c.a && c.a.skip ? 856 : 790); boundsBehavior: Flickable.StopAtBounds
        Head { title: c.a ? c.a.title : ""; onBack: app.cal = null }
        Item {
            y: 100; width: parent.width; height: 84
            Btn { objectName: "cal:-"; x: 24; kind: "icon"; color: down ? "#4c6a82" : app.card; icon: "chevron_left"; onClicked: c.go(-1) }
            Btn { objectName: "cal:+"; x: 268 + 104; kind: "icon"; color: down ? "#4c6a82" : app.card; icon: "chevron_right"; onClicked: c.go(1) }
            T { x: 96; width: 276; y: 20; horizontalAlignment: Text.AlignHCenter; kind: "title"; text: W.MONTHS[c.month] }
            Btn { objectName: "cal:--"; x: 474; kind: "icon"; color: down ? "#4c6a82" : app.card; icon: "chevron_left"; onClicked: c.go(-12) }
            Btn { objectName: "cal:++"; x: 652; kind: "icon"; color: down ? "#4c6a82" : app.card; icon: "chevron_right"; onClicked: c.go(12) }
            T { x: 546; width: 106; y: 20; horizontalAlignment: Text.AlignHCenter; kind: "title"; text: c.year }
        }
        Btn { objectName: "cal:skip"; visible: c.a !== null && c.a.skip !== undefined; x: 24; y: 776; width: parent.width - 48; label: c.a && c.a.skip ? c.a.skip : ""; onClicked: { var f = c.a.done; app.cal = null; f(0) } }
        Repeater { model: ["P", "A", "T", "K", "P", "Š", "S"]; T { x: 24 + index * 100; y: 200; width: 100; horizontalAlignment: Text.AlignHCenter; kind: "small"; text: modelData } }
        Repeater {
            model: 42
            Item {
                property int n: index - c.lead + 1
                property int d: c.one + n - 1
                property bool there: n >= 1 && n <= c.days
                property bool can: c.latest === 0 || d <= c.latest
                visible: there; x: 24 + (index % 7) * 100; y: 236 + Math.floor(index / 7) * 90; width: 100; height: 90
                Rectangle { anchors.centerIn: parent; width: 78; height: 78; radius: 39; color: c.a && parent.d === c.a.value ? app.blue : hit.pressed ? app.pressed : "transparent"; border.width: parent.d === app.today ? 2 : 0; border.color: app.blue }
                Text { anchors.centerIn: parent; text: parent.n; font.pixelSize: 32; font.bold: true; color: c.a && parent.d === c.a.value ? "#0d1f30" : app.ink; opacity: parent.can ? 1 : 0.3 }
                MouseArea { id: hit; objectName: parent.there ? "cal:" + parent.n : ""; anchors.fill: parent; enabled: parent.there && parent.can; onClicked: { var f = c.a.done, v = parent.d; app.cal = null; f(v) } }
            }
        }
    }
}
