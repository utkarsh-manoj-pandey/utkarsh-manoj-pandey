#!/usr/bin/env python3
"""Generate master_command_deck_pixelstudio.svg — a cozy pixel-art studio.
Pure SVG + SMIL. Every heading is drawn from a hand-made 5x7 bitmap font."""
import math
import random
import sys

random.seed(5)
W, H = 960, 2420

PAL = {
    'k': '#2b2540', 'D': '#3b3355', 'w': '#fffaf0', 'c': '#fbf3e4', 'g': '#8b86a3', 'G': '#c9c3dc',
    'y': '#ffc857', 'Y': '#f2994a', 'r': '#ff6f59', 'R': '#c8423a', 't': '#2ec4b6', 'T': '#1c8c86',
    'l': '#9b8cff', 'L': '#6a5acd', 'e': '#7ac74f', 'E': '#4a8f3a', 's': '#5fa8ff', 'S': '#3a6fd8',
    'p': '#ff8fb1', 'b': '#a0643c', 'B': '#6e4127', 'o': '#c98b52', 'F': '#f2c29b', 'H': '#3b2a4f',
}
BG = '#1f1a30'
INK = PAL['k']
CREAM = '#fbf3e4'
PANEL = '#f1e6d0'
SHADOW = '#120e1e'
LIL = '#c4bbe6'
INK2 = '#5d5578'

out = []
o = out.append


def C(c):
    return PAL.get(c, c)


def f(x, d=2):
    s = f"{x:.{d}f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ------------------------------------------------------------- timing ----
def timeline(pts, T):
    pts = sorted(((max(0.0, min(T, t)), v) for t, v in pts), key=lambda p: p[0])
    ded = []
    for p in pts:
        if ded and abs(ded[-1][0] - p[0]) < 1e-9 and ded[-1][1] == p[1]:
            continue
        ded.append(p)
    pts = ded
    if pts[0][0] > 0:
        pts.insert(0, (0.0, pts[0][1]))
    if pts[-1][0] < T:
        pts.append((T, pts[-1][1]))
    eps = T * 0.0012
    res = []
    for t, v in pts:
        if res and t <= res[-1][0]:
            t = res[-1][0] + eps
        res.append([t, v])
    if res[-1][0] > T:
        res[-1][0] = T
        i = len(res) - 2
        while i >= 0 and res[i][0] >= res[i + 1][0]:
            res[i][0] = res[i + 1][0] - eps
            i -= 1
    res[0][0] = 0.0
    vals = ";".join(f(v) if isinstance(v, (int, float)) else str(v) for _, v in res)
    kts = ";".join("0" if j == 0 else ("1" if j == len(res) - 1 else f(t / T, 4))
                   for j, (t, _) in enumerate(res))
    return vals, kts


def loop(attr, pts, T, calc=None, begin=None):
    v, k = timeline(pts, T)
    c = f' calcMode="{calc}"' if calc else ""
    b = f' begin="{begin}"' if begin else ""
    return (f'<animate attributeName="{attr}" values="{v}" keyTimes="{k}" '
            f'dur="{f(T)}s" repeatCount="indefinite"{c}{b}/>')


def reveal(delay, dy=12, dur=0.7):
    delay = max(delay, 0.01)
    T = delay + dur
    k = f(delay / T, 4)
    return (f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;{k};1" dur="{f(T)}s" fill="freeze"/>'
            f'<animateTransform attributeName="transform" type="translate" values="0 {dy};0 {dy};0 0" '
            f'keyTimes="0;{k};1" dur="{f(T)}s" fill="freeze" calcMode="spline" keySplines="0 0 1 1;.3 1.4 .5 1"/>')


def txt(x, y, s, size, fill, weight=None, anchor=None, ls=None, extra=""):
    a = [f'x="{f(x)}"', f'y="{f(y)}"', 'class="s"', f'font-size="{f(size)}"', f'fill="{fill}"']
    if weight:
        a.append(f'font-weight="{weight}"')
    if anchor:
        a.append(f'text-anchor="{anchor}"')
    if ls is not None:
        a.append(f'letter-spacing="{f(ls)}"')
    if extra:
        a.append(extra)
    return f'<text {" ".join(a)}>{esc(s)}</text>'


# ----------------------------------------------------------- pixels ------
class Px:
    def __init__(self):
        self.d = {}

    def add(self, x, y, w, h, c):
        self.d.setdefault(C(c), []).append(f"M{f(x)} {f(y)}h{f(w)}v{f(h)}h{f(-w)}z")
        return self

    def many(self, rects):
        for r in rects:
            self.add(*r)
        return self

    def svg(self):
        return "".join(f'<path fill="{c}" d="{"".join(v)}"/>' for c, v in self.d.items())


def px(rects):
    return Px().many(rects).svg()


def disk(cx, cy, r):
    S = set()
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            if (x + .5 - cx) ** 2 + (y + .5 - cy) ** 2 <= r * r:
                S.add((x, y))
    return S


