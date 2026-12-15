#!/usr/bin/env python3
"""COMMIT DEFENDER — turns a GitHub contribution calendar into a looping pixel-art shooter (pure SVG + SMIL).

A little pixel ship patrols under the contribution grid and blasts every day that has commits.
When the grid is clear, STAGE CLEAR flashes and the year respawns column by column.

usage: commit_defender.py --user LOGIN --out dark.svg[:dark] --out light.svg:light [--demo]
Needs GITHUB_TOKEN in the environment (the Actions token is enough) unless --demo is given.
"""
import argparse
import json
import os
import random
import sys
import urllib.request

W, H = 960, 300
CELL, PITCH = 12, 15
GY = 64
SHIP_Y = 232
SC = 3

THEMES = {
    'dark': dict(bg='#1f1a30', dot='#2c2545', empty='#2f2848', levels=['#6a5acd', '#9b8cff', '#ff8fb1', '#ffc857'],
                 ink='#fbf3e4', sub='#c4bbe6', dim='#5d5578', ship='#fbf3e4', ship2='#9b8cff', cockpit='#2ec4b6',
                 flame='#ffc857', flame2='#ff6f59', laser='#ff6f59', boom='#fffaf0', boom2='#ffc857', ground='#2b2540',
                 ufo='#ff8fb1', star='#c4bbe6', banner='#ffc857', shade='#120e1e'),
    'light': dict(bg='#fbf3e4', dot='#efe5d2', empty='#e8dcc6', levels=['#c4bbe6', '#9b8cff', '#6a5acd', '#ff6f59'],
                  ink='#2b2540', sub='#5d5578', dim='#8a82a6', ship='#2b2540', ship2='#6a5acd', cockpit='#2ec4b6',
                  flame='#f2994a', flame2='#c8423a', laser='#c8423a', boom='#2b2540', boom2='#f2994a', ground='#e3d6bf',
                  ufo='#ff6f59', star='#c9c3dc', banner='#c8423a', shade='#c9c3dc'),
}
LEVEL = {'NONE': 0, 'FIRST_QUARTILE': 1, 'SECOND_QUARTILE': 2, 'THIRD_QUARTILE': 3, 'FOURTH_QUARTILE': 4}


def f(x, d=3):
    s = f"{x:.{d}f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


# ------------------------------------------------------------- timing ----
def timeline(pts, T):
    """[(t, value)] -> (values, keyTimes) for one SMIL animation spanning [0, T]."""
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
    eps = T * 0.0002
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
    kts = ";".join("0" if j == 0 else ("1" if j == len(res) - 1 else f(t / T, 5)) for j, (t, _) in enumerate(res))
    return vals, kts


def anim(attr, pts, T, calc="discrete", kind="animate", typ=None):
    v, k = timeline(pts, T)
    ty = f' type="{typ}"' if typ else ""
    return (f'<{kind} attributeName="{attr}"{ty} values="{v}" keyTimes="{k}" dur="{f(T)}s" '
            f'repeatCount="indefinite" calcMode="{calc}"/>')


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
    '×': ".....|#...#|.#.#.|..#..|.#.#.|#...#|.....", '@': ".###.|#...#|#.###|#.#.#|#.##.|#....|.###.", ' ': ".....|.....|.....|.....|.....|.....|.....",
}
FONT = {k: v.split("|") for k, v in FONT_SRC.items()}


def pwidth(s, sc):
    return (sum(4 if ch == ' ' else 6 for ch in s.upper()) - 1) * sc


def ptext(s, x, y, sc, color, anchor="start"):
    s = s.upper()
    if anchor == "middle":
        x -= pwidth(s, sc) / 2
    elif anchor == "end":
        x -= pwidth(s, sc)
    d, cx = [], 0
    for ch in s:
        for ry, row in enumerate(FONT.get(ch, FONT['?'])):
            run = None
            for rx, c in enumerate(row + '.'):
                if c == '#' and run is None:
                    run = rx
                elif c != '#' and run is not None:
                    d.append(f"M{f(x + (cx + run) * sc)} {f(y + ry * sc)}h{f((rx - run) * sc)}v{f(sc)}h{f(-(rx - run) * sc)}z")
                    run = None
        cx += 4 if ch == ' ' else 6
    return f'<path fill="{color}" d="{"".join(d)}"/>'


