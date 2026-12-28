#!/usr/bin/env python3
"""Build a 16x16 Yoto chapter icon from a song-video frame (or a local image).

The best source for a custom card is the song's own video: the word-card art
or key illustration the child already recognises.  This tool downloads a
360p copy, grabs one frame, crops the subject, knocks out the flat background,
shrinks it to 16x16 with a small palette and can add a dark pixel outline so it
reads on small screens.

Examples:
    # preview + save only (no Yoto call)
    /usr/bin/python3 icon-lab/frame_icon.py cantonese-transport-songs 07 \
        --video https://youtu.be/XIMZD1dPAHU --time 22 \
        --crop 60,30,580,215 --outline

    # upload and patch the live card + icons.json
    /usr/bin/python3 icon-lab/frame_icon.py cantonese-transport-songs 07 \
        --video XIMZD1dPAHU --time 22 --crop 60,30,580,215 --outline --apply

Crop coordinates are pixels on the 640x360 frame (formats 134/133/160).
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
import types
from collections import deque
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import yoto_upload as y  # noqa: E402

VENV = ROOT / ".venv"


def video_id(value: str) -> str:
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", value):
        return value
    m = re.search(r"(?:v=|youtu\.be/|shorts/|embed/)([A-Za-z0-9_-]{11})", value)
    if not m:
        sys.exit(f"error: cannot find a YouTube id in {value!r}")
    return m.group(1)


def find_tool(name: str) -> str:
    for cand in (str(VENV / "bin" / name), shutil.which(name)):
        if cand and Path(cand).exists():
            return cand
    sys.exit(f"error: {name} not found (expected in .venv/bin or on PATH)")


def grab_frame(video: str, time: float, cache: Path) -> Image.Image:
    vid = video_id(video)
    cache.mkdir(parents=True, exist_ok=True)
    mp4 = cache / f"{vid}-360.mp4"
    if not mp4.exists():
        ytdlp = find_tool("yt-dlp")
        cmd = [ytdlp, "-q", "--no-warnings", "-f", "134/133/160",
               "-o", str(mp4), f"https://youtu.be/{vid}"]
        subprocess.run(cmd, check=True)
    ffmpeg = find_tool("ffmpeg")
    with tempfile.TemporaryDirectory() as td:
        frame = Path(td) / "frame.png"
        subprocess.run([ffmpeg, "-v", "error", "-y", "-ss", str(time),
                        "-i", str(mp4), "-frames:v", "1", str(frame)], check=True)
        return Image.open(frame).convert("RGB")


def key_flat_background(im: Image.Image, tol: int = 28) -> Image.Image:
    """Flood-fill the flat background in from the corners to transparency."""
    im = im.convert("RGBA")
    w, h = im.size
    px = im.load()
    corners = [px[0, 0], px[w - 1, 0], px[0, h - 1], px[w - 1, h - 1]]

    def close(a, b) -> bool:
        return max(abs(a[0] - b[0]), abs(a[1] - b[1]), abs(a[2] - b[2])) <= tol

    seen = [[False] * w for _ in range(h)]
    dq: deque[tuple[int, int]] = deque()

    def seed(x: int, y: int) -> None:
        if not seen[y][x] and any(close(px[x, y], c) for c in corners):
            seen[y][x] = True
            dq.append((x, y))

    for x in range(w):
        seed(x, 0)
        seed(x, h - 1)
    for y in range(h):
        seed(0, y)
        seed(w - 1, y)

    while dq:
        x, y = dq.popleft()
        r, g, b, _ = px[x, y]
        px[x, y] = (r, g, b, 0)
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and not seen[ny][nx]:
                if any(close(px[nx, ny], c) for c in corners):
                    seen[ny][nx] = True
                    dq.append((nx, ny))
    return im


def make_icon(im: Image.Image, *, crop: tuple[int, int, int, int] | None = None,
              key_bg: bool = True, colors: int = 16, pad: int = 1,
              outline: bool = False, tol: int = 28,
              resample: str = "lanczos") -> Image.Image:
    if crop:
        im = im.crop(crop)
    if key_bg:
        im = key_flat_background(im, tol)
    else:
        im = im.convert("RGBA")
    bbox = im.getchannel("A").getbbox()
    if not bbox:
        sys.exit("error: nothing left after background removal — adjust --crop/--tol")
    im = im.crop(bbox)
    w, h = im.size
    maxside = 16 - 2 * pad
    scale = min(maxside / w, maxside / h)
    nw, nh = max(1, round(w * scale)), max(1, round(h * scale))
    r, g, b, a = im.split()
    bg = Image.new("RGB", im.size, (255, 255, 255))
    bg.paste(Image.merge("RGB", (r, g, b)), (0, 0), a)
    method = {"lanczos": Image.LANCZOS, "nearest": Image.NEAREST,
              "bilinear": Image.BILINEAR}[resample]
    small_rgb = bg.resize((nw, nh), method)
    small_a = a.resize((nw, nh), method).point(lambda v: 255 if v >= 100 else 0)
    if colors:
        small_rgb = small_rgb.quantize(colors=colors, method=Image.MEDIANCUT,
                                       dither=Image.NONE).convert("RGB")
    out = Image.new("RGBA", (nw, nh), (0, 0, 0, 0))
    out.paste(small_rgb, (0, 0), small_a)
    canvas = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    canvas.alpha_composite(out, ((16 - nw) // 2, (16 - nh) // 2))

    if outline:
        srcp = canvas.load()
        new = canvas.copy()
        np = new.load()
        ink = (35, 35, 45, 255)
        for yy in range(16):
            for xx in range(16):
                if srcp[xx, yy][3] == 0:
                    for nx, ny in ((xx + 1, yy), (xx - 1, yy),
                                   (xx, yy + 1), (xx, yy - 1)):
                        if 0 <= nx < 16 and 0 <= ny < 16 and srcp[nx, ny][3] > 0:
                            np[xx, yy] = ink
                            break
        canvas = new
    return canvas


def apply_to_card(playlist: str, key: str, icon_path: Path) -> None:
    folder = ROOT / "playlists" / playlist
    cfg = json.loads((folder / "playlist.json").read_text())
    card_id = cfg.get("cardId") or y.die(f"{playlist} has no cardId yet")
    token = y.access_token(types.SimpleNamespace(client_id=None))
    media = y.upload_icon(icon_path, token)
    card = y.api("GET", f"/content/{card_id}", token)["card"]
    hit = None
    for ch in card["content"]["chapters"]:
        if ch["key"] == key:
            hit = ch
            break
    if not hit:
        y.die(f"{playlist}: no chapter {key} on card {card_id}")
    hit.setdefault("display", {})["icon16x16"] = media
    for t in hit.get("tracks", []):
        t.setdefault("display", {})["icon16x16"] = media
    card["cardId"] = card_id
    y.api("POST", "/content", token, payload=card)

    ij = folder / "icons.json"
    mapping = json.loads(ij.read_text()) if ij.exists() else {}
    mapping[key] = media
    ij.write_text(json.dumps(dict(sorted(mapping.items())), indent=2) + "\n")
    print(f"applied {playlist} {key} -> {media}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("playlist")
    ap.add_argument("chapter", help="chapter number, e.g. 9 or 09")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--video", help="YouTube URL or 11-char video id")
    src.add_argument("--image", type=Path, help="local image instead of a video frame")
    ap.add_argument("--time", type=float, default=0, help="frame time in seconds")
    ap.add_argument("--crop", default="",
                    help="x0,y0,x1,y1 in frame pixels (omit for the whole frame)")
    ap.add_argument("--no-key", action="store_true",
                    help="keep the background instead of flood-filling it out")
    ap.add_argument("--colors", type=int, default=16, help="palette size (0 keeps full colour)")
    ap.add_argument("--pad", type=int, default=1)
    ap.add_argument("--outline", action="store_true")
    ap.add_argument("--tol", type=int, default=28)
    ap.add_argument("--resample", choices=["lanczos", "nearest", "bilinear"],
                    default="lanczos")
    ap.add_argument("--apply", action="store_true", help="upload and patch the Yoto card")
    args = ap.parse_args()

    folder = ROOT / "playlists" / args.playlist
    if not folder.is_dir():
        sys.exit(f"error: no playlist {args.playlist!r}")
    key = f"{int(args.chapter):02d}"
    crop = tuple(int(x) for x in args.crop.split(",")) if args.crop else None
    if crop and len(crop) != 4:
        sys.exit("error: --crop must be x0,y0,x1,y1")

    if args.image:
        im = Image.open(args.image).convert("RGB")
    else:
        im = grab_frame(args.video, args.time, Path("/tmp/opencode/vid"))
    if crop:
        print(f"source frame: {im.size[0]}x{im.size[1]}, crop {crop}")

    icon = make_icon(im, crop=crop, key_bg=not args.no_key, colors=args.colors,
                     pad=args.pad, outline=args.outline, tol=args.tol,
                     resample=args.resample)
    out = folder / "icons" / f"{key}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    icon.save(out)
    print(f"saved {out}")
    if args.apply:
        apply_to_card(args.playlist, key, out)
    else:
        print("preview only — add --apply to upload and patch the card")


if __name__ == "__main__":
    main()
