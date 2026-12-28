---
name: Create Yoto Playlist
description: Build, upload and maintain Yoto MYO playlists from a YouTube link or a folder of songs in this repo — scaffold reference.md, download audio, prep it, upload via the API, match official retail icons, verify and commit.
---

# Create / update a Yoto playlist

Use this when the user wants a new Yoto playlist, or asks to change an existing
playlist's audio, cover, icons or metadata. The combined repo is the shelf, the
downloader and the uploader — one folder per playlist, start to finish.

Repo layout (all paths relative to the repo root, `/home/wayne/Documents/yoto`):

```
playlist.py          # init/new/sync/build/upload/publish/verify/official/cover/title/delete
sync_yoto.py         # reference.md -> audio/ downloads (yt-dlp + ffmpeg, via .venv)
youtube_mp3_mcp.py   # the youtube MCP server (registered in opencode.json)
yoto_upload.py       # OAuth PKCE login, upload, cover/icon upload, verify
make_card.py         # audio prep
icon-lab/            # pixel-icon toolkit + sync_official.py + find_card.py
icons-public.json    # 519 public Yoto icons (title + mediaId)
playlists/<name>/    # reference.md, playlist.json, cover.jpg, cover.png,
                     # icons/, audio/, build/
```

## 1. Start from a YouTube link (preferred)

```bash
./playlist.py init <name> --youtube <playlist-or-video-url> --title "<Title>"
```

This fetches the track list and writes `playlists/<name>/reference.md` plus
`playlist.json`. Then:

- Review `reference.md`: fix titles, drop wrong recordings, note swaps.
- Add a `Trim` column (`m:ss`) where a track opens with a shared intro jingle;
  `—` or nothing means no cut. Sync applies each cut once and records it in
  `audio/.trims.json`.
- Cover: copy the shelf `cover.jpg` in, and if it is portrait, square it to
  1024x1024 with a blurred background to make `cover.png`:

```bash
ffmpeg -v error -y -i SRC -filter_complex \
  "[0:v]scale=1024:1024:force_original_aspect_ratio=increase:in_range=full:out_range=full,crop=1024:1024,gblur=sigma=45[bg];\
  [0:v]scale=-1:1024:in_range=full:out_range=full:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,format=rgb24" \
  -frames:v 1 playlists/<name>/cover.png
```

  The `in_range=full:out_range=full` flags are required — without them ffmpeg
  reads a full-range JPEG as limited range and every cover comes out ~6% darker
  than the source. Yoto stores card art at 638x1011 and centre-crops whatever
  you upload, so a correct square master shows the artwork edge-to-edge.

- Publish: `./playlist.py publish <name>` (sync + build + upload), or run the
  stages individually (below).

Starting from a folder of MP3s instead? `./playlist.py new <name> --title
"<Title>" --artist "<Artist>"`, drop the MP3s into `playlists/<name>/audio/`,
and skip to step 3.

## 2. Download (sync)

```bash
./playlist.py sync <name> --dry-run   # report what is missing, download nothing
./playlist.py sync <name>             # download missing tracks into audio/
```

Idempotent: existing files are skipped, Trim cuts apply once. Failed links are
listed with YouTube's error; tracks whose length differs from `reference.md` by
15s+ are reported at the end — fix the reference or re-download. If downloads
start failing, update the extractor first:
`.venv/bin/python -m pip install -U yt-dlp`.

## 3. Build

```bash
./playlist.py build <name>
```

Normalises to mono 44.1 kHz / 128 kbps, -16 LUFS, trims silence, tags tracks,
embeds the cover named in `playlist.json` (`cover.png`), writes
`build/manifest.json` and a zip. `audio/`, `build/` and zips are gitignored.

## 4. Upload

Requires `.yoto-token.json`; if missing run `./yoto_upload.py login`
(public client `tpc_…`, redirect `http://127.0.0.1:8787/callback`). Tokens
refresh automatically.

```bash
./playlist.py upload <name>
```

One chapter per song. The new `cardId` is written into `playlist.json`.
Uploading again updates the same card in place.

## 5. Icons — official first, then the song's own video art

Every card's chapter icons should match the retail card when one exists.

```bash
./playlist.py official <name> --dry-run   # search + preview mapping
./playlist.py official <name>             # apply
```