def pix(rows, pal, sc=1, x=0, y=0):
    """ASCII sprite -> one <path> per colour."""
    by = {}
    for ry, row in enumerate(rows):
        for rx, c in enumerate(row):
            if c in pal:
                by.setdefault(pal[c], []).append(f"M{f(x + rx * sc)} {f(y + ry * sc)}h{f(sc)}v{f(sc)}h{f(-sc)}z")
    return "".join(f'<path fill="{col}" d="{"".join(v)}"/>' for col, v in by.items())


SHIP = ["....a....",
        "...aaa...",
        "...aca...",
        ".a.aaa.a.",
        "aaaaaaaaa",
        "abaaaaaba",
        "a.b...b.a"]
UFO = ["...uuuu...",
       ".uuuuuuuu.",
       "uwuuwuuwuu",
       ".uuuuuuuu.",
       "..u....u.."]


# ------------------------------------------------------------- data ------
def fetch(user, token):
    q = ('query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{'
         'totalContributions weeks{contributionDays{contributionCount contributionLevel weekday date}}}}}}')
    req = urllib.request.Request("https://api.github.com/graphql",
                                 data=json.dumps({"query": q, "variables": {"login": user}}).encode(),
                                 headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                                          "User-Agent": "commit-defender"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        sys.exit(f"GraphQL error: {data['errors']}")
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[(d["weekday"], LEVEL[d["contributionLevel"]], d["date"]) for d in w["contributionDays"]] for w in cal["weeks"]]
    return cal["totalContributions"], weeks


def demo():
    rnd = random.Random(7)
    weeks = [[(d, rnd.choice([0, 0, 0, 1, 1, 2, 3, 4]), "") for d in range(7)] for _ in range(53)]
    return sum(l * 2 for w in weeks for _, l, _ in w), weeks


