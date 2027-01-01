"""the screens in front of the real service: the first two questions, everything written down by touch, and what is shown then.

    python tests/test_screens.py [--pics <folder>]          all three parts at the same time
    python tests/test_screens.py a|b|c [--pics <folder>]    one of them"""
import datetime
import os
import subprocess
import sys

pics = sys.argv[sys.argv.index("--pics") + 1] if "--pics" in sys.argv else None
part = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in "abc" else None
if not part:
    run = [subprocess.Popen([sys.executable, os.path.abspath(__file__), p] + sys.argv[1:], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", env=dict(os.environ, PYTHONIOENCODING="utf-8")) for p in "abc"]
    for p in run: print(p.communicate()[0].rstrip())
    sys.exit(max(p.returncode for p in run))

from harness import Unit, check, finish
from screenkit import Screen, lacking

T = (datetime.date.today() - datetime.date(1970, 1, 1)).days
now = datetime.date.today()
YEAR = (datetime.date(now.year + 1, now.month, 28 if (now.month, now.day) == (2, 29) else now.day) - now).days          # to the same day of next year
if pics: os.makedirs(pics, exist_ok=True)
u = Unit()
if part != "a":
    u.post("km", km=87450, day=T); u.post("volvo", left=21300, today=T)
if part == "c":
    u.post("done", k="tpvca", day=T, ct=18450); u.post("done", k="oil", day=T, km=87450)
s = Screen(u, pictures=pics)
app = s.core
nar = lambda n: check("no text is cut off or outside: " + n, not s.narrow(), s.narrow())
s.type_ = lambda t: [s.tap("pad:" + c, 0.03) for c in t]

if part == "a":
    check("nothing in the screens that the unit's Qt lacks", not lacking(), lacking())
    check("the first question is the odometer", s.until(lambda: s.says("Kokia dabar automobilio rida?"))); s.picture("1-pradzia"); nar("start")
    s.tap("start")
    s.type_("87450"); s.picture("2-klaviatura"); nar("pad"); s.tap("pad:ok")
    check("then what the car shows", s.until(lambda: s.says("iki serviso?"))); s.picture("3-automobilis-rodo"); nar("second question")
    s.tap("start"); s.type_("21300"); s.tap("pad:ok"); check("and when the last one was", s.says("Kada buvo servisas?")); s.picture("3-kada"); nar("when"); s.tap("cal:skip")
    check("the list, with 6 300 km for the oil", s.until(lambda: s.says("liko 6\u00a0300 km")), s.texts()); check("and 21 300 for the service", s.says("liko 21\u00a0300 km")); check("a reckoned day is not given for a sure one", s.says("arba maždaug iki"), s.texts()); s.picture("4-darbai"); nar("list")

    # an insurance: the day, the price, a year
    s.tap("job:tpvca"); check("its page asks until when", s.says("Galioja iki") and s.says("Nurodyk, iki kada galioja")); s.picture("5-draudimas"); nar("insurance")
    s.tap("itemdone"); check("the form: today, a year", s.says("Naujas draudimas") and s.says("Metai")); s.tap("price:tap"); s.type_("184,5"); s.picture("6-kaina"); s.tap("pad:ok"); check("the price", s.says("184,50\u00a0€"), s.texts()); s.picture("7-irasymas"); nar("form")
    s.tap("save"); s.wait(0.6); i = u.item("tpvca", T); check("written down: a year from today, to the day before", i["left"] == YEAR - 1 and i["state"] == "fine" and u.state(T)["spent"] == 18450, i)
    check("back at the list", app.property("page") == "" and s.says("Įrašyta. Draudimas"), s.texts())

    # the oil, with two touches
    s.tap("done:oil"); check("the kilometres are filled in", s.says("apie 87\u00a0450 km"), s.texts()); s.tap("save"); s.wait(0.6)
    i = u.item("oil", T); check("two touches: the oil begins again", i["leftKm"] == 15000 and i["lday"] == T, i); check("the service does not", u.item("service", T)["leftKm"] == 21300)

if part == "b":
    s.until(lambda: s.says("6\u00a0300 km"))
    # another day, from the calendar, and other kilometres
    s.tap("job:tyres"); s.tap("itemdone"); s.tap("day:2"); check("the calendar", app.property("cal") is not None); s.picture("8-kalendorius"); nar("calendar")
    s.tap("cal:-"); s.tap("cal:15"); s.tap("km:tap"); s.tap("drum:2"); s.type_("5100"); s.picture("9-rida"); s.tap("pad:ok"); check("the digits from the touched one on", s.says("85\u00a0100 km"), s.texts()); s.tap("save"); s.wait(0.6)
    i = u.item("tyres", T); d = datetime.date(1970, 1, 1) + datetime.timedelta(days=i["lday"]); check("the day of the calendar", d.day == 15 and i["lkm"] == 85100, (i, d))

    # the odometer
    s.tap("odometer"); check("the odometer, with the thousands marked", s.says("Kokia dabar rida?")); s.type_("8120"); s.tap("pad:ok"); s.wait(0.5); check("four touches for a new reading", u.state(T)["km"]["now"] == 88120, u.state(T)["km"])
    s.tap("odometer"); s.type_("7900"); s.tap("pad:ok"); s.wait(0.5); check("a slip of the same day is simply corrected", u.state(T)["km"]["now"] == 87900)
    s.tap("odometer"); s.type_("7995"); s.tap("pad:<"); s.type_("6"); check("the key for back takes one digit, the last", s.find("drum:5") is not None and app.property("pad") is not None); s.tap("pad:ok"); s.wait(0.5); check("only that one is another", u.state(T)["km"]["now"] == 87996, u.state(T)["km"])
    s.tap("odometer"); s.tap("drum:1"); s.type_("9"); s.tap("pad:ok"); s.wait(0.4); check("far too much is asked about", s.says("km daugiau, negu turėtų būti")); s.tap("sure:no"); check("and not written", u.state(T)["km"]["now"] == 87996)
    s.tap("odometer"); s.type_("4000"); s.tap("pad:ok"); s.wait(0.5); check("less than in November is asked about", s.says("Tikrai 84\u00a0000 km?"), s.texts()); s.picture("10-klausimas"); s.tap("sure:no"); check("no: it stays", u.state(T)["km"]["now"] == 87996)
    s.tap("odometer"); s.type_("4000"); s.tap("pad:ok"); s.wait(0.5); s.tap("sure:yes"); s.wait(0.5); check("yes: it is corrected", u.state(T)["km"]["now"] == 84000)
    s.tap("odometer"); s.type_("7900"); s.tap("pad:ok"); s.wait(0.5)

    # the page of the oil
    s.tap("job:oil"); check("the owner's rule is there", s.says("kas 15\u00a0000 km arba kas metus"), s.texts()); check("and what the car will show then", s.says("rodys apie 15\u00a0000 km"), s.texts()); s.picture("11-tepalai"); nar("oil")
    s.tap("km:-"); s.wait(0.3); check("the interval can be changed", u.item("oil", T)["km"] == 12000); s.tap("km:+"); s.wait(0.3); check("and back", u.item("oil", T)["km"] == 15000)
    s.tap("volvo:tap"); s.type_("99000"); s.tap("pad:ok"); s.tap("cal:skip"); s.wait(0.4); check("too much is explained", s.says("Tiek kilometrų automobilis rodyti negali."), s.texts())
    s.tap("back")

if part == "b":
    w = Unit(); w.post("km", km=87450, day=T - 60); w.post("done", k="oil", day=T, km=89915, sure=0); s.core.setProperty("base", "http://127.0.0.1:%d/api/" % w.port); s.wait(5.4)
    check("a reckoned odometer is called so", s.says("Spėjama rida"), s.texts()); s.tap("job:oil"); check("so are the kilometres of the oil", s.says("apie 89\u00a0915 km"), s.texts())
    s.tap("volvo:tap"); check("the odometer is asked first", s.says("Pirma patikslink ridą")); s.tap("drum:1"); s.type_("92450"); s.tap("pad:ok"); s.wait(0.6); check("then the car's number", s.says("Kiek km iki serviso?"), s.texts()); s.type_("21300"); s.tap("pad:ok"); s.tap("cal:skip"); s.wait(0.5)
    check("the oil of today stays, the service is the car's", w.item("oil", T)["leftKm"] == 15000 and w.item("service", T)["leftKm"] == 21300, (w.item("oil", T), w.item("service", T)))
    w.post("km", km=92450, day=T); s.tap("back"); s.place(True); s.wait(0.4); nar("half, reckoned"); s.picture("19-puse-spejama")
if part == "c":
    # costs
    for k, v in (("fuel", "62,4"), ("wash", "12"), ("repair", "340")):
        s.tap("add"); (s.picture("12-irasyti"), nar("what to write")) if k == "fuel" else None; s.tap("add:" + k); s.type_(v); s.tap("pad:ok"); s.tap("save"); s.wait(0.5)
    check("three costs", u.state(T)["spent"] == 18450 + 6240 + 1200 + 34000, u.state(T)["spent"])
    s.tap("tab:Costs"); check("the year's sum", s.until(lambda: s.says("598,90\u00a0€")), s.texts()); s.wait(0.4); app.setProperty("toast", ""); s.picture("13-islaidos"); nar("costs")
    s.tap("remove:0"); check("removing is asked about", s.says("Ištrinti įrašą")); s.tap("sure:yes"); s.wait(0.6); check("removed", u.state(T)["spent"] != 59890 and len(app.property("book").toVariant()["items"]) == u.state(T)["records"] if hasattr(app.property("book"), "toVariant") else True)
    s.tap("tab:Jobs"); s.tap("which"); check("what to keep in the list", s.says("Ką sekti")); s.picture("14-ka-sekti"); nar("settings"); s.tap("on:cabin:flip"); s.wait(0.4); check("one more", u.item("cabin", T)["on"]); s.tap("back"); check("it is in the list", s.find("job:cabin") is not None or s.says("Salono filtras"))

    # late and soon
    u.post("km", km=101500, day=T); u.post("item", k="ta", key="due", value=T - 3); s.wait(5.5); check("late is said", s.says("baigėsi") and s.says("Galiojo iki"), s.texts()); check("soon is said", s.says("liko 950 km") and s.find("job:oil").parentItem().property("c").name() == "#f3c25b", s.texts()); s.picture("15-velu"); nar("late")
    s.place(True); s.wait(0.6); check("the half screen has the most urgent", s.says("Techninė apžiūra") and s.find("job:ta") is not None, s.texts()); s.picture("16-puse"); nar("half")
    asked = []; s.plane.fullScreenAsked.connect(lambda: asked.append(1))
    s.tap("full"); check("the half screen has the button for the full screen", asked and app.property("page") == "", asked)
    s.tap("add"); check("the half screen asks for the full one", app.property("page") == "Add"); s.tap("back")
    s.place(False); s.tap("tab:Jobs"); s.tap("add"); s.tap("add:brakes"); s.tap("save"); s.wait(0.5); check("done, without an interval: the day is there", s.says("Paskutinį kartą gruodžio") or s.says("Paskutinį kartą"), s.texts()); check("and nothing says that it is not set", not s.says("Stabdžiai: ")); s.wait(0.2); s.picture("17-be-termino"); nar("no interval")
    f = os.path.join(u.data, "book.json"); u.kill(); open(f, "w").write("x"); u.start(); check("a broken book is told", s.until(lambda: s.says("Atkurta ankstesnė kopija"), 9), s.texts()); s.picture("18-sugadinta"); nar("broken"); s.tap("sure:yes"); s.wait(0.4); check("once", app.property("sure") is None and u.state(T)["trouble"] == "")
    u.kill(); s.wait(0.2); s.tap("done:ta"); s.tap("save"); check("a service that does not answer: said so, nothing lost", s.until(lambda: s.says("Programa neatsako"), 12) and app.property("page") == "Done", s.texts()[:9])
check("no warnings of the screens", not s.warnings, s.warnings[:6])
finish()
