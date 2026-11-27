#!/usr/bin/env python3
"""Generate the tiled pixel-art SVG scenes used in README.md.

Each scene is drawn on a small logical grid (W x H "pixels"), then emitted as
an SVG whose viewBox is that grid, so every tile is an integer-aligned <rect>.
Animation is pure CSS inside the SVG: GitHub serves README images through
<img>, which plays CSS animations but runs no scripts and receives no clicks.
The click-to-advance part lives in README.md as nested <details> elements.

Run:  python3 scripts/build_scenes.py   (writes assets/scene-*.svg)
"""
from __future__ import annotations

import math
import random
from collections import defaultdict
from pathlib import Path

# ---- content you will probably want to edit --------------------------------
NAME = "JASVAL"
TAGLINE = "IOS ENGINEER - SWIFT"
DAY_CAPTION = "BY DAY: WORKING AT MOTORWAY"
NIGHT_CAPTION = "BY NIGHT: BUILDING ALTIPLANE"
# -----------------------------------------------------------------------------

W, H, SCALE = 160, 60, 5
OUT = Path(__file__).resolve().parent.parent / "assets"

# 3x5 bitmap font, one string per glyph, rows separated by spaces. Text is
# drawn as tiles because an SVG loaded via <img> cannot fetch web fonts.
FONT = {k: v.replace(" ", "") for k, v in {
    'A': '.#. #.# ### #.# #.#', 'B': '##. #.# ##. #.# ##.', 'C': '.## #.. #.. #.. .##',
    'D': '##. #.# #.# #.# ##.', 'E': '### #.. ##. #.. ###', 'F': '### #.. ##. #.. #..',
    'G': '.## #.. #.# #.# .##', 'H': '#.# #.# ### #.# #.#', 'I': '### .#. .#. .#. ###',
    'J': '..# ..# ..# #.# .#.', 'K': '#.# #.# ##. #.# #.#', 'L': '#.. #.. #.. #.. ###',
    'M': '#.# ### ### #.# #.#', 'N': '##. #.# #.# #.# #.#', 'O': '.#. #.# #.# #.# .#.',
    'P': '##. #.# ##. #.. #..', 'Q': '.#. #.# #.# ##. .##', 'R': '##. #.# ##. #.# #.#',
    'S': '.## #.. .#. ..# ##.', 'T': '### .#. .#. .#. .#.', 'U': '#.# #.# #.# #.# ###',
    'V': '#.# #.# #.# .#. .#.', 'W': '#.# #.# ### ### #.#', 'X': '#.# #.# .#. #.# #.#',
    'Y': '#.# #.# .#. .#. .#.', 'Z': '### ..# .#. #.. ###', '0': '### #.# #.# #.# ###',
    '1': '.#. ##. .#. .#. ###', '2': '##. ..# .#. #.. ###', '3': '##. ..# .#. ..# ##.',
    '4': '#.# #.# ### ..# ..#', '5': '### #.. ##. ..# ##.', '6': '.## #.. ### #.# ###',
    '7': '### ..# .#. .#. .#.', '8': '### #.# ### #.# ###', '9': '### #.# ### ..# ##.',
    ' ': '... ... ... ... ...', ',': '... ... ... .#. #..', '.': '... ... ... ... .#.',
    "'": '.#. .#. ... ... ...', ':': '... .#. ... .#. ...', '!': '.#. .#. .#. ... .#.',
    '/': '..# ..# .#. #.. #..', '-': '... ... ### ... ...', '@': '### #.# #.# #.. .##',
    '>': '#.. .#. ..# .#. #..', '<': '..# .#. #.. .#. ..#', '_': '... ... ... ... ###',
}.items()}
assert all(len(g) == 15 for g in FONT.values()), "glyphs must be 3x5"


