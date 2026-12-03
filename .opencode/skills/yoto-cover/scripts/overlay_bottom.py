#!/usr/bin/env python3
"""Put a foreground band onto a finished cover.

    python3 overlay_bottom.py --cover cover.jpg --fg desk.png --out cover.jpg

The foreground is scaled to the card width and pinned to the bottom edge. Used
where the official character render carries a depth-of-field blur near the
floor: a painted desk or ledge sits in front of it, so the character reads as
seated behind the object instead of ending in a soft edge.
"""

import argparse
from PIL import Image

W, H = 638, 1011


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cover", required=True)
    ap.add_argument("--fg", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--bottom", type=float, default=0.0,
                    help="gap under the foreground, as a fraction of card height")
    args = ap.parse_args()

    base = Image.open(args.cover).convert("RGBA")
    fg = Image.open(args.fg).convert("RGBA")
    w = W
    h = max(1, int(fg.height * w / fg.width))
    fg = fg.resize((w, h), Image.LANCZOS)
    base.alpha_composite(fg, (0, H - h - int(H * args.bottom)))
    base.convert("RGB").save(args.out, quality=95)


if __name__ == "__main__":
    main()
