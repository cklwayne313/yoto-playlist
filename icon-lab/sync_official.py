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
    s = re.sub(r"\s*[\(\[（][^)\]）]*[\)\]）]", "", s)
    s = re.sub(r"[^a-z0-9' ]+", " ", s).replace("&", " and ")
    s = re.sub(r"\b(the|a|an)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def official_cards(handle: str, domain: str = "us") -> list[dict]:
    """Return the card(s) embedded in a Yoto product page.

    Single-card pages carry one trackList in a ``v3`` block; collection pages
    embed every card in the pack, each with its own trackList and icons.
    """
    if handle.startswith("http"):
        url = handle
    else:
        url = f"https://{domain}.yotoplay.com/products/{handle}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=60).read().decode(errors="replace")

    cards: dict[str, dict] = {}
    for m in re.finditer(r'"v3":\{', html):
        try:
            v3 = json.JSONDecoder().raw_decode(html[m.end() - 1:])[0]
        except ValueError:
            continue
        for c in (v3 or {}).get("contents") or []:
            tracks = c.get("trackList") or []
            if not tracks:
                continue
            key = c.get("contentId") or c.get("title") or str(len(cards))
            cards.setdefault(key, {"title": c.get("title") or "", "tracks": tracks})
    if cards:
        return list(cards.values())

    # Older product pages: one bare trackList, no card title.
    i = html.find('"trackList":[')
    if i < 0:
        y.die(f"no trackList on {url}")
    i = html.index("[", i)
    return [{"title": "", "tracks": json.JSONDecoder().raw_decode(html[i:])[0]}]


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

    off_cards = official_cards(args.handle, args.domain)

    token = y.access_token(types.SimpleNamespace(client_id=None))
    card = y.api("GET", f"/content/{card_id}", token)["card"]
    chapters = card["content"]["chapters"]

    def match_card(off: list[dict]) -> dict:
        keys = [(norm(t["title"]), t) for t in off if t.get("iconUrl")]
        mapping = {}
        for ch in chapters:
            n = norm(ch["title"])
            if not keys:
                break
            ratio, best = max(((difflib.SequenceMatcher(None, n, k).ratio(), t) for k, t in keys),
                              key=lambda x: x[0])
            if ratio < args.min_ratio:
                continue
            media_id = best["iconUrl"].rstrip("/").split("/")[-1]
            mapping[ch["key"]] = (f"yoto:#{media_id}", best["title"], media_id, ratio)
        return mapping

    scored = []
    for oc in off_cards:
        m = match_card(oc["tracks"])
        scored.append((len(m), oc, m))
    scored.sort(key=lambda x: x[0], reverse=True)
    if not scored or scored[0][0] == 0:
        y.die("official tracks have no icons that match this card")
    _, chosen, mapping = scored[0]
    if len(scored) > 1:
        print(f"  picked {chosen['title'] or args.handle!r} out of {len(scored)} card(s)")

    for ch in chapters:
        if ch["key"] in mapping:
            continue
        n = norm(ch["title"])
        keys = [(norm(t["title"]), t) for t in chosen["tracks"] if t.get("iconUrl")]
        if not keys:
            continue
        ratio, best = max(((difflib.SequenceMatcher(None, n, k).ratio(), t) for k, t in keys),
                          key=lambda x: x[0])
        print(f"  skip {ch['key']} {ch['title']!r}: best {ratio:.2f} vs {best['title']!r}")

    print(f"{args.playlist}: {len(mapping)}/{len(chapters)} chapters matched in {args.handle}")
    if chosen.get("title"):
        print(f"  card: {chosen['title']}")
    if not args.apply:
        for k, (icon, title, mid, ratio) in mapping.items():
            print(f"  {k}  {title[:40]:<42} {mid[:10]} ({ratio:.2f})")
        return

    icons_dir = folder / "icons"
    icons_dir.mkdir(parents=True, exist_ok=True)
    icons_json_path = folder / "icons.json"
    local_icons = (json.loads(icons_json_path.read_text())
                   if icons_json_path.exists() else {})
    for ch in chapters:
        hit = mapping.get(ch["key"])
        if not hit:
            continue
        icon, _, media_id, _ = hit
        ch.setdefault("display", {})["icon16x16"] = icon
        for t in ch.get("tracks", []):
            t.setdefault("display", {})["icon16x16"] = icon
        local_icons[ch["key"]] = icon
        dst = icons_dir / f"{ch['key']}.png"
        if not dst.exists():
            req = urllib.request.Request(f"https://media-static.yotomedia.com/icons/{media_id}",
                                         headers={"User-Agent": "Mozilla/5.0"})
            dst.write_bytes(urllib.request.urlopen(req, timeout=30).read())
    icons_json_path.write_text(
        json.dumps(dict(sorted(local_icons.items())), indent=2) + "\n")

    card["cardId"] = card_id
    y.api("POST", "/content", token, payload=card)
    print(f"  applied to {card_id}")


if __name__ == "__main__":
    main()
