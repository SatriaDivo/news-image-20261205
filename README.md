# 5 December 2026 — one card, six regions

[![make.fun · news-image-20261205](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/SatriaDivo/news-image-20261205/rank.svg)](https://make.fun/bounty/news-image-20261205/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/SatriaDivo/news-image-20261205/reward.svg)](https://make.fun/bounty/news-image-20261205?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261205)

One 1024×1024 card summing up Saturday 5 December 2026 across six regions. It is built for a reader
that sees the finished picture at roughly 300 px across and knows nothing else — no feed, no date, no
context.

## What the card spends its pixels on

Four things, and nothing else:

1. **The day, spelled out.** `SATURDAY` above `5 DECEMBER 2026`, the largest element on the card. A
   judge cannot infer the date from a headline, so the date is not a caption — it is the headline.
2. **One region label per story**, in small red caps: EUROPE, ASIA, NORTH AMERICA, MIDDLE EAST,
   AFRICA, OCEANIA.
3. **The event in one short sentence**, rewritten rather than pasted: wire copy carries clauses that
   cost a line and add nothing at this size.
4. **One drawn glyph per story**, because a mark is what makes six rows scannable.

## Six rows, not seven

Measured, not guessed. The renderer prints the on-screen size of its own text at the judge's 300 px:

| rows | region label @300 px | headline @300 px |
|---|---|---|
| 6 | **7.6 px** — readable | 11.7 px |
| 7 | 5.3 px — a smudge | 9.4 px |

A seventh region costs more than it buys. Breadth is one criterion; a label nobody can read is a
defect against all of them. Six rows, one region each.

## Layout is fitted, not fixed

`fit()` walks the headline sizes from 40 px down and stops at the first that wraps the actual text
into two lines inside the actual column. So the type is the largest that fits the row it has, and the
program proves it: `need=128/129` on every row means the drawn block is one pixel inside its slot. A
headline is never broken mid-sentence to make it fit — it shrinks instead, because a split word reads
as a bug.

The renderer exits non-zero and names the offending regions if any row overflows, so a bad layout
cannot reach a commit by accident.

## Glyphs are checked, not asserted

Every mark was rendered to a contact sheet and read back before it went on the card, because four of
the first drafts did not say what their label said:

| glyph | what inspection said the first version was |
|---|---|
| `fire` | a tent, then a crown, then a chevron, then a doorway — four hand-plotted failures |
| `disaster` | two mountains |
| `justice` | a medical cross, at 34 px |

`fire` is now U+1F525 from the system symbol font, at the font size inspection confirmed still reads
as a flame at this cell size (a larger multiplier turns the tip into a dome and the mark reads as a
water droplet). The Middle East row uses `probe` — a magnifier — because the story is an inquiry and
a scale at 40 px is indistinguishable from a cross.

## Deterministic by construction

`main.py` draws nothing. It verifies the committed `assets/entry.png` — PNG signature, IHDR, a square
canvas of the expected side, an 8-bit RGB or RGBA colour type, a terminating IEND, and the size cap —
and then copies it. Two runs produce byte-identical output
(`md5 9d8b86368e64a95fa17740a0519abab1`), so the graded artifact cannot depend on fonts, network, or
the clock. A failed check exits non-zero with the reason rather than handing over a broken card.

## Reproducing

```sh
python tools/draw_card.py tools/stories.json assets/entry.png   # draws and reports the fit
MAKEFUN_OUTPUT_DIR=out python main.py                          # what the grader runs
```

## Files

| path | role |
|---|---|
| `main.py` | the graded entry point — verifies and copies the committed card |
| `assets/entry.png` | the card, 1024×1024, 128,224 B |
| `tools/draw_card.py` | the renderer: fitted layout and the glyph library |
| `tools/stories.json` | the six stories, in card order |
| `LICENSE` | MIT |
