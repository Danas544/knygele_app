#!/usr/bin/env python3
"""Runs build/pkg/KnygeleService.exe, the very file for the unit, in an ARM emulator, and writes into its book.
With "old" it finds a book that is there already; with "copy" it sends the book over its own TLS to a stand-in for GitHub (needs
openssl), and with "github" it goes to the real one with a key that is none. It shows that the ARM program is sound, not how it looks: the screen itself is not here."""
import json
import os
import select
import shutil
import socket
import struct
import sys
import tempfile
import threading
import time
import traceback
import urllib.parse
import urllib.request

import pefile
from unicorn import Uc, UcError, UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_ARM
from unicorn.arm_const import *

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = tempfile.mkdtemp(prefix="book-emu-")
APP = os.path.join(ROOT, "HDD3", "Qt", "0x000000C8", "app")
os.makedirs(os.path.dirname(APP))
shutil.copytree(os.path.join(HERE, "build", "pkg"), APP)
STUBS, HEAP, HEAP_SIZE, STACKS, STACK = 0x70000000, 0x20000000, 0x08000000, 0x60000000, 0x100000
R = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3]
REGS = R + [UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7, UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11, UC_ARM_REG_R12, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_CPSR]
VREGS = [UC_ARM_REG_D0 + i for i in range(32)]
BAD = 0xFFFFFFFF

pe = pefile.PE(os.path.join(APP, "KnygeleService.exe"))
CPU = os.environ.get("CPU", "A9")                        # A9: the processor of an IHU 3.0; A15: of a 3.2
uc = Uc(UC_ARCH_ARM, UC_MODE_ARM)
uc.ctl_set_cpu_model({"A9": UC_CPU_ARM_CORTEX_A9, "A15": UC_CPU_ARM_CORTEX_A15}[CPU])
base = pe.OPTIONAL_HEADER.ImageBase
uc.mem_map(base, (pe.OPTIONAL_HEADER.SizeOfImage + 0xFFFF) & ~0xFFFF)
uc.mem_write(base, bytes(pe.get_memory_mapped_image()))
uc.mem_map(HEAP, HEAP_SIZE); uc.mem_map(STACKS, STACK * 128); uc.mem_map(STUBS, 0x10000)
uc.reg_write(UC_ARM_REG_C1_C0_2, uc.reg_read(UC_ARM_REG_C1_C0_2) | 0xF << 20); uc.reg_write(UC_ARM_REG_FPEXC, 0x40000000)
names = []
for e in pe.DIRECTORY_ENTRY_IMPORT:
    for i in e.imports:
        uc.mem_write(i.address, struct.pack("<I", STUBS + 4 * len(names))); names.append(i.name.decode())
uc.mem_write(STUBS, b"\x1e\xff\x2f\xe1" * 0x4000)       # bx lr

MODE = uc.reg_read(UC_ARM_REG_CPSR) & ~0x20


class Again(Exception): pass


class Thread:
    def __init__(self, n, pc, r0=0, r2=0):
        self.pc, self.regs, self.v = pc, [r0, 0, r2] + [0] * 10 + [STACKS + STACK * (n + 1) - 64, STUBS + 0xFFF0, MODE | (0x20 if pc & 1 else 0)], [0] * 32
        self.wait, self.dead = None, False


threads, now, error, handles, mutexes, named, log = [], None, 0, {}, {}, {}, []
top = HEAP + 64
sizes, free = {}, {}


def alloc(n):
    global top
    n = (n + 31) & ~15
    if free.get(n): a = free[n].pop(); uc.mem_write(a, bytes(n))
    else:
        a = top; top += n
        if top > HEAP + HEAP_SIZE: raise SystemExit("the program uses more than 128 MB")
    sizes[a] = n
    return a


