"""the copy online when something goes wrong here: a broken or missing book, a repository opened to all, another key meanwhile"""
import glob
import json
import os
import time

from fakes import KEY, REPO, GitHub
from harness import Unit, check, day, finish

T = day(2026, 12, 30)
GOOD = "saugykla = %s\nraktas = %s\n" % (REPO, KEY)


def car():
    """a car with three records, all of them online"""
    hub = GitHub(); u = Unit(server=hub.url); u.post("km", km=87450, day=T)
    for n in range(3): u.post("done", k="wash", day=T, ct=1000 + n)
    u.stick(GOOD); u.cloud(look=1); u.cloud("ok"); u.stick(None)
    return hub, u
def spoil(u, *names):
    u.kill()
    for n in names: open(os.path.join(u.data, n), "w").write("x")
def cars(n): return [car() for _ in range(n)]


(h1, a), (h2, b), (h3, c), (h4, d) = cars(4)
keep = [h.file for h in (h1, h2, h3)]
# A: broken, no internet, a new reading, off, and only then internet; B: asked, not answered, off; C: all of it gone; D: only the newest is broken
h1.down = h3.down = True
spoil(a, "book.json", "book.json.bak"); a.start(); a.post("km", km=90000, day=T); time.sleep(3.6); a.again(); h1.down = False
spoil(b, "book.json", "book.json.bak"); b.start(); b.post("km", km=90000, day=T); first = b.cloud("found")["state"]; b.again()
c.kill(); [os.remove(f) for f in glob.glob(os.path.join(c.data, "book.json*"))]; c.start(); c.post("km", km=90000, day=T); c.again(); h3.down = False
before = h4.file; spoil(d, "book.json"); d.start(); left = d.state(T)["records"]
for u in (a, c): u.post("cloud", do="now")
check("broken, and off before there was internet: asked", a.cloud("found")["state"] == "found" and h1.file == keep[0], a.cloud())
check("asked, not answered, started again: asked again", first == "found" and b.cloud("found")["state"] == "found" and h2.file == keep[1], b.cloud())
check("no book at all any more: asked", c.cloud("found")["state"] == "found" and h3.file == keep[2], c.cloud())
check("an older book here than there: asked", left == 2 and d.cloud("found")["state"] == "found" and h4.file == before, (left, d.cloud()))
d.post("cloud", do="restore"); check("and the newer one is back", d.state(T)["records"] == 3 and d.cloud("ok")["state"] == "ok", d.cloud())

# opened to all later on
n = len(h4.history); h4.private = False; d.post("done", k="wash", day=T, ct=7); check("a repository that became public gets nothing more", d.cloud("public")["state"] == "public" and len(h4.history) == n, d.cloud()); h4.private = True
d.post("cloud", do="now"); check("private again: it goes on", d.cloud("ok")["state"] == "ok" and len(h4.history) == n + 1)

# the power went between the two steps of writing cloud.json
d.kill(); f = os.path.join(d.data, "cloud.json"); os.rename(f, f + ".tmp"); d.start(); check("the key is found in the file just written", d.cloud("ok")["state"] == "ok" and os.path.exists(f) and not os.path.exists(f + ".tmp"), d.cloud())

# another key while the old one is being used: nothing of the one counts for the other
real, late = h4.server.RequestHandlerClass.go, []
def slow(self, put): late.append(1); time.sleep(0.25); real(self, put)
h4.server.RequestHandlerClass.go = slow
bad = []
for n in range(8):
    d.stick(GOOD); d.cloud(look=1); d.post("done", k="wash", day=T, ct=100 + n); d.post("cloud", do="now"); time.sleep(0.15 + 0.1 * n)
    d.stick(GOOD.replace("Zmogus", "Kitas")); d.cloud(look=1)
    s = d.cloud("norepo", 6); j = json.load(open(f))
    if s["state"] != "norepo" or j["sha"] or j["tried"]: bad.append((n, s["state"], j["sha"], j["tried"]))
check("a repository changed in the middle: nothing of the old one is taken over", not bad, bad)
finish()
