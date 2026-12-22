#!/usr/bin/env python3
"""Local MCP server that turns YouTube audio into MP3 files with yt-dlp.

Run directly (stdio transport) or let OpenCode start it:

    .venv/bin/python youtube_mp3_mcp.py
"""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

import yt_dlp
from mcp.server.mcpserver import MCPServer

HOME = Path.home()
BASE_DIR = Path(__file__).resolve().parent


def _default_output_dir() -> Path:
    return Path(os.environ.get("YTMP3_OUTPUT_DIR", BASE_DIR / "downloads")).expanduser()


def _ffmpeg_location() -> str | None:
    configured = os.environ.get("YTMP3_FFMPEG")
    if configured:
        return configured
    found = shutil.which("ffmpeg")
    if found:
        return found
    fallback = HOME / ".local" / "bin" / "ffmpeg"
    return str(fallback) if fallback.exists() else None


def _resolve_dir(output_dir: str | None) -> Path:
    path = Path(output_dir).expanduser() if output_dir else _default_output_dir()
    if not path.is_absolute():
        path = (Path.cwd() / path).resolve()
    path.mkdir(parents=True, exist_ok=True)
    return path


def _base_opts(outdir: Path, playlist: bool) -> dict[str, Any]:
    template = (
        "%(playlist_title,playlist_id|)s/%(title)s [%(id)s].%(ext)s"
        if playlist
        else "%(title)s [%(id)s].%(ext)s"
    )
    opts: dict[str, Any] = {
        "format": "bestaudio/best",
        "outtmpl": str(outdir / template),
        "noplaylist": not playlist,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "retries": 5,
        "fragment_retries": 5,
        "concurrent_fragment_downloads": 4,
        "windowsfilenames": False,
        "restrictfilenames": False,
        "overwrites": False,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
    }
    ffmpeg = _ffmpeg_location()
    if ffmpeg:
        opts["ffmpeg_location"] = ffmpeg
    return opts


def _strip_junk_tags(path: Path) -> None:
    """Drop technical frames ffmpeg copies from the source container into ID3.

    yt-dlp's ffmpeg pass leaks `major_brand`, `compatible_brands`, `encoder`,
    etc. as TXXX/TSSE frames. Players show them as meaningless metadata.
    """
    try:
        from mutagen.id3 import ID3
    except ImportError:
        return
    try:
        tag = ID3(path)
    except Exception:  # noqa: BLE001 - missing or unreadable tag is fine
        return
    junk = [key for key in tag.keys() if key.startswith(("TXXX", "TSSE"))]
    if not junk:
        return
    for key in junk:
        del tag[key]
    if tag.keys():
        tag.save(path, v2_version=4)
    else:
        tag.delete(path)


def _duration(seconds: float | int | None) -> str:
    if not seconds:
        return "unknown"
    seconds = int(seconds)
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


mcp = MCPServer(
    "youtube",
    instructions=(
        "Local YouTube toolkit backed by yt-dlp and ffmpeg. Use youtube_to_mp3 to "
        "download a video's audio as MP3, youtube_video_info to inspect a URL "
        "first, and youtube_list_downloads to see what was already saved. "
        "Downloads land in the project's downloads/ directory unless output_dir "
        "is given."
    ),
)


@mcp.tool()
def youtube_to_mp3(
    url: str,
    quality: str = "192",
    output_dir: str | None = None,
    playlist: bool = False,
) -> str:
    """Download the audio of a YouTube video (or playlist) and convert it to MP3.

    Args:
        url: YouTube video, Shorts, or playlist URL (or a ytsearch query).
        quality: MP3 bitrate in kbps: 96, 128, 192, 256, or 320.
        output_dir: Destination folder. Defaults to <project>/downloads.
        playlist: When true, download every entry of a playlist URL.
    """
    bitrate = str(quality).strip().lower().replace("kbps", "").replace("k", "")
    if bitrate not in {"96", "128", "192", "256", "320"}:
        return json.dumps(
            {"ok": False, "error": f"Unsupported quality '{quality}'. Use 96, 128, 192, 256, or 320."}
        )

    outdir = _resolve_dir(output_dir)
    opts = _base_opts(outdir, playlist)
    opts["postprocessors"][0]["preferredquality"] = bitrate

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
    except yt_dlp.utils.DownloadError as exc:
        return json.dumps({"ok": False, "error": str(exc).strip()})
    except Exception as exc:  # noqa: BLE001 - surface any failure to the caller
        return json.dumps({"ok": False, "error": f"{type(exc).__name__}: {exc}"})

    if info is None:
        return json.dumps({"ok": False, "error": "yt-dlp returned no information for that URL."})

    entries = info.get("entries") if info.get("_type") == "playlist" else None
    items = [e for e in (entries or [info]) if e]

    results = []
    failures = []
    for entry in items:
        if entry.get("_type") == "playlist":
            continue
        mp3 = Path(ydl.prepare_filename(entry)).with_suffix(".mp3")
        if not mp3.exists():
            alt = outdir / entry.get("requested_downloads", [{}])[0].get("filepath", "")
            mp3 = alt.with_suffix(".mp3") if alt.name else mp3
        if mp3.exists():
            _strip_junk_tags(mp3)
            results.append(
                {
                    "title": entry.get("title"),
                    "artist": entry.get("uploader") or entry.get("channel"),
                    "duration": _duration(entry.get("duration")),
                    "file": str(mp3),
                    "size_mb": round(mp3.stat().st_size / 1_048_576, 2),
                }
            )
        else:
            failures.append(entry.get("title") or entry.get("id"))

    if not results:
        return json.dumps(
            {"ok": False, "error": "Download finished but no MP3 file was produced.", "failed": failures}
        )

    return json.dumps(
        {"ok": True, "count": len(results), "downloaded": results, "failed": failures or None},
        ensure_ascii=False,
    )


