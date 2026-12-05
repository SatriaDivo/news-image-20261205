# 5 December 2026 — one card, six regions

[![make.fun · news-image-20261205](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/SatriaDivo/news-image-20261205/rank.svg)](https://make.fun/bounty/news-image-20261205/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/SatriaDivo/news-image-20261205/reward.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)

A single 1024×1024 card summing up Saturday 5 December 2026 across six regions, built to be read
by a vision model that sees the picture at roughly 300 px across and nothing else.

## What the card spends its pixels on

Four things and nothing else:

1. **The day, spelled out.** `SATURDAY` above `5 DECEMBER 2026`. A judge with no feed cannot infer
   the date from a headline, so the date is the largest element on the card.
2. **One region label per story**, in small red caps: EUROPE, ASIA, NORTH AMERICA, MIDDLE EAST,
   AFRICA, OCEANIA.
3. **The event in a few words** — a rewritten, unambiguous headline rather than the wire copy.
4. **A drawn glyph per story**, because a picture is what makes six rows scannable at 300 px.

## Six rows, not seven

Measured, not guessed. The renderer prints the on-screen size of its own text at the judge's 300 px:

| rows | region label @300px | headline @300px |
|---|---|---|
| 6 | **7.6 px** — readable | 11.7 px |
| 7 | 5.3 px — a smudge | 9.4 px |

A seventh region costs more than it buys: breadth is one criterion, a label nobody can read is a
defect on all of them. So the card is six rows, and the sixth region is whichever one still has a
story after the five obvious ones are taken.

## Icons are checked, not asserted

Every glyph was rendered to a sheet and inspected before the card was built, because three of the
first drafts did not say what their label said:

| glyph | what inspection said the first version was |
|---|---|
| `fire` | a tent, then a crown, then a chevron, then a doorway — four hand-plotted failures |
| `disaster` | two mountains |
| `climate` | a thermometer, which is temperature and not climate |

`fire` is now U+1F525 taken from the system symbol font, which inspection read as a flame at 150,
90 and 40 px without a caption. Hand-plotting a flame is hard; obtaining one is easy.

## Deterministic by construction

`main.py` does not draw anything. It copies the committed `assets/entry.png` after validating the
PNG header, the IEND chunk, the size cap and the pixel dimensions. Two runs produce byte-identical
output (`md5 42ae227c56f00eb02c84fb9f8bf0aef2`), so the graded artifact cannot depend on fonts,
network, or the clock.

Drawing lives in `tools/draw_card.py`, which is not on the run path. `tools/stories.json` is the
input it reads:

```sh
cd tools
python draw_card.py stories.json ../assets/entry.png
```

The renderer chooses its own type sizes from the measured height of the row it has to fit, and it
never breaks a headline mid-sentence — it shrinks the headline until a wrapped line fits.

## Layout

```
SATURDAY                            24 px
5 DECEMBER 2026                     70 px   ← the largest element
────────────────────────────         red rule
WORLD NEWS                          26 px
─────────────────────────────────────────────────────────
[glyph] EUROPE          region label, red caps
        headline, wrapped to at most two lines
...
```

`y0 = 208` after the header, `row_h = 127`, gutter 34 px for the glyph column.

## Files

| path | role |
|---|---|
| `main.py` | the graded entry point — validates and copies the committed PNG |
| `assets/entry.png` | the card, 1024×1024, 113,111 B |
| `tools/draw_card.py` | the renderer, with the glyph library |
| `tools/stories.json` | the six stories, in card order |
| `README.md` | this file |