This searches us/uk/eu stores by title, parses the product page's embedded
`trackList` (title + 16x16 icon URL per track), matches our chapters by title
(>= 0.85 similarity) and patches the card. It saves the icons under
`playlists/<name>/icons/NN.png` and records the ids in `icons.json`. 100%
chapter matches are the norm.

Collection pages pack several cards in one product; `sync_official.py` (and
`playlist.py official --handle`) now reads every card and picks the one whose
tracklist matches ours. For example, the Super Simple collection:

```bash
./playlist.py official happy-songs --handle https://us.yotoplay.com/products/super-simple-songs-collection
```

If it reports "no confident match", either pass `--handle`/`--domain`
explicitly (check `icon-lab/find_card.py <name>` for candidates) or leave the
icons as they are. Never force icons from a card whose tracklist does not
overlap — wrong art is worse than generic art.

### Custom cards — icon quality rules

The public Yoto catalog is only ~465 generic icons. It does not have a Hong
Kong minibus, green tram, school bag, or most Cantonese song subjects, and
picking "close enough" (a double-decker for 小巴, a building for 返學啦) is what
made icons misleading. Since he reads the icons, each one must show the song's
actual subject or action.

1. **Prefer the song's own video art.** Word-card videos and thumbnails show
   the exact picture he already recognises (cream minibus with red roof, red
   school bag, green tram). Use the first or key frame:

   ```bash
   # preview + save playlists/<name>/icons/NN.png (no upload)
   /usr/bin/python3 icon-lab/frame_icon.py cantonese-transport-songs 07 \
     --video https://youtu.be/XIMZD1dPAHU --time 22 \
     --crop 60,30,580,215 --outline

   # upload the saved icon, patch the card, update icons.json
   /usr/bin/python3 icon-lab/frame_icon.py cantonese-transport-songs 07 \
     --video XIMZD1dPAHU --time 22 --crop 60,30,580,215 --outline --apply
   ```

   `frame_icon.py` grabs a 640x360 frame, floods out the flat background,
   crops, fits it into 16x16 with a small palette and can add a 1px dark
   outline (`--outline`). `--image path` does the same for a local image
   (thumbnail, Twemoji/OpenMoji PNG, generated art). Use `/usr/bin/python3`
   for the PIL tools — `.venv` does not ship Pillow.

2. **A public icon is fine only when it is an exact match** (sun, apple,
   panda, toothbrush). Avoid reusing generic buildings, buses, hands or
   symbols for specific songs, and don't repeat one icon for two different
   tracks on the same card.

3. **Generation is a fallback, not the default.** A different image model is
   not required: at 16x16 the constraints matter more than the model. If you
   do generate, ask for one flat icon on a plain background — single subject,
   bold dark outline, 4-8 flat colours, no text — then run it through
   `frame_icon.py --image ... --outline` and inspect it at real size. The
   song's on-screen art is still more faithful and free.

4. **Review every changed card on a contact sheet before calling it done:**

   ```bash
   /usr/bin/python3 icon-lab/audit.py <name>      # or --all
   # writes icon-lab/review/<name>.png, 4x preview + actual 16x16 size
   ```

   Check each row: does the picture read as the song title at 16x16, is it
   distinct from the others on the card, and is it something a 2-year-old can
   name? Fix before applying (or re-run `frame_icon.py --apply`).

Fallbacks when there is no usable video art:

- keep the existing public icons, or
- pick public icons manually from `icons-public.json` into `playlists/<name>/icons.json`
  (`{"01": "yoto:#<mediaId>"}`) and re-run `./playlist.py upload <name>`, or
- generate custom 16x16 pixel art with `icon-lab/` (`build_icons.py` then
  `apply_icons.py`, or `frame_icon.py --image ... --outline --apply`).

## 6. Artwork-only / title-only updates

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

## 7. Verify and commit

```bash
./playlist.py verify <name>    # title, chapters, duration, cover, icon suffixes
./playlist.py list             # cardId + build count for every playlist
```

- Chapter count must equal the number of source MP3s.
- Keep the shelf in sync: when a card's tracks change, update its
  `reference.md` (and `lyrics.md`/`RANKING.md`/the README table when the card
  joins or leaves the shelf).
- Commit: `reference.md`, `playlist.json`, `cover.png`, `icons/`, `icons.json`,
  `lyrics.md`, README. Audio, builds, zips and `.yoto-token.json` are
  gitignored — never commit them.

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
