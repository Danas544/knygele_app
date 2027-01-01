"""the copy online: sent after each change, never over a book that is not this one, given back after the app was removed"""
import json
import os
import time

from fakes import KEY, REPO, GitHub
from harness import Unit, check, day, finish

T = day(2026, 12, 30)
hub = GitHub()
u = Unit(server=hub.url)
mine = lambda x: open(os.path.join(x.data, "book.json"), "rb").read()
def same(x, seconds=12):
    end = time.time() + seconds
    while time.time() < end and (hub.file != mine(x) or x.cloud()["state"] != "ok"): time.sleep(0.1)
    return hub.file == mine(x) and x.cloud()["state"] == "ok"

u.post("km", km=87450, day=T); time.sleep(3.6)
check("without a key nothing is asked of anybody", u.cloud()["state"] == "nokey" and not hub.asked, hub.asked)
u.post("cloud", do="signin"); end = time.time() + 5
while u.cloud()["sign"] != 2 and time.time() < end: time.sleep(0.05)
c = u.cloud(); check("a code to enter on the phone", c["sign"] == 2 and c["code"] == "WDJB-0001" and c["state"] == "nokey", c)
time.sleep(2.5); n = sum(p == "/login/oauth/access_token" for _, p in hub.asked); check("asked no more often than GitHub wants", 1 <= n <= 3 and u.cloud()["sign"] == 2, n)
u.post("cloud", do="cancel"); n = len(hub.asked); time.sleep(1.5); check("given up: nobody is asked any more", u.cloud()["sign"] == 0 and u.cloud()["code"] == "" and len(hub.asked) <= n + 1, hub.asked[n:])
hub.error = "access_denied"; c = u.login(hub); check("said no on the phone", c["why"] == "denied" and c["state"] == "nokey", c)
hub.error = "expired_token"; u.login(hub, False); u.cloud(look=1); time.sleep(3.2); check("too late: another code by itself", hub.codes >= 4, hub.codes); u.post("cloud", do="cancel")
def chosen(repos, why):
    hub.repos = repos; u.login(hub, False); end = time.time() + 6
    while u.cloud()["why"] != why and time.time() < end: time.sleep(0.05)
    c = u.cloud(); check("the repository to choose: " + why, c["sign"] == 3 and c["why"] == why and c["state"] == "nokey" and not hub.history, c); u.post("cloud", do="cancel")
usual = hub.repos; x = lambda n, p=True: {"name": n, "full_name": "Zmogus/" + n, "private": p}
chosen([], "none"); chosen([x("a"), x("b")], "many"); chosen([x("a", False)], "public")
hub.repos = [x("a"), x("b")] + usual; hub.asked.clear()
c = u.login(hub); check("signed in, and the one with the usual name is taken", c["repo"] == REPO and c["state"] != "nokey", c); hub.repos = usual
check("the first copy is the book, byte for byte", same(u), (u.cloud(), hub.asked)); hub.asked = [a for a in hub.asked if "/repos/" in a[1]]
check("the repository was asked about first", hub.asked[0] == ("GET", "/repos/" + REPO), hub.asked)
u.post("done", k="oil", day=T, km=87450, ct=14990); check("a change is sent by itself", same(u)); n = len(hub.asked)
u.again(); time.sleep(3.6); check("started again with nothing new: looked at, nothing sent", all(m == "GET" for m, _ in hub.asked[n:]) and len(hub.asked) == n + 2 and u.cloud()["state"] == "ok", hub.asked[n:])
log = open(os.path.join(u.data, "knygele.log"), encoding="utf-8").read(); check("the key is in no log and no answer", KEY not in log and KEY not in json.dumps([u.cloud(), u.get("log"), u.state(T)]))
hub.swallow = True; u.post("done", k="wash", day=T, ct=1200); u.cloud("failed"); u.post("done", k="wash", day=T, ct=1300); u.post("cloud", do="now")
check("the answer was lost on the way: it goes on without asking", same(u) and len(hub.history) == 4, (u.cloud(), len(hub.history)))
hub.down = True; u.post("done", k="wash", day=T, ct=1400); check("GitHub does not work: said so", u.cloud("failed")["state"] == "failed"); hub.down = False; u.post("cloud", do="now"); check("and later it does", same(u))
hub.write = False; u.post("done", k="wash", day=T, ct=1500); check("a key that may only read", u.cloud("nowrite")["state"] == "nowrite"); hub.write = True; u.post("cloud", do="now"); same(u)
u.post("cloud", do="off"); n = len(hub.asked); u.post("done", k="wash", day=T, ct=1600); time.sleep(3.8); check("switched off: nothing goes out", u.cloud()["state"] == "off" and len(hub.asked) == n); u.post("cloud", do="on"); check("on again: sent", same(u))

