#!/usr/bin/env python3
"""
Sync a playlist's chapter icons with the matching official Yoto card.

  python3 sync_official.py <playlist> --handle <product-handle> [--apply]

Reads the official card's tracklist (title + iconUrl) from its product page,
matches our chapters by title, and applies those icons. Also saves the 16x16
icons into playlists/<playlist>/icons/.
"""

import argparse
import difflib
import json
import re
import sys
import types
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import yoto_upload as y  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def norm(s: str) -> str:
    s = s.lower().replace("’", "'").replace("‘", "'").replace("–", "-")
    s = re.sub(r"[^a-z0-9' ]+", " ", s).replace("&", " and ")
    s = re.sub(r"\b(the|a|an)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def official_tracks(handle: str, domain: str = "us") -> list[dict]:
    if handle.startswith("http"):
        url = handle
    else:
        url = f"https://{domain}.yotoplay.com/products/{handle}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=60).read().decode(errors="replace")
    i = html.find('"trackList":[')
    if i < 0:
        y.die(f"no trackList on {url}")
    i = html.index("[", i)
    return json.JSONDecoder().raw_decode(html[i:])[0]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("playlist")
    ap.add_argument("--handle", required=True,
                    help="product handle or full product URL")
    ap.add_argument("--domain", default="us", help="store locale: us, uk, eu, ca ...")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--min-ratio", type=float, default=0.85)
    args = ap.parse_args()

    folder = ROOT / "playlists" / args.playlist
    cfg = json.loads((folder / "playlist.json").read_text())
    card_id = cfg.get("cardId") or y.die(f"{args.playlist} has no cardId")

    off = official_tracks(args.handle, args.domain)
    keys = [(norm(t["title"]), t) for t in off if t.get("iconUrl")]
    if not keys:
        y.die("official tracks have no icons")

    token = y.access_token(types.SimpleNamespace(client_id=None))
    card = y.api("GET", f"/content/{card_id}", token)["card"]
    chapters = card["content"]["chapters"]

    icons_dir = folder / "icons"
    mapping = {}
    for ch in chapters:
        n = norm(ch["title"])
        ratio, best = max(((difflib.SequenceMatcher(None, n, k).ratio(), t) for k, t in keys),
                          key=lambda x: x[0])
        if ratio < args.min_ratio:
            print(f"  skip {ch['key']} {ch['title']!r}: best {ratio:.2f} vs {best['title']!r}")
            continue
        media_id = best["iconUrl"].rstrip("/").split("/")[-1]
        mapping[ch["key"]] = (f"yoto:#{media_id}", best["title"], media_id, ratio)

    print(f"{args.playlist}: {len(mapping)}/{len(chapters)} chapters matched in {args.handle}")
    if not args.apply:
        for k, (icon, title, mid, ratio) in mapping.items():
            print(f"  {k}  {title[:40]:<42} {mid[:10]} ({ratio:.2f})")
        return

    icons_dir.mkdir(parents=True, exist_ok=True)
    for ch in chapters:
        hit = mapping.get(ch["key"])
        if not hit:
            continue
        icon, _, media_id, _ = hit
        ch.setdefault("display", {})["icon16x16"] = icon
        for t in ch.get("tracks", []):
            t.setdefault("display", {})["icon16x16"] = icon
        dst = icons_dir / f"{ch['key']}.png"
        if not dst.exists():
            req = urllib.request.Request(f"https://media-static.yotomedia.com/icons/{media_id}",
                                         headers={"User-Agent": "Mozilla/5.0"})
            dst.write_bytes(urllib.request.urlopen(req, timeout=30).read())

    card["cardId"] = card_id
    y.api("POST", "/content", token, payload=card)
    print(f"  applied to {card_id}")


if __name__ == "__main__":
    main()
