"""the book's service: the odometer, what is due when, costs, and that nothing is lost"""
import json
import os

from harness import Unit, check, day, finish

T = day(2026, 12, 30)
u = Unit(link=True)

s = u.state(T)
check("a new book knows no odometer", not s["km"]["known"] and s["km"]["now"] == 0 and s["records"] == 0, s)
check("the owner's rule for the oil: 15 000 km or a year", [(i["km"], i["mo"]) for i in s["items"] if i["k"] == "oil"] == [(15000, 12)], s)
check("nothing is due before it is told", all(i["state"] in ("unset", "off") for i in s["items"]) and u.tile() == "", s["items"])
check("no odometer, no number from the car", not u.post("volvo", left=20000, today=T)["ok"])

# the car shows how far it is to its service: it counts down from 30 000, the oil is due at half of that
check("a reading is taken", u.post("km", km=87450, day=T)["ok"])
check("the car's number is taken", u.post("volvo", left=21300, today=T)["ok"])
o, v = u.item("oil", T), u.item("service", T)
check("21 300 shown: the oil has 6 300 left", o["leftKm"] == 6300 and o["byKm"] and o["state"] == "fine", o)
check("and the service what the car shows", v["leftKm"] == 21300 and v["lkm"] == 78750, v)
check("the day of that service is reckoned, and said to be", o["guess"] and o["lday"] == T - int(8700 / (15000 / 365)), (o, T))
check("the oil is also due a year after it", o["byDay"] and abs(o["due"] - o["lday"] - 365) <= 1, o)
u.post("volvo", left=21300, today=T, day=T - 100); o = u.item("oil", T); check("or the owner knows the day", o["lday"] == T - 100 and not o["guess"] and o["leftKm"] == 6300, o)
check("not one that is still to come", not u.post("volvo", left=21300, today=T, day=T + 1)["ok"])
u.post("volvo", left=15000, today=T); o = u.item("oil", T)
check("15 000 shown: the oil is due now", o["leftKm"] == 0 and o["state"] == "over", o)
check("the tile says so", u.tile() == "Tepalai: laikas!", u.tile())
u.post("volvo", left=15800, today=T); o = u.item("oil", T); check("15 800 shown: soon", o["leftKm"] == 800 and o["state"] == "soon", o)
u.post("volvo", left=9000, today=T); o = u.item("oil", T); check("9 000 shown: 6 000 too late", o["leftKm"] == -6000 and o["state"] == "over", o)
check("more than the car's interval is refused", not u.post("volvo", left=30001, today=T)["ok"])
check("nothing typed is refused", not u.post("volvo", today=T)["ok"])

# done: from today it begins again
check("the oil was changed today", u.post("done", k="oil", day=T, km=87450, ct=14990)["ok"])
o = u.item("oil", T); check("then 15 000 km or a year are left", o["leftKm"] == 15000 and o["due"] == day(2027, 12, 30) and o["left"] == 365 and not o["guess"], o)
check("the service goes on as it was", u.item("service", T)["leftKm"] == 9000)
check("the car's number goes on for the service only", u.post("volvo", left=9000, today=T)["ok"] and u.item("oil", T)["leftKm"] == 15000)
check("this year's costs", u.state(T)["spent"] == 14990)
r = u.get("records", year=0)["items"][0]
check("a removed record: what was before counts again", u.post("remove", id=r["id"])["ok"] and u.item("oil", T)["leftKm"] == -6000 and u.state(T)["spent"] == 0, u.item("oil", T))
check("it cannot be removed twice", not u.post("remove", id=r["id"])["ok"])
u.post("done", k="service", day=T, km=87450, ct=40000, oil=1)
check("a service with the oil: both begin again", u.item("oil", T)["leftKm"] == 15000 and u.item("service", T)["leftKm"] == 30000)
check("and is paid for once", u.state(T)["spent"] == 40000 and u.state(T)["records"] == 2)
check("after a recorded service the car's older number is refused", not u.post("volvo", left=9000, today=T)["ok"])

