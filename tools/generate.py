#!/usr/bin/env python3
"""The Builder's Base: pixel-art SVG generator for a GitHub profile README.

    python3 generate.py            write every file next to this script
    banner("dusk")                 -> svg text, phase in dawn | day | dusk | night
    door("JOBXY", "teal", "case")  -> svg text, one project door
    inventory()                    -> svg text, the hotbar

Standard library only. All art and lettering is original and drawn on an integer
pixel grid: static pixels are painted on a Canvas, then merged into rectangles.
"""
import math
import os
import random

HERE = os.path.dirname(os.path.abspath(__file__))

# ------------------------------------------------------------------ canvas ---


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.p = [[None] * w for _ in range(h)]

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.p[y][x] = c

    def get(self, x, y):
        return self.p[y][x] if 0 <= x < self.w and 0 <= y < self.h else None

    def rect(self, x, y, w, h, c):
        for j in range(y, y + h):
            for i in range(x, x + w):
                self.set(i, j, c)

    def frame(self, x, y, w, h, c):
        self.rect(x, y, w, 1, c)
        self.rect(x, y + h - 1, w, 1, c)
        self.rect(x, y, 1, h, c)
        self.rect(x + w - 1, y, 1, h, c)

    def line(self, x0, y0, x1, y1, c):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in range(n + 1):
            self.set(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), c)

    def sprite(self, x, y, rows, pal, flip=False):
        for j, r in enumerate(rows):
            if flip:
                r = r[::-1]
            for i, ch in enumerate(r):
                if ch in pal:
                    self.set(x + i, y + j, pal[ch])

    def svg(self):
        """Merge pixels into maximal-ish rects, one <path> per colour."""
        out, live = {}, {}
        for y in range(self.h + 1):
            runs = {}
            if y < self.h:
                x, row = 0, self.p[y]
                while x < self.w:
                    c = row[x]
                    x0 = x
                    while x < self.w and row[x] == c:
                        x += 1
                    if c:
                        runs[(x0, x - x0, c)] = 1
            nxt = {}
            for k, (y0, hh) in live.items():
                if k in runs:
                    nxt[k] = (y0, hh + 1)
                    del runs[k]
                else:
                    out.setdefault(k[2], []).append((k[0], y0, k[1], hh))
            for k in runs:
                nxt[k] = (y, 1)
            live = nxt
        s = []
        for c, rs in out.items():
            flat = [q for q in rs if q[3] == 1]  # one pixel rows are cheaper as strokes
            if len(flat) > 8:
                rs = [q for q in rs if q[3] > 1]
                d, px, py = [], None, None
                for x, y, w, h in flat:
                    if px is None:
                        d.append("M%d %d.5h%d" % (x, y, w))
                    else:
                        d.append(("m%d %d" % (x - px, y - py)).replace(" -", "-") + "h%d" % w)
                    px, py = x + w, y
                s.append('<path stroke="%s" d="%s"/>' % (c, "".join(d)))
            if not rs:
                continue
            d, px, py = [], None, None
            for x, y, w, h in rs:
                if px is None:
                    d.append("M%d %d" % (x, y))
                else:
                    d.append(("m%d %d" % (x - px, y - py)).replace(" -", "-"))
                d.append("h%dv%dh-%dz" % (w, h, w))
                px, py = x, y
            s.append('<path fill="%s" d="%s"/>' % (c, "".join(d)))
        return "".join(s)


def R(x, y, w, h, c, extra=""):
    return '<rect x="%s" y="%s" width="%s" height="%s" fill="%s"%s/>' % (x, y, w, h, c, (" " + extra) if extra else "")


def sprite(rows, pal, x=0, y=0, flip=False):
    c = Canvas(max(map(len, rows)) + x, len(rows) + y)
    c.sprite(x, y, rows, pal, flip)
    return c.svg()


def G(inner, cls="", t="", style=""):
    a = ""
    if t:
        a += ' transform="translate(%s)"' % t
    if cls:
        a += ' class="%s"' % cls
    if style:
        a += ' style="%s"' % style
    return "<g%s>%s</g>" % (a, inner)


def disc(cx, cy, r):
    """Pixels of a stepped circle."""
    return [(x, y) for y in range(cy - r, cy + r + 1) for x in range(cx - r, cx + r + 1)
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r + r * 0.6]


