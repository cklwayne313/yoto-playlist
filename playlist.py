#!/usr/bin/env python3
"""
Manage the playlists under playlists/<name>/.

The full pipeline, one folder per playlist:

  ./playlist.py init dinosaur-songs --youtube <url>   # reference.md from a YouTube link
  ./playlist.py sync dinosaur-songs    # download missing tracks from reference.md
  ./playlist.py build dinosaur-songs   # normalise audio/ -> build/ + zip
  ./playlist.py upload dinosaur-songs  # create/update the Yoto playlist
  ./playlist.py publish dinosaur-songs # sync + build + upload in one go

  ./playlist.py new farm-songs --title "Farm Songs" --artist "Super Simple Songs"
  ./playlist.py verify farm-songs      # read the card back from Yoto
  ./playlist.py status farm-songs      # show local config + cardId
  ./playlist.py list                   # every playlist, cardId + build count

Each playlist is one folder:

  playlists/<name>/
    reference.md      track list + YouTube links (the source of truth)
    playlist.json     title, artist, description, cardId, cover, icons, trim
    audio/            downloaded source tracks (gitignored)
    build/            generated MP3s + manifest + created.json (gitignored)
    cover.jpg         shelf artwork (print/web)   cover.png   square upload art
    icons.json        optional per-track icon map
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLAYLISTS = HERE / "playlists"


def playlist_dir(args) -> Path:
    d = PLAYLISTS / args.name
    if not d.is_dir():
        sys.exit(f"error: no playlist {args.name!r} in {PLAYLISTS}\n"
                 f"hint: ./playlist.py new {args.name} --title \"...\"")
    return d


def config(d: Path) -> dict:
    path = d / "playlist.json"
    if not path.exists():
        sys.exit(f"error: {path} missing")
    return json.loads(path.read_text())


def save(d: Path, cfg: dict) -> None:
    (d / "playlist.json").write_text(json.dumps(cfg, indent=2) + "\n")


def run(cmd: list[str]) -> None:
    proc = subprocess.run(cmd)
    if proc.returncode != 0:
        sys.exit(proc.returncode)


def opt(cfg: dict, key: str, default=None):
    value = cfg.get(key, default)
    return value


VENV_PY = HERE / ".venv" / "bin" / "python"


def py_with_yt_dlp() -> str:
    """Python that has yt-dlp/mcp/mutagen — the repo venv when present."""
    return str(VENV_PY) if VENV_PY.exists() else sys.executable


def ensure_config(d: Path) -> Path:
    """playlist.json must exist; scaffold it from reference.md's title if not."""
    if (d / "playlist.json").exists():
        return d
    ref = d / "reference.md"
    title = d.name.replace("-", " ").title()
    if ref.exists():
        for line in ref.read_text(encoding="utf-8").splitlines():
            if line.startswith("# "):
                title = line[2:].strip()
                break
    cfg = {
        "title": title,
        "artist": "",
        "description": "",
        "cardId": "",
        "cover": "cover.png",
        "icons": "",
        "audio": "audio",
        "build": "build",
        "trim": True,
    }
    save(d, cfg)
    print(f"scaffolded {d / 'playlist.json'} from reference.md — "
          f"check the title/artist, then re-run")
    return d


def cmd_list() -> None:
    if not PLAYLISTS.is_dir():
        print("no playlists yet — ./playlist.py new <name> --title \"...\"")
        return
    for d in sorted(p for p in PLAYLISTS.iterdir() if p.is_dir()):
        try:
            c = config(d)
        except SystemExit:
            continue
        card = c.get("cardId") or "not uploaded"
        tracks = len(list((d / "build").glob("*.mp3"))) if (d / "build").is_dir() else 0
        print(f"{d.name:<20} {c.get('title',''):<28} {card:<12} {tracks} built")


def cmd_new(args) -> None:
    d = PLAYLISTS / args.name
    if d.exists():
        sys.exit(f"error: {d} already exists")
    (d / "audio").mkdir(parents=True)
    (d / "build").mkdir()
    cfg = {
        "title": args.title,
        "artist": args.artist or "",
        "description": args.description or "",
        "cardId": "",
        "cover": "cover.png",
        "icons": "",
        "audio": "audio",
        "build": "build",
        "trim": True,
    }
    save(d, cfg)
    print(f"Created {d}")
    print(f"  1. drop the MP3s into {d / 'audio'}")
    print(f"  2. add {d / 'cover.png'} (square)")
    print(f"  3. ./playlist.py build {args.name}")
    print(f"  4. ./playlist.py upload {args.name}")