# the odometer between readings
w = Unit()
w.post("km", km=80000, day=T - 100); s = w.state(T)
check("one reading: goes on by the usual 15 000 a year", abs(s["km"]["now"] - 84109) <= 1 and s["km"]["last"] == 80000, s["km"])
w.post("item", k="car", key="year", value=36500); check("or by what the owner drives a year", w.state(T)["km"]["now"] == 90000, w.state(T)["km"])
w.post("km", km=85000, day=T); s = w.state(T + 10); check("two readings: by what was driven, 50 km a day", s["km"]["rate"] == 50000 and s["km"]["now"] == 85500, s["km"])
check("a lower one is refused", not w.post("km", km=84000, day=T + 5)["ok"] and w.state(T + 10)["km"]["last"] == 85000)
check("unless the owner insists", w.post("km", km=84000, day=T + 5, force=1)["ok"] and w.state(T + 5)["km"]["now"] == 84000, w.state(T + 5)["km"])
check("the same day again: the newer word", w.post("km", km=84200, day=T + 5)["ok"] and w.state(T + 5)["km"]["now"] == 84200)
check("an older one fits between", w.post("km", km=82000, day=T - 50)["ok"] and w.state(T + 5)["km"]["now"] == 84200)
check("no reading, no day: refused", not w.post("km", km=0, day=T)["ok"] and not w.post("km", km=9)["ok"] and not w.post("km", km=2000001, day=T)["ok"])
w.post("item", k="oil", key="lkm", value=70000); w.post("item", k="oil", key="lday", value=T - 200); o = w.item("oil", T + 5)
check("the last time set by hand", o["leftKm"] == 800 and o["due"] == T - 200 + 365 and not o["guess"], o)
check("whichever comes first is said: here the kilometres", o["days"] < o["left"] and o["state"] == "soon", o)
w.post("item", k="oil", key="km", value=0); o = w.item("oil", T + 5); check("without a distance only the date counts", not o["byKm"] and o["days"] == o["left"], o)

# dates
w.post("done", k="tpvca", day=day(2026, 12, 1), ct=18000, due=day(2027, 11, 30)); i = w.item("tpvca", T)
check("an insurance: valid to the day written", i["due"] == day(2027, 11, 30) and i["left"] == 335 and i["state"] == "fine", i)
check("on its last day it is not over", w.item("tpvca", day(2027, 11, 30))["state"] == "soon" and w.item("tpvca", day(2027, 12, 1))["state"] == "over")
w.post("done", k="ta", day=day(2024, 2, 29)); check("two years after 29 February", w.item("ta", T)["due"] == day(2026, 2, 28), w.item("ta", T))
w.post("item", k="ta", key="due", value=day(2027, 3, 1)); check("its end is changed", w.item("ta", T)["due"] == day(2027, 3, 1), w.item("ta", T))
check("but not to before it was done", not w.post("item", k="ta", key="due", value=day(2024, 2, 1))["ok"])
w.post("item", k="kasko", key="on", value=1); w.post("item", k="kasko", key="due", value=T + 20); i = w.item("kasko", T); check("only the end is known", i["due"] == T + 20 and i["state"] == "soon" and i["lday"] == 0, i)
w.post("done", k="tyres", day=T, km=99999, sure=0); check("reckoned kilometres are no reading", w.state(T + 5)["km"]["now"] == 84200 and w.item("tyres", T)["about"] and 82000 <= w.item("tyres", T)["lkm"] <= 84200, w.item("tyres", T))
w.post("item", k="tyres", key="lkm", value=84000); w.post("item", k="tyres", key="lday", value=T - 3); i = w.item("tyres", T); check("the last time can be corrected", (i["lkm"], i["lday"], i["about"]) == (84000, T - 3, False), i)
n = Unit(); n.post("done", k="tpvca", day=day(2026, 12, 30)); n.post("done", k="ta", day=day(2026, 12, 30)); check("without an end: an insurance to the day before, an inspection to the day", (n.item("tpvca", day(2026, 12, 30))["due"], n.item("ta", day(2026, 12, 30))["due"]) == (day(2027, 12, 29), day(2028, 12, 30)), (n.item("tpvca", T), n.item("ta", T))); n.end()
check("an end before the beginning is refused", not w.post("done", k="kasko", day=T, due=T - 1)["ok"] and not w.post("done", k="oil", day=T, due=T + 9)["ok"])
order = [i["state"] for i in w.state(T)["items"]]; rank = {"over": 0, "soon": 1, "fine": 2, "unset": 3, "off": 4}
check("the most urgent first", [rank[x] for x in order] == sorted(rank[x] for x in order), order)

