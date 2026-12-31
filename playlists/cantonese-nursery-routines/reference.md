---
format: songs
age: "2-4"
energy: mixed
use: [play, anywhere]
speech:
  level: words
  targets: [routines, social, actions]
---
# Nursery routines — 返學歌

**Title:** 返學歌
**Subtitle:** 校園程序

**Inspired by:** the nursery day, sung with 樂在課中's school-routine songs. Eight
short tracks for the transitions that repeat every morning and afternoon.
**Cover:** `cover.jpg` — a warm painted nursery cloakroom with Spot the Dog
(from Eric Hill's *Where's Spot?*) looking up at a hanging coral backpack,
cubbies, a mustard coat and tiny shoes, in the same gouache style; `HimHim`
mark and plain type. The character is the publisher's art; the scene and
lettering are ours. Make Your Own card, not a retail Yoto card.
**Tracks:** 8 · **Runtime:** 11:00 · **Status:** verified

## 點用（how to use it）

Each song belongs to one moment, not to a listening session. Play it at the
transition it names, sing the instruction, do the action, then pause and let him
do the next step.

- **歡迎歌** — the moment he arrives; wave and sit down.
- **排隊歌** — before lining up; one behind another, hands down, eyes front,
  quiet.
- **搭校巴** — the boarding steps: bag off, seatbelt on, sit well, look at the
  scenery. Only if he takes one; otherwise it is still a vehicle song.
- **校園設施歌** — name the music room, art room, library and playground as you
  pass them.
- **朝早返到課室要做啲乜** — bag away, then sit down.
- **放學執書包** — bag packed, coat on, ready to go.
- **沖廁歌** — the toilet steps, one at a time.
- **再見歌** — wave bye to the teacher and the room.

Do not play the whole card in one go. One transition, one song, then the real
action. The routine words stick because they come back at the same time and
place.

## Track list

| # | 歌 | 長度 | 目標 | 頻道 | 聽 |
|---|---|---|---|---|---|
| 1 | 歡迎歌（早晨） | 1:12 | 打招呼、坐好 | 樂在課中 | https://youtu.be/0PzUpcQXTIQ |
| 2 | 排隊歌（童聲版） | 1:00 | 排隊、跟好、安靜 | 樂在課中 | https://youtu.be/M5TjBQrYAsU |
| 3 | 搭校巴 | 1:25 | 上車程序、安全帶 | 樂在課中 | https://youtu.be/MkYjx83GKAo |
| 4 | 校園設施歌 | 1:18 | 音樂室、視藝室、圖書館、操場 | 樂在課中 | https://youtu.be/gmeHw2W9gV0 |
| 5 | 朝早返到課室要做啲乜 | 1:22 | 早晨程序、執書包 | 樂在課中 | https://youtu.be/_kKWvM6jV14 |
| 6 | 放學執書包 | 1:28 | 放學程序、收拾 | 樂在課中 | https://youtu.be/f_-vFYk5Nnc |
| 7 | 沖廁歌 | 2:13 | 廁所程序、自理 | 樂在課中 | https://youtu.be/Xp_IW6yFhno |
| 8 | 再見歌（童聲版） | 1:02 | 講再見、社交 | 樂在課中 | https://youtu.be/yUu-omaSnlU |

## Notes

- All eight are **樂在課中**, the same team behind `衫褲鞋襪` — short, one
  routine per song, with the action shown on screen.
- **Deliberate overlap:** `歡迎歌（早晨）` is also track 1 of
  `speech-therapy-cantonese-routines`, same recording. It is the start of both
  the home day and the nursery day.
- `再見歌` is on `speech-therapy-cantonese` as the adult-voice version; this is
  the children's-voice version, which is easier to join.
- `洗手歌` already lives on `speech-therapy-cantonese-routines`, so it is not
  repeated here.
- **Lyrics verified 2026-12-21** against the on-screen text (frame OCR): the
  targets in the table are what the videos actually sing — 排隊歌 is 一個跟一個、
  手放兩旁、雙眼望前、保持安靜 (no 輪流), and 校園設施歌 names 音樂室、視藝室、
  圖書館、操場, not 課室 or 廁所.
- No Mandarin. Hong Kong channel only.

## Cover build

- **Character art:** Spot the Dog from Eric Hill's *Where's Spot?* (Puffin /
  Yoto's *Where's Spot and Other Stories* cover art), painted into the scene
  in the house soft gouache style. Official art, personal card only; Spot is
  baked into the plate, so there is no separate character cut-out.
- **Background:** painted for this card — warm cream polka-dot cloakroom with
  window, wooden cubbies, coral backpack, mustard coat, tiny shoes and sage
  mat; no text — kept as
  `.opencode/skills/yoto-cover/assets/cantonese-nursery-routines-plate.jpg`.
- **Composed** with the `yoto-cover` skill at **638 × 1011 px, 300 DPI**
  (54 × 85.6 mm) — one image per card, used for the app upload and the print
  sheet:

```bash
python3 .opencode/skills/yoto-cover/scripts/build_cover.py \
  --bg .opencode/skills/yoto-cover/assets/cantonese-nursery-routines-plate.jpg \
  --font "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc#2" --jitter 0.35 \
  --title-bottom 0.42 --max-size 140 \
  --series 學前 --series-colour '#165462' --series-size 24 \
  --title 返學歌 --colour '#B4401C' \
  --out playlists/cantonese-nursery-routines/cover.jpg
```

- Not official Yoto art. Personal card only.

## Checklist

- [x] every link opened and duration checked
- [x] on-screen lyrics checked with OCR, 2026-12-21
- [x] Hong Kong channels only, no Mandarin
- [ ] listen through once
- [x] add the audio to a Make Your Own playlist
- [ ] link the blank card
