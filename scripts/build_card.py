"""Build the terminal-style profile card (light + dark SVG) for the GitHub profile README.

Edit PROFILE below, then run:  python scripts/build_card.py
Stats are pulled from the GitHub API when GITHUB_TOKEN is set (the daily workflow does this);
otherwise the fallback numbers in PROFILE are used.
"""
import json
import os
import urllib.request
from html import escape
from pathlib import Path

import unicodedata

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent

PROFILE = {
    "login": "edenede19",
    "window_title": "EDEN / PROFILE.SH",
    "fields": [
        ("Name", "Eden"),
        ("Focus", "AI × VC · Claude skills"),
        ("Workflow", "Claude Code"),
    ],
    "projects": [
        ("Early AI Valuation", "pre-NDA AI pricing"),
        ("Valuation → ARR", "implied revenue curve"),
        ("八字全书", "BaZi classics skill"),
    ],
    "connect": [
        ("X", "@Edenede519"),
    ],
    "caption": "PRICE THE FUTURE · READ THE STARS",
    "fallback_stats": {"repos": 2, "stars": 1, "followers": 0},
}

# ASCII art settings
COLS, ROWS = 92, 54
CHAR_W, LINE_H, ART_FONT = 4.0, 6.9, 7.0
RAMP = " .'`:-=+*#%@"
COLOR_RAMP = ".:-=+*#%@@"  # colour mode: always draw a glyph so the colours carry the picture
CROP = (0.0, 0.0, 1.0, 1.0)
ART_MONO = os.environ.get("ART_MONO", "0") == "1"  # True = black-and-white ASCII art  # left, top, right, bottom as fractions of the avatar

W, H = 1000, 580
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

THEMES = {
    "light": {
        "bg": "#ffffff", "border": "#d0d7de", "muted": "#8c959f", "text": "#24292f",
        "key": "#bc4c00", "accent": "#0969da", "rule": "#d8dee4", "art_dark_is_dense": True,
    },
    "dark": {
        "bg": "#0d1117", "border": "#30363d", "muted": "#6e7681", "text": "#e6edf3",
        "key": "#ffa657", "accent": "#58a6ff", "rule": "#21262d", "art_dark_is_dense": False,
    },
}


def fetch_stats():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        return PROFILE["fallback_stats"]
    def get(url):
        req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}",
                                                   "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r)
    try:
        user = get(f"https://api.github.com/users/{PROFILE['login']}")
        repos = get(f"https://api.github.com/users/{PROFILE['login']}/repos?per_page=100&type=owner")
        return {
            "repos": user["public_repos"],
            "stars": sum(r["stargazers_count"] for r in repos if not r.get("fork")),
            "followers": user["followers"],
        }
    except Exception as e:  # keep the card building even if the API hiccups
        print("stats fetch failed, using fallback:", e)
        return PROFILE["fallback_stats"]


def ascii_cells(dense_dark):
    img = Image.open(ROOT / "assets" / "avatar.jpg").convert("RGB")
    w, h = img.size
    img = img.crop(tuple(int(v * s) for v, s in zip(CROP, (w, h, w, h))))
    img = ImageEnhance.Color(img).enhance(1.8)
    img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=160, threshold=2))
    img = img.resize((COLS, ROWS), Image.LANCZOS)
    gray = ImageOps.autocontrast(img.convert("L"), cutoff=4)
    gray = gray.point(lambda v: int(255 * (v / 255) ** 0.85))
    cells = []
    for y in range(ROWS):
        row = []
        for x in range(COLS):
            v = gray.getpixel((x, y)) / 255
            d = 1 - v if dense_dark else v
            ramp = RAMP if ART_MONO else COLOR_RAMP
            ch = ramp[min(len(ramp) - 1, int(d * len(ramp)))]
            r, g, b = img.getpixel((x, y))
            if dense_dark:  # darken a little so colours read on white
                r, g, b = (int(c * 0.88) for c in (r, g, b))
            else:           # lift a little so colours read on black
                r, g, b = (int(c + (255 - c) * 0.15) for c in (r, g, b))
            if ART_MONO:
                row.append((ch, "#24292f" if dense_dark else "#d0d7de"))
            else:
                row.append((ch, f"#{r:02x}{g:02x}{b:02x}"))
        cells.append(row)
    return cells


def dotted(label, value, x, y, t, width=420, key_w=None):
    """`Label: ........ value` line with a dot leader."""
    key = f"{label}:"
    width_cols = sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in key)
    lead_chars = max(3, (key_w or 22) - width_cols)
    return (f'<text x="{x}" y="{y}" class="k">{escape(key)}'
            f'<tspan class="m"> {"." * lead_chars} </tspan>'
            f'<tspan class="v">{escape(value)}</tspan></text>')


