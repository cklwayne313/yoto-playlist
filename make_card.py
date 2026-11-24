#!/usr/bin/env python3
"""
Build a Yoto-friendly card from a folder of audio files.

Usage:
    ./make_card.py --src /path/to/songs
    ./make_card.py --src /path/to/songs --title "Farm Songs" --artist "Super Simple Songs"
    ./make_card.py --src /path/to/songs --trim     # cut dead air at start/end
    ./make_card.py --src /path/to/songs --stereo   # keep stereo (default: mono)

Output: card/ plus yoto-card.zip, ready to upload at yotoplay.com -> Make Your Own.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import zipfile
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent

EXTS = {".mp3", ".m4a", ".aac", ".wav", ".flac", ".ogg", ".opus", ".wma", ".aiff", ".aif"}
# Yoto is happy with 44.1 kHz MP3; mono keeps files small and suits one speaker.
SAMPLE_RATE = "44100"
BITRATE = "128k"
LOUDNESS = "loudnorm=I=-16:TP=-1.5:LRA=11"
TRIM = (
    "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.1,"
    "areverse,"
    "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.1,"
    "areverse"
)


def find_tool(name: str) -> str:
    local = Path.home() / ".local" / "bin" / name
    if local.exists():
        return str(local)
    found = shutil.which(name)
    if found:
        return found
    sys.exit(f"error: {name} not found (expected in ~/.local/bin or PATH)")


FFMPEG = find_tool("ffmpeg")
FFPROBE = find_tool("ffprobe")


def clean_title(path: Path) -> str:
    """'07 - BINGO (Noodle And Pals).mp3' -> 'BINGO (Noodle And Pals)'"""
    stem = re.sub(r"^[\s\-_\.]*\d{1,3}[\s\-_\.\)]*", "", path.stem)
    stem = re.sub(r"[_]+", " ", stem)
    stem = re.sub(r"\s{2,}", " ", stem).strip(" -_.")
    return stem or path.stem


def sort_key(path: Path):
    """Numbered files first, in numeric order; the rest alphabetically after them."""
    m = re.match(r"^\s*(\d{1,3})", path.name)
    return (0, int(m.group(1)), path.name.lower()) if m else (1, 0, path.name.lower())


def duration(path: Path) -> float:
    out = subprocess.run(
        [FFPROBE, "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)],
        capture_output=True, text=True,
    )
    try:
        return round(float(out.stdout.strip()), 1)
    except ValueError:
        return 0.0


def audio_inputs(src: Path) -> list[Path]:
    return sorted(
        (p for p in src.iterdir() if p.suffix.lower() in EXTS and not p.name.startswith(".")),
        key=sort_key,
    )


def convert(src: Path, dst: Path, title: str, track: int, total: int,
            album: str, artist: str, mono: bool, trim: bool, cover: Path | None) -> None:
    filters = [TRIM] if trim else []
    filters.append(LOUDNESS)

    cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", str(src)]
    if cover:
        cmd += ["-i", str(cover)]

    cmd += ["-map", "0:a:0"]
    if cover:
        cmd += ["-map", "1:v:0", "-c:v", "mjpeg", "-disposition:v:0", "attached_pic"]

    cmd += [
        "-ac", "1" if mono else "2",
        "-ar", SAMPLE_RATE,
        "-c:a", "libmp3lame",
        "-b:a", BITRATE,
        "-af", ",".join(filters),
        "-id3v2_version", "3",
        "-metadata", f"title={title}",
        "-metadata", f"track={track}/{total}",
        "-metadata", f"album={album}",
    ]
    if artist:
        cmd += ["-metadata", f"artist={artist}", "-metadata", f"album_artist={artist}"]
    cmd.append(str(dst))

    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        sys.exit(f"error converting {src.name}:\n{proc.stderr.strip()}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Build a Yoto card folder from audio files")
    ap.add_argument("--src", type=Path, default=HERE / "audio",
                    help="folder holding the source audio (default: ./audio)")
    ap.add_argument("--title", default="Farm Songs", help="playlist/album title")
    ap.add_argument("--artist", default="", help="artist name (optional)")
    ap.add_argument("--cover", type=Path, help="square cover image to embed")
    ap.add_argument("--out", type=Path, default=HERE / "card",
                    help="output folder (default: ./card)")
    ap.add_argument("--trim", action="store_true", help="trim leading/trailing silence")
    ap.add_argument("--stereo", action="store_true", help="keep stereo (default: mono)")
    args = ap.parse_args()

    src = args.src.expanduser().resolve()
    if not src.is_dir():
        sys.exit(f"error: source folder not found: {src}")

    files = audio_inputs(src)
    if not files:
        sys.exit(f"error: no audio files in {src}")

    out = args.out.expanduser().resolve()
    zip_path = out.parent / "yoto-card.zip"

    cover = args.cover.expanduser().resolve() if args.cover else None
    if cover and not cover.is_file():
        sys.exit(f"error: cover not found: {cover}")

    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.mp3"):
        old.unlink()

    total = len(files)
    manifest = {
        "title": args.title,
        "artist": args.artist,
        "tracks": [],
        "exported": date.today().isoformat(),
    }

    print(f"Converting {total} track(s) {src} -> {out}")
    for i, f in enumerate(files, start=1):
        title = clean_title(f)
        dst = out / f"{i:02d} - {title}.mp3"
        convert(f, dst, title, i, total, args.title, args.artist,
                mono=not args.stereo, trim=args.trim, cover=cover)
        dur = duration(dst)
        manifest["tracks"].append(
            {"track": i, "title": title, "file": dst.name, "seconds": dur, "source": f.name}
        )
        print(f"  {i:02d}  {title}  ({int(dur // 60)}:{int(dur % 60):02d})")

    manifest["total_seconds"] = round(sum(t["seconds"] for t in manifest["tracks"]), 1)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(out.glob("*.mp3")):
            z.write(f, f.name)
        z.write(out / "manifest.json", "manifest.json")

    secs = manifest["total_seconds"]
    print(f"\nDone: {total} tracks, {int(secs // 60)}m {int(secs % 60)}s total")
    print(f"Folder: {out}")
    print(f"Zip:    {zip_path}")


if __name__ == "__main__":
    main()