def rd(a, n): return bytes(uc.mem_read(a, n))
def u32(a): return struct.unpack("<I", rd(a, 4))[0]
def w32(a, v): uc.mem_write(a, struct.pack("<I", v & BAD))
def wide(a):
    s = b""
    while s[-2:] != b"\0\0" or len(s) % 2: s += rd(a + len(s), 2)
    return s[:-2].decode("utf-16-le")
def cstr(a):
    s = b""
    while not s.endswith(b"\0"): s += rd(a + len(s), 1)
    return s[:-1]
def path(a): return ROOT + wide(a).replace("\\", os.sep)
def handle(o): h = 0x100 + 4 * len(handles); handles[h] = o; return h
def err(e): global error; error = e
def timed(ms):
    """True once the time of a waiting call is over"""
    if now.wait is None: now.wait = time.time() + (1e9 if ms == BAD else ms / 1000)
    return time.time() >= now.wait


def CreateFileW(n, access, share, sa, disp, *_):
    p = path(n)
    try:
        if disp == 3 or (disp == 4 and os.path.exists(p)): f = open(p, "r+b" if access & 0x40000000 else "rb")
        elif disp in (2, 4): f = open(p, "w+b")
        else: raise SystemExit("CreateFileW with %d" % disp)
        return handle(f)
    except OSError: err(2); return BAD
def ReadFile(h, buf, n, got, _): d = handles[h].read(n); uc.mem_write(buf, d); w32(got, len(d)); return 1
def WriteFile(h, buf, n, put, _): handles[h].write(rd(buf, n)); w32(put, n); return 1
def FlushFileBuffers(h): handles[h].flush(); return 1
def SetFilePointer(h, d, _, how): return handles[h].seek(struct.unpack("<i", struct.pack("<I", d))[0], how)
def GetFileSize(h, _): return os.fstat(handles[h].fileno()).st_size
def GetFileAttributesW(n): p = path(n); return BAD if not os.path.exists(p) else 0x10 if os.path.isdir(p) else 0x80
def CreateDirectoryW(n, _):
    try: os.mkdir(path(n)); return 1
    except OSError: return 0
def DeleteFileW(n):
    try: os.remove(path(n)); return 1
    except OSError: err(2); return 0
def MoveFileW(a, b):
    try: os.rename(path(a), path(b)); return 1
    except OSError: err(183); return 0
def FindFirstFileW(*_): return BAD
def CloseHandle(h):
    o = handles.pop(h, None) if not isinstance(handles.get(h), Thread) else None
    if hasattr(o, "close"): o.close()
    handles.setdefault(h, None); return 1
def CreateFileMappingW(f, sa, prot, hi, lo, n): k = wide(n); named.setdefault(k, alloc(lo)); return handle(k)
def MapViewOfFile(h, *_): return named[handles[h]]
def CreateMutexW(sa, own, n): err(0); h = handle("mutex"); mutexes[h] = [None, 0]; return h
def WaitForSingleObject(h, ms):
    m = mutexes[h]
    if m[1] and m[0] is not now: raise Again
    m[0] = now; m[1] += 1; return 0
def ReleaseMutex(h):
    m = mutexes[h]
    if m[0] is not now or not m[1]: raise SystemExit("a mutex is released by who does not have it")
    m[1] -= 1; return 1
def CreateThread(sa, stack, fn, arg, flags, tid): t = Thread(len(threads), fn, arg); threads.append(t); w32(tid, len(threads)); return handle(t)
def Sleep(ms):
    if not timed(ms): raise Again
    return 0