def section(title, x, y, t, x_end=950):
    return (f'<text x="{x}" y="{y}" class="h">— {escape(title)}</text>'
            f'<line x1="{x + 34 + len(title) * 10.3:.0f}" y1="{y - 5}" x2="{x_end}" y2="{y - 5}" '
            f'stroke="{t["rule"]}" stroke-width="1"/>')


def build(theme_name, stats):
    t = THEMES[theme_name]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
           f'role="img" aria-label="{PROFILE["login"]} profile card">',
           f'<style>text{{font-family:{MONO};}}'
           f'.k{{fill:{t["key"]};font-size:17px;}} .v{{fill:{t["text"]};}} .m{{fill:{t["muted"]};}}'
           f'.h{{fill:{t["accent"]};font-size:17px;}} .a{{font-size:{ART_FONT}px;white-space:pre;}}'
           f'@keyframes fade{{from{{opacity:0}}to{{opacity:1}}}} .art{{animation:fade 1.6s ease-out both;}}'
           f'@keyframes blink{{50%{{opacity:0}}}} .cur{{animation:blink 1.1s step-end infinite;}}</style>',
           f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="14" fill="{t["bg"]}" stroke="{t["border"]}"/>']
    # window chrome
    for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")):
        out.append(f'<circle cx="{32 + i * 18}" cy="32" r="5.5" fill="{c}"/>')
    out.append(f'<text x="96" y="37" fill="{t["muted"]}" font-size="14" letter-spacing="1.5">'
               f'{escape(PROFILE["window_title"])}</text>')
    out.append(f'<line x1="24" y1="58" x2="{W - 24}" y2="58" stroke="{t["rule"]}"/>')

    # ascii art, one <text> per row, coloured per character
    ax, ay = 46, 128
    # the art always sits on a dark "screen": bright pixels = dense glyphs reads far clearer than the inverse
    pad = 10
    out.append(f'<rect x="{ax - pad}" y="{ay - LINE_H - pad + 2:.0f}" width="{COLS * CHAR_W + 2 * pad:.0f}" '
               f'height="{ROWS * LINE_H + 2 * pad:.0f}" rx="8" fill="#0d1117"/>')
    out.append('<g class="art">')
    for r, row in enumerate(ascii_cells(False)):
        spans = "".join(f'<tspan fill="{col}">{escape(ch)}</tspan>' for ch, col in row)
        out.append(f'<text class="a" x="{ax}" y="{ay + r * LINE_H:.1f}" xml:space="preserve" '
                   f'textLength="{COLS * CHAR_W:.0f}" lengthAdjust="spacingAndGlyphs">{spans}</text>')
    out.append('</g>')
    cap_y = ay + ROWS * LINE_H + 22
    out.append(f'<text x="{ax + COLS * CHAR_W / 2:.0f}" y="{cap_y:.0f}" text-anchor="middle" '
               f'fill="{t["muted"]}" font-size="12" letter-spacing="2.5">{escape(PROFILE["caption"])}</text>')

    # info column
    x, y = 450, 118
    handle = f'{PROFILE["login"]}@github'
    out.append(f'<text x="{x}" y="{y}" fill="{t["accent"]}" font-size="24" font-weight="700">'
               f'{escape(handle)}<tspan class="cur">_</tspan></text>')
    out.append(f'<line x1="{x + len(handle) * 14.6 + 30:.0f}" y1="{y - 8}" x2="950" y2="{y - 8}" stroke="{t["rule"]}"/>')
    y += 42
    for label, value in PROFILE["fields"]:
        out.append(dotted(label, value, x, y, t, key_w=14)); y += 32
    y += 14
    out.append(section("Projects", x, y, t)); y += 36
    for label, value in PROFILE["projects"]:
        out.append(dotted(label, value, x, y, t, key_w=22)); y += 30
    y += 14
    out.append(section("Connect", x, y, t)); y += 36
    for label, value in PROFILE["connect"]:
        out.append(dotted(label, value, x, y, t, key_w=14)); y += 30
    y += 14
    out.append(section("GitHub Stats", x, y, t)); y += 36
    sep = f'<tspan class="m">  |  </tspan>'
    out.append(f'<text x="{x}" y="{y}" class="k">Repos: <tspan class="v">{stats["repos"]}</tspan>{sep}'
               f'Stars: <tspan class="v">{stats["stars"]:,}</tspan>{sep}'
               f'Followers: <tspan class="v">{stats["followers"]:,}</tspan></text>')
    out.append('</svg>')
    return "\n".join(out)


if __name__ == "__main__":
    stats = fetch_stats()
    for name in THEMES:
        (ROOT / "assets" / f"card-{name}.svg").write_text(build(name, stats), encoding="utf-8")
    print("built cards with", stats)
