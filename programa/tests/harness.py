"""harness.py - the real service (the PC build) against a folder that stands in for the unit"""
import atexit
import datetime
import json
import mmap
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SVC = os.path.join(HERE, "build", "host", "booksvc.exe")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tests"))
failed, count, units = [], 0, []


def check(name, ok, detail=""):
    global count
    count += 1
    if not ok:
        failed.append(name)
    print("%s  %s%s" % ("ok  " if ok else "FAIL", name, "" if ok else "  -> %s" % (str(detail)[:600],)), flush=True)
    return ok


def finish():
    print("%d checks, %d failed%s" % (count, len(failed), ": " + "; ".join(failed) if failed else ""), flush=True)
    for u in units:                                                # os._exit leaves nothing to atexit
        if u.proc.poll() is None: u.kill()
        shutil.rmtree(u.root, ignore_errors=True)
    os._exit(1 if failed else 0)


def day(y, m, d): return (datetime.date(y, m, d) - datetime.date(1970, 1, 1)).days


class Unit:
    LINK = struct.Struct("<I64s")                                  # core/link.h

    def __init__(self, link=False, server=None):
        self.proc, self.server = None, server
        units.append(self)
        atexit.register(lambda: self.proc and self.proc.kill())
        self.root = tempfile.mkdtemp(prefix="sensus-book-")
        self.data = os.path.join(self.root, "HDD3", "Qt", "0x000000C8", "data")
        os.makedirs(os.path.join(self.root, "HDD3", "Qt", "0x000000C8", "app"))
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        self.link_name = self.link = None
        if link and os.name == "nt":
            self.link_name = "KnygeleTest%d" % self.port
            self.link = mmap.mmap(-1, self.LINK.size, tagname=self.link_name)
        self.start()

    def start(self):
        a = [SVC, "--root", self.root, "--port", str(self.port)] + (["--link", self.link_name] if self.link else []) + (["--server", self.server] if self.server else [])
        self.proc = subprocess.Popen(a, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            try:
                self.get("log")
                return
            except OSError:
                time.sleep(0.05)
        raise SystemExit("the service does not answer")

    def stick(self, text, name="knygele-raktas.txt"):
        """a USB stick with one file; None: taken out"""
        d = os.path.join(self.root, "UH1")
        shutil.rmtree(d, ignore_errors=True)
        if text is not None:
            os.makedirs(d)
            open(os.path.join(d, name), "w", encoding="utf-8").write(text)

    def cloud(self, state=None, seconds=12, look=0):
        """how the copy is, once it is so"""
        end = time.time() + seconds
        while True:
            c = self.get("cloud", look=look)
            if state is None or (c["state"] == state and not c["busy"]) or time.time() > end: return c
            time.sleep(0.1)

    def kill(self):
        self.proc.kill()
        self.proc.wait()

    def again(self):
        self.kill()
        self.start()

    def end(self):
        self.kill()
        if self.link:
            self.link.close()
        shutil.rmtree(self.root, ignore_errors=True)

    def ask(self, method, path, q):
        url = "http://127.0.0.1:%d/api/%s%s" % (self.port, path, "?" + urllib.parse.urlencode(q) if q else "")
        try:
            with urllib.request.urlopen(urllib.request.Request(url, method=method), timeout=10) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return json.loads(e.read().decode("utf-8"))

    def get(self, path, **q): return self.ask("GET", path, q)
    def post(self, path, **q): return self.ask("POST", path, q)
    def state(self, today): return self.get("state", today=today)
    def item(self, k, today): return [i for i in self.state(today)["items"] if i["k"] == k][0]
    def tile(self): return self.link[4:68].split(b"\0")[0].decode("utf-8")