def glow(cx, cy, rx, ry, colour, alpha, px=1, steps=3):
    """Light pool: translucent steps with a dithered falloff, screen-blended."""
    x0, y0 = cx - rx, cy - ry
    c = Canvas(2 * rx // px + 1, 2 * ry // px + 1)
    for j in range(c.h):
        for i in range(c.w):
            f = 1 - math.hypot((i * px - rx) / rx, (j * px - ry) / ry)
            lv = int(f * steps * 1.25 + dith(i + x0, j + y0))
            if f > 0 and lv > 0:
                c.p[j][i] = "%s%02x" % (colour, int(255 * alpha * min(lv, steps) / steps))
    return '<g class="scr" transform="translate(%d %d)%s">%s</g>' % (x0, y0, " scale(%d)" % px if px > 1 else "", c.svg())


BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def dith(x, y):
    return (BAYER[y & 3][x & 3] + 0.5) / 16


# ------------------------------------------------------------------- fonts ---
F57 = {  # caps, 5x7
    "A": ".###.|#...#|#...#|#####|#...#|#...#|#...#", "B": "####.|#...#|#...#|####.|#...#|#...#|####.",
    "C": ".####|#....|#....|#....|#....|#....|.####", "D": "####.|#...#|#...#|#...#|#...#|#...#|####.",
    "E": "#####|#....|#....|####.|#....|#....|#####", "F": "#####|#....|#....|####.|#....|#....|#....",
    "G": ".####|#....|#....|#..##|#...#|#...#|.####", "H": "#...#|#...#|#...#|#####|#...#|#...#|#...#",
    "I": "###|.#.|.#.|.#.|.#.|.#.|###", "J": "..###|...#.|...#.|...#.|...#.|#..#.|.##..",
    "K": "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#", "L": "#....|#....|#....|#....|#....|#....|#####",
    "M": "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#", "N": "#...#|##..#|##..#|#.#.#|#..##|#..##|#...#",
    "O": ".###.|#...#|#...#|#...#|#...#|#...#|.###.", "P": "####.|#...#|#...#|####.|#....|#....|#....",
    "Q": ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#", "R": "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
    "S": ".####|#....|#....|.###.|....#|....#|####.", "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..",
    "U": "#...#|#...#|#...#|#...#|#...#|#...#|.###.", "V": "#...#|#...#|#...#|#...#|#...#|.#.#.|..#..",
    "W": "#...#|#...#|#...#|#.#.#|#.#.#|##.##|#...#", "X": "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
    "Y": "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..", "Z": "#####|....#|...#.|..#..|.#...|#....|#####",
    "0": ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.", "1": ".#.|##.|.#.|.#.|.#.|.#.|###",
    "2": "####.|....#|....#|.###.|#....|#....|#####", "3": "####.|....#|....#|.###.|....#|....#|####.",
    "4": "#...#|#...#|#...#|#####|....#|....#|....#", "5": "#####|#....|#....|####.|....#|....#|####.",
    "6": ".###.|#....|#....|####.|#...#|#...#|.###.", "7": "#####|....#|...#.|..#..|..#..|..#..|..#..",
    "8": ".###.|#...#|#...#|.###.|#...#|#...#|.###.", "9": ".###.|#...#|#...#|.####|....#|....#|.###.",
    "+": "...|...|.#.|###|.#.|...|...", ",": "..|..|..|..|..|.#|#.", ".": ".|.|.|.|.|.|#", "-": "...|...|...|###|...|...|...", " ": "..|..|..|..|..|..|..",
}
BOLD = {  # caps for signs: two pixel stems, 6x7. Missing ones are smeared from F57
    "M": "##...##|###.###|#######|##.#.##|##...##|##...##|##...##",
    "W": "##...##|##...##|##...##|##.#.##|#######|###.###|##...##",
    "N": "##..##|###.##|######|##.###|##..##|##..##|##..##",
    "K": "##..##|##.##.|####..|###...|####..|##.##.|##..##",
    "X": "##..##|##..##|.####.|..##..|.####.|##..##|##..##",
    "Y": "##..##|##..##|.####.|..##..|..##..|..##..|..##..",
    "V": "##..##|##..##|##..##|##..##|##..##|.####.|..##..",
    "J": "...###|....##|....##|....##|....##|##..##|.####.",
    "I": "##|##|##|##|##|##|##", "A": ".####.|##..##|##..##|######|##..##|##..##|##..##",
    "O": ".####.|##..##|##..##|##..##|##..##|##..##|.####.",
    "S": ".#####|##....|##....|.####.|....##|....##|#####.",
    "B": "#####.|##..##|##..##|#####.|##..##|##..##|#####.",
    "U": "##..##|##..##|##..##|##..##|##..##|##..##|.####.",
}
TAG = {  # tagline face, bold with 5px x-height
    "I": "####|.##.|.##.|.##.|.##.|.##.|####|....", "s": ".....|.....|.####|##...|.###.|...##|####.|.....",
    "e": ".....|.....|.###.|##.##|#####|##...|.####|.....", "l": "##|##|##|##|##|##|##|..",
    "i": "##|..|##|##|##|##|##|..", "k": "##...|##...|##.##|####.|###..|####.|##.##|.....",
    "t": ".##.|.##.|####|.##.|.##.|.##.|..##|....", "b": "##...|##...|####.|##.##|##.##|##.##|####.|.....",
    "u": ".....|.....|##.##|##.##|##.##|##.##|.####|.....", "d": "...##|...##|.####|##.##|##.##|##.##|.####|.....",
    "r": "....|....|##.#|####|##..|##..|##..|....", "n": ".....|.....|####.|##.##|##.##|##.##|##.##|.....",
    ",": "..|..|..|..|..|##|##|#.", " ": "..|..|..|..|..|..|..|..",
}
F35 = {
    "A": ".#.|#.#|###|#.#|#.#", "B": "##.|#.#|##.|#.#|##.", "C": ".##|#..|#..|#..|.##", "D": "##.|#.#|#.#|#.#|##.",
    "E": "###|#..|##.|#..|###", "G": ".##|#..|#.#|#.#|.##", "H": "#.#|#.#|###|#.#|#.#", "I": "#|#|#|#|#",
    "J": "..#|..#|..#|#.#|.#.", "K": "#.#|#.#|##.|#.#|#.#", "M": "#...#|##.##|#.#.#|#...#|#...#",
    "N": "#..#|##.#|#.##|#..#|#..#", "O": ".#.|#.#|#.#|#.#|.#.", "P": "##.|#.#|##.|#..|#..",
    "R": "##.|#.#|##.|#.#|#.#", "S": ".##|#..|.#.|..#|##.", "T": "###|.#.|.#.|.#.|.#.", "V": "#.#|#.#|#.#|#.#|.#.",
    "W": "#...#|#...#|#.#.#|##.##|#...#", "X": "#.#|#.#|.#.|#.#|#.#", "Y": "#.#|#.#|.#.|.#.|.#.", ".": ".|.|.|.|#", ",": "..|..|..|.#|#.",
    "L": "#..|#..|#..|#..|###", "U": "#.#|#.#|#.#|#.#|###", "Q": ".##.|#..#|#..#|#.#.|.#.#",
    "F": "###|#..|##.|#..|#..", "Z": "###|..#|.#.|#..|###", "/": "..#|..#|.#.|#..|#..",
    " ": "..|..|..|..|..",
}


def bold(ch):
    if ch in BOLD:
        return BOLD[ch].split("|")
    out = []
    for r in F57[ch].split("|"):
        r = r + "."
        out.append("".join("#" if r[i] == "#" or (i and r[i - 1] == "#") else "." for i in range(len(r))))
    return out


def glyphs(text, face):
    return [bold(c) if face == "bold" else face[c].split("|") for c in text]


def text_w(text, face, gap=1):
    return sum(len(g[0]) + gap for g in glyphs(text, face)) - gap


def text(c, x, y, s, face, col, gap=1):
    for g in glyphs(s, face):
        c.sprite(x, y, g, {"#": col})
        x += len(g[0]) + gap


# ---------------------------------------------------------------- palettes ---
PHASES = {
    "dawn": dict(
        sky=["#6f9bcf", "#98b6df", "#c4c8e6", "#efc9d6", "#ffd9c0", "#fff0cc"],
        far="#a9a9cf", near="#7a86b4", cloud="#fff1ec", cloud2="#f0c3cf",
        ghi="#a9c97a", g="#6f9f6a", gd="#43706a", dhi="#a06a62", d="#7d5054", dd="#553a4c",
        shi="#9a93b4", s="#706b92", sd="#4d496f", whi="#c98f66", w="#96604f", wd="#643f4a",
        ink="#2a2140", letter="#fff6dc", letter2="#f6c98f", letter3="#c9835f"),
    "day": dict(
        sky=["#3f8fd6", "#57a8e4", "#78c0ee", "#9ad6f4", "#bfe8f6", "#e4f6ee"],
        far="#8fc3cf", near="#5b9da0", cloud="#ffffff", cloud2="#c9e6f4",
        ghi="#b4dc5e", g="#6fb84c", gd="#3b8350", dhi="#b67c4f", d="#8f5b41", dd="#643f38",
        shi="#a7b0bd", s="#7b8499", sd="#565d78", whi="#dba066", w="#ab6d48", wd="#744540",
        ink="#2b2440", letter="#fffbe6", letter2="#ffd766", letter3="#e08a3c"),
    "dusk": dict(
        sky=["#3b3f7f", "#66529b", "#a05f9f", "#df7a86", "#f7a468", "#ffd487"],
        far="#a4628f", near="#64457a", cloud="#f3a08e", cloud2="#b5699a",
        ghi="#a9b356", g="#5f8f55", gd="#355f56", dhi="#93584a", d="#6e4046", dd="#472d42",
        shi="#837ba0", s="#5b557b", sd="#3d3a5e", whi="#c47d4c", w="#89503f", wd="#57333f",
        ink="#1f1833", letter="#fff3c9", letter2="#ffc65a", letter3="#e2703f"),
    "night": dict(
        sky=["#0b1028", "#101a3c", "#172750", "#213866", "#2f4f80", "#477098"],
        far="#1f3560", near="#14224a", cloud="#33507f", cloud2="#23396a",
        ghi="#4c8a6a", g="#2a5c57", gd="#173b48", dhi="#5b4560", d="#41324f", dd="#2a2140",
        shi="#4f5880", s="#343c62", sd="#222848", whi="#8f5f58", w="#5e3f4e", wd="#3a2a42",
        ink="#0c0c20", letter="#fff3c9", letter2="#ffbf52", letter3="#dd6637"),
}
# colours that do not depend on the hour (lamps, character, screens)
INK, CREAM, GOLD, AMBER, EMBER = "#1f1833", "#fff3c9", "#ffcf5f", "#f0913f", "#c4553a"
RED, RED2, TEAL, TEAL2, MINT = "#d8465a", "#98304f", "#2f9c98", "#1f6675", "#8ff0c8"
SKIN, SKIN2 = "#f4bd90", "#d08a6c"
HAIR, HAIR2 = "#33264a", "#5b4270"

# back wall ramps, bright -> dark. Lamp-lit for dusk/night, window-lit for day/dawn
WALLS = {
    "lamp": [["#eeb06a", "#c07a5c", "#8a5060", "#573650"], ["#ffd07a", "#eba04f", "#bd6a40", "#7c4240"],
             ["#f8b860", "#cf7d45", "#96523f", "#5f363f"], ["#7fd0b4", "#43938f", "#2c6176", "#223f5c"]],
    "sun": [["#f3dcc0", "#d9b2a0", "#b58a90", "#8a6a80"], ["#ffe9b8", "#f2cc88", "#d8a468", "#a87658"],
            ["#f6d6a0", "#dcae78", "#b98460", "#8c6054"], ["#cdeee0", "#93ccc4", "#64a0a8", "#467a8c"]],
}
WALLS["rose"] = [["#f6cdb0", "#d79f98", "#a87488", "#74526f"], ["#ffdca4", "#f0b47c", "#c98460", "#8f5a54"],
                 ["#f8c794", "#d9966c", "#a96a5a", "#74484f"], ["#aee0cc", "#6cb0ac", "#457e8c", "#315a72"]]

# --------------------------------------------------------------- characters ---
CH = {"K": INK, "H": HAIR, "h": HAIR2, "S": SKIN, "s": SKIN2, "E": INK, "R": RED, "r": RED2, "T": TEAL,
      "t": TEAL2, "P": "#5a5f96", "p": "#3c3f70", "B": "#7c4a3a", "W": CREAM, "G": GOLD}
HEAD = [
    "...KKKKKK...",
    ".KKHHHHHHK..",
    "KHHHhhhHHHK.",
    "KHHHHHHHHHK.",
    "KHHHSHSSHSK.",
    "KHHSSSSSSSK.",
    "KHSSSESSESK.",
    "KKsSSESSESK.",
    ".KsSSSSSSSK.",
    "..KRRRRRRK..",
]
BODY = [
    ".KTTRRTTTTK.",
    ".KTtTTTTtTK.",
    ".KSKTTTTKSK.",
    "..KpPPPPPK..",
]
LEGS_A = ["..KpPKKPPK..", "..KBBKKBBBK.", "..KKKKKKKKK."]
LEGS_B = [".KpPK.KPPK..", ".KBBK.KBBBK.", ".KKKK.KKKKK."]

ICONS = {
    "spark": ("..W..|..G..|WGWGW|..G..|..W..", {"W": CREAM, "G": GOLD}),
    "heart": (".RR.RR.|RWRRRRR|RRRRRRr|.RRRRr.|..RRr..|...r...", {"R": RED, "r": RED2, "W": CREAM}),
    "tick": ("......M|.....MM|M...MM.|MM.MM..|.MMM...|..M....", {"M": MINT}),
}
CAT = [
    ".K..K.......",
    "KOKKOK......",
    "KOOOOOKKKKK.",
    "KKOOKOOOOOOK",
    "KOWWOOoOOoOK",
    ".KKKKKKKKKK.",
]
CATP = {"K": INK, "O": "#f0913f", "o": "#c4553a", "W": CREAM}


# ------------------------------------------------------------------ scenery ---
def sky_colour(ph, x, y, h=82):
    cols = PHASES[ph]["sky"]
    t = max(0, min(0.9999, y / h)) ** 0.92 * (len(cols) - 1)
    i = int(t)
    f = (t - i - 0.18) / 0.64  # keep flat bands between the dithered steps
    return cols[i + 1] if f > dith(x, int(y)) else cols[i]


SUN = {"dawn": (36, 62, 9), "day": (264, 15, 8), "dusk": (258, 60, 13), "night": (264, 16, 9)}


def celestial(ph):
    x, y, r = SUN[ph]
    c = Canvas(280, 100)
    if ph == "night":
        for i, j in disc(x, y, r):
            c.set(i, j, "#f6edc8")
        for i, j in disc(x - 1, y - 1, r - 1):
            c.set(i, j, "#fffbe6")
        for cx, cy, cr in ((x - 3, y - 2, 2), (x + 3, y + 3, 2), (x + 3, y - 4, 1), (x - 3, y + 5, 1)):
            for i, j in disc(cx, cy, cr):
                c.set(i, j, "#ddd2b4")
        halo = glow(x, y, 26, 26, "#9db8ff", 0.34)
    else:
        core, rim, hc = {"dawn": ("#fff8dc", "#ffe0a0", "#fff0c0"), "day": ("#fffbe0", "#ffe27a", "#fff6c0"),
                         "dusk": ("#fff0b8", "#ffd06a", "#ffd58a")}[ph]
        for i, j in disc(x, y, r):
            c.set(i, j, rim)
        for i, j in disc(x, y, r - 2):
            c.set(i, j, core)
        halo = glow(x, y, r + 20, r + 20, hc, 0.6)
    return G(halo, "pulse") + c.svg()


CLOUDS = [
    ["......####........", "...#########......", ".##############...", "##################", "..oooooooooooooo.."],
    [".....###......", "..########.##.", "##############", ".ooooooooooo.."],
    ["....#####...###.......", "..###########.....##..", "######################", "...oooooooooooooooo..."],
]


def clouds(ph):
    p = PHASES[ph]
    pal = {"#": p["cloud"], "o": p["cloud2"]}
    s = ""
    for k, y, dur, off in ((0, 7, 150, 0.08), (1, 41, 110, 0.32), (2, 20, 190, 0.02), (1, 27, 130, 0.93), (0, 46, 170, 0.86)):
        s += G(sprite(CLOUDS[k], pal), "drift", "", "animation-duration:%ds;animation-delay:-%.1fs" % (dur, dur * off)
               + ";transform:translate(%dpx,%dpx);--y:%dpx" % (off * 320 - 30, y, y))
    return s


def hills(c, ph):
    p = PHASES[ph]
    rnd = random.Random(4)
    # far range: stepped mesas; near range: treeline
    for x in range(280):
        X = x // 4 * 4
        hy = 62 - int(round((6 * math.sin(X / 31 + 0.6) + 4 * math.sin(X / 13 + 2)) / 2)) * 2
        for y in range(hy, 82):
            c.set(x, y, p["far"])
    x = -4
    while x < 282:
        w = rnd.choice((6, 8, 8, 10))
        top = 68 - int(3 * math.sin(x / 19 + 1)) - rnd.choice((0, 2, 3, 5))
        c.rect(x + 2, top, w - 4, 2, p["near"])
        c.rect(x + 1, top + 2, w - 2, 3, p["near"])
        c.rect(x, top + 5, w, 20, p["near"])
        x += w - 1


def ground(c, ph, W=280, H=100):
    p = PHASES[ph]
    rnd = random.Random(11)
    top = lambda x: 72 if x < 8 or x >= 272 else 80
    for by in range(72, 104, 8):
        for bx in range(0, W, 8):
            if by < top(bx):
                continue
            depth = (by - 80) // 8
            stone = depth >= 2 or (depth == 1 and rnd.random() < 0.38)
            a, b, d = (p["shi"], p["s"], p["sd"]) if stone else (p["dhi"], p["d"], p["dd"])
            c.rect(bx, by, 8, 8, b)
            c.rect(bx, by, 7, 1, a)
            c.rect(bx, by, 1, 6 if stone else 3, a)
            c.rect(bx + 1, by + 7, 7, 1, d)
            c.rect(bx + 7, by + 1, 1, 7, d)
            if stone:
                q = rnd.randrange(3)
                c.rect(bx + 2 + q, by + 3, 3, 1, d)
                c.set(bx + 4 + q, by + 4, d)
                c.set(bx + 2, by + 5, a)
            else:
                for _ in range(3):
                    i, j = rnd.randrange(1, 6), rnd.randrange(2, 6)
                    c.rect(bx + i, by + j, 2, 1, d if rnd.random() < 0.6 else a)
            if by == top(bx):
                c.rect(bx, by, 8, 3, p["g"])
                c.rect(bx, by, 8, 1, p["ghi"])
                for i in range(8):
                    n = (2, 1, 3, 0, 2, 0, 1, 2)[(i + bx // 8 * 3) % 8]
                    c.rect(bx + i, by + 3, 1, n, p["gd"])
                    if (i * 5 + bx) % 7 < 2:
                        c.set(bx + i, by + 1, p["ghi"])
    # gems in the rock
    for gx, gy, col, hi in ((90, 91, TEAL, MINT), (203, 91, RED, "#ff9a9a"), (146, 90, AMBER, CREAM), (20, 91, AMBER, CREAM), (258, 92, TEAL, MINT)):
        c.sprite(gx, gy, [".aa.", "abbk", "bbbk", ".kk."], {"a": hi, "b": col, "k": p["ink"]})
    # a buried chest and an old spiral shell
    k = p["ink"]
    c.sprite(112, 88, ["..kkkkkkkk..", ".kaaaaaaaak.", "kabbbbbbbbbk", "kkkkkGGkkkkk", "kabbbGGbbbbk", "kabbbbbbbbbk", "kcccccccccck", "kkkkkkkkkkkk"],
             {"k": k, "a": p["whi"], "b": p["w"], "c": p["wd"], "G": GOLD})
    # roots
    for rx, ry in ((19, 83), (19, 84), (18, 85), (18, 86), (17, 87), (24, 83), (24, 84), (25, 85), (25, 86), (26, 87), (26, 88), (22, 83), (22, 84), (22, 85)):
        c.set(rx, ry, p["whi"])
    # tufts and flowers
    for tx, f in ((11, 0), (15, RED), (33, 0), (40, GOLD), (228, 0), (230, CREAM), (268, RED), (270, 0), (276, 0), (3, GOLD)):
        ty = top(tx)
        c.set(tx, ty - 1, p["g"])
        c.set(tx + 1, ty - 2, p["ghi"])
        c.set(tx + 1, ty - 1, p["g"])
        if f:
            c.set(tx + 1, ty - 3, f)
            c.set(tx, ty - 3, f)
            c.set(tx + 1, ty - 4, f)
            c.set(tx, ty - 4, CREAM if f != CREAM else GOLD)


def tree(c, ph):
    p = PHASES[ph]
    k = p["ink"]
    # trunk with roots and a branch that holds the lantern
    c.rect(18, 50, 8, 30, p["w"])
    c.rect(18, 50, 2, 30, p["whi"])
    c.rect(24, 50, 2, 30, p["wd"])
    c.rect(16, 77, 12, 3, p["w"])
    c.rect(16, 77, 2, 1, p["whi"])
    c.rect(26, 77, 2, 3, p["wd"])
    for y in (56, 63, 70):
        c.rect(20, y, 3, 1, p["wd"])
    c.rect(26, 58, 13, 2, p["w"])
    c.rect(26, 58, 13, 1, p["whi"])
    puffs = [(8, 45, 9), (32, 46, 10), (21, 50, 9), (12, 35, 10), (29, 34, 10), (20, 27, 9)]
    leaf = {}
    for n, (cx, cy, r) in enumerate(puffs):
        for x, y in disc(cx, cy, r):
            x2, y2 = x // 2 * 2, y // 2 * 2
            d = (x2 - cx) * 0.55 + (y2 - cy)
            v = d / r + (dith(x2 // 2, y2 // 2) - 0.5) * 0.7
            leaf[(x, y)] = p["ghi"] if v < -0.55 else p["g"] if v < 0.35 else p["gd"]
    for (x, y), col in leaf.items():
        edge = any((x + a, y + b) not in leaf for a, b in ((0, 1), (1, 0), (-1, 0), (0, -1)))
        c.set(x, y, k if edge and (x + 1, y) not in leaf or edge and (x, y + 1) not in leaf else p["gd"] if edge else col)


def plank(c, x, y, w, h, p):
    c.rect(x, y, w, h, p["w"])
    c.rect(x, y, w, 1, p["whi"])
    c.rect(x, y + h - 1, w, 1, p["wd"])


def block(c, x, y, p, kind="brick"):
    a, b, d = {"brick": (p["whi"], p["w"], p["wd"]), "stone": (p["shi"], p["s"], p["sd"])}[kind]
    c.rect(x, y, 8, 8, b)
    c.rect(x, y, 8, 1, a)
    c.rect(x, y, 1, 8, a)
    c.rect(x, y + 7, 8, 1, d)
    c.rect(x + 7, y, 1, 8, d)
    if kind == "brick":
        c.rect(x + 1, y + 3, 6, 1, d)
        c.rect(x + 4, y + 1, 1, 2, d)
        c.rect(x + 2, y + 4, 1, 3, d)
    else:
        c.rect(x + 2, y + 3, 3, 1, d)
        c.set(x + 5, y + 5, a)


ROOMS = [50, 94, 138, 182]  # each 40 wide, y 50..78
LX, LY = 63, 11  # rooftop letters
PHRASES = ["I see it,", "I like it,", "I build it,", "I run it"]


def name_cells():
    """(col,row) cells of JING YUAN in 5x7, each cell is drawn 3x3."""
    x, cells, letter = 0, [], 0
    for ch in "JING YUAN":
        if ch == " ":
            x += 3
            continue
        g = F57[ch].split("|")
        for j, r in enumerate(g):
            for i, v in enumerate(r):
                if v == "#":
                    cells.append((x + i, j, letter))
        x += len(g[0]) + 1
        letter += 1
    return cells, x - 1


def window(c, ph, x, y, w, h):
    """A window cut through to the real sky of this phase."""
    p = PHASES[ph]
    for j in range(h):
        for i in range(w):
            # compress the whole sky into the pane so the hour is obvious
            c.set(x + i, y + j, sky_colour(ph, x + i, j * 78 // h + j % 4 - (j * 78 // h) % 4 + 3))
    for i in range(w):  # a scrap of the hills
        hh = 2 + int(1.5 * math.sin((x + i // 2 * 2) / 3))
        c.rect(x + i, y + h - hh, 1, hh, p["near"])
    if ph == "night":
        for i, j in ((2, 2), (w - 4, 5), (w // 2 + 2, 2), (4, h - 6)):
            c.set(x + i, y + j, CREAM)
    c.frame(x - 1, y - 1, w + 2, h + 2, p["wd"])
    c.rect(x - 2, y + h + 1, w + 4, 1, p["whi"])
    c.rect(x - 2, y + h + 2, w + 4, 1, p["wd"])


def house(c, ph):
    p = PHASES[ph]
    k = p["ink"]
    lamp = ph in ("dusk", "night")
    walls = WALLS["lamp" if lamp else "sun" if ph == "day" else "rose"]
    X0, X1 = 46, 226
    # --- rooms: back walls lit with a dithered falloff
    for r, rx in enumerate(ROOMS):
        lx, ly = [(rx + 26, 60), (rx + 26, 60) if not lamp else (rx + 12, 56), (rx + 20, 55), (rx + 22, 64)][r]
        if lamp and r == 0:
            lx, ly = rx + 8, 55
        for y in range(50, 78):
            for x in range(rx, rx + 40):
                d = math.hypot((x - lx) * 0.75, y - ly) / (8.5 if lamp else 11)
                t = d + (dith(x, y) - 0.5) * 0.75
                # wall texture
                if r == 0:
                    line = (y - 50) % 7 == 6 or ((x - rx + (4 if (y - 50) // 7 % 2 else 0)) % 10 == 9)
                elif r == 1:
                    line = (x - rx) % 6 == 5 and y < 70 or y == 70
                elif r == 2:
                    line = (y - 50) % 5 == 4
                else:
                    line = (x - rx) % 10 == 9 or (y - 50) % 14 == 13
                t += 0.55 if line else 0
                c.set(x, y, walls[r][max(0, min(3, int(t)))])
        c.rect(rx, 50, 40, 1, walls[r][3])
    # --- doorways between rooms (beam above, dark jambs behind)
    for sx in (90, 134, 178):
        c.rect(sx, 50, 4, 28, p["wd"])
        c.rect(sx + 1, 56, 2, 22, k)
        c.rect(sx, 50, 4, 6, p["w"])
        c.rect(sx, 50, 1, 6, p["whi"])
        c.rect(sx, 55, 4, 1, k)
    # --- outer walls: timber and stone footing
    for sx in (X0, X1 - 4):
        c.rect(sx, 50, 4, 28, p["w"])
        c.rect(sx, 50, 1, 28, p["whi"])
        c.rect(sx + 3, 50, 1, 28, p["wd"])
        for y in range(54, 78, 6):
            c.rect(sx, y, 4, 1, p["wd"])
    c.rect(X0 - 1, 50, 1, 28, k)
    c.rect(X1, 50, 1, 28, k)
    # --- floor slab
    c.rect(X0 - 2, 78, 184, 2, p["wd"])
    c.rect(X0 - 2, 78, 184, 1, p["whi"])
    for x in range(X0 + 6, X1, 11):
        c.set(x, 78, p["wd"])
    # --- roof deck and fascia signboard
    c.rect(X0 - 4, 36, 188, 2, p["w"])
    c.rect(X0 - 4, 36, 188, 1, p["whi"])
    c.rect(X0 - 4, 38, 188, 1, k)
    c.rect(X0 - 2, 39, 184, 11, SIGN[0])
    c.rect(X0 - 2, 39, 184, 1, SIGN[1])
    c.rect(X0 - 2, 49, 184, 1, k)
    c.rect(X0 - 3, 38, 1, 12, k)
    c.rect(X1 + 2, 38, 1, 12, k)
    for x in (X0 - 1, X1):
        c.set(x, 41, p["whi"])
        c.set(x, 47, p["whi"])
    furniture(c, ph)
    # --- chimney
    for j in range(4):
        c.rect(50, 24 + j * 3, 8, 3, p["s"])
        c.rect(50, 24 + j * 3, 8, 1, p["shi"])
        c.rect(53 if j % 2 else 55, 25 + j * 3, 1, 2, p["sd"])
        c.rect(57, 24 + j * 3, 1, 3, p["sd"])
    c.rect(48, 21, 12, 3, p["s"])
    c.rect(48, 21, 12, 1, p["shi"])
    c.rect(48, 23, 12, 1, p["sd"])
    # --- rooftop frame that carries the letters
    for y in (16, 27):
        c.rect(60, y, 150, 1, p["wd"])
        c.rect(60, y + 1, 150, 1, k)
    for x in (61, 85, 111, 134, 161, 184, 208):
        c.rect(x, 13, 1, 23, p["wd"])
        c.rect(x + 1, 13, 1, 23, k)
        c.set(x - 1, 35, k)
        c.set(x + 2, 35, k)
    # --- antenna and dish
    c.rect(217, 10, 1, 26, p["sd"])
    c.rect(218, 14, 1, 22, p["shi"])
    c.rect(214, 14, 8, 1, p["shi"])
    c.rect(215, 18, 6, 1, p["shi"])
    c.sprite(219, 25, ["....ss", "...sWs", "..sWWs", ".sWWs.", "ssWs..", "kss...", "k....."], {"s": p["sd"], "W": p["shi"], "k": k})


SIGN = ("#3a2440", "#6a4054")


SCOPE_ROWS = ["...........kk.", "..........kWWk", "........kkGWWk", "......kkGGgkk.", "....kkGGgkk...", "..kkGGgkk.....",
              ".kGGgkk.......", "kBBkk.........", ".kk..........."]
SCOPE = {(i, j) for j, q in enumerate(SCOPE_ROWS) for i, v in enumerate(q) if v != "."}
WIN1, WIN2 = (67, 53, 20, 17), (114, 53, 17, 13)


def furniture(c, ph):
    p = PHASES[ph]
    k = INK
    W, Wh, Wd = "#9a5a42", "#d0905a", "#5e3640"
    lamp = ph in ("dusk", "night")
    # -- 1. lookout: the big window, telescope, books
    window(c, ph, *WIN1)
    c.rect(76, 53, 1, 17, p["wd"])
    c.sprite(65, 57, SCOPE_ROWS, {"k": k, "W": "#a9d8f0", "G": GOLD, "g": "#d08a3a", "B": W})
    c.line(71, 65, 68, 77, k)
    c.line(72, 65, 75, 77, k)
    c.rect(71, 64, 2, 13, k)
    c.rect(51, 60, 9, 1, Wh)
    c.rect(51, 61, 9, 1, Wd)
    for i, col in enumerate((RED, TEAL, GOLD, CREAM, "#5a5f96", RED)):
        hh = (5, 6, 4, 5, 6, 4)[i]
        c.rect(51 + i, 60 - hh, 1, hh, col)
    c.rect(79, 74, 9, 4, W)
    c.rect(79, 74, 9, 1, Wh)
    c.rect(79, 76, 9, 1, Wd)
    c.rect(83, 75, 1, 2, GOLD)
    # -- 2. lounge: moodboard, sofa, cat, round window
    c.rect(96, 56, 11, 9, Wd)
    c.rect(97, 57, 9, 7, "#e8c08a")
    c.rect(98, 58, 3, 2, "#4d7fb8")
    c.rect(102, 58, 3, 2, CREAM)
    c.rect(102, 61, 2, 2, TEAL)
    c.rect(98, 61, 3, 2, CREAM)
    c.set(99, 58, CREAM)
    c.set(105, 61, RED)
    window(c, ph, *WIN2)
    c.rect(122, 53, 1, 13, p["wd"])
    c.rect(115, 71, 18, 6, RED2)
    c.rect(115, 71, 18, 1, RED)
    c.rect(116, 67, 16, 5, RED)
    c.rect(116, 67, 16, 1, "#f07a72")
    c.rect(123, 72, 1, 4, RED)
    c.rect(117, 73, 5, 1, "#b83a55")
    c.rect(125, 73, 5, 1, "#b83a55")
    c.rect(114, 69, 2, 8, RED2)
    c.rect(132, 69, 2, 8, RED2)
    c.rect(114, 69, 2, 1, "#f07a72")
    c.rect(132, 69, 2, 1, "#f07a72")
    c.rect(115, 77, 2, 1, k)
    c.rect(131, 77, 2, 1, k)
    # -- 3. workshop: tool wall, bench with the thing being built
    c.rect(153, 53, 23, 11, Wd)
    c.rect(154, 54, 21, 9, "#7c4a3e")
    c.sprite(156, 55, ["sss", "sss", ".w.", ".w.", ".w.", ".w."], {"s": "#c8c4d8", "w": Wh})
    c.sprite(161, 55, ["s.s", "sss", ".s.", ".s.", ".s.", ".s."], {"s": "#c8c4d8"})
    c.sprite(166, 55, ["ssss", "s.s.", "ssss", "..w.", "..w."], {"s": "#c8c4d8", "w": RED})
    c.sprite(171, 55, ["g", "g", "g", "s", "s"], {"s": "#c8c4d8", "g": GOLD})
    c.rect(155, 69, 22, 2, Wh)
    c.rect(155, 70, 22, 1, Wd)
    c.rect(157, 71, 2, 7, W)
    c.rect(173, 71, 2, 7, W)
    c.rect(158, 71, 1, 7, Wd)
    c.rect(174, 71, 1, 7, Wd)
    c.rect(161, 73, 10, 5, "#7c4a3e")
    c.rect(161, 73, 10, 1, Wh)
    c.rect(165, 74, 2, 2, GOLD)
    # a half finished gadget
    c.rect(161, 63, 8, 6, k)
    c.rect(162, 64, 6, 4, TEAL2)
    c.rect(162, 64, 6, 1, TEAL)
    c.rect(163, 65, 2, 2, CREAM)
    c.rect(166, 65, 1, 2, GOLD)
    c.rect(171, 66, 4, 3, RED)
    c.rect(171, 66, 4, 1, "#f07a72")
    # -- 4. control room: rack, desk, big monitor, skylight
    c.rect(210, 53, 11, 25, k)
    c.rect(211, 54, 9, 23, "#33305a")
    for j in range(5):
        c.rect(212, 55 + j * 4, 7, 3, "#1d1a38")
        c.rect(212, 55 + j * 4, 7, 1, "#5a5f96")
    c.rect(195, 70, 15, 1, Wh)
    c.rect(195, 71, 15, 1, Wd)
    c.rect(207, 72, 2, 6, W)
    c.rect(197, 72, 2, 6, W)
    c.rect(195, 57, 14, 11, k)
    c.rect(196, 58, 12, 8, "#12263a")
    c.rect(200, 68, 4, 2, k)
    # ceiling lamps
    for x in (63 if lamp else 63, 108, 150, 192):
        c.rect(x, 50, 1, 2, k)
        c.rect(x - 1, 52, 3, 1, k)
        c.rect(x - 1, 53, 3, 1, GOLD if lamp else "#b9b0b8")
        if lamp:
            c.set(x, 54, CREAM)


def yard(c, ph):
    """The unfinished wing on the right with its scaffold and crane."""
    p = PHASES[ph]
    k = p["ink"]
    # back poles of the scaffold
    for x in (230, 268):
        c.rect(x, 42, 2, 38, p["w"])
        c.rect(x, 42, 1, 38, p["whi"])
        c.rect(x + 1, 42, 1, 38, p["wd"])
    for n, (x, hh) in enumerate(((234, 3), (242, 2), (250, 1), (258, 1))):
        for j in range(hh):
            block(c, x, 72 - j * 8, p, "stone" if j == 0 else "brick")
        c.rect(x, 80 - hh * 8 - 1, 8, 1, k) if False else None
    # walkway planks
    for y, x, w in ((44, 228, 44),):
        plank(c, x, y, w, 2, p)
        c.rect(x, y + 2, w, 1, k)
    # crane mast on the roof edge + jib
    c.rect(238, 24, 3, 20, p["w"])
    c.rect(238, 24, 1, 20, p["whi"])
    c.rect(240, 24, 1, 20, p["wd"])
    for y in range(27, 43, 5):
        c.rect(238, y, 3, 1, p["wd"])
    plank(c, 230, 29, 34, 2, p)
    c.rect(230, 31, 34, 1, k)
    c.line(239, 23, 231, 28, k)
    c.line(239, 23, 262, 28, k)
    c.rect(229, 31, 5, 4, p["s"])
    c.rect(229, 31, 5, 1, p["shi"])
    # material pile
    plank(c, 262, 78, 10, 2, p)
    c.rect(263, 74, 4, 4, p["whi"])
    c.rect(263, 77, 4, 1, p["wd"])


# --------------------------------------------------------------- the banner ---
T = 24.0  # seconds, the walk through the four rooms


def kf(name, stops):
    return "@keyframes %s{%s}" % (name, "".join("%s{%s}" % (a, b) for a, b in stops))


def pct(t):
    return "%.4g%%" % (100 * t / T)


def show(name, spans, hi=1, lo=0, fade=0.0):
    """Opacity track that is `hi` inside the spans (seconds) and `lo` outside."""
    st = [("0%", "opacity:%s" % (hi if spans[0][0] <= 0 else lo))]
    for a, b in spans:
        if a > 0:
            st += [(pct(a), "opacity:%s" % lo), (pct(a + max(fade, 0.01)), "opacity:%s" % hi)]
        if b < T:
            st += [(pct(b), "opacity:%s" % hi), (pct(b + max(fade, 0.01)), "opacity:%s" % lo)]
    last = hi if spans[-1][1] >= T else lo
    st.append(("100%", "opacity:%s" % last))
    return kf(name, st)


def banner(phase="dusk"):
    ph = phase
    p = PHASES[ph]
    lit = ph in ("dusk", "night")
    power = {"night": 1.0, "dusk": 0.75, "dawn": 0.2, "day": 0.0}[ph]
    css, body = [], []

    # ---- sky
    c = Canvas(280, 82)
    for y in range(82):
        for x in range(280):
            c.set(x, y, sky_colour(ph, x, y))
    body.append(c.svg())
    if ph in ("night", "dusk", "dawn"):
        rnd = random.Random(21)
        n = {"night": 74, "dusk": 16, "dawn": 8}[ph]
        groups = [Canvas(280, 70) for _ in range(3)]
        for i in range(n):
            x, y = rnd.randrange(4, 276), int(rnd.random() ** 1.4 * (56 if ph == "night" else 20)) + 3
            g = groups[i % 3]
            g.set(x, y, "#fffbe6" if i % 4 else "#a9c8ff")
            if ph == "night" and i % 13 == 0:
                for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    g.set(x + a, y + b, "#7f9fd8")
        for i, g in enumerate(groups):
            body.append(G(g.svg(), "tw", "", "animation-delay:-%ss" % (i * 2)))
    body.append(celestial(ph))
    if ph == "night":
        s = "".join(R(-i, -i // 2 if False else -(i // 2), 1, 1, "#fffbe6" if i < 3 else "#a9c8ff", 'opacity="%.2f"' % (1 - i / 14)) for i in range(13))
        body.append(G(G(s, "shoot"), "", "20 6"))
        css.append(kf("shoot", [("0%,58%", "transform:translate(0,0);opacity:0"), ("59%", "transform:translate(4px,2px);opacity:1"),
                                ("65%", "transform:translate(46px,23px);opacity:1"), ("67%,100%", "transform:translate(56px,28px);opacity:0")]))
        css.append(".shoot{opacity:0;animation:shoot 12s steps(12) infinite;animation-timing-function:linear}")
    body.append(clouds(ph))
    css.append("@keyframes drift{from{transform:translate(-30px,var(--y))}to{transform:translate(290px,var(--y))}}"
               ".drift{animation:drift 150s steps(320) infinite}")

    c = Canvas(280, 82)
    hills(c, ph)
    body.append(c.svg())
    if ph == "dawn":  # mist pooled in the valley
        body.append(G(glow(252, 75, 44, 7, "#fff0e6", 0.75) + glow(36, 77, 26, 6, "#fff0e6", 0.75), "pulse"))
    if lit:  # someone lives in those hills too
        s = "".join(R(x, y, 1, 1, GOLD) for x, y in ((229, 73), (244, 71), (274, 70)))
        body.append(s)
    if ph in ("day", "dawn", "dusk"):
        bird = p["ink"] if ph != "day" else "#3c5a80"
        up = sprite(["b...b", ".b.b.", "..b.."], {"b": bird})
        dn = sprite([".....", "bb.bb", "..b.."], {"b": bird})
        flock = "".join(G(G(up, "fA") + G(dn, "fB"), "", t) for t in ("0 0", "8 4", "-7 5"))
        body.append(G(flock, "fly", "", "transform:translate(236px,8px)" if ph != "day" else "transform:translate(224px,40px)"))
        css.append("@keyframes fly{0%{transform:translate(-20px,20px)}50%,100%{transform:translate(300px,3px)}}"
                   ".fly{animation:fly 48s steps(320) infinite;animation-delay:-19s}")
        css.append("@keyframes fA{0%,50%{opacity:1}50.1%,100%{opacity:0}}@keyframes fB{0%,50%{opacity:0}50.1%,100%{opacity:1}}"
                   ".fA{animation:fA 1.2s infinite}.fB{opacity:0;animation:fB 1.2s infinite}")

    # ---- warm air around the building
    if power:
        body.append(G(glow(136, 58, 120, 50, "#ff9a40", round(0.34 * power, 3), 2), "pulse"))

    # ---- smoke (behind the chimney cap)
    sm = {"day": "#ffffff", "dawn": "#fbe3e0", "dusk": "#e9b7b4", "night": "#6f86b4"}[ph]
    puff = [R(1, 0, 3, 5, sm) + R(0, 1, 5, 3, sm), R(1, 0, 4, 6, sm) + R(0, 1, 6, 4, sm), R(1, 0, 2, 4, sm) + R(0, 1, 4, 2, sm)]
    for i in range(4):
        body.append(G(G(puff[i % 3], "smoke", "", "animation-delay:-%ss" % (i * 2)), "", "51 17"))
    css.append("@keyframes smoke{0%{transform:translate(0,3px);opacity:0}15%{opacity:.7}60%{opacity:.45}100%{transform:translate(-11px,-20px);opacity:0}}"
               ".smoke{opacity:0;animation:smoke 8s steps(20) infinite;animation-timing-function:steps(4)}")

    # ---- the static build
    c = Canvas(280, 100)
    yard(c, ph)
    ground(c, ph)
    tree(c, ph)
    house(c, ph)
    # letters: 3x3 tiles, outlined and extruded
    cells, nw = name_cells()
    LX0 = 136 - (nw * 3) // 2
    cs = {(a, b) for a, b, _ in cells}
    px = {(LX0 + a * 3 + i, LY + b * 3 + j) for a, b in cs for i in range(3) for j in range(3)}
    if power:
        h = Canvas(280, 48)  # neon halo: dithered by distance to the nearest lit tile
        for y in range(48):
            for x in range(LX0 - 14, LX0 + nw * 3 + 14):
                if (x, y) in px:
                    continue
                d = min((math.hypot(i, j) for i in range(-11, 12) for j in range(-11, 12) if (x + i, y + j) in px), default=99)
                lv = int((1 - d / 9) * 3.4 + dith(x, y))
                if d < 9 and lv > 0:
                    h.p[y][x] = "#ff8038%02x" % int(255 * 0.36 * power * min(lv, 4) / 4)
        body.append(G('<g class="scr">%s</g>' % h.svg(), "hum"))
    for x, y in px:  # outline + drop
        for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1), (0, 2), (1, 2), (-1, 2), (2, 1), (2, 2)):
            if (x + i, y + j) not in px:
                c.set(x + i, y + j, p["ink"])
    for x, y in px:
        if (x, y + 1) not in px:
            c.set(x, y + 1, p["letter3"])
    for a, b in cs:
        x, y = LX0 + a * 3, LY + b * 3
        c.rect(x, y, 3, 3, p["letter"])
        if (a, b + 1) not in cs:
            c.rect(x, y + 2, 3, 1, p["letter2"])
        c.set(x + 2, y + 2, p["letter2"])
    # tagline on the fascia
    tagx = []
    ws = [text_w(s, TAG) for s in PHRASES]
    spare = 172 - sum(ws)  # share the slack so the line reads as one sentence
    x = 50 - spare // 3
    for r, s in enumerate(PHRASES):
        w = ws[r]
        x = 50 + sum(ws[:r]) + spare * r // 3
        tagx.append((x, w))
        text(c, x, 41, s, TAG, "#ffdf9c" if lit else "#ffe9bd")
    static = c.svg()
    body.append(static)

    # ---- live props --------------------------------------------------------
    stay = [(0, 3.6), (5.1, 8.7), (10.2, 13.8), (15.3, 18.9)]

    # window light on the floor by day, dimmer rooms by night
    for r, rx in enumerate(ROOMS):
        a, b = stay[r]
        spans = [(max(0, a - 0.5), b + 0.4)] if r else [(0, b + 0.4), (23.4, T)]
        dim = {"night": 0.17, "dusk": 0.15, "dawn": 0.12, "day": 0.08}[ph]
        css.append(show("dm%d" % r, spans, 0, dim, 0.45))
        body.append(R(rx, 50, 40, 28, "#1a1440", 'class="dm%d" opacity="0"' % r))
        css.append(".dm%d{animation:dm%d %gs infinite}" % (r, r, T))
        # phrase highlight
        x, w = tagx[r]
        hc = Canvas(280, 50)
        text(hc, x, 41, PHRASES[r], TAG, "#ffffff" if not lit else "#fff8dc")
        css.append(show("hl%d" % r, spans, 1, 0, 0.45))
        css.append(".hl%d{opacity:0;animation:hl%d %gs infinite}" % (r, r, T))
        body.append(G(R(x - 3, 40, w + 5, 9, AMBER, 'fill-opacity=".34"') + R(x - 2, 39, w + 3, 11, AMBER, 'fill-opacity=".3"') + hc.svg(), "hl%d" % r))

    # light that spills out over the grass
    if lit:
        body.append(G(glow(136, 81, 112, 7, "#ff9a40", 0.55 * power), "pulse"))

    # life outside the windows: clouds by day, a shooting star by night
    x, y, w, h = WIN1
    x2, y2, w2, h2 = WIN2
    panes = "".join('<path d="M%d %dh%dv%dh-%dz"/>' % q for q in ((x, y, 9, 9, 9), (x + 10, y, 10, 9, 10), (x2, y2, 8, 9, 8), (x2 + 9, y2, 8, 9, 8)))
    defs = '<clipPath id="pn">%s</clipPath>' % panes
    if ph == "night":
        out = G(G("".join(R(-i, -(i // 2), 1, 1, "#fffbe6", 'opacity="%.2f"' % (1 - i / 9)) for i in range(8)), "shot"), "", "%d %d" % (x - 2, y))
        out += G(R(x + 14, y + 4, 1, 3, "#fff") + R(x + 13, y + 5, 3, 1, "#fff"), "tw")
        css.append(kf("shot", [("0%,10%", "transform:translate(0,0)"), ("16%,100%", "transform:translate(36px,18px)")]) + ".shot{animation:shot 12s infinite}")
    else:
        cl = sprite(["...###....", ".#######..", "##########"], {"#": p["cloud"]})
        out = "".join(G(cl, "wc", "", "animation-delay:-%ds;transform:translate(%dpx,%dpx)" % (d, X, Y) + ";--y:%dpx" % Y) for d, X, Y in ((15, x + 9, y + 3), (33, x2 + 4, y2 + 4)))
        css.append("@keyframes wc{from{transform:translate(52px,var(--y))}to{transform:translate(134px,var(--y))}}.wc{animation:wc 48s steps(82) infinite}")
    body.append(defs + '<g clip-path="url(#pn)">%s</g>' % out)
    # the telescope stands in front of the glass
    tc = Canvas(280, 100)
    fc = Canvas(280, 100)
    furniture(fc, ph)
    for yy in range(56, 67):
        for xx in range(65, 80):
            if (xx - 65, yy - 57) in SCOPE:
                tc.set(xx, yy, fc.get(xx, yy))
    body.append(tc.svg())

    # cat: breathing + tail
    body.append(G(sprite(CAT, CATP), "breathe", "118 62"))
    css.append("@keyframes breathe{0%,55%{transform:translate(118px,62px)}56%,100%{transform:translate(118px,61px)}}.breathe{transform:translate(118px,62px);animation:breathe 4s infinite}")
    body.append(G(R(130, 66, 2, 1, INK) + R(131, 67, 2, 1, "#f0913f") + R(131, 68, 1, 2, INK), "fA2"))

    # rack lights
    for i, (x, y, col) in enumerate(((213, 57, MINT), (215, 57, MINT), (213, 61, GOLD), (216, 61, MINT), (213, 65, MINT), (215, 65, MINT), (217, 65, GOLD), (213, 69, MINT), (217, 69, RED), (213, 73, MINT), (215, 73, MINT))):
        body.append(R(x, y, 1, 1, col, 'class="led" style="animation-delay:-%ss"' % (i * 1.7 % 5)))
    css.append("@keyframes led{0%,60%{opacity:1}61%,80%{opacity:.25}81%,100%{opacity:1}}.led{animation:led 5s infinite}")

    # monitor: code types itself, cursor blinks
    lines = [(197, 59, 5, MINT), (199, 61, 7, GOLD), (199, 63, 4, "#7fb4ff")]
    for i, (x, y, w, col) in enumerate(lines):
        body.append(R(x, y, w, 1, col, 'class="ty%d"' % i))
        a = 6 + i * 22
        css.append("@keyframes ty%d{0%%,%d%%{transform:scaleX(0)}%d%%,100%%{transform:scaleX(1)}}.ty%d{transform-origin:%dpx 0;animation:ty%d 8s -3s infinite;animation-timing-function:steps(%d)}" % (i, a, a + 16, i, x, i, w))
    body.append(R(204, 63, 1, 2, CREAM, 'class="cur"'))
    css.append("@keyframes cur{0%,50%{opacity:1}51%,100%{opacity:0}}.cur{animation:cur 1.6s infinite}")
    body.append(G(glow(202, 62, 15, 13, "#5fe0c0", 0.14 + 0.16 * power), "flick"))

    # antenna beacon + pennant
    body.append(R(216, 7, 3, 3, p["ink"]) + R(217, 8, 1, 1, RED) + G(R(216, 7, 3, 3, "#ff6a6a") + R(215, 6, 5, 5, "#ff6a6a", 'fill-opacity=".25"'), "beacon"))
    css.append("@keyframes beacon{0%,40%{opacity:0}55%,75%{opacity:1}100%{opacity:0}}.beacon{opacity:0;animation:beacon 4s steps(3) infinite}")
    c = Canvas(280, 100)
    c.rect(239, 11, 1, 13, p["ink"])
    body.append(c.svg())
    fl = [[2, "RRRR.....", 0], [1, "RWWRRRR..", 1], [0, "RWWRRRRRR", 0]]
    fa = ["RRRRR....", "RWRRRRRR.", "RWWRRRRRR", "RWRRRRRr.", "rrrrr...."]
    fb = ["RRR......", "RWRRRR.RR", "RWWRRRRRR", "RWRRRRRrr", "rrr.rrr.."]
    fp = {"R": RED, "r": RED2, "W": CREAM}
    body.append(G(G(sprite(fa, fp), "fA3") + G(sprite(fb, fp), "fB3"), "", "240 11"))
    css.append("@keyframes sA{0%,50%{opacity:1}50.1%,100%{opacity:0}}@keyframes sB{0%,50%{opacity:0}50.1%,100%{opacity:1}}"
               ".fA3{animation:sA 1.6s infinite}.fB3{opacity:0;animation:sB 1.6s infinite}.fA2{animation:sA 5s infinite}")

    # crane: lowers a block, it settles, the hook goes back up
    bc = Canvas(8, 8)
    block(bc, 0, 0, p, "brick")
    blk = bc.svg()
    hook = R(3, -40, 1, 38, p["ink"]) + R(2, -2, 4, 1, p["ink"]) + R(1, -1, 1, 1, p["ink"]) + R(6, -1, 1, 1, p["ink"])
    # wall top for x=250 is y 72 -> block rests at 64
    body.append('<clipPath id="cl"><path d="M240 32h30v50h-30z"/></clipPath>')
    body.append('<g clip-path="url(#cl)">' + G(G(hook, "hook") + G(blk, "blk"), "", "250 64") + "</g>")
    css.append(kf("hook", [("0%,8%", "transform:translateY(-22px);animation-timing-function:steps(22)"), ("36%", "transform:translateY(0)"),
                           ("46%", "transform:translateY(0);animation-timing-function:steps(22)"), ("66%,100%", "transform:translateY(-22px)")]))
    css.append(kf("blk", [("0%", "transform:translateY(-22px);opacity:0"), ("4%,8%", "transform:translateY(-22px);opacity:1;animation-timing-function:steps(22)"),
                          ("36%", "transform:translateY(0);opacity:1"), ("38%", "transform:translateY(-1px)"), ("40%,93%", "transform:translateY(0);opacity:1"),
                          ("98%", "transform:translateY(0);opacity:0"), ("99.9%,100%", "transform:translateY(-22px);opacity:0")]))
    css.append(".hook{transform:translateY(-22px);animation:hook 12s infinite}.blk{animation:blk 12s infinite}")
    dust = lambda s: G(R(0, 0, 2, 2, p["cloud"]) + R(3, -1, 1, 1, p["cloud"]), s)
    body.append(G(dust("duL"), "", "247 69") + G(dust("duR"), "", "258 69"))
    css.append(kf("duL", [("0%,35.9%", "opacity:0;transform:translate(0,0)"), ("36%", "opacity:.9;transform:translate(0,0)"), ("43%,100%", "opacity:0;transform:translate(-4px,-3px)")])
               + kf("duR", [("0%,35.9%", "opacity:0;transform:translate(0,0)"), ("36%", "opacity:.9;transform:translate(0,0)"), ("43%,100%", "opacity:0;transform:translate(4px,-3px)")])
               + ".duL{opacity:0;animation:duL 12s infinite}.duR{opacity:0;animation:duR 12s infinite}")

    # ---- string lights and lanterns
    def catenary(x0, y0, x1, y1, sag, n):
        pts = [(x0 + (x1 - x0) * i / 40, y0 + (y1 - y0) * i / 40 + sag * 4 * (i / 40) * (1 - i / 40)) for i in range(41)]
        cc = Canvas(280, 100)
        for a, b in zip(pts, pts[1:]):
            cc.line(round(a[0]), round(a[1]), round(b[0]), round(b[1]), p["ink"])
        bulbs = [pts[int((i + 0.5) * 40 / n)] for i in range(n)]
        return cc.svg(), [(round(a), round(b)) for a, b in bulbs]

    cols = [GOLD, "#ff8f6a", MINT, CREAM]
    for x0, y0, x1, y1, sag, n in ():
        w, bulbs = catenary(x0, y0, x1, y1, sag, n)
        body.append(w)
        for i, (x, y) in enumerate(bulbs):
            col = cols[i % 4]
            if lit:
                body.append(G(R(x - 2, y - 1, 5, 5, col, 'fill-opacity=".22"') + R(x - 1, y, 3, 3, col, 'fill-opacity=".3"'), "tw", "", "animation-delay:-%ss" % (i * 1.3)))
            body.append(R(x, y + 1, 1, 2, col))

    LAN = ["..k..", ".kkk.", "kGGGk", "kGWGk", "kGGGk", ".kkk."]
    lan = lambda on: {"k": p["ink"], "G": GOLD if on else "#cfe0e0", "W": CREAM}
    if power > 0.3:
        body.append(G(glow(37, 64, 19, 19, "#ffa040", round(0.62 * power, 2)) + glow(37, 80, 20, 5, "#ffa040", round(0.45 * power, 2)), "flick"))
    body.append(R(37, 60, 1, 2, p["ink"]) + G(sprite(LAN, lan(lit)), "", "35 61"))
    # wall lantern at the building site
    if power > 0.3:
        body.append(G(glow(230, 56, 17, 17, "#ffa040", round(0.6 * power, 2)), "flick", "", "animation-delay:-2.2s"))
    body.append(G(sprite(LAN, lan(lit)), "", "228 53"))

    # ---- JY, walking through the tagline -----------------------------------
    HX, FY = 0, 61  # sprite origin, feet land on y=78
    scarf = lambda f: R(-2, 9, 3, 2, RED) + R(-3 if f else -4, 10, 2, 2 if f else 1, RED2)
    head = sprite(HEAD, CH)
    torso = sprite(BODY, CH, 0, 10)
    legsA, legsB = sprite(LEGS_A, CH, 0, 14), sprite(LEGS_B, CH, 0, 14)
    blink = R(5, 6, 1, 2, SKIN, 'class="bl"') + R(8, 6, 1, 2, SKIN, 'class="bl"') + ""
    stand = G(G(scarf(0), "sA") + G(scarf(1), "sB") + torso + head + blink, "idle") + legsA
    walk = G(G(scarf(0), "wA") + G(scarf(1), "wB") + torso + head, "bob") + G(legsA, "wA") + G(legsB, "wB")
    xs = [ROOMS[0] + 3, ROOMS[1] + 4, ROOMS[2] + 4, ROOMS[3] + 1]
    walks = [(3.6, 5.1), (8.7, 10.2), (13.8, 15.3)]
    st = [("0%", "transform:translate(%dpx,61px)" % xs[0])]
    for r, (a, b) in enumerate(walks):
        st += [(pct(a), "transform:translate(%dpx,61px);animation-timing-function:steps(%d)" % (xs[r], xs[r + 1] - xs[r])), (pct(b), "transform:translate(%dpx,61px)" % xs[r + 1])]
    st += [(pct(18.9), "transform:translate(%dpx,61px);animation-timing-function:steps(%d)" % (xs[3], xs[3] - xs[0])), (pct(23.4), "transform:translate(%dpx,61px)" % xs[0]), ("100%", "transform:translate(%dpx,61px)" % xs[0])]
    css.append(kf("jy", st) + ".jy{transform:translate(%dpx,61px);animation:jy %gs infinite}" % (xs[2], T))
    css.append(show("st", stay + [(23.4, T)]) + ".st{animation:st %gs infinite}" % T)
    css.append(show("wr", walks) + ".wr{opacity:0;animation:wr %gs infinite}" % T)
    css.append(show("wl", [(18.9, 23.4)]) + ".wl{opacity:0;animation:wl %gs infinite}" % T)
    css.append(".sA{animation:sA 1.6s infinite}.sB{opacity:0;animation:sB 1.6s infinite}.wA{animation:sA .5s infinite}.wB{opacity:0;animation:sB .5s infinite}"
               "@keyframes bob{0%,50%{transform:translateY(0)}50.1%,100%{transform:translateY(-1px)}}.bob{animation:bob .5s infinite}"
               "@keyframes idle{0%,50%{transform:translateY(0)}50.1%,100%{transform:translateY(1px)}}.idle{animation:idle 2.4s infinite}"
               "@keyframes bl{0%,94%{opacity:0}95%,100%{opacity:1}}.bl{opacity:0;animation:bl 4.8s infinite}")
    # hammer arm, only in the workshop
    HP = {"k": INK, "S": SKIN, "w": "#d0905a", "s": "#c8c4d8", "d": "#7f7c9b"}
    ham = lambda up: sprite(["kkkkkkk.", "ksssssk.", "ksssssk.", "kdddddk.", "kkkwkkk.", "..kwk...", "..kwk...", "..kwk...", "..kSSk..", "..kSSk..", "...kk..."], HP, 7, 1) if up else \
        sprite([".....kkkkk", ".....ksssk", ".....ksssk", ".kkkkksssk", "kSSwwwsssk", "kSSkkkdddk", ".kk..kkkkk"], HP, 9, 6)
    css.append(show("hm", [(10.4, 13.6)]) + ".hm{animation:hm %gs infinite}" % T)
    css.append("@keyframes hu{0%,62%{opacity:1}62.1%,100%{opacity:0}}@keyframes hd{0%,62%{opacity:0}62.1%,100%{opacity:1}}.hu{animation:hu 1.2s infinite}.hd{opacity:0;animation:hd 1.2s infinite}")
    sparks = R(20, 9, 1, 1, CREAM) + R(21, 6, 1, 1, GOLD) + R(17, 3, 1, 1, GOLD) + R(22, 11, 1, 1, CREAM) + R(13, 4, 1, 1, CREAM) + R(20, 4, 1, 1, CREAM)
    hammer = G(G(ham(1), "hu") + G(ham(0) + sparks, "hd"), "hm")
    flip = '<g transform="translate(12 0) scale(-1 1)">%s</g>'
    body.append(G(G(stand + hammer, "st") + G(walk, "wr") + G(flip % walk, "wl"), "jy"))
    # thought bubbles
    for r, (ic, bx, by) in enumerate((("spark", 60, 53), ("heart", 105, 53), (None, 0, 0), ("tick", 185, 53))):
        if not ic:
            continue
        a, b = stay[r]
        rows, pal = ICONS[ic]
        rows = rows.split("|")
        o = Canvas(11, 10)
        for j, q in enumerate(rows):
            for i, v in enumerate(q):
                if v != ".":
                    for di, dj in ((0, 1), (1, 0), (-1, 0), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                        o.set(1 + i + di, 1 + j + dj, INK)
        o.sprite(1, 1, rows, pal)
        css.append(kf("bu%d" % r, [("0%," + pct(a + 0.7), "opacity:0;transform:translateY(4px)"), (pct(a + 0.95), "opacity:1;transform:translateY(-1px)"), (pct(a + 1.1), "opacity:1;transform:translateY(0)"),
                                   (pct(b - 0.5), "opacity:1;transform:translateY(0)"), (pct(b - 0.2) + ",100%", "opacity:0;transform:translateY(-2px)")]))
        css.append(".bu%d{opacity:0;animation:bu%d %gs infinite}" % (r, r, T))
        body.append(G(G(o.svg(), "bu%d" % r), "", "%d %d" % (bx - 1, by - 1)))

    # ---- fireflies by night, leaves by day
    if lit:
        for i, (x, y) in enumerate(((10, 66), (30, 72), (43, 68), (232, 74), (262, 68), (274, 60), (12, 58), (225, 76))):
            f = R(-1, -1, 3, 3, "#ffe98a", 'fill-opacity=".28"') + R(0, 0, 1, 1, "#fff6b0")
            body.append(G(G(f, "ff%d" % (i % 2), "", "animation-delay:-%.1fs" % (i * 1.7)), "", "%d %d" % (x, y)))
        css.append("@keyframes ff0{0%,100%{transform:translate(0,0);opacity:0}20%{opacity:1}50%{transform:translate(6px,-7px);opacity:.9}70%{opacity:.2}85%{transform:translate(2px,-11px);opacity:.8}}"
                   "@keyframes ff1{0%,100%{transform:translate(0,0);opacity:0}25%{opacity:1}50%{transform:translate(-7px,-4px);opacity:.3}75%{transform:translate(-3px,-9px);opacity:1}}"
                   ".ff0{animation:ff0 9s infinite;animation-timing-function:steps(6)}.ff1{animation:ff1 11s infinite;animation-timing-function:steps(6)}")
    if ph != "night":
        for i, (x, y) in enumerate(((6, 50), (30, 52), (40, 46))):
            body.append(G(G(R(0, 0, 2, 1, p["ghi"]) + R(1, 1, 1, 1, p["g"]), "leaf", "", "animation-delay:-%.1fs" % (i * 3.3)), "", "%d %d" % (x, y)))
        css.append("@keyframes leaf{0%{transform:translate(0,0);opacity:0}8%{opacity:1}35%{transform:translate(5px,9px)}65%{transform:translate(1px,18px)}92%{opacity:1}100%{transform:translate(6px,28px);opacity:0}}"
                   ".leaf{opacity:0;animation:leaf 10s infinite;animation-timing-function:steps(7)}")

    css.append(".scr{mix-blend-mode:screen}@keyframes tw{0%,100%{opacity:1}50%{opacity:.35}}.tw{animation:tw 6s steps(4) infinite}"
               "@keyframes pulse{0%,100%{opacity:1}50%{opacity:.7}}.pulse{animation:pulse 8s steps(4) infinite}"
               "@keyframes flick{0%,100%{opacity:1}30%{opacity:.8}45%{opacity:.95}70%{opacity:.72}85%{opacity:.9}}.flick{animation:flick 5s steps(2) infinite}"
               "@keyframes hum{0%,100%{opacity:1}50%{opacity:.75}}.hum{animation:hum 6s steps(4) infinite}")

    # ---- frame: pixel-stepped corners and a dark rim that works on black or white
    F = "#241c3a" if ph != "night" else "#2a3560"
    clip = "M4 0h272v1h2v1h1v2h1v92h-1v2h-1v1h-2v1h-272v-1h-2v-1h-1v-2h-1v-92h1v-2h1v-1h2z"
    fr = Canvas(280, 100)
    fr.rect(4, 0, 272, 1, F)
    fr.rect(4, 99, 272, 1, F)
    fr.rect(0, 4, 1, 92, F)
    fr.rect(279, 4, 1, 92, F)
    for a, b, w, h in ((2, 1, 2, 1), (1, 2, 1, 2), (276, 1, 2, 1), (278, 2, 1, 2), (2, 98, 2, 1), (1, 96, 1, 2), (276, 98, 2, 1), (278, 96, 1, 2)):
        fr.rect(a, b, w, h, F)
    return wrap(280, 100, 840, "".join(css), '<clipPath id="fr"><path d="%s"/></clipPath><g clip-path="url(#fr)">%s</g>%s' % (clip, "".join(body), fr.svg()),
                "Jing Yuan's base at %s: a pixel-art workshop. I see it, I like it, I build it, I run it" % ph)


def wrap(w, h, dw, css, body, title):
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" shape-rendering="crispEdges" role="img">'
            "<title>%s</title><style>%s@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>%s</svg>"
            % (w, h, dw, dw * h // w, title, css, body))


# ---------------------------------------------------------------- the doors ---
DOORS = {  # wall block ramp, door ramp, light behind the door
    "teal": (("#5b557b", "#46406a", "#322d52"), ("#3fb0a4", "#2a7f88", "#1d5668"), ("#fff3c9", "#ffcf5f", "#f0913f")),
    "leaf": (("#8a5a4a", "#6a4242", "#4a2d38"), ("#8fb052", "#5b8a4e", "#3a6150"), ("#f4ffd0", "#c5e86a", "#6fb84c")),
    "ember": (("#5b557b", "#46406a", "#322d52"), ("#e8705a", "#b8434e", "#7c2c48"), ("#fff3c9", "#ffcf5f", "#f0913f")),
    "gold": (("#4f5f80", "#3a4768", "#28314f"), ("#f0b04a", "#c07a3a", "#86503a"), ("#fff3c9", "#ffe08a", "#f0b04a")),
    "violet": (("#6a5a50", "#51433f", "#3a2f33"), ("#9a7fd0", "#6a55a8", "#45377a"), ("#ffe6ff", "#e6a6f0", "#a86ad0")),
    "sky": (("#8a5a4a", "#6a4242", "#4a2d38"), ("#6ab4e8", "#3f7fc0", "#2c5488"), ("#e8fbff", "#9ae0f4", "#4fa8e0")),
    "rose": (("#4f5f80", "#3a4768", "#28314f"), ("#f08aa0", "#c05a80", "#7f3a62"), ("#fff0e0", "#ffb8a0", "#f07a72")),
    "stone": (("#8a5a4a", "#6a4242", "#4a2d38"), ("#a7a4c0", "#75718f", "#4d496b"), ("#e0fff0", "#8ff0c8", "#2f9c98")),
}
EMBLEMS = {  # 9x9, one colour, painted on the door
    "case": "...###...|...#.#...|#########|#########|####.####|#########|#########|#########|.........",
    "isle": "..##.##..|.#######.|##.##..##|...##....|...##....|...##....|.#######.|#########|.........",
    "mail": ".........|#########|##.....##|#.##.##.#|#...#...#|#.......#|#########|.........|.........",
    "star": "....#....|....#....|...###...|#########|.#######.|..#####..|..##.##..|.##...##.|.........",
    "gear": "...#.#...|.#######.|.##...##.|###...###|.##...##.|###...###|.##...##.|.#######.|...#.#...",
    "chart": ".......##|.......##|...##..##|...##..##|##.##..##|##.##..##|##.##..##|.........|#########",
    "code": ".........|..#...#..|.#..#..#.|#...#...#|#...#...#|.#..#..#.|..#...#..|.........|.........",
    "bolt": ".....##..|....##...|...##....|..######.|....##...|...##....|..##.....|..#......|.........",
}


def door(label, colour="teal", emblem="case", delay=0.0, weight="auto"):
    """One 100x75 project door. `delay` staggers the loop when tiles sit together."""
    wall, dr, li = DOORS[colour]
    k, W, H = INK, 100, 75
    c = Canvas(W, H)
    rnd = random.Random(sum(map(ord, label)))
    # back wall blocks, lit from the lanterns with a dithered falloff
    ramp = [wall[0], wall[1], wall[2], "#241c3a"]
    for y in range(0, 67):
        for x in range(W):
            d = min(math.hypot(x - 18, y - 38), math.hypot(x - 82, y - 38)) / 15
            row = (y + 3) // 8
            off = 8 if row % 2 else 0
            mx, my = (x + off) % 16, (y + 3) % 8
            t = d + (dith(x, y) - 0.5) * 0.7 + (0.9 if mx == 15 or my == 7 else -0.35 if my == 0 else 0)
            c.set(x, y, ramp[max(0, min(3, int(t)))])
    # floor
    for x in range(W):
        c.rect(x, 67, 1, 8, "#5e3640")
        n = (2, 1, 3, 1, 2, 1, 1, 2)[(x * 3) % 8]
        c.rect(x, 66, 1, 2, "#5f8f55")
        c.set(x, 65 if x % 5 in (0, 3) else 66, "#a9b356")
        c.rect(x, 68, 1, n, "#355f56")
    for x in range(3, W, 11):
        c.rect(x, 71 + x % 3, 3, 1, "#89503f" if x % 2 else "#472d42")
    # steps
    c.rect(31, 65, 38, 3, dr[2])
    c.rect(31, 65, 38, 1, wall[0])
    c.rect(28, 68, 44, 3, wall[1])
    c.rect(28, 68, 44, 1, wall[0])
    c.rect(28, 71, 44, 1, k)
    # frame (stepped arch) and the bright way through
    arch = lambda x, y, w, h: [(x + (3 if j == 0 else 1 if j < 3 else 0), y + j, w - 2 * (3 if j == 0 else 1 if j < 3 else 0)) for j in range(h)]
    for a, b, w in arch(33, 26, 34, 39):
        c.rect(a, b, w, 1, k)
    for a, b, w in arch(34, 27, 32, 38):
        c.rect(a, b, w, 1, dr[2])
        c.set(a, b, dr[1])
    for a, b, w in arch(37, 30, 26, 35):
        c.rect(a, b, w, 1, k)
    for a, b, w in arch(38, 31, 24, 34):
        for i in range(w):
            x = a + i
            d = math.hypot((x - 50) * 1.1, (b - 50) * 0.7) / 6.5 + (dith(x, b) - 0.5) * 0.8
            c.set(x, b, li[max(0, min(2, int(d)))])
    # signboard on chains
    # weight: "bold", "regular", or "auto" (bold when it fits, regular when it doesn't).
    # Pass the same weight to every door in a set so the signs match.
    tw = text_w(label, "bold")
    tight = weight == "regular" or (weight == "auto" and tw > 84)
    if tight:
        tw = text_w(label, F57)
    bw = max(tw + 12, 48)
    bx = (W - bw) // 2
    s = Canvas(W, 30)
    for x in (bx + 6, bx + bw - 8):
        for y in range(0, 7):
            s.set(x + (y % 2), y, "#c8c4d8" if y % 2 else "#75718f")
    s.rect(bx, 6, bw, 15, k)
    s.rect(bx + 1, 7, bw - 2, 13, "#89503f")
    s.rect(bx + 1, 7, bw - 2, 1, "#d0905a")
    s.rect(bx + 1, 19, bw - 2, 1, "#57333f")
    s.rect(bx + 3, 9, bw - 6, 9, "#3a2440")
    for x in (bx + 1, bx + bw - 2):
        s.set(x, 7, GOLD)
        s.set(x, 19, GOLD)
    s_x = (W - tw) // 2
    text(s, s_x, 10, label, F57 if tight else "bold", CREAM)
    # door leaf (24x34) that slides up into the arch in block steps
    lf = Canvas(24, 34)
    for a, b, w in arch(0, 0, 24, 34):
        lf.rect(a, b, w, 1, dr[1])
        lf.set(a, b, dr[0])
        lf.set(a + w - 1, b, dr[2])
    lf.rect(3, 0, 18, 1, dr[0])
    for x in (7, 15):
        lf.rect(x, 1, 1, 33, dr[2])
        lf.rect(x + 1, 1, 1, 33, dr[0])
    for y in (4, 28):
        lf.rect(0, y, 24, 3, dr[2])
        lf.rect(0, y, 24, 1, "#c8c4d8")
        for x in (2, 11, 20):
            lf.set(x, y + 1, GOLD)
    lf.rect(5, 9, 14, 14, k)
    lf.rect(6, 10, 12, 12, li[1])
    lf.rect(6, 10, 12, 1, li[0])
    lf.sprite(8, 12, EMBLEMS[emblem].split("|"), {"#": INK})
    lf.rect(20, 18, 2, 4, GOLD)
    lf.set(20, 21, AMBER)
    # plants either side
    q = Canvas(W, H)
    for x0 in (10, 80):
        q.sprite(x0, 53, ["...h..h...", ".hhgh.ghh.", "hgghghhggh", ".hgGgGggG.", "..GgGGgG..", ".kkkkkkkk.", ".kaaaaaak.", "..kbbbbk..", "..kbbbbk..", "..kbbbbk..", "..kkkkkk.."],
                 {"g": "#5f8f55", "h": "#a9b356", "G": "#355f56", "k": k, "a": dr[0], "b": dr[1]}, x0 > 50)
    lan = ["...k...", "..kkk..", ".kkkkk.", ".kGGGk.", ".kGWGk.", ".kGWGk.", ".kGGGk.", ".kkkkk.", "..kkk.."]
    lc = Canvas(W, H)
    for x in (15, 78):
        lc.rect(x + 3, 29, 1, 4, k)
        lc.rect(x + (0 if x < 50 else 3), 28, 4, 1, k)
        lc.rect(x + (0 if x < 50 else 6), 26, 1, 5, k)
        lc.sprite(x, 32, lan, {"k": k, "G": GOLD, "W": CREAM})
    motes = "".join(G(R(0, 0, 2 if i % 2 else 1, 2 if i % 2 else 1, li[0]), "mote", "", "animation-delay:%.1fs" % (-i * 1.1 - delay)).replace("<g ", '<g ', 1).join(('<g transform="translate(%d %d)">' % (41 + i * 9 % 19, 62), "</g>")) for i in range(6))
    F = "M3 0h94v1h1v1h1v1h1v69h-1v1h-1v1h-1v1h-94v-1h-1v-1h-1v-1h-1v-69h1v-1h1v-1h1z"
    fr = Canvas(W, H)
    fr.rect(3, 0, 94, 1, "#120e22")
    fr.rect(3, 74, 94, 1, "#120e22")
    fr.rect(0, 3, 1, 69, "#120e22")
    fr.rect(99, 3, 1, 69, "#120e22")
    for x, y in ((2, 1), (1, 2), (97, 1), (98, 2), (2, 73), (1, 72), (97, 73), (98, 72)):
        fr.set(x, y, "#120e22")
    css = (".leaf{transform:translateY(0);animation:leaf 9s infinite}@keyframes leaf{0%%,38%%{transform:translateY(0);animation-timing-function:steps(15)}52%%,80%%{transform:translateY(-30px);animation-timing-function:steps(10)}90%%{transform:translateY(0)}92%%{transform:translateY(-1px)}94%%,100%%{transform:translateY(0)}}"
           ".spill{opacity:0;animation:spill 9s infinite}@keyframes spill{0%%,38%%{opacity:0;animation-timing-function:steps(4)}52%%,80%%{opacity:1;animation-timing-function:steps(4)}90%%,100%%{opacity:0}}"
           ".leaf,.spill{animation-delay:-%.2fs}"
           ".sway{animation:sway 6s infinite}@keyframes sway{0%%,45%%{transform:translateY(0)}50%%,95%%{transform:translateY(1px)}100%%{transform:translateY(0)}}"
           ".flick{animation:flick 5s steps(2) infinite}@keyframes flick{0%%,100%%{opacity:1}30%%{opacity:.75}45%%{opacity:.95}70%%{opacity:.7}85%%{opacity:.9}}"
           ".mote{opacity:0;animation:mote 6.6s infinite}@keyframes mote{0%%{transform:translate(0,0);opacity:0}15%%{opacity:1}60%%{opacity:.9}100%%{transform:translate(2px,-28px);opacity:0}}"
           ".mote{animation-timing-function:steps(8)}.scr{mix-blend-mode:screen}") % (delay % 9)
    body = ('<clipPath id="fr"><path d="%s"/></clipPath><clipPath id="ar"><path d="M41 31h18v1h2v2h1v31h-24v-31h1v-2h2z"/></clipPath>' % F
            + '<g clip-path="url(#fr)">' + c.svg()
            + G(glow(18, 38, 20, 22, "#ff9a40", 0.42) + glow(82, 38, 20, 22, "#ff9a40", 0.42), "flick")
            + '<g clip-path="url(#ar)">' + motes + G(G(lf.svg(), "leaf"), "", "38 31") + "</g>"
            + G(glow(50, 52, 34, 26, li[2], 0.5) + glow(50, 68, 36, 6, li[1], 0.6), "spill")
            + q.svg() + lc.svg() + G(s.svg(), "sway") + "</g>" + fr.svg())
    return wrap(W, H, 200, css, body, "Door to %s" % label)


# ------------------------------------------------------------ the inventory ---
ITEMS = [
    ("PYTHON", ["....kkkkkk......", "...kGGGGGGk.....", "..kGGkGGGGGk....", "..kGGGGGGGGk....", "rrkkGGGkkGGk....", "...kkkk.kGGk....", "......kkGGgk....", "..kkkkGGGgkkkk..",
                ".kBBBBBBgkBBBBk.", "kBBbbbbbBBBbbBBk", "kBbkkkkkbBBkkbBk", "kBBkkkkkkkkkkBBk", ".kBBBBBBBBBBBBk.", "..kbbbbbbbbbbk..", "...kkkkkkkkkk...", "................"],
     {"G": "#ffd45e", "g": "#d08a3a", "B": "#5a9ad8", "b": "#35639f", "r": "#d8465a"}),
    ("JAVASCRIPT", ["kkkkkkkkkkkkkkkk", "kWWWWWWWWWWWWWGk", "kWGGGGGGGGGGGGgk", "kWGGGGGGGGGGGGgk", "kWGGGGGGGGGGGGgk", "kWGGGkkGGkkkGGgk", "kWGGGkkGkkGGGGgk", "kWGGGkkGkkGGGGgk",
                    "kWGGGkkGGkkGGGgk", "kWkGGkkGGGkkGGgk", "kWkkkkGGkkkGGGgk", "kWGkkGGGGGGGGGgk", "kWGGGGGGGGGGGGgk", "kWGGGGGGGGGGGGgk", "kGgggggggggggggk", "kkkkkkkkkkkkkkkk"],
     {"G": "#ffd45e", "g": "#d08a3a", "W": "#fff3c9"}),
    ("NEXT.JS", ["kkkkkkkkkkkkkkkk", "kllllllllllllldk", "kldddddddddddddk", "kldddddddddddddk", "kldWdddWdddddddk", "kldWWddWdMddddDk", "kldWWddWdMMdddDk", "kldWdWdWdMMMddDk",
                 "kldWddWWdMMdddDk", "kldWddWWdMddddDk", "kldWdddWddddddDk", "kldddddddddddddk", "kldddddddddddddk", "kldddddddddddddk", "kdddddDDDDDDDDDk", "kkkkkkkkkkkkkkkk"],
     {"W": "#fbf8ff", "d": "#322c52", "l": "#7a74a8", "D": "#1f1a38", "M": "#8ff0c8"}),
    ("MONGODB", [".......kk.......", "......kLLk......", ".....kLLMk......", "....kLLLMMk.....", "...kLLLWMMMk....", "...kLLLWMMMk....", "..kLLLLWMMMMk...", "..kLWLLWMMGMk...",
                 "..kLLWLWMGMMk...", "..kLLLWWGMMMk...", "...kLLLWMMMk....", "...kLLLWMMMk....", "....kLLWMMk.....", ".....kkWkk......", "......kwk.......", "......kkk......."],
     {"L": "#8fdc78", "M": "#4a9e5c", "G": "#2f7050", "W": "#d8ffc0", "w": "#89503f"}),
    ("DOCKER", ["......kkkk......", "......kAak......", "...kkkkkkkkkk...", "...kAakAakAak...", "...kkkkkkkkkk...", "...kAakAakAak.kk", "kkkkkkkkkkkkkkBk", "kBBBBBBBBBBBBBBk",
                "kBWBBBBBBBBBBBbk", "kBkBBBBBBBBBBbk.", ".kBBBBBBBBBBbbk.", ".kWWWBBBBBbbbk..", "..kkWWWWWbbkk...", "....kkkkkkk.....", ".cc..cccc..ccc..", "...cc....cc....."],
     {"A": "#ffb35e", "a": "#c4663f", "B": "#5ab8f0", "b": "#2f78b8", "W": "#e8fbff", "c": "#2c6f9a"}),
    ("AWS", ["................", "......kkkk......", "....kkWWWWkk....", "...kWWWWWWWWkk..", "..kWWWWWWWWWWWk.", ".kWWWWWWWWWWWWWk", "kWWWWWWWWWWWWWck", "kWWWWWWWWWWWWcck",
             "kcWWWWWccWWccck.", ".kcccccccccckk..", "..kkkkkkkkkk....", "....O...O..O....", "...OOO.OOO.OO...", "....O...O..O....", "....o...o..o....", "................"],
     {"W": "#f4f7ff", "c": "#a9b8e0", "O": "#ffa53f", "o": "#c4553a"}),
    ("JAVA", ["................", "....s..s..s.....", "...s..s..s......", "....s..s..s.....", "................", ".kkkkkkkkkkk....", ".kCCCCCCCCCk....", ".kWRRRRRRRRkkk..",
              ".kWRRRRRRRRkRRk.", ".kWRRRRRRRRk.kRk", ".kWRRRRRRRRk.kRk", ".kWRRRRRRRRkRRk.", ".kRRRRRRRRRkkk..", "..kRRRRRRRk.....", "...kkkkkkk......", "................"],
     {"R": "#e8705a", "W": "#ffb8a0", "C": "#6a3a30", "s": "#c8c4d8"}),
    ("SQL", ["................", "...kkkkkkkkkk...", "..kLLLLLLLLLLk..", ".kLLLLLLLLLLLLk.", ".kBLLLLLLLLLLBk.", ".kBBBBBBBBBBBBk.", ".kBWBBBBBBBBBBk.", ".kkBBBBBBBBBBkk.",
             ".kBkkkkkkkkkkBk.", ".kBBBBBBBBBBBBk.", ".kBWBBBBBBBBBBk.", ".kkBBBBBBBBBBkk.", ".kBkkkkkkkkkkBk.", ".kBBBBBBBBBBBBk.", "..kBBBBBBBBBBk..", "...kkkkkkkkkk..."],
     {"L": "#9ae0f4", "B": "#3f7fc0", "W": "#e8fbff"}),
    ("VUE.JS", ["kkkkkkkkkkkkkkkk", "kWWWWWWWWWWWWWGk", "kWGGGGGGGGGGGGgk", "kWGGGGGGGGGGGGgk", "kWGkkGGGGGGkkGgk", "kWGkkGGGGGGkkGgk", "kWGGkkGGGGkkGGgk", "kWGGkkGGGGkkGGgk",
                "kWGGGkkGGkkGGGgk", "kWGGGkkGGkkGGGgk", "kWGGGGkkkkGGGGgk", "kWGGGGkkkkGGGGgk", "kWGGGGGkkGGGGGgk", "kWGGGGGGGGGGGGgk", "kGgggggggggggggk", "kkkkkkkkkkkkkkkk"],
     {"G": "#5fd39a", "g": "#2f8f6a", "W": "#d8ffe8"}),
    ("STRIPE", ["................", "................", ".kkkkkkkkkkkkkk.", "kPPPPPPPPPPPPPPk", "kPPPPPPPPPPPPPPk", "kddddddddddddddk", "kddddddddddddddk", "kPPPPPPPPPPPPPPk",
                "kPYYYPPPPPPPPPPk", "kPYYYPPPPPPPPPPk", "kPPPPPPPPPPPPPPk", "kPWWWWPWWWWPPPPk", "kppppppppppppppk", ".kkkkkkkkkkkkkk.", "................", "................"],
     {"P": "#9a7fd0", "p": "#6a55a8", "d": "#2b2042", "Y": "#ffd45e", "W": "#f4f0ff"}),
    ("HTML/CSS", ["................", "kkkkkkkkkkkkkkkk", "kOOOOOOOOOOOOOOk", "kOWOWOWOOOOOOOOk", "kkkkkkkkkkkkkkkk", "kddddddddddddddk", "kdddWddddBdWdddk", "kddWddddBdddWddk",
                  "kdWdddddBddddWdk", "kddWdddBddddWddk", "kdddWdBddddWdddk", "kddddddddddddddk", "kddddddddddddddk", "kkkkkkkkkkkkkkkk", "................", "................"],
     {"O": "#f0913f", "W": "#fff3c9", "d": "#2b2042", "B": "#6ab4e8"}),
    ("CI/CD", ["......kkkk......", "..kk..kSSk..kk..", ".kSSkkkSSkkkSSk.", ".kSSSSSSSSSSSSk.", "..kSSSSSSSSSSk..", "..kSSSkkkkSSSk..", "kkkSSkddddkSSkkk", "kSSSSkdGGdkSSSSk",
               "kSSSSkdGGdkSSSSk", "kkkSSkddddkSSkkk", "..kSSSkkkkSSSk..", "..kSSSSSSSSSSk..", ".kSSSSSSSSSSSSk.", ".kSSkkkSSkkkSSk.", "..kk..kSSk..kk..", "......kkkk......"],
     {"S": "#c8c4d8", "d": "#2b2042", "G": "#8ff0c8"}),
    ("CLAUDE API", ["................", "..kkkkkkkkkkkk..", ".kWWWWWWWWWWWWk.", "kWWWWWWOWWWWWWWk", "kWWWWWWOWWWWWWWk", "kWWWWWOOOWWWWWWk", "kWWWOOOOOOOWWWWk", "kWWWWWOOOWWWWWWk",
                    "kWWWWWWOWWWWWWWk", "kWWWWWWOWWWWoWWk", "kWWWWWWWWWWoooWk", ".kWWWWWWWWWWoWk.", "..kkkWWkkkkkkk..", "....kWWk........", "....kWk.........", "....kk.........."],
     {"W": "#fff3c9", "O": "#e8705a", "o": "#f0b04a"}),
]


ITEM_ORDER = ["PYTHON", "JAVASCRIPT", "JAVA", "SQL", "HTML/CSS", "NEXT.JS",
              "VUE.JS", "MONGODB", "AWS", "CI/CD", "CLAUDE API"]  # also drawn: DOCKER, STRIPE


def inventory(names=None, per_row=6):
    """A tool shelf: slots in rows of six, and a selector that steps along them."""
    by_name = {nm: (nm, rows, pal) for nm, rows, pal in ITEMS}
    chosen = [by_name[nm] for nm in (names or ITEM_ORDER)]
    n, pitch, row_h = len(chosen), 45, 35
    n_rows = (n + per_row - 1) // per_row
    W, H = 280, 5 + row_h * n_rows
    k = INK
    c = Canvas(W, H)
    wd, wh, wk = "#6e4046", "#a8664c", "#472d42"
    # shelf board, stepped corners, planks and bolts
    c.rect(0, 2, W, H - 4, k)
    c.rect(1, 1, W - 2, H - 2, k)
    c.rect(2, 0, W - 4, H, k)
    c.rect(2, 2, W - 4, H - 4, wd)
    c.rect(2, 2, W - 4, 1, wh)
    c.rect(2, H - 4, W - 4, 2, wk)
    rnd = random.Random(3)
    for y in range(12, H - 6, 10):
        c.rect(2, y, W - 4, 1, "#5c343f")
    for _ in range(46 * n_rows):
        x, y = rnd.randrange(4, W - 12), rnd.randrange(4, H - 5)
        c.rect(x, y, rnd.randrange(3, 9), 1, rnd.choice((wk, "#7f4c4b", "#5c343f")))
    for x in (4, W - 6):
        for y in (4, H - 7):
            c.rect(x, y, 2, 2, "#c8c4d8")
            c.set(x + 1, y + 1, "#75718f")
    x0 = (W - (per_row - 1) * pitch) // 2
    dur = 2.5 * n

    def dx(i):  # a short last row is centred
        in_row = min(per_row, n - (i // per_row) * per_row)
        return (i % per_row) * pitch + (per_row - in_row) * pitch // 2

    items, css = "", ""
    for i, (nm, rows, pal) in enumerate(chosen):
        cx = x0 + dx(i)
        oy = (i // per_row) * row_h
        c.rect(cx - 12, oy + 3, 24, 24, k)
        c.rect(cx - 11, oy + 4, 22, 22, "#2b2042")
        for y in range(4, 26):
            for x in range(cx - 11, cx + 11):
                d = math.hypot(x - cx + 0.5, y - 15) / 6.5 + (dith(x, y) - 0.5) * 0.8
                c.set(x, oy + y, ["#5a4470", "#46345c", "#35284c", "#2b2042"][max(0, min(3, int(d)))])
        c.rect(cx - 11, oy + 4, 22, 1, "#1a1430")
        c.rect(cx - 11, oy + 25, 22, 1, "#75507a")
        w = text_w(nm, F35)
        c.rect(cx - w // 2 - 2, oy + 29, w + 4, 7, "#2b1c34")
        text(c, cx - w // 2, oy + 30, nm, F35, "#ffdf9c")
        p2 = dict(pal)
        p2["k"] = k
        a = 100.0 * i / n
        b = 100.0 * (i + 1) / n
        step = 100.0 / n
        css += ("@keyframes it%d{0%%,%.2f%%{transform:translateY(0)}%.2f%%{transform:translateY(-2px)}%.2f%%{transform:translateY(-1px)}%.2f%%{transform:translateY(-2px)}%.2f%%,100%%{transform:translateY(0)}}.it%d{animation:it%d %gs infinite;animation-timing-function:steps(2)}"
                % (i, a + step * 0.04, a + step * 0.15, a + step * 0.48, a + step * 0.78, b, i, i, dur))
        items += G(G(sprite(rows, p2), "it%d" % i), "", "%d %d" % (cx - 8, oy + 7))
    sel = Canvas(28, 28)
    for x, y, fx, fy in ((0, 0, 1, 1), (27, 0, -1, 1), (0, 27, 1, -1), (27, 27, -1, -1)):
        for d in range(9):
            for t in range(4):
                col = k if t in (0, 3) else CREAM if fy > 0 else GOLD
                q = k if d == 8 else col
                for px, py in ((x + fx * d, y + fy * t), (x + fx * t, y + fy * d)):
                    sel.set(px, py, sel.get(px, py) if sel.get(px, py) in (CREAM, GOLD) and q == k else q)
    st = []
    for i in range(n):
        a, b = 100.0 * i / n, 100.0 * (i + 1) / n
        st.append(("%.2f%%,%.2f%%" % (a, b - 100.0 / n * 0.085),
                   "transform:translate(%dpx,%dpx);animation-timing-function:steps(6)" % (dx(i), (i // per_row) * row_h)))
    st.append(("100%", "transform:translate(0,0)"))
    css += kf("sel", st) + ".sel{animation:sel %gs infinite}@keyframes br{0%%,50%%{opacity:1}75%%{opacity:.7}100%%{opacity:1}}.br{animation:br 2.5s steps(3) infinite}.scr{mix-blend-mode:screen}" % dur
    gl = G(glow(x0, 15, 15, 14, "#ffb050", 0.55), "br")
    body = c.svg() + G(gl, "sel") + items + G(G(sel.svg(), "", "%d 1" % (x0 - 14)), "sel")
    return wrap(W, H, 840, css, body, "Inventory: " + ", ".join(nm.title() for nm, _, _ in chosen))


GEM = ["..kkk..", ".kWGGk.", "kWGGGgk", "kGGGggk", ".kGggk.", "..kgk..", "...k..."]
GEM_PALS = [{"W": "#fff3c9", "G": "#ffcf5f", "g": "#f0913f"},
            {"W": "#e8fbff", "G": "#6ab4e8", "g": "#3f7fc0"},
            {"W": "#f4ffd0", "G": "#8fd36a", "g": "#4f9a50"},
            {"W": "#fff0e0", "G": "#f08aa0", "g": "#c05a80"}]


def stats(tiles):
    """A scoreboard in the same wood as the tool shelf. tiles: [(number, label), ...], up to four."""
    n = len(tiles)
    W, H, k = 280, 31, INK
    tw = 88 if n <= 3 else 66
    c = Canvas(W, H)
    wd, wh, wk = "#6e4046", "#a8664c", "#472d42"
    c.rect(0, 2, W, H - 4, k)
    c.rect(1, 1, W - 2, H - 2, k)
    c.rect(2, 0, W - 4, H, k)
    c.rect(2, 2, W - 4, H - 4, wd)
    c.rect(2, 2, W - 4, 1, wh)
    c.rect(2, H - 4, W - 4, 2, wk)
    rnd = random.Random(5)
    for y in (12, 22):
        c.rect(2, y, W - 4, 1, "#5c343f")
    for _ in range(40):
        x, y = rnd.randrange(4, W - 12), rnd.randrange(4, H - 5)
        c.rect(x, y, rnd.randrange(3, 9), 1, rnd.choice((wk, "#7f4c4b", "#5c343f")))
    gap = (W - n * tw) // (n + 1)
    gems, css = "", ""
    for i, (number, label) in enumerate(tiles):
        x0 = gap + i * (tw + gap)
        c.rect(x0, 4, tw, 23, k)
        c.rect(x0 + 1, 5, tw - 2, 21, "#2b2042")
        for y in range(5, 26):
            for x in range(x0 + 1, x0 + tw - 1):
                d = math.hypot((x - x0 - tw / 2) / 3.2, y - 12) / 5.5 + (dith(x, y) - 0.5) * 0.8
                c.set(x, y, ["#5a4470", "#46345c", "#35284c", "#2b2042"][max(0, min(3, int(d)))])
        c.rect(x0 + 1, 5, tw - 2, 1, "#1a1430")
        c.rect(x0 + 1, 25, tw - 2, 1, "#75507a")
        num = "{:,}".format(number) if isinstance(number, int) else str(number)
        nw = text_w(num, "bold")
        nx = x0 + (tw - nw - 10) // 2 + 10
        text(c, nx + 1, 9, num, "bold", k)
        text(c, nx, 8, num, "bold", CREAM)
        lw = text_w(label, F35)
        text(c, x0 + (tw - lw) // 2, 18, label, F35, GOLD)
        p2 = dict(GEM_PALS[i % len(GEM_PALS)])
        p2["k"] = k
        gems += G(G(sprite(GEM, p2), "gm", style="animation-delay:-%.1fs" % (i * 1.1)), "", "%d 8" % (nx - 10))
    css += "@keyframes gm{0%,100%{transform:translateY(0)}50%{transform:translateY(-1px)}}.gm{animation:gm 3.3s steps(2) infinite}"
    title = "GitHub stats: " + ", ".join("%s %s" % (t[0], t[1].lower()) for t in tiles)
    return wrap(W, H, 840, css, c.svg() + gems, title)


# -------------------------------------------------------------------- write ---
def main():
    files = {"banner-%s.svg" % ph: banner(ph) for ph in PHASES}
    files["door-jobxy.svg"] = door("JOBXY", "teal", "case")
    files["door-ubin.svg"] = door("UBIN KAKIS", "leaf", "isle", 4.0)
    files["door.svg"] = files["door-jobxy.svg"]
    files["inventory.svg"] = inventory()
    for name, svg in files.items():
        with open(os.path.join(HERE, name), "w") as f:
            f.write(svg)
        print("%-18s %6.1f KB" % (name, len(svg) / 1024))


if __name__ == "__main__":
    main()
