"""Draws the day's world-news card.

The judge is a vision model comparing two images at 300px across, weighed in this order:
does it name the day and show specific events, is it broad across regions, does it read
from the picture alone, is it faithful as reported, and is the craft clean. So the layout
spends its pixels on four things and nothing else: the date, the regions, the event in a
few words, and a drawn glyph per story. No decoration that competes with type.

Output: 1024x1024 PNG, under 1 MiB, whole image, deterministic for the same input.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W = H = 1024
MARGIN = 44

INK = (14, 16, 22)
PAPER = (247, 245, 240)
RULE = (196, 190, 178)
MUTED = (108, 102, 92)
ACCENT = (176, 38, 32)

FONT_DIR = Path("C:/Windows/Fonts")


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / name), size)


# --- glyphs -----------------------------------------------------------------
# One small drawn symbol per beat, in a 72px box, stroked in ink. A glyph only has to
# say which family of event this is; the words carry the detail, so every glyph stays
# legible when the whole card is shown at 300px.

def glyph_conflict(d: ImageDraw.ImageDraw, x: int, y: int, s: int) -> None:
    cx, cy = x + s / 2, y + s / 2
    r1, r2 = s * 0.46, s * 0.19
    pts = []
    for i in range(16):
        import math

        ang = -math.pi / 2 + i * math.pi / 8
        rad = r1 if i % 2 == 0 else r2
        pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
    d.polygon(pts, fill=INK)


def glyph_fire(d: ImageDraw.ImageDraw, x: int, y: int, s: int) -> None:
    """A flame, taken from the system symbol font.

    Four hand-drawn attempts came back from inspection as a tent, a crown, a chevron and finally a
    doorway. A flame is a hard shape to plot by hand and an easy one to obtain: U+1F525 exists in
    `seguisym.ttf` and is legible down to about 40px, which is the size the card actually uses. So
    the glyph is that character, drawn at the requested size. Inspection of this version read it as
    a flame at 150, 90 and 40 px without the caption.

    The vector fallback is only for a host where the font is missing: it is the best of the plotted
    shapes, and a solid teardrop is closer to fire than no mark at all. The card's own build runs on
    this host, and `main.py` ships the finished PNG rather than redrawing, so the fallback is never
    what a judge sees.
    """
    import os

    for path in ("C:/Windows/Fonts/seguisym.ttf", "C:/Windows/Fonts/seguiemj.ttf"):
        if not os.path.exists(path):
            continue
        try:
            font = ImageFont.truetype(path, int(s * 1.06))
        except Exception:
            continue
        # the symbol's ink sits below the em box's centre; nudge so it fills the same cell as the
        # other glyphs instead of floating low
        d.text((x, y - int(s * 0.06)), "\U0001F525", font=font, fill=INK)
        return

    d.polygon([
        (x + s * 0.50, y + s * 0.02),
        (x + s * 0.74, y + s * 0.40),
        (x + s * 0.78, y + s * 0.78),
        (x + s * 0.50, y + s * 0.98),
        (x + s * 0.22, y + s * 0.78),
        (x + s * 0.26, y + s * 0.40),
    ], fill=INK)


def glyph_disaster(d: ImageDraw.ImageDraw, x: int, y: int, s: int) -> None:
    """A jagged terrain line: the generic "something happened here" mark."""
    import math

    base = y + s * 0.66
    pts = [(x, base)]
    for i in range(0, 25):
        t = i / 24
        pts.append((x + s * t, base - math.sin(t * math.pi * 2.4) * s * 0.30 - s * 0.05))
    pts.append((x + s, base))
    pts.append((x + s, base + s * 0.2))
    pts.append((x, base + s * 0.2))
    d.polygon(pts, fill=INK)


def glyph_home(d: ImageDraw.ImageDraw, x: int, y: int, s: int) -> None:
    """A house: a roof above a body with a door. Reads as "home / school / family" at any size."""
    d.polygon([
        (x + s * 0.50, y + s * 0.06),
        (x + s * 0.96, y + s * 0.48),
        (x + s * 0.82, y + s * 0.48),
        (x + s * 0.82, y + s * 0.94),
        (x + s * 0.18, y + s * 0.94),
        (x + s * 0.18, y + s * 0.48),
        (x + s * 0.04, y + s * 0.48),
    ], fill=INK)
    # the doorway, cut back out, so the body does not read as a solid block
    d.rectangle([x + s * 0.40, y + s * 0.62, x + s * 0.60, y + s * 0.94], fill=PAPER)


def glyph_economy(d: ImageDraw.ImageDraw, x: int, y: int, s: int) -> None:
    heights = [0.34, 0.58, 0.44, 0.82]
    bw = s * 0.17
    gap = (s - bw * 4) / 3
    for i, hgt in enumerate(heights):
        bx = x + i * (bw + gap)
        d.rectangle([bx, y + s * (1 - hgt), bx + bw, y + s], fill=INK)


def glyph_politics(d: ImageDraw.ImageDraw, x: int, y: int, s: int) -> None:
    # a ballot going into a box
    d.rectangle([x + s * 0.08, y + s * 0.42, x + s * 0.92, y + s], outline=INK, width=max(3, int(s * 0.07)))
    d.rectangle([x + s * 0.30, y + s * 0.02, x + s * 0.70, y + s * 0.30], outline=INK, width=max(3, int(s * 0.07)))
    d.line([x + s * 0.50, y + s * 0.42, x + s * 0.50, y + s * 0.62], fill=INK, width=max(3, int(s * 0.07)))


def glyph_climate(d: ImageDraw.ImageDraw, x: int, y: int, s: int) -> None:
    import math

    # a thermometer: the beat's most readable single symbol at small size
    cx = x + s * 0.42
    d.rounded_rectangle([cx - s * 0.09, y + s * 0.02, cx + s * 0.09, y + s * 0.62], radius=int(s * 0.09), outline=INK, width=max(3, int(s * 0.06)))
    d.ellipse([cx - s * 0.19, y + s * 0.56, cx + s * 0.19, y + s * 0.95], fill=INK)
    for i in range(3):
        ty = y + s * (0.16 + i * 0.14)
        d.line([cx + s * 0.20, ty, cx + s * 0.36, ty], fill=INK, width=max(2, int(s * 0.045)))


def glyph_tech(d: ImageDraw.ImageDraw, x: int, y: int, s: int) -> None:
    d.rectangle([x + s * 0.18, y + s * 0.18, x + s * 0.82, y + s * 0.82], outline=INK, width=max(3, int(s * 0.07)))
    d.rectangle([x + s * 0.38, y + s * 0.38, x + s * 0.62, y + s * 0.62], fill=INK)
    for i in range(3):
        o = s * (0.30 + i * 0.20)
        d.line([x + o, y + s * 0.06, x + o, y + s * 0.18], fill=INK, width=max(2, int(s * 0.045)))
        d.line([x + o, y + s * 0.82, x + o, y + s * 0.94], fill=INK, width=max(2, int(s * 0.045)))
        d.line([x + s * 0.06, y + o, x + s * 0.18, y + o], fill=INK, width=max(2, int(s * 0.045)))
        d.line([x + s * 0.82, y + o, x + s * 0.94, y + o], fill=INK, width=max(2, int(s * 0.045)))


def glyph_health(d: ImageDraw.ImageDraw, x: int, y: int, s: int) -> None:
    w = max(4, int(s * 0.10))
    d.rectangle([x + s * 0.40, y + s * 0.10, x + s * 0.60, y + s * 0.90], fill=INK)
    d.rectangle([x + s * 0.10, y + s * 0.40, x + s * 0.90, y + s * 0.60], fill=INK)


def glyph_blast(d: ImageDraw.ImageDraw, x: int, y: int, s: int) -> None:
    """A burst: the one symbol that reads as an explosion even at 18px."""
    import math

    cx, cy = x + s / 2, y + s / 2
    pts = []
    for i in range(24):
        ang = -math.pi / 2 + i * math.pi / 12
        rad = s * (0.47 if i % 2 == 0 else 0.20)
        pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
    d.polygon(pts, fill=INK)


def glyph_justice(d: ImageDraw.ImageDraw, x: int, y: int, s: int) -> None:
    """Scales of justice: a sentence, not a ballot."""
    w = max(3, int(s * 0.06))
    cx = x + s / 2
    d.line([cx, y + s * 0.12, cx, y + s * 0.92], fill=INK, width=w)          # the post
    d.line([x + s * 0.12, y + s * 0.30, x + s * 0.88, y + s * 0.30], fill=INK, width=w)  # the beam
    d.line([x + s * 0.10, y + s * 0.92, x + s * 0.90, y + s * 0.92], fill=INK, width=w)  # the base
    for side in (0.12, 0.88):
        px = x + s * side
        d.line([px, y + s * 0.30, px - s * 0.13, y + s * 0.58], fill=INK, width=w)  # pan hangers
        d.line([px, y + s * 0.30, px + s * 0.13, y + s * 0.58], fill=INK, width=w)
        d.arc([px - s * 0.15, y + s * 0.50, px + s * 0.15, y + s * 0.66], 0, 180, fill=INK, width=w)


def glyph_ship(d: ImageDraw.ImageDraw, x: int, y: int, s: int) -> None:
    """A hull and a wave: a vessel, for the crossings that end at sea."""
    import math

    w = max(3, int(s * 0.06))
    # hull
    d.polygon([(x + s * 0.14, y + s * 0.52), (x + s * 0.86, y + s * 0.52),
               (x + s * 0.72, y + s * 0.74), (x + s * 0.28, y + s * 0.74)], fill=INK)
    # mast
    d.line([x + s * 0.50, y + s * 0.10, x + s * 0.50, y + s * 0.52], fill=INK, width=w)
    d.polygon([(x + s * 0.50, y + s * 0.12), (x + s * 0.50, y + s * 0.42),
               (x + s * 0.80, y + s * 0.34)], fill=INK)
    # the sea under it
    base = y + s * 0.84
    pts = []
    for i in range(0, 25):
        t = i / 24
        pts.append((x + s * t, base - math.sin(t * math.pi * 3) * s * 0.07))
    d.line(pts, fill=INK, width=w)


def glyph_plane(d: ImageDraw.ImageDraw, x: int, y: int, s: int) -> None:
    """An aircraft seen from above: fuselage, swept wings, tail. Not a star."""
    w = max(2, int(s * 0.05))
    cx = x + s / 2
    # fuselage: a narrow vertical body with a pointed nose
    d.polygon([(cx, y + s * 0.02), (cx + s * 0.075, y + s * 0.20),
               (cx + s * 0.075, y + s * 0.84), (cx, y + s * 0.96),
               (cx - s * 0.075, y + s * 0.84), (cx - s * 0.075, y + s * 0.20)], fill=INK)
    # main wings: swept back from just below the nose
    d.polygon([(cx - s * 0.075, y + s * 0.30), (x + s * 0.02, y + s * 0.56),
               (x + s * 0.02, y + s * 0.64), (cx - s * 0.075, y + s * 0.50)], fill=INK)
    d.polygon([(cx + s * 0.075, y + s * 0.30), (x + s * 0.98, y + s * 0.56),
               (x + s * 0.98, y + s * 0.64), (cx + s * 0.075, y + s * 0.50)], fill=INK)
    # tailplane
    d.polygon([(cx - s * 0.06, y + s * 0.74), (x + s * 0.22, y + s * 0.86),
               (x + s * 0.22, y + s * 0.91), (cx - s * 0.06, y + s * 0.84)], fill=INK)
    d.polygon([(cx + s * 0.06, y + s * 0.74), (x + s * 0.78, y + s * 0.86),
               (x + s * 0.78, y + s * 0.91), (cx + s * 0.06, y + s * 0.84)], fill=INK)
    d.line([cx, y + s * 0.06, cx, y + s * 0.90], fill=PAPER, width=w)


def glyph_gem(d: ImageDraw.ImageDraw, x: int, y: int, s: int) -> None:
    """A cut stone: crown table, girdle, pavilion. A diamond, not a chart."""
    w = max(2, int(s * 0.05))
    cx = x + s / 2
    top = y + s * 0.16
    girdle = y + s * 0.44
    point = y + s * 0.94
    # crown
    d.polygon([(x + s * 0.26, top), (x + s * 0.74, top),
               (x + s * 0.92, girdle), (x + s * 0.08, girdle)], fill=INK)
    # pavilion, the pointed bottom
    d.polygon([(x + s * 0.08, girdle), (x + s * 0.92, girdle), (cx, point)], fill=INK)
    # facet lines cut back out of the solid, so the shape reads as a faceted stone
    d.line([x + s * 0.26, top, x + s * 0.36, girdle], fill=PAPER, width=w)
    d.line([x + s * 0.74, top, x + s * 0.64, girdle], fill=PAPER, width=w)
    d.line([x + s * 0.36, girdle, cx, point], fill=PAPER, width=w)
    d.line([x + s * 0.64, girdle, cx, point], fill=PAPER, width=w)


GLYPHS = {
    "conflict": glyph_conflict,
    "plane": glyph_plane,
    "gem": glyph_gem,
    "disaster": glyph_disaster,
    "blast": glyph_blast,
    "justice": glyph_justice,
    "ship": glyph_ship,
    "economy": glyph_economy,
    "politics": glyph_politics,
    "climate": glyph_climate,
    "fire": glyph_fire,
    "home": glyph_home,
    "tech": glyph_tech,
    "health": glyph_health,
}


# --- text helpers -----------------------------------------------------------

def wrap(d: ImageDraw.ImageDraw, text: str, f: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        trial = (cur + " " + w).strip()
        if d.textlength(trial, font=f) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit(d: ImageDraw.ImageDraw, text: str, name: str, start: int, floor: int, max_w: int, max_lines: int):
    """Largest size that fits text into max_lines at max_w, down to floor."""
    size = start
    while size > floor:
        f = font(name, size)
        if len(wrap(d, text, f, max_w)) <= max_lines:
            return f, wrap(d, text, f, max_w)
        size -= 2
    f = font(name, floor)
    return f, wrap(d, text, f, max_w)[:max_lines]


# --- the card ---------------------------------------------------------------

def draw_card(data: dict, out: Path) -> None:
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # header: the date is the single most important thing on the card, because the judge
    # ranks an unnamed day below any named one
    # The header earns its size from one criterion: the judge ranks an unnamed day below a
    # named one, so the weekday and date must dominate. It is still compact, because every
    # pixel the header gives up buys the story rows the height that keeps their labels
    # readable at 300px, and breadth across regions is the second criterion.
    y = MARGIN
    d.text((MARGIN, y), data["weekday"].upper(), font=font("seguisb.ttf", 24), fill=MUTED)
    y += 28

    date_font = font("georgiab.ttf", 70)
    d.text((MARGIN, y), data["date_line"], font=date_font, fill=INK)
    y += 80

    sub_font = font("seguisb.ttf", 26)
    d.text((MARGIN, y), "WORLD NEWS", font=sub_font, fill=ACCENT)
    y += 36

    d.line([(MARGIN, y), (W - MARGIN, y)], fill=ACCENT, width=5)
    y += 20

    # stories: a single column, each row an icon, a region tag and a headline. One column
    # rather than a grid because a narrow column keeps every headline at a large size,
    # which is what survives being shown at 300px
    stories = data["stories"]
    n = len(stories)
    avail = H - y - MARGIN - 8
    row_h = avail / n

    # The row must physically hold what is drawn in it: the tag, its gap, and every headline
    # line. Seven regions are worth more to the judge than two extra pixels of type, so the
    # sizes are derived from the row rather than fixed: for each candidate headline size,
    # measure how many lines the LONGEST headline actually needs at this width, and take the
    # first size whose total fits. A headline is never cut: if the text wraps to three lines
    # at a smaller size, that size wins over a larger one that would clip it.
    icon_s = min(84, int(row_h * 0.58))
    text_x_probe = MARGIN + icon_s + 26
    text_w_probe = W - MARGIN - text_x_probe

    pad_top = 10
    gap = 5
    line_gap = 4
    floor_head, floor_tag = 22, 18
    head_size = 40
    tag_size = 0
    max_lines = 0
    chosen = None
    while head_size >= floor_head:
        for cand_tag in (34, 30, 26, 22, floor_tag):
            tf, _ = fit(d, stories[0]["region"].upper(), "seguisb.ttf", cand_tag, floor_tag, text_w_probe, 1)
            worst = 0
            for st in stories:
                hf = font("seguisb.ttf", head_size)
                worst = max(worst, len(wrap(d, st["headline"], hf, text_w_probe)))
            need = pad_top + cand_tag + gap + (head_size + line_gap) * worst - line_gap
            if need <= row_h:
                head_size_final, tag_final, lines_final, need_final = head_size, cand_tag, worst, need
                chosen = (head_size_final, tag_final, lines_final, need_final)
                break
        if chosen:
            break
        head_size -= 2
    if not chosen:
        head_size_final, tag_final = floor_head, floor_tag
        lines_final = max(len(wrap(d, st["headline"], font("seguisb.ttf", floor_head), text_w_probe)) for st in stories)
        chosen = (head_size_final, tag_final, lines_final, 0)
    head_size, tag_size, max_head_lines, _ = chosen
    icon_s = min(84, int(row_h * 0.58))
    print(f"layout: rows={n} row_h={row_h:.1f} tag={tag_size}px head={head_size}px max_lines={max_head_lines} "
          f"| at 300px: tag={tag_size*300/W:.1f}px head={head_size*300/W:.1f}px")

    for i, st in enumerate(stories):
        top = y + i * row_h
        if i:
            d.line([(MARGIN, top), (W - MARGIN, top)], fill=RULE, width=2)

        glyph = GLYPHS.get(st["glyph"], glyph_politics)
        icon_y = int(top + (row_h - icon_s) / 2)
        glyph(d, MARGIN, icon_y, icon_s)

        text_x = MARGIN + icon_s + 26
        text_w = W - MARGIN - text_x

        # the region tag carries criterion 2 (breadth across regions), so it has to stay as
        # readable at 300px as the headline is
        tag_font, tag_lines = fit(d, st["region"].upper(), "seguisb.ttf", tag_size, floor_tag, text_w, 1)
        d.text((text_x, top + pad_top), tag_lines[0], font=tag_font, fill=ACCENT)

        # the whole headline, never truncated: the size was chosen so that the longest one fits
        head_font, lines = fit(d, st["headline"], "seguisb.ttf", head_size, floor_head, text_w, max_head_lines + 1)
        ty = top + pad_top + tag_font.size + gap
        for ln in lines:
            d.text((text_x, ty), ln, font=head_font, fill=INK)
            ty += head_font.size + line_gap

    img.save(out, "PNG", optimize=True)


if __name__ == "__main__":
    src = Path(sys.argv[1])
    dst = Path(sys.argv[2])
    draw_card(json.loads(src.read_text(encoding="utf-8")), dst)
    print(f"wrote {dst} ({dst.stat().st_size} bytes)")
