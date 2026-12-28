# Icon sources

Custom 16x16 chapter icons are made from existing online art, not generated
pictures and not cropped video frames. The source SVG is kept here so the
16x16 PNG can be re-rendered at any time.

## Twemoji

Graphics from [Twemoji](https://github.com/jdecked/twemoji), © Twitter, Inc
and other contributors, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Files in
`twemoji/` were recoloured for Hong Kong colourways (see below); otherwise
unchanged.

| File | Twemoji code | Change | Used on |
|---|---|---|---|
| `backpack.svg` | `1f392` | none | 日常歌 09 返學啦 |
| `boy-face.svg` | `1f466` | none | 日常歌 11 眼耳口鼻; 認知歌 03 眼耳口鼻 |
| `person-standing.svg` | `1f9cd` | none | 日常歌 12 頭頸手腳; speech-therapy-english 08 and super-simple-favourites 08 Head Shoulders Knees And Toes |
| `hk-minibus.svg` | `1f690` | cream body `#F3E3A3`, red roof/trim `#C0392B` | 日常歌 13 香港的交通工具; 交通工具 07 搭小巴 |
| `hk-taxi.svg` | `1f695` | red body `#E04334`, dark red trim `#B02A21` | 交通工具 06 搭的士 |
| `hk-ferry.svg` | `26f4` | green hull `#2E9E5B`, green funnel `#1F7A45` | 交通工具 09 搭渡輪 |
| `metro.svg` | `1f687` | none | 交通工具 11 搭港鐵 |
| `toilet.svg` | `1f6bd` | none | 生活歌 04 痾臭臭 |
| `bubbles.svg` | `1fae7` | none | 生活歌 11 吹泡泡 |
| `rotate-arrows.svg` | `1f504` | none | 動作歌 08 轉轉轉 |
| `rock.svg` | `1faa8` | none | 遊戲歌 05 抌個大石頭 |
| `ant.svg` | `1f41c` | none | 慢慢歌 07 勤力螞蟻懶蟋蟀; 動物歌 07 有隻蟻 |
| `goose.svg` | `1fabf` | none | 慢慢歌 11 詠鵝 |
| `cyclone.svg` | `1f300` | none | 童謠 02 氹氹轉 |
| `mosquito.svg` | `1f99f` | none | 童謠 09 打開蚊帳 |
| `laugh.svg` | `1f604` | none | 精選歌 08 開心笑 |
| `lantern.svg` | `1f3ee` | none | 精選歌 10 元宵節 |
| `rowing-boat.svg` | `1f6a3` | none | 精選歌 16 龍舟競渡，衝！ |
| `pot-of-food.svg` | `1f372` | none | 認知歌 05 打邊爐 |
| `swimming.svg` | `1f3ca` | none | 認知歌 07 游泳去 |
| `face-mask.svg` | `1f637` | none | 社區英雄 05 抗疫天使 |
| `playground-slide.svg` | `1f6dd` | none | 社區英雄 07 我愛遊樂場; 跳跳歌 09 去公園玩 |
| `yoga.svg` | `1f9d8` | none | 開心歌 06 Q版護脊操 |
| `running.svg` | `1f3c3` | none | 動作歌 01 跟我做早操 |
| `open-hands.svg` | `1f450` | none | 動作歌 05 左手右手轉個圈 |
| `pinching-hand.svg` | `1f90f` | none | 遊戲歌 03 抓抓抓 |
| `toothbrush.svg` | `1faa5` | none | 跳跳歌 05 數字歌 刷牙歌 |
| `walking.svg` | `1f6b6` | none | speech-therapy-actions 03 Forward and Back |
| `man-walking.svg` | `1f6b6-200d-2642-fe0f` | none | speech-therapy-actions 08 Walking Down the Street |
| `red-circle.svg` | `2b55` | none | speech-therapy-actions 05 Make A Circle |
| `speech-balloon.svg` | `1f4ac` | none | speech-therapy-social 01 What's Your Name? |

Twemoji's tram `1f68b` was tried and dropped: it is a single-deck streetcar and
did not read as the Hong Kong double-decker 電車 / 叮叮 at 16×16. Its rowing
boat `1f6a3` is used for the dragon-boat race song instead of a dragon-boat
silhouette, because the paddler and water read much more clearly at 16×16.

## Wikimedia Commons

| File | Source | Licence | Used on |
|---|---|---|---|
| `wikimedia/BSicon_DDTRAM.svg` | [BSicon DDTRAM.svg](https://commons.wikimedia.org/wiki/File:BSicon_DDTRAM.svg), author Sameboat | Public domain | 交通工具 08 搭電車; 跳跳歌 13 媽媽帶我去搭叮叮 |

This is the Hong Kong double-deck tramway route-diagram icon: a green
double-decker front view with two rows of windows, a yellow destination box
and roof pole, which stays readable at 16×16.

## Rendering

Render each SVG directly at 16x16 with a transparent background (headless
Chrome or a browser), e.g.:

```html
<html><body style="margin:0;background:transparent">
  <img src="file:///absolute/path/to/icon.svg"
       style="display:block;width:16px;height:16px">
</body></html>
```

```bash
google-chrome --headless=new --no-sandbox --disable-gpu --hide-scrollbars \
  --force-device-scale-factor=1 --default-background-color=00000000 \
  --window-size=16,16 --screenshot=playlists/<name>/icons/NN.png \
  file:///tmp/icon.html
```

Zero out alpha below 8 on the resulting PNG, review it with
`/usr/bin/python3 icon-lab/audit.py <name>`, then apply with
`/usr/bin/python3 icon-lab/apply_icons.py <name> --dir playlists/<name>/icons`.
