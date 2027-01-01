// the words of the app: names, days, sizes, and what the service says, in Lithuanian
.pragma library

var NAMES = { oil: "Tepalai", service: "Volvo servisas", ta: "Techninė apžiūra", tpvca: "Draudimas", kasko: "Kasko", tyres: "Padangų keitimas", erad: "ERAD tepalai", gearbox: "Greičių dėžės tepalai", brakes: "Stabdžiai", fluid: "Stabdžių skystis", cabin: "Salono filtras", air: "Oro filtras",
    plugs: "Žvakės", belt: "Diržas", battery: "Akumuliatorius", repair: "Remontas", parts: "Dalys", wash: "Plovykla", fuel: "Kuras", parking: "Stovėjimas", tax: "Mokesčiai", other: "Kita" }
// what the page for writing it down is called
var DONE = { oil: "Pakeisti tepalai", service: "Atliktas servisas", ta: "Praeita apžiūra", tpvca: "Naujas draudimas", kasko: "Naujas kasko", tyres: "Pakeistos padangos", erad: "Pakeisti ERAD tepalai", gearbox: "Pakeisti dėžės tepalai", brakes: "Pakeisti stabdžiai", fluid: "Pakeistas skystis",
    cabin: "Pakeistas filtras", air: "Pakeistas filtras", plugs: "Pakeistos žvakės", belt: "Pakeistas diržas", battery: "Naujas akumuliatorius" }
// what it is for, in a sentence or two: the names alone did not say it. The intervals are those of Volvo's own list for plug-in hybrids (USA, 2025; README.md)
var WHAT = { oil: "Variklio tepalai ir jų filtras, pagal tavo taisyklę: dažniau, negu prašo automobilis. Kitus filtrus gali pažymėti kartu.",
    service: "Patikrinimas, kurio prašo pats automobilis: nauji tepalai ir jų filtras, tikrinami stabdžiai, skysčiai, padangos, žibintai. Kiti filtrai keičiami pagal savo terminą.",
    tyres: "Knygelė pati primins prieš sezoną. Nuo lapkričio 10\u00a0d. iki kovo 31\u00a0d. su vasarinėmis važiuoti negalima.",
    erad: "Galinės ašies elektros variklio tepalai. Terminą nurodyk tokį, kokį pataria servisas.",
    gearbox: "Volvo rašo, kad įprastai važiuojant jų keisti nereikia, o sunkiomis sąlygomis gali reikėti. Terminą nurodyk pagal serviso patarimą.",
    cabin: "Salono oro filtras. Volvo pataria keisti bent kartą per metus.", air: "Variklio oro filtras. Volvo lentelėje – kas 64\u00a0000 km, dulkėtuose keliuose dažniau.",
    plugs: "Volvo lentelėje – kas 96\u00a0000 km.", fluid: "Volvo lentelėje – kas 3 metus.", belt: "Volvo lentelėje paskirstymo diržas – kas 240\u00a0000 km arba 10 metų." }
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
function tenths(n) { return Math.floor(n / 10) + "," + n % 10 }
function money(cents) { var c = cents % 100; return km(Math.floor(cents / 100)) + "," + (c < 10 ? "0" : "") + c + "\u00a0€" }
function span(days, guess) { return days < 100 ? (guess ? "apie " : "") + days + "\u00a0d." : days < 700 ? "apie " + Math.round(days / 30.44) + "\u00a0mėn." : "apie " + (days / 365.25).toFixed(1).replace(".", ",") + "\u00a0m." }
function every(i) {
    if (i.turn) return "du kartus per metus"
    var a = i.km ? "kas " + km(i.km) + " km" : "", b = !i.mo ? "" : i.mo % 12 ? "kas " + i.mo + " mėn." : i.mo === 12 ? "kas metus" : "kas " + i.mo / 12 + " m."
    return a && b ? a + " arba " + b : a || b
}
// what comes first, and what else there is to know
// an insurance taken for a year ends the day before that day comes round
function until(k, day, months) { return addMonths(day, months) - (k === "tpvca" || k === "kasko" ? 1 : 0) }
function first(i) {
    if (i.turn && i.left <= 0) return i.turn === 1 ? "galima keisti" : "laikas keisti"
    if (i.state === "unset") return i.lday ? "be termino" : "nenustatyta"
    var byKm = i.byKm && (!i.byDay || i.days < i.left || i.leftKm <= 0)
    if (i.byDay && i.left < 0 && !(i.byKm && i.leftKm <= 0)) return i.until ? "baigėsi" : "laikas"
    return byKm ? (i.leftKm <= 0 ? "laikas" : "liko " + km(i.leftKm) + " km") : i.left === 0 ? "šiandien" : "liko " + span(i.left, i.guess && !i.turn)
}
function second(i, now) {
    if (i.turn && i.state !== "off") return i.turn === 1 ? "Vasarines galima nuo balandžio 1 d." : "Žiemines uždėk iki lapkričio 10 d."
    if (i.state === "unset" && i.lday) return "Paskutinį kartą " + long_(i.lday, now) + (i.km ? ". Nurodyk ridą" : ". Nurodyk, kas kiek")
    if (i.state === "unset") return i.until ? "Paliesk ir nurodyk, iki kada galioja" : "Paliesk ir nurodyk, kada darytas"
    if (i.byKm && i.leftKm <= 0) return i.leftKm === 0 ? "Atėjo laikas pagal ridą" : "Turėjo būti prieš " + km(-i.leftKm) + " km"
    if (i.byDay && i.left < 0) return (i.until ? "Galiojo iki " : "Turėjo būti ") + long_(i.due, now)
    if (i.until) return "Galioja iki " + long_(i.due, now)
    if (i.byKm && i.byDay) return i.days < i.left ? (i.guess ? "arba maždaug iki " : "arba iki ") + long_(i.due, now) : "arba liko " + km(i.leftKm) + " km"
    return i.byKm ? "ties " + km(i.next) + " km" : "iki " + long_(i.due, now)
}