class Canvas:
    """Ordered layers of tiles. A layer may carry a CSS class and inline style
    so it can be animated as one <g>."""

    def __init__(self) -> None:
        self.layers: list[tuple[str, str, dict[tuple[int, int], str]]] = []
        self.css: list[str] = []

    def layer(self, cls: str = "", style: str = "") -> dict[tuple[int, int], str]:
        px: dict[tuple[int, int], str] = {}
        self.layers.append((cls, style, px))
        return px

    # -- drawing helpers ------------------------------------------------------
    @staticmethod
    def rect(px, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                px[(xx, yy)] = color

    @staticmethod
    def sprite(px, x, y, rows, palette):
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch in palette:
                    px[(x + dx, y + dy)] = palette[ch]

    def text(self, s, x, y, color, scale=1, px=None, per_glyph_cls="", delay0=0.0, step=0.0):
        """Draw text into `px` (or a new layer). With per_glyph_cls each glyph
        gets its own layer with a staggered animation-delay (typewriter)."""
        if px is None and not per_glyph_cls:
            px = self.layer()
        for i, ch in enumerate(s.upper()):
            target = px
            if per_glyph_cls:
                target = self.layer(per_glyph_cls, f"animation-delay:{delay0 + i * step:.2f}s")
            gx = x + i * 4 * scale
            for cell, on in enumerate(FONT.get(ch, FONT[" "])):
                if on == "#":
                    cx, cy = cell % 3, cell // 3
                    self.rect(target, gx + cx * scale, y + cy * scale, scale, scale, color)

    @staticmethod
    def text_width(s, scale=1):
        return (len(s) * 4 - 1) * scale

    # -- output ---------------------------------------------------------------
    @staticmethod
    def _rects(px):
        """Merge tiles into horizontal runs per colour, then stack identical
        runs vertically. Keeps files small without changing the picture."""
        runs = defaultdict(list)  # (x, w, color) -> [y...]
        for y in sorted({p[1] for p in px}):
            row = sorted((x, c) for (x, yy), c in px.items() if yy == y)
            i = 0
            while i < len(row):
                x0, c = row[i]
                j = i
                while j + 1 < len(row) and row[j + 1] == (row[j][0] + 1, c):
                    j += 1
                runs[(x0, j - i + 1, c)].append(y)
                i = j + 1
        out = []
        for (x, w, c), ys in runs.items():
            ys.sort()
            start = prev = ys[0]
            for y in ys[1:] + [None]:
                if y is not None and y == prev + 1:
                    prev = y
                    continue
                out.append(f'<rect x="{x}" y="{start}" width="{w}" height="{prev - start + 1}" fill="{c}"/>')
                if y is not None:
                    start = prev = y
        return "".join(out)

    def svg(self, title):
        body = []
        for cls, style, px in self.layers:
            if not px:
                continue
            attrs = (f' class="{cls}"' if cls else "") + (f' style="{style}"' if style else "")
            body.append(f"<g{attrs}>{self._rects(px)}</g>")
        css = "".join(self.css) + (
            # Respect reduced-motion users: stop everything, and make sure
            # elements that only appear via animation are visible.
            "@media (prefers-reduced-motion:reduce){*{animation:none!important}.ty,.late{opacity:1!important}}"
        )
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
            f'width="{W * SCALE}" height="{H * SCALE}" shape-rendering="crispEdges" '
            f'role="img" aria-label="{title}"><title>{title}</title>'
            f"<style>{css}</style>{''.join(body)}</svg>\n"
        )


def dither_bands(c: Canvas, px, y0, y1, colors):
    """Vertical gradient using hard bands with a checkerboard row between
    them, the usual way pixel art fakes a gradient."""
    n = len(colors)
    for y in range(y0, y1):
        t = (y - y0) / (y1 - y0) * (n - 1)
        i, f = int(t), t - int(t)
        for x in range(W):
            if i + 1 < n and 0.4 < f < 0.6 and (x + y) % 2 == 0:
                px[(x, y)] = colors[i + 1]
            else:
                px[(x, y)] = colors[min(i + (1 if f >= 0.6 else 0), n - 1)]


