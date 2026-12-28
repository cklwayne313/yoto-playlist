#!/usr/bin/env python3
"""
Upload 16x16 pixel icons and apply them to a Yoto playlist, one per chapter.

  python3 apply_icons.py farm-songs --dir icons [--dry-run]

icons/ must contain 16x16 PNGs named 01.png, 02.png, ... matching chapter
order. Icons are uploaded once (autoConvert=false keeps them pixel-exact) and
the card is patched in place, preserving titles, audio and everything else.
"""

import argparse
import json
import secrets
import sys
import types
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import yoto_upload as y  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def upload_icon(path: Path, token: str, name: str) -> str:
    q = urllib.parse.urlencode({"autoConvert": "true", "filename": name})
    status, raw = y.request(
        "POST", f"{y.API}/media/displayIcons/user/me/upload?{q}",
        body=path.read_bytes(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "image/png"},
        timeout=120,
    )
    if status >= 300:
        y.die(f"icon upload failed ({status}): {raw.decode(errors='replace')[:300]}")
    return f"yoto:#{json.loads(raw)['displayIcon']['mediaId']}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("playlist")
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    folder = ROOT / "playlists" / args.playlist
    cfg = json.loads((folder / "playlist.json").read_text())
    card_id = cfg.get("cardId")
    if not card_id:
        y.die(f"{args.playlist} has no cardId yet — upload it first")

    icons = {p.stem: p for p in sorted(args.dir.glob("*.png"))}
    if not icons:
        y.die(f"no PNGs in {args.dir}")

    token = y.access_token(types.SimpleNamespace(client_id=None))
    card = y.api("GET", f"/content/{card_id}", token)["card"]
    chapters = card["content"]["chapters"]
    print(f"{args.playlist}: {card_id}, {len(chapters)} chapters, {len(icons)} icons")

    if args.dry_run:
        for ch in chapters:
            key = ch["key"]
            print(f"  {key}  {ch['title'][:40]:<42} -> {icons.get(key, '(missing)').name}")
        return

    uploaded = {}
    for key in [ch["key"] for ch in chapters]:
        path = icons.get(key)
        if not path:
            print(f"  {key}: no icon supplied, keeping existing")
            continue
        uploaded[key] = upload_icon(path, token, f"{args.playlist}-{key}")
        print(f"  {key}: {path.name} -> {uploaded[key]}")

    for ch in chapters:
        icon = uploaded.get(ch["key"])
        if not icon:
            continue
        ch.setdefault("display", {})["icon16x16"] = icon
        for t in ch.get("tracks", []):
            t.setdefault("display", {})["icon16x16"] = icon

    card["cardId"] = card_id
    y.api("POST", "/content", token, payload=card)

    icons_json = folder / "icons.json"
    local_icons = (json.loads(icons_json.read_text())
                   if icons_json.exists() else {})
    local_icons.update(uploaded)
    icons_json.write_text(
        json.dumps(dict(sorted(local_icons.items())), indent=2) + "\n")
    print(f"updated {card_id} (+ {len(uploaded)} icons in icons.json)")


if __name__ == "__main__":
    main()