def GetTickCount(): return int(time.time() * 1000) & BAD
def GetLastError(): return error
WSAGetLastError = GetLastError
def GetModuleFileNameW(h, out, n): p = "\\HDD3\\Qt\\0x000000C8\\app\\KnygeleService.exe"; uc.mem_write(out, (p + "\0").encode("utf-16-le")); return len(p)
def GetSystemTime(a): t = time.gmtime(); uc.mem_write(a, struct.pack("<8H", t.tm_year, t.tm_mon, (t.tm_wday + 1) % 7, t.tm_mday, t.tm_hour, t.tm_min, t.tm_sec, 0)); return 0
def LoadLibraryW(n): return 0                            # nothing that is looked up late: no firewall, no routes
def GetProcAddressW(*_): return 0
def LocalAlloc(flags, n): return alloc(n)
def LocalFree(a):
    if a:
        n = sizes.pop(a, None)
        if n is None: raise SystemExit("memory at %x is given back twice, or was never taken" % a)
        free.setdefault(n, []).append(a)
    return 0
def MultiByteToWideChar(cp, f, s, n, out, cap):
    d = (cstr(s) if n == BAD else rd(s, n)).decode("utf-8", "replace") + ("\0" if n == BAD else ""); b = d.encode("utf-16-le")
    if cap and len(b) // 2 > cap: err(122); return 0
    if cap: uc.mem_write(out, b)
    return len(b) // 2
def WideCharToMultiByte(cp, f, s, n, out, cap, *_): b = wide(s).encode() + b"\0"; uc.mem_write(out, b[:cap]) if cap else None; return len(b)
def OutputDebugStringW(a): log.append(wide(a).strip()); return 0
def TerminateProcess(*_): raise SystemExit("the program ended itself: " + "\n".join(log[-5:]))


port = None
def WSAStartup(*_): return 0
def new_socket(*_): s = socket.socket(); s.setblocking(False); return handle(s)
def ioctlsocket(*_): return 0
def getsockopt(s, level, name, val, n): w32(val, handles[s].getsockopt(socket.SOL_SOCKET, socket.SO_ERROR)); return 0
def bind(s, a, n): global port; handles[s].bind(("127.0.0.1", 0)); port = handles[s].getsockname()[1]; return 0
def listen(s, n): handles[s].listen(5); return 0
def accept(s, a, n): c, _ = handles[s].accept(); c.setblocking(False); return handle(c)
def connect(s, a, n):
    d = rd(a, 8)
    try: handles[s].connect((socket.inet_ntoa(d[4:8]), struct.unpack(">H", d[2:4])[0])); return 0
    except BlockingIOError: err(10035); return BAD
def closesocket(s): handles[s].close(); return 0
def recv(s, buf, n, f):
    try: d = handles[s].recv(n); uc.mem_write(buf, d); return len(d)
    except BlockingIOError: err(10035); return BAD
    except OSError as e: err(getattr(e, "winerror", 0) or 10054); return BAD
def send(s, buf, n, f):
    try: return handles[s].send(rd(buf, n))
    except BlockingIOError: err(10035); return BAD
    except OSError as e: err(getattr(e, "winerror", 0) or 10054); return BAD
