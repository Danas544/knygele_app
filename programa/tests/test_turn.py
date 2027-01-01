"""the tyres by season, the jobs done on the same occasion, and a book put right on a computer."""
import json
import time

from fakes import GitHub, sha
from harness import Unit, check, day, finish

T = int(time.time() // 86400)
u = Unit()
def ty(y, m, d, w=None): i = (w or u).item("tyres", day(y, m, d)); return i["turn"], i["state"], i["left"]
check("in winter: summer tyres from April", ty(2027, 1, 2) == (1, "fine", 89), ty(2027, 1, 2))
check("a month before: soon", ty(2027, 3, 3)[:2] == (1, "soon"), ty(2027, 3, 3))
check("nothing known in summer: the right ones are on", ty(2027, 6, 1)[0] == 2 and ty(2027, 6, 1)[1] == "fine", ty(2027, 6, 1))
check("winter tyres: soon in October", ty(2027, 10, 20) == (2, "soon", 21), ty(2027, 10, 20))
check("it says that the day was not told", u.item("tyres", day(2027, 1, 2))["guess"])
u.post("done", k="tyres", day=day(2026, 11, 3))
check("changed in November: the next is April", ty(2027, 1, 2) == (1, "fine", 89) and not u.item("tyres", day(2027, 1, 2))["guess"], ty(2027, 1, 2))
check("April has come: may be, not late", ty(2027, 4, 20)[:2] == (1, "soon") and ty(2027, 4, 20)[2] == -19, ty(2027, 4, 20))
check("summer was missed: winter is asked about", ty(2027, 9, 2)[:2] == (2, "fine"), ty(2027, 9, 2))
check("without winter tyres on 11 November: late", ty(2027, 11, 11) == (2, "over", -1), ty(2027, 11, 11))
v = Unit(); v.post("done", k="tyres", day=day(2027, 3, 20)); check("changed in March: that was for the summer", ty(2027, 4, 5, v)[:2] == (2, "fine") and ty(2027, 4, 5, v)[2] == 219, ty(2027, 4, 5, v))
v.post("done", k="tyres", day=day(2027, 10, 5)); check("changed in October: that was for the winter", ty(2027, 11, 20, v)[:2] == (1, "fine"), ty(2027, 11, 20, v))
v.post("item", k="tyres", key="on", value=0); check("switched off", ty(2027, 11, 20, v)[1] == "off")
v.end()

# with the oil
u.post("km", km=150185, day=T); u.post("done", k="oil", day=T, km=150185, **{"with": 6}); s = {i["k"]: i for i in u.state(T)["items"]}
check("both filters with the oil", all(s[k]["lday"] == T and s[k]["lkm"] == 150185 and s[k]["on"] for k in ("oil", "cabin", "air")) and u.state(T)["records"] == 4, s)
check("the service was not", s["service"]["lday"] == 0)
u.post("done", k="service", day=T, km=150185, **{"with": 1}); check("only the oil with the service", u.state(T)["records"] == 6)
u.post("done", k="wash", day=T, ct=100, **{"with": 7}); check("nothing with a wash", u.state(T)["records"] == 7)
check("the new jobs", u.post("done", k="erad", day=T - 120)["ok"] and u.item("erad", T)["on"] and u.item("erad", T)["state"] == "unset" and u.item("erad", T)["lday"] == T - 120 and not u.item("gearbox", T)["on"])
u.post("item", k="erad", key="km", value=60000); u.post("item", k="erad", key="lkm", value=149000); check("due once it has an interval", u.item("erad", T)["leftKm"] == 58815, u.item("erad", T))
u.end()

# put right on a computer
hub = GitHub(); w = Unit(server=hub.url); w.post("km", km=1000, day=T); w.post("done", k="belt", day=T - 569, km=900); w.login(hub); w.cloud("ok"); time.sleep(.5)
def edit(f):
    b = json.loads(hub.file); f(b); hub.file = json.dumps(b, ensure_ascii=False, indent=1).encode()
def until(what, s=12):
    for _ in range(s * 10):
        if what(): return True
        time.sleep(.1)
puts = lambda: sum(m == "PUT" for m, _ in hub.asked)
def later(b): b["log"][0]["d"] = T - 204; b["log"].append({"id": b["next"], "k": "erad", "d": T - 127}); b["next"] += 1
edit(later); w.again(); n = puts()
check("opened again: what was put right there is here", until(lambda: w.item("belt", T)["lday"] == T - 204) and w.item("erad", T)["lday"] == T - 127, w.item("belt", T))
check("and the screen can say so", until(lambda: w.cloud()["taken"] == 1), w.cloud())
mine = lambda: open(w.data + "/book.json", "rb").read()
check("the two are the same again", until(lambda: hub.file == mine() and w.cloud()["state"] == "ok"), w.cloud())
n = puts(); w.again(); time.sleep(4.5); w.state(T); check("nothing new: only looked at, nothing sent, nothing taken", puts() == n and w.cloud()["taken"] == 0 and w.cloud()["state"] == "ok", hub.asked[-4:])
hub.down = True; w.again(); time.sleep(4.5); w.state(T); check("GitHub away: the copy is as good as before", w.cloud()["state"] == "ok", w.cloud()); hub.down = False
edit(lambda b: b["items"][0].update(km=12000)); kept = hub.file; w.kill(); w.start(); w.post("done", k="wash", day=T, ct=900); c = w.cloud("found")
check("changed on both sides: the owner is asked", c["state"] == "found" and hub.file == kept and w.item("oil", T)["km"] == 15000, c)
w.post("cloud", do="keep"); check("and decides", until(lambda: hub.file == mine()))
hub.file = b"<html>"; kept = mine(); w.again(); c = w.cloud("found"); check("no book there: not taken", c["state"] == "found" and not c["found"]["ok"] and mine() == kept, c)
w.end()
finish()
