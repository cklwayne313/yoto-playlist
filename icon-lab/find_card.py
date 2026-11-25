#!/usr/bin/env python3
"""
Find the retail Yoto card that matches a playlist.

  python3 find_card.py farm-songs
  python3 find_card.py --title "Caspar Babypants Singalong Songs" --domains us,uk,eu
  python3 find_card.py happy-songs --json

Searches the public store catalog (products.json) on one or more locales,
scores title similarity, then checks the top candidates' tracklists against
the playlist's audio files and prints the best match with a match ratio.
"""

import argparse
import concurrent.futures as cf
import difflib
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = Path("/tmp/opencode")
CACHE_TTL = 6 * 3600


def norm(s: str) -> str:
    s = s.lower().replace("’", "'").replace("‘", "'").replace("–", "-")
    s = re.sub(r"[^a-z0-9' ]+", " ", s).replace("&", " and ")
    s = re.sub(r"\b(the|a|an)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def catalog(domain: str) -> list[dict]:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"catalog-{domain}.json"
    if path.exists() and time.time() - path.stat().st_mtime < CACHE_TTL:
        return json.loads(path.read_text())

    def page(n: int) -> list[dict]:
        url = f"https://{domain}.yotoplay.com/products.json?limit=250&page={n}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        try:
            return json.load(urllib.request.urlopen(req, timeout=60)).get("products", [])
        except Exception:
            return []

    out: list[dict] = []
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        for prods in ex.map(page, range(1, 21)):
            out.extend(prods)
            if not prods:
                break
    data = [{"handle": p["handle"], "title": p["title"]} for p in out]
    if data:
        path.write_text(json.dumps(data))
    return data


def tracklist(handle: str, domain: str) -> list[dict]:
    url = handle if handle.startswith("http") else f"https://{domain}.yotoplay.com/products/{handle}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=60).read().decode(errors="replace")
    i = html.find('"trackList":[')
    if i < 0:
        return []
    i = html.index("[", i)
    return json.JSONDecoder().raw_decode(html[i:])[0]


def playlist_titles(name: str) -> tuple[str, list[str]]:
    folder = ROOT / "playlists" / name
    cfg = json.loads((folder / "playlist.json").read_text())
    titles = []
    for p in sorted((folder / "audio").glob("*.mp3")):
        titles.append(re.sub(r"^\d+\s*-\s*", "", p.stem))
    return cfg["title"], titles


def track_ratio(ours: list[str], official: list[dict]) -> float:
    if not ours or not official:
        return 0.0
    keys = [norm(t["title"]) for t in official]
    hits = 0
    for title in ours:
        n = norm(title)
        if max((difflib.SequenceMatcher(None, n, k).ratio() for k in keys), default=0) >= 0.85:
            hits += 1
    return hits / len(ours)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("playlist", nargs="?")
    ap.add_argument("--title")
    ap.add_argument("--domains", default="us,uk,eu")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.playlist:
        title, tracks = playlist_titles(args.playlist)
    elif args.title:
        title, tracks = args.title, []
    else:
        sys.exit("error: pass a playlist name or --title")

    candidates = []
    for domain in args.domains.split(","):
        for p in catalog(domain.strip()):
            score = difflib.SequenceMatcher(None, norm(title), norm(p["title"])).ratio()
            if score >= 0.55:
                candidates.append({**p, "domain": domain.strip(), "title_score": round(score, 3)})
    candidates.sort(key=lambda c: c["title_score"], reverse=True)

    results = []
    for c in candidates[:6]:
        try:
            tracks_off = tracklist(c["handle"], c["domain"])
        except Exception:
            tracks_off = []
        ratio = track_ratio(tracks, tracks_off)
        results.append({**c, "tracks": len(tracks_off), "match": round(ratio, 3)})
    results.sort(key=lambda r: (r["match"], r["title_score"]), reverse=True)

    if args.json:
        print(json.dumps(results, indent=2))
        return

    if not results:
        print(f"no catalog candidate for {title!r}")
        return
    print(f"{title!r}: {len(tracks)} local tracks")
    for r in results:
        print(f'  {r["match"]:.2f} match  {r["title_score"]:.2f} title  '
              f'{r["domain"]}/{r["handle"]}  ({r["tracks"]} tracks)  {r["title"]}')
    best = results[0]
    print(f'\nbest: {best["domain"]}/{best["handle"]}  match {best["match"]:.2f}')


if __name__ == "__main__":
    main()