# ------------------------------------------------------------ render -----
def render(total, weeks, th, user):
    t = THEMES[th]
    n = len(weeks)
    gw = n * PITCH - 3
    GX = round((W - gw) / 2)
    cx = lambda c: GX + c * PITCH + CELL / 2

    targets = [(c, wd, lv) for c, w in enumerate(weeks) for (wd, lv, _) in sorted(w, key=lambda d: -d[0]) if lv > 0]
    N = len(targets)
    SHOT = 0.16 if N <= 200 else max(0.07, 32 / N)
    INTRO = 1.4

    # ---- schedule the run
    ship = [(0, f"{f(cx(0) - 13.5)} {SHIP_Y}")]
    shots = []  # (t_fire, col, row)
    now, cur = INTRO, 0
    ship.append((now, f"{f(cx(0) - 13.5)} {SHIP_Y}"))
    for (c, r, lv) in targets:
        if c != cur:
            dt = 0.12 + 0.035 * abs(c - cur)
            ship.append((now + dt, f"{f(cx(c) - 13.5)} {SHIP_Y}"))
            now += dt
            cur = c
        shots.append((now, c, r))
        now += SHOT
    clear_t = now + 0.3
    home = clear_t + 0.6 + 0.04 * cur
    ship += [(clear_t, f"{f(cx(cur) - 13.5)} {SHIP_Y}"), (home, f"{f(cx(0) - 13.5)} {SHIP_Y}")]
    respawn0 = home + 0.2
    T = respawn0 + n * 0.025 + 1.6
    hit = {(c, r): ts + SHOT * 0.45 for ts, c, r in shots}

    o = []
    o.append(f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" xmlns="http://www.w3.org/2000/svg" '
             f'shape-rendering="crispEdges" role="img" aria-labelledby="ttl dsc">')
    o.append('<title id="ttl">Commit Defender</title>')
    o.append(f'<desc id="dsc">A pixel ship clears {user}\'s GitHub contribution grid: {total} contributions in the last year.</desc>')
    o.append(f'<defs><pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse">'
             f'<rect width="2" height="2" fill="{t["dot"]}"/></pattern></defs>')
    o.append(f'<rect width="{W}" height="{H}" fill="{t["bg"]}"/><rect width="{W}" height="{H}" fill="url(#dots)"/>')

    # stars
    rnd = random.Random(3)
    for _ in range(26):
        sx, sy = rnd.randrange(8, W - 8, 4), rnd.choice([rnd.randrange(44, 60, 2), rnd.randrange(176, 220, 2)])
        d, b = rnd.uniform(1.6, 3.2), rnd.uniform(0, 3)
        o.append(f'<rect x="{sx}" y="{sy}" width="2" height="2" fill="{t["star"]}" opacity=".2">'
                 f'<animate attributeName="opacity" values=".2;.9;.2" dur="{f(d, 2)}s" begin="-{f(b, 2)}s" '
                 f'repeatCount="indefinite" calcMode="discrete"/></rect>')

    # HUD
    o.append(ptext("COMMIT DEFENDER", 40, 18, 2, t["ink"]))
    o.append(ptext(f"HI-SCORE {total:06d}", W / 2, 18, 2, t["banner"], anchor="middle"))
    o.append(ptext("1UP", W - 40 - 3 * 32 - 10, 18, 2, t["sub"], anchor="end"))
    for i in range(3):
        o.append(pix(SHIP, {'a': t["ship"], 'b': t["ship2"], 'c': t["cockpit"]}, 2, W - 40 - 96 + i * 32 + 6, 16))

    # grid
    for c, w in enumerate(weeks):
        for (wd, lv, date) in w:
            x, y = GX + c * PITCH, GY + wd * PITCH
            if lv == 0:
                o.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" fill="{t["empty"]}"/>')
                continue
            col = t["levels"][lv - 1]
            th_ = hit[(c, wd)]
            back = respawn0 + c * 0.025
            o.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" fill="{t["empty"]}"/>')
            o.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" fill="{col}">'
                     + anim("fill", [(0, col), (th_, t["boom"]), (th_ + 0.07, t["empty"]), (back, t["boom"]), (back + 0.08, col)], T)
                     + anim("opacity", [(0, 1), (th_ + 0.07, 0), (back, 1)], T) + '</rect>')

    # ground
    o.append(f'<rect x="0" y="{SHIP_Y + 26}" width="{W}" height="4" fill="{t["ground"]}"/>')
    for x in range(0, W, 16):
        o.append(f'<rect x="{x}" y="{SHIP_Y + 30}" width="8" height="2" fill="{t["ground"]}"/>')

    # laser
    def laser_pts(attr):
        pts = [(0, 0 if attr == "opacity" else (cx(0) - 1.5 if attr == "x" else GY))]
        for ts, c, r in shots:
            top = GY + r * PITCH + CELL
            if attr == "opacity":
                pts += [(ts, 1), (ts + SHOT * 0.45, 0)]
            elif attr == "x":
                pts.append((ts, cx(c) - 1.5))
            elif attr == "y":
                pts.append((ts, top))
            else:
                pts.append((ts, SHIP_Y - top))
        return pts
    if shots:
        o.append(f'<rect x="{f(cx(0) - 1.5)}" y="{GY}" width="3" height="10" fill="{t["laser"]}" opacity="0">'
                 + "".join(anim(a, laser_pts(a), T) for a in ("x", "y", "height", "opacity")) + '</rect>')

    # explosions: two-frame pixel burst that hops to every hit
    if shots:
        for k, (spread, dur0, dur1) in enumerate(((3, 0.0, 0.06), (8, 0.06, 0.14))):
            pos = [(0, f"{f(cx(0))} {GY}")]
            op = [(0, 0)]
            for ts, c, r in shots:
                h0 = hit[(c, r)]
                pos.append((h0 + dur0, f"{f(cx(c))} {GY + r * PITCH + CELL / 2}"))
                op += [(h0 + dur0, 1), (h0 + dur1, 0)]
            parts = "".join(f'<rect x="{f(dx * spread - 1.5)}" y="{f(dy * spread - 1.5)}" width="3" height="3" '
                            f'fill="{t["boom2"] if (dx + dy) % 2 else t["boom"]}"/>'
                            for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1), (0, -1.4), (0, 1.4), (-1.4, 0), (1.4, 0)))
            o.append(f'<g opacity="0">' + anim("transform", pos, T, kind="animateTransform", typ="translate")
                     + anim("opacity", op, T) + parts + '</g>')

    # ship
    o.append('<g>' + anim("transform", ship, T, calc="linear", kind="animateTransform", typ="translate"))
    o.append(pix(SHIP, {'a': t["ship"], 'b': t["ship2"], 'c': t["cockpit"]}, SC))
    # engine flame (flip-book)
    o.append(f'<rect x="{3 * SC}" y="{7 * SC}" width="{SC}" height="{SC}" fill="{t["flame"]}"/>'
             f'<rect x="{5 * SC}" y="{7 * SC}" width="{SC}" height="{SC}" fill="{t["flame"]}"/>')
    o.append(f'<g><animate attributeName="opacity" values="1;0" dur=".24s" repeatCount="indefinite" calcMode="discrete"/>'
             f'<rect x="{3 * SC}" y="{8 * SC}" width="{SC}" height="{SC}" fill="{t["flame2"]}"/>'
             f'<rect x="{5 * SC}" y="{8 * SC}" width="{SC}" height="{SC}" fill="{t["flame2"]}"/></g>')
    # muzzle flash
    if shots:
        o.append(f'<rect x="{3.5 * SC}" y="{-2 * SC}" width="{2 * SC}" height="{2 * SC}" fill="{t["boom2"]}" opacity="0">'
                 + anim("opacity", [(0, 0)] + sum([[(ts, 1), (ts + 0.05, 0)] for ts, _, _ in shots], []), T) + '</rect>')
    o.append('</g>')

    # UFO fly-by along the top, on its own clock
    o.append('<g><animateTransform attributeName="transform" type="translate" values="-60 40;-60 40;1000 40;1000 40" '
             'keyTimes="0;.4;.85;1" dur="14s" repeatCount="indefinite"/>'
             + pix(UFO, {'u': t["ufo"], 'w': t["boom2"]}, 3) + '</g>')

    # READY / STAGE CLEAR banners
    mid_y = GY + 3.5 * PITCH - 10
    o.append(f'<g opacity="0">' + anim("opacity", [(0, 0), (0.2, 1), (0.5, 0), (0.7, 1), (INTRO - 0.1, 0)], T)
             + f'<rect x="{W / 2 - 90}" y="{mid_y - 10}" width="180" height="40" fill="{t["shade"]}" opacity=".85"/>'
             + ptext("READY?", W / 2, mid_y, 3, t["banner"], anchor="middle") + '</g>')
    o.append(f'<g opacity="0">' + anim("opacity", [(0, 0), (clear_t, 1), (clear_t + 0.35, 0), (clear_t + 0.5, 1),
                                                     (respawn0 + n * 0.025 + 1.2, 0)], T)
             + f'<rect x="{W / 2 - 160}" y="{mid_y - 10}" width="320" height="40" fill="{t["shade"]}" opacity=".85"/>'
             + ptext("STAGE CLEAR", W / 2, mid_y, 3, t["banner"], anchor="middle") + '</g>')

    # footer
    o.append(ptext(f"{total} CONTRIBUTIONS IN THE LAST YEAR", 40, H - 22, 2, t["sub"]))
    o.append(ptext(f"@{user}", W - 40, H - 22, 2, t["dim"], anchor="end"))
    o.append('</svg>')
    return "\n".join(o)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", required=True)
    ap.add_argument("--out", action="append", required=True, help="path[:dark|light]")
    ap.add_argument("--demo", action="store_true", help="random grid, no network")
    a = ap.parse_args()
    if a.demo:
        total, weeks = demo()
    else:
        tok = os.environ.get("GITHUB_TOKEN")
        if not tok:
            sys.exit("GITHUB_TOKEN is not set")
        total, weeks = fetch(a.user, tok)
    for spec in a.out:
        path, _, th = spec.partition(":")
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        svg = render(total, weeks, th or "dark", a.user)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(svg)
        print(path, len(svg), "bytes")


if __name__ == "__main__":
    main()
