#!/usr/bin/env python3
"""Pack the vendor files into the three zips the printer gets.

    python3 .opencode/print/make_zips.py

Reads the rank order from RANKING.md, so the numbered set and the site agree.
The images themselves come from vendor/trim and vendor/bleed, which
build_vendor.py writes first.
"""

import os
import re
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RANK = os.path.join(ROOT, "RANKING.md")
VENDOR = os.path.join(ROOT, "vendor")


def order():
    folders = []
    for line in open(RANK, encoding="utf-8"):
        if not re.match(r"^\|\s*\d+\s*\|", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        m = re.search(r"`([^`]+)`", cells[1]) if len(cells) > 1 else None
        if m:
            folders.append(m.group(1))
    return folders


def custom_covers():
    """Read the painted-cover set from build.py, so the print pack and the
    site agree on which cards are HimHim art rather than publisher art."""
    src = open(os.path.join(ROOT, ".opencode", "site", "build.py"), encoding="utf-8").read()
    block = re.search(r"CUSTOM_COVERS\s*=\s*\{(.*?)\n\}", src, re.S)
    return set(re.findall(r'"([a-z0-9-]+)"', block.group(1))) if block else set()


def main():
    folders = order()
    if not folders:
        raise SystemExit("no ranked folders found in RANKING.md")

    def pack(name, pairs):
        path = os.path.join(VENDOR, name)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_STORED) as z:
            for arc, src in pairs:
                z.write(src, arc)
        print(f"{len(pairs):2d} files -> {name}")

    pack("yoto-labels-trim-54x85.5.zip",
         [(f + ".jpg", os.path.join(VENDOR, "trim", f + ".jpg")) for f in folders])
    pack("yoto-labels-bleed-3mm.zip",
         [(f + ".jpg", os.path.join(VENDOR, "bleed", f + ".jpg")) for f in folders])
    pack("yoto-labels-top20-54x85.5.zip",
         [(f"{i:02d}-{f}.jpg", os.path.join(VENDOR, "trim", f + ".jpg"))
          for i, f in enumerate(folders[:20], 1)])
    pack("yoto-labels-21-40-54x85.5.zip",
         [(f"{i:02d}-{f}.jpg", os.path.join(VENDOR, "trim", f + ".jpg"))
          for i, f in enumerate(folders[20:40], 21)])
    pack("yoto-labels-41-51-54x85.5.zip",
         [(f"{i:02d}-{f}.jpg", os.path.join(VENDOR, "trim", f + ".jpg"))
          for i, f in enumerate(folders[40:], 41)])

    custom = custom_covers()
    painted = [(i, f) for i, f in enumerate(folders, 1) if f in custom]
    pack("yoto-labels-custom-54x85.5.zip",
         [(f"{i:02d}-{f}.jpg", os.path.join(VENDOR, "trim", f + ".jpg")) for i, f in painted])

    # Repainted after the series lockup went onto every custom masthead.
    changed = {"speech-therapy-cantonese-routines", "cantonese-rhymes-active",
               "cantonese-transport-songs", "cantonese-christmas-songs",
               "classic-christmas"}
    pack("yoto-labels-custom-changed-54x85.5.zip",
         [(f"{i:02d}-{f}.jpg", os.path.join(VENDOR, "trim", f + ".jpg"))
          for i, f in painted if f in changed])


if __name__ == "__main__":
    main()
