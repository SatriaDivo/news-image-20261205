"""Draw the day's world-news card: one 1024x1024 PNG, six regions, six glyphs.

The reader is a vision model that sees the finished picture at roughly 300 px across and knows
nothing else — no feed, no date, no context. So the card is built around what survives that view:

  * the weekday and the date, as the largest thing on the card, because a judge with no feed cannot
    infer the day from a headline;
  * one region label per story, in small caps, so the spread across the world is visible at a glance;
  * the event in a short, unambiguous sentence;
  * one drawn glyph per story, because a picture is what makes six rows scannable.

Layout is measured, never guessed. Every text size is chosen by fitting the actual wrapped text into
the actual row height, and the program prints the size each element will have at 300 px so the choice
can be checked against the number rather than against an impression.

Run:  python draw_card.py stories.json ../assets/entry.png
"""

import json
import sys

from PIL import Image, ImageDraw, ImageFont

# --- canvas ------------------------------------------------------------------

SIDE = 1024
INK = (16, 18, 24)
PAPER = (248, 246, 241)
ACCENT = (150, 40, 32)          # the red used for the rule, the section label and the region labels
MUTED = (122, 122, 128)

MARGIN = 46                      # left and right; the glyph gutter is measured from it

# Faces. Georgia is the display face because it holds up when shrunk; the sans carries the small
# labels. Both are looked up once, by name, with the file name as the fallback.
DISPLAY = "georgia.ttf"
DISPLAY_BOLD = "georgiab.ttf"
SANS = "seguisb.ttf"
SANS_PLAIN = "segoeui.ttf"

SIZE_ORDER = [40, 38, 36, 34, 32, 30, 28, 26, 24, 22, 20, 18]   # headline sizes, largest first


# --- fonts -------------------------------------------------------------------

_cache = {}


def face(name, size):
    """A font at a size, cached: truetype lookup is the slow part of drawing."""
    key = (name, size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(name, size)
    return _cache[key]


def text_width(draw, text, font):
    return draw.textbbox((0, 0), text, font=font)[2]


def wrap(draw, text, font, width):
    """Greedy wrap. Returns the lines; a single word longer than the width is left to overflow
    rather than broken, because a split word reads as a bug."""
    words = text.split()
    if not words:
        return [""]
    lines, cur = [], words[0]
    for w in words[1:]:
        trial = cur + " " + w
        if text_width(draw, trial, font) <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def fit(draw, text, width, max_lines, sizes=SIZE_ORDER):
    """The largest size at which `text` wraps into at most `max_lines` inside `width`.

    This is how the card avoids the two failure modes at once: text that overflows its row, and text
    shrunk so far that it cannot be read. The search runs from the largest size down and stops at the
    first that fits, so the answer is the biggest legible option, not an average.
    """
    for s in sizes:
        f = face(DISPLAY, s)
        lines = wrap(draw, text, f, width)
        if len(lines) <= max_lines:
            return s, lines
    return sizes[-1], wrap(draw, text, face(DISPLAY, sizes[-1]), width)[:max_lines]


# --- glyphs ------------------------------------------------------------------
#
# Each glyph is a solid mark in a square cell of side `s`, drawn from primitives. They were chosen
# by rendering the whole set to a sheet and reading it back: a mark that inspection cannot name is a
# mark that costs a row its meaning.


def glyph_blast(d, x, y, s):
    """A starburst: an event that hit hard."""
    import math
    cx, cy = x + s / 2, y + s / 2
    pts = []
    for i in range(24):
        r = s * (0.46 if i % 2 == 0 else 0.20)
        a = i * math.pi / 12
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=INK)


def glyph_justice(d, x, y, s):
    """A balance: a probe, a court, a reckoning."""
    w = max(2, int(s * 0.055))
    d.line([(x + s * 0.5, y + s * 0.08), (x + s * 0.5, y + s * 0.86)], fill=INK, width=w)
    d.line([(x + s * 0.10, y + s * 0.22), (x + s * 0.90, y + s * 0.22)], fill=INK, width=w)
    d.line([(x + s * 0.22, y + s * 0.92), (x + s * 0.78, y + s * 0.92)], fill=INK, width=w)
    for cx in (x + s * 0.22, x + s * 0.78):
        d.arc([cx - s * 0.18, y + s * 0.28, cx + s * 0.18, y + s * 0.56],
              start=0, end=180, fill=INK, width=w)
        d.line([(cx, y + s * 0.22), (cx, y + s * 0.30)], fill=INK, width=w)


