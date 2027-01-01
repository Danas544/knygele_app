#!/usr/bin/env python3
"""Makes the app's pictures (needs Pillow). The results are in the repository, so this is only needed to change them.

The unit scales the whole canvas, so what is drawn in assets/ takes up only 68 % of it, as in Homebrew and Weather: SIZES."""
import math
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIZES = {"app_pane": (84, 56), "icon": (84, 56), "mini": (80, 54), "tile_icon": (176, 120)}      # canvas, drawing


W, NONE = (255, 255, 255, 255), (0, 0, 0, 0)


def drawn(what, n=64):
    """an icon, white, in a grid of 24"""
    im = Image.new("RGBA", (n * 8, n * 8)); d, u = ImageDraw.Draw(im), n * 8 / 24
    w = int(2 * u)
    at = lambda *p: [(x * u, y * u) for x, y in p]
    ring = lambda x, y, r, f=None, t=w: d.ellipse(at((x - r, y - r), (x + r, y + r)), outline=W, width=t, fill=f)
    dot = lambda x, y, r, f=W: d.ellipse(at((x - r, y - r), (x + r, y + r)), fill=f)
    box = lambda x, y, X, Y, r, f=W: d.rounded_rectangle(at((x, y), (X, Y)), r * u, fill=f)
    frame = lambda x, y, X, Y, r: d.rounded_rectangle(at((x, y), (X, Y)), r * u, outline=W, width=w)
    line = lambda *p, t=2, f=W: (d.line(at(*p), fill=f, width=int(t * u), joint="curve"), [dot(x, y, t / 2, f) for x, y in (p[0], p[-1])])
    drop = lambda x, y, s, f=W: (dot(x, y + 2.2 * s, 5.4 * s, f), d.polygon(at((x, y - 9.4 * s), (x + 4.95 * s, y), (x - 4.95 * s, y)), fill=f))
    shield = lambda f: d.polygon(at((12, 2), (20, 5), (20, 11.5), (18.3, 16.2), (15.6, 19.6), (12, 22), (8.4, 19.6), (5.7, 16.2), (4, 11.5), (4, 5)), fill=f)
    wrench = lambda: (line((6, 18), (15, 9), t=4), dot(16.4, 7.6, 5.4), d.polygon(at((16.2, 7.8), (17.5, .5), (23.5, 6.5)), fill=NONE))
    if what == "oil": drop(12, 11.6, 1.06); line((8.8, 14.4), (10, 16.8), t=1.6, f=NONE)
    if what in ("service", "repair"):
        wrench()
        if what == "repair": line((5, 6), (18.5, 19.5), t=2.6)
    if what == "ta": frame(4, 4, 20, 22, 2); box(8, 2, 16, 6.4, 1); line((8, 14), (11, 17), (16.4, 10.8))
    if what == "tpvca": shield(W); line((8, 12), (11, 15), (16, 9), f=NONE)
    if what == "kasko": shield(W); line((12, 7.5), (12, 16), f=NONE); line((7.8, 11.7), (16.2, 11.7), f=NONE)
    if what == "tyres":
        ring(12, 12, 10, t=int(3.4 * u)); ring(12, 12, 4.4, t=int(1.6 * u))
        for k in range(5): line((12 + 1.2 * math.sin(k * 1.2566), 12 - 1.2 * math.cos(k * 1.2566)), (12 + 6.4 * math.sin(k * 1.2566), 12 - 6.4 * math.cos(k * 1.2566)), t=1.3)
    if what == "brakes": ring(12, 12, 9.6); ring(12, 12, 3.2); [dot(12 + 6.2 * math.sin(k * 1.0472), 12 - 6.2 * math.cos(k * 1.0472), .9) for k in range(6)]; box(15.5, 1.5, 23, 11, 1.6)
    if what == "fluid": drop(9.6, 11.6, .96); line((19.4, 5), (19.4, 13)); dot(19.4, 17.6, 1.4)
    if what == "erad": drop(8.4, 11.6, .96); d.polygon(at((19.6, 3.4), (14.6, 12.6), (18, 12.6), (17, 20.6), (22.8, 10.4), (19.2, 10.4)), fill=W)
    if what == "gearbox": [(line((x, 6), (x, 18)), dot(x, 5, 2.1), dot(x, 19, 2.1)) for x in (5, 12)]; line((19, 6), (19, 12)); dot(19, 5, 2.1); line((5, 12), (19, 12))
    if what == "cabin":
        for k in range(3):
            y = 6 + 6 * k; d.line([(x * u, (y + 1.7 * math.sin((x - 3) / 18 * 4 * math.pi)) * u) for x in [3 + i * .25 for i in range(73)]], fill=W, width=w)
    if what == "air": frame(3, 5, 21, 19, 2); [line((x, 8.6), (x, 15.4), t=1.6) for x in (7.5, 10.5, 13.5, 16.5)]
    if what == "plugs": d.polygon(at((14, 1.5), (4.5, 13.6), (11, 13.6), (9.6, 22.5), (19.5, 10), (13, 10)), fill=W)
    if what == "belt": ring(7, 16, 4.6); ring(17.6, 7.4, 3.8); line((4, 12.4), (14.4, 4.8), t=1.6); line((9.6, 20), (20.4, 10.4), t=1.6)
    if what == "battery": frame(2.5, 7, 21.5, 20, 1.6); box(5, 4, 9, 8, .6); box(15, 4, 19, 8, .6); line((6, 13.5), (9.6, 13.5), t=1.6); line((14.4, 13.5), (18, 13.5), t=1.6); line((16.2, 11.7), (16.2, 15.3), t=1.6)
    if what == "parts":
        [line((12, 12), (12 + 9.6 * math.sin(k * math.pi / 4), 12 - 9.6 * math.cos(k * math.pi / 4)), t=3.4) for k in range(8)]; dot(12, 12, 7.4); dot(12, 12, 3.2, NONE)
    if what == "wash": box(2.5, 14, 21.5, 19.4, 1.8); d.polygon(at((5, 14.4), (7.4, 9.4), (16.6, 9.4), (19, 14.4)), fill=W); dot(7, 19.6, 2.2); dot(17, 19.6, 2.2); [line((x, 2.6), (x, 5.6), t=1.8) for x in (7, 12, 17)]
    if what == "fuel": box(4, 3, 14, 20, 1.4); box(2.8, 19, 15.2, 21.4, .6); box(6.2, 5.4, 11.8, 10.4, .5, NONE); d.line(at((14, 12.5), (16.6, 12.5), (16.6, 17.4), (20, 17.4), (20, 8.2), (17, 5)), fill=W, width=int(1.6 * u), joint="curve")
    if what == "parking": box(3, 3, 21, 21, 3.6); line((9.4, 17.4), (9.4, 7.2), t=2.4, f=NONE); d.arc(at((7.4, 6), (16.4, 13.6)), -90, 90, fill=NONE, width=int(2.4 * u)); line((9.4, 7.2), (11.8, 7.2), t=2.4, f=NONE); line((9.4, 12.4), (11.8, 12.4), t=2.4, f=NONE)
    if what == "tax": d.polygon(at((12, 2), (21.5, 8), (2.5, 8)), fill=W); [box(x, 10, x + 2.6, 17, .4) for x in (4.6, 10.7, 16.8)]; box(2.5, 18.6, 21.5, 21.4, .6)
    if what == "other": [dot(x, 12, 2.3) for x in (5, 12, 19)]
    if what == "jobs": [(ring(5, y, 2.6, t=int(1.6 * u)), line((11, y), (21, y), t=2.2)) for y in (5.4, 12, 18.6)]
    if what == "costs": [box(x, y, x + 4, 21, .8) for x, y in ((3, 12), (10, 4), (17, 8.6))]
    if what == "add": line((12, 4.4), (12, 19.6), t=2.8); line((4.4, 12), (19.6, 12), t=2.8)
    if what == "check": line((4.4, 12.6), (9.8, 18), (19.8, 6.8), t=2.8)
    if what == "calendar": frame(3, 4.4, 21, 21, 2); box(3, 5, 21, 10, 1.4); [line((x, 2.8), (x, 6.4)) for x in (8, 16)]; [dot(x, y, 1.2) for x in (8, 12, 16) for y in (13.6, 17.2)]
    if what == "chevron_left": line((15, 5.4), (8.4, 12), (15, 18.6), t=2.4)
    if what == "chevron_right": line((9, 5.4), (15.6, 12), (9, 18.6), t=2.4)
    if what == "bin": box(6, 8, 18, 21.4, 1.6); box(4, 4.6, 20, 6.8, .6); box(9, 2.6, 15, 5, .8); [line((x, 11.2), (x, 18), t=1.5, f=NONE) for x in (10, 14)]
    if what == "book":                                       # the app's own sign: a service book with a tick in it
        d.polygon(at((12, 6), (3, 3.6), (3, 18.6), (12, 21)), fill=W); d.polygon(at((12, 6), (21, 3.6), (21, 18.6), (12, 21)), fill=W)
        line((12, 6), (12, 21), t=1.2, f=NONE); line((14.4, 12.6), (16, 14.2), (19, 9.6), t=1.5, f=NONE); [line((5.4, y), (9.4, y + 1), t=1.3, f=NONE) for y in (8.4, 11.6, 14.8)]
    return im.resize((n, n), Image.LANCZOS)


