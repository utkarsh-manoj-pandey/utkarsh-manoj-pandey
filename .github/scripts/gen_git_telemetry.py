#!/usr/bin/env python3
"""git_telemetry.svg in the Pixel Studio style (reuses gen_pixel.py's font + box helpers)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "gen_pixelstudio_deck.py"), encoding="utf-8").read()
exec(src.split("# ================================================================ SVG ====")[0])

W, H = 440, 195
out.clear()
o(f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" xmlns="http://www.w3.org/2000/svg" '
  f'shape-rendering="crispEdges" role="img" aria-labelledby="ttl">')
o('<title id="ttl">Git telemetry — 8 projects building</title>')
o('<defs><style>.s{font-family:ui-rounded,"SF Pro Rounded","Nunito","Varela Round","Segoe UI",system-ui,-apple-system,sans-serif}'
  'text{shape-rendering:auto}</style></defs>')

BX, BY, BW, BH = 2, 2, 430, 184
o(pbox(BX, BY, BW, BH, CREAM, so=6))

# title bar
o(f'<rect x="{BX + 4}" y="{BY + 4}" width="{BW - 8}" height="32" fill="{INK}"/>')
for i, c in enumerate(('r', 'y', 'e')):
    o(f'<rect x="{BX + 14 + i * 12}" y="{BY + 16}" width="8" height="8" fill="{C(c)}"/>')
o(ptext("GIT TELEMETRY", BX + 54, BY + 13, 2, CREAM))
o(ptext("LIVE", BX + BW - 16, BY + 13, 2, 'e', anchor="end"))
o(f'<rect x="{BX + BW - 16 - pwidth("LIVE", 2) - 14}" y="{BY + 16}" width="8" height="8" fill="{C("e")}">'
  '<animate attributeName="opacity" values="1;0" dur="1s" calcMode="discrete" repeatCount="indefinite"/></rect>')

# rows
ROWS = [("PROJECTS", "8/8 BUILDING", 'k'), ("SILICON", "32-BIT SOC · VHDL", 'k'),
        ("RUNTIMES", "RUST · C++20 · PYTHON", 'k'), ("NEW GAME", "LAST FAST · HORROR", 'R')]
RX, VX, RY0, STEP = BX + 18, BX + 112, BY + 48, 24
for i, (lab, val, col) in enumerate(ROWS):
    y = RY0 + i * STEP
    o(txt(RX, y + 11, lab, 11, INK2, weight=800, ls=1))
    o(ptext(val, VX, y, 2, col))
    if i < len(ROWS) - 1:
        o(f'<rect x="{RX}" y="{y + 19}" width="{BW - 36}" height="1" fill="{INK}" opacity=".12"/>')

# 8 project LEDs after "8/8 BUILDING", lighting up one by one, then all blink together
PCOL = ['y', 'l', 'p', 's', 't', 'r', 'e', 'R']
lx = VX + pwidth("8/8 BUILDING", 2) + 14
T = 6.0
for i, c in enumerate(PCOL):
    x = lx + i * 14
    o(f'<rect x="{x}" y="{RY0 + 1}" width="10" height="12" fill="{INK}" opacity=".15"/>')
    t = .25 + i * .25
    o(f'<rect x="{x}" y="{RY0 + 1}" width="10" height="12" fill="{C(c)}" opacity="0">'
      + loop("opacity", [(t, 0), (t + .01, 1), (4.2, 1), (4.21, .35), (4.5, .35), (4.51, 1), (4.8, 1), (4.81, .35),
                         (5.1, .35), (5.11, 1), (5.8, 1), (5.81, 0)], T, calc="discrete") + '</rect>')
    o(f'<rect x="{x}" y="{RY0 + 1}" width="3" height="3" fill="#fffaf0" opacity=".55"/>')

# tiny ghost peeking next to LAST FAST, eyes blink
gx, gy = VX + pwidth("LAST FAST · HORROR", 2) + 12, RY0 + 3 * STEP - 2
ghost = ["..kkkk..", ".kwwwwk.", "kwkwwkwk", "kwwwwwwk", "kwwwwwwk", "kwkwwkwk", "kk.kk.kk"]
o(sprite(gx, gy, [(x, y, 1, 1, c) for y, r in enumerate(ghost) for x, c in enumerate(r) if c != '.'],
         [([(2, 2, 1, 1, 'r'), (5, 2, 1, 1, 'r')], 1.8), ([(2, 2, 1, 1, 'w'), (5, 2, 1, 1, 'w')], .15)], sc=2))

# footer chips
cx = RX
FY = BY + 146
for lab, col in (("ACTIONS", 'l'), ("LINUX", 's'), ("SYNC", 'y')):
    c, w = chip(cx, FY, lab, col)
    o(c)
    cx += w + 8
c, w = chip(BX + BW - 18 - (pwidth("PASSING", 2) + 14), FY, "PASSING", 'e')
o(c)

o('</svg>')
dest = sys.argv[1] if len(sys.argv) > 1 else "git_telemetry.svg"
with open(dest, "w", encoding="utf-8") as fh:
    fh.write("\n".join(out))
print(dest, sum(len(s) for s in out), "bytes")
