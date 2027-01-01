"""the screen for the copy online: how to begin, what is wrong with a key, and getting the book back

    python tests/test_cloud_screens.py [--pics <folder>]"""
import datetime
import os
import sys

from fakes import GitHub
from harness import Unit, check, finish
from screenkit import Screen, lacking

pics = sys.argv[sys.argv.index("--pics") + 1] if "--pics" in sys.argv else None
if pics: os.makedirs(pics, exist_ok=True)
T = (datetime.date.today() - datetime.date(1970, 1, 1)).days
hub = GitHub()
u = Unit(server=hub.url)
u.post("km", km=87450, day=T); u.post("volvo", left=21300, today=T)
s = Screen(u, pictures=pics); app = s.core
nar = lambda n: check("no text is cut off or outside: " + n, not s.narrow(), s.narrow())
low = lambda n: check("nothing below the screen: " + n, all(i.mapToScene(i.boundingRect().bottomLeft()).y() <= 941 for i in s.items() if i.property("text") and i.property("font") is not None or i.property("label")), n)
check("nothing in the screens that the unit's Qt lacks", not lacking(), lacking())
s.tap("which"); check("the settings lead there", s.until(lambda: s.says("neįjungta"))); s.picture("20-nustatymai"); nar("settings"); s.tap("cloud:tap")
check("how to begin", s.until(lambda: s.find("signin") is not None) and s.says("Kiti knygelės naudotojai jos nemato"), s.texts()); s.picture("21-pradzia"); nar("begin"); low("begin")
link = lambda: s.find("qr").property("text") if s.find("qr") else ""
s.tap("make"); check("the way to a place of one's own", s.until(lambda: "visibility=private" in link(), 3), link()); s.picture("22-saugykla"); nar("make"); low("make"); s.tap("cancel")
repos, hub.repos = hub.repos, []; s.tap("signin"); check("a code, and the way to where it is entered", s.until(lambda: s.says("WDJB-0001") and link() == "https://github.com/login/device", 8), (s.texts(), link())); s.picture("23-kodas"); nar("code"); low("code")
hub.ok = True; check("then the place is chosen", s.until(lambda: s.says("Only select repositories") and link().endswith("/installations/new"), 8), (s.texts(), link())); s.picture("23-pasirinkti"); nar("choose"); low("choose")
hub.repos = repos * 2; check("more than one is not taken blindly", u.cloud()["state"] == "nokey"); hub.repos = [dict(repos[0], name="a"), dict(repos[0], name="b")]; check("said so", s.until(lambda: s.says("daugiau negu viena"), 14), s.texts()); s.picture("23-daug"); nar("many"); low("many"); hub.repos = repos
check("chosen: the book is sent by itself", s.until(lambda: s.says("Knygelė išsaugota internete") and s.says("šiandien"), 16), s.texts()); s.picture("23-issaugota"); nar("saved"); low("saved")
hub.write = False; u.post("done", k="wash", day=T, ct=1200); check("a key that may not write", s.until(lambda: s.says("Trūksta leidimo rašyti"), 9), s.texts()); s.picture("24-neleidzia"); nar("nowrite"); low("nowrite"); hub.write = True
u.post("cloud", do="now"); check("allowed again: it goes on", s.until(lambda: s.says("Knygelė išsaugota internete"), 9), s.texts())
s.tap("cloud:flip"); check("switched off", s.until(lambda: s.says("Kopija nesiunčiama"), 4), s.texts()); s.tap("cloud:flip"); s.until(lambda: s.says("išsaugota internete"), 9); s.tap("back"); check("the row says so", s.until(lambda: s.says("išsaugota"), 4))
s.tap("back"); u.post("done", k="oil", day=T, km=87450, ct=14990); u.cloud("ok", 9); u.cloud("ok", 9)
want = u.state(T)

w = Unit(server=hub.url); app.setProperty("base", "http://127.0.0.1:%d/api/" % w.port); s.until(lambda: s.says("Kokia dabar automobilio rida?"), 8)
check("a new app offers the copy at once", s.find("fromcloud") is not None); s.picture("25-nauja"); nar("new"); s.tap("fromcloud"); s.until(lambda: s.find("signin") is not None, 4); s.tap("signin")
check("the book there is described", s.until(lambda: s.says("Internete rasta kita knygelė") and s.says("87\u00a0450 km"), 12), s.texts()); s.picture("26-rasta"); nar("found"); low("found")
s.tap("restore"); check("two touches and it is back", s.until(lambda: s.find("job:oil") is not None and app.property("page") == "", 8), s.texts()); g = w.state(T); check("all of it", (g["km"], g["items"], g["spent"]) == (want["km"], want["items"], want["spent"])); s.picture("27-atkurta")

u.post("done", k="parking", day=T, ct=100); u.cloud("found", 9); app.setProperty("told", False); app.setProperty("base", "http://127.0.0.1:%d/api/" % u.port)
u.post("cloud", do="now"); hub.file = hub.file.replace(b"14990", b"14991"); u.post("done", k="parking", day=T, ct=100)
check("another book there: the question comes by itself", s.until(lambda: app.property("page") == "Cloud" and s.find("keep") is not None, 14), (s.texts(), u.cloud())); s.tap("keep"); check("asked once more", s.says("Kopiją internete pakeis")); s.picture("28-palikti"); nar("keep"); s.tap("sure:no"); s.tap("back"); s.wait(6); check("and not again and again", app.property("page") == "", app.property("page"))
app.setProperty("page", "Cloud"); hub.key = "ghu_x"; u.post("cloud", do="keep"); u.post("done", k="wash", day=T, ct=5); check("the key is no good any more", s.until(lambda: s.find("signin2") is not None and s.says("Reikia prisijungti iš naujo"), 9), s.texts()); s.picture("29-is-naujo"); nar("again"); low("again")
s.tap("forget"); s.tap("sure:yes"); check("signed out", s.until(lambda: s.find("signin") is not None, 6) and u.cloud()["state"] == "nokey", s.texts()); app.setProperty("page", "")
s.place(True); s.wait(0.5); nar("half"); check("no warnings of the screens", not s.warnings, s.warnings[:6])
finish()
