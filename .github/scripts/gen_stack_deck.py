#!/usr/bin/env python3
"""Generate master_command_deck_stack_{light,dark}.svg -- "The Stack".

A pixel-art tower painted inside a pixel editor. Every floor is one layer of the
stack, from the chip under the roof down to the horror game in the basement. A
little elevator rides down the floors; the layer panel, the marching-ants
marquee, the ruler, the timeline and the floor dial all follow it. A dog trots
along the grass at the bottom.

Pure SVG + SMIL (GitHub-safe: no scripts, no web fonts). Headings use a hand-made
5x7 bitmap font. Two files are written, one per theme; the README picks one with
<picture> + prefers-color-scheme, so it follows the viewer's GitHub theme.

usage: gen_stack_deck.py [out_dir]
"""
import math
import os
import random
import sys

W, H = 960, 2106

PAL = {
    'k': '#2b2540', 'D': '#3b3355', 'w': '#fffaf0', 'c': '#fbf3e4', 'g': '#8b86a3', 'G': '#c9c3dc',
    'y': '#ffc857', 'Y': '#f2994a', 'r': '#ff6f59', 'R': '#c8423a', 't': '#2ec4b6', 'T': '#1c8c86',
    'l': '#9b8cff', 'L': '#6a5acd', 'e': '#7ac74f', 'E': '#4a8f3a', 's': '#5fa8ff', 'S': '#3a6fd8',
    'p': '#ff8fb1', 'b': '#a0643c', 'B': '#6e4127', 'o': '#c98b52', 'F': '#f2c29b', 'H': '#3b2a4f',
}

THEMES = {
    'light': dict(
        bg='#f3ead8', dots='#e2d4ba', ink='#2b2540', soft='#5d5578', faint='#8a82a6',
        win='#fffaf0', panel='#f1e6d0', border='#2b2540', shadow='#2b2540', hi='#ffe9a8',
        ruler='#ebdfc8', tick='#a89fbf', other='#171329', chk=('#efe5d2', '#e3d6bf'),
        track='#bfe0f9', other_track='#2b2563', heart_off='#e3d6bf',
        sky=['#9fd3f7', '#b5ddf8', '#cbe7fa', '#e1f1fc'], cloud='#ffffff', grass=('#7ac74f', '#4a8f3a'),
        soil=('#8a5a3b', '#6e4127'), rock=('#5c3a2a', '#4a2c1c'), leaf=('#7ac74f', '#4a8f3a'),
    ),
    'dark': dict(
        bg='#171329', dots='#262040', ink='#fbf3e4', soft='#c4bbe6', faint='#8b86a3',
        win='#221c38', panel='#2a2343', border='#0c0a16', shadow='#0a0814', hi='#3a3160',
        ruler='#2b2445', tick='#5f5888', other='#f3ead8', chk=('#2a2343', '#241e3b'),
        track='#2b2563', other_track='#bfe0f9', heart_off='#3b3355',
        sky=['#110e2a', '#17133a', '#1e1949', '#262058'], cloud='#3a3566', grass=('#3f7a3a', '#2c4f2a'),
        soil=('#4a3226', '#3a261c'), rock=('#2e1f18', '#241812'), leaf=('#3f7a3a', '#2c4f2a'),
    ),
}
TH = {}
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
    k2 = f((delay + dur * .65) / T, 4)
    ov = -3 if dy > 0 else 0
    return (f'<animate attributeName="opacity" values="0;0;1" keyTimes="0;{k};1" dur="{f(T)}s" fill="freeze"/>'
            f'<animateTransform attributeName="transform" type="translate" values="0 {dy};0 {dy};0 {ov};0 0" '
            f'keyTimes="0;{k};{k2};1" dur="{f(T)}s" fill="freeze" calcMode="spline" keySplines="0 0 1 1;.2 .8 .4 1;.4 0 .6 1"/>')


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
def _ov(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


class Px:
    """Painter's-order pixel batch: a rect joins an earlier path of its colour
    only when nothing painted after that path overlaps it."""

    def __init__(self):
        self.L = []

    def add(self, x, y, w, h, c):
        if w <= 0 or h <= 0:
            return self
        c = C(c)
        r = (x, y, w, h)
        tgt = None
        for j in range(len(self.L) - 1, -1, -1):
            col, rs = self.L[j]
            if col == c:
                tgt = j
                break
            if any(_ov(r, q) for q in rs):
                break
        if tgt is None:
            self.L.append([c, [r]])
        else:
            self.L[tgt][1].append(r)
        return self

    def many(self, rects):
        for r in rects:
            self.add(*r)
        return self

    def svg(self):
        return "".join(f'<path fill="{c}" d="' + "".join(f"M{f(x)} {f(y)}h{f(w)}v{f(h)}h{f(-w)}z" for x, y, w, h in rs) + '"/>'
                       for c, rs in self.L)


def px(rects):
    return Px().many(rects).svg()


def mv(rects, dx, dy):
    return [(x + dx, y + dy, w, h, c) for (x, y, w, h, c) in rects]


def disk(cx, cy, r):
    S = set()
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        for x in range(int(cx - r) - 1, int(cx + r) + 2):
            if (x + .5 - cx) ** 2 + (y + .5 - cy) ** 2 <= r * r:
                S.add((x, y))
    return S


def edge(S):
    return {(x, y) for (x, y) in S if any((x + dx, y + dy) not in S for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))}


def runs(S, c):
    rows = {}
    for x, y in S:
        rows.setdefault(y, []).append(x)
    res = []
    for y, xs in sorted(rows.items()):
        xs.sort()
        st = pv = xs[0]
        for x in xs[1:] + [None]:
            if x is not None and x == pv + 1:
                pv = x
                continue
            res.append((st, y, pv - st + 1, 1, c))
            if x is not None:
                st = pv = x
    return res


def ascii_px(rows, ox=0, oy=0, keymap=None):
    res = []
    for ry, row in enumerate(rows):
        for rx, ch in enumerate(row):
            if ch != '.':
                res.append((ox + rx, oy + ry, 1, 1, (keymap or {}).get(ch, ch)))
    return res


def frames_svg(frames, begin=None):
    """frames: list of (rects, dur). Discrete flip-book."""
    T = sum(d for _, d in frames)
    s = ""
    t = 0
    for k, (rs, d) in enumerate(frames):
        pts = [(0, 1), (d, 0)] if k == 0 else [(0, 0), (t, 1), (t + d, 0)]
        s += (f'<g opacity="{1 if k == 0 else 0}">' + loop("opacity", pts, T, calc="discrete", begin=begin)
              + (rs if isinstance(rs, str) else px(rs)) + '</g>')
        t += d
    return s


def sprite(x, y, base, frames=None, sc=4, extra=""):
    s = f'<g transform="translate({f(x)} {f(y)}) scale({sc})">' + px(base)
    if frames:
        s += frames_svg(frames)
    return s + extra + '</g>'


def blink(T, pts, inner, calc="discrete", begin=None, init=0):
    return f'<g opacity="{init}">' + loop("opacity", pts, T, calc=calc, begin=begin) + inner + '</g>'


def glow(cx, cy, r, col, op):
    s = ""
    for rr, a in ((r, op), (r * .62, op * 1.25), (r * .32, op * 1.5)):
        s += f'<g opacity="{f(min(a, 1), 3)}">' + px(runs(disk(cx, cy, rr), col)) + '</g>'
    return s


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
    '_': ".....|.....|.....|.....|.....|.....|#####", '★': "..#..|..#..|#####|.###.|.#.#.|#...#|.....",
}
FONT = {k: v.split("|") for k, v in FONT_SRC.items()}
MINI_FONT = {
    'A': ".#.|#.#|###|#.#|#.#", 'B': "##.|#.#|##.|#.#|##.", '1': ".#.|##.|.#.|.#.|###",
    '2': "##.|..#|.#.|#..|###", '3': "##.|..#|.#.|..#|##.", '4': "#.#|#.#|###|..#|..#",
    '5': "###|#..|##.|..#|##.", '6': ".##|#..|###|#.#|###", '^': "..#..|.###.|#####|..#..|..#..",
    'v': "..#..|..#..|#####|.###.|..#..",
}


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


def text_d(s, x, y, sc, anchor="start"):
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
    return "".join(d)


def ptext(s, x, y, sc, color, anchor="start", shadow=None, sh=(1, 1)):
    d = text_d(s, x, y, sc, anchor)
    r = ""
    if shadow:
        r += f'<path fill="{C(shadow)}" transform="translate({f(sh[0] * sc)} {f(sh[1] * sc)})" d="{d}"/>'
    return r + f'<path fill="{C(color)}" d="{d}"/>'


def mini_glyph(ch, x, y, c):
    return ascii_px([r.replace('#', 'X') for r in MINI_FONT[ch].split("|")], x, y, {'X': c})


# ------------------------------------------------------------ boxes ------
def notch(x, y, w, h, c):
    return (f"M{f(x + c)} {f(y)}H{f(x + w - c)}V{f(y + c)}H{f(x + w)}V{f(y + h - c)}H{f(x + w - c)}"
            f"V{f(y + h)}H{f(x + c)}V{f(y + h - c)}H{f(x)}V{f(y + c)}H{f(x + c)}Z")


def pbox(x, y, w, h, fill, border=None, shadow=True, b=4, so=6):
    border = border or TH['border']
    s = f'<path d="{notch(x + so, y + so, w, h, b)}" fill="{TH["shadow"]}"/>' if shadow else ''
    s += f'<path d="{notch(x, y, w, h, b)}" fill="{border}"/>'
    s += f'<path d="{notch(x + b, y + b, w - 2 * b, h - 2 * b, b)}" fill="{C(fill)}"/>'
    return s


def chip(x, y, label, bg, fg='k', sc=2):
    wdt = pwidth(label, sc) + 14
    return (f'<rect x="{f(x)}" y="{f(y)}" width="{f(wdt)}" height="{7 * sc + 8}" fill="{C(bg)}"/>'
            f'<rect x="{f(x)}" y="{f(y + 7 * sc + 8)}" width="{f(wdt)}" height="2" fill="#2b2540" opacity=".25"/>'
            + ptext(label, x + 7, y + 4, sc, fg)), wdt


# ===================================================== STACK GEOMETRY ====
PROJECTS = [   # layer order, top of the tower first
    dict(key='nucleus', name='NUCLEUS V1', col='y',
         d1='My own 32-bit SoC core in VHDL: boot ROM,', d2='SRAM, UART, SPI, I²C and IRQ, on an FPGA.', tech='VHDL RTL · FPGA'),
    dict(key='manuscript', name='MANUSCRIPT', col='l',
         d1='A clean-slate ISA with orthogonal registers,', d2='a trap model, an assembler and a simulator.', tech='ISA spec · Toolchain'),
    dict(key='plasma', name='PLASMA', col='p',
         d1='A tiny real-time kernel for Nucleus V1:', d2='priority scheduling, IRQs, IPC and a HAL.', tech='C · Assembly'),
    dict(key='norva', name='NØRVA', col='s',
         d1='A memory-safe browser that blocks trackers', d2='and keeps every site in its own sandbox.', tech='Rust'),
    dict(key='kodai', name='KODAI', col='t',
         d1='A coding agent that runs on very little RAM,', d2='works with any model and stays sandboxed.', tech='Rust'),
    dict(key='vectra', name='VECTRA', col='r',
         d1='Fast, hardware-accelerated transcoding,', d2='demuxing and frame-by-frame inspection.', tech='C++20 · SIMD'),
    dict(key='personal', name='PERSONAL SPACE', col='e',
         d1='An offline-first desktop for encrypted', d2='notes and documents. Nothing leaves it.', tech='Python 3.11+'),
    dict(key='lastfast', name='LAST FAST', col='R',
         d1='An open-source horror game. Pixel dread,', d2='dark corridors, and no way out.', tech='Open source · Game dev'),
]
SLOTS = [(24, 48, 'A'), (48, 68, '6'), (68, 88, '5'), (88, 108, '4'),
         (108, 128, '3'), (128, 148, '2'), (148, 168, '1'), (168, 188, 'B')]   # attic .. basement
FLOORS = [dict(pr, top=t, bot=bt, lvl=lv) for pr, (t, bt, lv) in zip(PROJECTS, SLOTS)]
STOPS = list(range(len(FLOORS)))   # layer 01 first: the elevator rides down the stack
SLOT = 3.0
PT = SLOT * len(STOPS)
ART_W, ART_H, SCL = 112, 200, 4
RX0, RX1 = 16, 82            # room interior x-range (art px)
SH0, SH1 = 84, 96            # elevator shaft


def mvt(k):
    return 1.5 if k == 0 else .8


def kof(fi):
    return STOPS.index(fi)


def sched(valf):
    seq = [valf(STOPS[-1])]
    times = [0.0]
    for k, s in enumerate(STOPS):
        v = valf(s)
        seq += [v, v]
        times += [k * SLOT + mvt(k), (k + 1) * SLOT]
    kt = ";".join("0" if j == 0 else ("1" if j == len(times) - 1 else f(t / PT, 4)) for j, t in enumerate(times))
    sp = ";".join(".6 0 .3 1" if j % 2 == 0 else "0 0 1 1" for j in range(len(seq) - 1))
    return seq, kt, sp


def sched_attr(attr, valf):
    seq, kt, sp = sched(valf)
    return (f'<animate attributeName="{attr}" values="{";".join(f(v) for v in seq)}" keyTimes="{kt}" '
            f'dur="{f(PT)}s" repeatCount="indefinite" calcMode="spline" keySplines="{sp}"/>')


def sched_tr(valf):
    seq, kt, sp = sched(valf)
    return (f'<animateTransform attributeName="transform" type="translate" '
            f'values="{";".join(f"{f(a)} {f(b)}" for a, b in seq)}" keyTimes="{kt}" '
            f'dur="{f(PT)}s" repeatCount="indefinite" calcMode="spline" keySplines="{sp}"/>')


def hold_pts(k, pad0=0.0, pad1=0.0):
    s = k * SLOT + mvt(k) + pad0
    e = (k + 1) * SLOT - pad1
    return [(0, 0), (s, 0), (s + .01, 1), (e - .01, 1), (e, 0)]


def hold_on(k, inner, pad0=0.0, pad1=0.0):
    return blink(PT, hold_pts(k, pad0, pad1), inner)


def travel_pts():
    pts = [(0, 1)]
    for k in range(len(STOPS)):
        s = k * SLOT
        pts += [(s, 1), (s + mvt(k), 1), (s + mvt(k) + .01, 0), ((k + 1) * SLOT - .01, 0)]
    return pts


# ========================================================== PEOPLE =======
def person(x, y, shirt='t', facing=1, legs='S', hair='H'):
    """6x11 standing figure, facing right (1) or left (-1)."""
    r = [(1, 0, 4, 1, hair), (0, 1, 5, 1, hair), (0, 2, 2, 3, hair), (2, 2, 3, 3, 'F'), (4, 3, 1, 1, 'k'),
         (1, 5, 4, 4, shirt), (5, 6, 1, 1, 'F'), (1, 9, 1, 1, legs), (3, 9, 1, 1, legs), (1, 10, 1, 1, 'k'), (3, 10, 1, 1, 'k')]
    if facing < 0:
        r = [(6 - a - w, b, w, h, c) for a, b, w, h, c in r]
    return mv(r, x, y)


