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
| `boy-face.svg` | `1f466` | none | 日常歌 11 眼耳口鼻 |
| `person-standing.svg` | `1f9cd` | none | 日常歌 12 頭頸手腳 |
| `hk-minibus.svg` | `1f690` | cream body `#F3E3A3`, red roof/trim `#C0392B` | 日常歌 13 香港的交通工具; 交通工具 07 搭小巴 |
| `hk-taxi.svg` | `1f695` | red body `#E04334`, dark red trim `#B02A21` | 交通工具 06 搭的士 |
| `hk-ferry.svg` | `26f4` | green hull `#2E9E5B`, green funnel `#1F7A45` | 交通工具 09 搭渡輪 |
| `metro.svg` | `1f687` | none | 交通工具 11 搭港鐵 |

Twemoji's tram `1f68b` was tried and dropped: it is a single-deck streetcar and
did not read as the Hong Kong double-decker 電車 / 叮叮 at 16×16.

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
