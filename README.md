# Yoto playlists

One folder per card: a `reference.md` with the link it was inspired by, a
numbered track list, and a YouTube link for every song — plus the card's own
`cover.jpg` when it mirrors a real Yoto card. The same folder also carries the
upload pipeline when a card has been published: `playlist.json` (title,
cardId), a square `cover.png`, `icons/`, and gitignored `audio/` + `build/`.

The markdown stays the source of truth; `playlist.py` turns it into a card on
the Yoto account — see [Build & publish](#build--publish).

**→ See [RANKING.md](RANKING.md)** for which playlists are actually good for a
2-year-old with a speech delay — rated, with verdicts and the cards that were
rejected.

## Lyrics

Optional, per card, in `playlists/<folder>/lyrics.md`:

```md
## 3. 有隻雀仔跌落水

有隻雀仔跌落水，
跌落水，跌落水，
有隻雀仔跌落水，
被水沖去。
```

The number and title must match the card's track table. The site shows the
songs under the card and the search box matches both song titles and whatever
lyrics exist. Keep it to traditional and public-domain songs; don't paste the
full lyrics of modern copyrighted recordings.

## Current playlists

| Playlist | Tracks | Runtime | Notes |
|---|---|---|---|
| `sing-with-raffi` | 10 | 21:28 | official audio, exact durations — best speech input |
| `cantonese-nursery-rhymes` | 12 | 21:49 | Hong Kong recordings only |
| `cantonese-nursery-routines` | 8 | 11:00 | 校園程序 — welcome → line up → school bus → bag → toilet → goodbye |
| `cantonese-life-songs` | 14 | 24:28 | 生活歌 — 志安歌歌 daily-life album; trim marks measured |
| `cantonese-rhymes-active` | 15 | 37:47 | 跳跳歌 — 天晴童謠 action songs, home language |
| `cantonese-rhymes-calm` | 14 | 40:43 | 慢慢歌 — same channel, slower songs |
| `cantonese-happy-songs` | 11 | 26:23 | 開心歌 — 志安歌歌 HAPPY! album |
| `cantonese-play-songs` | 14 | 36:39 | 遊戲歌 — 志安歌歌 Go! Go! Go! album |
| `cantonese-singles` | 18 | 41:55 | 精選歌 — 志安歌歌 singles and festival songs |
| `cantonese-transport-songs` | 16 | 34:13 | 交通工具 — 嘉芙姐姐 transport songs |
| `cantonese-community-songs` | 7 | 16:20 | 社區英雄 — 嘉芙姐姐 firefighters, doctors, postmen |
| `cantonese-animal-songs` | 9 | 21:15 | 動物朋友 — 嘉芙姐姐 dinosaurs, panda, lion, sea |
| `cantonese-concept-songs` | 7 | 14:19 | 認知歌 — 嘉芙姐姐 fruit, shapes, body, food |
| `cantonese-movement-songs` | 9 | 18:29 | 動作歌 — 嘉芙姐姐 clap, jump, turn, mask |
| `cantonese-faith-songs` | 7 | 31:51 | 跟隨歌 — 志安歌歌 FOLLOW album |
| `cantonese-christmas-songs` | 11 | 31:49 | 聖誕歌 — 志安歌歌 小禮物 album |
| `pre-school-songs` | 15 | 33:11 | Old MacDonald card, recordings differ |
| `farm-songs` | 15 | ~40 min | Super Simple Farm Songs |
| `happy-songs` | 14 | 40:59 | 13 of 14 durations match exactly |
| `little-bo-peep` | 15 | 34:30 | 15 sung, 15 instrumentals dropped |
| `row-your-boat` | 15 | 38:12 | 15 sung, 15 instrumentals dropped |
| `best-of-the-wiggles` | 20 | 38:05 | movement songs, official audio |
| `blippi-vehicles` | 12 | 32:30 | 12/12 official, vehicle vocabulary |
| `doggyland` | 17 | 31:43 | 17/17 official, affirmations + social scripts |
| `sesame-street` | 10 | 19:01 | 10/10 official, ABC/number songs |
| `sing-and-dance-with-raffi` | 10 | 17:44 | 10/10 official, exact durations |
| `super-simple-christmas` | 15 | 39:11 | 15/15 official, seasonal |
| `super-simple-favourites` | 16 | 37:58 | your six + routines/actions, official; custom cover art |
| `super-simple-extras` | 15 | 38:40 | the missing half of the 177-song card — vehicles, colours, counting; one version each, custom cover art |
| `bedtime-songs` | 15 | 37:51 | Super Simple Bedtime Songs, real card art |
| `silly-songs` | 15 | 40:31 | Super Simple Silly Songs, real card art |
| `underwater-songs` | 14 | 36:17 | Super Simple Underwater Songs, real card art |
| `speech-therapy-english` | 12 | 28:16 | SLP-sourced set, a target per track |
| `speech-therapy-cantonese` | 12 | 24:54 | HK therapy channels, no Mandarin |
| `speech-therapy-animals` | 10 | 28:02 | animal names + sounds |
| `speech-therapy-actions` | 10 | 21:49 | verbs, all Noodle & Pals |
| `speech-therapy-food` | 10 | 23:56 | mealtime words + choosing |
| `speech-therapy-routines` | 10 | 20:56 | shoes → teeth → bath → bed |
| `speech-therapy-social` | 10 | 21:48 | greet, ask, share, thank |
| `speech-therapy-feelings` | 10 | 24:00 | name a feeling, then settle |
| `speech-therapy-cantonese-animals` | 10 | 23:02 | 動物名 + 動物聲 |
| `speech-therapy-cantonese-routines` | 14 | 27:56 | 早晨到睡覺的程序 + 樂在課中五官、身體、交通、水果歌 |
| `caspar-traditional` | 20 | 46:34 | acoustic, official, best of the new batch for age 2 |
| `caspar-singalong` | 16 | 40:19 | acoustic originals, call-and-response |
| `sesame-elmo` | 10 | 17:19 | Elmo's World songs, official |
| `moana` | 13 | 28:39 | Disney soundtrack |
| `moana-2` | 16 | 32:41 | Disney, cleanest Disney match |
| `frozen-2` | 11 | 31:15 | Disney soundtrack |
| `encanto` | 9 | 31:55 | Disney soundtrack |
| `tangled` | 9 | 21:04 | Disney soundtrack |
| `lion-king` | 12 | 46:29 | Disney, film score included |
| `kidz-bop-party` | 10 | 33:08 | exact durations, but 5–8 material |

## Covers

Playlists that mirror a real Yoto card keep that card's artwork as `cover.jpg`,
pulled from the product page. Upload it as the playlist image when you create
the Make Your Own card, and it looks the same on the player.

- It's the publisher's artwork, so it's for your own card — don't redistribute it.
- `cantonese-nursery-rhymes` and `speech-therapy-cantonese` now have their own
  HimHim covers too — a Super Simple duck on a painted pond, and Finny the Shark
  underwater — so the whole Cantonese shelf uses our art, not borrowed Yoto art.
- `speech-therapy-english` uses Ms. Rachel's *I'm So Happy* art — the closest
  Yoto card to the theme, since her show began as a speech-and-language resource.
- The eight target cards use **eight different Super Simple characters**, one per
  card, so no two covers repeat: the Roundabouts pig (*Animal Songs*), the yellow
  Noodle & Pals friend (*Action Songs*), a Bumble Num (*Food Songs*), Carl's
  Rescue Crew (*Routine Songs*), a Rhymington Square monster (*Social Songs*),
  Lulu the Owl (*Feeling Songs*), the ABC Hop rabbit (動物歌) and a
  Roundabouts penguin (日常歌). Each sits in its own painted scene — meadow, sunburst,
  kitchen, morning sky, party wall, sand rings, garden, night sky. The
  characters are Super Simple's; the backgrounds and lettering are ours.
- `super-simple-favourites` has a custom cover: Super Simple's Noodle character
  on flat cream, titled *My Favourites*.
- `super-simple-extras` paints the pink Noodle & Pals pal into the playroom
  with a toy bus, plane, stacking rings, blocks and counting beads, titled
  *Extra Songs*. `cantonese-nursery-routines` puts Spot the Dog (from Eric
  Hill's *Where's Spot?*) in the painted cloakroom, looking up at the hanging
  coral backpack.
- Each Cantonese collection carries **its own character**, one per card and never
  repeated: Super Simple art on the eight 志安/天晴 cards (Bumble Num, Noodle &
  Pals, Rhymington Square, Peekaboo Cat, the smiling sun) and Pinkfong's Shark
  Family on the five 嘉芙 cards. Characters are the publishers' art; scenes and
  lettering are ours.
- `cantonese-rhymes-active` (跳跳歌) and `cantonese-rhymes-calm` (慢慢歌) are a
  matched pair from the same Hong Kong channel: one daytime meadow with coral
  lettering, one dusk meadow with indigo. No character on either — a collection
  card does not need one.
- Every custom cover carries the small hand-lettered **`HimHim`** mark, centred
  above the title in the same two colours every time — ink + coral, cream +
  coral on the dark card. It's the family's label, never a publisher logo, so
  the nine custom cards read as one set on the shelf without pretending to be
  official cards.

### The cover system

Custom covers are built from two stored assets per card, so a re-typeset never
depends on temp files:

```
.opencode/skills/yoto-cover/assets/<card>-plate.jpg      painted background, no character
.opencode/skills/yoto-cover/assets/<card>-character.png  official art, background removed
```

`scripts/build_cover.py` lays them out, `scripts/cutout.py` keys a character off
chroma green, and one command rebuilds all nine:

```bash
bash .opencode/skills/yoto-cover/scripts/rebuild_custom_covers.sh
python3 .opencode/print/build_print.py && python3 .opencode/print/build_vendor.py
```

Layout rules: 7% side margins; the mark in its own band at the top; the title
centred under it, two lines, `SONGS` on the second line; the block sized to the
space above the character, never touching it.

## Adding a playlist

Send a YouTube link — a playlist, a single video, or a card you've seen. I'll add
`playlists/<name>/reference.md` with the tracks pulled out, in order, each with
its link, and notes on anything swapped or missing.

To scaffold it yourself:

```bash
./playlist.py init <name> --youtube <playlist-or-video-url> [--title "..."]
```

That writes `reference.md` (tracks, lengths, links) and `playlist.json`. Review
the track list, add a Trim column (`m:ss`) where an intro jingle needs cutting,
then `./playlist.py publish <name>`.

## Build & publish

One folder per card is the whole workflow — the YouTube downloader and the Yoto
API uploader live in this repo now:

```bash
./playlist.py init <name> --youtube <url>   # scaffold reference.md from a YouTube link
./playlist.py sync <name>     # download missing tracks into audio/ (applies Trim cuts)
./playlist.py build <name>    # normalise to mono 44.1k/128k, -16 LUFS, tag, zip
./playlist.py upload <name>   # create or update the card on the Yoto account
./playlist.py publish <name>  # sync + build + upload in one go
```

- `sync`/`publish` need `.venv` (yt-dlp + ffmpeg); if it goes missing, rebuild
  it with `python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt`.
  `YTMP3_OUTPUT_DIR` / `YTMP3_FFMPEG` override the download dir and ffmpeg path.
- `sync` is idempotent: existing tracks are skipped, Trim cuts are applied once
  (recorded in `audio/.trims.json`), and length mismatches vs `reference.md`
  are reported at the end.
- `upload` remembers the resulting `cardId` in `playlist.json`, so re-running
  updates the same card instead of duplicating it; uploads are SHA-256
  deduplicated, so re-runs are cheap. `verify` prints what is stored on Yoto.
- Auth is one-time: create a **public** OAuth client at
  <https://dashboard.yoto.dev> (redirect `http://127.0.0.1:8787/callback`), then
  `./yoto_upload.py login --client-id <ID>`. Tokens live in `.yoto-token.json`
  (gitignored) and refresh automatically.
- Chapter icons: `./playlist.py official <name>` copies the retail card's icons
  when one exists; the `create-yoto-playlist` skill covers the rest.
- The `youtube` MCP server (download / inspect / search from any agent session)
  is registered in `opencode.json`.

## Printing the covers

Every card has **one** image: `playlists/<name>/cover.jpg` at **638 × 1011 px,
300 DPI** — 54 × 85.6 mm, the size of a Yoto card. That same file is what the app
accepts and what the print sheets embed. `print/` holds A4 / US Letter sheets
with nine labels each and crop marks. Print at **100% / Actual size** — never
"fit to page". Rebuild with:

```bash
python3 .opencode/print/build_print.py
```

See [print/README.md](print/README.md) for paper and trimming notes.

## Sending covers to a printer

`vendor/trim/` has every card at **54 × 85.5 mm, 300 DPI, no bleed**;
`vendor/bleed/` has the same art with **3 mm bleed**. Send whichever your printer
asks for — trim art into a bleed workflow gives white edges. See
[vendor/README.md](vendor/README.md).

## Browsing it as a website

The shelf is a small React app in `web/`, built with Vite. It is not edited by
hand: a Python step reads the markdown and emits the data the app renders.

```
playlists/<card>/reference.md ─┐
RANKING.md ────────────────────┼─> .opencode/site/emit.py ─> web/src/data/playlists.json
playlists/<card>/cover.jpg ────┘                            web/public/covers/
```

Run it locally:

```bash
cd web
npm install          # once
npm run dev          # emits the data, then serves on localhost:5173
npm run build        # emits, then builds web/dist
```

`npm run build` always runs `emit.py` first, so editing `reference.md` or
`RANKING.md` and rebuilding is the whole workflow — the markdown stays the single
source of truth, and React never parses it.

On a phone the app installs to the home screen and works offline: the shell, the
data and every cover thumbnail are precached, and full covers are cached as you
open them. Chapter icons are exported alongside each card — open a card to see
its track icons at 3× and actual 16×16 size, or use *Review track icons*
(`#/icons`) to scan every card's icons on one page.

Publishing is automatic: `.github/workflows/pages.yml` builds `web/dist` and
deploys it to GitHub Pages on every push to `main`. The site lives under
`/yoto-playlist/`, which `vite.config.js` sets as its base.

## Using a playlist

1. Open its `reference.md` and listen through the links.
2. Publish it: `./playlist.py publish <name>` — or upload the MP3s from
   `build/` by hand at [yotoplay.com](https://yotoplay.com) (Make Your Own →
   create playlist), which works but won't track the `cardId` for you.
3. Link the blank card: Yoto app → *Players* → your player → *Link a card*, then
   hold the card flat on the player's NFC spot until it beeps.

## Format

```markdown
# Playlist name

**Inspired by:** <link>
**Cover:** `cover.jpg`
**Tracks:** 14 · **Runtime:** 40:59 · **Status:** verified

| # | Track | Length | Channel | Listen |
|---|-------|--------|---------|--------|
| 1 | Song name | 3:55 | Channel | https://youtu.be/xxxxxxxxxxx |
```

## Removed for being unbuildable

Three cards were dropped rather than half-mirrored:

- **Ms. Rachel — I'm So Happy** — her album isn't on YouTube; only hour-long
  compilations. Buy the card; it's the best speech content of the lot.
- **Brown Bear & Friends** — an audiobook, and the only YouTube copies are
  unauthorised read-alouds. Read the board book instead.
- **The Laurie Berkner Collection** — a 3-card pack of 20–40 minute albums, not
  a track list.

Nothing here is blocked from coming back — say the word if you want one rebuilt.
