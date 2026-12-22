---
format: songs
age: "2-4"
energy: mixed
use: [play, anywhere]
speech:
  level: words
  targets: [body, concepts]
---
# Word boosters — 詞語歌

**Title:** 詞語歌
**Subtitle:** 單字練習

**Inspired by:** 樂在課中's word-card songs — the same format as `衫褲鞋襪`, cut
down to one target per track. Five face songs, two body-part songs, then
vehicles and fruit.
**Cover:** `cover.jpg` — a painted bathroom with Toad (Nintendo) on a step
stool pointing at his face in the mirror; `HimHim` mark and plain type. Not a
Yoto card, and not official Yoto artwork.
**Tracks:** 9 · **Runtime:** 10:00 · **Status:** verified

## 點用（how to use it）

The five face songs are the work: each is under a minute, names one part and
does one action. Sit facing him, point to your nose / mouth / ear, sing the word,
then pause and wait for a look, a point or a sound.

- **小眼睛** — eyes, look, blink.
- **鼻子歌** — nose, smell, point.
- **嘴巴歌** — mouth, open, eat / talk.
- **耳朵歌** — ears, listen, cupped hand.
- **舌頭歌** — tongue, out, lick.
- **眼耳口鼻** and **頭頸手腳** — the same words in a word-card song, so he hears
  them in a different order.
- **香港的交通工具** and **水果歌** — high-interest nouns; use them after the body
  songs, not instead of them.

Three or four tracks at a time is enough. Repeat the same three tomorrow.

## Track list

| # | 歌 | 長度 | 目標 | 頻道 | 聽 |
|---|---|---|---|---|---|
| 1 | 小眼睛 | 0:37 | 眼、望 | 樂在課中 | https://youtu.be/C8M7o-D6zK4 |
| 2 | 鼻子歌 | 0:48 | 鼻、聞 | 樂在課中 | https://youtu.be/xwT3_ouRV_A |
| 3 | 嘴巴歌 | 0:36 | 嘴、食／講 | 樂在課中 | https://youtu.be/SSrqtmw3vSA |
| 4 | 耳朵歌 | 0:40 | 耳、聽 | 樂在課中 | https://youtu.be/LPC8yFeDz6Q |
| 5 | 舌頭歌 | 0:38 | 舌、舔 | 樂在課中 | https://youtu.be/G22WrX_MHAY |
| 6 | 眼耳口鼻 | 1:55 | 五官 | 樂在課中 | https://youtu.be/OGmE2uCM9m0 |
| 7 | 頭頸手腳 | 2:34 | 頭、頸、手、腳 | 樂在課中 | https://youtu.be/LmftcbIogR8 |
| 8 | 香港的交通工具 | 1:12 | 巴士、小巴、的士、港鐵 | 樂在課中 | https://youtu.be/XIMZD1dPAHU |
| 9 | 水果歌 | 1:00 | 水果名 | 樂在課中 | https://youtu.be/kIt7zFwSIMo |

## Notes

- The five face songs are 2017 recordings, 36–48 seconds each — no story, no
  verse to follow, just the word and the action. That is why they work.
- `眼耳口鼻` and `頭頸手腳` use the same 非華語教學 word-card format as
  `衫褲鞋襪`, with English labels on screen for the adult.
- `香港的交通工具` and `水果歌` are the high-interest nouns; keep them as the
  reward after the face work. `水果歌` is really a food-group song — take the
  fruit names and leave the food pyramid for later.
- New to the library: all nine.
- No Mandarin. Hong Kong channel only.

## Cover build

- **Art:** official Nintendo eShop key art: the Mario Party Superstars
  "YOU ARE THE SUPERSTAR!" art (Toad and Peach on the tea-party table), used
  directly as the card background. The game's own caption is patched out of
  the plate with a fill stretched from the plain table at its left; the
  painted plate is kept beside it as `-plate-painted.jpg`.
  Stored as `.opencode/skills/yoto-cover/assets/cantonese-word-boosters-plate.jpg`.
- **Composed** with the `yoto-cover` skill at **638 × 1011 px, 300 DPI**
  (54 × 85.6 mm) — one image per card, used for the app upload and the print
  sheet:

```bash
python3 .opencode/skills/yoto-cover/scripts/build_cover.py \
  --bg .opencode/skills/yoto-cover/assets/cantonese-word-boosters-plate.jpg \
  --font "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc#2" --jitter 0.35 \
  --title-bottom 0.28 --max-size 140 \
  --series 學前 --series-colour '#165462' --series-size 24 \
  --title 詞語歌 --colour '#235325' \
  --halo '#FBF3DE' --halo-width 6 \
  --out playlists/cantonese-word-boosters/cover.jpg
```

- Not official Yoto art. Personal card only.

## Checklist

- [x] every link opened and duration checked
- [x] Hong Kong channels only, no Mandarin
- [ ] listen through once
- [ ] add the audio to a Make Your Own playlist
- [ ] link the blank card
