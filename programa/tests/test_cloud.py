"""the copy online: sent after each change, never over a book that is not this one, given back after the app was removed"""
import json
import os
import time

from fakes import KEY, REPO, GitHub
from harness import Unit, check, day, finish

T = day(2026, 12, 30)
GOOD = "saugykla = %s\r\nraktas = %s\r\n" % (REPO, KEY)
hub = GitHub()
u = Unit(server=hub.url)
mine = lambda x: open(os.path.join(x.data, "book.json"), "rb").read()
def same(x, seconds=12):
    end = time.time() + seconds
    while time.time() < end and (hub.file != mine(x) or x.cloud()["state"] != "ok"): time.sleep(0.1)
    return hub.file == mine(x) and x.cloud()["state"] == "ok"

u.post("km", km=87450, day=T); time.sleep(3.6)
check("without a key nothing is asked of anybody", u.cloud()["state"] == "nokey" and not hub.asked, hub.asked)
for text, want in (("", "empty"), ("raktas = ghp_abcdefghijklmnopqrstuvwxyz0123456789", "wide"), ("raktas = " + KEY, "norepo"), ("saugykla = ../..\nraktas = " + KEY, "norepo"), ("saugykla = a/b/c\nraktas = " + KEY, "norepo")):
    u.stick(text); c = u.cloud(look=1); check("a stick that is no good: " + want, c["stick"] == want and c["state"] == "nokey", c)
u.stick(GOOD, "kitas.txt"); check("another file is not read", u.cloud(look=1)["stick"] == "nofile")
u.stick(GOOD); check("the stick is not looked at unasked", u.cloud()["state"] == "nokey")
check("the key is read", u.cloud(look=1)["stick"] == "read"); check("the first copy is the book, byte for byte", same(u), (u.cloud(), hub.asked)); u.stick(None)
check("the repository was asked about first", hub.asked[0] == ("GET", "/repos/" + REPO), hub.asked)
u.post("done", k="oil", day=T, km=87450, ct=14990); check("a change is sent by itself", same(u)); n = len(hub.asked)
u.again(); time.sleep(3.6); check("started again with nothing new: nobody is asked", len(hub.asked) == n and u.cloud()["state"] == "ok", hub.asked[n:])
log = open(os.path.join(u.data, "knygele.log"), encoding="utf-8").read(); check("the key is in no log and no answer", KEY not in log and KEY not in json.dumps([u.cloud(), u.get("log"), u.state(T)]))
hub.swallow = True; u.post("done", k="wash", day=T, ct=1200); u.cloud("failed"); u.post("done", k="wash", day=T, ct=1300); u.post("cloud", do="now")
check("the answer was lost on the way: it goes on without asking", same(u) and len(hub.history) == 4, (u.cloud(), len(hub.history)))
hub.down = True; u.post("done", k="wash", day=T, ct=1400); check("GitHub does not work: said so", u.cloud("failed")["state"] == "failed"); hub.down = False; u.post("cloud", do="now"); check("and later it does", same(u))
hub.write = False; u.post("done", k="wash", day=T, ct=1500); check("a key that may only read", u.cloud("nowrite")["state"] == "nowrite"); hub.write = True; u.post("cloud", do="now"); same(u)
u.post("cloud", do="off"); n = len(hub.asked); u.post("done", k="wash", day=T, ct=1600); time.sleep(3.8); check("switched off: nothing goes out", u.cloud()["state"] == "off" and len(hub.asked) == n); u.post("cloud", do="on"); check("on again: sent", same(u))

# the app was removed and installed again
w = Unit(server=hub.url); w.stick(GOOD); w.cloud(look=1); c = w.cloud("found"); kept = hub.file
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
hub.file = b"<html>"; v = Unit(server=hub.url); v.post("km", km=7, day=T); v.stick(GOOD); v.cloud(look=1); c = v.cloud("found"); check("something else is there: not taken for a book", c["state"] == "found" and not c["found"]["ok"] and not v.post("cloud", do="restore")["ok"] and v.state(T)["km"]["now"] == 7, c)
v.post("cloud", do="keep"); check("it can be replaced", same(v))

held = open(os.path.join(v.data, "cloud.json"), "rb"); r = v.post("cloud", do="forget"); held.close()
check("a key that cannot be removed is not said to be", not r["ok"] and v.cloud()["state"] != "nokey", r)
v.post("cloud", do="forget"); check("the key is gone from the files", v.cloud()["state"] == "nokey" and not any(KEY.encode() in open(os.path.join(v.data, f), "rb").read() for f in os.listdir(v.data)))
c = v.cloud(look=1); check("and not read again while the stick is in", c["state"] == "nokey" and c["stick"] == "held", c); v.again(); v.stick(None); v.cloud(look=1)
n = len(hub.history); hub.private = False; v.post("km", km=8, day=T); v.stick(GOOD); v.cloud(look=1); check("a public repository gets nothing", v.cloud("public")["state"] == "public" and len(hub.history) == n); hub.private = True
v.stick(GOOD.replace("x1Y_", "zzzz")); v.cloud(look=1); check("a key that is not accepted", v.cloud("badkey")["state"] == "badkey"); v.stick(GOOD.replace("Zmogus", "Kitas")); v.cloud(look=1); check("a repository the key does not open", v.cloud("norepo")["state"] == "norepo")
finish()