def caption(c: Canvas, s, fg="#e6edf3", bg="#0d1117", y0=53):
    strip = c.layer()
    c.rect(strip, 0, y0, W, H - y0, bg)
    c.text(s, (W - c.text_width(s)) // 2, y0 + 1, fg, px=strip)


# ----------------------------------------------------------------------------
def scene_intro() -> str:
    c = Canvas()
    c.css.append(
        ".ty{opacity:0;animation:on .01s steps(1,end) forwards}"
        "@keyframes on{to{opacity:1}}"
        ".blink{animation:blink 1s steps(1,end) infinite}"
        "@keyframes blink{50%{opacity:0}}"
        # Hidden until its delay, then blinks. One animation with explicit
        # keyframes: two animations on the same property would not combine.
        ".late{opacity:0;animation:pulse 1.2s steps(1,end) infinite}"
        "@keyframes pulse{0%{opacity:1}50%{opacity:0}}"
    )
    bg = c.layer()
    c.rect(bg, 0, 0, W, H, "#0d1117")
    for y in range(0, H, 3):  # faint CRT scanlines
        c.rect(bg, 0, y, W, 1, "#111821")
    frame = c.layer()
    for x in range(W):
        frame[(x, 0)] = frame[(x, H - 1)] = "#30363d"
    for y in range(H):
        frame[(0, y)] = frame[(W - 1, y)] = "#30363d"

    line1 = f"HI, I'M {NAME}"
    x1 = (W - c.text_width(line1, 2)) // 2
    step = 0.09
    c.text(line1, x1, 12, "#7ee787", scale=2, per_glyph_cls="ty", delay0=0.4, step=step)
    t_end = 0.4 + len(line1) * step

    cur = c.layer("blink")
    c.rect(cur, x1 + c.text_width(line1, 2) + 3, 12, 4, 10, "#7ee787")

    c.text(TAGLINE, (W - c.text_width(TAGLINE)) // 2, 30, "#8b949e",
           per_glyph_cls="ty", delay0=t_end + 0.3, step=0.03)

    prompt = "> PRESS START BELOW <"
    px_x = (W - c.text_width(prompt)) // 2
    start = c.layer("late", f"animation-delay:{t_end + 1.4:.2f}s")
    c.text(prompt, px_x, 45, "#f0c674", px=start)
    return c.svg(f"Hi, I'm {NAME}. Press start below.")


# ----------------------------------------------------------------------------
CAR = [
    "..bbbbbb....",
    ".bwwbwwwb...",
    "rbbbbbbbbbbl",
    "bbbbbbbbbbbb",
    ".oo......oo.",
]
VAN = [
    "bbbbbbbbbb....",
    "bbbbbbbbbbww..",
    "rbbbbbbbbbbbbl",
    "bbbbbbbbbbbbbb",
    ".oo.......oo..",
]


def scene_motorway() -> str:
    c = Canvas()
    sky = c.layer()
    dither_bands(c, sky, 0, 34, ["#5fa8e8", "#7dbbee", "#a9d4f5"])

    sun = c.layer()
    for y in range(-5, 6):
        for x in range(-5, 6):
            if x * x + y * y <= 22:
                sun[(140 + x, 8 + y)] = "#ffe27a" if x * x + y * y < 12 else "#ffd04a"

    # Clouds drift right-to-left across the full width and wrap.
    c.css.append("@keyframes drift{from{transform:translateX(0)}to{transform:translateX(-%dpx)}}" % W)
    for i, (cx, cy, speed) in enumerate([(20, 6, 70), (95, 12, 95), (60, 3, 120)]):
        cl = c.layer("cl%d" % i)
        c.css.append(".cl%d{animation:drift %ds steps(%d) infinite}" % (i, speed, W))
        for dx in (0, W):  # duplicate one screen over so the loop is seamless
            c.rect(cl, cx + dx, cy + 1, 14, 2, "#ffffff")
            c.rect(cl, cx + dx + 3, cy, 7, 1, "#ffffff")
            c.rect(cl, cx + dx + 2, cy + 3, 10, 1, "#e3eef8")

    hills = c.layer()
    for x in range(W):
        top = int(27 + 2.5 * math.sin(x / 13) + 1.5 * math.sin(x / 5.3))
        for y in range(top, 33):
            hills[(x, y)] = "#4f9a4a" if y - top > 1 else "#6cb35c"

    # Blue roadside sign (side view, so a sign on posts rather than a gantry).
    sign = c.layer()
    c.rect(sign, 61, 16, 2, 17, "#8b949e")
    c.rect(sign, 97, 16, 2, 17, "#8b949e")
    c.rect(sign, 54, 4, 52, 16, "#ffffff")
    c.rect(sign, 55, 5, 50, 14, "#1f5fbf")
    c.text("MOTORWAY", 80 - c.text_width("MOTORWAY") // 2, 7, "#ffffff", px=sign)
    c.text("-->", 80 - c.text_width("-->") // 2, 13, "#ffffff", px=sign)

    barrier = c.layer()
    c.rect(barrier, 0, 32, W, 2, "#9aa4ae")
    for x in range(2, W, 8):
        barrier[(x, 33)] = "#5b636b"

    road = c.layer()
    c.rect(road, 0, 34, W, 19, "#3b3f45")
    c.rect(road, 0, 34, W, 1, "#d9d9d9")
    c.rect(road, 0, 52, W, 1, "#d9d9d9")
    for y in (40, 46):
        for x in range(0, W, 10):
            c.rect(road, x, y, 5, 1, "#e8e8e8")

    # Traffic: each vehicle is its own layer looping across the screen.
    # steps(n) where n is the travel distance keeps motion on whole tiles.
    vehicles = [  # sprite, lane_y, body colour, seconds per pass, start offset
        (CAR, 35, "#e5534b", 7, 0.0),
        (VAN, 35, "#f0f0f0", 7, 0.55),
        (CAR, 41, "#2f81f7", 5, 0.2),
        (CAR, 41, "#d29922", 5, 0.7),
        (CAR, 47, "#8957e5", 4, 0.1),
        (VAN, 47, "#3fb950", 4, 0.6),
    ]
    dist = W + 16
    c.css.append("@keyframes drive{from{transform:translateX(-16px)}to{transform:translateX(%dpx)}}" % W)
    for i, (spr, ly, col, secs, off) in enumerate(vehicles):
        v = c.layer("v%d" % i)
        c.css.append(
            ".v%d{animation:drive %ss steps(%d) infinite;animation-delay:-%.2fs}"
            % (i, secs, dist, off * secs)
        )
        c.sprite(v, 0, ly, spr, {"b": col, "w": "#9fd6ff", "o": "#111", "l": "#fff3b0", "r": "#ff4d4d"})

    caption(c, DAY_CAPTION, fg="#ffffff", bg="#1f5fbf")
    return c.svg("Daytime: traffic on a motorway. " + DAY_CAPTION.capitalize())


# ----------------------------------------------------------------------------
def scene_altiplane() -> str:
    rnd = random.Random(7)  # fixed seed: regenerating gives the same sky
    c = Canvas()
    sky = c.layer()
    dither_bands(c, sky, 0, 46, ["#070b1f", "#0e1534", "#18234f", "#2a2f63"])

    c.css.append(
        "@keyframes tw{0%,100%{opacity:1}50%{opacity:.15}}"
        "@keyframes flick{0%,100%{opacity:1}48%{opacity:1}50%{opacity:.35}52%{opacity:1}}"
        "@keyframes bob{to{transform:translateY(-12px)}}"
        "@keyframes shoot{0%,88%{transform:translate(0,0);opacity:0}89%{opacity:1}"
        "100%{transform:translate(-60px,30px);opacity:0}}"
        "@keyframes blink{50%{opacity:0}}"
    )
    # Stars split into a few groups with different phases so twinkling looks random.
    groups = [c.layer("s%d" % g) for g in range(4)]
    for g in range(4):
        c.css.append(".s%d{animation:tw %.1fs steps(3) infinite;animation-delay:-%.1fs}" % (g, 2.4 + g * 0.7, g * 0.9))
    for _ in range(70):
        x, y = rnd.randrange(W), rnd.randrange(0, 30)
        groups[rnd.randrange(4)][(x, y)] = rnd.choice(["#ffffff", "#c9d1ff", "#ffeab0"])

    shoot = c.layer("sh")
    c.css.append(".sh{animation:shoot 9s linear infinite;animation-delay:2s;opacity:0}")
    for i in range(6):
        shoot[(110 + i, 4 - i // 2)] = "#ffffff" if i == 0 else "#8fa0ff"

    moon = c.layer()
    for y in range(-5, 6):
        for x in range(-5, 6):
            if x * x + y * y <= 25 and (x + 2) ** 2 + (y - 1) ** 2 > 16:
                moon[(24 + x, 9 + y)] = "#f2efd8"

    # Two mountain ridges: far (lighter, snow caps) and near (darker).
    far, near = c.layer(), c.layer()
    for x in range(W):
        ridge = 26 + 7 * math.sin(x / 17 + 1) + 3 * math.sin(x / 6.1)
        top = int(ridge)
        for y in range(top, 46):
            far[(x, y)] = "#e6ebff" if y < 25 and y - top < 2 else "#2c3570"
        ridge2 = 36 + 4 * math.sin(x / 11 + 3) + 2 * math.sin(x / 4.3)
        for y in range(int(ridge2), 46):
            near[(x, y)] = "#1b2150"

    ground = c.layer()
    c.rect(ground, 0, 46, W, 7, "#2a2036")
    for x in range(0, W, 5):
        ground[(x + (x // 5) % 3, 48 + (x // 5) % 3)] = "#3a2d4a"

    # The building: two finished floors with windows, an unfinished top floor.
    bld = c.layer()
    bx, by, bw = 92, 30, 26
    c.rect(bld, bx, by + 6, bw, 46 - by - 6, "#3a2f52")
    c.rect(bld, bx - 1, by + 6, bw + 2, 1, "#4b3f69")
    for col in range(bx, bx + bw + 1, 6):           # scaffold on the top floor
        c.rect(bld, col, by, 1, 6, "#6e6a86")
    c.rect(bld, bx, by, bw + 1, 1, "#6e6a86")
    c.rect(bld, bx, by + 3, bw + 1, 1, "#6e6a86")
    c.rect(bld, bx + 11, 42, 4, 4, "#1a1428")      # door
    lit = c.layer()
    dark = c.layer()
    flick = c.layer("fl")
    c.css.append(".fl{animation:flick 5s steps(1) infinite}")
    windows = [(bx + 3 + i * 6, row) for row in (33 + 6 - 1, 33 + 6 + 3) for i in range(4)]
    for n, (wx, wy) in enumerate(windows):
        target = flick if n == 5 else (lit if n in (1, 2, 6) else dark)
        c.rect(target, wx, wy, 3, 2, "#ffd27a" if target is not dark else "#241d36")

    # Tower crane lifting a block to the top floor.
    crane = c.layer()
    mx = 126
    for y in range(12, 46):
        crane[(mx, y)] = crane[(mx + 2, y)] = "#d29922"
        if y % 3 == 0:
            crane[(mx + 1, y)] = "#d29922"
    c.rect(crane, 98, 11, 42, 1, "#d29922")
    for x in range(98, 140, 3):
        crane[(x, 10)] = "#d29922"
    c.rect(crane, 134, 12, 5, 3, "#6e6a86")          # counterweight
    c.rect(crane, mx - 1, 8, 5, 3, "#d29922")         # cab
    beacon = c.layer("bc")
    c.css.append(".bc{animation:blink 1.4s steps(1) infinite}")
    beacon[(mx + 1, 7)] = "#ff4d4d"
    # The block rises 12 tiles while the cable shortens by the same amount.
    # Both use the same duration and steps(12) so they stay in lock-step;
    # the cable scales from its top edge (transform-box:fill-box).
    hook_x, rise = 104, 12
    c.css.append(
        "@keyframes reel{from{transform:scaleY(1)}to{transform:scaleY(%.4f)}}"
        ".cable{transform-box:fill-box;transform-origin:top;animation:reel 4s steps(%d) infinite alternate}"
        ".lift{animation:bob 4s steps(%d) infinite alternate}" % (1 / (rise + 1), rise, rise)
    )
    cable = c.layer("cable")
    c.rect(cable, hook_x, 12, 1, rise + 1, "#9aa4ae")
    lift = c.layer("lift")
    c.rect(lift, hook_x - 3, 25, 7, 4, "#7a5c9e")     # the block being lifted
    c.rect(lift, hook_x - 3, 25, 7, 1, "#9b7bc4")

    caption(c, NIGHT_CAPTION, fg="#ffd27a", bg="#070b1f")
    return c.svg("Night on the altiplano: a building going up under the stars. " + NIGHT_CAPTION.capitalize())


def main() -> None:
    OUT.mkdir(exist_ok=True)
    for name, fn in [("scene-1-intro", scene_intro), ("scene-2-motorway", scene_motorway),
                     ("scene-3-altiplane", scene_altiplane)]:
        path = OUT / f"{name}.svg"
        path.write_text(fn())
        print(f"{path.relative_to(OUT.parent)}  {path.stat().st_size / 1024:.1f} KB")


if __name__ == "__main__":
    main()