def edge(S):
    return {(x, y) for (x, y) in S if any((x + dx, y + dy) not in S for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}


def ring8(S):
    R = set()
    for (x, y) in S:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if (x + dx, y + dy) not in S:
                    R.add((x + dx, y + dy))
    return R


def runs(S, c):
    rows = {}
    for x, y in S:
        rows.setdefault(y, []).append(x)
    out_ = []
    for y, xs in rows.items():
        xs.sort()
        st = xs[0]
        pv = xs[0]
        for x in xs[1:] + [None]:
            if x is not None and x == pv + 1:
                pv = x
                continue
            out_.append((st, y, pv - st + 1, 1, c))
            if x is not None:
                st = pv = x
    return out_


def frames_svg(frames):
    """frames: list of (rects, dur). Discrete flip-book."""
    T = sum(d for _, d in frames)
    s = ""
    t = 0
    for k, (rs, d) in enumerate(frames):
        if k == 0:
            pts = [(0, 1), (d, 0)]
        else:
            pts = [(0, 0), (t, 1), (t + d, 0)]
        s += f'<g opacity="{1 if k == 0 else 0}">' + loop("opacity", pts, T, calc="discrete") + px(rs) + '</g>'
        t += d
    return s


def sprite(x, y, base, frames=None, sc=4, extra=""):
    s = f'<g transform="translate({f(x)} {f(y)}) scale({sc})">' + px(base)
    if frames:
        s += frames_svg(frames)
    return s + extra + '</g>'


# ---------------------------------------------------------- 5x7 font -----
FONT_SRC = {
    'A': ".###.|#...#|#...#|#####|#...#|#...#|#...#", 'B': "####.|#...#|#...#|####.|#...#|#...#|####.",
    'C': ".###.|#...#|#....|#....|#....|#...#|.###.", 'D': "####.|#...#|#...#|#...#|#...#|#...#|####.",
    'E': "#####|#....|#....|####.|#....|#....|#####", 'F': "#####|#....|#....|####.|#....|#....|#....",
    'G': ".###.|#...#|#....|#.###|#...#|#...#|.####", 'H': "#...#|#...#|#...#|#####|#...#|#...#|#...#",
    'I': ".###.|..#..|..#..|..#..|..#..|..#..|.###.", 'J': "..###|...#.|...#.|...#.|#..#.|#..#.|.##..",
    'K': "#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#", 'L': "#....|#....|#....|#....|#....|#....|#####",
    'M': "#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#", 'N': "#...#|#...#|##..#|#.#.#|#..##|#...#|#...#",
    'O': ".###.|#...#|#...#|#...#|#...#|#...#|.###.", 'P': "####.|#...#|#...#|####.|#....|#....|#....",
    'Q': ".###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#", 'R': "####.|#...#|#...#|####.|#.#..|#..#.|#...#",
    'S': ".####|#....|#....|.###.|....#|....#|####.", 'T': "#####|..#..|..#..|..#..|..#..|..#..|..#..",
    'U': "#...#|#...#|#...#|#...#|#...#|#...#|.###.", 'V': "#...#|#...#|#...#|#...#|#...#|.#.#.|..#..",
    'W': "#...#|#...#|#...#|#.#.#|#.#.#|#.#.#|.#.#.", 'X': "#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#",
    'Y': "#...#|#...#|.#.#.|..#..|..#..|..#..|..#..", 'Z': "#####|....#|...#.|..#..|.#...|#....|#####",
    '0': ".###.|#...#|#..##|#.#.#|##..#|#...#|.###.", 'Ø': ".###.|#..##|#..##|#.#.#|##..#|##..#|.###.",
    '1': "..#..|.##..|..#..|..#..|..#..|..#..|.###.", '2': ".###.|#...#|....#|...#.|..#..|.#...|#####",
    '3': "####.|....#|....#|.###.|....#|....#|####.", '4': "...#.|..##.|.#.#.|#..#.|#####|...#.|...#.",
    '5': "#####|#....|####.|....#|....#|#...#|.###.", '6': ".###.|#....|#....|####.|#...#|#...#|.###.",
    '7': "#####|....#|...#.|..#..|.#...|.#...|.#...", '8': ".###.|#...#|#...#|.###.|#...#|#...#|.###.",
    '9': ".###.|#...#|#...#|.####|....#|....#|.###.", '.': ".....|.....|.....|.....|.....|.....|..#..",
    ',': ".....|.....|.....|.....|.....|..#..|.#...", ':': ".....|..#..|.....|.....|.....|..#..|.....",
    '·': ".....|.....|.....|..#..|.....|.....|.....", '-': ".....|.....|.....|.###.|.....|.....|.....",
    '/': "....#|...#.|...#.|..#..|.#...|.#...|#....", '!': "..#..|..#..|..#..|..#..|..#..|.....|..#..",
    '?': ".###.|#...#|...#.|..#..|..#..|.....|..#..", '&': ".##..|#..#.|#.#..|.#...|#.#.#|#..#.|.##.#",
    '+': ".....|..#..|..#..|#####|..#..|..#..|.....", '#': ".#.#.|.#.#.|#####|.#.#.|#####|.#.#.|.#.#.",
    '%': "##..#|##.#.|...#.|..#..|.#...|.#.##|#..##", '(': "...#.|..#..|.#...|.#...|.#...|..#..|...#.",
    ')': ".#...|..#..|...#.|...#.|...#.|..#..|.#...", "'": "..#..|..#..|.....|.....|.....|.....|.....",
    '×': ".....|#...#|.#.#.|..#..|.#.#.|#...#|.....", ' ': ".....|.....|.....|.....|.....|.....|.....",
}
FONT = {k: v.split("|") for k, v in FONT_SRC.items()}


def adv(ch):
    return 4 if ch == ' ' else 6


def pwidth(s, sc):
    return (sum(adv(ch) for ch in s.upper()) - 1) * sc


def glyph_d(ch, x, y, sc):
    d = []
    g = FONT.get(ch, FONT['?'])
    for ry, row in enumerate(g):
        run = None
        for rx, c in enumerate(row + '.'):
            if c == '#' and run is None:
                run = rx
            elif c != '#' and run is not None:
                d.append(f"M{f(x + run * sc)} {f(y + ry * sc)}h{f((rx - run) * sc)}v{f(sc)}h{f(-(rx - run) * sc)}z")
                run = None
    return "".join(d)


def ptext(s, x, y, sc, color, anchor="start", shadow=None, sh=(1, 1)):
    s = s.upper()
    wdt = pwidth(s, sc)
    if anchor == "middle":
        x -= wdt / 2
    elif anchor == "end":
        x -= wdt
    d = []
    cx = 0
    for ch in s:
        d.append(glyph_d(ch, x + cx * sc, y, sc))
        cx += adv(ch)
    d = "".join(d)
    r = ""
    if shadow:
        r += f'<path fill="{C(shadow)}" transform="translate({f(sh[0] * sc)} {f(sh[1] * sc)})" d="{d}"/>'
    return r + f'<path fill="{C(color)}" d="{d}"/>'


# ------------------------------------------------------------ boxes ------
def notch(x, y, w, h, c):
    return (f"M{f(x + c)} {f(y)}H{f(x + w - c)}V{f(y + c)}H{f(x + w)}V{f(y + h - c)}H{f(x + w - c)}"
            f"V{f(y + h)}H{f(x + c)}V{f(y + h - c)}H{f(x)}V{f(y + c)}H{f(x + c)}Z")


def pbox(x, y, w, h, fill, border=INK, shadow=SHADOW, b=4, so=8):
    s = f'<path d="{notch(x + so, y + so, w, h, b)}" fill="{shadow}"/>' if shadow else ''
    s += f'<path d="{notch(x, y, w, h, b)}" fill="{border}"/>'
    s += f'<path d="{notch(x + b, y + b, w - 2 * b, h - 2 * b, b)}" fill="{C(fill)}"/>'
    return s


def chip(x, y, label, bg, fg='k', sc=2):
    wdt = pwidth(label, sc) + 14
    return (f'<rect x="{x}" y="{y}" width="{f(wdt)}" height="{7 * sc + 8}" fill="{C(bg)}"/>'
            f'<rect x="{x}" y="{y + 7 * sc + 8}" width="{f(wdt)}" height="2" fill="{INK}" opacity=".25"/>'
            + ptext(label, x + 7, y + 4, sc, fg)), wdt


# ================================================================ SVG ====
o(f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" xmlns="http://www.w3.org/2000/svg" '
  f'shape-rendering="crispEdges" role="img" aria-labelledby="ttl dsc">')
o('<title id="ttl">Utkarsh Manoj Pandey — Pixel Studio</title>')
o('<desc id="dsc">A pixel-art studio diorama with a day and night cycle. Eight projects are in progress: '
  'Nucleus V1, Manuscript, Plasma, NORVA, KODAI, VECTRA, a local-first personal space and LAST FAST, an open-source horror game.</desc>')
o('<defs>')
o('<style>.s{font-family:ui-rounded,"SF Pro Rounded","Nunito","Varela Round","Segoe UI",system-ui,-apple-system,sans-serif}'
  'text{shape-rendering:auto}</style>')
o(f'<pattern id="checker" width="16" height="16" patternUnits="userSpaceOnUse"><rect width="16" height="16" fill="#efe5d2"/>'
  f'<rect width="8" height="8" fill="#e3d6bf"/><rect x="8" y="8" width="8" height="8" fill="#e3d6bf"/></pattern>')
o(f'<pattern id="bgdots" width="24" height="24" patternUnits="userSpaceOnUse"><rect x="0" y="0" width="2" height="2" fill="#2c2545"/></pattern>')
o('</defs>')
o(f'<rect width="{W}" height="{H}" fill="{BG}"/>')
o(f'<rect width="{W}" height="{H}" fill="url(#bgdots)"/>')

# ============================================================ HEADER =====
o(f'<g>{reveal(0.05, dy=0)}')
o(ptext("PIXEL STUDIO", 40, 26, 2, 'y'))
o(f'<rect x="{40 + pwidth("PIXEL STUDIO", 2) + 10}" y="28" width="10" height="10" fill="{C("r")}">'
  '<animate attributeName="opacity" values="1;0" dur="1.2s" calcMode="discrete" repeatCount="indefinite"/></rect>')
o(ptext("MUMBAI · EST. 2026", 920, 26, 2, LIL, anchor="end"))
o('</g>')

name = "UTKARSH MANOJ PANDEY"
SC = 6
x0 = (W - pwidth(name, SC)) / 2
cx = 0
for i, ch in enumerate(name):
    if ch != ' ':
        d = glyph_d(ch, x0 + cx * SC, 64, SC)
        delay = 0.25 + i * 0.055
        T = delay + 0.6
        k1, k2 = f(delay / T, 4), f((delay + 0.35) / T, 4)
        o(f'<g><animateTransform attributeName="transform" type="translate" values="0 -60;0 -60;0 6;0 0" '
          f'keyTimes="0;{k1};{k2};1" dur="{f(T)}s" fill="freeze" calcMode="spline" keySplines="0 0 1 1;.5 0 1 1;0 0 .5 1"/>'
          f'<animate attributeName="opacity" values="0;0;1;1" keyTimes="0;{k1};{k2};1" dur="{f(T)}s" fill="freeze"/>'
          f'<path fill="{C("r")}" transform="translate(6 6)" d="{d}"/><path fill="{CREAM}" d="{d}"/></g>')
    cx += adv(ch)
o(f'<g>{reveal(1.5)}' + txt(480, 160, "Building a computer from the gate up, and the software that lives on it.",
                             18, LIL, weight=600, anchor="middle") + '</g>')

# sparkles
for (sx, sy, col, dly) in [(52, 74, 'y', 0), (896, 62, 'p', .7), (912, 118, 't', 1.3), (30, 128, 'l', 1.9), (470, 182, 'y', 2.4)]:
    small = [(1, 0, 1, 3, col), (0, 1, 3, 1, col)]
    big = [(2, 0, 1, 5, col), (0, 2, 5, 1, col), (2, 2, 1, 1, 'w')]
    fr = [([], 1.1), ([(r[0] + 1, r[1] + 1, *r[2:]) for r in small], .15), (big, .25),
          ([(r[0] + 1, r[1] + 1, *r[2:]) for r in small], .15), ([], .5 + dly * .3)]
    o(sprite(sx, sy, [], fr, sc=3))

# ========================================================= APP WINDOW ====
AX, AY, AW, AH = 40, 220, 880, 544
o(f'<g>{reveal(0.6, dy=20, dur=0.8)}')
o(pbox(AX, AY, AW, AH, CREAM))
o(f'<rect x="44" y="224" width="872" height="32" fill="{PANEL}"/>')
o(f'<rect x="44" y="256" width="872" height="4" fill="{INK}"/>')
o(f'<rect x="44" y="260" width="40" height="448" fill="{PANEL}"/><rect x="84" y="260" width="4" height="448" fill="{INK}"/>')
o(f'<rect x="860" y="260" width="56" height="448" fill="{PANEL}"/><rect x="856" y="260" width="4" height="448" fill="{INK}"/>')
o(f'<rect x="44" y="708" width="872" height="4" fill="{INK}"/>')
for i, col in enumerate("rye"):
    bx = 56 + i * 22
    o(f'<rect x="{bx}" y="232" width="16" height="16" fill="{INK}"/><rect x="{bx + 2}" y="234" width="12" height="12" fill="{C(col)}"/>')
o(ptext("FILE   EDIT   LAYER   ANIM", 132, 234, 2, INK2))
o(ptext("UTKARSH.PX", 904, 234, 2, INK, anchor="end"))

# tool column
TOOLS = [
    ".....##|....###|...###.|..###..|.###...|##.....|#......",
    ".......|...###.|..#..##|.#..###|#..###.|####...|.......",
    "..#....|.#.#...|#...#..|.#...#.|..#.###|...#.##|......#",
    ".....##|....###|...###.|..#.#..|.#.#...|#.#....|##.....",
    "##.#.##|#.....#|.......|#.....#|.......|#.....#|##.#.##",
    "...#...|..###..|...#...|#######|...#...|..###..|...#...",
]
for i, t in enumerate(TOOLS):
    by = 268 + i * 40
    active = i == 4
    if active:
        o(f'<rect x="48" y="{by}" width="32" height="32" fill="{C("y")}"/><rect x="48" y="{by + 30}" width="32" height="2" fill="{INK}" opacity=".3"/>')
    rects = []
    for ry, row in enumerate(t.split("|")):
        for rx, c in enumerate(row):
            if c == '#':
                rects.append((rx, ry, 1, 1, INK if active else INK2))
    o(sprite(50, by + 2, rects, sc=4))

# palette column
SW = ['k', 'D', 'g', 'G', 'c', 'w', 'y', 'Y', 'r', 'R', 'p', 'l', 'L', 's', 't', 'e']
sw_xy = []
for i, c in enumerate(SW):
    sx = 866 + (i % 2) * 24
    sy = 268 + (i // 2) * 24
    sw_xy.append((sx, sy))
    o(f'<rect x="{sx}" y="{sy}" width="20" height="20" fill="{INK}"/><rect x="{sx + 2}" y="{sy + 2}" width="16" height="16" fill="{C(c)}"/>')
pick_seq = [8, 6, 14, 11, 13, 16 - 1, 10, 3]
PKT = len(pick_seq) * 1.4
pts_x = [(i * 1.4, sw_xy[j][0] - 2) for i, j in enumerate(pick_seq)]
pts_y = [(i * 1.4, sw_xy[j][1] - 2) for i, j in enumerate(pick_seq)]
o(f'<rect x="{pts_x[0][1]}" y="{pts_y[0][1]}" width="24" height="24" fill="none" stroke="{CREAM}" stroke-width="2">'
  + loop("x", pts_x, PKT, calc="discrete") + loop("y", pts_y, PKT, calc="discrete") + '</rect>')
o(f'<rect x="866" y="476" width="44" height="44" fill="{INK}"/>')
o(f'<rect x="870" y="480" width="36" height="36" fill="{C(SW[pick_seq[0]])}">'
  + loop("fill", [(i * 1.4, C(SW[j])) for i, j in enumerate(pick_seq)], PKT, calc="discrete") + '</rect>')
o(ptext("FG", 888, 530, 2, INK2, anchor="middle"))
o(ptext("BG", 888, 650, 2, INK2, anchor="middle"))
o(f'<rect x="866" y="596" width="44" height="44" fill="{INK}"/><rect x="870" y="600" width="36" height="36" fill="url(#checker)"/>')

# ============================================================== SCENE ====
SX, SY = 88, 260
o('<clipPath id="sceneClip"><rect width="192" height="112"/></clipPath>')
o(f'<g transform="translate({SX} {SY}) scale(4)" clip-path="url(#sceneClip)">')

# --- wall & floor
bg = Px()
bg.add(0, 0, 192, 78, '#f1d7ae')
for x in range(4, 192, 8):
    bg.add(x, 0, 1, 78, '#e8c99c')
bg.add(0, 78, 192, 3, '#5c3a2a')
bg.add(0, 81, 192, 31, '#8a5a3b')
for i, y in enumerate((87, 94, 101, 108)):
    bg.add(0, y, 192, 1, '#6e4127')
for i, y in enumerate((81, 87, 94, 101, 108)):
    for sxx in range(7 + (i * 13) % 24, 192, 30):
        bg.add(sxx, y + 1, 1, 6 if y < 108 else 4, '#6e4127')
# rug
for y, (a, b) in zip(range(99, 109), [(114, 170), (106, 178), (102, 182), (100, 184), (100, 184), (100, 184), (100, 184), (102, 182), (106, 178), (114, 170)]):
    bg.add(a, y, b - a, 1, 'L')
for y, (a, b) in zip(range(100, 108), [(110, 174), (105, 179), (103, 181), (103, 181), (103, 181), (103, 181), (105, 179), (110, 174)]):
    bg.add(a, y, b - a, 1, 'l')
for x in range(108, 178, 6):
    bg.add(x, 102, 2, 1, 'p')
    bg.add(x + 3, 105, 2, 1, 'p')
o(bg.svg())

# --- window
DAYT = 24.0
KT = [0, 2.5, 7.5, 10, 12.5, 19.5, 22, 24]
SKY = {
    'dawn': ['#7d86d1', '#b89ad6', '#f4b3b0', '#ffd6a5'],
    'day': ['#5aa9f0', '#79bbf3', '#9ccdf6', '#c2e2fa'],
    'sunset': ['#4b3f86', '#a4508b', '#f07b5a', '#ffb86b'],
    'night': ['#120f2e', '#1a1640', '#221d52', '#2b2563'],
    'predawn': ['#2a2a6a', '#4b3f86', '#8a5f9e', '#c98a9f'],
}
SEQ = ['dawn', 'day', 'day', 'sunset', 'night', 'night', 'predawn', 'dawn']


def daycolor(vals):
    return loop("fill", list(zip(KT, vals)), DAYT)


o('<clipPath id="winClip"><rect x="12" y="14" width="62" height="46"/></clipPath>')
o(px([(8, 10, 70, 54, 'B'), (10, 12, 66, 50, 'o')]))
o('<g clip-path="url(#winClip)">')
bands = [(14, 11), (25, 11), (36, 11), (47, 13)]
for bi, (by, bh) in enumerate(bands):
    o(f'<rect x="12" y="{by}" width="62" height="{bh}" fill="{SKY["dawn"][bi]}">' + daycolor([SKY[s][bi] for s in SEQ]) + '</rect>')
for bi in range(3):
    by = bands[bi + 1][0]
    d = "".join(f"M{x} {by}h1v1h-1z" for x in range(12, 74, 2)) + "".join(f"M{x} {by + 1}h1v1h-1z" for x in range(13, 74, 4))
    o(f'<path d="{d}" fill="{SKY["dawn"][bi]}">' + daycolor([SKY[s][bi] for s in SEQ]) + '</path>')
# stars
for _ in range(16):
    x, y = random.randint(13, 72), random.randint(15, 38)
    on, off = random.uniform(10.5, 12.5), random.uniform(19.5, 21.5)
    tw = random.uniform(1.2, 2.6)
    o(f'<g opacity="0">' + loop("opacity", [(on - .4, 0), (on, 1), (off, 1), (off + .4, 0)], DAYT)
      + f'<rect x="{x}" y="{y}" width="1" height="1" fill="#fffaf0"><animate attributeName="opacity" values="1;.25;1" dur="{f(tw)}s" repeatCount="indefinite"/></rect></g>')
# sun & moon
disc = [(-1, -3, 2, 1), (-2, -2, 4, 1), (-3, -1, 6, 2), (-2, 1, 4, 1), (-1, 2, 2, 1)]
o('<g>' + px([(*r, 'y') for r in disc] + [(-1, -2, 1, 1, 'w'), (-2, -1, 1, 1, 'w')])
  + '<animateMotion path="M16 62Q43 -4 72 62" dur="24s" repeatCount="indefinite" keyPoints="0;1;1" keyTimes="0;.4375;1" calcMode="linear"/></g>')
o('<g>' + px([(*r, '#f4f0ff') for r in disc] + [(0, -1, 1, 1, 'G'), (-2, 0, 1, 1, 'G'), (1, 1, 1, 1, 'G')])
  + '<animateMotion path="M16 62Q43 -2 72 62" dur="24s" repeatCount="indefinite" keyPoints="0;0;1;1" keyTimes="0;.47;.93;1" calcMode="linear"/></g>')
# clouds
CLOUD = {'dawn': '#f6d3dc', 'day': '#ffffff', 'sunset': '#ffb3a7', 'night': '#3a3566', 'predawn': '#8e7fb0'}
for (cy, dur, beg, shape) in [(19, 34, 6, [(2, 0, 4, 1), (1, 1, 8, 1), (0, 2, 11, 2)]),
                              (29, 47, 30, [(3, 0, 3, 1), (1, 1, 7, 1), (0, 2, 9, 1), (2, 3, 6, 1)])]:
    d = "".join(f"M{a} {cy + b}h{w}v{h}h-{w}z" for a, b, w, h in shape)
    o(f'<g><animateTransform attributeName="transform" type="translate" values="-14 0;76 0" dur="{dur}s" begin="-{beg}s" repeatCount="indefinite"/>'
      f'<path d="{d}" fill="#fff">' + loop("fill", list(zip(KT, [CLOUD[s] for s in SEQ])), DAYT) + '</path></g>')
# skyline
blds = [(12, 6, 49), (18, 5, 45), (23, 8, 51), (31, 4, 47), (35, 7, 43), (42, 6, 50), (48, 5, 46), (53, 9, 52), (62, 5, 48), (67, 7, 51)]
BLD = {'dawn': '#8378b8', 'day': '#8d9bd0', 'sunset': '#6b5b95', 'night': '#231e48', 'predawn': '#3d3470'}
d = "".join(f"M{x} {t}h{w}v{60 - t}h-{w}z" for x, w, t in blds)
o(f'<path d="{d}" fill="#8d9bd0">' + loop("fill", list(zip(KT, [BLD[s] for s in SEQ])), DAYT) + '</path>')
for x, w, t in blds:
    for wy in range(t + 2, 59, 3):
        for wx in range(x + 1, x + w - 1, 2):
            if random.random() < .45:
                on, off = random.uniform(10, 13.5), random.uniform(19, 22)
                o(f'<rect x="{wx}" y="{wy}" width="1" height="1" fill="{C("y")}" opacity="0">'
                  + loop("opacity", [(on, 0), (on + .05, 1), (off, 1), (off + .05, 0)], DAYT, calc="discrete") + '</rect>')
o('</g>')
# frame, mullions, glints
o(px([(42, 14, 2, 46, 'o'), (12, 36, 62, 2, 'o'), (43, 14, 1, 46, 'b'), (12, 37, 62, 1, 'b')]))
o(f'<g opacity=".35">' + px([(16, 17, 1, 1, 'w'), (15, 18, 1, 1, 'w'), (14, 19, 1, 1, 'w'), (20, 17, 1, 1, 'w'), (19, 18, 1, 1, 'w'),
                              (48, 39, 1, 1, 'w'), (47, 40, 1, 1, 'w'), (46, 41, 1, 1, 'w')]) + '</g>')
o(px([(6, 62, 74, 3, 'b'), (6, 64, 74, 1, 'B')]))

# --- sleeping cat on the sill
cat = [(18, 57, 12, 5, 'Y'), (19, 56, 10, 1, 'Y'), (28, 55, 6, 5, 'Y'), (28, 54, 1, 1, 'Y'), (32, 54, 1, 1, 'Y'),
       (30, 57, 2, 1, 'k'), (21, 56, 1, 3, 'y'), (24, 56, 1, 3, 'y'), (14, 60, 5, 2, 'Y'), (33, 58, 1, 1, 'p')]
o(sprite(0, 0, cat, [([(13, 59, 1, 1, 'Y')], .9), ([(13, 61, 1, 1, 'Y')], .5), ([(13, 59, 1, 1, 'Y')], .3), ([(13, 61, 1, 1, 'Y')], .3)], sc=1))
for i in range(3):
    zz = [(0, 0, 4, 1, 'c'), (2, 1, 1, 1, 'c'), (1, 2, 1, 1, 'c'), (0, 3, 4, 1, 'c')]
    o(f'<g opacity="0"><animateTransform attributeName="transform" type="translate" values="34 52;36 48;35 45;37 41" '
      f'dur="3.6s" begin="{f(i * 1.2)}s" repeatCount="indefinite" calcMode="discrete"/>'
      f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;.15;.7;1" dur="3.6s" begin="{f(i * 1.2)}s" repeatCount="indefinite"/>'
      + px(zz) + '</g>')

# --- wall clock (hands tick: minute 12 frames/6s, hour 12 frames/24s)
cd = disk(88.5, 24.5, 6.2)
o(px(runs(cd - edge(cd), 'c') + runs(edge(cd), 'k') + [(88, 19, 1, 1, 'g'), (88, 29, 1, 1, 'g'), (83, 24, 1, 1, 'g'), (93, 24, 1, 1, 'g')]))


def hand(angle, ln):
    pts = set()
    for s in range(ln + 1):
        pts.add((88 + round(math.sin(angle) * s), 24 - round(math.cos(angle) * s)))
    return pts


o(frames_svg([(runs(hand(i * math.pi / 6, 3), 'R'), 2.0) for i in range(12)]))
o(frames_svg([(runs(hand(i * math.pi / 6, 4), 'k'), .5) for i in range(12)]))
o(px([(88, 24, 1, 1, 'y')]))

# --- floor plant (sways)
o(px([(84, 85, 12, 2, 'R'), (85, 87, 10, 9, 'r'), (85, 87, 2, 9, 'R'), (86, 85, 8, 1, 'B'), (89, 70, 1, 15, 'E')]))
leaves = [(84, 72, 5, 2), (83, 73, 1, 1), (91, 68, 5, 2), (96, 67, 1, 1), (85, 78, 4, 2), (91, 76, 5, 2), (88, 65, 3, 2), (86, 82, 3, 1), (91, 81, 3, 1)]
o(frames_svg([([(x, y, w, h, 'e') for x, y, w, h in leaves] + [(x, y + h - 1, w, 1, 'E') for x, y, w, h in leaves[:7:2]], .9),
              ([(x + 1 if x < 89 else x + 1, y, w, h, 'e') for x, y, w, h in leaves] + [(x + 1, y + h - 1, w, 1, 'E') for x, y, w, h in leaves[:7:2]], .9)]))

# --- fairy lights
wire = Px()
ys = []
for x in range(192):
    u = (x % 48 - 24) / 24
    y = 2 + round(4 * (1 - u * u))
    ys.append(y)
    wire.add(x, y, 1, 1, '#5c3a2a')
o(wire.svg())

# --- shelf + 7 project objects
o(px([(104, 26, 86, 2, 'b'), (104, 27, 86, 1, 'B'), (108, 28, 2, 3, 'B'), (184, 28, 2, 3, 'B')]))
MINI = [
    [(1, 1, 8, 8, 'k'), (2, 2, 6, 6, 'D'), (3, 3, 4, 4, 'L'), (4, 4, 2, 2, 'y'), (0, 3, 1, 1, 'G'), (0, 6, 1, 1, 'G'), (9, 3, 1, 1, 'G'), (9, 6, 1, 1, 'G'), (3, 0, 1, 1, 'G'), (6, 0, 1, 1, 'G')],
    [(0, 2, 2, 8, 'l'), (0, 4, 2, 1, 'L'), (2, 0, 3, 10, 's'), (2, 2, 3, 1, 'S'), (2, 7, 3, 1, 'S'), (5, 3, 2, 7, 'r'), (5, 5, 2, 1, 'R'), (7, 4, 2, 6, 'y'), (7, 6, 2, 1, 'Y')],
    [(4, 1, 2, 1, 'k'), (3, 2, 4, 1, 'D'), (2, 3, 6, 4, 'D'), (3, 7, 4, 1, 'D'), (4, 4, 2, 2, 'p'), (3, 3, 1, 1, 'w'), (3, 8, 4, 1, 'g'), (2, 9, 6, 1, 'k')],
    [(1, 1, 8, 5, 'S'), (1, 1, 4, 5, 's'), (2, 6, 6, 1, 's'), (3, 7, 4, 1, 's'), (4, 8, 2, 1, 's'), (4, 3, 2, 2, 'w')],
    [(4, 0, 2, 1, 'r'), (4, 1, 2, 1, 'g'), (1, 2, 8, 6, 'G'), (2, 3, 6, 3, 'D'), (3, 4, 1, 1, 't'), (6, 4, 1, 1, 't'), (3, 8, 4, 2, 'g')],
    [(3, 1, 4, 1, 'g'), (2, 2, 6, 1, 'g'), (1, 3, 8, 4, 'g'), (2, 7, 6, 1, 'g'), (3, 8, 4, 1, 'g'), (4, 4, 2, 2, 'k'), (4, 2, 2, 1, 'D'), (2, 4, 1, 2, 'D'), (7, 4, 1, 2, 'D'), (4, 7, 2, 1, 'D'), (8, 8, 2, 2, 'k')],
    [(0, 1, 10, 9, 'k'), (1, 2, 8, 7, 'G'), (2, 3, 6, 5, 'g'), (4, 4, 2, 2, 'y'), (2, 3, 1, 1, 'e')],
]
for i, rects in enumerate(MINI):
    o(sprite(106 + i * 12, 16, rects, sc=1))
# orb flicker & robot antenna on shelf
o(f'<rect x="{106 + 24 + 4}" y="20" width="2" height="2" fill="{C("w")}"><animate attributeName="opacity" values="0;1;0;0;1;0" dur="1.3s" calcMode="discrete" repeatCount="indefinite"/></rect>')
o(f'<rect x="{106 + 48 + 4}" y="16" width="2" height="1" fill="{C("y")}"><animate attributeName="opacity" values="1;0" dur="1s" calcMode="discrete" repeatCount="indefinite"/></rect>')

# --- desk
o(px([(100, 62, 90, 3, 'o'), (100, 64, 90, 1, 'b'), (102, 65, 3, 31, 'b'), (185, 65, 3, 31, 'b'), (160, 65, 24, 11, 'b'),
      (160, 75, 24, 1, 'B'), (169, 69, 6, 1, 'y')]))
# monitor
o(px([(146, 34, 32, 22, 'k'), (160, 56, 4, 4, 'g'), (155, 60, 14, 2, 'g'), (174, 54, 2, 1, 'e')]))
o(f'<rect x="148" y="36" width="28" height="18" fill="#1e1a33"/>')
o('<clipPath id="scr"><rect x="148" y="36" width="28" height="18"/></clipPath>')
code_cols = ['l', 't', 'y', 'p', 'G', 's', 'e']
lines = []
rng = random.Random(9)
for j in range(16):
    ind = rng.choice([0, 0, 2, 2, 4])
    xx = 150 + ind
    segs = []
    for _ in range(rng.randint(1, 4)):
        w = rng.randint(2, 7)
        if xx + w > 174:
            break
        segs.append((xx, w, rng.choice(code_cols)))
        xx += w + 1
    lines.append(segs)
code = Px()
for rep in range(2):
    for j, segs in enumerate(lines):
        for (xx, w, c) in segs:
            code.add(xx, 38 + rep * 32 + j * 2, w, 1, c)
o('<g clip-path="url(#scr)"><g>'
  + '<animateTransform attributeName="transform" type="translate" values="'
  + ";".join(f"0 {-2 * k}" for k in range(17)) + '" dur="8.5s" calcMode="discrete" repeatCount="indefinite"/>'
  + code.svg() + '</g></g>')
o(f'<rect x="150" y="52" width="2" height="1" fill="{C("y")}"><animate attributeName="opacity" values="1;0" dur=".8s" calcMode="discrete" repeatCount="indefinite"/></rect>')
# keyboard, mug
o(px([(130, 60, 16, 2, 'G'), (131, 60, 1, 1, 'g'), (134, 60, 1, 1, 'g'), (137, 60, 1, 1, 'g'), (140, 60, 1, 1, 'g'), (143, 60, 1, 1, 'g'),
      (180, 56, 6, 6, 'r'), (180, 56, 6, 1, 'R'), (186, 57, 2, 1, 'r'), (187, 58, 1, 2, 'r'), (186, 60, 2, 1, 'r'), (182, 58, 2, 2, 'w')]))
for i in range(3):
    o(f'<rect x="182" y="55" width="1" height="1" fill="#fffaf0" opacity="0">'
      f'<animate attributeName="y" values="55;53;51;49;47" dur="2.4s" begin="-{f(i * .8)}s" calcMode="discrete" repeatCount="indefinite"/>'
      f'<animate attributeName="x" values="182;183;182;181;182" dur="2.4s" begin="-{f(i * .8)}s" calcMode="discrete" repeatCount="indefinite"/>'
      f'<animate attributeName="opacity" values="0;.9;.7;.4;0" dur="2.4s" begin="-{f(i * .8)}s" calcMode="discrete" repeatCount="indefinite"/></rect>')
# lamp (body)
o(px([(100, 60, 8, 2, 'k'), (102, 46, 2, 14, 'g'), (102, 44, 8, 2, 'g'), (106, 42, 7, 2, 'Y'), (105, 44, 9, 2, 'Y'), (105, 46, 9, 1, 'R')]))

# --- chair + character
o(px([(113, 46, 3, 24, 'L'), (112, 46, 5, 2, 'L'), (113, 67, 17, 3, 'L'), (113, 69, 17, 1, 'D'), (120, 70, 2, 24, 'g'), (114, 94, 16, 2, 'k')]))
o(px([(120, 63, 13, 4, 'S'), (130, 67, 3, 26, 'S'), (130, 93, 6, 3, 'k'), (118, 50, 11, 13, 't'), (118, 50, 2, 13, 'T'), (117, 47, 4, 4, 'T'),
      (124, 51, 4, 6, 'T')]))
# head group bobs to the music
o('<g><animateTransform attributeName="transform" type="translate" values="0 0;0 1" dur="1.1s" calcMode="discrete" repeatCount="indefinite"/>')
o(px([(123, 48, 3, 2, 'F'), (122, 42, 7, 6, 'F'), (129, 45, 1, 1, 'F'), (120, 39, 9, 3, 'H'), (119, 41, 3, 6, 'H'), (121, 38, 7, 1, 'k'),
      (120, 39, 1, 4, 'k'), (121, 43, 3, 4, 'r'), (121, 43, 3, 1, 'R'), (126, 47, 2, 1, '#e4a88a')]))
o(f'<rect x="127" y="44" width="1" height="1" fill="{INK}">' + loop("opacity", [(0, 1), (3.4, 0), (3.55, 1)], 4.0, calc="discrete") + '</rect>')
o('</g>')
o(frames_svg([([(126, 57, 8, 2, 't'), (134, 57, 2, 2, 'F')], .16), ([(126, 56, 8, 2, 't'), (134, 56, 2, 2, 'F')], .16),
              ([(126, 57, 8, 2, 't'), (134, 57, 2, 2, 'F')], .16), ([(126, 57, 8, 2, 't'), (134, 57, 2, 2, 'F')], .3),
              ([(126, 56, 8, 2, 't'), (134, 56, 2, 2, 'F')], .14)]))

# --- night overlay (window excluded), then emissive things
o(f'<path d="M0 0H192V112H0ZM12 14V54H74V14Z" fill-rule="evenodd" fill="#1a1440" opacity="0">'
  + loop("opacity", list(zip(KT, [.14, 0, 0, .2, .45, .45, .28, .14])), DAYT) + '</path>')
LAMP = [(10.3, 0), (10.4, 1), (10.5, 0), (10.6, 1), (21.2, 1), (21.5, 0)]
cone = Px()
for y in range(47, 62):
    a = 106 - (y - 47) * .45
    b = 113 + (y - 47) * .3
    cone.add(round(a), y, round(b) - round(a), 1, 'y')
o(f'<g opacity="0">' + loop("opacity", [(t, v * .16) for t, v in LAMP], DAYT, calc="discrete") + cone.svg() + '</g>')
o(f'<rect x="106" y="46" width="7" height="1" fill="#fffaf0" opacity="0">' + loop("opacity", LAMP, DAYT, calc="discrete") + '</rect>')
o(f'<rect x="146" y="34" width="32" height="22" fill="#9b8cff" opacity="0">'
  + loop("opacity", list(zip(KT, [.05, 0, 0, .05, .12, .12, .08, .05])), DAYT) + '</rect>')
# fairy bulbs
bcols = ['y', 'r', 't', 'p', 's']
for k, x in enumerate(range(6, 192, 12)):
    c = bcols[k % 5]
    dur = random.uniform(1.4, 2.6)
    o(f'<rect x="{x}" y="{ys[x] + 1}" width="2" height="2" fill="{C(c)}"><animate attributeName="opacity" values="1;.35;1" dur="{f(dur)}s" begin="-{f(random.uniform(0, dur))}s" repeatCount="indefinite"/></rect>')
# dust motes
for i in range(5):
    x = random.randint(104, 124)
    o(f'<rect x="{x}" y="58" width="1" height="1" fill="#fffaf0" opacity="0">'
      f'<animate attributeName="y" values="60;56;52;49;47;45" dur="{f(4 + i * .7)}s" begin="-{f(i * 1.1)}s" calcMode="discrete" repeatCount="indefinite"/>'
      f'<animate attributeName="opacity" values="0;.7;.7;0" dur="{f(4 + i * .7)}s" begin="-{f(i * 1.1)}s" repeatCount="indefinite"/></rect>')

# --- selection marquee + cursor hopping across the shelf (7 x 3s)
PT, SLOT, MV = 21.0, 3.0, .45


def hop(attr, vals):
    seq = [vals[-1]]
    times = [0.0]
    for i, v in enumerate(vals):
        seq += [v, v]
        times += [i * SLOT + MV, i * SLOT + SLOT]
    sp = ";".join(".6 0 .3 1" if j % 2 == 0 else "0 0 1 1" for j in range(len(seq) - 1))
    return (f'<animate attributeName="{attr}" values="{";".join(f(v) for v in seq)}" '
            f'keyTimes="{";".join("1" if t >= PT else f(t / PT, 4) for t in times)}" dur="{f(PT)}s" '
            f'repeatCount="indefinite" calcMode="spline" keySplines="{sp}"/>')


mx = [106 + i * 12 - 1.25 for i in range(7)]
o(f'<rect x="{mx[0]}" y="14.75" width="12.5" height="12" fill="none" stroke="{INK}" stroke-width=".5">{hop("x", mx)}</rect>')
o(f'<rect x="{mx[0]}" y="14.75" width="12.5" height="12" fill="none" stroke="#fffaf0" stroke-width=".5" stroke-dasharray="1 1">'
  f'{hop("x", mx)}<animate attributeName="stroke-dashoffset" values="0;2" dur=".5s" repeatCount="indefinite"/></rect>')
ARROW = ["#.....", "##....", "#w#...", "#ww#..", "#www#.", "#wwww#", "#ww###", "#.#w#.", "...##."]
arrow = []
for ry, row in enumerate(ARROW):
    for rx, c in enumerate(row):
        if c == '#':
            arrow.append((rx, ry, 1, 1, 'k'))
        elif c == 'w':
            arrow.append((rx, ry, 1, 1, 'w'))
o('<g><animateTransform attributeName="transform" type="translate" values="'
  + ";".join(f"{f(v + 10)} 22" for v in [mx[-1]] + sum([[m, m] for m in mx], [])) + '" keyTimes="'
  + ";".join("1" if t >= PT else f(t / PT, 4) for t in [0.0] + sum([[i * SLOT + MV, i * SLOT + SLOT] for i in range(7)], []))
  + f'" dur="{f(PT)}s" repeatCount="indefinite" calcMode="spline" keySplines="'
  + ";".join(".6 0 .3 1" if j % 2 == 0 else "0 0 1 1" for j in range(14)) + '"/>' + px(arrow) + '</g>')

o('</g>')  # scene

# --- status bar (synced with marquee)
PROJ = [
    ("NUCLEUS V1", "y", "01 · CPU SOC", "My own 32-bit SoC core in VHDL: boot ROM,", "SRAM, UART, SPI, I²C and IRQ, on an FPGA.", "VHDL RTL · FPGA", True),
    ("MANUSCRIPT", "l", "02 · INSTRUCTION SET", "A clean-slate ISA with orthogonal registers,", "a trap model, an assembler and a simulator.", "ISA spec · Toolchain", True),
    ("PLASMA", "p", "03 · REAL-TIME OS", "A tiny real-time kernel for Nucleus V1:", "priority scheduling, IRQs, IPC and a HAL.", "C · Assembly", True),
    ("NØRVA", "s", "04 · BROWSER", "A memory-safe browser that blocks trackers", "and keeps every site in its own sandbox.", "Rust", True),
    ("KODAI", "t", "05 · CODING AGENT", "A coding agent that runs on very little RAM,", "works with any model and stays sandboxed.", "Rust", True),
    ("VECTRA", "r", "06 · MEDIA SUITE", "Fast, hardware-accelerated transcoding,", "demuxing and frame-by-frame inspection.", "C++20 · SIMD", True),
    ("PERSONAL SPACE", "e", "07 · LOCAL-FIRST", "An offline-first desktop for encrypted", "notes and documents. Nothing leaves it.", "Python 3.11+", True),
]
for i, (nm, col, eyebrow, d1, d2, tech, live) in enumerate(PROJ):
    s = i * SLOT
    o(f'<g opacity="0">' + loop("opacity", [(s + .2, 0), (s + .25, 1), (s + 2.95, 1), (s + 3, 0)], PT, calc="discrete"))
    o(f'<rect x="56" y="722" width="14" height="14" fill="{INK}"/><rect x="58" y="724" width="10" height="10" fill="{C(col)}"/>')
    o(ptext(f"LAYER 0{i + 1}/07", 80, 722, 2, INK2))
    o(ptext(nm, 80 + pwidth("LAYER 01/07", 2) + 16, 722, 2, INK))
    o(txt(56, 754, f"{d1} {d2}", 12.5, INK2, weight=600))
    o(ptext(f"X {106 + i * 12:03d}  Y 016", 904, 722, 2, INK2, anchor="end"))
    o('</g>')
o(ptext("ZOOM 400%", 904, 744, 2, INK2, anchor="end"))
o('</g>')  # app window reveal


# ============================================================ SPRITES ====
def spr_chip():
    base = [(3, 3, 10, 10, 'k'), (4, 4, 8, 8, 'D'), (6, 6, 4, 4, 'L'), (4, 4, 1, 1, 'l')]
    for p in (4, 6, 9, 11):
        base += [(p, 1, 1, 2, 'g'), (p, 13, 1, 2, 'g'), (1, p, 2, 1, 'g'), (13, p, 2, 1, 'g')]
    fr = [([(7, 7, 2, 2, 'y'), (4, 1, 1, 1, 'y')], .22), ([(7, 7, 2, 2, 'w'), (14, 6, 1, 1, 'y')], .22),
          ([(7, 7, 2, 2, 'y'), (11, 14, 1, 1, 'y')], .22), ([(7, 7, 2, 2, 'Y'), (1, 9, 1, 1, 'y')], .22)]
    return base, fr


def spr_book():
    base = [(1, 3, 14, 11, 'k'), (2, 4, 5, 9, 'c'), (9, 4, 5, 9, 'c'), (7, 4, 2, 9, 'G'), (6, 4, 1, 9, 'G'), (9, 4, 1, 9, 'G'),
            (11, 12, 1, 3, 'r'), (2, 13, 12, 1, 'L')]
    L = [(3, 6), (3, 8), (3, 10), (10, 6), (10, 8), (10, 10)]
    fr = [([(x, y, 3, 1, 'L') for x, y in L[:j]], .35 if j < 6 else 1.4) for j in range(7)]
    return base, fr


def spr_orb():
    D = disk(8, 7.5, 6)
    O = edge(D)
    base = runs(D - O, 'D') + runs(O, 'k') + [(5, 14, 6, 1, 'g'), (4, 15, 8, 1, 'k'), (5, 4, 2, 1, 'w'), (4, 5, 1, 1, 'w'), (7, 7, 2, 2, 'w')]
    inner = D - O
    fr = []
    for seed in (1, 2, 3, 4):
        rng = random.Random(seed)
        pix = set()
        for _ in range(3):
            x, y = 8, 7
            ang = rng.uniform(0, 6.28)
            for _ in range(8):
                x += round(math.cos(ang) + rng.uniform(-.6, .6))
                y += round(math.sin(ang) + rng.uniform(-.6, .6))
                if (x, y) not in inner:
                    break
                pix.add((x, y))
        fr.append((runs(pix, 'p') + [(7, 7, 2, 2, 'w')], .12))
    return base, fr


def spr_shield():
    S = set()
    for y in range(3, 10):
        for x in range(4, 12):
            S.add((x, y))
    for y, (a, b) in {10: (5, 10), 11: (6, 9), 12: (7, 8)}.items():
        for x in range(a, b + 1):
            S.add((x, y))
    base = runs(ring8(S), 'k') + runs({p for p in S if p[0] < 8}, 's') + runs({p for p in S if p[0] >= 8}, 'S')
    base += [(6, 5, 4, 2, 'w'), (7, 7, 2, 3, 'w')]
    fr = []
    for k in range(9):
        g = {(x, y) for (x, y) in S if x - y in (k - 8, k - 7)} - {(x, y) for x in range(6, 10) for y in range(5, 10)}
        fr.append((runs(g, 'c'), .07))
    fr.append(([], 1.4))
    bug = (f'<rect x="16" y="8" width="1" height="1" fill="{C("r")}">'
           f'<animate attributeName="x" values="16;15;14;13;14;15;16;17" dur="2.2s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    return base, fr, bug


def spr_robot():
    base = [(7, 2, 2, 2, 'g'), (2, 4, 12, 9, 'k'), (3, 5, 10, 7, 'G'), (4, 6, 8, 3, 'D'), (6, 10, 4, 1, 'g'),
            (1, 7, 1, 3, 'g'), (14, 7, 1, 3, 'g'), (6, 13, 4, 1, 'g'), (3, 14, 10, 2, 'l'), (3, 14, 10, 1, 'L')]

    def eyes(dx):
        return [(5 + dx, 6, 2, 2, 't'), (9 + dx, 6, 2, 2, 't')]
    fr = [(eyes(0), 1.2), (eyes(-1), .5), (eyes(0), .4), (eyes(1), .5), (eyes(0), .8), ([(5, 7, 2, 1, 't'), (9, 7, 2, 1, 't')], .12)]
    ant = (f'<rect x="7" y="0" width="2" height="2" fill="{C("r")}"><animate attributeName="fill" values="{C("r")};{C("y")}" '
           f'dur="1.2s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    return base, fr, ant


def spr_reel():
    D = disk(7.5, 7.5, 6.5)
    O = edge(D)
    base = runs(D - O, 'g') + runs(O, 'k') + [(11, 13, 5, 3, 'k'), (12, 14, 1, 1, 'c'), (14, 14, 1, 1, 'c'), (7, 7, 2, 2, 'k')]
    fr = []
    for a0 in (0, 30, 60):
        hs = []
        for q in range(4):
            a = math.radians(a0 + q * 90)
            hs.append((round(7.5 + 3.6 * math.cos(a) - 1), round(7.5 + 3.6 * math.sin(a) - 1), 2, 2, 'D'))
        fr.append((hs, .14))
    return base, fr


def spr_safe():
    base = [(1, 2, 14, 12, 'k'), (2, 3, 12, 10, 'g'), (3, 4, 9, 8, 'G'), (12, 5, 1, 2, 'k'), (12, 9, 1, 2, 'k'),
            (7, 6, 2, 1, 'y'), (6, 7, 4, 2, 'y'), (7, 9, 2, 1, 'y'), (10, 6, 1, 4, 'k'), (2, 14, 2, 2, 'k'), (12, 14, 2, 2, 'k')]
    fr = [([(7, 6, 1, 1, 'k')], .3), ([(9, 7, 1, 1, 'k')], .3), ([(8, 9, 1, 1, 'k')], .3), ([(6, 8, 1, 1, 'k')], .3)]
    led = (f'<rect x="4" y="5" width="1" height="1" fill="{C("e")}"><animate attributeName="opacity" values="1;0" dur="1.6s" '
           f'calcMode="discrete" repeatCount="indefinite"/></rect>')
    return base, fr, led


def spr_seed():
    base = [(3, 9, 10, 2, 'R'), (4, 11, 8, 4, 'r'), (4, 11, 2, 4, 'R'), (4, 9, 8, 1, 'B'), (4, 15, 8, 1, 'k')]
    f4 = [(8, 4, 1, 5, 'E'), (5, 4, 3, 2, 'e'), (9, 3, 3, 2, 'e'), (6, 5, 2, 1, 'E'), (9, 4, 2, 1, 'E')]
    fr = [([], .5), ([(8, 8, 1, 1, 'e')], .5), ([(8, 6, 1, 3, 'e')], .5),
          ([(8, 5, 1, 4, 'E'), (6, 5, 2, 1, 'e'), (9, 4, 2, 1, 'e')], .5), (f4, .6),
          (f4 + [(7, 1, 3, 3, 'p'), (8, 2, 1, 1, 'y')], 1.8)]
    return base, fr


def spr_ghost():
    G = ["................",
         ".....kkkkkk.....",
         "....kwwwwwwk....",
         "...kwwwwwwwwk...",
         "..kwwwwwwwwwwk..",
         "..kwwkkwwkkwwk..",
         "..kwwkkwwkkwwk..",
         "..kwwwwwwwwwwk..",
         "..kwwwwkkwwwGk..",
         "..kwwwwkkwwwGk..",
         "..kwwwwwwwwwGk..",
         "..kwwwwwwwwwGk..",
         "..kwwwwwwwwGGk..",
         "..kwk.kwwk.kGk..",
         "..kk...kk...kk..",
         "................"]
    base = [(x, y, 1, 1, c) for y, row in enumerate(G) for x, c in enumerate(row) if c != '.']
    eyes = lambda c: [(6, 6, 1, 1, c), (10, 6, 1, 1, c)]
    fr = [(eyes('r'), 1.6), ([(5, 5, 2, 2, 'w'), (9, 5, 2, 2, 'w')], .12), (eyes('r'), .5),
          ([(5, 5, 2, 2, 'w'), (9, 5, 2, 2, 'w')], .12), (eyes('R'), .9)]
    return base, fr


def spr_trophy():
    base = [(4, 2, 8, 1, 'y'), (4, 3, 8, 4, 'y'), (5, 7, 6, 1, 'y'), (6, 8, 4, 1, 'y'), (7, 9, 2, 2, 'Y'), (9, 3, 3, 4, 'Y'),
            (2, 3, 2, 1, 'y'), (2, 4, 1, 2, 'y'), (3, 6, 1, 1, 'y'), (12, 3, 2, 1, 'Y'), (13, 4, 1, 2, 'Y'), (12, 6, 1, 1, 'Y'),
            (5, 11, 6, 1, 'Y'), (4, 12, 8, 3, 'B'), (6, 13, 4, 1, 'y'), (3, 15, 10, 1, 'k')]
    fr = [([], 1.4)] + [([(x, y, 1, 1, 'w') for (x, y) in [(4 + k, 6), (5 + k, 5), (6 + k, 4), (7 + k, 3)] if 4 <= x <= 11], .08) for k in range(-2, 8)]
    return base, fr


def spr_mega():
    base = [(1, 6, 2, 4, 'k'), (3, 6, 2, 4, 'r'), (5, 5, 2, 6, 'r'), (7, 4, 2, 8, 'r'), (9, 3, 2, 10, 'r'), (11, 3, 1, 10, 'R'),
            (3, 9, 8, 1, 'R'), (5, 11, 2, 3, 'k')]
    fr = [([], .35), ([(13, 6, 1, 4, 'y')], .3), ([(13, 6, 1, 4, 'y'), (15, 4, 1, 8, 'y')], .6)]
    return base, fr


def tile(x, y, spec):
    base, fr, *extra = spec
    s = f'<rect x="{x}" y="{y}" width="96" height="96" fill="{INK}"/><rect x="{x + 4}" y="{y + 4}" width="88" height="88" fill="url(#checker)"/>'
    s += (f'<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -4;0 0" dur="1.6s" '
          f'calcMode="discrete" repeatCount="indefinite" begin="-{f(random.uniform(0, 1.6))}s"/>'
          + sprite(x + 16, y + 18, base, fr, sc=4, extra=extra[0] if extra else "") + '</g>')
    s += f'<rect x="{x + 16}" y="{y + 82}" width="64" height="4" fill="{INK}" opacity=".12"/>'
    return s


def section(y, num, title, sub, color, delay):
    o(f'<g>{reveal(delay)}')
    o(f'<rect x="40" y="{y}" width="28" height="28" fill="{C(color)}"/>')
    o(ptext(num, 54, y + 7, 2, INK, anchor="middle"))
    o(ptext(title, 84, y, 4, CREAM, shadow='D', sh=(1, 1)))
    o(txt(40, y + 60, sub, 15, LIL, weight=600))
    o('</g>')


# ========================================================== THE SHELF ====
section(820, "01", "THE SHELF", "Eight things I'm building, from silicon up to a horror game.", 'y', 0.9)
SPECS = [spr_chip(), spr_book(), spr_orb(), spr_shield(), spr_robot(), spr_reel(), spr_safe()]
cards = PROJ + [("LAST FAST", "R", "08 · HORROR GAME", "An open-source horror game. Pixel dread,", "dark corridors, and no way out.", "Open source · Game dev", True)]
SPECS.append(spr_ghost())
CY0 = 904
for i, (nm, col, eyebrow, d1, d2, tech, live) in enumerate(cards):
    x = 40 + (i % 2) * 450
    y = CY0 + (i // 2) * 172
    o(f'<g>{reveal(1.0 + i * .08)}')
    o(pbox(x, y, 430, 150, CREAM))
    o(tile(x + 20, y + 22, SPECS[i]))
    if nm == "LAST FAST":
        o(f'<rect x="{x + 24}" y="{y + 26}" width="88" height="88" fill="{SHADOW}" opacity="0">'
          + loop("opacity", [(0, 0), (3.2, 0), (3.25, .9), (3.35, 0), (3.45, .9), (4.6, .9), (4.65, 0)], 6.0, calc="discrete") + '</rect>')
    c, _ = chip(x + 132, y + 20, eyebrow, col)
    o(c)
    o(ptext(nm, x + 132, y + 50, 3, INK))
    o(txt(x + 132, y + 93, d1, 13, INK2, weight=600))
    o(txt(x + 132, y + 110, d2, 13, INK2, weight=600))
    o(txt(x + 132, y + 134, tech, 11.5, '#8a82a6', weight=700))
    lab = "SOON" if live is None else ("BUILDING" if live else "PLANNED")
    bgc = 'G' if live is None else ('e' if live else 'l')
    cw = pwidth(lab, 2) + 14
    c, _ = chip(x + 410 - cw, y + 120, lab, bgc)
    o(c)
    if live:
        o(f'<rect x="{f(x + 410 - cw - 10)}" y="{y + 129}" width="6" height="6" fill="{C("e")}">'
          f'<animate attributeName="opacity" values="1;0" dur="1s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    o('</g>')

# ========================================================== PALETTE ======
PY = 1636
section(PY, "02", "PALETTE", "The colours I paint with, from RTL up to Rust.", 'p', 1.5)
SWATCH = [("RUST", "#E5734A", "Browser and agents"), ("C++20", "#5FA8FF", "Media and SIMD"), ("PYTHON", "#FFC857", "Local-first apps"),
          ("VHDL", "#2EC4B6", "Nucleus V1 RTL"), ("MANUSCRIPT", "#9B8CFF", "Custom ISA asm"), ("C · PLASMA", "#FF8FB1", "RTOS and POSIX")]
SWT = 9.0
sw_w = 136
gap = (880 - 6 * sw_w) / 5
o(f'<g>{reveal(1.6)}')
for i, (nm, hx, use) in enumerate(SWATCH):
    x = 40 + i * (sw_w + gap)
    y = PY + 92
    t0 = i * 1.5
    o(f'<g>' + f'<animateTransform attributeName="transform" type="translate" values="0 0;0 0;0 -8;0 -8;0 0;0 0" '
      f'keyTimes="0;{f(t0 / SWT, 4)};{f((t0 + .15) / SWT, 4)};{f((t0 + 1.35) / SWT, 4)};{f((t0 + 1.5) / SWT, 4)};1" '
      f'dur="{f(SWT)}s" calcMode="discrete" repeatCount="indefinite"/>')
    o(pbox(x, y, sw_w, 96, hx.lower()))
    o(ptext(hx, x + 14, y + 14, 2, INK))
    # paint drip
    dx = x + 24 + (i * 37) % 80
    dly = random.uniform(0, 3)
    o(f'<rect x="{f(dx)}" y="{y + 92}" width="8" height="0" fill="{hx.lower()}">'
      f'<animate attributeName="height" values="0;4;8;12;12;0" dur="3.2s" begin="-{f(dly)}s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    o(f'<rect x="{f(dx + 2)}" y="{y + 104}" width="4" height="4" fill="{hx.lower()}" opacity="0">'
      f'<animate attributeName="y" values="{y + 104};{y + 104};{y + 104};{y + 104};{y + 112};{y + 122};{y + 132}" dur="3.2s" begin="-{f(dly)}s" calcMode="discrete" repeatCount="indefinite"/>'
      f'<animate attributeName="opacity" values="0;0;0;0;1;1;0" dur="3.2s" begin="-{f(dly)}s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    o('</g>')
    o(ptext(nm, x, y + 124, 2, CREAM))
    o(txt(x, y + 160, use, 13, LIL, weight=600))
# eyedropper hopping
dropper = []
for ry, row in enumerate(TOOLS[3].split("|")):
    for rx, c in enumerate(row):
        if c == '#':
            dropper.append((rx, ry, 1, 1, 'w'))
xs = [40 + i * (sw_w + gap) + sw_w - 30 for i in range(6)]
o('<g><animateTransform attributeName="transform" type="translate" values="'
  + ";".join(f"{f(v)} {PY + 68}" for v in xs) + f'" dur="{f(SWT)}s" calcMode="discrete" repeatCount="indefinite"/>'
  + sprite(0, 0, [(rx + 1, ry + 1, 1, 1, 'k') for rx, ry, *_ in dropper] + dropper, sc=4) + '</g>')
o('</g>')

# ========================================================== SCHOOL =======
EY = 1960
section(EY, "03", "SCHOOL", "Both degrees from Mumbai University.", 't', 1.8)
EDU = [("POSTGRADUATE", 'y', "M.Sc. Information Technology", "Won an inter-collegiate project grant.", 8.7, spr_trophy()),
       ("UNDERGRADUATE", 's', "B.Sc. Information Technology", "Led the college tech summit.", 8.3, spr_mega())]
for i, (lvl, col, deg, ach, g, spec) in enumerate(EDU):
    x = 40 + i * 450
    y = EY + 88
    o(f'<g>{reveal(1.9 + i * .1)}')
    o(pbox(x, y, 430, 172, CREAM))
    o(tile(x + 20, y + 22, spec))
    c, _ = chip(x + 132, y + 20, lvl, col)
    o(c)
    o(txt(x + 132, y + 68, deg, 17, INK, weight=800))
    o(txt(x + 132, y + 88, "Mumbai University", 13, INK2, weight=600))
    o(txt(x + 132, y + 106, ach, 13, INK2, weight=600))
    # segmented CGPA bar: fills block by block, then a shine runs across
    bx, by = x + 132, y + 124
    full = int(g)
    part = g - full
    ET = 7.0
    for k in range(10):
        sx = bx + k * 20
        o(f'<rect x="{sx}" y="{by}" width="18" height="18" fill="{INK}"/><rect x="{sx + 2}" y="{by + 2}" width="14" height="14" fill="#e8dcc6"/>')
        wfill = 14 if k < full else (round(14 * part) if k == full else 0)
        if wfill:
            t = .3 + k * .12
            o(f'<rect x="{sx + 2}" y="{by + 2}" width="{wfill}" height="14" fill="{C(col)}" opacity="0">'
              + loop("opacity", [(t, 0), (t + .01, 1), (6.6, 1), (6.7, 0)], ET, calc="discrete") + '</rect>')
            o(f'<rect x="{sx + 2}" y="{by + 2}" width="{min(wfill, 4)}" height="4" fill="#fffaf0" opacity="0">'
              + loop("opacity", [(t + .01, 0), (t + .02, .7), (6.6, .7), (6.7, 0)], ET, calc="discrete") + '</rect>')
    o(ptext(f"{g}", x + 410, by - 2, 3, INK, anchor="end"))
    o(txt(x + 410, by - 8, "CGPA", 10, '#8a82a6', weight=800, anchor="end", ls=1))
    o('</g>')

# ========================================================== FOOTER =======
FY = 2290
o(f'<g>{reveal(2.1, dy=0)}')
o(ptext("UTKARSH MANOJ PANDEY", 40, FY, 2, CREAM))
o(ptext("MANUSCRIPT · NUCLEUS V1 · PLASMA", 920, FY, 2, LIL, anchor="end"))
o('</g>')
GY = 2344
g = Px()
g.add(0, GY + 12, 960, 64, '#3b2a2a')
g.add(0, GY + 4, 960, 8, '#4a8f3a')
for x in range(0, 960, 8):
    if random.random() < .6:
        g.add(x, GY, 4, 4, '#4a8f3a')
for x in range(0, 960, 16):
    g.add(x + random.randint(0, 8), GY + 4, 4, 4, '#7ac74f')
for x in range(0, 960, 28):
    g.add(x + random.randint(0, 20), GY + 20 + random.randint(0, 40), 4, 4, '#4d3535')
o(g.svg())
for fx in (90, 260, 410, 610, 780, 900):
    col = random.choice(['p', 'y', 'l'])
    o(sprite(fx, GY - 20, [(1, 2, 1, 4, 'E')], [([(0, 0, 3, 1, col), (1, 1, 1, 1, 'y'), (0, 1, 1, 1, col), (2, 1, 1, 1, col)], .8),
                                                  ([(1, 0, 3, 1, col), (2, 1, 1, 1, 'y'), (1, 1, 1, 1, col), (3, 1, 1, 1, col)], .8)], sc=4))
# walking cat
wbase = [(3, 3, 9, 4, 'Y'), (11, 1, 5, 4, 'Y'), (11, 0, 1, 1, 'Y'), (14, 0, 1, 1, 'Y'), (14, 2, 1, 1, 'k'), (15, 3, 1, 1, 'p'),
         (5, 3, 1, 2, 'y'), (8, 3, 1, 2, 'y'), (1, 1, 1, 3, 'Y'), (2, 3, 1, 1, 'Y'), (0, 0, 1, 2, 'Y')]
wfr = [([(4, 7, 1, 2, 'Y'), (6, 7, 1, 2, 'Y'), (9, 7, 1, 2, 'Y'), (11, 7, 1, 2, 'Y')], .22),
       ([(3, 7, 1, 2, 'Y'), (7, 7, 1, 2, 'Y'), (8, 7, 1, 2, 'Y'), (12, 7, 1, 2, 'Y')], .22)]
o(f'<g><animateTransform attributeName="transform" type="translate" values="-80 {GY - 36};980 {GY - 36}" dur="22s" repeatCount="indefinite"/>'
  + sprite(0, 0, wbase, wfr, sc=4) + '</g>')

o('</svg>')
dest = sys.argv[1] if len(sys.argv) > 1 else "master_command_deck_pixelstudio.svg"
with open(dest, "w", encoding="utf-8") as fh:
    fh.write("\n".join(out))
print(dest, sum(len(s) for s in out), "bytes")
