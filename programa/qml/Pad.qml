// a number, with keys as big as they can be. "drums": the odometer, typed over from the digit that is marked;
// "number": from nothing; "money": with a comma
import QtQuick 2.0
import "Words.js" as W

Rectangle {
    id: p
    property var a: app.pad
    property string mode: a ? a.mode : ""
    property string typed: ""
    property int drums_: a ? a.value : 0
    property int at: 2                            // the thousands: what is before them is mostly right
    property bool ok: mode === "drums" ? drums_ > 0 : mode === "money" ? cents() > 0 || (a && a.empty === true) : typed !== ""
    function cents() { var s = typed.split(","); return s[0] === "" && s.length < 2 ? 0 : Number(s[0] || 0) * 100 + Number(((s[1] || "") + "00").substr(0, 2)) }
    function key(k) {
        if (mode === "drums") {
            if (k === "<") { at = Math.max(0, at - 1); return }
            if (at > 5) return
            var s = ("000000" + drums_).slice(-6)
            drums_ = Number(s.substr(0, at) + k + s.substr(at + 1)); at++
            return
        }
        if (k === "<") { typed = typed.substr(0, typed.length - 1); return }
        if (k === ",") { if (typed.indexOf(",") < 0) typed = (typed === "" ? "0" : typed) + ","; return }
        var c = typed.indexOf(",")
        if (c >= 0 ? typed.length - c > 2 : typed.length >= (mode === "money" ? 5 : 6)) return
        typed = typed === "0" ? k : typed + k
    }
    function finish() { var f = a.done, v = mode === "drums" ? drums_ : mode === "money" ? cents() : Number(typed); app.pad = null; f(v) }
    color: "#18222b"
    MouseArea { anchors.fill: parent }
    Flickable {
        anchors.fill: parent; contentHeight: Math.max(height, 800); boundsBehavior: Flickable.StopAtBounds
        Head { title: p.a ? p.a.title : ""; sub: p.a && p.a.sub ? p.a.sub : ""; onBack: app.pad = null }
        Drums { visible: p.mode === "drums"; anchors.horizontalCenter: parent.horizontalCenter; y: 116; high: 104; live: true; value: p.drums_; at: Math.min(p.at, 6); onTouched: p.at = which }
        Text { visible: p.mode !== "drums"; anchors.horizontalCenter: parent.horizontalCenter; y: 124; font.pixelSize: 76; font.bold: true; color: p.typed === "" ? "#50626f" : app.ink
            text: (p.typed === "" ? "0" : p.mode === "money" ? p.typed : W.km(Number(p.typed))) + " " + (p.mode === "money" ? "€" : p.a && p.a.unit ? p.a.unit : "") }
        Grid {
            id: keys
            anchors.horizontalCenter: parent.horizontalCenter; y: 252; columns: 3; spacing: 12
            Repeater {
                model: ["1", "2", "3", "4", "5", "6", "7", "8", "9", p.mode === "money" ? "," : "", "0", "<"]
                Rectangle {
                    width: 220; height: 94; radius: 18; color: modelData === "" ? "transparent" : t.pressed ? "#4c6a82" : app.card
                    Text { visible: modelData !== "<"; anchors.centerIn: parent; text: modelData; color: app.ink; font.pixelSize: 40; font.bold: true }
                    Ic { visible: modelData === "<"; anchors.centerIn: parent; size: 40; name: "backspace" }
                    MouseArea { id: t; objectName: "pad:" + modelData; anchors.fill: parent; enabled: modelData !== ""; onClicked: p.key(modelData) }
                }
            }
        }
        Btn { objectName: "pad:ok"; anchors.horizontalCenter: parent.horizontalCenter; y: 696; width: 684; height: 84; kind: "fill"; label: "Gerai"; on: p.ok; onClicked: p.finish() }
    }
}