function at(unix, now) { var d = new Date(unix * 1000), m = d.getMinutes(), day = dayOf(d.getFullYear(), d.getMonth(), d.getDate()); return (day === now ? "šiandien" : long_(day, now)) + " " + d.getHours() + ":" + (m < 10 ? "0" : "") + m }
// the copy online: brief is for the row that leads to it
function cloud(c) {
    var s = c ? c.state : "", now = today(), last = c && c.at ? "Paskutinį kartą išsaugota " + at(c.at, now) + "." : ""
    if (s === "ok") return { brief: "išsaugota", tone: "good", title: "Knygelė išsaugota internete", text: last }
    if (s === "wait") return c.empty ? { brief: "įjungta", tone: "good", title: "Prisijungta", text: "Kopija bus išsiųsta, kai knygelėje atsiras pirmas įrašas." }
        : { brief: c.busy ? "siunčiama" : "laukia interneto", tone: "warm", title: c.busy ? "Siunčiama..." : "Kopija dar neišsiųsta", text: c.busy ? "" : "Ji bus išsiųsta pati, kai automobilis turės internetą ir knygelė bus atidaryta. " + last }
    if (s === "found") return { brief: "reikia pasirinkti", tone: "warm", title: "Internete rasta kita knygelė", text: !c.found.ok ? "Jos perskaityti nepavyko." : "Įrašų: " + c.found.records + (c.found.km ? ", rida " + km(c.found.km) + " km (" + long_(c.found.day, now) + ")" : "") + "." }
    if (s === "off") return { brief: "išjungta", tone: "", title: "Kopija nesiunčiama", text: last }
    if (s === "badkey") return { brief: "prisijunk iš naujo", tone: "late", title: "Reikia prisijungti iš naujo", text: "Gal programa ilgai neatidaryta arba leidimas panaikintas. Prisijunk iš naujo. " + last }
    if (s === "norepo") return { brief: "nerasta", tone: "late", title: "Saugykla nerasta", text: "Gal ji ištrinta arba programai nebeatverta. Prisijunk iš naujo ir pasirink ją." }
    if (s === "nowrite") return { brief: "trūksta leidimo", tone: "late", title: "Trūksta leidimo rašyti", text: "GitHub neleidžia įrašyti į šią saugyklą. Prisijunk iš naujo." }
    if (s === "public") return { brief: "saugykla vieša", tone: "late", title: "Saugykla vieša, todėl nesiunčiama", text: "Tavo įrašus matytų visi. Padaryk saugyklą privačią (Private)." }
    if (s === "failed") return { brief: "nepavyko", tone: "warm", title: "Išsiųsti nepavyko", text: "Patikrink, ar automobilis turi internetą. Bus bandoma vėl. " + last }
    if (s === "clock") return { brief: "patikrink laikrodį", tone: "late", title: "Netinka automobilio laikrodis", text: "Patikrink automobilio datą ir laiką. Bus bandoma vėl. " + last }
    var y = c && !c.sign ? why(c) : ""
    return { brief: "neįjungta", tone: y ? "late" : "", title: y || "Kad įrašai nedingtų", text: y ? "Bandyk prisijungti iš naujo." : "Kopija laikoma tavo paties privačioje GitHub saugykloje. Kiti knygelės naudotojai jos nemato." }
}
// what is in the way of signing in
function why(c) {
    var k = c ? c.why : ""
    return k === "net" ? "Nėra ryšio su GitHub. Patikrink internetą." : k === "clock" ? "Patikrink automobilio datą ir laiką." : k === "denied" ? "Telefone prisijungimas atmestas." : k === "expired" ? "Kodo laikas baigėsi." : k === "refused" ? "GitHub prisijungimo nepriėmė."
        : k === "many" ? "Atverta daugiau negu viena saugykla. Palik tik knygelei skirtą." : k === "public" ? "Saugykla vieša. Padaryk ją privačią (Private)." : ""
}

function error(e) {
    var all = [["was higher before", "Anksčiau įrašyta didesnė rida."], ["not a reading", "Tokios ridos įrašyti negalima."], ["needs a price", "Įrašyk kainą."], ["end before it starts", "Pabaiga turi būti vėlesnė už pradžią."], ["book is full", "Knygelė pilna. Ištrink senus įrašus."],
        ["odometer first", "Pirma įrašyk ridą."], ["own interval", "Tiek kilometrų automobilis rodyti negali."], ["than the car has driven", "Tai daugiau, negu automobilis nuvažiavo. Patikrink ridą."], ["newer record of a service", "Jau yra naujesnis serviso įrašas."],
        ["cannot be written", "Išsaugoti nepavyko, pakeitimas neįrašytas."], ["does not fit between", "Rida netinka prie kitų įrašų. Patikrink skaitmenis."], ["no such record", "Šio įrašo jau nėra."], ["not a date", "Patikrink datą ir skaičius."], ["not a number", "Toks skaičius netinka."], ["copy cannot be read", "Kopijos perskaityti nepavyko, knygelė nepakeista."], ["key cannot be removed", "Atsijungti nepavyko. Bandyk dar kartą arba panaikink leidimą GitHub."], ["not set up", "Prisijungimas dar neparuoštas šioje versijoje."], ["nothing to choose", "Pasirinkti nebereikia."]]
    for (var i = 0; i < all.length; i++) if (e.indexOf(all[i][0]) >= 0) return all[i][1]
    return e
}