# costs
check("a cost needs a price", not w.post("done", k="wash", day=T)["ok"] and w.post("done", k="wash", day=T, ct=1250)["ok"])
w.post("done", k="wash", day=day(2025, 6, 1), ct=900); w.post("done", k="fuel", day=day(2026, 3, 5), ct=6000)
g = w.get("records", year=2026)
check("a year's records, the newest first", [x["day"] for x in g["items"]] == sorted((x["day"] for x in g["items"]), reverse=True) and len(g["items"]) == 4, g)
check("its months and its kinds", g["total"] == 25250 and g["months"][2] == 6000 and g["months"][11] == 19250 and [k["k"] for k in g["kinds"]] == ["tpvca", "fuel", "wash", "tyres"], g)
check("which years there are", (g["first"], g["last"]) == (2024, 2026) and w.get("records", year=2025)["total"] == 900)
check("nonsense is refused", not w.post("done", k="nothing", day=T, ct=5)["ok"] and not w.post("done", k="wash", day=0, ct=5)["ok"] and not w.post("done", k="wash", day=T, ct=99999999)["ok"]
      and not w.post("item", k="oil", key="km", value=-5)["ok"] and not w.post("item", k="wash", key="on", value=1)["ok"] and not w.get("nowhere").get("ok", True))

# kept
before = (w.state(T), w.get("records", year=0)); w.again(); after = (w.state(T), w.get("records", year=0))
for x in (before[0], after[0]): x.pop("stamp")
check("everything is there after a restart", before == after, (before, after))
f = os.path.join(w.data, "book.json"); n = before[0]["records"]
w.kill(); os.replace(f, f + ".new"); w.start()
check("switched off between the two names: the new one is read", w.state(T)["records"] == n and w.state(T)["trouble"] == "" and os.path.isfile(f))
w.post("item", k="air", key="on", value=1); w.kill(); open(f, "wb").write(bytes(4000)); w.start(); s = w.state(T)
check("a broken book: the copy of the time before, and it is said", s["records"] == n and s["trouble"] == "copy" and os.path.isfile(os.path.join(w.data, "book-old1.json")), (s["trouble"], os.listdir(w.data)))
check("until it was seen", w.post("seen")["ok"] and w.state(T)["trouble"] == "")
w.kill(); [open(x, "w").write('{"v":1,"odo":[{"d') for x in (f, f + ".bak")]; w.start()
check("both broken: a new one, it is said, and nothing was written over", w.state(T)["trouble"] == "lost" and w.state(T)["records"] == 0 and {"book-old1.json", "book-old2.json"} <= set(os.listdir(w.data)), os.listdir(w.data))
w.post("seen"); w.post("km", km=1000, day=T); json.load(open(f, encoding="utf-8")); w.kill(); d = json.load(open(f)); d["year"] = 0; d["odo"] = [{"d": T, "km": 1000}, {"d": T - 5, "km": 9000}]; json.dump(d, open(f, "w")); w.start()
check("numbers that cannot be are left out", w.state(T + 1)["km"]["year"] == 15000 and w.state(T + 1)["km"]["now"] == 1041, w.state(T + 1)["km"])

# what cannot be written has not happened
v = Unit(); v.post("km", km=50000, day=T); v.post("done", k="wash", day=T, ct=500); block = os.path.join(v.data, "book.json.new.tmp"); os.mkdir(block); was = v.state(T); was.pop("stamp")
bad = [v.post("done", k="wash", day=T, ct=1200) for _ in range(3)] + [v.post("km", km=51000, day=T), v.post("item", k="oil", key="km", value=9000), v.post("remove", id=1), v.post("volvo", left=20000, today=T), v.post("item", k="car", key="asked", value=1)]
now = v.state(T); now.pop("stamp"); check("a full disk: every change is refused and none stays", not any(x["ok"] for x in bad) and now == was, (bad, now))
os.rmdir(block); check("and then it goes on", v.post("done", k="wash", day=T, ct=1200)["ok"] and v.state(T)["spent"] == 1700); v.again(); check("with what it had", v.state(T)["spent"] == 1700)
check("the question left out is remembered", v.post("item", k="car", key="asked", value=1)["ok"] and v.state(T)["asked"] and (v.again() or v.state(T)["asked"]))

# the car's number, and what is known better
x = Unit(); x.post("km", km=87450, day=T - 60)
check("not from a reckoned odometer", "odometer first" in x.post("volvo", left=21300, today=T).get("error", ""))
x.post("km", km=90000, day=T); x.post("item", k="oil", key="lkm", value=89000); x.post("item", k="oil", key="lday", value=T - 30); x.post("volvo", left=14000, today=T)
check("an oil change after the service stays", x.item("oil", T)["leftKm"] == 14000 and x.item("service", T)["leftKm"] == 14000, x.item("oil", T))
x.post("item", k="service", key="km", value=25000); y = Unit(); y.post("km", km=90000, day=T); y.post("item", k="service", key="km", value=25000); y.post("volvo", left=21300, today=T)
check("the car counts from 30 000, whatever the owner wants for the service", y.item("oil", T)["leftKm"] == 6300 and y.item("service", T)["leftKm"] == 16300, (y.item("oil", T), y.item("service", T)))