# =========================================================== ROOMS =======
# each room returns (base_svg, emissive_svg); emissive is drawn above the
# night overlay, so screens and bulbs keep glowing in dark mode.
def room_lastfast(ox, oy, dark, h=22):
    """The horror-game room. Floor-anchored props sit on fy; the bulb hangs from oy."""
    b, e = [], []
    fy = oy + h - 22
    p = Px()
    p.add(ox, oy, 66, h, '#3a3050' if not dark else '#231c33')
    if h >= 22:
        for x in range(5, 66, 6):
            p.add(ox + x, oy, 1, h, '#332a47' if not dark else '#1d172b')
    else:   # damp concrete cellar
        line = '#332a47' if not dark else '#1d172b'
        for j, y in enumerate(range(0, h, 4)):
            p.add(ox, oy + y, 66, 1, line)
            for x in range(3 + (j % 2) * 5, 66, 10):
                p.add(ox + x, oy + y, 1, 4, line)
        p.add(ox + 9, oy + 4, 3, 2, '#2a3a2e')      # mould
        p.add(ox + 10, oy + 6, 1, 1, '#2a3a2e')
    b.append(p.svg())
    # cobweb in the top-right corner
    b.append('<g opacity=".45">' + px([(ox + 61 + i, oy + i, 1, 1, 'G') for i in range(5)]
                                       + [(ox + 63, oy, 1, 3, 'G'), (ox + 61, oy + 2, 4, 1, 'G')]) + '</g>')
    # ghost (drawn before the crate so it can hide behind it)
    G = ["..ccc..", ".ccccc.", "cckckcc", "ccccccc", "ccccccG", "cccccGG", "c.c.c.G"]
    gh = ascii_px(G)
    T = 9.0
    pos = [(0, 6), (5.0, 6), (5.25, 9), (5.5, 13), (7.6, 13), (7.85, 9), (8.1, 6)]
    vals = ";".join(f"{ox + x} {fy + 13}" for _, x in pos)
    kts = ";".join(f(t / T, 4) for t, _ in pos)
    b.append(f'<g transform="translate({ox + 6} {fy + 13})"><animateTransform attributeName="transform" type="translate" '
             f'values="{vals}" keyTimes="{kts}" dur="{f(T)}s" calcMode="discrete" repeatCount="indefinite"/>'
             + px(gh) + '</g>')
    # crate
    b.append(px([(ox + 3, fy + 13, 12, 9, 'o'), (ox + 3, fy + 13, 12, 1, 'Y'), (ox + 3, fy + 17, 12, 1, 'b'),
                 (ox + 8, fy + 13, 1, 9, 'b'), (ox + 3, fy + 13, 1, 9, 'b'), (ox + 14, fy + 13, 1, 9, 'b')]))
    # rocking chair
    chair = [(ox + 20, fy + 11, 1, 10, 'B'), (ox + 20, fy + 16, 8, 1, 'B'), (ox + 26, fy + 16, 1, 5, 'B'),
             (ox + 19, fy + 21, 10, 1, 'b'), (ox + 21, fy + 12, 1, 4, 'H')]
    b.append('<g><animateTransform attributeName="transform" type="translate" values="0 0;-1 0;0 0;1 0" '
             'dur="2.4s" calcMode="discrete" repeatCount="indefinite"/>' + px(chair) + '</g>')
    # CRT with static
    b.append(px([(ox + 34, fy + 13, 12, 9, 'D'), (ox + 35, fy + 14, 9, 6, '#141123'), (ox + 45, fy + 15, 1, 1, 'r'),
                 (ox + 45, fy + 17, 1, 1, 'g'), (ox + 36, fy + 10, 1, 1, 'g'), (ox + 37, fy + 11, 1, 1, 'g'),
                 (ox + 38, fy + 12, 1, 1, 'g'), (ox + 43, fy + 10, 1, 1, 'g'), (ox + 42, fy + 11, 1, 1, 'g'),
                 (ox + 41, fy + 12, 1, 1, 'g')]))
    rng = random.Random(4)
    fr = []
    for _ in range(4):
        fr.append(([(ox + 35 + rng.randint(0, 8), fy + 14 + rng.randint(0, 5), 1, 1, rng.choice('Gwg')) for _ in range(16)], .09))
    e.append(frames_svg(fr))
    e.append(f'<rect x="{ox + 35}" y="{fy + 14}" width="9" height="1" fill="#fffaf0" opacity=".35">'
             f'<animate attributeName="y" values="{";".join(str(fy + 14 + i) for i in range(6))}" dur=".9s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    # boxes
    b.append(px([(ox + 47, fy + 12, 12, 10, 'o'), (ox + 47, fy + 12, 12, 1, 'Y'), (ox + 52, fy + 12, 2, 10, 'b'),
                 (ox + 50, fy + 6, 8, 6, 'o'), (ox + 50, fy + 6, 8, 1, 'Y'), (ox + 53, fy + 6, 2, 6, 'b')]))
    # bulb: flicker, long blackout, eyes in the dark
    FL = 7.0
    lit = [(0, 1), (3.0, 0), (3.1, 1), (3.2, 0), (3.3, 1), (4.2, 0), (5.6, 1)]
    swing = ('<animateTransform attributeName="transform" type="translate" values="0 0;1 0;0 0;-1 0" '
             'dur="1.8s" calcMode="discrete" repeatCount="indefinite"/>')
    bw = 7 if h >= 22 else 3
    sp = max(1, bw - 3)
    wire = frames_svg([([(ox + 33, oy, 1, bw, 'k')], .45), ([(ox + 33, oy, 1, sp, 'k'), (ox + 34, oy + sp, 1, bw - sp, 'k')], .45),
                       ([(ox + 33, oy, 1, bw, 'k')], .45), ([(ox + 33, oy, 1, sp, 'k'), (ox + 32, oy + sp, 1, bw - sp, 'k')], .45)])
    b.append(wire)
    b.append('<g>' + swing + px([(ox + 32, oy + bw, 3, 3, 'g')]) + '</g>')
    cone_svg = glow(ox + 33.5, oy + bw + 1.5, 4.5, '#ffd98a', .16)
    dark_pts = [(t, 1 - v) for t, v in lit]
    e.append(blink(FL, dark_pts, px([(ox, oy, 66, h, '#07050d')]), init=0).replace('<g opacity="0">', '<g opacity="0" fill-opacity=".6">', 1))
    e.append(blink(FL, lit, cone_svg + '<g>' + swing + px([(ox + 32, oy + bw, 3, 3, 'y'), (ox + 33, oy + bw + 1, 1, 1, 'w')]) + '</g>', init=1))
    eyes = px([(ox + 61, fy + 16, 1, 1, 'r'), (ox + 64, fy + 16, 1, 1, 'r')])
    e.append(blink(FL, [(0, 0), (4.35, 1), (4.9, 0), (5.0, 1), (5.5, 0)], eyes))
    return "".join(b), "".join(e)


def room_personal(ox, oy, dark):
    b, e = [], []
    p = Px()
    p.add(ox, oy, 66, 18, '#f1d7ae')
    for x in range(3, 66, 6):
        p.add(ox + x, oy, 2, 18, '#ebcb9d')
    p.add(ox, oy + 16, 66, 2, '#d8b088')
    b.append(p.svg())
    # floor lamp
    b.append(px(mv([(4, 6, 1, 11, 'g'), (3, 17, 3, 1, 'k'), (3, 2, 4, 1, 'Y'), (2, 3, 6, 3, 'Y'), (2, 5, 6, 1, 'R')], ox, oy)))
    # armchair + reader
    b.append(px(mv([(9, 5, 3, 12, 'L'), (9, 5, 3, 1, 'l'), (11, 12, 10, 3, 'L'), (11, 12, 10, 1, 'l'), (11, 15, 11, 2, 'D'),
                    (19, 10, 3, 5, 'L'), (19, 10, 3, 1, 'l'), (11, 17, 1, 1, 'B'), (20, 17, 1, 1, 'B')], ox, oy)))
    b.append(px(mv([(12, 2, 4, 1, 'H'), (11, 3, 5, 1, 'H'), (11, 4, 2, 3, 'H'), (13, 4, 3, 3, 'F'), (15, 5, 1, 1, 'k'),
                    (12, 7, 4, 5, 'p'), (15, 11, 4, 1, 'S'), (18, 11, 1, 5, 'S'), (18, 16, 2, 1, 'k'),
                    (16, 6, 5, 4, 'w'), (18, 6, 1, 4, 'G'), (16, 10, 5, 1, 'r'), (16, 9, 1, 1, 'F')], ox, oy)))
    e.append(frames_svg([([(ox + 17, oy + 7, 1, 1, 'g'), (ox + 19, oy + 8, 1, 1, 'g')], 1.6),
                         ([(ox + 19, oy + 5, 1, 1, 'w'), (ox + 19, oy + 6, 2, 1, 'G')], .14),
                         ([(ox + 17, oy + 5, 1, 1, 'w'), (ox + 17, oy + 6, 1, 1, 'G')], .14),
                         ([(ox + 17, oy + 8, 1, 1, 'g'), (ox + 20, oy + 7, 1, 1, 'g')], 1.4)]))
    # picture
    b.append(px(mv([(24, 3, 11, 8, 'B'), (25, 4, 9, 6, 's'), (25, 8, 9, 2, 'e'), (27, 7, 3, 1, 'e'), (30, 6, 2, 2, 'E'),
                    (32, 5, 1, 1, 'y')], ox, oy)))
    # plant
    b.append(px(mv([(38, 13, 6, 4, 'r'), (38, 13, 6, 1, 'R'), (40, 9, 1, 4, 'E')], ox, oy)))
    lv = [(37, 8, 3, 2), (41, 6, 3, 2), (38, 11, 2, 1), (42, 10, 3, 1)]
    b.append(frames_svg([([(ox + x, oy + y, w, h, 'e') for x, y, w, h in lv], 1.0),
                         ([(ox + x + 1, oy + y, w, h, 'e') for x, y, w, h in lv], 1.0)]))
    # safe with a turning dial
    b.append(px(mv([(45, 6, 13, 11, 'k'), (46, 7, 11, 9, 'G'), (47, 8, 9, 7, 'g'), (50, 10, 3, 3, 'c'), (51, 11, 1, 1, 'k'),
                    (54, 9, 1, 5, 'k'), (46, 17, 2, 1, 'k'), (55, 17, 2, 1, 'k'), (49, 3, 5, 1, 'y'), (49, 4, 1, 2, 'y'),
                    (53, 4, 1, 2, 'y')], ox, oy)))
    b.append(frames_svg([([(ox + 50, oy + 10, 1, 1, 'R')], .3), ([(ox + 52, oy + 10, 1, 1, 'R')], .3),
                         ([(ox + 52, oy + 12, 1, 1, 'R')], .3), ([(ox + 50, oy + 12, 1, 1, 'R')], .3)]))
    e.append(f'<rect x="{ox + 47}" y="{oy + 8}" width="1" height="1" fill="{C("e")}"><animate attributeName="opacity" values="1;0" dur="1.4s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    # unplugged: socket on the wall, plug resting on the floor
    b.append(px(mv([(62, 10, 3, 4, 'c'), (63, 11, 1, 1, 'k'), (63, 12, 1, 1, 'k'), (59, 16, 2, 1, 'g'), (58, 16, 1, 1, 'k'),
                    (24, 17, 13, 1, 'l')], ox, oy)))
    if dark:
        cone = Px()
        for y in range(6, 18):
            a = round((y - 6) * .5)
            cone.add(ox + 3 - a, oy + y, 4 + 2 * a, 1, 'y')
        e.append('<g opacity=".16">' + cone.svg() + '</g>' + px(mv([(2, 5, 6, 1, 'y')], ox, oy)))
    return "".join(b), "".join(e)


def room_vectra(ox, oy, dark):
    b, e = [], []
    b.append(px([(ox, oy, 66, 18, '#4a4068')] + [(ox + x, oy + y, 3, 3, '#3e355a') for x in (19, 24) for y in (2, 7)]))
    b.append(px(mv([(3, 12, 8, 1, 'g'), (3, 12, 1, 6, 'g'), (10, 12, 1, 6, 'g'), (2, 8, 11, 4, 'k'), (3, 9, 9, 2, 'D'),
                    (13, 9, 2, 2, 'G')], ox, oy)))
    # reels
    for cx in (5, 10):
        D = disk(ox + cx + .5, oy + 5.5, 2.6)
        b.append(px(runs(D, 'k') + runs(D - edge(D), 'g')))
        fr = []
        for a0 in (0, 45):
            fr.append(([(ox + cx + round(1.3 * math.cos(math.radians(a0 + q * 90))), oy + 5 + round(1.3 * math.sin(math.radians(a0 + q * 90))), 1, 1, 'k') for q in range(4)], .15))
        b.append(frames_svg(fr))
    # beam
    beam = Px()
    for x in range(15, 35):
        t0 = round(10 - (x - 15) * .45)
        t1 = round(11 + (x - 15) * .17)
        beam.add(ox + x, oy + t0, 1, t1 - t0 + 1, 'w')
    e.append(f'<g opacity=".16"><animate attributeName="opacity" values=".16;.22;.14;.2" dur=".5s" calcMode="discrete" repeatCount="indefinite"/>' + beam.svg() + '</g>')
    # screen + flip-book bouncing ball
    b.append(px(mv([(34, 1, 28, 14, 'k')], ox, oy)))
    e.append(px(mv([(35, 2, 26, 12, '#f4f0ff'), (36, 12, 24, 1, 'G')], ox, oy)))
    fr = []
    for j in range(12):
        bx = 37 + round(j * 1.75)
        by = 9 - round(6 * abs(math.sin(j * math.pi / 6)))
        r = [(ox + bx, oy + 12, 3, 1, 'g')]
        if by >= 9:
            r.append((ox + bx - 1, oy + by + 1, 5, 2, 'r'))
        else:
            r.append((ox + bx, oy + by, 3, 3, 'r'))
            r.append((ox + bx, oy + by, 1, 1, 'w'))
        fr.append((r, .11))
    e.append(frames_svg(fr))
    e.append(f'<rect x="{ox + 58}" y="{oy + 3}" width="2" height="2" fill="{C("r")}"><animate attributeName="opacity" values="1;0" dur="1s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    # seats + popcorn
    b.append(px(mv([(39, 12, 7, 6, 'R'), (39, 12, 7, 2, 'r'), (48, 12, 7, 6, 'R'), (48, 12, 7, 2, 'r'),
                    (28, 14, 4, 4, 'w'), (29, 14, 1, 4, 'r'), (31, 14, 1, 4, 'r'), (28, 13, 4, 1, 'y'), (29, 12, 2, 1, 'y')], ox, oy)))
    return "".join(b), "".join(e)


def room_kodai(ox, oy, dark):
    b, e = [], []
    p = Px()
    p.add(ox, oy, 66, 18, '#d6eadf')
    for x in range(5, 66, 6):
        p.add(ox + x, oy, 1, 18, '#c6dfd2')
    for y in (5, 11):
        p.add(ox, oy + y, 66, 1, '#c6dfd2')
    b.append(p.svg())
    # tiny RAM stick on the wall + cartridge shelf
    b.append(px(mv([(2, 2, 13, 4, 'E'), (3, 3, 2, 2, 'k'), (6, 3, 2, 2, 'k'), (9, 3, 2, 2, 'k'), (12, 3, 2, 2, 'k'),
                    (2, 6, 13, 1, 'y'), (46, 5, 17, 1, 'B'), (47, 2, 4, 3, 's'), (52, 2, 4, 3, 'p'), (57, 2, 4, 3, 'e'),
                    (48, 3, 2, 1, 'w'), (53, 3, 2, 1, 'w'), (58, 3, 2, 1, 'w')], ox, oy)))
    # robot (behind sand)
    b.append(px(mv([(26, 2, 9, 6, 'k'), (27, 3, 7, 4, 'G'), (28, 4, 5, 2, 'D'), (30, 0, 1, 2, 'g'), (27, 8, 7, 5, 'l'),
                    (27, 8, 7, 1, 'L'), (33, 9, 3, 1, 'G')], ox, oy)))
    b.append(f'<rect x="{ox + 25}" y="{oy + 8}" width="2" height="3" fill="{C("s")}">'
             + loop("fill", [(0, C('s')), (1.6, C('p')), (3.2, C('e')), (4.8, C('y'))], 6.4, calc="discrete") + '</rect>')
    b.append(f'<rect x="{ox + 30}" y="{oy}" width="1" height="1" fill="{C("r")}"><animate attributeName="fill" values="{C("r")};{C("y")}" dur="1.2s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    e.append(frames_svg([([(ox + 28, oy + 4, 2, 1, 't'), (ox + 31, oy + 4, 2, 1, 't')], 1.3),
                         ([(ox + 29, oy + 4, 2, 1, 't'), (ox + 32, oy + 4, 1, 1, 't')], .7),
                         ([(ox + 28, oy + 5, 2, 1, 't'), (ox + 31, oy + 5, 2, 1, 't')], .12),
                         ([(ox + 28, oy + 4, 1, 1, 't'), (ox + 31, oy + 4, 1, 1, 't')], .6)]))
    # sandbox
    sand = Px()
    sand.add(ox + 10, oy + 12, 38, 6, 'b')
    sand.add(ox + 11, oy + 12, 36, 5, '#e9c46a')
    rng = random.Random(3)
    for _ in range(14):
        sand.add(ox + 12 + rng.randint(0, 33), oy + 13 + rng.randint(0, 3), 1, 1, 'Y')
    sand.add(ox + 10, oy + 12, 1, 6, 'o')
    sand.add(ox + 47, oy + 12, 1, 6, 'o')
    b.append(sand.svg())
    # bucket, spade, castle
    b.append(px(mv([(13, 9, 5, 4, 's'), (13, 9, 5, 1, 'S'), (14, 7, 1, 2, 'g'), (16, 7, 1, 2, 'g'), (15, 6, 1, 1, 'g'),
                    (20, 5, 1, 6, 'B'), (19, 11, 3, 2, 'g'),
                    (39, 9, 3, 4, 'Y'), (45, 9, 2, 4, 'Y'), (42, 10, 3, 3, 'Y'), (39, 8, 1, 1, 'Y'), (41, 8, 1, 1, 'Y'),
                    (45, 8, 1, 1, 'Y'), (43, 5, 1, 5, 'k')], ox, oy)))
    b.append(frames_svg([([(ox + 44, oy + 5, 2, 1, 'r'), (ox + 44, oy + 6, 1, 1, 'r')], .35),
                         ([(ox + 44, oy + 5, 1, 1, 'r'), (ox + 45, oy + 6, 1, 1, 'r'), (ox + 44, oy + 6, 1, 1, 'r')], .35)]))
    # laptop
    b.append(px(mv([(35, 11, 8, 1, 'g'), (37, 6, 6, 5, 'k')], ox, oy)))
    code = []
    rng = random.Random(8)
    for k in range(4):
        rs = [(ox + 38, oy + 7, 4, 3, '#16302e')]
        for j in range(3):
            w = rng.randint(1, 4)
            rs.append((ox + 38 + rng.randint(0, 4 - w), oy + 7 + j, w, 1, rng.choice('tey')))
        code.append((rs, .3))
    e.append(frames_svg(code))
    b.append(frames_svg([([(ox + 34, oy + 9, 2, 1, 'G')], .18), ([(ox + 34, oy + 10, 2, 1, 'G')], .18)]))
    if dark:
        e.append(glow(ox + 40, oy + 8, 4, 't', .1))
    return "".join(b), "".join(e)


def room_norva(ox, oy, dark):
    b, e = [], []
    p = Px()
    p.add(ox, oy, 66, 18, '#cfe1fb')
    for x in range(0, 66, 8):
        p.add(ox + x, oy + 13, 4, 1, '#bdd4f5')
    b.append(p.svg())
    # desk + monitor
    b.append(px(mv([(1, 10, 20, 1, 'o'), (1, 11, 20, 1, 'b'), (2, 12, 1, 6, 'b'), (19, 12, 1, 6, 'b'), (9, 9, 2, 1, 'g'),
                    (4, 1, 12, 8, 'k')], ox, oy)))
    e.append(px(mv([(5, 2, 10, 6, '#fffaf0'), (5, 2, 10, 1, 's'), (5, 2, 1, 1, 'r'), (6, 2, 1, 1, 'y')], ox, oy)))
    rng = random.Random(2)
    fr = []
    lines = [(rng.randint(0, 3), rng.randint(3, 7), rng.choice('GlpG')) for _ in range(9)]
    for k in range(5):
        rs = []
        for j in range(4):
            a, w, c = lines[(j + k) % len(lines)]
            rs.append((ox + 6 + a, oy + 4 + j, min(w, 8 - a), 1, c))
        fr.append((rs, .55))
    e.append(frames_svg(fr))
    # chair + surfer (facing left)
    b.append(px(mv([(21, 12, 6, 1, 'g'), (26, 6, 1, 7, 'g'), (23, 13, 1, 5, 'g')], ox, oy)))
    b.append(px(mv([(20, 1, 4, 1, 'H'), (21, 2, 5, 1, 'H'), (24, 3, 2, 3, 'H'), (21, 3, 3, 3, 'F'), (21, 4, 1, 1, 'k'),
                    (21, 6, 4, 6, 'e'), (17, 11, 5, 1, 'S'), (17, 12, 1, 5, 'S'), (16, 17, 2, 1, 'k')], ox, oy)))
    b.append(frames_svg([([(ox + 19, oy + 9, 2, 1, 'F')], .2), ([(ox + 19, oy + 8, 2, 1, 'F')], .2)]))
    # one jar per site
    b.append(px(mv([(29, 10, 26, 1, 'B'), (29, 11, 26, 1, '#a9c3ea')], ox, oy)))
    glass = '#eef6ff' if not dark else '#c9dcf7'
    for i, col in enumerate('pyte'):
        jx = 30 + i * 6
        b.append(px(mv([(jx, 4, 5, 6, 'G'), (jx + 1, 5, 3, 5, glass), (jx, 3, 5, 1, 'g'), (jx + 1, 6, 3, 3, col),
                        (jx + 2, 6, 1, 1, 'w')], ox, oy)))
    e.append(frames_svg([([(ox + 31 + i * 6, oy + 5, 1, 2, 'w')], .25) for i in range(4)] + [([], 1.8)]))
    # tracker barrier + bugs bouncing off
    e.append('<g><animate attributeName="opacity" values=".55;1;.55" dur="1.6s" repeatCount="indefinite"/>'
             + px([(ox + 58, oy + y, 1, 1, 's') for y in range(1, 18, 2)]) + '</g>')
    for i, (y0, beg) in enumerate([(4, 0), (9, 1.2), (14, 2.4)]):
        T = 3.6
        path = [(66, y0), (65, y0), (64, y0 - 1), (63, y0), (62, y0), (61, y0 - 1), (60, y0), (59, y0)]
        steps = len(path)
        fall = [(60, y0 + 1), (61, min(y0 + 3, 16)), (61, min(y0 + 6, 16)), (62, 16)]
        seq = path + fall
        dt = .14
        vals = ";".join(f"{ox + x} {oy + y}" for x, y in seq) + f";{ox + 66} {oy + y0}"
        kts = ";".join(f(j * dt / T, 4) for j in range(len(seq))) + f";{f(len(seq) * dt / T, 4)}"
        bug = '<g>' + frames_svg([([(0, 0, 2, 1, 'r'), (0, 1, 2, 1, 'R'), (0, -1, 1, 1, 'w')], .1),
                                  ([(0, 0, 2, 1, 'r'), (0, 1, 2, 1, 'R'), (1, -1, 1, 1, 'w')], .1)]) + '</g>'
        e.append(f'<g opacity="0"><animate attributeName="opacity" values="1;0" keyTimes="0;{f((len(seq)) * dt / T, 4)}" dur="{T}s" '
                 f'begin="-{f(beg)}s" calcMode="discrete" repeatCount="indefinite"/>'
                 f'<g><animateTransform attributeName="transform" type="translate" values="{vals}" keyTimes="{kts}" '
                 f'dur="{T}s" begin="-{f(beg)}s" calcMode="discrete" repeatCount="indefinite"/>{bug}</g></g>')
        hit = steps * dt
        spark = px([(ox + 57, oy + y0 - 1, 1, 3, 'y'), (ox + 56, oy + y0, 3, 1, 'y'), (ox + 57, oy + y0, 1, 1, 'w')])
        e.append(f'<g opacity="0"><animate attributeName="opacity" values="0;1;0" keyTimes="0;{f((hit - dt) / T, 4)};{f((hit + .1) / T, 4)}" '
                 f'dur="{T}s" begin="-{f(beg)}s" calcMode="discrete" repeatCount="indefinite"/>{spark}</g>')
    return "".join(b), "".join(e)


def room_plasma(ox, oy, dark):
    b, e = [], []
    b.append(px([(ox, oy, 66, 18, '#f7dbe6'), (ox, oy + 10, 66, 1, '#efc3d4'), (ox, oy + 11, 66, 7, '#f2cddb')]))
    # clock
    cd = disk(ox + 17.5, oy + 5.5, 4.6)
    b.append(px(runs(cd, 'k') + runs(cd - edge(cd), 'c') + [(ox + 17, oy + 1, 1, 1, 'g'), (ox + 17, oy + 9, 1, 1, 'g'),
                                                          (ox + 13, oy + 5, 1, 1, 'g'), (ox + 21, oy + 5, 1, 1, 'g')]))
    fr = []
    for i in range(8):
        a = i * math.pi / 4
        pts = {(ox + 17 + round(math.sin(a) * s), oy + 5 - round(math.cos(a) * s)) for s in range(4)}
        fr.append((runs(pts, 'R'), .5))
    b.append(frames_svg(fr))
    b.append(px([(ox + 17, oy + 5, 1, 1, 'k')]))
    # conveyor
    b.append(px(mv([(2, 12, 44, 1, 'k'), (2, 13, 44, 2, 'D'), (4, 15, 1, 3, 'g'), (24, 15, 1, 3, 'g'), (42, 15, 1, 3, 'g')], ox, oy)))
    b.append(frames_svg([([(ox + x, oy + 13, 1, 1, 'g') for x in range(3, 46, 4)], .15),
                         ([(ox + x, oy + 13, 1, 1, 'g') for x in range(5, 46, 4)], .15)]))
    # tasks ride the belt into the kernel
    T = 4.4
    xs = list(range(2, 48, 2))
    for i, col in enumerate('yset'):
        vals = ";".join(f"{ox + x} {oy + 8}" for x in xs)
        task = px([(0, 0, 4, 4, col), (0, 3, 4, 1, 'k'), (1, 1, 2, 1, 'w')])
        if i == 2:
            task += px([(3, -2, 1, 2, 'k'), (4, -2, 2, 1, 'r')])   # the urgent one carries a flag
        b.append(f'<g transform="translate({ox + 2} {oy + 8})"><animateTransform attributeName="transform" type="translate" '
                 f'values="{vals}" dur="{T}s" begin="-{f(i * T / 4)}s" calcMode="discrete" repeatCount="indefinite"/>{task}</g>')
    # kernel machine with a plasma ball
    b.append(px(mv([(44, 8, 21, 10, 'k'), (45, 9, 19, 8, 'L'), (44, 9, 2, 4, 'k'), (47, 14, 16, 1, 'D'), (47, 16, 16, 1, 'D'),
                    (51, 6, 7, 2, 'k')], ox, oy)))
    leds = []
    for k in range(4):
        leds.append(([(ox + 49 + j * 3, oy + 11, 2, 1, 'e' if j == k else 'E') for j in range(4)], .25))
    e.append(frames_svg(leds))
    D = disk(ox + 54.5, oy + 3, 3.3)
    O = edge(D)
    b.append(px(runs(O, 'k')))
    e.append(px(runs(D - O, '#4b3d78') + [(ox + 53, oy + 1, 1, 1, '#c9c3dc')]))
    inner = D - O
    fr = []
    for seed in range(4):
        rng = random.Random(seed)
        pix = set()
        for _ in range(3):
            x, y = ox + 54, oy + 3
            ang = rng.uniform(0, 6.28)
            for _ in range(4):
                x += round(math.cos(ang) + rng.uniform(-.5, .5))
                y += round(math.sin(ang) + rng.uniform(-.5, .5))
                if (x, y) not in inner:
                    break
                pix.add((x, y))
        fr.append((runs(pix, 'p') + [(ox + 54, oy + 3, 1, 1, 'w')], .1))
    e.append(frames_svg(fr))
    if dark:
        e.append(glow(ox + 54.5, oy + 3, 6, 'p', .08))
    return "".join(b), "".join(e)


def room_manuscript(ox, oy, dark):
    b, e = [], []
    b.append(px([(ox, oy, 66, 18, '#efe2c4')] + [(ox + x, oy, 1, 18, '#e6d6b4') for x in range(4, 66, 9)]))
    # bookshelf
    sh = [(1, 1, 14, 17, 'B'), (2, 2, 12, 15, '#4a2c1c'), (2, 6, 12, 1, 'b'), (2, 11, 12, 1, 'b'), (2, 16, 12, 1, 'b')]
    rng = random.Random(11)
    for top in (2, 7, 12):
        x = 2
        while x < 14:
            w = rng.choice([1, 1, 2])
            if x + w > 14:
                break
            h = rng.choice([3, 4, 4])
            sh.append((x, top + 4 - h, w, h, rng.choice('rytslpec')))
            x += w
    b.append(px(mv(sh, ox, oy)))
    # instruction-format poster: opcode | rd | funct | rs | imm
    segs = [(7, 'r'), (4, 'y'), (3, 't'), (6, 's'), (6, 'l')]
    pr = [(18, 1, 28, 6, 'k')]
    x = 19
    for w, c in segs:
        pr.append((x, 2, w, 3, c))
        pr.append((x, 5, w - 1, 1, 'c'))
        x += w
    b.append(px(mv(pr, ox, oy)))
    e.append(frames_svg([([(ox + 19 + j, oy + 2, 1, 1, 'w')], .07) for j in range(26)] + [([], 1.6)]))
    # desk, typewriter, typist
    b.append(px(mv([(18, 11, 22, 1, 'o'), (18, 12, 22, 1, 'b'), (19, 13, 1, 5, 'b'), (38, 13, 1, 5, 'b'),
                    (22, 8, 12, 3, 'D'), (23, 9, 10, 1, 'G'), (24, 10, 8, 1, 'g')], ox, oy)))
    fr = []
    for h in range(1, 6):
        rs = [(ox + 25, oy + 8 - h, 6, h, 'w')]
        for j in range(h - 1):
            rs.append((ox + 26, oy + 8 - h + j + 1 - 1 + 1, 2 + (j * 3) % 4, 1, 'L' if j % 2 else 'k'))
        fr.append((rs, .45 if h < 5 else 1.2))
    b.append(frames_svg(fr))
    b.append(frames_svg([([(ox + 21 - d, oy + 7, 14, 1, 'g')], .45) for d in range(4)] + [([(ox + 21, oy + 7, 14, 1, 'g')], 1.2)]))
    b.append(px(mv([(40, 12, 4, 1, 'g'), (41, 13, 1, 5, 'g')], ox, oy)))
    b.append(px(mv([(38, 1, 4, 1, 'H'), (38, 2, 5, 1, 'H'), (41, 3, 2, 3, 'H'), (38, 3, 3, 3, 'F'), (38, 4, 1, 1, 'k'),
                    (38, 6, 4, 6, 'l'), (35, 11, 5, 1, 'S'), (35, 12, 1, 5, 'S'), (34, 17, 2, 1, 'k')], ox, oy)))
    b.append(frames_svg([([(ox + 35, oy + 8, 3, 1, 'F')], .15), ([(ox + 35, oy + 9, 3, 1, 'F')], .15)]))
    # finished pages flutter onto the stack
    b.append(px(mv([(50, 13, 9, 5, 'w'), (50, 14, 9, 1, 'G'), (50, 16, 9, 1, 'G'), (53, 12, 3, 1, 'k')], ox, oy)))
    path = [(33, 5), (36, 4), (39, 5), (42, 7), (45, 9), (48, 11), (51, 12)]
    b.append(frames_svg([([], 1.9)] + [([(ox + x, oy + y, 3, 1, 'w'), (ox + x, oy + y + 1, 3, 1, 'G')], .14) for x, y in path]))
    return "".join(b), "".join(e)


def room_nucleus(ox, oy, dark):
    b, e = [], []
    p = Px()
    p.add(ox, oy, 66, 18, '#b5afc4')
    for y in range(4, 18, 4):
        p.add(ox, oy + y, 66, 1, '#a59fb6')
    for j, y in enumerate(range(0, 18, 4)):
        for x in range(2 + (j % 2) * 4, 66, 8):
            p.add(ox + x, oy + y, 1, 4, '#a59fb6')
    b.append(p.svg())
    # pipe with a slow drip
    b.append(px(mv([(0, 1, 66, 2, 'g'), (0, 1, 66, 1, 'G'), (20, 0, 2, 4, 'k'), (46, 0, 2, 4, 'k')], ox, oy)))
    b.append(f'<rect x="{ox + 12}" y="{oy + 3}" width="1" height="1" fill="{C("s")}" opacity="0">'
             f'<animate attributeName="y" values="{";".join(str(oy + 3 + i * 2) for i in range(8))}" dur="3.4s" calcMode="discrete" repeatCount="indefinite"/>'
             f'<animate attributeName="opacity" values="0;1;1;1;1;1;1;0" dur="3.4s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    # traces
    tr = [(2, 7, 23, 1, 'Y'), (2, 12, 23, 1, 'Y'), (41, 7, 6, 1, 'Y'), (41, 12, 6, 1, 'Y'), (2, 7, 1, 6, 'Y')]
    b.append(px(mv(tr, ox, oy)))
    for i, (yy, rev, beg) in enumerate([(7, False, 0), (12, False, .9), (7, True, .4), (12, True, 1.3)]):
        xs = list(range(3, 24, 2)) if not rev else list(range(46, 40, -1))
        dur = 1.8
        e.append(f'<rect x="{ox + xs[0]}" y="{oy + yy}" width="2" height="1" fill="#fffaf0">'
                 f'<animate attributeName="x" values="{";".join(str(ox + x) for x in xs)}" dur="{dur}s" begin="-{beg}s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    # the chip
    ch = [(23, 16, 20, 2, 'g'), (24, 15, 18, 1, 'G')]
    for k in range(7):
        ch += [(27 + 2 * k, 4, 1, 1, 'G'), (27 + 2 * k, 15, 1, 1, 'G')]
    for k in range(4):
        ch += [(24, 7 + 2 * k, 1, 1, 'G'), (41, 7 + 2 * k, 1, 1, 'G')]
    ch += [(25, 5, 16, 10, 'k'), (26, 6, 14, 8, 'D'), (28, 8, 10, 4, 'L'), (26, 6, 1, 1, 'g')]
    b.append(px(mv(ch, ox, oy)))
    e.append(f'<rect x="{ox + 31}" y="{oy + 9}" width="4" height="2" fill="{C("y")}"><animate attributeName="fill" '
             f'values="{C("y")};#fffaf0;{C("y")};{C("Y")}" dur="1s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    # engineer with a probe
    b.append(px(person(ox + 8, oy + 7, shirt='w', facing=1) + mv([(14, 13, 6, 1, 'k'), (20, 12, 1, 1, 'r')], ox, oy)))
    e.append(f'<rect x="{ox + 20}" y="{oy + 12}" width="1" height="1" fill="{C("y")}"><animate attributeName="opacity" values="1;0;1;1" dur=".8s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    # oscilloscope
    b.append(px(mv([(45, 14, 20, 1, 'b'), (46, 15, 1, 3, 'b'), (63, 15, 1, 3, 'b'), (47, 6, 16, 8, 'G'), (48, 7, 10, 6, 'k'),
                    (59, 8, 2, 2, 'r'), (59, 11, 2, 2, 'y')], ox, oy)))
    waves = []
    for ph in range(4):
        rs = []
        for x in range(10):
            hi = ((x + ph) // 3) % 2 == 0
            rs.append((ox + 48 + x, oy + (8 if hi else 11), 1, 1, 'e'))
            if (x + ph) % 3 == 0:
                rs.append((ox + 48 + x, oy + 8, 1, 4, 'e'))
        waves.append((rs, .16))
    e.append(frames_svg(waves))
    # bulb
    b.append(px(mv([(33, 3, 1, 2, 'k')], ox, oy)))
    e.append(px(mv([(32, 5, 3, 2, 'y'), (33, 5, 1, 1, 'w')], ox, oy)))
    if dark:
        e.append(glow(ox + 33.5, oy + 7, 7, 'y', .06))
    return "".join(b), "".join(e)


TOPWALL = {'nucleus': '#b5afc4', 'manuscript': '#efe2c4', 'plasma': '#f7dbe6', 'norva': '#cfe1fb',
           'kodai': '#d6eadf', 'vectra': '#4a4068', 'personal': '#f1d7ae'}
ROOMS = {'lastfast': room_lastfast, 'personal': room_personal, 'vectra': room_vectra, 'kodai': room_kodai,
         'norva': room_norva, 'plasma': room_plasma, 'manuscript': room_manuscript, 'nucleus': room_nucleus}


# ================================================================ SCENE ==
def scene(dark):
    s = []
    a = s.append
    # --- sky
    sky = TH['sky']
    bands = [(0, 42), (42, 84), (84, 126), (126, 168)]
    sp = Px()
    for i, (y0, y1) in enumerate(bands):
        sp.add(0, y0, ART_W, y1 - y0, sky[i])
    for i in range(1, 4):
        y0 = bands[i][0]
        for x in range(0, ART_W, 2):
            sp.add(x, y0, 1, 1, sky[i - 1])
        for x in range(1, ART_W, 4):
            sp.add(x, y0 + 1, 1, 1, sky[i - 1])
    a(sp.svg())
    rng = random.Random(21)
    if dark:
        D = disk(7, 7, 4.2)
        a(px(runs(D - disk(9, 5.5, 3.6), '#f4f0ff') + [(4, 8, 1, 1, 'G'), (5, 10, 1, 1, 'G')]))
        cand = [(x, y) for y in range(1, 165) for x in range(0, ART_W) if (y < 15 or x < 13 or x > 99)]
        for _ in range(34):
            x, y = rng.choice(cand)
            tw = rng.uniform(1.4, 3.2)
            a(f'<rect x="{x}" y="{y}" width="1" height="1" fill="#fffaf0"><animate attributeName="opacity" values="1;.2;1" '
              f'dur="{f(tw)}s" begin="-{f(rng.uniform(0, tw))}s" repeatCount="indefinite"/></rect>')
        # shooting star
        a('<g opacity="0"><animate attributeName="opacity" values="0;1;1;0;0" keyTimes="0;.02;.07;.08;1" dur="11s" begin="3s" repeatCount="indefinite"/>'
          '<animateTransform attributeName="transform" type="translate" values="0 0;30 10;30 10" keyTimes="0;.08;1" dur="11s" begin="3s" repeatCount="indefinite"/>'
          + px([(20, 2, 3, 1, '#fffaf0'), (17, 1, 3, 1, 'G'), (14, 0, 3, 1, 'g')]) + '</g>')
    else:
        D = disk(7, 7, 4.2)
        a(px(runs(D, 'y') + [(5, 5, 2, 1, 'w'), (5, 6, 1, 1, 'w')]))
        a(frames_svg([([(7, 0, 1, 2, 'y'), (7, 12, 1, 2, 'y'), (0, 7, 2, 1, 'y'), (12, 7, 2, 1, 'y')], .7),
                      ([(2, 2, 1, 1, 'y'), (12, 2, 1, 1, 'y'), (2, 12, 1, 1, 'y'), (12, 12, 1, 1, 'y')], .7)]))
        # birds
        for (by, dur, beg) in [(11, 19, 0), (52, 26, 9), (96, 23, 4)]:
            a(f'<g><animateTransform attributeName="transform" type="translate" values="-8 {by};118 {by - 4}" dur="{dur}s" begin="-{beg}s" repeatCount="indefinite"/>'
              + frames_svg([([(0, 0, 1, 1, 'k'), (1, 1, 1, 1, 'k'), (2, 0, 1, 1, 'k')], .2),
                            ([(0, 1, 1, 1, 'k'), (1, 1, 1, 1, 'k'), (2, 1, 1, 1, 'k')], .2)]) + '</g>')
    # clouds (pass behind the tower)
    for (cy, dur, beg, shape) in [(3, 40, 6, [(2, 0, 4, 1), (1, 1, 8, 1), (0, 2, 11, 2)]),
                                  (40, 55, 30, [(3, 0, 3, 1), (1, 1, 7, 1), (0, 2, 9, 1), (2, 3, 6, 1)]),
                                  (118, 48, 12, [(2, 0, 5, 1), (0, 1, 10, 2)])]:
        d = "".join(f"M{x} {cy + y}h{w}v{h}h-{w}z" for x, y, w, h in shape)
        a(f'<g opacity="{".95" if not dark else ".7"}"><animateTransform attributeName="transform" type="translate" values="-14 0;{ART_W + 2} 0" dur="{dur}s" begin="-{beg}s" repeatCount="indefinite"/>'
          f'<path d="{d}" fill="{TH["cloud"]}"/></g>')
    # --- ground, soil, bedrock
    g = Px()
    soil, soil2 = TH['soil']
    g.add(0, 168, ART_W, 20, soil)
    g.add(0, 188, ART_W, 12, TH['rock'][0])
    for _ in range(26):
        g.add(rng.randint(0, ART_W - 3), rng.randint(171, 197), rng.choice([1, 2]), 1, soil2 if rng.random() < .6 else TH['rock'][1])
    gr, gr2 = TH['grass']
    g.add(0, 168, 14, 2, gr)
    g.add(98, 168, 14, 2, gr)
    g.add(0, 170, 14, 1, gr2)
    g.add(98, 170, 14, 1, gr2)
    for x in list(range(0, 14, 3)) + list(range(99, 112, 3)):
        g.add(x, 167, 1, 1, gr)
    a(g.svg())
    # roots, worm, fossil, buried chest
    a(px([(6, 170, 1, 4, 'B'), (5, 173, 1, 2, 'B'), (7, 174, 1, 3, 'B'), (101, 181, 6, 1, 'c'), (100, 180, 2, 1, 'c'),
          (100, 182, 2, 1, 'c'), (106, 180, 2, 1, 'c'), (106, 182, 2, 1, 'c'),
          (3, 191, 8, 5, 'b'), (3, 191, 8, 1, 'Y'), (3, 193, 8, 1, 'B'), (6, 193, 2, 2, 'y')]))
    a('<g><animateTransform attributeName="transform" type="translate" values="1 179;2 179;3 179;4 179;5 179;6 179;5 179;4 179;3 179;2 179" '
      'dur="5s" calcMode="discrete" repeatCount="indefinite"/>'
      + frames_svg([([(0, 1, 4, 1, 'p'), (3, 0, 1, 1, 'p')], .25), ([(0, 0, 1, 1, 'p'), (1, 1, 2, 1, 'p'), (3, 0, 1, 1, 'p')], .25)]) + '</g>')
    a(frames_svg([([], 2.6), ([(9, 190, 1, 1, '#fffaf0')], .12), ([(8, 189, 3, 3, 'y'), (9, 190, 1, 1, '#fffaf0')], .16), ([(9, 190, 1, 1, '#fffaf0')], .12)]))
    # tree + lamppost
    a(px([(6, 156, 2, 12, 'B'), (5, 167, 4, 1, 'B')]))
    lf, lf2 = TH['leaf']
    can = disk(6.5, 151, 5.6)
    a(frames_svg([(runs(can, lf) + runs({p for p in can if p[1] > 152}, lf2) + [(4, 150, 1, 1, 'r'), (8, 153, 1, 1, 'r')], 1.3),
                  (mv(runs(can, lf) + runs({p for p in can if p[1] > 152}, lf2) + [(4, 150, 1, 1, 'r'), (8, 153, 1, 1, 'r')], 1, 0), 1.3)]))
    a(px([(105, 150, 1, 18, 'k'), (103, 148, 5, 1, 'k'), (103, 149, 1, 1, 'k'), (104, 167, 3, 1, 'k')]))
    if dark:
        a(glow(103.5, 151, 5.5, '#ffd98a', .09))
        a('<g opacity=".22">' + px([(100, 167, 8, 1, '#ffd98a'), (101, 166, 6, 1, '#ffd98a')]) + '</g>' + px([(102, 150, 3, 1, 'y')]))
        for i in range(5):
            fx, fy = rng.choice([(rng.randint(1, 12), rng.randint(152, 166)), (rng.randint(99, 111), rng.randint(140, 166))])
            dur = rng.uniform(2.4, 4)
            a(f'<rect x="{fx}" y="{fy}" width="1" height="1" fill="#e9ff8a"><animate attributeName="opacity" values="0;1;0" dur="{f(dur)}s" begin="-{f(rng.uniform(0, dur))}s" repeatCount="indefinite"/>'
              f'<animate attributeName="y" values="{fy};{fy - 2};{fy}" dur="{f(dur * 1.7)}s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    else:
        a(px([(102, 150, 3, 1, 'G')]))

    # --- tower shell
    t = Px()
    brick, mort = ('o', 'b') if not dark else ('#a0643c', '#6e4127')
    for wx in (14, 96):
        for y in range(24, 168):
            t.add(wx, y, 2, 1, brick if (y // 2) % 2 == 0 else mort)
        t.add(wx, 168, 2, 20, 'g')
    t.add(82, 24, 2, 164, 'G' if not dark else 'g')
    t.add(14, 188, 84, 1, 'k')
    a(t.svg())
    # roof
    r = Px()
    for row in range(8):
        y = 16 + row
        x0, x1 = 20 - row, 93 + row
        r.add(x0, y, x1 - x0, 1, 'R')
        for x in range(x0 + (row % 2) * 2, x1, 4):
            r.add(x, y, 2, 1, 'r')
    r.add(12, 23, 89, 1, 'k')
    a(r.svg())
    # chimney + smoke
    a(px([(26, 8, 6, 9, 'R'), (26, 11, 6, 1, 'B'), (26, 14, 6, 1, 'B'), (25, 7, 8, 1, 'k')]))
    for i in range(3):
        a(f'<g opacity="0"><animateTransform attributeName="transform" type="translate" values="28 4;27 1;25 -2;24 -5" dur="3s" begin="{f(i)}s" calcMode="discrete" repeatCount="indefinite"/>'
          f'<animate attributeName="opacity" values="0;.9;.6;0" dur="3s" begin="{f(i)}s" repeatCount="indefinite"/>'
          + px([(0, 0, 3, 2, '#fffaf0' if not dark else 'g'), (1, -1, 1, 1, '#fffaf0' if not dark else 'g')]) + '</g>')
    # antenna
    a(px([(66, 6, 1, 11, 'k'), (63, 8, 7, 1, 'k'), (64, 11, 5, 1, 'k')]))
    a(f'<rect x="66" y="5" width="1" height="1" fill="{C("r")}"><animate attributeName="opacity" values="1;0" dur="1.1s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    # penthouse: floor dial + pulley
    a(px([(83, 7, 15, 17, 'k'), (84, 8, 13, 15, 'b'), (85, 9, 11, 7, 'k'), (86, 10, 9, 5, '#1e1a33')]))
    # dial glyphs: arrow while travelling, floor label while parked
    for k, fi in enumerate(STOPS):
        a(hold_on(k, px(mini_glyph(FLOORS[fi]['lvl'], 89, 10, 'y'))))
        s0 = k * SLOT
        g_ = '^' if k == 0 else 'v'
        a(blink(PT, [(0, 0), (s0, 0), (s0 + .01, 1), (s0 + mvt(k), 1), (s0 + mvt(k) + .01, 0)], px(mini_glyph(g_, 88, 10, 'r'))))
    pd = disk(90.5, 19.5, 2.6)
    a(px(runs(pd, 'g') + [(90, 19, 1, 1, 'k')]))
    spin = frames_svg([([(89, 18, 1, 1, 'k'), (91, 20, 1, 1, 'k')], .08), ([(91, 18, 1, 1, 'k'), (89, 20, 1, 1, 'k')], .08)])
    a(blink(PT, travel_pts(), spin, init=1))

    # --- rooms
    emissive = []
    for fl in FLOORS:
        h = fl['bot'] - fl['top'] - 2
        if fl['key'] == 'lastfast':
            base, em = room_lastfast(RX0, fl['top'], dark, h)
        else:
            extra = h - 18
            if extra > 0:
                a(px([(RX0, fl['top'], 66, extra, TOPWALL.get(fl['key'], '#b5afc4'))]))
            base, em = ROOMS[fl['key']](RX0, fl['top'] + extra, dark)
            if extra > 0 and fl['key'] == 'nucleus':
                base += px([(RX0 + 33, fl['top'], 1, extra + 3, 'k')])   # longer bulb cord
        a(base)
        emissive.append(em)
    # sloped ceiling under the roof, whatever room lives in the attic
    sl_ = Px()
    top0 = FLOORS[0]['top']
    for y in range(0, 7):
        sl_.add(RX0, top0 + y, 7 - y, 1, '#5c3a2a')
        sl_.add(RX1 - (7 - y), top0 + y, 7 - y, 1, '#5c3a2a')
        sl_.add(RX0 + 7 - y - 1, top0 + y, 1, 1, 'B')
        sl_.add(RX1 - (7 - y), top0 + y, 1, 1, 'B')
    a(sl_.svg())
    # slabs
    sl = Px()
    for fl in FLOORS:
        bt = fl['bot']
        if bt == 188:
            sl.add(RX0, bt - 2, 66, 2, 'g')
        else:
            sl.add(RX0, bt - 2, 66, 1, 'o' if not dark else 'b')
            sl.add(RX0, bt - 1, 66, 1, 'b' if not dark else 'B')
    a(sl.svg())

    # --- elevator shaft & cabin
    a(px([(SH0, 24, 12, 164, '#2e2848' if not dark else '#1a1530'), (SH0, 24, 1, 164, 'g'), (SH1 - 1, 24, 1, 164, 'g')]
         + [(SH0, fl['bot'] - 2, 12, 1, 'g') for fl in FLOORS]))
    for fl in FLOORS:
        a(px([(SH0 + 1, fl['bot'] - 17, 1, 15, '#3b3355' if not dark else '#262040')]))

    def cab_y(fi):
        return FLOORS[fi]['bot'] - 2 - 15
    for cx in (88, 91):
        a(f'<rect x="{cx}" y="24" width="1" height="{cab_y(STOPS[-1]) - 24}" fill="{C("k")}">{sched_attr("height", lambda fi: cab_y(fi) - 24)}</rect>')
    cab = [(0, 0, 10, 15, 'k'), (1, 2, 8, 12, '#ffe7a3'), (0, 0, 10, 2, 'r'), (4, 0, 2, 1, 'y'), (1, 13, 8, 1, 'B')]
    rider = person(3, 2, shirt='t', facing=-1)
    closed = [(x, 2, 1, 11, 'g') for x in (2, 4, 6, 8)] + [(1, 7, 8, 1, 'g')]
    opened = [(7, 2, 1, 11, 'g'), (8, 2, 1, 11, 'g'), (7, 7, 2, 1, 'g')]
    open_pts = [(0, 0)]
    for k in range(len(STOPS)):
        s0 = k * SLOT + mvt(k) + .25
        e0 = (k + 1) * SLOT - .35
        open_pts += [(s0, 0), (s0 + .01, 1), (e0, 1), (e0 + .01, 0)]
    close_pts = [(t_, 1 - v) for t_, v in open_pts]
    wave = frames_svg([(mv([(2, 6, 1, 1, 'F')], 0, 0), .3), (mv([(2, 4, 1, 2, 'F')], 0, 0), .3)])
    a(f'<g transform="translate({SH0 + 1} {cab_y(STOPS[-1])})">{sched_tr(lambda fi: (SH0 + 1, cab_y(fi)))}'
      + px(cab) + px(rider)
      + blink(PT, open_pts, wave)
      + blink(PT, close_pts, px(closed), init=1) + blink(PT, open_pts, px(opened)) + '</g>')

    # --- night
    if dark:
        a(f'<rect x="{RX0}" y="24" width="{SH1 - RX0}" height="164" fill="#0b0820" opacity=".38"/>')
    a("".join(emissive))
    if dark:
        a('<g>' + sched_tr(lambda fi: (0, cab_y(fi) - cab_y(STOPS[-1]))) + glow(SH0 + 6, cab_y(STOPS[-1]) + 8, 6, 'y', .07) + '</g>')

    # --- selection marquee on the active layer
    def mq_y(fi):
        return FLOORS[fi]['top'] + .25

    def mq_h(fi):
        return FLOORS[fi]['bot'] - FLOORS[fi]['top'] - 2.5
    fi0 = STOPS[-1]
    a(f'<rect x="{RX0 + .25}" y="{mq_y(fi0)}" width="{66 - .5}" height="{mq_h(fi0)}" fill="none" stroke="#2b2540" stroke-width=".5">'
      f'{sched_attr("y", mq_y)}{sched_attr("height", mq_h)}</rect>')
    a(f'<rect x="{RX0 + .25}" y="{mq_y(fi0)}" width="{66 - .5}" height="{mq_h(fi0)}" fill="none" stroke="#fffaf0" stroke-width=".5" stroke-dasharray="1 1">'
      f'{sched_attr("y", mq_y)}{sched_attr("height", mq_h)}<animate attributeName="stroke-dashoffset" values="0;2" dur=".5s" repeatCount="indefinite"/></rect>')
    return "".join(s)


# ====================================================== SMALL SPRITES ====
MINI = {
    'nucleus': [(1, 1, 8, 8, 'k'), (2, 2, 6, 6, 'D'), (3, 3, 4, 4, 'L'), (4, 4, 2, 2, 'y'), (0, 3, 1, 1, 'G'), (0, 6, 1, 1, 'G'), (9, 3, 1, 1, 'G'), (9, 6, 1, 1, 'G'), (3, 0, 1, 1, 'G'), (6, 0, 1, 1, 'G')],
    'manuscript': [(0, 2, 2, 8, 'l'), (0, 4, 2, 1, 'L'), (2, 0, 3, 10, 's'), (2, 2, 3, 1, 'S'), (2, 7, 3, 1, 'S'), (5, 3, 2, 7, 'r'), (5, 5, 2, 1, 'R'), (7, 4, 2, 6, 'y'), (7, 6, 2, 1, 'Y')],
    'plasma': [(4, 1, 2, 1, 'k'), (3, 2, 4, 1, 'D'), (2, 3, 6, 4, 'D'), (3, 7, 4, 1, 'D'), (4, 4, 2, 2, 'p'), (3, 3, 1, 1, 'w'), (3, 8, 4, 1, 'g'), (2, 9, 6, 1, 'k')],
    'norva': [(1, 1, 8, 5, 'S'), (1, 1, 4, 5, 's'), (2, 6, 6, 1, 's'), (3, 7, 4, 1, 's'), (4, 8, 2, 1, 's'), (4, 3, 2, 2, 'w')],
    'kodai': [(4, 0, 2, 1, 'r'), (4, 1, 2, 1, 'g'), (1, 2, 8, 6, 'G'), (2, 3, 6, 3, 'D'), (3, 4, 1, 1, 't'), (6, 4, 1, 1, 't'), (3, 8, 4, 2, 'g')],
    'vectra': [(3, 1, 4, 1, 'g'), (2, 2, 6, 1, 'g'), (1, 3, 8, 4, 'g'), (2, 7, 6, 1, 'g'), (3, 8, 4, 1, 'g'), (4, 4, 2, 2, 'k'), (4, 2, 2, 1, 'D'), (2, 4, 1, 2, 'D'), (7, 4, 1, 2, 'D'), (4, 7, 2, 1, 'D'), (8, 8, 2, 2, 'k')],
    'personal': [(0, 1, 10, 9, 'k'), (1, 2, 8, 7, 'G'), (2, 3, 6, 5, 'g'), (4, 4, 2, 2, 'y'), (2, 3, 1, 1, 'e')],
    'lastfast': ascii_px(["..kkkkk...", ".kcccccck.", "kcckcckcck", "kccccccck.", "kccccccck.", "kcccccccck", "kckcckcck.", ".k..k..k.."]),
}

TOOLS = [
    ".....##|....###|...###.|..###..|.###...|##.....|#......",
    ".......|...###.|..#..##|.#..###|#..###.|####...|.......",
    "..#....|.#.#...|#...#..|.#...#.|..#.###|...#.##|......#",
    ".....##|....###|...###.|..#.#..|.#.#...|#.#....|##.....",
    "##.#.##|#.....#|.......|#.....#|.......|#.....#|##.#.##",
    "...#...|..###..|...#...|#######|...#...|..###..|...#...",
]


def tool_rects(i, c):
    return [(rx, ry, 1, 1, c) for ry, row in enumerate(TOOLS[i].split("|")) for rx, ch in enumerate(row) if ch == '#']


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


HEART = [".##.##.", "#######", "#######", ".#####.", "..###..", "...#..."]


def heart(x, y, sc, col, cols=7, shine=True):
    rs = [(cx, cy, 1, 1, col) for cy, row in enumerate(HEART) for cx, ch in enumerate(row) if ch == '#' and cx < cols]
    if shine and cols >= 2:
        rs.append((1, 1, 1, 1, 'w'))
    return sprite(x, y, rs, sc=sc)



# ========================================================= INVENTORY =====
def icon_gear():
    D = disk(8, 8, 5.4)
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        for r_ in (5.6, 6.6):
            cx, cy = 8 + r_ * math.cos(a), 8 + r_ * math.sin(a)
            D |= {(int(cx - .5) + dx, int(cy - .5) + dy) for dx in (0, 1) for dy in (0, 1)}
    hole = disk(8, 8, 2.2)
    body = D - hole
    rs = runs(body, '#e5734a') + runs(edge(D) - hole, '#a8482a') + runs(edge(disk(8, 8, 3.2)) - hole, '#b5502e')
    rs += [(4, 5, 1, 1, '#ffb38f'), (5, 4, 1, 1, '#ffb38f'), (5, 5, 1, 1, '#ffb38f')]
    return rs


def icon_gem():
    rows = ["................", ".....bbbbbb.....", "....bBBBBBBb....", "...bBBBBBBBBb...", "..bBBwBBBBwBBb..",
            ".bBBwwwBBwwwBBb.", ".bBBBwBBBBwBBBb.", ".bBBBBBBBBBBBBb.", "..bBBBBBBBBBBb..", "...bBBBBBBBBb...",
            "....bBBBBBBb....", ".....bBBBBb.....", "......bBBb......", ".......bb.......", "................"]
    return ascii_px(rows, keymap={'b': '#3a6fd8', 'B': '#5fa8ff', 'w': '#fffaf0'}) + [(5, 2, 2, 1, '#bfe0f9'), (4, 3, 1, 1, '#bfe0f9')]


def icon_snake():
    rows = ["................", "........ooooo...", ".......oYYYYYo..", ".......oYkYYYorr", "........oooYYo..",
            "...........oYo..", "....oooooooYYo..", "...oYYYYYYYYo...", "..oYYoooooooo...", "..oYo...........",
            "..oYYoooooooo...", "...oYYYYYYYYYo..", "....ooooooooYYo.", "...........oYo..", "...........oo..."]
    return ascii_px(rows, keymap={'o': '#b07d1e', 'Y': '#ffc857', 'k': '#2b2540', 'r': '#ff6f59'})


def icon_chip():
    rs = []
    for p_ in (4, 7, 10):
        rs += [(p_, 1, 1, 2, 'G'), (p_, 13, 1, 2, 'G'), (1, p_, 2, 1, 'G'), (13, p_, 2, 1, 'G')]
    rs += [(3, 3, 10, 10, 'k'), (4, 4, 8, 8, '#2ec4b6'), (5, 5, 6, 6, '#1c8c86'), (7, 7, 2, 2, 'y'), (4, 4, 1, 1, '#9ff0e8')]
    return rs


def icon_scroll():
    rs = [(2, 2, 12, 2, '#6a5acd'), (2, 2, 12, 1, '#9b8cff'), (3, 4, 10, 8, '#efeaff'), (2, 12, 12, 2, '#6a5acd'),
          (2, 13, 12, 1, '#4b3d9e'), (1, 2, 1, 2, '#4b3d9e'), (14, 12, 1, 2, '#4b3d9e')]
    for j, w_ in enumerate((7, 5, 8, 4)):
        rs.append((4 + (j % 2) * 2, 5 + j * 2, w_, 1, '#9b8cff'))
    return rs


def icon_block():
    rs = [(2, 2, 12, 12, '#c85a7c'), (3, 3, 10, 10, '#ff8fb1'), (3, 3, 10, 1, '#ffc2d4')]
    for ry, row in enumerate(FONT['C']):
        for rx, ch in enumerate(row):
            if ch == '#':
                rs.append((5 + rx, 5 + ry * 1, 1, 1, '#fffaf0')) if ry < 7 else None
    return rs


ITEMS = [  # name, colour, kind, line 1, line 2, floors (layer numbers), icon
    ("RUST", '#e5734a', "LANGUAGE", "Memory safety without a garbage collector.", "Used for the browser and the coding agent.", (4, 5), icon_gear),
    ("C++20", '#5fa8ff', "LANGUAGE", "Modern C++ with SIMD for the hot loops", "of transcoding and frame inspection.", (6,), icon_gem),
    ("PYTHON", '#ffc857', "LANGUAGE", "Quick to write and easy to ship as an", "offline-first desktop app.", (7,), icon_snake),
    ("VHDL", '#2ec4b6', "HARDWARE", "The RTL for the Nucleus V1 core and its", "peripherals, running on an FPGA.", (1,), icon_chip),
    ("ASSEMBLY", '#9b8cff', "CUSTOM ISA", "Written for my own Manuscript ISA, with", "its own assembler and simulator.", (2, 3), icon_scroll),
    ("C", '#ff8fb1', "LANGUAGE", "The Plasma kernel: scheduling, IRQs,", "IPC and the hardware abstraction layer.", (3,), icon_block),
]


def hop_tr(points, slot, mvd):
    n = len(points)
    T = n * slot
    seq = [points[-1]]
    times = [0.0]
    for i, p_ in enumerate(points):
        seq += [p_, p_]
        times += [i * slot + mvd, (i + 1) * slot]
    kt = ";".join("0" if j == 0 else ("1" if j == len(times) - 1 else f(t / T, 4)) for j, t in enumerate(times))
    sp = ";".join(".6 0 .3 1" if j % 2 == 0 else "0 0 1 1" for j in range(len(seq) - 1))
    return (f'<animateTransform attributeName="transform" type="translate" values="{";".join(f"{f(a)} {f(b)}" for a, b in seq)}" '
            f'keyTimes="{kt}" dur="{f(T)}s" repeatCount="indefinite" calcMode="spline" keySplines="{sp}"/>')


# ================================================================ BUILD ==
def build(theme):
    random.seed(7)
    out.clear()
    TH.clear()
    TH.update(THEMES[theme])
    dark = theme == 'dark'
    INK, SOFT, FAINT = TH['ink'], TH['soft'], TH['faint']

    o(f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" xmlns="http://www.w3.org/2000/svg" '
      f'shape-rendering="crispEdges" role="img" aria-labelledby="ttl dsc">')
    o(f'<title id="ttl">Utkarsh Manoj Pandey — The Stack ({theme} mode)</title>')
    o('<desc id="dsc">A pixel-art tower painted inside a pixel editor. Each floor is one project, from the Nucleus V1 chip '
      'under the roof down through Manuscript, Plasma, NØRVA, KODAI, Vectra and Personal Space, to the horror game '
      'Last Fast in the basement. An elevator rides down the floors while the layer panel follows it, '
      'and a dog trots along the grass at the bottom.</desc>')
    o('<defs>')
    o('<style>.s{font-family:ui-rounded,"SF Pro Rounded","Nunito","Varela Round","Segoe UI",system-ui,-apple-system,sans-serif}'
      'text{shape-rendering:auto}</style>')
    c1, c2 = TH['chk']
    o(f'<pattern id="checker" width="16" height="16" patternUnits="userSpaceOnUse"><rect width="16" height="16" fill="{c1}"/>'
      f'<rect width="8" height="8" fill="{c2}"/><rect x="8" y="8" width="8" height="8" fill="{c2}"/></pattern>')
    o(f'<pattern id="bgdots" width="24" height="24" patternUnits="userSpaceOnUse"><rect width="2" height="2" fill="{TH["dots"]}"/></pattern>')
    o('</defs>')
    o(f'<rect width="{W}" height="{H}" fill="{TH["bg"]}"/>')
    o(f'<rect width="{W}" height="{H}" fill="url(#bgdots)"/>')

    # =========================================================== HEADER ==
    o(f'<g>{reveal(0.15, dy=0)}')
    o(ptext("PIXEL STUDIO", 40, 24, 2, INK))
    o(f'<rect x="{40 + pwidth("PIXEL STUDIO", 2) + 10}" y="26" width="10" height="10" fill="{C("r")}">'
      '<animate attributeName="opacity" values="1;0" dur="1.2s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    o(ptext("VOL.2 · THE STACK", 40 + pwidth("PIXEL STUDIO", 2) + 30, 24, 2, FAINT))
    o('</g>')

    # theme toggle: slides in from the other side on load
    TX, TY, TW_, TH_ = 852, 14, 72, 32
    other = 'light' if dark else 'dark'
    sun = ascii_px(["....y....", ".y.....y.", "...yyy...", "..yyyyy..", "y.yyyyy.y", "..yyyyy..", "...yyy...", ".y.....y.", "....y...."])
    moonD = disk(4.5, 4.5, 4.2) - disk(6.6, 3.0, 3.4)
    moon = runs(moonD, '#c9c3dc') + [(2, 5, 1, 1, 'g'), (3, 7, 1, 1, 'g')]
    own_icon, oth_icon = (moon, sun) if dark else (sun, moon)
    k_own = TX + TW_ - 30 if dark else TX + 6
    k_oth = TX + 6 if dark else TX + TW_ - 30
    SW_T = 1.0
    o(f'<path d="{notch(TX, TY, TW_, TH_, 4)}" fill="{TH["border"] if dark else "#2b2540"}"/>')
    o(f'<path d="{notch(TX + 4, TY + 4, TW_ - 8, TH_ - 8, 3)}" fill="{TH["track"]}">'
      f'<animate attributeName="fill" values="{TH["other_track"]};{TH["track"]}" keyTimes="0;.62" dur="{SW_T}s" calcMode="discrete" fill="freeze"/></path>')
    deco = ([(TX + 14, TY + 10, 2, 2, '#fffaf0'), (TX + 22, TY + 18, 2, 2, '#fffaf0'), (TX + 18, TY + 9, 1, 1, '#fffaf0')] if dark
            else [(TX + 44, TY + 12, 12, 4, '#ffffff'), (TX + 47, TY + 10, 6, 2, '#ffffff'), (TX + 40, TY + 16, 18, 2, '#ffffff')])
    o(f'<g>{reveal(.62, dy=0, dur=.2)}' + px(deco) + '</g>')
    kn = (f'<rect x="0" y="0" width="24" height="24" fill="#2b2540"/><rect x="2" y="2" width="20" height="20" fill="#fffaf0"/>'
          f'<rect x="2" y="18" width="20" height="4" fill="#e3d6bf"/>')
    o(f'<g transform="translate({k_own} {TY + 4})"><animateTransform attributeName="transform" type="translate" '
      f'values="{k_oth} {TY + 4};{k_oth} {TY + 4};{k_own + (4 if dark else -4)} {TY + 4};{k_own} {TY + 4};{k_own} {TY + 4}" keyTimes="0;.4;.7;.82;1" '
      f'dur="{SW_T}s" fill="freeze" calcMode="spline" keySplines="0 0 1 1;.5 0 .3 1;.4 0 .6 1;0 0 1 1"/>'
      + kn
      + f'<g opacity="0"><animate attributeName="opacity" values="1;0" keyTimes="0;.62" dur="{SW_T}s" calcMode="discrete" fill="freeze"/>{sprite(3, 3, oth_icon, sc=2)}</g>'
      + f'<g>{sprite(3, 3, own_icon, sc=2)}<animate attributeName="opacity" values="0;1" keyTimes="0;.62" dur="{SW_T}s" calcMode="discrete" fill="freeze"/></g>'
      + '</g>')
    lab_own = "DARK" if dark else "LIGHT"
    lab_oth = "LIGHT" if dark else "DARK"
    o(f'<g opacity="0"><animate attributeName="opacity" values="1;0" keyTimes="0;.62" dur="{SW_T}s" calcMode="discrete" fill="freeze"/>'
      + ptext(lab_oth, TX - 12, TY + 9, 2, FAINT, anchor="end") + '</g>')
    o(f'<g><animate attributeName="opacity" values="0;1" keyTimes="0;.62" dur="{SW_T}s" calcMode="discrete" fill="freeze"/>'
      + ptext(lab_own, TX - 12, TY + 9, 2, INK, anchor="end") + '</g>')
    o(f'<g>{reveal(1.0, dy=0)}' + txt(TX + TW_, TY + TH_ + 18, "follows your GitHub theme", 11, FAINT, weight=700, anchor="end") + '</g>')

    # name, drawn by a pencil
    name = "UTKARSH MANOJ PANDEY"
    SC = 6
    NY = 82
    nw = pwidth(name, SC)
    x0 = (W - nw) / 2
    nd = text_d(name, x0, NY, SC)
    D0, D1 = .55, 1.75
    cols = int(nw / SC) + 1
    T = D1 + .05
    widths = [0] + [min(nw + 2, (c + 1) * SC) for c in range(cols)]
    times = [0] + [D0 + (D1 - D0) * c / cols for c in range(cols)]
    kt = ";".join(f(t / T, 4) for t in times)
    o(f'<clipPath id="draw"><rect x="{f(x0 - 2)}" y="{NY - 10}" width="{f(nw + 4)}" height="70">'
      f'<animate attributeName="width" values="{";".join(f(w_) for w_ in widths)}" keyTimes="{kt}" dur="{f(T)}s" calcMode="discrete" fill="freeze"/></rect></clipPath>')
    o(f'<clipPath id="nameshape"><path d="{nd}"/></clipPath>')
    o(f'<g>{reveal(D1, dy=0, dur=.05)}<g><animateTransform attributeName="transform" type="translate" values="-6 -6;0 0" dur=".2s" begin="{f(D1)}s" fill="freeze"/>'
      f'<path fill="{C("r")}" transform="translate(6 6)" d="{nd}"/></g></g>')
    o(f'<g clip-path="url(#draw)"><path fill="{INK}" d="{nd}"/></g>')
    # shine
    band = Px()
    for i in range(10):
        band.add(i * 6, i * 6 - 6, 14, 6, '#fffaf0')
    o(f'<g clip-path="url(#nameshape)"><g opacity="{".55" if not dark else ".7"}" transform="translate(-200 {NY - 6})">'
      f'<animateTransform attributeName="transform" type="translate" values="-200 {NY - 6};-200 {NY - 6};{W + 40} {NY - 6};{W + 40} {NY - 6}" '
      f'keyTimes="0;.62;.82;1" dur="8s" begin="1s" repeatCount="indefinite"/>{band.svg()}</g></g>')
    # pencil
    pencil = ascii_px(["........pp", ".......ppp", "......gpp.", ".....yyg..", "....yyY...", "...yyY....", "..yyY.....", ".FyY......", ".FF.......", "k........."])
    pv = []
    for c in range(cols + 1):
        px_ = x0 + min(nw, c * SC) - 1
        py_ = NY + (8 if c % 2 == 0 else 26) - 27
        pv.append(f"{f(px_)} {f(py_)}")
    ptimes = [0] + [D0 + (D1 - D0) * c / cols for c in range(cols)]
    o(f'<g opacity="0"><animate attributeName="opacity" values="0;1;1;0" keyTimes="0;{f(D0 / T, 4)};{f((D1 - .02) / T, 4)};1" dur="{f(T)}s" calcMode="discrete" fill="freeze"/>'
      f'<g><animateTransform attributeName="transform" type="translate" values="{";".join([pv[0]] + pv[:cols])}" '
      f'keyTimes="{";".join(f(t / T, 4) for t in ptimes)}" dur="{f(T)}s" calcMode="discrete" fill="freeze"/>'
      + sprite(0, 0, pencil, sc=3) + '</g></g>')
    o(f'<g>{reveal(1.8)}' + txt(480, 170, "Building a computer from the gate up, and the software that lives on it.", 18, SOFT, weight=600, anchor="middle") + '</g>')

    # ======================================================= APP WINDOW ==
    AX, AY, AW = 24, 200, 912
    TB0 = AY + 4                 # title bar
    BY0 = AY + 44                # body top
    RUL = 16
    CX0, CY0 = 92, BY0 + RUL     # canvas origin
    CW, CH_ = ART_W * SCL, ART_H * SCL
    CY1 = CY0 + CH_
    PX0, PX1 = CX0 + CW + 4, AX + AW - 4
    TL0 = CY1 + 4
    TL1 = TL0 + 60
    SB0 = TL1 + 4
    SB1 = SB0 + 26
    AH = SB1 + 4 - AY
    o(f'<g>{reveal(0.9, dy=24, dur=.8)}')
    o(pbox(AX, AY, AW, AH, TH['win']))
    o(f'<rect x="{AX + 4}" y="{TB0}" width="{AW - 8}" height="36" fill="{TH["panel"]}"/>')
    o(f'<rect x="{AX + 4}" y="{TB0 + 36}" width="{AW - 8}" height="4" fill="{TH["border"]}"/>')
    for i, col in enumerate("rye"):
        bx = AX + 16 + i * 22
        o(f'<rect x="{bx}" y="{TB0 + 10}" width="16" height="16" fill="#2b2540"/><rect x="{bx + 2}" y="{TB0 + 12}" width="12" height="12" fill="{C(col)}"/>')
    o(ptext("FILE  EDIT  LAYER  FRAME", AX + 96, TB0 + 11, 2, SOFT))
    o(ptext("THE_STACK.PX", (CX0 + PX1) / 2 + 40, TB0 + 11, 2, INK, anchor="middle"))
    o(ptext("112×200 · 400%", AX + AW - 16, TB0 + 11, 2, SOFT, anchor="end"))
    # tools column
    o(f'<rect x="{AX + 4}" y="{BY0}" width="44" height="{CY1 - BY0}" fill="{TH["panel"]}"/>'
      f'<rect x="{AX + 48}" y="{BY0}" width="4" height="{CY1 - BY0}" fill="{TH["border"]}"/>')
    TT = 16.0
    order = [0, 1, 3, 0, 5, 2]
    for i in range(6):
        by = BY0 + 12 + i * 42
        pts = [(0, 0)]
        for j, ti in enumerate(order):
            if ti == i:
                pts += [(j * TT / len(order), 1), ((j + 1) * TT / len(order) - .01, 0)]
        hl = f'<rect x="{AX + 8}" y="{by}" width="36" height="36" fill="{C("y")}"/><rect x="{AX + 8}" y="{by + 34}" width="36" height="2" fill="#2b2540" opacity=".3"/>'
        o(blink(TT, pts, hl))
        o(sprite(AX + 12, by + 4, tool_rects(i, SOFT), sc=4))
        o(blink(TT, pts, sprite(AX + 12, by + 4, tool_rects(i, '#2b2540'), sc=4)))
    # FG/BG swatches: FG follows the active layer's colour
    fy = BY0 + 12 + 6 * 42 + 16
    o(f'<rect x="{AX + 18}" y="{fy + 14}" width="24" height="24" fill="#2b2540"/><rect x="{AX + 20}" y="{fy + 16}" width="20" height="20" fill="url(#checker)"/>')
    o(f'<rect x="{AX + 8}" y="{fy}" width="24" height="24" fill="#2b2540"/>')
    o(f'<rect x="{AX + 10}" y="{fy + 2}" width="20" height="20" fill="{C(FLOORS[STOPS[0]]["col"])}">'
      + loop("fill", [(k * SLOT + mvt(k), C(FLOORS[fi]['col'])) for k, fi in enumerate(STOPS)], PT, calc="discrete") + '</rect>')
    # rulers
    o(f'<rect x="{CX0 - RUL}" y="{BY0}" width="{CW + RUL}" height="{RUL}" fill="{TH["ruler"]}"/>')
    o(f'<rect x="{CX0 - RUL}" y="{CY0}" width="{RUL}" height="{CH_}" fill="{TH["ruler"]}"/>')
    tk = Px()
    for i in range(0, ART_W + 1, 2):
        h = 8 if i % 10 == 0 else 4
        tk.add(CX0 + i * SCL, BY0 + RUL - h, 1, h, TH['tick'])
    for i in range(0, ART_H + 1, 2):
        w_ = 8 if i % 10 == 0 else 4
        tk.add(CX0 - w_, CY0 + i * SCL, w_, 1, TH['tick'])
    o(tk.svg())
    for i in range(0, ART_W, 20):
        o(txt(CX0 + i * SCL + 3, BY0 + 9, str(i), 8, FAINT, weight=700))
    # ruler selection follows the marquee
    o(f'<rect x="{CX0 - RUL}" y="{CY0}" width="{RUL - 8}" height="10" fill="{C("y")}" opacity=".85">'
      f'{sched_attr("y", lambda fi: CY0 + FLOORS[fi]["top"] * SCL)}{sched_attr("height", lambda fi: (FLOORS[fi]["bot"] - FLOORS[fi]["top"] - 2) * SCL)}</rect>')
    o(f'<rect x="{CX0 + RX0 * SCL}" y="{BY0 + 2}" width="{66 * SCL}" height="5" fill="{C("y")}" opacity=".85"/>')
    # canvas
    o(f'<clipPath id="canvasClip"><rect width="{ART_W}" height="{ART_H}"/></clipPath>')
    o(f'<g transform="translate({CX0} {CY0}) scale({SCL})" clip-path="url(#canvasClip)">')
    o(scene(dark))
    o('</g>')
    o(f'<rect x="{CX0 + CW}" y="{BY0}" width="4" height="{CY1 - BY0}" fill="{TH["border"]}"/>')

    # layers panel
    o(f'<rect x="{PX0}" y="{BY0}" width="{PX1 - PX0}" height="{CY1 - BY0}" fill="{TH["panel"]}"/>')
    o(ptext("LAYERS", PX0 + 14, BY0 + 14, 2, INK))
    c, cw_ = chip(PX1 - 14 - (pwidth("08", 2) + 14), BY0 + 10, "08", 'y')
    o(c)
    o(f'<rect x="{PX0 + 14}" y="{BY0 + 42}" width="112" height="24" fill="{TH["win"]}" stroke="{TH["border"]}" stroke-width="2"/>')
    o(ptext("NORMAL", PX0 + 22, BY0 + 47, 2, INK))
    o(ptext("+", PX0 + 112, BY0 + 47, 2, FAINT))
    o(ptext("OPACITY", PX0 + 140, BY0 + 47, 2, SOFT))
    o(f'<rect x="{PX0 + 232}" y="{BY0 + 52}" width="{PX1 - PX0 - 250}" height="4" fill="{TH["tick"]}"/>'
      f'<rect x="{PX1 - 28}" y="{BY0 + 46}" width="10" height="16" fill="#2b2540"/><rect x="{PX1 - 26}" y="{BY0 + 48}" width="6" height="12" fill="{C("y")}"/>')
    o(txt(PX0 + 14, BY0 + 94, "editing", 12, FAINT, weight=700))
    for k, fi in enumerate(STOPS):
        fl = FLOORS[fi]
        o(hold_on(k, ptext(fl['name'], PX0 + 72, BY0 + 84, 2, C(fl['col']) if not dark or fl['col'] != 'R' else C('r'))))
    o(blink(PT, travel_pts(), ptext("· · ·", PX0 + 72, BY0 + 84, 2, FAINT), init=1))
    o(f'<rect x="{PX0}" y="{CY0 + 24 * SCL - 4}" width="{PX1 - PX0}" height="2" fill="{TH["border"]}" opacity=".35"/>')
    for fi, fl in enumerate(FLOORS):
        ry0 = CY0 + fl['top'] * SCL
        ry1 = CY0 + fl['bot'] * SCL
        rh = ry1 - ry0
        k = kof(fi)
        o(hold_on(k, f'<rect x="{PX0}" y="{ry0}" width="{PX1 - PX0}" height="{rh - 2}" fill="{TH["hi"]}"/>'
                     f'<rect x="{PX0}" y="{ry0}" width="6" height="{rh - 2}" fill="{C(fl["col"])}"/>'))
        o(f'<rect x="{PX0 + 8}" y="{ry1 - 2}" width="{PX1 - PX0 - 16}" height="2" fill="{TH["border"]}" opacity=".18"/>')
        mid = ry0 + (rh - 80) / 2
        # eye (the attic's eye keeps blinking shut)
        eye = ascii_px([".kkkkk.", "k.....k", "k..k..k", "k.....k", ".kkkkk."], keymap={'k': SOFT})
        if fl['key'] == 'lastfast':
            shut = ascii_px([".......", ".......", "kkkkkkk", ".k.k.k.", "......."], keymap={'k': SOFT})
            o(sprite(PX0 + 16, mid + 14, [], [(eye, 2.2), (shut, .6), (eye, .25), (shut, 1.4)], sc=2))
        else:
            o(sprite(PX0 + 16, mid + 14, eye, sc=2))
        # thumbnail
        o(f'<rect x="{PX0 + 38}" y="{mid + 6}" width="32" height="32" fill="#2b2540"/><rect x="{PX0 + 40}" y="{mid + 8}" width="28" height="28" fill="url(#checker)"/>')
        o(sprite(PX0 + 44, mid + 12, MINI[fl['key']], sc=2))
        o(ptext(f"{fi + 1:02d}", PX0 + 54, mid + 46, 2, FAINT, anchor="middle"))
        o(ptext(fl['name'], PX0 + 82, mid + 10, 2, INK))
        o(txt(PX1 - 12, mid + 22, fl['tech'], 11, FAINT, weight=800, anchor="end"))
        o(txt(PX0 + 82, mid + 46, fl['d1'], 12, SOFT, weight=600))
        o(txt(PX0 + 82, mid + 62, fl['d2'], 12, SOFT, weight=600))
    # panel footer
    fy0 = CY0 + 188 * SCL + 10
    icons = [ascii_px(["..k..", "..k..", "kkkkk", "..k..", "..k.."]),
             ascii_px([".kkk.", "kkkkk", ".k.k.", ".k.k.", ".kkk."]),
             ascii_px(["kk...", "kkkkk", "k...k", "k...k", "kkkkk"]),
             ascii_px([".kkk.", ".k.k.", "kkkkk", "kk.kk", "kkkkk"])]
    for i, ic in enumerate(icons):
        o(sprite(PX0 + 16 + i * 28, fy0 + 4, [(x, y, w, h, SOFT) for x, y, w, h, _ in ic], sc=3))
    o(ptext("8/8 VISIBLE", PX1 - 14, fy0 + 6, 2, FAINT, anchor="end"))

    # timeline
    o(f'<rect x="{AX + 4}" y="{CY1}" width="{AW - 8}" height="4" fill="{TH["border"]}"/>')
    o(f'<rect x="{AX + 4}" y="{TL0}" width="{AW - 8}" height="60" fill="{TH["panel"]}"/>')
    o(ptext("FRAMES", AX + 20, TL0 + 10, 2, INK))
    tr_icons = [ascii_px(["k...k", "k..kk", "k.kkk", "k..kk", "k...k"]), None,
                ascii_px(["k...k", "kk..k", "kkk.k", "kk..k", "k...k"])]
    o(sprite(AX + 20, TL0 + 32, [(x, y, w, h, SOFT) for x, y, w, h, _ in tr_icons[0]], sc=3))
    o(sprite(AX + 46, TL0 + 32, [], [([(0, 0, 2, 5, SOFT), (3, 0, 2, 5, SOFT)], 1.0),
                                     ([(0, 0, 1, 5, SOFT), (1, 1, 1, 3, SOFT), (2, 1, 1, 3, SOFT), (3, 2, 1, 1, SOFT)], .0001)], sc=3))
    o(sprite(AX + 72, TL0 + 32, [(x, y, w, h, SOFT) for x, y, w, h, _ in tr_icons[2]], sc=3))
    FX0, FWD = AX + 128, 66
    for k, fi in enumerate(STOPS):
        fl = FLOORS[fi]
        fx = FX0 + k * FWD
        o(f'<rect x="{fx}" y="{TL0 + 10}" width="{FWD - 6}" height="40" fill="#2b2540"/>')
        o(f'<rect x="{fx + 2}" y="{TL0 + 12}" width="{FWD - 10}" height="36" fill="{TH["win"]}"/>')
        o(hold_on(k, f'<rect x="{fx + 2}" y="{TL0 + 12}" width="{FWD - 10}" height="36" fill="{C(fl["col"])}" opacity=".45"/>'))
        o(f'<rect x="{fx + 8}" y="{TL0 + 22}" width="12" height="12" fill="{C(fl["col"])}"/>')
        o(ptext(str(k + 1), fx + 30, TL0 + 22, 2, INK))
        o(f'<rect x="{fx + 8}" y="{TL0 + 40}" width="{FWD - 22}" height="2" fill="{TH["tick"]}"/>')
    # playhead
    ph = ('<rect x="-1" y="0" width="3" height="56" fill="#ff6f59"/><rect x="-6" y="0" width="13" height="6" fill="#ff6f59"/>'
          '<rect x="-4" y="6" width="9" height="2" fill="#ff6f59"/>')
    o(f'<g transform="translate({FX0 + 24} {TL0 + 2})">{sched_tr(lambda fi: (FX0 + kof(fi) * FWD + 24, TL0 + 2))}{ph}</g>')
    o(ptext("12 FPS", AX + AW - 20, TL0 + 10, 2, SOFT, anchor="end"))
    for k, fi in enumerate(STOPS):
        o(hold_on(k, ptext(f"F {k + 1:02d}/08", AX + AW - 20, TL0 + 34, 2, INK, anchor="end")))
    o(blink(PT, travel_pts(), ptext("TWEEN", AX + AW - 20, TL0 + 34, 2, FAINT, anchor="end"), init=1))
    # status bar
    o(f'<rect x="{AX + 4}" y="{TL1}" width="{AW - 8}" height="4" fill="{TH["border"]}"/>')
    o(f'<rect x="{AX + 20}" y="{SB0 + 8}" width="10" height="10" fill="{C("e")}"><animate attributeName="opacity" values="1;0" dur="1s" calcMode="discrete" repeatCount="indefinite"/></rect>')
    o(ptext("READY", AX + 38, SB0 + 6, 2, SOFT))
    o(txt(AX + 110, SB0 + 18, "8 layers · silicon on top, screams below · autosaved", 12, FAINT, weight=700))
    for k, fi in enumerate(STOPS):
        fl = FLOORS[fi]
        o(hold_on(k, ptext(f"X 016  Y {fl['top']:03d}", AX + AW - 20, SB0 + 6, 2, SOFT, anchor="end")))
    o('</g>')  # window

    # ========================================================= SECTIONS ==
    def section(y, num, title, sub, color, delay):
        o(f'<g>{reveal(delay)}')
        o(f'<rect x="40" y="{y}" width="28" height="28" fill="{C(color)}"/>')
        o(ptext(num, 54, y + 7, 2, '#2b2540', anchor="middle"))
        o(ptext(title, 84, y, 4, INK))
        o(txt(40, y + 60, sub, 15, SOFT, weight=600))
        o('</g>')

    # -------------------------------------------------------- INVENTORY --
    PY = AY + AH + 56
    section(PY, "02", "INVENTORY", "The tech stack I carry from floor to floor.", 'p', 1.4)
    GY0 = PY + 92
    SWD, SHT, GAP = 120, 128, 14
    IS, IMV = 2.6, .35
    IT = IS * len(ITEMS)
    o(f'<g>{reveal(1.5)}')
    slots = []
    for i, (nm, col, kind, d1, d2, floors, icon) in enumerate(ITEMS):
        x = 40 + (i % 3) * (SWD + GAP)
        y = GY0 + (i // 3) * (SHT + GAP)
        slots.append((x, y))
        o(pbox(x, y, SWD, SHT, TH['win'], so=5))
        o(f'<rect x="{x + 8}" y="{y + 8}" width="{SWD - 16}" height="80" fill="url(#checker)"/>')
        sel = [(0, 1), (IS, 0)] if i == 0 else [(0, 0), (i * IS, 1), ((i + 1) * IS, 0)]
        o(blink(IT, sel, f'<rect x="{x + 8}" y="{y + 8}" width="{SWD - 16}" height="80" fill="{col}" opacity=".28"/>', init=1 if i == 0 else 0))
        # rarity corner
        o(px([(x + 8, y + 8, 10, 2, col), (x + 8, y + 10, 6, 2, col), (x + 8, y + 12, 2, 2, col)]))
        o(f'<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -4;0 0" dur="1.6s" calcMode="discrete" '
          f'repeatCount="indefinite" begin="-{f(i * .27)}s"/>' + sprite(x + 28, y + 16, icon(), sc=4) + '</g>')
        o(f'<rect x="{x + 36}" y="{y + 82}" width="48" height="4" fill="#2b2540" opacity=".12"/>')
        o(ptext(nm, x + SWD / 2, y + 102, 2, INK, anchor="middle"))
        # sparkle burst when picked
        star = [([(2, 0, 1, 5, '#fffaf0'), (0, 2, 5, 1, '#fffaf0')], .12), ([(2, 1, 1, 3, '#fffaf0'), (1, 2, 3, 1, '#fffaf0')], .12)]
        o(blink(IT, [(0, 0), (i * IS + IMV, 1), (i * IS + IMV + .5, 0)], sprite(x + SWD - 30, y + 14, [], star, sc=3)))
    # cursor: corner brackets + pointing hand, hopping between slots
    br = []
    L_ = 14
    for cx_, cy_, sx, sy in ((0, 0, 1, 1), (SWD + 8, 0, -1, 1), (0, SHT + 8, 1, -1), (SWD + 8, SHT + 8, -1, -1)):
        br += [(cx_ - (4 if sx < 0 else 0), cy_ - (4 if sy < 0 else 0), 4 * 1, 4, 'k')]
        br += [(cx_ + (0 if sx > 0 else -L_), cy_ - (4 if sy < 0 else 0), L_, 4, 'y'), (cx_ - (4 if sx < 0 else 0), cy_ + (0 if sy > 0 else -L_), 4, L_, 'y')]
    hand = ascii_px(["..kk......", ".kwwk.....", ".kwwk.....", ".kwwkkkk..", ".kwwkwwkkk", "kkwwwwwkwk", "kwkwwwwwwk",
                     "kwwwwwwwwk", ".kwwwwwwk.", "..kwwwwk.."], keymap={'w': '#fffaf0', 'k': '#2b2540'})
    pts = [(sx_ - 4, sy_ - 4) for sx_, sy_ in slots]
    o(f'<g transform="translate({pts[0][0]} {pts[0][1]})">{hop_tr(pts, IS, IMV)}' + px(br)
      + f'<g><animateTransform attributeName="transform" type="translate" values="0 0;-2 -2;0 0" dur=".8s" calcMode="discrete" repeatCount="indefinite"/>'
      + sprite(SWD - 18, SHT - 22, hand, sc=3) + '</g></g>')
    # detail panel
    DX, DY = 40 + 3 * (SWD + GAP) + 10, GY0
    DW, DH = 920 - DX, 2 * SHT + GAP
    o(pbox(DX, DY, DW, DH, TH['win']))
    o(f'<rect x="{DX + 4}" y="{DY + 4}" width="{DW - 8}" height="32" fill="{TH["panel"]}"/><rect x="{DX + 4}" y="{DY + 36}" width="{DW - 8}" height="4" fill="{TH["border"]}"/>')
    o(ptext("ITEM INFO", DX + 18, DY + 13, 2, SOFT))
    for i, (nm, col, kind, d1, d2, floors, icon) in enumerate(ITEMS):
        win = [(0, 1), (IS, 0)] if i == 0 else [(0, 0), (i * IS, 1), ((i + 1) * IS, 0)]
        g_ = []
        g_.append(ptext(f"{i + 1:02d}/{len(ITEMS):02d}", DX + DW - 18, DY + 13, 2, FAINT, anchor="end"))
        c, cw_ = chip(DX + 22, DY + 56, kind, col)
        g_.append(c)
        # name types itself in
        nw_ = pwidth(nm, 4)
        steps = [(0, 0), (i * IS, 0)] + [(i * IS + (k + 1) * .06, min(nw_ + 4, (k + 1) * 24)) for k in range(len(nm))]
        o(f'<clipPath id="inv{i}"><rect x="{DX + 22}" y="{DY + 86}" width="{nw_ + 4}" height="34">'
          + loop("width", steps, IT, calc="discrete") + '</rect></clipPath>')
        g_.append(f'<g clip-path="url(#inv{i})">' + ptext(nm, DX + 22, DY + 92, 4, INK) + '</g>')
        g_.append(txt(DX + 22, DY + 150, d1, 14, SOFT, weight=600))
        g_.append(txt(DX + 22, DY + 170, d2, 14, SOFT, weight=600))
        g_.append(ptext("FOUND ON", DX + 22, DY + 196, 2, FAINT))
        fx_ = DX + 22
        for fl_no in floors:
            fl = FLOORS[fl_no - 1]
            lab = f"{fl_no:02d} {fl['name']}"
            w_ = pwidth(lab, 2) + 34
            g_.append(f'<rect x="{fx_}" y="{DY + 214}" width="{w_}" height="26" fill="{TH["panel"]}" stroke="{TH["border"]}" stroke-width="2"/>'
                      f'<rect x="{fx_ + 8}" y="{DY + 222}" width="10" height="10" fill="{C(fl["col"])}"/>' + ptext(lab, fx_ + 24, DY + 220, 2, INK))
            fx_ += w_ + 10
        g_.append(f'<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -4;0 0" dur="1.2s" calcMode="discrete" repeatCount="indefinite"/>'
                  + sprite(DX + DW - 98, DY + 58, icon(), sc=5) + '</g>')
        o(blink(IT, win, "".join(g_), init=1 if i == 0 else 0))
    o('</g>')

    # ------------------------------------------------------- SAVE FILES --
    EY = PY + 420
    section(EY, "03", "SAVE FILES", "Two save slots, both from Mumbai University.", 't', 1.7)
    EDU = [("FILE 1", 'y', "M.Sc. Information Technology", "Won an inter-collegiate project grant.", 8.7, spr_trophy(), "POSTGRAD"),
           ("FILE 2", 's', "B.Sc. Information Technology", "Led the college tech summit.", 8.3, spr_mega(), "UNDERGRAD")]
    for i, (slot, col, deg, ach, g, spec, lvl) in enumerate(EDU):
        x = 40 + i * 450
        y = EY + 120
        o(f'<g>{reveal(1.8 + i * .1)}')
        # achievement toast pops out from behind the card
        TT3 = 10.0
        t0 = 2.0 + i * 5
        toast_w = pwidth("ACHIEVEMENT UNLOCKED", 2) + 52
        o(f'<g transform="translate(0 30)"><animateTransform attributeName="transform" type="translate" '
          f'values="0 30;0 30;0 -5;0 0;0 0;0 30;0 30" keyTimes="0;{f(t0 / TT3, 4)};{f((t0 + .25) / TT3, 4)};{f((t0 + .4) / TT3, 4)};{f((t0 + 3.2) / TT3, 4)};{f((t0 + 3.5) / TT3, 4)};1" '
          f'dur="{TT3}s" calcMode="spline" keySplines="0 0 1 1;.2 .8 .4 1;.4 0 .6 1;0 0 1 1;.5 0 1 1;0 0 1 1" repeatCount="indefinite"/>'
          f'<rect x="{x + 24}" y="{y - 30}" width="{toast_w}" height="40" fill="#2b2540"/>'
          + sprite(x + 34, y - 24, [(x_, y_, w_, h_, 'y') for x_, y_, w_, h_, _ in ascii_px(FONT['★'])], sc=2)
          + ptext("ACHIEVEMENT UNLOCKED", x + 54, y - 22, 2, '#fbf3e4') + '</g>')
        o(pbox(x, y, 430, 172, TH['win']))
        # tile
        o(f'<rect x="{x + 20}" y="{y + 22}" width="96" height="96" fill="#2b2540"/><rect x="{x + 24}" y="{y + 26}" width="88" height="88" fill="url(#checker)"/>')
        base, fr = spec
        o(f'<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -4;0 0" dur="1.6s" calcMode="discrete" repeatCount="indefinite" begin="-{f(i * .5)}s"/>'
          + sprite(x + 36, y + 40, base, fr, sc=4) + '</g>')
        c, cw_ = chip(x + 20, y + 128, slot, col)
        o(c)
        o(ptext(lvl, x + 28 + cw_, y + 132, 2, FAINT))
        o(txt(x + 132, y + 44, deg, 17, INK, weight=800))
        o(txt(x + 132, y + 64, "Mumbai University", 13, SOFT, weight=600))
        o(txt(x + 132, y + 84, ach, 13, SOFT, weight=600))
        # hearts
        hx0, hy0 = x + 132, y + 112
        ET = 7.0
        for kk in range(10):
            hx_ = hx0 + kk * 20
            o(heart(hx_, hy0, 2, TH['heart_off'], shine=False))
            full = int(g)
            cols_ = 7 if kk < full else (round(7 * (g - full)) if kk == full else 0)
            if cols_:
                t = .4 + kk * .14
                o(blink(ET, [(0, 0), (t, 1), (6.6, 0)], heart(hx_, hy0, 2, 'r', cols=cols_), init=1))
        o(ptext(f"{g}", x + 410, y + 140, 3, INK, anchor="end"))
        o(txt(x + 410, y + 132, "CGPA", 10, FAINT, weight=800, anchor="end", ls=1))
        o('</g>')

    # ----------------------------------------------------------- FOOTER --
    FY = EY + 340
    o(f'<g>{reveal(2.0, dy=0)}')
    o(ptext("UTKARSH MANOJ PANDEY", 40, FY, 2, INK))
    o(ptext("FROM THE GATE UP", 920, FY, 2, SOFT, anchor="end"))
    o('</g>')
    # grass strip with a dog trotting along it
    GY = FY + 96
    gp = Px()
    gr, gr2 = TH['grass']
    soil, soil2 = TH['soil']
    gp.add(0, GY, W, H - GY, soil)
    gp.add(0, GY, W, 8, gr)
    gp.add(0, GY + 8, W, 4, gr2)
    rng = random.Random(12)
    for x in range(0, W, 8):
        if rng.random() < .55:
            gp.add(x, GY - 4, 4, 4, gr)
    for _ in range(40):
        gp.add(rng.randrange(0, W, 4), GY + 16 + rng.randrange(0, H - GY - 20, 4), 4, 4, soil2)
    o(gp.svg())
    for fx in (120, 300, 610, 790, 905):
        col = rng.choice('pyl')
        o(sprite(fx, GY - 20, [(1, 2, 1, 3, 'E')], [([(0, 0, 3, 1, col), (1, 1, 1, 1, 'y'), (0, 1, 1, 1, col), (2, 1, 1, 1, col)], .9),
                                                    ([(1, 0, 3, 1, col), (2, 1, 1, 1, 'y'), (1, 1, 1, 1, col), (3, 1, 1, 1, col)], .9)], sc=4))
    head = [(12, 3, 3, 3, 'o'), (13, 1, 5, 4, 'o'), (17, 3, 3, 2, 'F'), (19, 3, 1, 1, 'k'), (16, 2, 1, 1, 'k'),
            (13, 1, 2, 1, 'B'), (12, 2, 2, 3, 'B'), (12, 5, 3, 1, 'r'), (13, 6, 1, 1, 'y')]
    stand = [(3, 5, 10, 4, 'o'), (5, 5, 6, 2, 'b'), (4, 8, 8, 1, 'F'), (13, 6, 2, 3, 'F')] + head
    legsA = [(3, 9, 1, 2, 'o'), (3, 11, 1, 1, 'F'), (6, 9, 1, 2, 'b'), (6, 11, 1, 1, 'F'),
             (10, 9, 1, 2, 'o'), (10, 11, 1, 1, 'F'), (13, 9, 1, 2, 'b'), (13, 11, 1, 1, 'F')]
    legsB = [(4, 9, 1, 2, 'o'), (4, 11, 1, 1, 'F'), (5, 9, 1, 2, 'b'), (5, 11, 1, 1, 'F'),
             (11, 9, 1, 2, 'o'), (11, 11, 1, 1, 'F'), (12, 9, 1, 2, 'b'), (12, 11, 1, 1, 'F')]
    tailA = [(2, 4, 1, 2, 'o'), (1, 2, 1, 2, 'o'), (1, 2, 1, 1, 'F')]
    tailB = [(1, 5, 2, 1, 'o'), (0, 4, 1, 1, 'o'), (0, 4, 1, 1, 'F')]
    walk = px(stand) + frames_svg([(legsA + tailA, .16), (legsB + tailB, .16)])
    sit_body = [(3, 6, 6, 5, 'o'), (7, 3, 6, 6, 'o'), (7, 3, 4, 2, 'b'), (11, 5, 3, 4, 'F'),
                (11, 9, 1, 2, 'o'), (13, 9, 1, 2, 'o'), (11, 11, 1, 1, 'F'), (13, 11, 1, 1, 'F'), (6, 11, 3, 1, 'F')]
    sit_head = mv([h_ for h_ in head if h_[:2] != (12, 3)], -1, -1)
    sit = (px(sit_body + sit_head)
           + frames_svg([([(0, 10, 3, 1, 'o'), (0, 10, 1, 1, 'F')], .14), ([(1, 9, 2, 1, 'o'), (0, 8, 1, 1, 'F')], .14)])
           + frames_svg([([(17, 3, 1, 2, 'p')], .3), ([(17, 3, 1, 1, 'p')], .3)]))
    DT = 20.0
    dy_ = GY - 48
    o(f'<g transform="translate(-90 {dy_})"><animateTransform attributeName="transform" type="translate" '
      f'values="-90 {dy_};440 {dy_};440 {dy_};980 {dy_}" keyTimes="0;.4;.6;1" dur="{f(DT)}s" repeatCount="indefinite"/>'
      f'<g transform="scale(4)">'
      + blink(DT, [(0, 1), (8, 0), (12, 1)], walk, init=1)
      + blink(DT, [(0, 0), (8, 1), (12, 0)], sit)
      + '</g>'
      + blink(DT, [(0, 0), (8.6, 1), (11.4, 0)],
              f'<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -4;0 -8;0 -12" dur="2.8s" begin="8.6s" calcMode="discrete" repeatCount="indefinite"/>'
              + sprite(56, -26, [(x_, y_, 1, 1, 'r') for y_, row in enumerate(HEART) for x_, ch in enumerate(row) if ch == '#'] + [(1, 1, 1, 1, 'w')], sc=2) + '</g>')
      + '</g>')

    # ==================================================== THEME DISSOLVE ==
    # the page opens in the other theme's colour and dithers into this one,
    # as if the toggle had just been flipped. (static renderers skip it.)
    B4 = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
    BS = 40
    rows = math.ceil(H / BS)
    groups = {}
    for ry in range(rows):
        for rx in range(W // BS):
            t = .12 + round(((B4[ry % 4][rx % 4] / 16) * .4 + (ry / rows) * .35) / .035) * .035
            groups.setdefault(round(t, 3), []).append((rx * BS, ry * BS))
    for t, cells in sorted(groups.items()):
        d = "".join(f"M{x} {y}h{BS}v{BS}h-{BS}z" for x, y in cells)
        o(f'<path d="{d}" fill="{TH["other"]}" opacity="0"><set attributeName="opacity" to="1" begin="0s" dur="{f(t, 3)}s"/></path>')
    o('</svg>')
    return "\n".join(out)


def main():
    dest = sys.argv[1] if len(sys.argv) > 1 else "assets"
    for theme in ("light", "dark"):
        svg = build(theme)
        path = os.path.join(dest, f"master_command_deck_stack_{theme}.svg")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(svg)
        print(path, len(svg), "bytes")


if __name__ == "__main__":
    main()
