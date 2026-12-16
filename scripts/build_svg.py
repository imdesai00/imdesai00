"""Builds the animated profile SVGs in assets/ from profile.json.

Run from the repo root:  python scripts/build_svg.py
No dependencies beyond the standard library.
"""
import json
import random
from html import escape

THEMES = {
    "dark": {
        "bg": "#0d1117", "border": "#30363d", "ink": "#f0f6fc", "muted": "#8b949e",
        "cells": ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"],
    },
    "light": {
        "bg": "#ffffff", "border": "#d0d7de", "ink": "#1f2328", "muted": "#59636e",
        "cells": ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
    },
}

FONT = {  # 5x7 pixel letters
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    " ": ["00000"] * 7,
}

CSS = """
.c{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .35s ease-out forwards}
.t{opacity:0;animation:fade .7s ease-out forwards}
@keyframes pop{from{opacity:0;transform:scale(.2)}to{opacity:1;transform:scale(1)}}
@keyframes fade{to{opacity:1}}
@media (prefers-reduced-motion: reduce){.c,.t{animation:none;opacity:1}}
"""
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Consolas,'Liberation Mono',Menlo,monospace"
W = 960


def svg(h, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" '
            f'viewBox="0 0 {W} {h}"><style>{CSS}</style>{body}</svg>\n')


def card(h, t):
    return (f'<rect x="1" y="1" width="{W - 2}" height="{h - 2}" rx="20" '
            f'fill="{t["bg"]}" stroke="{t["border"]}"/>')


def cell(x, y, size, fill, delay):
    return (f'<rect class="c" x="{x}" y="{y}" width="{size}" height="{size}" rx="3" '
            f'fill="{fill}" style="animation-delay:{delay:.2f}s"/>')


def text(x, y, s, fill, size, delay, family=SANS, weight=400, anchor="start"):
    return (f'<text class="t" x="{x}" y="{y}" fill="{fill}" font-family="{family}" '
            f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" '
            f'xml:space="preserve" style="animation-delay:{delay:.2f}s">{escape(s)}</text>')


def header(p, t):
    """Name drawn in contribution squares that light up one by one."""
    word = p["name"].upper()
    cols, rows = len(word) * 6 + 13, 9            # padding around the letters
    size, gap = 15, 4
    step = size + gap
    ox = (W - cols * step + gap) // 2
    oy = 36
    lit = set()
    for i, ch in enumerate(word):
        for r, line in enumerate(FONT[ch]):
            for c, bit in enumerate(line):
                if bit == "1":
                    lit.add((7 + i * 6 + c, 1 + r))
    rng = random.Random(42)                       # same "noise" on every build
    parts = []
    for c in range(cols):
        for r in range(rows):
            x, y = ox + c * step, oy + r * step
            if (c, r) in lit:
                parts.append(cell(x, y, size, t["cells"][4], 0.9 + (c - 7) * 0.045 + r * 0.02))
            else:
                level = rng.choices([0, 1, 2], weights=[78, 16, 6])[0]
                parts.append(cell(x, y, size, t["cells"][level], rng.uniform(0, 0.7)))
    ty = oy + rows * step + 44
    parts.append(text(W // 2, ty, p["title"], t["ink"], 26, 2.5, weight=700, anchor="middle"))
    parts.append(text(W // 2, ty + 30, p["tagline"], t["muted"], 16, 2.8, anchor="middle"))
    parts.append(text(W // 2, ty + 56, p["meta"], t["cells"][3], 14, 3.1, family=MONO, anchor="middle"))
    h = ty + 84
    return svg(h, card(h, t) + "".join(parts))


def about(p, t):
    """Career timeline styled as `git log --graph`."""
    items = p["about"]
    top, row = 92, 46
    h = top + len(items) * row + 10
    accent = t["cells"][3]
    parts = [
        f'<rect class="c" x="36" y="34" width="12" height="12" rx="2" fill="{accent}" style="animation-delay:0s"/>',
        text(58, 45, "about", t["ink"], 16, 0, family=MONO, weight=700),
        text(118, 45, "git log --graph --oneline", t["muted"], 14, 0.1, family=MONO),
    ]
    x0 = 48
    line_end = top + (len(items) - 1) * row
    parts.append(f'<line class="t" x1="{x0}" y1="{top}" x2="{x0}" y2="{line_end}" '
                 f'stroke="{accent}" stroke-width="2" style="animation-delay:.3s"/>')
    for i, (when, ref, msg) in enumerate(items):
        y = top + i * row
        d = 0.5 + i * 0.35
        parts.append(cell(x0 - 7, y - 7, 14, accent if i else t["cells"][4], d))
        parts.append(text(76, y + 5, when, t["muted"], 14, d, family=MONO))
        x = 160
        if ref:
            parts.append(text(x, y + 5, ref, accent, 14, d, family=MONO, weight=700))
            x += 9 * len(ref) + 14
        parts.append(text(x, y + 5, msg, t["ink"], 14, d + 0.1, family=MONO))
    return svg(h, card(h, t) + "".join(parts))


if __name__ == "__main__":
    profile = json.load(open("profile.json", encoding="utf-8"))
    for mode, theme in THEMES.items():
        for name, build in (("header", header), ("about", about)):
            with open(f"assets/{name}-{mode}.svg", "w", encoding="utf-8") as f:
                f.write(build(profile, theme))
    print("wrote assets/header-*.svg and assets/about-*.svg")