def cmd_sync(args) -> None:
    """Download missing tracks from reference.md into audio/ (sync_yoto.py)."""
    d = playlist_dir(args)
    if not (d / "reference.md").exists():
        sys.exit(f"error: no reference.md in {d} — nothing to download from")
    cmd = [py_with_yt_dlp(), str(HERE / "sync_yoto.py"), "--playlist", args.name]
    if args.quality:
        cmd += ["--quality", str(args.quality)]
    if args.workers:
        cmd += ["--workers", str(args.workers)]
    if args.dry_run:
        cmd.append("--dry-run")
    if args.quiet:
        cmd.append("--quiet")
    run(cmd)


def cmd_publish(args) -> None:
    """sync + build + upload in one go."""
    playlist_dir(args)
    print(f"== sync {args.name}")
    cmd_sync(args)
    if args.dry_run:
        print(f"dry run: stopping after sync ({args.name})")
        return
    print(f"== build {args.name}")
    cmd_build(args)
    print(f"== upload {args.name}")
    cmd_upload(args)


def _duration_seconds(text: str) -> int:
    parts = [int(p) for p in text.split(":") if p.isdigit()]
    return sum(v * 60 ** i for i, v in enumerate(reversed(parts)))


def cmd_init(args) -> None:
    """Scaffold reference.md + playlist.json from a YouTube playlist or video."""
    d = PLAYLISTS / args.name
    if d.exists():
        sys.exit(f"error: {d} already exists")
    snippet = (
        "import sys; sys.path.insert(0, '.');"
        " import youtube_mp3_mcp as m;"
        " print(m.youtube_video_info(sys.argv[1]))"
    )
    out = subprocess.run(
        [py_with_yt_dlp(), "-c", snippet, args.youtube],
        capture_output=True, text=True, cwd=str(HERE),
    )
    if out.returncode != 0:
        sys.exit(f"error: metadata fetch failed\n{out.stderr.strip()}")
    info = json.loads(out.stdout or "{}")
    if not info.get("ok"):
        sys.exit(f"error: {info.get('error', 'unknown error')}")

    if info.get("kind") == "playlist":
        title = args.title or info.get("title") or args.name.replace("-", " ").title()
        channel = info.get("uploader") or ""
        entries = [
            (e.get("title") or "?", e.get("duration") or "", e.get("url") or "")
            for e in _entries_of(info)
        ]
    else:
        title = args.title or info.get("title") or args.name.replace("-", " ").title()
        channel = info.get("artist") or ""
        entries = [(info.get("title") or "?", info.get("duration") or "",
                    info.get("webpage_url") or args.youtube)]

    total = sum(_duration_seconds(dur) for _, dur, _ in entries)
    runtime = f"{total // 60}:{total % 60:02d}" if total else "?"

    (d / "audio").mkdir(parents=True)
    (d / "build").mkdir()
    rows = [
        f"| {i} | {title_} | {dur} | {channel} | {url} |"
        for i, (title_, dur, url) in enumerate(entries, start=1)
    ]
    ref = "\n".join([
        f"# {title}",
        "",
        f"**Inspired by:** {args.youtube}",
        "**Cover:** `cover.jpg`",
        f"**Tracks:** {len(entries)} · **Runtime:** {runtime} · **Status:** draft",
        "",
        "| # | Track | Length | Channel | Listen |",
        "|---|-------|--------|---------|--------|",
        *rows,
        "",
    ])
    (d / "reference.md").write_text(ref, encoding="utf-8")
    cfg = {
        "title": title,
        "artist": args.artist or "",
        "description": args.description or "",
        "cardId": "",
        "cover": "cover.png",
        "icons": "",
        "audio": "audio",
        "build": "build",
        "trim": True,
    }
    save(d, cfg)
    print(f"Created {d}")
    print(f"  1. review {d / 'reference.md'} (titles, links, Trim column if needed)")
    print(f"  2. add {d / 'cover.jpg'} and a square {d / 'cover.png'}")
    print(f"  3. ./playlist.py publish {args.name}   # sync + build + upload")


def _entries_of(info: dict) -> list[dict]:
    return [e for e in (info.get("entries") or []) if e]


def cmd_build(args) -> None:
    d = ensure_config(playlist_dir(args))
    cfg = config(d)
    cmd = [
        sys.executable, str(HERE / "make_card.py"),
        "--src", str(d / opt(cfg, "audio", "audio")),
        "--out", str(d / opt(cfg, "build", "build")),
        "--title", cfg["title"],
        "--artist", opt(cfg, "artist", ""),
    ]
    if opt(cfg, "cover"):
        cover = d / cfg["cover"]
        if cover.exists():
            cmd += ["--cover", str(cover)]
    if opt(cfg, "trim"):
        cmd.append("--trim")
    run(cmd)


