// the words of the app: names, days, sizes, and what the service says, in Lithuanian
.pragma library

var NAMES = { oil: "Tepalai", service: "Servisas", ta: "Techninė apžiūra", tpvca: "Draudimas", kasko: "Kasko", tyres: "Padangos", brakes: "Stabdžiai", fluid: "Stabdžių skystis", cabin: "Salono filtras", air: "Oro filtras",
    plugs: "Žvakės", belt: "Diržas", battery: "Akumuliatorius", repair: "Remontas", parts: "Dalys", wash: "Plovykla", fuel: "Kuras", parking: "Stovėjimas", tax: "Mokesčiai", other: "Kita" }
// what the page for writing it down is called
var DONE = { oil: "Pakeisti tepalai", service: "Atliktas servisas", ta: "Praeita apžiūra", tpvca: "Naujas draudimas", kasko: "Naujas kasko", tyres: "Pakeistos padangos", brakes: "Pakeisti stabdžiai", fluid: "Pakeistas skystis",
    cabin: "Pakeistas filtras", air: "Pakeistas filtras", plugs: "Pakeistos žvakės", belt: "Pakeistas diržas", battery: "Naujas akumuliatorius" }
var COSTS = ["fuel", "wash", "parking", "repair", "parts", "tax", "other"]
var MONTHS = ["Sausis", "Vasaris", "Kovas", "Balandis", "Gegužė", "Birželis", "Liepa", "Rugpjūtis", "Rugsėjis", "Spalis", "Lapkritis", "Gruodis"]
var SHORT = ["Sau", "Vas", "Kov", "Bal", "Geg", "Bir", "Lie", "Rgp", "Rgs", "Spa", "Lap", "Grd"]
var OF = ["sausio", "vasario", "kovo", "balandžio", "gegužės", "birželio", "liepos", "rugpjūčio", "rugsėjo", "spalio", "lapkričio", "gruodžio"]

function date(day) { return new Date(day * 86400000) }              // read it with getUTC...: a day has no hour and no zone
function dayOf(y, m, d) { return Math.round(Date.UTC(y, m, d) / 86400000) }
function today() { var n = new Date(); return dayOf(n.getFullYear(), n.getMonth(), n.getDate()) }
function addMonths(day, n) { var d = date(day), m = d.getUTCMonth() + n, last = new Date(Date.UTC(d.getUTCFullYear(), m + 1, 0)).getUTCDate(); return dayOf(d.getUTCFullYear(), m, Math.min(d.getUTCDate(), last)) }
function long_(day, now) { var d = date(day); return (d.getUTCFullYear() !== date(now).getUTCFullYear() ? d.getUTCFullYear() + " m. " : "") + OF[d.getUTCMonth()] + " " + d.getUTCDate() + " d." }

function km(n) { var s = "" + Math.abs(n), out = ""; while (s.length > 3) { out = "\u00a0" + s.substr(s.length - 3) + out; s = s.substr(0, s.length - 3) } return (n < 0 ? "\u2212" : "") + s + out }
function money(cents) { var c = cents % 100; return km(Math.floor(cents / 100)) + "," + (c < 10 ? "0" : "") + c + "\u00a0€" }
function span(days, guess) { return days < 100 ? (guess ? "apie " : "") + days + "\u00a0d." : days < 700 ? "apie " + Math.round(days / 30.44) + "\u00a0mėn." : "apie " + (days / 365.25).toFixed(1).replace(".", ",") + "\u00a0m." }
function every(i) {
    var a = i.km ? "kas " + km(i.km) + " km" : "", b = !i.mo ? "" : i.mo % 12 ? "kas " + i.mo + " mėn." : i.mo === 12 ? "kas metus" : "kas " + i.mo / 12 + " m."
    return a && b ? a + " arba " + b : a || b
}
// what comes first, and what else there is to know
// an insurance taken for a year ends the day before that day comes round
function until(k, day, months) { return addMonths(day, months) - (k === "tpvca" || k === "kasko" ? 1 : 0) }
function first(i) {
    if (i.state === "unset") return i.lday ? "be termino" : "nenustatyta"
    var byKm = i.byKm && (!i.byDay || i.days < i.left || i.leftKm <= 0)
    if (i.byDay && i.left < 0 && !(i.byKm && i.leftKm <= 0)) return i.until ? "baigėsi" : "laikas"
    return byKm ? (i.leftKm <= 0 ? "laikas" : "liko " + km(i.leftKm) + " km") : i.left === 0 ? "šiandien" : "liko " + span(i.left, i.guess)
}
function second(i, now) {
    if (i.state === "unset" && i.lday) return "Paskutinį kartą " + long_(i.lday, now) + (i.km ? ". Nurodyk ridą" : ". Nurodyk, kas kiek")
    if (i.state === "unset") return i.until ? "Paliesk ir nurodyk, iki kada galioja" : "Paliesk ir nurodyk, kada darytas"
    if (i.byKm && i.leftKm <= 0) return i.leftKm === 0 ? "Atėjo laikas pagal ridą" : "Turėjo būti prieš " + km(-i.leftKm) + " km"
    if (i.byDay && i.left < 0) return (i.until ? "Galiojo iki " : "Turėjo būti ") + long_(i.due, now)
    if (i.until) return "Galioja iki " + long_(i.due, now)
    if (i.byKm && i.byDay) return i.days < i.left ? (i.guess ? "arba maždaug iki " : "arba iki ") + long_(i.due, now) : "arba liko " + km(i.leftKm) + " km"
    return i.byKm ? "ties " + km(i.next) + " km" : "iki " + long_(i.due, now)
}

function error(e) {
    var all = [["was higher before", "Anksčiau įrašyta didesnė rida."], ["not a reading", "Tokios ridos įrašyti negalima."], ["needs a price", "Įrašyk kainą."], ["end before it starts", "Pabaiga turi būti vėlesnė už pradžią."], ["book is full", "Knygelė pilna. Ištrink senus įrašus."],
        ["odometer first", "Pirma įrašyk ridą."], ["own interval", "Tiek kilometrų automobilis rodyti negali."], ["than the car has driven", "Tai daugiau, negu automobilis nuvažiavo. Patikrink ridą."], ["newer record of a service", "Jau yra naujesnis serviso įrašas."],
        ["cannot be written", "Išsaugoti nepavyko, pakeitimas neįrašytas."], ["does not fit between", "Rida netinka prie kitų įrašų. Patikrink skaitmenis."], ["no such record", "Šio įrašo jau nėra."], ["not a date", "Patikrink datą ir skaičius."], ["not a number", "Toks skaičius netinka."]]
    for (var i = 0; i < all.length; i++) if (e.indexOf(all[i][0]) >= 0) return all[i][1]
    return e
}
