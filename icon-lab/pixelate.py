#!/usr/bin/env python3
"""
Turn a square illustration into a crisp Yoto 16x16 pixel-art icon.

  python3 pixelate.py art.png out.png [--colors 12] [--preview 320]

Pipeline: centre-crop -> area-downscale to 16x16 -> limited palette (no
dithering, so every pixel is a flat colour) -> save PNG + an upscaled
nearest-neighbour preview for review.
"""

import argparse
from pathlib import Path

from PIL import Image


def pixelate(src: Path, dst: Path, colors: int, preview: int) -> None:
    img = Image.open(src).convert("RGBA")
    side = min(img.size)
    left = (img.width - side) // 2
    top = (img.height - side) // 2
    img = img.crop((left, top, left + side, top + side))

    small = img.resize((16, 16), Image.BOX)
    rgb = small.convert("RGB").quantize(colors=colors, method=Image.MEDIANCUT,
                                       dither=Image.NONE)
    icon = rgb.convert("RGBA")
    dst.parent.mkdir(parents=True, exist_ok=True)
    icon.save(dst)

    big = icon.resize((preview, preview), Image.NEAREST)
    big.save(dst.with_name(dst.stem + "-preview.png"))
    print(f"{dst}  16x16, {colors} colours  preview: {dst.stem}-preview.png")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", type=Path)
    ap.add_argument("dst", type=Path)
    ap.add_argument("--colors", type=int, default=12)
    ap.add_argument("--preview", type=int, default=320)
    args = ap.parse_args()
    pixelate(args.src, args.dst, args.colors, args.preview)


if __name__ == "__main__":
    main()
