---
name: Create Yoto Playlist
description: Build, upload and maintain Yoto MYO playlists from a folder of songs in this repo — audio prep, cover squaring, API upload, official retail icon matching, verification and commit.
---

# Create / update a Yoto playlist

Use this when the user wants a new Yoto playlist from a folder of audio, or asks
to change a playlist's cover, icons or metadata.

Repo layout (all paths relative to the repo root, `/home/wayne/Documents/yoto-2`):

```
playlist.py          # list/new/build/upload/verify/status/official
yoto_upload.py       # OAuth PKCE login, upload, cover/icon upload, verify
make_card.py         # audio prep
icon-lab/            # pixel-icon toolkit + sync_official.py + find_card.py
icons-public.json    # 519 public Yoto icons (title + mediaId)
playlists/<name>/    # playlist.json, cover.png, icons/, audio/, build/
```

## 1. Identify the source

- Confirm the folder and list the MP3s (`*.mp3`).
- Check whether the folder has `cover.jpg` / `cover.png`.
- If the cover is portrait, square it to 1024x1024 with a blurred background.
  The `in_range=full:out_range=full` flags are required — without them ffmpeg
  reads a full-range JPEG as limited range and every cover comes out ~6%
  darker than the source:

```bash
ffmpeg -v error -y -i SRC -filter_complex \
"[0:v]scale=1024:1024:force_original_aspect_ratio=increase:in_range=full:out_range=full,crop=1024:1024,gblur=sigma=45[bg];\
[0:v]scale=-1:1024:in_range=full:out_range=full:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,format=rgb24" \
-frames:v 1 playlists/<name>/cover.png
```

- Yoto stores card art at 638x1011 and centre-crops whatever you upload. A
  correct square master therefore shows the artwork edge-to-edge on the card;
  a dark master looks washed out next to the original. After uploading, compare
  the stored art with the source folder to catch this.

- Read the cover to get the real title/artist (e.g. "Old MacDonald and Other
  Pre-School Songs", "Yoto Originals"). Ask only if the cover is ambiguous.

## 2. Scaffold and build

```bash
./playlist.py new <name> --title "<Title>" --artist "<Artist>" --description "..."
mkdir -p playlists/<name>/audio playlists/<name>/build
cp "<source folder>"/*.mp3 playlists/<name>/audio/
./playlist.py build <name>
```

`build` normalises to mono 44.1 kHz / 128 kbps, -16 LUFS, trims silence, tags
tracks, embeds `cover.png`, writes `build/manifest.json` and a zip.

## 3. Upload

Requires `.yoto-token.json`; if missing run `./yoto_upload.py login`
(public client `tpc_…`, redirect `http://127.0.0.1:8787/callback`). Tokens
refresh automatically.

```bash
./playlist.py upload <name>
```

One chapter per song. The new `cardId` is written into `playlist.json`.
Uploading again updates the same card in place.

## 4. Icons — prefer the official retail card

Every card's chapter icons should match the retail card when one exists.

```bash
./playlist.py official <name> --dry-run   # search + preview mapping
./playlist.py official <name>             # apply
```

This searches us/uk/eu stores by title, parses the product page's embedded
`trackList` (title + 16x16 icon URL per track), matches our chapters by title
(>= 0.85 similarity) and patches the card. It saves the icons under
`playlists/<name>/icons/NN.png`. 100% chapter matches are the norm.

If it reports "no confident match", either pass `--handle`/`--domain`
explicitly (check `icon-lab/find_card.py <name>` for candidates) or leave the
icons as they are. Never force icons from a card whose tracklist does not
overlap — wrong art is worse than generic art.

Fallbacks when there is no retail card:

- keep the existing public icons, or
- pick public icons manually from `icons-public.json` into `playlists/<name>/icons.json`
  (`{"01": "yoto:#<mediaId>"}`) and re-run `./playlist.py upload <name>`, or
- generate custom 16x16 pixel art with `icon-lab/` (see its README section;
  `build_icons.py` then `apply_icons.py`).

## Artwork-only updates

Replace the cover on an existing card without touching chapters, audio or icons:

```bash
./playlist.py cover <name>            # uses playlists/<name>/cover.png
./playlist.py cover <name> --cover new-art.jpg
./playlist.py title <name> --title "New Title"   # rename only
```

To remove a card entirely (soft-deletes it on Yoto — it disappears from the
library — then deletes the local folder):

```bash
./playlist.py delete <name> --yes
```

Re-square the source art first (step 1). This uploads one image and patches
`metadata.cover` on the card — no audio is uploaded or re-transcoded, and
chapters/icons are untouched. Do **not** re-run `upload` just for artwork, or
the chapter icons get rebuilt from `icons.json`/defaults.

## 5. Verify and commit

```bash
./playlist.py verify <name>    # title, chapters, duration, cover, icon suffixes
./playlist.py list             # cardId + build count
```

- Chapter count must equal the number of source MP3s.
- Update the "Current playlists" table in `README.md`.
- Commit: `playlist.json`, `cover.png`, `icons/`, `icons.json`, README. Audio,
  builds, zips and `.yoto-token.json` are gitignored — never commit them.

## Notes / gotchas

- Icons: upload endpoint takes **raw image bytes**, not multipart
  (`Content-Type: image/png`); multipart fails with "A binary image file is
  required".
- Cover upload: `POST /media/coverImage/user/me/upload?autoconvert=true&coverType=default`.
- Audio: `GET /media/transcode/audio/uploadUrl?sha256=…&filename=…`, PUT to S3,
  poll `/media/upload/<id>/transcoded?loudnorm=false`, use `transcodedSha256`.
- Reading a card needs the `user:content:view` scope; writing needs
  `user:content:manage`. Re-run login if a 403 mentions a missing scope.
- Keep uploads sequential (transcodes compete); card syncs may run in parallel.
- Only use audio the user has the right to use.