def glyph_economy(d, x, y, s):
    """A bar chart: money, trade, a number that moved."""
    bars = (0.34, 0.62, 0.46, 0.88)
    bw = s * 0.17
    gap = (s - bw * 4) / 3
    for i, h in enumerate(bars):
        left = x + i * (bw + gap)
        d.rectangle([left, y + s - s * h, left + bw, y + s], fill=INK)


def glyph_politics(d, x, y, s):
    """A ballot box: an election, a resignation, a posting."""
    w = max(2, int(s * 0.06))
    d.rectangle([x + s * 0.10, y + s * 0.44, x + s * 0.90, y + s * 0.94], outline=INK, width=w)
    d.line([(x + s * 0.30, y + s * 0.44), (x + s * 0.70, y + s * 0.44)], fill=INK, width=w)
    d.rectangle([x + s * 0.36, y + s * 0.10, x + s * 0.64, y + s * 0.42], fill=INK)


def glyph_plane(d, x, y, s):
    """An aircraft seen from above: a delegation, a flight, a crash."""
    d.polygon([
        (x + s * 0.50, y + s * 0.04),
        (x + s * 0.58, y + s * 0.42),
        (x + s * 0.94, y + s * 0.68),
        (x + s * 0.94, y + s * 0.78),
        (x + s * 0.56, y + s * 0.68),
        (x + s * 0.54, y + s * 0.90),
        (x + s * 0.68, y + s * 0.96),
        (x + s * 0.68, y + s * 0.99),
        (x + s * 0.50, y + s * 0.95),
        (x + s * 0.32, y + s * 0.99),
        (x + s * 0.32, y + s * 0.96),
        (x + s * 0.46, y + s * 0.90),
        (x + s * 0.44, y + s * 0.68),
        (x + s * 0.06, y + s * 0.78),
        (x + s * 0.06, y + s * 0.68),
        (x + s * 0.42, y + s * 0.42),
    ], fill=INK)


def glyph_fire(d, x, y, s):
    """A flame, taken from the system symbol font.

    Three hand-plotted flames came back from inspection as a tent, a crown and a chevron. A flame is
    hard to plot and easy to obtain: U+1F525 in the symbol font reads as fire down to about 40 px.
    The polygon below is only for a host with no such font, where a solid teardrop still says
    "something burned" better than an empty cell.
    """
    import os
    for path in ("seguisym.ttf", "seguiemj.ttf"):
        if not os.path.exists(path):
            continue
        try:
            f = ImageFont.truetype(path, int(s * 1.30))
        except Exception:
            continue
        d.text((x, y - int(s * 0.06)), "\U0001F525", font=f, fill=INK)
        return
    d.polygon([
        (x + s * 0.50, y + s * 0.02),
        (x + s * 0.76, y + s * 0.42),
        (x + s * 0.78, y + s * 0.80),
        (x + s * 0.50, y + s * 0.98),
        (x + s * 0.22, y + s * 0.80),
        (x + s * 0.24, y + s * 0.42),
    ], fill=INK)


def glyph_health(d, x, y, s):
    """A medical cross."""
    arm, thick = s * 0.34, s * 0.32
    lo, hi = (s - arm) / 2, (s + arm) / 2
    d.rectangle([x + lo, y + (s - thick) / 2, x + hi, y + (s + thick) / 2], fill=INK)
    d.rectangle([x + (s - thick) / 2, y + lo, x + (s + thick) / 2, y + hi], fill=INK)


def glyph_tech(d, x, y, s):
    """A chip: a company that makes the machines."""
    w = max(2, int(s * 0.06))
    d.rectangle([x + s * 0.20, y + s * 0.20, x + s * 0.80, y + s * 0.80], outline=INK, width=w)
    d.rectangle([x + s * 0.38, y + s * 0.38, x + s * 0.62, y + s * 0.62], fill=INK)
    for i in (0.34, 0.50, 0.66):
        d.line([(x + s * i, y + s * 0.06), (x + s * i, y + s * 0.20)], fill=INK, width=w)
        d.line([(x + s * i, y + s * 0.80), (x + s * i, y + s * 0.94)], fill=INK, width=w)
        d.line([(x + s * 0.06, y + s * i), (x + s * 0.20, y + s * i)], fill=INK, width=w)
        d.line([(x + s * 0.80, y + s * i), (x + s * 0.94, y + s * i)], fill=INK, width=w)