@mcp.tool()
def youtube_video_info(url: str) -> str:
    """Fetch metadata for a YouTube video or playlist without downloading anything."""
    opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": False,
        "extract_flat": "in_playlist",
    }
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except yt_dlp.utils.DownloadError as exc:
        return json.dumps({"ok": False, "error": str(exc).strip()})
    except Exception as exc:  # noqa: BLE001
        return json.dumps({"ok": False, "error": f"{type(exc).__name__}: {exc}"})

    if info is None:
        return json.dumps({"ok": False, "error": "No information returned for that URL."})

    if info.get("_type") == "playlist":
        entries = info.get("entries") or []
        return json.dumps(
            {
                "ok": True,
                "kind": "playlist",
                "title": info.get("title"),
                "uploader": info.get("uploader") or info.get("channel"),
                "entry_count": info.get("playlist_count") or len(entries),
                "entries": [
                    {
                        "title": e.get("title"),
                        "id": e.get("id"),
                        "duration": _duration(e.get("duration")),
                        "url": e.get("url") or e.get("webpage_url"),
                    }
                    for e in entries[:100]
                    if e
                ],
            },
            ensure_ascii=False,
        )

    return json.dumps(
        {
            "ok": True,
            "kind": "video",
            "id": info.get("id"),
            "title": info.get("title"),
            "artist": info.get("uploader") or info.get("channel"),
            "duration": _duration(info.get("duration")),
            "upload_date": info.get("upload_date"),
            "view_count": info.get("view_count"),
            "thumbnail": info.get("thumbnail"),
            "webpage_url": info.get("webpage_url"),
        },
        ensure_ascii=False,
    )


@mcp.tool()
def youtube_search(query: str, limit: int = 5) -> str:
    """Search YouTube and return candidate videos (no download)."""
    limit = max(1, min(int(limit), 25))
    opts = {"quiet": True, "no_warnings": True, "skip_download": True, "extract_flat": True}
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(f"ytsearch{limit}:{query}", download=False)
    except yt_dlp.utils.DownloadError as exc:
        return json.dumps({"ok": False, "error": str(exc).strip()})
    except Exception as exc:  # noqa: BLE001
        return json.dumps({"ok": False, "error": f"{type(exc).__name__}: {exc}"})

    entries = [e for e in (info or {}).get("entries") or [] if e]
    return json.dumps(
        {
            "ok": True,
            "query": query,
            "results": [
                {
                    "title": e.get("title"),
                    "id": e.get("id"),
                    "channel": e.get("channel") or e.get("uploader"),
                    "duration": _duration(e.get("duration")),
                    "url": e.get("url") or f"https://www.youtube.com/watch?v={e.get('id')}",
                }
                for e in entries
            ],
        },
        ensure_ascii=False,
    )


@mcp.tool()
def youtube_list_downloads(output_dir: str | None = None) -> str:
    """List MP3 files already downloaded, newest first."""
    outdir = _resolve_dir(output_dir)
    files = sorted(outdir.rglob("*.mp3"), key=lambda p: p.stat().st_mtime, reverse=True)
    return json.dumps(
        {
            "ok": True,
            "directory": str(outdir),
            "count": len(files),
            "files": [
                {
                    "name": f.name,
                    "path": str(f),
                    "size_mb": round(f.stat().st_size / 1_048_576, 2),
                }
                for f in files
            ],
        },
        ensure_ascii=False,
    )


if __name__ == "__main__":
    print(f"[youtube-mcp] ffmpeg={_ffmpeg_location()} out={_default_output_dir()}", file=sys.stderr)
    mcp.run(transport="stdio")