def do_select(n, r, w, e, tv):
    sets = [[u32(p + 4 + 4 * i) for i in range(u32(p))] if p else [] for p in (r, w, e)]
    ready = select.select(*[[handles[h] for h in x] for x in sets], 0)
    if not any(ready):
        if not timed(u32(tv) * 1000 + u32(tv + 4) // 1000 if tv else BAD): raise Again
    total = 0
    for p, hs, ok in zip((r, w, e), sets, ready):
        if p:
            hs = [h for h in hs if handles[h] in ok]; total += len(hs); w32(p, len(hs))
            for i, h in enumerate(hs): w32(p + 4 + 4 * i, h)
    return total
def gethostbyname(n):
    try: ips = socket.gethostbyname_ex(cstr(n).decode())[2]
    except OSError: err(11001); return 0
    a = alloc(256); w32(a, n); w32(a + 4, a + 60); uc.mem_write(a + 8, struct.pack("<HHI", 2, 4, a + 16)); w32(a + 60, 0)
    for i, ip in enumerate(ips[:8]): w32(a + 16 + 4 * i, a + 100 + 4 * i); uc.mem_write(a + 100 + 4 * i, socket.inet_aton(ip))
    return a


here = dict(globals(), socket=new_socket, select=do_select)
table = [here.get(n) or (lambda *_, n=n: (_ for _ in ()).throw(SystemExit("not played: " + n))) for n in names]
counts = [f.__code__.co_argcount if not f.__code__.co_flags & 4 else 7 for f in table]
hit = []
uc.hook_add(UC_HOOK_CODE, lambda u, a, n, _: (hit.append(a), u.emu_stop()), begin=STUBS, end=STUBS + 0xFFFF)


def run(t):
    """one thread until it has to wait; True if it got anywhere"""
    global now
    now = t
    uc.reg_write(UC_ARM_REG_CPSR, t.regs[-1])
    for r, v in zip(REGS[:-1], t.regs): uc.reg_write(r, v)
    for r, v in zip(VREGS, t.v): uc.reg_write(r, v)
    moved = False
    for _ in range(4000):
        if not STUBS <= t.pc < STUBS + 0x10000:
            hit.clear()
            uc.emu_start(t.pc, 0)
            if not hit: raise SystemExit("stopped at %x" % uc.reg_read(UC_ARM_REG_PC))
            t.pc = hit[-1]
        i = (t.pc - STUBS) // 4
        if i >= len(names): t.dead = True; return True   # the thread's function returned
        sp = uc.reg_read(UC_ARM_REG_SP); a = [uc.reg_read(r) for r in R] + list(struct.unpack("<3I", rd(sp, 12)))
        try: v = table[i](*a[:counts[i]])
        except Again: break
        t.wait = None; moved = True
        uc.reg_write(UC_ARM_REG_R0, (v or 0) & BAD)
        t.pc = uc.reg_read(UC_ARM_REG_LR)
        if t.pc & 1: uc.reg_write(UC_ARM_REG_CPSR, uc.reg_read(UC_ARM_REG_CPSR) | 0x20)
        else: uc.reg_write(UC_ARM_REG_CPSR, uc.reg_read(UC_ARM_REG_CPSR) & ~0x20)
        if names[i] in ("ReleaseMutex", "Sleep"): break
    t.regs = [uc.reg_read(r) for r in REGS]; t.v = [uc.reg_read(r) for r in VREGS]
    return moved


OLD = "old" in sys.argv                                  # begins with a book that is there already
if OLD:
    os.makedirs(os.path.join(os.path.dirname(APP), "data"))
    json.dump({"v": 1, "next": 301, "year": 15000, "asked": 1, "odo": [{"d": 20717, "km": 82550}, {"d": 20817, "km": 87450}], "items": [], "log": [{"id": 1, "k": "oil", "d": 20767, "km": 1, "ct": 0, "due": 0, "e": 1, "r": 0}]
               + [{"id": n + 2, "k": "wash", "d": 20800 - n, "km": 0, "ct": 100, "due": 0, "e": 0, "r": 0} for n in range(299)]}, open(os.path.join(os.path.dirname(APP), "data", "book.json"), "w"))
results = []
def check(name, ok, detail=""): results.append(ok); print("%s  %s%s" % ("ok  " if ok else "FAIL", name, "" if ok else "  -> %s" % str(detail)[:700]), flush=True)


WEB = next((a for a in ("copy", "github") if a in sys.argv), None)
if WEB:
    sys.path.insert(0, os.path.join(HERE, "tests"))
    from fakes import KEY, REPO, GitHub, sha
    hub = GitHub()
    data = os.path.join(os.path.dirname(APP), "data"); os.makedirs(data, exist_ok=True)
    json.dump({"v": 1, "repo": REPO, "key": KEY, "on": 1, "sha": "", "tried": "", "at": 0}, open(os.path.join(data, "cloud.json"), "w"))
if WEB == "copy":
    import ssl, subprocess
    c = lambda n: os.path.join(ROOT, n)
    def openssl(*a): subprocess.run(["openssl"] + list(a), check=True, capture_output=True, env=dict(os.environ, MSYS_NO_PATHCONV="1"))
    open(c("x.cnf"), "w").write("[req]\ndistinguished_name=d\n[d]\n[ca]\nbasicConstraints=critical,CA:TRUE\n[ee]\nbasicConstraints=CA:FALSE\nsubjectAltName=DNS:api.github.com,DNS:github.com\n")
    openssl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", c("ca.key"), "-out", c("ca.pem"), "-subj", "/CN=Test CA", "-days", "30", "-config", c("x.cnf"), "-extensions", "ca")
    openssl("req", "-newkey", "rsa:2048", "-nodes", "-keyout", c("ee.key"), "-out", c("ee.csr"), "-subj", "/CN=api.github.com", "-config", c("x.cnf"))
    openssl("x509", "-req", "-in", c("ee.csr"), "-CA", c("ca.pem"), "-CAkey", c("ca.key"), "-CAcreateserial", "-out", c("ee.pem"), "-days", "30", "-extfile", c("x.cnf"), "-extensions", "ee")
    open(os.path.join(APP, "cacert.pem"), "a").write("\n" + open(c("ca.pem")).read())
    x = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); x.load_cert_chain(c("ee.pem"), c("ee.key")); hub.server.socket = x.wrap_socket(hub.server.socket, server_side=True)
    plain = connect
    def connect(s, a, n):
        if struct.unpack(">H", rd(a + 2, 2))[0] == 443: uc.mem_write(a + 2, struct.pack(">H", hub.server.server_address[1]) + socket.inet_aton("127.0.0.1"))
        return plain(s, a, n)
    table[names.index("connect")] = connect


