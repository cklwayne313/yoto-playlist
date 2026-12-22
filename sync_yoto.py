#!/usr/bin/env python3
"""Sync a playlist's reference.md into its audio/ folder.

Reads ``playlists/<name>/reference.md`` in this repo, downloads every track
that is not already present into ``playlists/<name>/audio/``, names files
``NN - Track.mp3``, and applies the track's Trim cut if the table has one.

Tables may carry a ``Trim`` column (``m:ss``): that much is cut from the head
of the track to drop the shared intro jingle. ``—`` or ``0:00`` means no cut.
The cut is applied once and recorded in ``audio/.trims.json``, so a re-run
never cuts the same head twice; if a reference asks for *less* trim than a
file already carries, the track is downloaded again.

    ./sync_yoto.py                       # every playlist with missing tracks
    ./sync_yoto.py --playlist moana      # just one (repeatable)
    ./sync_yoto.py --dry-run             # show what would happen
    ./sync_yoto.py --workers 6           # more parallel downloads

Or use the playlist CLI, which wraps this:

    ./playlist.py sync moana
    ./playlist.py publish moana          # sync + build + upload

Re-running is safe: existing files are skipped. Tracks whose reference length
differs by 15s or more are reported at the end, and any failed link is listed
with YouTube's error instead of being silently dropped. Covers live in the
playlist folder itself (``cover.jpg`` for the shelf, ``cover.png`` square for
upload) — this script never touches them.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from collections import namedtuple
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def _ensure_deps() -> None:
    """Re-exec under the repo venv when yt-dlp/mcp are missing here."""
    try:
        import yt_dlp, mcp  # noqa: F401
        return
    except ImportError:
        pass
    venv = HERE / ".venv" / "bin" / "python"
    if venv.exists() and str(venv) != sys.executable:
        import os
        os.execv(str(venv), [str(venv), str(Path(__file__).resolve()), *sys.argv[1:]])
    sys.exit("error: yt-dlp/mcp missing — run: .venv/bin/pip install -r requirements.txt")


_ensure_deps()

import youtube_mp3_mcp as srv  # noqa: E402

DEFAULT_REPO = Path(
    __import__("os").environ.get("YOTO_REPO", HERE / "playlists")
).expanduser()

PARSE = re.compile(r"^\|\s*(\d+)\s*\|(.+)$", re.M)
YOUTU = re.compile(r"https://(?:www\.)?youtu(?:\.be|be\.com)/\S+")
TRIM_FILE = ".trims.json"

# Applied trim per file, so re-running never cuts the same intro twice.
Track = namedtuple("Track", "number title length channel link trim")


def _column_index(header: list[str], *names: str) -> int | None:
    for i, cell in enumerate(header):
        if cell in names:
            return i
    return None


def trim_seconds(text: str) -> int:
    """Parse a 'Trim' cell: '0:12' -> 12, '—' / blank / '0:00' -> 0."""
    match = re.search(r"(\d+):(\d\d)", text or "")
    return int(match.group(1)) * 60 + int(match.group(2)) if match else 0


def parse_tracks(md: Path) -> list[Track]:
    """Return one Track per linked row, using the table header for columns.

    The reference tables gained a `Trim` column; older tables do not have one,
    so column positions are read from the header instead of hard-coded.
    """
    text = md.read_text(encoding="utf-8")
    header = next(
        ([c.strip() for c in line.strip().strip("|").split("|")]
         for line in text.splitlines()
         if line.strip().startswith("|") and re.search(r"\b(?:Listen|聽)\b", line)),
        [],
    )
    length_at = _column_index(header, "Length", "長度")
    trim_at = _column_index(header, "Trim")
    channel_at = _column_index(header, "Channel", "頻道", "Focus", "Target")

    tracks = []
    for num, rest in PARSE.findall(text):
        cells = [c.strip() for c in rest.split("|")]
        link = next((c for c in cells if YOUTU.search(c)), None)
        if not link:
            continue

        def cell(index: int | None) -> str:
            # Data rows start at the header's second column (the number is first).
            return cells[index - 1] if index and 0 <= index - 1 < len(cells) else ""

        title = re.sub(r"\s+", " ", cells[0]).replace("/", "-")
        length = cell(length_at) if length_at else next(
            (c for c in cells[1:] if re.fullmatch(r"\d+:\d\d", c)), ""
        )
        tracks.append(
            Track(int(num), title, length, cell(channel_at),
                  link.rstrip(")"), trim_seconds(cell(trim_at)))
        )
    return tracks


def track_seconds(text: str) -> int:
    parts = [int(p) for p in text.split(":")]
    return sum(v * 60**i for i, v in enumerate(reversed(parts)))


def media_seconds(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True,
    ).stdout
    return float(out or 0)


def load_trims(folder: Path) -> dict[str, int]:
    """Read the applied-trim map; a missing or corrupt file just means 'none'."""
    try:
        raw = json.loads((folder / TRIM_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {name: int(value) for name, value in raw.items()
            if isinstance(value, (int, float)) and int(value) > 0}


def save_trims(folder: Path, trims: dict[str, int]) -> None:
    tmp = folder / f"{TRIM_FILE}.tmp"
    tmp.write_text(json.dumps(trims, ensure_ascii=False, indent=0, sort_keys=True) + "\n",
                   encoding="utf-8")
    tmp.replace(folder / TRIM_FILE)


def trim_start(path: Path, seconds: float) -> None:
    """Drop `seconds` from the head of an MP3 without re-encoding."""
    tmp = path.with_name(f".{path.stem}.trim.mp3")
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-ss", f"{seconds:.3f}", "-i", str(path),
         "-map_metadata", "-1", "-c", "copy", str(tmp)],
        check=True,
    )
    tmp.replace(path)
    srv._strip_junk_tags(path)


def track_file(folder: Path, track: Track) -> Path:
    return folder / f"{track.number:02d} - {track.title}.mp3"


def download_one(folder: Path, num: int, title: str, link: str, quality: str):
    target = folder / f"{num:02d} - {title}.mp3"
    if target.exists():
        return "skip", target
    result = json.loads(srv.youtube_to_mp3(link, quality=quality, output_dir=str(folder)))
    if not result.get("ok"):
        raise RuntimeError(str(result.get("error", "unknown error")))
    produced = Path(result["downloaded"][0]["file"])
    if produced.exists() and produced != target:
        produced.replace(target)
    return "download", target


def cover_state(folder: Path) -> str:
    if (folder / "cover.jpg").exists():
        return "cover.jpg"
    if (folder / "cover.png").exists():
        return "cover.png"
    return "absent"


def sync(name: str, repo: Path, quality: str, workers: int, dry_run: bool, quiet: bool):
    """Download missing tracks for one playlist into playlists/<name>/audio/."""
    md = repo / name / "reference.md"
    tracks = parse_tracks(md)
    folder = repo / name / "audio"
    stats = {"download": 0, "skip": 0, "fail": 0, "trim": 0}
    failures: list[tuple[int, str, str]] = []
    mismatches: list[str] = []
    started = time.time()

    trims = load_trims(folder) if folder.is_dir() else {}
    to_download: list[Track] = []
    to_trim: list[tuple[Track, int]] = []
    for track in tracks:
        path = track_file(folder, track)
        if not path.exists():
            to_download.append(track)
            continue
        applied = trims.get(path.name, 0)
        if applied == track.trim:
            continue
        if applied < track.trim:
            to_trim.append((track, track.trim - applied))
        else:
            # The reference now asks for less trim than the file carries, so the
            # missing head cannot be recovered: fetch the full track again.
            if not dry_run:
                path.unlink()
                trims.pop(path.name, None)
            to_download.append(track)

    if dry_run:
        extra = f", {len(to_trim)} to trim" if to_trim else ""
        print(f"{name}: {len(tracks)} tracks, {len(to_download)} missing{extra}, "
              f"cover {cover_state(repo / name)}")
        return stats, failures, mismatches

    folder.mkdir(parents=True, exist_ok=True)

    for track, delta in to_trim:
        trim_start(track_file(folder, track), delta)
        trims[track_file(folder, track).name] = track.trim
        save_trims(folder, trims)
        if not quiet:
            print(f"  {name} #{track.number:02d} {track.title[:48]} (trim {delta}s)")

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {
            pool.submit(download_one, folder, t.number, t.title, t.link, quality): t
            for t in to_download
        }
        for future in futures:
            track = futures[future]
            try:
                state, path = future.result()
                if track.trim:
                    trim_start(path, track.trim)
                stats[state] += 1
                if track.trim:
                    trims[path.name] = track.trim
                    save_trims(folder, trims)
                if not quiet:
                    print(f"  {name} #{track.number:02d} {track.title[:56]}")
            except Exception as exc:  # noqa: BLE001 - report every failure
                stats["fail"] += 1
                failures.append((track.number, track.title, str(exc)[:120]))
    stats["skip"] = len(tracks) - len(to_download) - len(to_trim)
    stats["trim"] = len(to_trim)

    for track in tracks:
        path = track_file(folder, track)
        if path.exists() and track.length:
            expected = track_seconds(track.length) - track.trim
            got = media_seconds(path)
            delta = got - expected
            if abs(delta) >= 15:
                mismatches.append(
                    f"  #{track.number:<2} {track.title[:40]:<40} ref {track.length:>5} "
                    f"file {int(got) // 60}:{int(got) % 60:02d} {delta:+.0f}s"
                )

    total = sum(media_seconds(f) for f in folder.glob("*.mp3"))
    trimmed = f", {stats['trim']} trimmed" if stats["trim"] else ""
    print(f"{name}: {stats['download']} new, {stats['skip']} skipped{trimmed}, {stats['fail']} failed | "
          f"{len(list(folder.glob('*.mp3')))} tracks, {int(total // 60)}:{int(total % 60):02d} | "
          f"cover {cover_state(repo / name)} | {time.time() - started:.0f}s")
    return stats, failures, mismatches


def main() -> int:
    ap = argparse.ArgumentParser(description="Download reference.md tracks into playlists/<name>/audio/.")
    ap.add_argument("--repo", type=Path, default=DEFAULT_REPO, help="folder holding playlist folders")
    ap.add_argument("--playlist", action="append", dest="playlists", help="playlist name (repeatable)")
    ap.add_argument("--quality", default="192", help="MP3 bitrate in kbps (default 192)")
    ap.add_argument("--workers", type=int, default=4, help="parallel downloads (default 4)")
    ap.add_argument("--dry-run", action="store_true", help="only report what is missing")
    ap.add_argument("--quiet", action="store_true", help="hide per-track lines")
    args = ap.parse_args()

    repo = args.repo.expanduser()
    if not repo.is_dir():
        print(f"repo not found: {repo}", file=sys.stderr)
        return 2

    available = sorted(p.name for p in repo.iterdir() if (p / "reference.md").exists())
    names = args.playlists or available
    unknown = sorted(set(names) - set(available))
    if unknown:
        print(f"unknown playlist(s): {', '.join(unknown)}", file=sys.stderr)
        return 2

    totals = {"download": 0, "skip": 0, "fail": 0, "trim": 0}
    all_failures: list[tuple[str, int, str, str]] = []
    all_mismatches: dict[str, list[str]] = {}

    for name in names:
        stats, failures, mismatches = sync(
            name, repo, args.quality, args.workers, args.dry_run, args.quiet
        )
        for key in totals:
            totals[key] += stats[key]
        all_failures += [(name, *f) for f in failures]
        if mismatches:
            all_mismatches[name] = mismatches

    if not args.dry_run:
        trimmed = f", {totals['trim']} trimmed" if totals["trim"] else ""
        print(f"\nTotal: {totals['download']} downloaded, {totals['skip']} already present{trimmed}, "
              f"{totals['fail']} failed across {len(names)} playlist(s)")

    if all_failures:
        print("\nFailed tracks:")
        for name, num, title, err in all_failures:
            print(f"  {name} #{num} {title}: {err}")

    if all_mismatches:
        print("\nLength mismatches (>= 15s vs reference.md):")
        for name, lines in all_mismatches.items():
            print(f"{name}:")
            print("\n".join(lines))

    return 1 if all_failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
