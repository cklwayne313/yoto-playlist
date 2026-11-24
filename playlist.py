#!/usr/bin/env python3
"""
Manage the playlists under playlists/<name>/.

  ./playlist.py list
  ./playlist.py new farm-songs --title "Farm Songs" --artist "Super Simple Songs"
  ./playlist.py build farm-songs      # normalise audio/ -> build/ + zip
  ./playlist.py upload farm-songs     # create/update the Yoto playlist
  ./playlist.py verify farm-songs     # read the card back from Yoto
  ./playlist.py status farm-songs     # show local config + cardId

Each playlist is one folder:

  playlists/<name>/
    playlist.json     title, artist, description, cardId, cover, icons, trim
    audio/            source tracks (gitignored)
    build/            generated MP3s + manifest + created.json (gitignored)
    cover.png         artwork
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


def cmd_build(args) -> None:
    d = playlist_dir(args)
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
    d = playlist_dir(args)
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

    for name, fn, helptext in [
        ("build", cmd_build, "normalise audio/ into build/"),
        ("upload", cmd_upload, "create or update the Yoto playlist"),
        ("verify", cmd_verify, "print the card as stored on Yoto"),
        ("status", cmd_status, "show local config"),
    ]:
        p = sub.add_parser(name, help=helptext)
        p.add_argument("name")
        if name == "verify":
            p.add_argument("--card-id")

    args = ap.parse_args()
    {"list": lambda a: cmd_list(),
     "new": cmd_new, "build": cmd_build, "upload": cmd_upload,
     "verify": cmd_verify, "status": cmd_status}[args.cmd](args)


if __name__ == "__main__":
    main()
