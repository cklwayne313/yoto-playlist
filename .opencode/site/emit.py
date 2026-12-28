#!/usr/bin/env python3
"""Emit the data the React app eats.

    python3 .opencode/site/emit.py

Writes, all generated:

    web/src/data/playlists.json     one record per card, ranked
    web/public/covers/<folder>.jpg  400 px thumbnails for the grid
    web/public/covers/full/<folder>.jpg   638 x 1011 originals for the detail view
    web/public/covers-sheet.jpg     every cover on one page
    web/public/card-icons/<folder>/<NN>.png  16x16 chapter icons
    web/public/icons/*.png          home-screen icons

Parsing is not duplicated: RANKING.md and playlists/*/reference.md are read by
build.py, so the ranking and the prose stay single-sourced.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from datetime import date

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)

import build  # noqa: E402  (same directory)

WEB = os.path.join(ROOT, "web")
PUB = os.path.join(WEB, "public")
DATA = os.path.join(WEB, "src", "data")


def annotate_tables(html):
    """Add data-label="<header>" to every cell, so a table can stack into a
    card per row on a phone without losing which column each value came from."""
    cell_i = 0

    def fix_table(m):
        table = m.group(0)
        heads = [re.sub(r"<[^>]+>", "", h).strip()
                 for h in re.findall(r"<th[^>]*>(.*?)</th>", table, re.S)]
        if not heads:
            return table

        def fix_row(row_m):
            row = row_m.group(0)
            idx = [0]

            def fix_cell(cm):
                label = heads[idx[0]] if idx[0] < len(heads) else ""
                idx[0] += 1
                return f'{cm.group(1)} data-label="{label}"{cm.group(2)}'

            return re.sub(r"(<td)([^>]*>)", fix_cell, row)

        return re.sub(r"<tr>.*?</tr>", fix_row, table, flags=re.S)

    return re.sub(r"<table>.*?</table>", fix_table, html, flags=re.S)


def stars(text):
    return text.count("★")


def minutes(runtime):
    if not runtime:
        return 0
    parts = [int(x) for x in runtime.split(":")]
    return parts[0] * 60 + parts[1] if len(parts) == 3 else parts[0]


def hhmm(total):
    return f"{total // 60}h {total % 60:02d}m"


def updated_at(folder, src):
    """The day the card folder last changed in git, as YYYY-MM-DD — the shelf's
    "updated time". Falls back to the reference file's mtime when git is not
    available (a zip download, or a shallow clone with no history)."""
    try:
        out = subprocess.run(
            ["git", "log", "-1", "--format=%cs", "--", f"playlists/{folder}"],
            cwd=ROOT, capture_output=True, text=True, timeout=10)
        day = out.stdout.strip()
        if out.returncode == 0 and day:
            return day
    except (OSError, subprocess.SubprocessError):
        pass
    return date.fromtimestamp(os.path.getmtime(src)).isoformat()


ICON_CACHE = "/tmp/opencode/icon-cache"


def icon_bytes(folder, key, mapping):
    """The 16x16 PNG for one chapter: local icons/ first, else Yoto's CDN."""
    local = os.path.join(ROOT, "playlists", folder, "icons", f"{key}.png")
    if os.path.exists(local):
        with open(local, "rb") as fh:
            return fh.read()
    value = mapping.get(key) or mapping.get(str(int(key)))
    if not value:
        return None
    media_id = value.split("#", 1)[-1]
    os.makedirs(ICON_CACHE, exist_ok=True)
    cached = os.path.join(ICON_CACHE, f"{media_id}.png")
    if os.path.exists(cached):
        with open(cached, "rb") as fh:
            return fh.read()
    try:
        req = urllib.request.Request(
            f"https://media-static.yotomedia.com/icons/{media_id}",
            headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
    except Exception as exc:
        print(f"  icon fetch failed: {folder}/{key} ({media_id}): {exc}")
        return None
    with open(cached, "wb") as fh:
        fh.write(data)
    return data


def icons():
    """Home-screen icons drawn from shapes only, so the build needs no CJK font."""
    from PIL import ImageDraw

    out = os.path.join(PUB, "icons")
    os.makedirs(out, exist_ok=True)
    cream, blue, coral = (251, 246, 232), (11, 106, 151), (180, 71, 43)

    def card(size, pad_f, label):
        im = Image.new("RGB", (size, size), cream)
        d = ImageDraw.Draw(im)
        pad = int(size * pad_f)
        left, top, right, bottom = pad, pad, size - pad, size - pad
        radius = int(size * 0.09)
        d.rounded_rectangle((left, top, right, bottom), radius=radius, fill=blue)
        # a cream disc with a coral play mark, centred on the card
        cx, cy = size / 2, size / 2
        r = size * 0.17
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=cream)
        tri = size * 0.075
        d.polygon([(cx - tri * 0.6, cy - tri), (cx - tri * 0.6, cy + tri), (cx + tri, cy)], fill=coral)
        im.save(os.path.join(out, label))

    card(192, 0.10, "icon-192.png")
    card(512, 0.10, "icon-512.png")
    card(192, 0.22, "maskable-192.png")
    card(512, 0.22, "maskable-512.png")
    shutil.copy(os.path.join(out, "icon-192.png"), os.path.join(out, "apple-touch-icon.png"))