def app_icon(canvas, size):
    s = size * 4
    im = Image.new("RGBA", (s, s))
    for y in range(s):
        k = y / s
        ImageDraw.Draw(im).line((0, y, s, y), fill=tuple(int(a + (b - a) * k) for a, b in zip((38, 150, 128), (12, 74, 72))) + (255,))
    p = drawn("book", int(s * .74)); im.alpha_composite(p, (int(s * .13), int(s * .13)))
    m = Image.new("L", (s, s)); ImageDraw.Draw(m).rounded_rectangle((0, 0, s - 1, s - 1), s * .22, fill=255); im.putalpha(m)
    out = Image.new("RGBA", (canvas, canvas))
    out.alpha_composite(im.resize((size, size), Image.LANCZOS), ((canvas - size) // 2,) * 2)
    return out


KINDS = "oil service ta tpvca kasko tyres erad gearbox brakes fluid cabin air plugs belt battery repair parts wash fuel parking tax other".split()
for name in KINDS + "jobs costs add check calendar chevron_left chevron_right bin".split():
    drawn(name).save(os.path.join(HERE, "qml", "icons", name + ".png"), optimize=True)
for name, (canvas, size) in SIZES.items():
    app_icon(canvas, size).save(os.path.join(HERE, "assets", name + ".png"), optimize=True)