def user():
    """what the screen would do, from outside"""
    T = 20817
    def call(method, p, **q):
        with urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:%d/api/%s?%s" % (port, p, urllib.parse.urlencode(q)), method=method), timeout=60) as r: return json.loads(r.read())
    item = lambda k, d=T: [i for i in call("GET", "state", today=d)["items"] if i["k"] == k][0]
    try:
        while port is None: time.sleep(0.05)
        if WEB:
            def until(ok, seconds):
                end = time.time() + seconds
                while time.time() < end:
                    c = call("GET", "cloud")
                    if ok(c) and not c["busy"]: break
                    time.sleep(0.2)
                return c
            f = os.path.join(data, "book.json"); mine = lambda: open(f, "rb").read()
            call("POST", "km", km=87450, day=T)
            if WEB == "github": c = until(lambda c: c["state"] == "badkey", 60); check("GitHub itself, over the program's own TLS, refuses a key that is none", c["state"] == "badkey", (c, log[-6:])); call("POST", "cloud", do="signin"); c = until(lambda c: c["sign"] == 2 or c["why"], 30); check("and gives our app a code to sign in with", c["sign"] == 2 and len(c["code"]) == 9, c); time.sleep(7); c = call("GET", "cloud"); check("and waits for the phone", c["sign"] == 2 and c["why"] == "", c); call("POST", "cloud", do="cancel"); results.append(None); return
            c = until(lambda c: c["state"] == "ok", 60); check("the ARM program sends the book over its own TLS", c["state"] == "ok" and hub.file == mine(), (c, log[-8:]))
            for n in range(120): call("POST", "done", k="wash", day=T, ct=1000 + n)
            until(lambda c: c["state"] == "ok" and hub.file == mine(), 40); check("a longer one too, byte for byte", hub.file == mine() and json.load(open(os.path.join(data, "cloud.json")))["sha"] == sha(mine()), len(hub.file))
            there = hub.file; hub.file = there.replace(b"87450", b"88450"); call("POST", "done", k="wash", day=T, ct=1); c = until(lambda c: c["state"] == "found", 40)
            check("another book there is asked about", c["state"] == "found" and c["found"]["records"] == 120, c); call("POST", "cloud", do="restore"); s = call("GET", "state", today=T); check("and given back", s["km"]["now"] == 88450 and s["records"] == 120, s["km"]); until(lambda c: c["state"] == "ok", 20); call("POST", "cloud", do="forget"); hub.client, hub.ok, hub.lasts = None, True, 28800; call("POST", "cloud", do="signin"); c = until(lambda c: not c["sign"] and c["state"] in ("ok", "found"), 30); check("signed in with a code, on github.com and api.github.com", c["state"] in ("ok", "found") and json.load(open(os.path.join(data, "cloud.json")))["refresh"] == hub.refresh, (c, log[-6:])); results.append(None); return
        if OLD:
            s = call("GET", "state", today=T); check("it reads the book there is", s["km"]["now"] == 87450 and s["records"] == 300 and s["trouble"] == "", (s["km"], s["records"]))
            o = item("oil"); check("and its reckoned kilometres", o["about"] and o["lkm"] == 85000 and o["leftKm"] == 12550, o)
            g = call("GET", "records", year=2026, today=T); check("all its costs", g["total"] == 29900 and len(g["items"]) == 300, g["total"])
            results.append(None); return
        s = call("GET", "state", today=T); check("it starts and answers", not s["km"]["known"] and len(s["items"]) == 15, s)
        call("POST", "km", km=87450, day=T); call("POST", "volvo", left=21300, today=T, day=T - 100)
        o = item("oil"); check("the owner's rule on the ARM program: 6 300 km", (o["leftKm"], o["lday"], o["state"]) == (6300, T - 100, "fine"), o)
        call("POST", "km", km=80000, day=T - 200); s = call("GET", "state", today=T + 10); check("the odometer goes on by what is driven", s["km"]["rate"] == 37250 and s["km"]["now"] == 87822, s["km"])
        call("POST", "done", k="oil", day=T, km=87450, ct=14990); o = item("oil"); check("done: 15 000 km or a year", (o["leftKm"], o["left"]) == (15000, 365), o)
        call("POST", "done", k="tpvca", day=T, ct=18450, due=T + 365); call("POST", "done", k="fuel", day=T - 60, ct=6240)
        g = call("GET", "records", year=2026); check("the costs", g["total"] == 39680 and [k["k"] for k in g["kinds"]] == ["tpvca", "oil", "fuel"], g)
        f = os.path.join(os.path.dirname(APP), "data", "book.json"); d = json.load(open(f, encoding="utf-8")); check("kept in its file", len(d["log"]) == 3 and len(d["odo"]) == 2 and not os.path.exists(f + ".tmp"), d)
        link = named["KnygeleLink"]; n = u32(link); check("the words for the tile", n and n % 2 == 0 and rd(link + 4, 64).split(b"\0")[0].decode("utf-8") == "Vasarinės padangos nuo 2027-04-01", rd(link, 68))
    except Exception: check("no surprise", False, traceback.format_exc())
    results.append(None)


threads.append(Thread(0, base + pe.OPTIONAL_HEADER.AddressOfEntryPoint, 0, alloc(4)))
named["KnygelePermit"] = alloc(1024)
threading.Thread(target=user, daemon=True).start()
began, beat, seq = time.time(), 0, 0
while None not in results and time.time() - began < 100:
    # the screen's half of the network permit (view/permit_view.h): grants what is asked
    p = named["KnygelePermit"]; w32(p, GetTickCount() or 1); want = u32(p + 4)
    if want != u32(p + 264): w32(p + 268, 1); w32(p + 264, want)
    if not any([run(t) for t in list(threads) if not t.dead]): time.sleep(0.002)
print("\n".join(log[-14:]))
print("%d checks, %d failed, %.0f s, %d kB of memory used at most" % (len(results) - 1, results.count(False), time.time() - began, (top - HEAP) // 1024))
shutil.rmtree(ROOT, ignore_errors=True)
sys.stdout.flush()
os._exit(1 if False in results or None not in results else 0)