def cmd_upload(args) -> None:
    d = ensure_config(playlist_dir(args))
    cfg = config(d)
    build = d / opt(cfg, "build", "build")
    if not list(build.glob("*.mp3")):
        sys.exit(f"error: nothing built in {build} — run: ./playlist.py build {args.name}")
    if not (HERE / ".yoto-token.json").exists():
        sys.exit("error: not logged in — run: ./yoto_upload.py login")

    cmd = [
        sys.executable, str(HERE / "yoto_upload.py"),
        "--dir", str(build),
        "--title", cfg["title"],
        "--artist", opt(cfg, "artist", ""),
        "--description", opt(cfg, "description", ""),
    ]
    if opt(cfg, "cover") and (d / cfg["cover"]).exists():
        cmd += ["--cover", str(d / cfg["cover"])]
    if opt(cfg, "icons") and (d / cfg["icons"]).exists():
        cmd += ["--icons", str(d / cfg["icons"])]
    if opt(cfg, "cardId"):
        cmd += ["--card-id", cfg["cardId"]]

    run(cmd)

    created = build / "created.json"
    if created.exists():
        data = json.loads(created.read_text())
        card = data.get("card", data)
        card_id = card.get("cardId") or card.get("id")
        if card_id and card_id != cfg.get("cardId"):
            cfg["cardId"] = card_id
            save(d, cfg)
            print(f"saved cardId {card_id} to playlists/{args.name}/playlist.json")



def cmd_official(args) -> None:
    """Apply the retail card's icons if we can confidently match one."""
    d = playlist_dir(args)
    cfg = config(d)
    if not cfg.get("cardId"):
        sys.exit(f"error: {args.name} has not been uploaded yet")

    handle, domain = args.handle, args.domain
    if not handle:
        out = subprocess.run(
            [sys.executable, str(HERE / "icon-lab" / "find_card.py"), args.name, "--json"],
            capture_output=True, text=True,
        )
        if out.returncode != 0:
            sys.exit(out.stderr.strip() or "error: card search failed")
        results = json.loads(out.stdout or "[]")
        if not results:
            sys.exit(f"no retail card found for {cfg['title']!r}")
        best = results[0]
        print(f"best candidate: {best['domain']}/{best['handle']} "
              f"(title {best['title_score']:.2f}, tracks {best['match']:.2f})")
        if best["match"] < args.min_match:
            for r in results[:5]:
                print(f"  {r['match']:.2f} {r['domain']}/{r['handle']}  {r['title']}")
            sys.exit(f"no confident match (needs {args.min_match:.0%}); "
                     "pass --handle to force one")
        handle, domain = best["handle"], best["domain"]

    cmd = [sys.executable, str(HERE / "icon-lab" / "sync_official.py"),
           args.name, "--handle", handle, "--domain", domain]
    if not args.dry_run:
        cmd.append("--apply")
    run(cmd)



def cmd_title(args) -> None:
    """Rename the card, leaving chapters, audio, cover and icons untouched."""
    import types
    import yoto_upload as y

    d = playlist_dir(args)
    cfg = config(d)
    if not cfg.get("cardId"):
        sys.exit(f"error: {args.name} has not been uploaded yet")
    if args.dry_run:
        print(f"{args.name}: {cfg.get('title')!r} -> {args.title!r}")
        return

    token = y.access_token(types.SimpleNamespace(client_id=None))
    card = y.api("GET", f"/content/{cfg['cardId']}", token)["card"]
    card["title"] = args.title
    card["cardId"] = cfg["cardId"]
    y.api("POST", "/content", token, payload=card)
    cfg["title"] = args.title
    save(d, cfg)
    print(f"{args.name}: title updated -> {args.title}")


def cmd_cover(args) -> None:
    """Replace just the card artwork, leaving chapters and icons untouched."""
    import types
    import yoto_upload as y

    d = playlist_dir(args)
    cfg = config(d)
    if not cfg.get("cardId"):
        sys.exit(f"error: {args.name} has not been uploaded yet")
    cover = args.cover or (d / cfg.get("cover", "cover.png"))
    if not cover.exists():
        sys.exit(f"error: cover not found: {cover}")
    if args.dry_run:
        print(f"{args.name}: would upload {cover}")
        return

    token = y.access_token(types.SimpleNamespace(client_id=None))
    url = y.upload_cover(cover, token)
    card = y.api("GET", f"/content/{cfg['cardId']}", token)["card"]
    card.setdefault("metadata", {}).setdefault("cover", {})["imageL"] = url
    card["cardId"] = cfg["cardId"]
    y.api("POST", "/content", token, payload=card)
    print(f"{args.name}: cover updated -> {url}")


