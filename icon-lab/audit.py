#!/usr/bin/env python3
"""Render a review sheet for each playlist: song title + its current icon.

Use this to judge icon quality at a glance — every icon is shown large (nearest
neighbour) and at the real 16x16 size the player shows.

    /usr/bin/python3 icon-lab/audit.py speech-therapy-cantonese-routines
    /usr/bin/python3 icon-lab/audit.py --all

Writes PNGs to icon-lab/review/<playlist>.png (gitignored).
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "icon-lab" / "review"
CACHE = Path("/tmp/opencode/icon-cache")

FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/arphic/uming.ttc",
]


def font(size: int) -> ImageFont.FreeTypeFont:
    for p in FONT_CANDIDATES:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def parse_tracks(ref: Path) -> list[tuple[str, str]]:
    rows = []
    for line in ref.read_text().splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 2 or not re.fullmatch(r"\d+", cells[0]):
            continue
        rows.append((cells[0], cells[1]))
    return rows


def get_icon(media_id: str) -> Image.Image:
    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / f"{media_id}.png"
    if not p.exists():
        req = urllib.request.Request(
            f"https://media-static.yotomedia.com/icons/{media_id}",
            headers={"User-Agent": "Mozilla/5.0"})
        p.write_bytes(urllib.request.urlopen(req, timeout=30).read())
    return Image.open(io.BytesIO(p.read_bytes())).convert("RGBA")


def sheet(folder: Path) -> Path:
    tracks = parse_tracks(folder / "reference.md")
    ij = folder / "icons.json"
    mapping = json.loads(ij.read_text()) if ij.exists() else {}
    title_font, small_font = font(20), font(14)
    W, row_h = 760, 70
    im = Image.new("RGB", (W, 60 + row_h * len(tracks) + 20), (250, 248, 242))
    d = ImageDraw.Draw(im)
    mapped = sum(1 for n, _ in tracks
                 if mapping.get(n) or mapping.get(f"{int(n):02d}"))
    d.text((16, 14), f"{folder.name}  ({len(tracks)} tracks, {mapped} icons mapped)",
           fill=(30, 30, 30), font=title_font)
    for i, (n, title) in enumerate(tracks):
        y = 60 + i * row_h
        key = f"{int(n):02d}"
        icon_val = mapping.get(key) or mapping.get(n)
        local = folder / "icons" / f"{key}.png"
        d.text((16, y + 22), key, fill=(120, 120, 120), font=small_font)
        d.text((54, y + 18), title[:26], fill=(20, 20, 20), font=title_font)
        if local.exists() or icon_val:
            try:
                ic = (Image.open(local).convert("RGBA") if local.exists()
                      else get_icon(icon_val.split("#", 1)[1]))
                big = ic.resize((56, 56), Image.NEAREST)
                for yy in range(0, 56, 8):
                    for xx in range(0, 56, 8):
                        if (xx // 8 + yy // 8) % 2:
                            d.rectangle((620 + xx, y + 7 + yy,
                                         620 + xx + 7, y + 7 + yy + 7),
                                        fill=(225, 225, 225))
                im.paste(big, (620, y + 7), big)
                small = ic.resize((16, 16), Image.NEAREST)
                im.paste(small, (700, y + 27), small)
            except Exception:
                d.text((620, y + 20), "ERR", fill=(200, 0, 0), font=small_font)
        else:
            d.text((620, y + 20), "(no icon)", fill=(200, 0, 0), font=small_font)
        d.line((16, y + row_h - 4, W - 16, y + row_h - 4), fill=(225, 220, 210))
    OUT.mkdir(parents=True, exist_ok=True)
    dst = OUT / f"{folder.name}.png"
    im.save(dst)
    return dst


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("playlists", nargs="*")
    ap.add_argument("--all", action="store_true", help="every playlist under playlists/")
    args = ap.parse_args()
    if args.all:
        names = sorted(p.name for p in (ROOT / "playlists").iterdir() if p.is_dir())
    elif args.playlists:
        names = args.playlists
    else:
        sys.exit("error: pass playlist names or --all")
    for name in names:
        folder = ROOT / "playlists" / name
        if not (folder / "reference.md").exists():
            print(f"skip {name}: no reference.md")
            continue
        dst = sheet(folder)
        print(f"sheet -> {dst}")


if __name__ == "__main__":
    main()
