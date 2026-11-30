# Yoto playlists

Build kids' playlists locally, then upload them to a Yoto account with the
official API. One folder per playlist, so adding the next one is copy-and-go.

```
playlist.py        # build / upload / verify / list playlists
make_card.py       # audio prep: mono 44.1k/128k MP3, -16 LUFS, tags, zip
yoto_upload.py     # OAuth (PKCE), cover/icon upload, playlist create/update
icons-public.json  # all 519 public Yoto icons (title + mediaId)
playlists/
  farm-songs/
    playlist.json  # title, artist, description, cardId, cover, icons, trim
    audio/         # source tracks            (gitignored)
    build/         # generated MP3s + zip     (gitignored)
    cover.png
    icons.json     # per-track icon map
```

## Adding a playlist

```bash
./playlist.py new dinosaur-songs --title "Dinosaur Songs" --artist "Super Simple Songs"
# drop the MP3s into playlists/dinosaur-songs/audio/ and a square cover.png next to it
./playlist.py build dinosaur-songs
./playlist.py upload dinosaur-songs
./playlist.py official dinosaur-songs   # retail card icons, if one exists
./playlist.py cover dinosaur-songs      # artwork-only update
./playlist.py title dinosaur-songs --title "New Title"
./playlist.py delete dinosaur-songs --yes   # delete the card + folder
```

`playlist.json` remembers the resulting `cardId`, so the next
`./playlist.py upload dinosaur-songs` updates that playlist in place instead of
creating a duplicate. `./playlist.py verify dinosaur-songs` prints what is
actually stored on Yoto (chapters, durations, icons).

## Icons

- `icons.json` maps track number to an icon: `{"01": "yoto:#<mediaId>"}`.
  Look up IDs by title in `icons-public.json`.
- One custom icon for every chapter: add `--icon path.png` to `yoto_upload.py`.
- Icons are 16x16; upload a large image and Yoto downscales it
  (`autoConvert=true`). Simple, bold shapes read best.

## Custom pixel icons

`icon-lab/` turns illustrations into exact 16x16 icons and applies them to a
card, one icon per chapter:

```bash
cd icon-lab
python3 build_icons.py src icons16 --crop 0.04   # snap to 16x16 + contact sheet
python3 apply_icons.py farm-songs --dir icons16  # upload icons, patch the card
python3 apply_icons.py farm-songs --dir icons16 --dry-run   # preview mapping
python3 sync_official.py <playlist> --handle <product-handle> [--apply]
```

`sync_official.py` reads the tracklist (title + 16x16 icon) from the matching
product page at us.yotoplay.com, matches chapters by title, and applies those
icons, saving them under `playlists/<name>/icons/`. Used for the 19 playlists
that correspond to retail cards; `happy-songs`, `cantonese-songs` and the two
Caspar Babypants albums have no matching retail card.

- `src/` holds the generated sprite art (gitignored); `sheet.png` previews the
  set. The applied 16x16 icons are committed under `playlists/<name>/icons/`.
- Icons are uploaded raw as PNGs (`autoConvert`) and referenced as
  `yoto:#<mediaId>` on both chapter and track.
- `apply_icons.py` patches the existing card in place: audio, titles and
  chapter order are untouched.

## Auth

One-time: create a **public** OAuth client at <https://dashboard.yoto.dev> with
redirect URL `http://127.0.0.1:8787/callback`.

```bash
./yoto_upload.py login --client-id <CLIENT_ID>
```

Tokens live in `.yoto-token.json` (mode 600, gitignored) and refresh
automatically. Scopes: `user:content:manage user:content:view
family:library:view offline_access`.

## Current playlists

