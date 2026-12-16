#!/usr/bin/env python3
"""git_telemetry.svg (light) and git_telemetry_dark.svg in the Pixel Studio style.
Reuses gen_pixelstudio_deck.py's font + box helpers. The README picks one with
<picture> + prefers-color-scheme.

usage: gen_git_telemetry.py [out_dir]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "gen_pixelstudio_deck.py"), encoding="utf-8").read()
exec(src.split("# ================================================================ SVG ====")[0])

W, H = 440, 195
THEMES = {
    # light is the original card, unchanged
    'light': dict(card=CREAM, border=INK, shadow=SHADOW, bar=INK, bar_text=CREAM, label=INK2, value='k',
                  rule=INK, rule_op='.12', led_off=INK, led_off_op='.15', horror='R', ghost_line='k'),
    'dark': dict(card='#221c38', border='#3b3355', shadow='#06050c', bar='#2f2850', bar_text=CREAM, label='#a99fd0',
                 value=CREAM, rule=CREAM, rule_op='.1', led_off=CREAM, led_off_op='.12', horror='r', ghost_line='#3b3355'),
}


def build(theme):
    t_ = THEMES[theme]
    out.clear()
    o(f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" xmlns="http://www.w3.org/2000/svg" '
      f'shape-rendering="crispEdges" role="img" aria-labelledby="ttl">')
    o('<title id="ttl">Git telemetry — 8 projects building</title>')
    o('<defs><style>.s{font-family:ui-rounded,"SF Pro Rounded","Nunito","Varela Round","Segoe UI",system-ui,-apple-system,sans-serif}'
      'text{shape-rendering:auto}</style></defs>')

    BX, BY, BW, BH = 2, 2, 430, 184
    o(pbox(BX, BY, BW, BH, t_['card'], border=t_['border'], shadow=t_['shadow'], so=6))

    # title bar
    o(f'<rect x="{BX + 4}" y="{BY + 4}" width="{BW - 8}" height="32" fill="{t_["bar"]}"/>')
    for i, c in enumerate(('r', 'y', 'e')):
        o(f'<rect x="{BX + 14 + i * 12}" y="{BY + 16}" width="8" height="8" fill="{C(c)}"/>')
    o(ptext("GIT TELEMETRY", BX + 54, BY + 13, 2, t_['bar_text']))
    o(ptext("LIVE", BX + BW - 16, BY + 13, 2, 'e', anchor="end"))
    o(f'<rect x="{BX + BW - 16 - pwidth("LIVE", 2) - 14}" y="{BY + 16}" width="8" height="8" fill="{C("e")}">'
      '<animate attributeName="opacity" values="1;0" dur="1s" calcMode="discrete" repeatCount="indefinite"/></rect>')

    # rows
    ROWS = [("PROJECTS", "8/8 BUILDING", t_['value']), ("SILICON", "32-BIT SOC · VHDL", t_['value']),
            ("RUNTIMES", "RUST · C++20 · PYTHON", t_['value']), ("NEW GAME", "LAST FAST · HORROR", t_['horror'])]
    RX, VX, RY0, STEP = BX + 18, BX + 112, BY + 48, 24
    for i, (lab, val, col) in enumerate(ROWS):
        y = RY0 + i * STEP
        o(txt(RX, y + 11, lab, 11, t_['label'], weight=800, ls=1))
        o(ptext(val, VX, y, 2, col))
        if i < len(ROWS) - 1:
            o(f'<rect x="{RX}" y="{y + 19}" width="{BW - 36}" height="1" fill="{t_["rule"]}" opacity="{t_["rule_op"]}"/>')

    # 8 project LEDs after "8/8 BUILDING", lighting up one by one, then all blink together
    PCOL = ['y', 'l', 'p', 's', 't', 'r', 'e', 'R']
    lx = VX + pwidth("8/8 BUILDING", 2) + 14
    T = 6.0
    for i, c in enumerate(PCOL):
        x = lx + i * 14
        o(f'<rect x="{x}" y="{RY0 + 1}" width="10" height="12" fill="{t_["led_off"]}" opacity="{t_["led_off_op"]}"/>')
        t = .25 + i * .25
        o(f'<rect x="{x}" y="{RY0 + 1}" width="10" height="12" fill="{C(c)}" opacity="0">'
          + loop("opacity", [(t, 0), (t + .01, 1), (4.2, 1), (4.21, .35), (4.5, .35), (4.51, 1), (4.8, 1), (4.81, .35),
                             (5.1, .35), (5.11, 1), (5.8, 1), (5.81, 0)], T, calc="discrete") + '</rect>')
        o(f'<rect x="{x}" y="{RY0 + 1}" width="3" height="3" fill="#fffaf0" opacity=".55"/>')

    # tiny ghost peeking next to LAST FAST, eyes blink
    gx, gy = VX + pwidth("LAST FAST · HORROR", 2) + 12, RY0 + 3 * STEP - 2
    ghost = ["..kkkk..", ".kwwwwk.", "kwkwwkwk", "kwwwwwwk", "kwwwwwwk", "kwkwwkwk", "kk.kk.kk"]
    o(sprite(gx, gy, [(x, y, 1, 1, t_['ghost_line'] if c == 'k' else c) for y, r in enumerate(ghost) for x, c in enumerate(r) if c != '.'],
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
    return "\n".join(out)


dest = sys.argv[1] if len(sys.argv) > 1 else "."
for theme, name in (("light", "git_telemetry.svg"), ("dark", "git_telemetry_dark.svg")):
    svg = build(theme)
    path = os.path.join(dest, name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(svg)
    print(path, len(svg), "bytes")