def cmd_delete(args) -> None:
    """Delete the card on Yoto and remove the local playlist folder."""
    import shutil
    import types
    import yoto_upload as y

    d = playlist_dir(args)
    cfg = config(d)
    if args.dry_run:
        print(f"{args.name}: would delete card {cfg.get('cardId') or '(none)'} and {d}")
        return
    if not args.yes:
        sys.exit(f"refusing to delete {args.name} without --yes")

    card_id = cfg.get("cardId")
    if card_id:
        token = y.access_token(types.SimpleNamespace(client_id=None))
        y.api("DELETE", f"/content/{card_id}", token)
        print(f"{args.name}: deleted card {card_id} from Yoto")
    shutil.rmtree(d)
    print(f"{args.name}: removed {d}")


def cmd_verify(args) -> None:
    d = playlist_dir(args)
    cfg = config(d)
    card_id = args.card_id or cfg.get("cardId")
    if not card_id:
        sys.exit("error: no cardId yet — upload first")
    run([sys.executable, str(HERE / "yoto_upload.py"), "--verify", card_id])


def cmd_status(args) -> None:
    d = playlist_dir(args)
    cfg = config(d)
    print(f"folder: {d}")
    print(json.dumps(cfg, indent=2))
    build = d / opt(cfg, "build", "build")
    if build.is_dir():
        print(f"built:  {len(list(build.glob('*.mp3')))} mp3")


def main() -> None:
    ap = argparse.ArgumentParser(description="Manage Yoto playlists")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="list playlists")

    p = sub.add_parser("new", help="create a playlist folder")
    p.add_argument("name")
    p.add_argument("--title", required=True)
    p.add_argument("--artist")
    p.add_argument("--description")

    p = sub.add_parser("init", help="scaffold reference.md + playlist.json from a YouTube link")
    p.add_argument("name")
    p.add_argument("--youtube", required=True, help="YouTube playlist or video URL")
    p.add_argument("--title")
    p.add_argument("--artist")
    p.add_argument("--description")

    for name, fn, helptext in [
        ("sync", cmd_sync, "download missing tracks from reference.md into audio/"),
        ("publish", cmd_publish, "sync + build + upload in one go"),
        ("build", cmd_build, "normalise audio/ into build/"),
        ("upload", cmd_upload, "create or update the Yoto playlist"),
        ("verify", cmd_verify, "print the card as stored on Yoto"),
        ("status", cmd_status, "show local config"),
        ("official", cmd_official, "apply the matching retail card's icons"),
        ("cover", cmd_cover, "replace the card artwork only"),
        ("title", cmd_title, "rename the card only"),
        ("delete", cmd_delete, "delete the card and local folder"),
    ]:
        p = sub.add_parser(name, help=helptext)
        p.add_argument("name")
        if name in ("sync", "publish"):
            p.add_argument("--quality", help="MP3 bitrate in kbps (default 192)")
            p.add_argument("--workers", type=int, help="parallel downloads (default 4)")
            p.add_argument("--dry-run", action="store_true")
            p.add_argument("--quiet", action="store_true")
        if name == "verify":
            p.add_argument("--card-id")
        if name == "delete":
            p.add_argument("--yes", action="store_true", help="confirm deletion")
            p.add_argument("--dry-run", action="store_true")
        if name == "title":
            p.add_argument("--title", required=True)
            p.add_argument("--dry-run", action="store_true")
        if name == "cover":
            p.add_argument("--cover", type=Path, help="image to use (default: the playlist's cover.png)")
            p.add_argument("--dry-run", action="store_true")
        if name == "official":
            p.add_argument("--handle", help="product handle or full URL (skips the search)")
            p.add_argument("--domain", default="us", help="store locale for --handle")
            p.add_argument("--min-match", type=float, default=0.8,
                           help="required fraction of tracks matched (default 0.8)")
            p.add_argument("--dry-run", action="store_true")

    args = ap.parse_args()
    {"list": lambda a: cmd_list(),
     "new": cmd_new, "init": cmd_init,
     "sync": cmd_sync, "publish": cmd_publish,
     "build": cmd_build, "upload": cmd_upload,
     "verify": cmd_verify, "status": cmd_status, "official": cmd_official,
     "cover": cmd_cover, "title": cmd_title, "delete": cmd_delete}[args.cmd](args)


if __name__ == "__main__":
    main()