| Folder | Title | cardId | Runtime |
|---|---|---|---|
| `farm-songs` | Farm Songs | `fsEQX` | 37m 44s |
| `happy-songs` | Happy Songs | `fSupd` | 39m 48s |
| `nursery-rhymes` | Old MacDonald and Other Pre-School Songs | `g3UgO` | 32m 26s |
| `cantonese-songs` | Cantonese Nursery Rhymes | `ar1ju` | 21m 12s |
| `best-of-the-wiggles` | The Best of The Wiggles | `6oYkg` | 38m 03s |
| `little-bo-peep` | Little Bo Peep and Other Pre-School Songs | `i0cxM` | 35m 41s |
| `row-your-boat` | Row Your Boat and Other Pre-School Songs | `hntrr` | 36m 40s |
| `sing-with-raffi` | Sing with Raffi | `2R9u4` | 20m 57s |
| `blippi-vehicles` | Blippi Vehicle Songs | `hPJFO` | 34m 46s |
| `doggyland` | Doggyland | `5CjQf` | 33m 38s |
| `sesame-street` | Sesame Street Favorite Songs! | `3ybLn` | 19m 00s |
| `sing-and-dance-with-raffi` | Sing & Dance with Raffi | `5DIbI` | 17m 08s |
| `super-simple-christmas` | Christmas Songs | `7bPQn` | 38m 31s |
| `caspar-singalong` | Singalong Songs | `7fdTt` | 39m 51s |
| `caspar-traditional` | Traditional Songs | `3KdD2` | 46m 15s |
| `encanto` | Encanto | `B3JIx` | 31m 21s |
| `frozen-2` | Frozen II | `grcuV` | 30m 20s |
| `kidz-bop-party` | Kidz Bop Party Playlist! | `8PUBl` | 32m 40s |
| `lion-king` | The Lion King | `hLyT8` | 45m 16s |
| `moana` | Moana - The Songs | `3rr64` | 27m 56s |
| `moana-2` | Moana 2 | `Hmxnt` | 31m 38s |
| `sesame-elmo` | Elmo's World Songs! | `as5aM` | 16m 31s |
| `tangled` | Songs from Tangled | `cj03K` | 21m 34s |
| `bedtime-songs` | Bedtime Songs | `4mWnv` | 37m 25s |
| `silly-songs` | Silly Songs | `cMXX0` | 40m 46s |
| `super-simple-favourites` | My Favourites | `1oSyS` | 37m 08s |
| `underwater-songs` | Underwater Songs | `abQS2` | 36m 37s |
| `speech-therapy-english` | I'm So Happy | `bOOrn` | 27m 49s |
| `speech-therapy-actions` | Action Songs | `4Kb4e` | 21m 13s |
| `speech-therapy-animals` | Animal Songs | `bS91e` | 27m 42s |
| `speech-therapy-feelings` | Feeling Songs | `3qj9w` | 23m 29s |
| `speech-therapy-food` | Food Songs | `8C2qv` | 23m 23s |
| `speech-therapy-routines` | Routine Songs | `cPguM` | 20m 09s |
| `speech-therapy-social` | Social Songs | `fGXSP` | 21m 10s |
| `speech-therapy-cantonese` | 說話歌 | `eaLXs` | 23m 39s |
| `speech-therapy-cantonese-animals` | 動物歌 | `gaXU1` | 21m 57s |
| `speech-therapy-cantonese-routines` | 日常歌 | `9sA21` | 20m 49s |
| `cantonese-christmas-songs` | 聖誕歌 | `2CgGf` | 29m 52s |
| `cantonese-animal-songs` | 動物朋友 | `1o3zW` | 19m 54s |
| `cantonese-community-songs` | 社區英雄 | `99ne4` | 15m 37s |
| `cantonese-concept-songs` | 認知歌 | `7lPpq` | 13m 40s |
| `cantonese-faith-songs` | 跟隨歌 | `8oSMf` | 30m 37s |
| `cantonese-happy-songs` | 開心歌 | `i1DOp` | 24m 14s |
| `cantonese-life-songs` | 生活歌 | `f3Ewf` | 22m 49s |
| `cantonese-movement-songs` | 動作歌 | `fArHb` | 17m 42s |
| `cantonese-play-songs` | 遊戲歌 | `i8Kiu` | 33m 29s |
| `cantonese-rhymes-active` | 跳跳歌 | `5ruyX` | 36m 56s |
| `cantonese-rhymes-calm` | 慢慢歌 | `aplJp` | 39m 43s |
| `cantonese-singles` | 精選歌 | `70yuv` | 38m 34s |
| `cantonese-transport-songs` | 交通工具 | `7kNzN` | 31m 45s |
| `classic-christmas` | Classic Christmas | `uIN6Q` | 27m 30s |

## Manual alternative

Upload the MP3s from `build/` at <https://my.yotoplay.com> → *Make Your Own* →
*Create playlist*. Fine for a one-off, but it won't track `cardId` for you.

## Notes

- Audio, builds and zips stay out of git (`.gitignore`); only scripts,
  metadata, covers and icon maps are committed.
- Uploads are SHA-256 deduplicated by Yoto, so re-running is cheap.
- Only use audio you have the right to use.
