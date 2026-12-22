#!/usr/bin/env python3
"""
Batch-convert source illustrations into 16x16 Yoto pixel icons.

  python3 build_icons.py src/ out/ [--crop 0.04] [--colors 0]

Every source is centre-cropped by a small margin, snapped to 16x16 with
nearest-neighbour sampling (keeps hard pixel edges) and optionally quantised
to a flat palette. Also writes contact-sheet.png for review.
"""

import argparse
from pathlib import Path

from PIL import Image, ImageDraw

EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def convert(src: Path, crop: float, colors: int) -> Image.Image:
    im = Image.open(src).convert("RGB")
    w, h = im.size
    side = min(w, h)
    mx = int(side * crop)
    box = ((w - side) // 2 + mx, (h - side) // 2 + mx,
           (w + side) // 2 - mx, (h + side) // 2 - mx)
    im = im.crop(box)
    small = im.resize((16, 16), Image.NEAREST)
    if colors:
        small = small.quantize(colors=colors, method=Image.MEDIANCUT,
                               dither=Image.NONE).convert("RGB")
    return small.convert("RGBA")


def contact_sheet(icons: list[tuple[str, Image.Image]], dst: Path) -> None:
    cell, pad, label = 128, 12, 22
    cols = min(5, len(icons))
    rows = (len(icons) + cols - 1) // cols
    w = pad + cols * (cell + pad)
    h = pad + rows * (cell + label + pad)
    sheet = Image.new("RGB", (w, h), (24, 24, 28))
    d = ImageDraw.Draw(sheet)
    for i, (name, im) in enumerate(icons):
        r, c = divmod(i, cols)
        x = pad + c * (cell + pad)
        y = pad + r * (cell + label + pad)
        sheet.paste(im.resize((cell, cell), Image.NEAREST), (x, y), im.resize((cell, cell), Image.NEAREST))
        d.text((x, y + cell + 4), name, fill=(200, 200, 210))
    sheet.save(dst)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("src", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--crop", type=float, default=0.04)
    ap.add_argument("--colors", type=int, default=0)
    ap.add_argument("--sheet", type=Path, default=None)
    args = ap.parse_args()

    args.out.mkdir(parents=True, exist_ok=True)
    made = []
    for f in sorted(p for p in args.src.iterdir() if p.suffix.lower() in EXTS):
        icon = convert(f, args.crop, args.colors)
        dst = args.out / (f.stem + ".png")
        icon.save(dst)
        made.append((f.stem, icon))
        print(f"{f.name} -> {dst.name}")
    sheet = args.sheet or (args.out.parent / "contact-sheet.png")
    contact_sheet(made, sheet)
    print(f"contact sheet: {sheet}")


if __name__ == "__main__":
    main()