def main():
    os.makedirs(DATA, exist_ok=True)
    for sub in ("covers", "covers/full"):
        d = os.path.join(PUB, sub)
        os.makedirs(d, exist_ok=True)
        for name in os.listdir(d):
            if name.endswith(".jpg"):
                os.remove(os.path.join(d, name))

    shutil.rmtree(os.path.join(PUB, "card-icons"), ignore_errors=True)
    os.makedirs(os.path.join(PUB, "card-icons"), exist_ok=True)
    icon_digest = hashlib.sha1()

    ranking = build.parse_ranking()
    playlists = []
    total_min = 0
    issues = []

    for r in ranking:
        folder = r["folder"]
        src = os.path.join(ROOT, "playlists", folder, "reference.md")
        if not os.path.exists(src):
            continue
        text = build.read(src)
        meta, body_text = build.split_front(text)
        issues.extend(build.validate_meta(meta, folder))
        speech = meta.get("speech") or {}
        raw = build.title_of(body_text, build.pretty(folder))
        card_title = build.card_title_of(body_text)
        if card_title:
            name = card_title
            subtitle = build.card_subtitle_of(body_text)
        else:
            name = build.display_title(raw)
            subtitle = ""
            if " — " in name:
                name, _, subtitle = name.partition(" — ")
        label, group = build.series_of(folder)
        rt = build.runtime_of(folder)
        total_min += minutes(rt)
        body = build.md_to_html(build.prep_markdown(body_text))

        songs = build.parse_tracks(body_text)
        lyrics = {}
        lyrics_path = os.path.join(ROOT, "playlists", folder, "lyrics.md")
        if os.path.exists(lyrics_path):
            lyrics = build.parse_lyrics(build.read(lyrics_path))
        for song in songs:
            song["lyrics"] = lyrics.get(song["n"], "")

        icons_json = os.path.join(ROOT, "playlists", folder, "icons.json")
        icon_map = {}
        if os.path.exists(icons_json):
            with open(icons_json, encoding="utf-8") as fh:
                icon_map = json.load(fh)
        for song in songs:
            key = f"{song['n']:02d}"
            data = icon_bytes(folder, key, icon_map)
            if data:
                rel = f"card-icons/{folder}/{key}.png"
                dst = os.path.join(PUB, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                with open(dst, "wb") as fh:
                    fh.write(data)
                song["icon"] = rel
                icon_digest.update(data)
            else:
                song["icon"] = ""

        cover_src = os.path.join(ROOT, "playlists", folder, "cover.jpg")
        if os.path.exists(cover_src):
            im = Image.open(cover_src).convert("RGB")
            thumb = im.copy()
            thumb.thumbnail((400, 634), Image.LANCZOS)
            thumb.save(os.path.join(PUB, "covers", f"{folder}.jpg"), quality=82, optimize=True)
            im.resize((638, 1011), Image.LANCZOS).save(
                os.path.join(PUB, "covers", "full", f"{folder}.jpg"), quality=88, optimize=True)

        playlists.append({
            "rank": r["rank"],
            "folder": folder,
            "name": name,
            "title": name,
            "subtitle": subtitle,
            "kicker": label,
            "series": group,
            "lang": "cantonese" if "cantonese" in folder else "english",
            "cover": "custom" if folder in build.CUSTOM_COVERS else "official",
            "format": meta.get("format"),
            "ageBand": meta.get("age") or "",
            "energy": meta.get("energy"),
            "use": meta.get("use") or [],
            "speechLevel": speech.get("level"),
            "targets": speech.get("targets") or [],
            "tracks": int(r["tracks"]),
            "songs": songs,
            "runtime": rt,
            "updated": updated_at(folder, src),
            "speech": stars(r["speech"]),
            "age": stars(r["age"]),
            "verdict": r["verdict"],
            "why": r["why"],
            "body": annotate_tables(body),
        })

    stats = {
        "count": len(playlists),
        "songs": sum(p["tracks"] for p in playlists),
        "runtime": hhmm(total_min),
        "minutes": total_min,
    }
    # Bust the cover URLs whenever any card art changes, so the service worker's
    # long-lived image cache cannot serve yesterday's cover after a reprint.
    digest = hashlib.sha1()
    for p in playlists:
        with open(os.path.join(ROOT, "playlists", p["folder"], "cover.jpg"), "rb") as fh:
            digest.update(fh.read())
    cover_version = digest.hexdigest()[:10]
    with open(os.path.join(DATA, "playlists.json"), "w", encoding="utf-8") as fh:
        json.dump({"stats": stats, "coverVersion": cover_version,
                   "iconVersion": icon_digest.hexdigest()[:10], "playlists": playlists},
                  fh, ensure_ascii=False)

    # contact sheet, written straight into the app's public folder
    build.DOCS = PUB
    build.build_sheet(ranking)
    icons()

    if issues:
        print(f"schema: {len(issues)} warning(s)")
        for issue in issues[:20]:
            print("  " + issue)

    print(f"data  -> {os.path.join(DATA, 'playlists.json')}")
    print(f"covers-> {os.path.join(PUB, 'covers')} (+ full/)")
    print(f"icons -> {os.path.join(PUB, 'card-icons')}")
    print(f"{stats['count']} playlists · {stats['songs']} songs · {stats['runtime']}")


if __name__ == "__main__":
    main()
