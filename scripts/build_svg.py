"""Builds the animated profile SVGs in assets/ from profile.json.

Run from the repo root:  python scripts/build_svg.py
Standard library only. When GITHUB_TOKEN is set (as in the daily workflow),
stats and languages are read live from GitHub; otherwise profile.json is used.
"""
import json
import os
import random
import urllib.request
from html import escape

THEMES = {
    "dark": {
        "bg": "#0d1117", "panel": "#161b22", "border": "#30363d", "ink": "#f0f6fc", "muted": "#8b949e",
        "cells": ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"],
    },
    "light": {
        "bg": "#ffffff", "panel": "#f6f8fa", "border": "#d0d7de", "ink": "#1f2328", "muted": "#59636e",
        "cells": ["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
    },
}
PHOTO = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]  # portrait always on a dark tile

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
.b{transform-box:fill-box;transform-origin:left;transform:scaleX(0);animation:grow 1.2s ease-out forwards}
@keyframes pop{from{opacity:0;transform:scale(.2)}to{opacity:1;transform:scale(1)}}
@keyframes fade{to{opacity:1}}
@keyframes grow{to{transform:scaleX(1)}}
@media (prefers-reduced-motion: reduce){.c,.t{animation:none;opacity:1}.b{animation:none;transform:none}}
"""
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,Consolas,'Liberation Mono',Menlo,monospace"
W = 960


def svg(h, body, w=W):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}"><style>{CSS}</style>{body}</svg>\n')


def card(h, t, w=W):
    return (f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="20" '
            f'fill="{t["bg"]}" stroke="{t["border"]}"/>')


def cell(x, y, size, fill, delay, rx=3):
    return (f'<rect class="c" x="{x}" y="{y}" width="{size}" height="{size}" rx="{rx}" '
            f'fill="{fill}" style="animation-delay:{delay:.2f}s"/>')


def text(x, y, s, fill, size, delay, family=SANS, weight=400, anchor="start"):
    return (f'<text class="t" x="{x}" y="{y}" fill="{fill}" font-family="{family}" '
            f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" '
            f'xml:space="preserve" style="animation-delay:{delay:.2f}s">{escape(str(s))}</text>')


def heading(t, label, command, x=36, y=45):
    accent = t["cells"][3]
    return (f'<rect class="c" x="{x}" y="{y - 11}" width="12" height="12" rx="2" fill="{accent}" style="animation-delay:0s"/>'
            + text(x + 22, y, label, t["ink"], 16, 0, family=MONO, weight=700)
            + text(x + 32 + 9.6 * len(label), y, command, t["muted"], 14, 0.1, family=MONO))


def portrait(x, y, pitch=6):
    """Pixel photo from assets/portrait.txt, developing top to bottom."""
    rows = [line.strip() for line in open("assets/portrait.txt") if line.strip()]
    w, h = len(rows[0]) * pitch, len(rows) * pitch
    size = pitch - 1
    parts = [
        f'<defs><pattern id="g" width="{pitch}" height="{pitch}" patternUnits="userSpaceOnUse">'
        f'<rect width="{size}" height="{size}" rx="1" fill="{PHOTO[0]}"/></pattern></defs>',
        f'<rect x="{x - 12}" y="{y - 12}" width="{w + 23}" height="{h + 23}" rx="14" fill="#0d1117"/>',
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#g)"/>',
    ]
    for r, line in enumerate(rows):
        cells = "".join(
            f'<rect x="{x + c * pitch}" y="{y + r * pitch}" width="{size}" height="{size}" rx="1" fill="{PHOTO[int(v)]}"/>'
            for c, v in enumerate(line) if v != "0")
        if cells:
            parts.append(f'<g class="t" style="animation-delay:{0.2 + r * 0.03:.2f}s">{cells}</g>')
    return "".join(parts), w, h


def header(p, t):
    """Pixel photo on the left, name in contribution squares on the right."""
    px, py = 48, 48
    photo, pw, ph = portrait(px, py)
    h = ph + py * 2
    left = px + pw + 52                           # start of the right column
    word = p["name"].upper()
    cols, rows = len(word) * 6 + 3, 9
    step = (W - 40 - left) // cols
    size = step - 4
    oy = py + 8
    lit = {(2 + i * 6 + c, 1 + r)
           for i, ch in enumerate(word)
           for r, line in enumerate(FONT[ch])
           for c, bit in enumerate(line) if bit == "1"}
    rng = random.Random(42)                       # same "noise" on every build
    parts = [photo]
    for c in range(cols):
        for r in range(rows):
            x, y = left + c * step, oy + r * step
            if (c, r) in lit:
                parts.append(cell(x, y, size, t["cells"][4], 1.6 + c * 0.04 + r * 0.02))
            else:
                level = rng.choices([0, 1], weights=[88, 12])[0]
                parts.append(cell(x, y, size, t["cells"][level], 1.0 + rng.uniform(0, 0.6)))
    ty = oy + rows * step + 46
    parts.append(text(left, ty, p["title"], t["ink"], 30, 3.0, weight=700))
    parts.append(text(left, ty + 32, p["tagline"], t["muted"], 16, 3.2))
    for i, line in enumerate(p["meta"]):
        y = ty + 72 + i * 28
        parts.append(cell(left, y - 11, 12, t["cells"][3], 3.5 + i * 0.15, rx=2))
        parts.append(text(left + 22, y, line, t["ink"], 15, 3.5 + i * 0.15, family=MONO))
    return svg(h, card(h, t) + "".join(parts))


def about(p, t):
    """Career timeline styled as `git log --graph`."""
    items = p["about"]
    top, row = 92, 46
    h = top + len(items) * row + 10
    accent = t["cells"][3]
    parts = [heading(t, "about", "git log --graph --oneline")]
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


def stack(p, t):
    """`ls ~/stack` output: one folder per line, tools as chips."""
    groups = p["stack"]
    total = sum(len(items) for _, items in groups)
    parts = [heading(t, "stack", "ls ~/stack | wc -l"),
             text(W - 36, 45, total, t["cells"][3], 16, 0.2, family=MONO, weight=700, anchor="end")]
    y, d = 92, 0.3
    for name, items in groups:
        parts.append(text(36, y + 5, name + "/", t["muted"], 14, d, family=MONO))
        x = 170
        for item in items:
            w = int(len(item) * 8.4) + 22
            if x + w > W - 36:
                x, y = 170, y + 38
            parts.append(f'<g class="t" style="animation-delay:{d:.2f}s">'
                         f'<rect x="{x}" y="{y - 14}" width="{w}" height="28" rx="7" fill="{t["panel"]}" stroke="{t["border"]}"/>'
                         f'<rect x="{x + 9}" y="{y - 3}" width="6" height="6" rx="1" fill="{t["cells"][3]}"/></g>')
            parts.append(text(x + 20, y + 5, item, t["ink"], 13, d, family=MONO))
            x += w + 8
            d += 0.04
        y += 46
    h = y - 4
    return svg(h, card(h, t) + "".join(parts))


def stats(p, t):
    """Numbers as growing square bars, languages as a 10x10 square grid."""
    s = p["stats"]
    rows = [("contributions", s["contributions"], "last year"),
            ("public repos", s["repos"], "not forks"),
            ("languages", len(p["languages"]), "primary, by repo")]
    parts = [heading(t, "stats", f"gh api users/{p['login']}")]
    accent = t["cells"][3]
    for i, (label, value, note) in enumerate(rows):
        y = 100 + i * 62
        d = 0.3 + i * 0.25
        parts.append(text(36, y, label, t["muted"], 13, d, family=MONO))
        parts.append(text(36, y + 30, value, t["ink"], 26, d, weight=700))
        parts.append(text(36 + 16 * len(str(value)) + 12, y + 30, note, t["muted"], 13, d))
    # language grid
    langs = p["languages"]
    total = sum(n for _, n, _ in langs)
    shares = [n * 100 / total for _, n, _ in langs]
    counts = [int(v) for v in shares]
    for i in sorted(range(len(langs)), key=lambda i: shares[i] - counts[i], reverse=True)[:100 - sum(counts)]:
        counts[i] += 1
    colors = [c for (_, _, c), n in zip(langs, counts) for _ in range(n)]
    gx, gy, step = 400, 76, 19
    for k, color in enumerate(colors):
        r, c = divmod(k, 10)
        parts.append(cell(gx + c * step, gy + r * step, 16, color, 0.4 + k * 0.012))
    lx = gx + 10 * step + 30
    for i, ((name, n, color), share) in enumerate(zip(langs, counts)):
        y = gy + 12 + i * 23
        d = 0.6 + i * 0.1
        parts.append(cell(lx, y - 10, 11, color, d, rx=2))
        parts.append(text(lx + 20, y, name, t["ink"], 13, d, family=MONO))
        parts.append(text(W - 36, y, f"{share}%", t["muted"], 13, d, family=MONO, anchor="end"))
    h = gy + 10 * step + 34
    return svg(h, card(h, t) + "".join(parts))


def project(pr, t):
    """One project card, half width."""
    w, h = 470, 210
    parts = [heading(t, "repo", pr["repo"], x=28, y=42)]
    parts.append(text(28, 86, pr["title"], t["ink"], 20, 0.2, weight=700))
    for i, line in enumerate(pr["desc"]):
        parts.append(text(28, 116 + i * 21, line, t["muted"], 14, 0.3 + i * 0.05))
    y = 182
    name, color = pr["lang"]
    parts.append(f'<circle class="t" cx="34" cy="{y - 4}" r="6" fill="{color}" style="animation-delay:.5s"/>')
    parts.append(text(46, y, name, t["ink"], 13, 0.5, family=MONO))
    x = 58 + len(name) * 8
    for tag in pr["tags"]:
        tw = int(len(tag) * 7.8) + 16
        parts.append(f'<rect class="t" x="{x}" y="{y - 16}" width="{tw}" height="22" rx="11" '
                     f'fill="{t["panel"]}" stroke="{t["border"]}" style="animation-delay:.6s"/>')
        parts.append(text(x + tw / 2, y, tag, t["cells"][3], 12, 0.6, family=MONO, anchor="middle"))
        x += tw + 6
    return svg(h, card(h, t, w) + "".join(parts), w)


def live(p):
    """Replace stats and languages with live numbers when a token is available."""
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        return
    query = """query($login:String!){user(login:$login){followers{totalCount}
      contributionsCollection{contributionCalendar{totalContributions}}
      repositories(ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,first:100){
        totalCount nodes{primaryLanguage{name color}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": p["login"]}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    try:
        user = json.load(urllib.request.urlopen(req, timeout=30))["data"]["user"]
    except Exception as e:                        # keep the last known numbers
        print("live stats unavailable:", e)
        return
    repos = user["repositories"]
    p["stats"] = {"contributions": user["contributionsCollection"]["contributionCalendar"]["totalContributions"],
                  "repos": repos["totalCount"], "followers": user["followers"]["totalCount"]}
    counts = {}
    for node in repos["nodes"]:
        lang = node["primaryLanguage"]
        if lang:
            n, _ = counts.get(lang["name"], (0, lang["color"] or "#8b949e"))
            counts[lang["name"]] = (n + 1, lang["color"] or "#8b949e")
    langs = sorted(([k, n, c] for k, (n, c) in counts.items()), key=lambda x: -x[1])
    if len(langs) > 8:                            # fold the long tail into "other"
        rest = sum(n for _, n, _ in langs[7:])
        langs = langs[:7] + [["other", rest, "#8b949e"]]
    p["languages"] = langs


if __name__ == "__main__":
    profile = json.load(open("profile.json", encoding="utf-8"))
    live(profile)
    for mode, theme in THEMES.items():
        for name, build in (("header", header), ("about", about), ("stack", stack), ("stats", stats)):
            with open(f"assets/{name}-{mode}.svg", "w", encoding="utf-8") as f:
                f.write(build(profile, theme))
        for pr in profile["projects"]:
            with open(f"assets/project-{pr['slug']}-{mode}.svg", "w", encoding="utf-8") as f:
                f.write(project(pr, theme))
    print("wrote assets/*.svg")