# the app was removed and installed again
w = Unit(server=hub.url); w.login(hub); c = w.cloud("found"); kept = hub.file
check("a new app finds the book that is there", c["state"] == "found" and c["empty"] and c["found"]["ok"] and c["found"]["km"] == 87450 and c["found"]["records"] == u.state(T)["records"], c)
w.post("km", km=10, day=T); time.sleep(3.8); check("and writes nothing over it unasked", hub.file == kept)
check("it is taken", w.post("cloud", do="restore")["ok"]); a, b = w.state(T), u.state(T); check("everything is back", (a["km"], a["items"], a["spent"], a["records"]) == (b["km"], b["items"], b["spent"], b["records"]), a)
check("what was here is kept aside", os.path.isfile(os.path.join(w.data, "book-old1.json"))); check("and it goes on from there", same(w)); w.post("done", k="fuel", day=T, ct=5000); check("with what is new", same(w))

# two cars with one key
u.post("done", k="parking", day=T, ct=100); c = u.cloud("found"); check("changed elsewhere meanwhile: asked, not written over", c["state"] == "found" and hub.file == mine(w), c)
u.post("cloud", do="keep"); check("the owner keeps this one", same(u) and mine(w) in hub.history)

# a book that was lost, or emptied
w.kill(); [os.remove(os.path.join(w.data, f)) for f in os.listdir(w.data) if f.startswith("book.json")]; w.start(); kept = hub.file
c = w.cloud("found"); w.kill(); w.start(); c = w.cloud("wait", 5); check("an empty book never takes its place", hub.file == kept, c)
for f in ("book.json", "book.json.bak"): open(os.path.join(u.data, f), "w").write("x")
u.again(); u.post("km", km=5, day=T); c = u.cloud("found"); check("nor one begun after a broken one", c["state"] == "found" and hub.file == kept and c["found"]["ok"], c); u.post("cloud", do="restore"); check("the broken one is back", u.state(T)["km"]["now"] == 87450 and u.state(T)["trouble"] == "")
hub.file = b"<html>"; v = Unit(server=hub.url); v.post("km", km=7, day=T); v.login(hub); c = v.cloud("found"); check("something else is there: not taken for a book", c["state"] == "found" and not c["found"]["ok"] and not v.post("cloud", do="restore")["ok"] and v.state(T)["km"]["now"] == 7, c)
v.post("cloud", do="keep"); check("it can be replaced", same(v))

held = open(os.path.join(v.data, "cloud.json"), "rb"); r = v.post("cloud", do="forget"); held.close()
check("a key that cannot be removed is not said to be", not r["ok"] and v.cloud()["state"] != "nokey", r)
v.post("cloud", do="forget"); check("the key is gone from the files", v.cloud()["state"] == "nokey" and not any(KEY.encode() in open(os.path.join(v.data, f), "rb").read() for f in os.listdir(v.data)))
n = len(hub.history); hub.private = False; v.post("km", km=8, day=T); v.login(hub); check("a public repository gets nothing", v.cloud("public")["state"] == "public" and len(hub.history) == n); hub.private = True
v.post("cloud", do="now"); v.cloud("found"); v.post("cloud", do="keep"); same(v)

# keys that end
v.post("cloud", do="forget"); hub.lasts = 28800; v.login(hub); old = hub.key; check("a key that lasts eight hours", same(v) and hub.renewed == 0, v.cloud())
f = os.path.join(v.data, "cloud.json"); v.kill(); j = json.load(open(f)); j["until"] = 1000; json.dump(j, open(f, "w")); v.start(); v.post("km", km=9, day=T)
check("it ended: the next one is fetched, and kept", same(v) and hub.renewed == 1 and hub.key != old and json.load(open(f))["key"] == hub.key and json.load(open(f))["refresh"] == hub.refresh, (v.cloud(), hub.renewed))
hub.key = "ghu_other"; v.post("km", km=10, day=T); check("refused before its time: the same", same(v) and hub.renewed == 2, v.cloud())
hub.key, hub.refresh = "ghu_other", "gone"; v.post("km", km=11, day=T); check("taken back on GitHub: sign in again", v.cloud("badkey")["state"] == "badkey", v.cloud())
s = json.load(open(f))["sha"]; v.login(hub); check("signed in again, it goes on without asking", same(v) and s, v.cloud())
log = open(os.path.join(v.data, "knygele.log"), encoding="utf-8").read(); check("no key in the log", "ghu_" not in log and "ghr_" not in log and "github_pat_" not in log)
finish()
