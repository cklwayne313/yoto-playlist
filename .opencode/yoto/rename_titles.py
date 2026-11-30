#!/usr/bin/env python3
"""Give every card the name that is printed on its cover.

`playlists/*/reference.md` in this repo records the card name as
`**Title:** …` — the same words as the cover lettering. The uploader repo (the
one holding `yoto_upload.py` and `playlists/<folder>/playlist.json`) holds the
card IDs and the metadata the app shows. This script reads the names here,
compares each card on the server, and renames the ones that differ.

    python3 .opencode/yoto/rename_titles.py --cards ~/Documents/yoto-2
    python3 .opencode/yoto/rename_titles.py --cards ~/Documents/yoto-2 --apply

Dry run by default: it prints a before/after table and writes nothing. `--apply`
uses the uploader's own API helper and then re-reads every card to confirm.

Only cards with a `**Title:**` line are considered, so retail cards are never
renamed. Those cards also get `--artist` (default `HimHim`) written to whichever
author/artist field they already carry; nothing new is invented. Title and
author are metadata only: chapters, audio and covers are not re-uploaded.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent

ARTIST_KEYS = ("author", "artist", "creator")
Title_RE = re.compile(r"^\*\*Title:\*\*\s*(.+?)\s*$", re.M)


def wanted_titles() -> dict[str, str]:
    names: dict[str, str] = {}
    for ref in sorted((ROOT / "playlists").glob("*/reference.md")):
        m = Title_RE.search(ref.read_text(encoding="utf-8"))
        if m:
            names[ref.parent.name] = m.group(1)
    return names


def artist_slots(card: dict) -> list[tuple[str, str, str]]:
    """(where, key, current value) for every author/artist field on the card."""
    slots = []
    for key in ARTIST_KEYS:
        if isinstance(card.get(key), str):
            slots.append(("card", key, card[key]))
    meta = card.get("metadata") or {}
    for key in ARTIST_KEYS:
        if isinstance(meta.get(key), str):
            slots.append(("metadata", key, meta[key]))
    return slots


def set_artist(card: dict, value: str) -> list[str]:
    changed = []
    for where, key, current in artist_slots(card):
        if current == value:
            continue
        if where == "card":
            card[key] = value
        else:
            card["metadata"][key] = value
        changed.append(f"{where}.{key}: {current!r} -> {value!r}")
    return changed


def call(yoto, method: str, path: str, token: str, payload=None):
    """Call the uploader's API helper and return decoded JSON.

    `yoto_upload.api` may hand back either decoded JSON or a (status, body)
    pair depending on how it is invoked, so accept both and fail loudly.
    """
    out = (yoto.api(method, path, token, payload=payload)
           if payload is not None else yoto.api(method, path, token))
    if isinstance(out, tuple):
        status, body = out
        if status >= 300:
            raise RuntimeError(f"{method} {path} -> {status}: {body[:300]!r}")
        if not body:
            return None
        out = json.loads(body) if isinstance(body, (bytes, bytearray, str)) else body
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--cards", required=True, type=Path,
                    help="uploader repo, e.g. ~/Documents/yoto-2")
    ap.add_argument("--apply", action="store_true",
                    help="write the changes (default: dry run)")
    ap.add_argument("--dry-run", action="store_true",
                    help="explicit dry run (the default)")
    ap.add_argument("--artist", default="HimHim",
                    help="author to set on our cards (default HimHim)")
    ap.add_argument("--only", nargs="*", metavar="FOLDER",
                    help="limit to these card folders")
    ap.add_argument("--client-id", default=None)
    args = ap.parse_args()
    if args.apply and args.dry_run:
        sys.exit("--apply and --dry-run are mutually exclusive")

    cards_dir = args.cards.expanduser().resolve()
    if not (cards_dir / "yoto_upload.py").exists():
        sys.exit(f"{cards_dir} does not look like the uploader repo "
                 "(no yoto_upload.py)")
    sys.path.insert(0, str(cards_dir))
    import yoto_upload as yoto  # noqa: E402  (lives in the uploader repo)

    token = yoto.access_token(types.SimpleNamespace(client_id=args.client_id))
    names = wanted_titles()
    if args.only:
        keep = set(args.only)
        names = {k: v for k, v in names.items() if k in keep}

    print(f"{'folder':38s} {'card':6s} {'now':30s} -> name")
    plan = []
    for folder, name in sorted(names.items()):
        meta_path = cards_dir / "playlists" / folder / "playlist.json"
        if not meta_path.exists():
            print(f"{folder:38s} {'-':6s} no playlist.json — skipped")
            continue
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        card_id = meta.get("cardId")
        if not card_id:
            print(f"{folder:38s} {'-':6s} no cardId — skipped")
            continue
        card = call(yoto, "GET", f"/content/{card_id}", token)["card"]
        current = card.get("title") or ""
        slots = artist_slots(card)
        artist = ", ".join(f"{c!r}" for _, _, c in slots) or "(none)"
        flags = []
        if current != name:
            flags.append("rename")
        if any(c != args.artist for _, _, c in slots):
            flags.append(f"artist {artist} -> {args.artist!r}")
        if not flags:
            print(f"{folder:38s} {card_id:6s} {current[:30]:30s} ok")
            continue
        print(f"{folder:38s} {card_id:6s} {current[:30]:30s} -> {name}"
              + (f"   [{'; '.join(flags)}]" if flags else ""))
        plan.append((folder, meta_path, meta, card_id, card, name, flags))

    if not plan:
        print("\nnothing to change")
        return
    if not args.apply:
        print(f"\n{len(plan)} card(s) would change. Re-run with --apply.")
        return

    print()
    for folder, meta_path, meta, card_id, card, name, _ in plan:
        card["title"] = name
        changed = set_artist(card, args.artist)
        call(yoto, "PUT", f"/content/{card_id}", token, payload={"card": card})
        after = call(yoto, "GET", f"/content/{card_id}", token)["card"]
        ok = after.get("title") == name
        print(f"{folder:38s} {card_id:6s} -> {after.get('title')!r} "
              f"{'ok' if ok else 'NOT APPLIED'}"
              + (f" ({len(changed)} artist field(s))" if changed else ""))
        meta["title"] = after.get("title", name)
        artists = [c for _, _, c in artist_slots(after)]
        if artists:
            meta["artist"] = artists[0]
        meta_path.write_text(
            json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8")
    print("\nlocal playlist.json files updated to match")


if __name__ == "__main__":
    main()
