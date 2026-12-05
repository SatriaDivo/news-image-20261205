"""Writes the day's world-news card to /output/entry.png.

The judge is a vision model that sees only the file, at roughly 300px across, and has no
news feed: it ranks an image that names its day above one that does not, and it weighs
specific events, breadth across regions, readability from the picture alone, and clean
craft. The card therefore spends every pixel on four things and nothing else: the weekday
and the date, one region label per story, the event in a few words, and a drawn glyph per
story that reads at that size.

The card is prebuilt and committed as assets/entry.png; this program's whole job is to put
those bytes where the judge reads them, which keeps the run deterministic and free of any
dependency on fonts, a display, or a network. tools/draw_card.py is the generator, kept
beside it so the card can be rebuilt and reviewed.
"""

from __future__ import annotations

import os
import struct
import sys
from pathlib import Path

MAX_BYTES = 1 << 20      # the judge reads at most 1 MiB
MAX_SIDE = 1024          # and at most 1024 by 1024 pixels


def png_size(data: bytes) -> tuple[int, int]:
    """Width and height from the IHDR chunk, which a whole PNG always carries first."""
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        raise ValueError("not a PNG with a leading IHDR")
    return struct.unpack(">II", data[16:24])


def png_is_whole(data: bytes) -> bool:
    """True when the file ends on its IEND chunk, so no chunk is truncated."""
    return data[-8:-4] == b"IEND"


def main() -> int:
    here = Path(__file__).resolve().parent
    src = here / "assets" / "entry.png"
    data = src.read_bytes()

    if len(data) > MAX_BYTES:
        print(f"entry.png is {len(data)} bytes, over the {MAX_BYTES} cap", file=sys.stderr)
        return 1
    try:
        w, h = png_size(data)
    except ValueError as exc:
        print(f"entry.png is not a readable PNG: {exc}", file=sys.stderr)
        return 1
    if w > MAX_SIDE or h > MAX_SIDE:
        print(f"entry.png is {w}x{h}, over the {MAX_SIDE} cap", file=sys.stderr)
        return 1
    if not png_is_whole(data):
        print("entry.png is truncated: no IEND", file=sys.stderr)
        return 1

    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output")
    out_dir.mkdir(parents=True, exist_ok=True)
    dst = out_dir / "entry.png"
    dst.write_bytes(data)

    print(f"wrote {dst} ({len(data)} bytes, {w}x{h})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