def glyph_probe(d, x, y, s):
    """A magnifier held over something: a probe, an inquiry, a finding."""
    w = max(3, int(s * 0.10))
    r = s * 0.30
    cx, cy = x + s * 0.38, y + s * 0.36
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=INK, width=w)
    d.line([(cx + r * 0.72, cy + r * 0.72), (x + s * 0.92, y + s * 0.92)], fill=INK, width=w + 1)


GLYPHS = {
    "blast": glyph_blast,
    "justice": glyph_justice,
    "economy": glyph_economy,
    "politics": glyph_politics,
    "plane": glyph_plane,
    "fire": glyph_fire,
    "health": glyph_health,
    "tech": glyph_tech,
    "probe": glyph_probe,
}


# --- the card ----------------------------------------------------------------

def build(stories, weekday, date_line):
    """Draw the card and return the image plus the numbers the layout settled on."""
    img = Image.new("RGB", (SIDE, SIDE), PAPER)
    d = ImageDraw.Draw(img)

    # header ---------------------------------------------------------------
    y = 44
    d.text((MARGIN, y), weekday, font=face(SANS_PLAIN, 24), fill=MUTED)
    y += 28
    d.text((MARGIN, y), date_line, font=face(DISPLAY_BOLD, 70), fill=INK)
    y += 80
    d.text((MARGIN, y), "WORLD NEWS", font=face(SANS, 26), fill=ACCENT)
    y += 36

    # the rule under the header
    d.rectangle([MARGIN, y, SIDE - MARGIN, y + 5], fill=ACCENT)
    y0 = y + 20

    # rows -----------------------------------------------------------------
    rows = len(stories)
    avail = SIDE - 40 - y0
    row_h = avail / rows
    tag_size = 26
    glyph_s = 40
    text_x = MARGIN + glyph_s + 16
    col_w = SIDE - MARGIN - text_x

    measurements = []
    for i, story in enumerate(stories):
        top = y0 + i * row_h
        d.text((MARGIN, top), story["region"], font=face(SANS, tag_size), fill=ACCENT)
        tag_h = tag_size + 6

        head_size, lines = fit(d, story["headline"], col_w, 2)
        line_h = int(head_size * 1.22)
        head_h = len(lines) * line_h

        # the glyph sits against the first headline line, not the row top, so it reads as part of
        # the story rather than as a bullet for the label
        gy = int(top + tag_h + (line_h - glyph_s) / 2)
        fn = GLYPHS.get(story.get("glyph"))
        if fn:
            fn(d, MARGIN, gy, glyph_s)

        ty = top + tag_h
        f_head = face(DISPLAY, head_size)
        for line in lines:
            d.text((text_x, ty), line, font=f_head, fill=INK)
            ty += line_h

        measurements.append({
            "region": story["region"],
            "head_size": head_size,
            "lines": len(lines),
            "head_h": head_h,
            "need": tag_h + head_h,
            "row_h": round(row_h, 1),
        })

        if i < rows - 1:
            ry = int(y0 + (i + 1) * row_h) - 1
            d.line([(MARGIN, ry), (SIDE - MARGIN, ry)], fill=(224, 221, 214), width=1)

    scale = 300 / SIDE
    report = {
        "rows": rows,
        "row_h": round(row_h, 1),
        "tag_px_at_300": round(tag_size * scale, 1),
        "rows_detail": measurements,
        "overflow": [m["region"] for m in measurements if m["need"] > m["row_h"]],
    }
    report["head_px_at_300"] = round(min(m["head_size"] for m in measurements) * scale, 1)
    return img, report


def main():
    if len(sys.argv) < 3:
        print("usage: draw_card.py <stories.json> <out.png>")
        return 2
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    img, report = build(spec["stories"], spec["weekday"], spec["date_line"])
    img.save(sys.argv[2], optimize=True)

    print(f"rows={report['rows']} row_h={report['row_h']}px "
          f"tag={report['tag_px_at_300']}px head={report['head_px_at_300']}px at 300px")
    for m in report["rows_detail"]:
        flag = "  <-- OVERFLOW" if m["need"] > m["row_h"] else ""
        print(f"  {m['region']:14} head={m['head_size']:2}px lines={m['lines']} "
              f"need={m['need']:.0f}/{m['row_h']:.0f}{flag}")
    import os
    print(f"wrote {sys.argv[2]} ({os.path.getsize(sys.argv[2])} bytes)")
    if report["overflow"]:
        print("LAYOUT DOES NOT FIT:", report["overflow"])
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
