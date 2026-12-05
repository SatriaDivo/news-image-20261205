"""Put the day's finished card where the grader reads it.

The card itself is drawn ahead of grading and committed as `assets/entry.png`; this program's whole
job is to copy those bytes to the output directory, after checking that what it is about to hand over
is really a PNG of the expected shape. That is deliberate. Drawing at grade time would make the
graded artifact depend on the host's fonts, on the clock, and on a renderer that could be edited
after the fact; copying a committed file makes the artifact the file, byte for byte, and makes two
runs of this program provably identical.

What is checked before anything is written:

  * the file exists and says it is a PNG in its first eight bytes;
  * its IHDR is readable and gives a square canvas of the size the card is built at;
  * it ends with an IEND chunk, so a truncated copy cannot pass;
  * it is small enough for the grader's own size cap.

A failed check exits non-zero with the reason on stderr, rather than writing a file that would be
graded as a broken card.

Paths come from the environment, with the grader's own defaults:

  MAKEFUN_INPUT_DIR   ignored; this entry reads nothing per case
  MAKEFUN_OUTPUT_DIR  where entry.png is written (default /output)
"""

import os
import struct
import sys

EXPECTED_SIDE = 1024
SIZE_CAP = 1024 * 1024          # the grader refuses an entry image above this


def fail(reason):
    print(f"main.py: {reason}", file=sys.stderr)
    return 1


def png_signature(data):
    return data[:8] == b"\x89PNG\r\n\x1a\n"


def ihdr(data):
    """Width and height from the IHDR chunk, which a PNG must carry first."""
    if len(data) < 33:
        raise ValueError("file is shorter than a PNG header")
    length, kind = struct.unpack(">I4s", data[8:16])
    if kind != b"IHDR" or length != 13:
        raise ValueError("the first chunk is not an IHDR")
    width, height, depth, colour = struct.unpack(">IIBB", data[16:26])
    return width, height, depth, colour


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "assets", "entry.png")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    dst = os.path.join(out_dir, "entry.png")

    if not os.path.exists(src):
        return fail(f"no card at {src}")

    data = open(src, "rb").read()

    if not png_signature(data):
        return fail("the card does not begin with the PNG signature")
    try:
        width, height, depth, colour = ihdr(data)
    except (ValueError, struct.error) as exc:
        return fail(f"unreadable header: {exc}")
    if width != EXPECTED_SIDE or height != EXPECTED_SIDE:
        return fail(f"the card is {width}x{height}, not {EXPECTED_SIDE}x{EXPECTED_SIDE}")
    if depth != 8 or colour not in (2, 6):
        return fail(f"the card is {depth}-bit colour type {colour}, not an 8-bit RGB or RGBA image")
    if not data.rstrip(b"\x00").endswith(b"IEND\xaeB`\x82"):
        return fail("the card has no IEND chunk, so it is truncated")
    if len(data) > SIZE_CAP:
        return fail(f"the card is {len(data)} B, above the {SIZE_CAP} B cap")

    os.makedirs(out_dir, exist_ok=True)
    with open(dst, "wb") as f:
        f.write(data)

    print(f"wrote {dst} ({len(data)} bytes, {width}x{height})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