# reckoned kilometres are reckoned again when a reading comes
z = Unit(); z.post("km", km=87450, day=T - 60); a = z.get("at", day=T, today=T)["km"]; z.post("done", k="oil", day=T, km=a, sure=0); check("reckoned: 60 days of 41 km", a == 89915 and z.item("oil", T)["about"], a)
z.post("km", km=92450, day=T); o = z.item("oil", T); check("the oil changed today has all its 15 000", o["leftKm"] == 15000 and o["lkm"] == 92450, o); check("in the costs too", z.get("records", year=0, today=T)["items"][0]["km"] == 92450)
check("between two readings", z.get("at", day=T - 30, today=T)["km"] == 89950 and z.get("at", day=T - 70, today=T)["km"] < 87450)
check("a slip that cannot be is refused", not z.post("done", k="tyres", day=T - 3, km=870000)["ok"] and not z.post("item", k="oil", key="lkm", value=870000)["ok"])
z.post("done", k="tyres", day=T + 1, km=200000); i = [q for q in z.get("records", year=0, today=T)["items"] if q["km"] == 200000][0]; check("a removed record takes its reading along", z.state(T + 1)["km"]["last"] == 200000 and z.post("remove", id=i["id"])["ok"] and z.state(T + 1)["km"]["last"] == 92450)

# the unit's clock
z.post("done", k="cabin", day=T + 4000, km=0); z.post("done", k="cabin", day=T, km=0); check("a record of a day to come does not hide the right one", z.item("cabin", T)["lday"] == T)
s = z.state(100); check("the clock turned back: nothing is lost or wild", s["km"]["now"] == 92450 and s["km"]["known"] and s["records"] == 3, s["km"])

z.post("km", km=99999, day=T + 300); s = z.state(T)["km"]; check("a reading of a day to come does not count today", s["now"] == 92450 and s["rate"] < 90000, s)
check("and gives way to a right one", not z.post("km", km=100100, day=T + 1)["ok"] and z.post("km", km=100100, day=T + 1, force=1)["ok"] and z.state(T + 1)["km"]["last"] == 100100)

# much of it
q = Unit(); q.post("km", km=1000, day=T - 900)
for n in range(12): q.post("km", km=1000 + 70 * (n + 1) * 5, day=T - 900 + (n + 1) * 5)
q.post("km", km=1000 + 75 * 895, day=T - 5); q.post("km", km=1000 + 75 * 900, day=T); check("few readings lately: the average keeps an older one", 74000 <= q.state(T)["km"]["rate"] <= 76000, q.state(T)["km"])
q.post("item", k="air", key="mo", value=6); q.post("item", k="air", key="lday", value=day(2026, 8, 31)); check("six months after 31 August", q.item("air", T)["due"] == day(2027, 2, 28), q.item("air", T))
q.post("done", k="wash", day=day(2025, 12, 31), ct=700); q.post("done", k="wash", day=day(2026, 1, 1), ct=300); check("this year's costs are only this year's", q.state(T)["spent"] == 300 and q.get("records", year=2025)["total"] == 700)
q.kill(); f = os.path.join(q.data, "book.json"); d = json.load(open(f, encoding="utf-8")); d["odo"] = [{"d": T - 500 + n, "km": 1000 + n} for n in range(400)]; d["log"] = [{"id": n + 1, "k": "wash", "d": T, "km": 0, "ct": 1, "due": 0, "e": 0, "r": 0} for n in range(3999)]; json.dump(d, open(f, "w")); q.start()
check("a full book says so", q.state(T)["records"] == 3999 and not q.post("done", k="wash", day=T, ct=1)["ok"] and q.state(T)["records"] == 3999, q.state(T)["records"])
check("the 401st reading takes the place of the oldest", q.post("km", km=5000, day=T)["ok"]); d = json.load(open(f, encoding="utf-8")); check("and there are 400", len(d["odo"]) == 400 and d["odo"][0]["km"] == 1001 and d["odo"][-1]["km"] == 5000 and d["next"] == 4000, (len(d["odo"]), d["odo"][0], d["next"]))
check("another version takes over", not q.post("quit", **{"for": q.state(T)["version"]})["ok"] and q.post("quit", **{"for": "9.9.9"})["ok"] and q.proc.wait(5) == 0); q.start(); check("and finds the book", q.state(T)["records"] == 3999)
for one in (u, w, v, x, y, z, q): one.end()
finish()
