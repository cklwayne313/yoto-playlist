#!/usr/bin/env bash
# Re-typeset every custom cover from its stored plate.
#
#   bash .opencode/skills/yoto-cover/scripts/rebuild_custom_covers.sh
#
# Plates are finished paintings with the character already in the scene. The
# plate in assets/ is the composed one, so this script only sets the mark, the
# series lockup and the title.
#
# The top line is one masthead: `HimHim · 志安哥哥`. The second word is either
# the artist (13 Cantonese albums) or the stage (學前 / PRE-SCHOOL on the nine
# speech cards). It is typeset in the same hand as the mark, never a chip.
#
# After a re-typeset:
#   python3 .opencode/print/build_print.py
#   python3 .opencode/print/build_vendor.py
#   python3 .opencode/print/make_zips.py
set -euo pipefail

cd "$(dirname "$0")/../../../.."

S=.opencode/skills/yoto-cover/scripts
A=.opencode/skills/yoto-cover/assets
P=playlists
CJK="/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc#2"
SERIES_SIZE=24

# One colour per series, fixed across its cards. Never taken from the title,
# which varies per card. "-" means no series word.
ZHI='#B4401C'    # 志安哥哥
JIA='#216347'    # 嘉芙姐姐
TIAN='#312F5F'   # 天晴童謠
YIN='#165462'    # 學前 (Cantonese speech)
SPE='#A63352'    # PRE-SCHOOL (English speech)

# The title ink is centred between the mark and the head, so the gap under the
# mark and the gap above the character stay equal. One CJK line wants 34%;
# two Latin lines want 36%. The series word is set at 24 px so an artist name
# never competes with the title.
series_args() { # series colour
  if [ "$1" = "-" ]; then
    return
  fi
  printf '%s\n' --series "$1" --series-colour "$2" --series-size "$SERIES_SIZE"
}

build_en() { # card colour max-size series series-colour WORD...
  local card=$1 colour=$2 cap=$3 series=$4 scol=$5; shift 5
  mapfile -t extra < <(series_args "$series" "$scol")
  python3 "$S/build_cover.py" \
    --bg "$A/$card-plate.jpg" \
    --title-bottom 0.36 --max-size "$cap" \
    "${extra[@]}" \
    --title "$@" --colour "$colour" --out "$P/$card/cover.jpg"
}

build_cjk() { # card colour series series-colour max-size WORD...
  local card=$1 colour=$2 series=$3 scol=$4 cap=$5; shift 5
  mapfile -t extra < <(series_args "$series" "$scol")
  python3 "$S/build_cover.py" \
    --bg "$A/$card-plate.jpg" --font "$CJK" --jitter 0.35 \
    --title-bottom 0.34 --max-size "$cap" \
    "${extra[@]}" \
    --title "$@" --colour "$colour" --out "$P/$card/cover.jpg"
}

# --- speech therapy, English: stage, not a clinical label --------------------
build_en speech-therapy-animals   '#A63352' 128 PRE-SCHOOL "$SPE" ANIMAL  SONGS
build_en speech-therapy-actions   '#C25E1E' 120 PRE-SCHOOL "$SPE" ACTION  SONGS
build_en speech-therapy-food      '#056158' 128 PRE-SCHOOL "$SPE" FOOD    SONGS
build_en speech-therapy-routines  '#134574' 120 PRE-SCHOOL "$SPE" ROUTINE SONGS
build_en speech-therapy-social    '#902D65' 124 PRE-SCHOOL "$SPE" SOCIAL  SONGS
build_en speech-therapy-feelings  '#74380F' 120 PRE-SCHOOL "$SPE" FEELING SONGS
build_en super-simple-favourites  '#0B6FA8' 118 -         -    MY PICKS

# Extra Songs now rides the official Super Mario Bros. Wonder key art (the
# painted plate is kept beside it as -plate-painted.jpg). The crop keeps
# Luigi, Peach and Mario; the title sits in the sky band above them on a cream
# halo, and the band runs to 0.30 or two Latin lines shrink below house size.
python3 "$S/build_cover.py" \
  --bg "$A/super-simple-extras-plate.jpg" \
  --title EXTRA SONGS --colour '#0B6FA8' --max-size 128 \
  --title-bottom 0.30 --halo '#FBF3DE' --halo-width 6 \
  --out "$P/super-simple-extras/cover.jpg"

# --- Cantonese ---------------------------------------------------------------
build_cjk cantonese-animal-songs      '#216347' 嘉芙姐姐 "$JIA"  140 動物朋友
build_cjk cantonese-community-songs   '#863C23' 嘉芙姐姐 "$JIA"  140 社區英雄
build_cjk cantonese-concept-songs     '#2A455F' 嘉芙姐姐 "$JIA"  140 認知歌
build_cjk cantonese-faith-songs       '#3F3F7A' 志安哥哥 "$ZHI"  140 跟隨歌
build_cjk cantonese-happy-songs       '#B4401C' 志安哥哥 "$ZHI"  140 開心歌
build_cjk cantonese-life-songs        '#0D534D' 志安哥哥 "$ZHI"  140 生活歌
build_cjk cantonese-movement-songs    '#7F2644' 嘉芙姐姐 "$JIA"  140 動作歌
build_cjk cantonese-play-songs        '#12544F' 志安哥哥 "$ZHI"  140 遊戲歌
build_cjk cantonese-rhymes-calm       '#312F5F' 天晴童謠 "$TIAN" 140 慢慢歌
build_cjk cantonese-singles           '#603562' 志安哥哥 "$ZHI"  140 精選歌
build_cjk speech-therapy-cantonese        '#165462' 學前 "$YIN" 140 說話歌
build_cjk speech-therapy-cantonese-animals '#235325' 學前 "$YIN" 140 動物歌

# 詞語歌 now rides the official Mario Party Superstars tea-party art: Toad and
# Peach on the table. The game's own "YOU ARE THE SUPERSTAR!" caption is patched
# out of the plate with a fill stretched from the plain table at its left, so it
# does not fight the title; the house green sits on a cream halo above the heads.
python3 "$S/build_cover.py" \
  --bg "$A/cantonese-word-boosters-plate.jpg" --font "$CJK" --jitter 0.35 \
  --title-bottom 0.28 --max-size 140 \
  --series 學前 --series-colour "$YIN" --series-size "$SERIES_SIZE" \
  --title 詞語歌 --colour '#235325' --halo '#FBF3DE' --halo-width 6 \
  --out "$P/cantonese-word-boosters/cover.jpg"

# 返學歌 now rides the Donkey Kong Country Tropical Freeze key art, cropped so
# the game's own logo sits whole at the foot of the card. DK's fur and the
# pale ice behind it want opposite inks, so the house red sits on a cream halo
# and the band stops above his eyes; the series word is forced cream because
# teal drowns on the saturated sky behind the masthead.
python3 "$S/build_cover.py" \
  --bg "$A/cantonese-nursery-routines-plate.jpg" --font "$CJK" --jitter 0.35 \
  --title-bottom 0.26 --max-size 128 \
  --series 學前 --series-colour "$YIN" --series-size "$SERIES_SIZE" \
  --series-ink cream \
  --title 返學歌 --colour '#B4401C' --halo '#FBF3DE' --halo-width 6 \
  --out "$P/cantonese-nursery-routines/cover.jpg"

# Classic Christmas composites the publisher's Snowman rather than repainting him:
# white pencil on white snow only survives as the exact Raymond Briggs art.
python3 "$S/build_cover.py" \
  --bg "$A/classic-christmas-plate.jpg" \
  --char "$A/classic-christmas-character.png" \
  --char-top 0.35 --char-bottom 0.0 \
  --title-bottom 0.34 --max-size 128 \
  --title CLASSIC CHRISTMAS --colour '#FBF3DE' \
  --out "$P/classic-christmas/cover.jpg"

# 交通工具 is painted as one street scene rather than a composited bus. The bus
# is mid-ground, so its roof sits at ~55%: the title stays in the open sky and
# the street carries the eye down to it. Forcing the head to 33% would zoom the
# street and lose the shophouses that make it read as Hong Kong.
python3 "$S/build_cover.py" \
  --bg "$A/cantonese-transport-songs-plate.jpg" --font "$CJK" --jitter 0.35 \
  --title-bottom 0.34 --max-size 140 \
  --series 嘉芙姐姐 --series-colour "$JIA" --series-size "$SERIES_SIZE" \
  --title 交通工具 --colour '#234462' \
  --out "$P/cantonese-transport-songs/cover.jpg"

# 跳跳歌 uses Jim Field's mid-jump frog, whose eyes sit at 38%, so its band
# stops there rather than at the usual 34%.
python3 "$S/build_cover.py" \
  --bg "$A/cantonese-rhymes-active-plate.jpg" --font "$CJK" --jitter 0.35 \
  --title-bottom 0.37 --max-size 140 \
  --series 天晴童謠 --series-colour "$TIAN" --series-size "$SERIES_SIZE" \
  --title 跳跳歌 --colour '#A93E23' \
  --out "$P/cantonese-rhymes-active/cover.jpg"

# 日常歌 was repainted as a morning scene (the sleep-story dinosaur waking up),
# so its title moved from cream to the house green and its band stops at the
# head, which now sits at 31% rather than 34%.
python3 "$S/build_cover.py" \
  --bg "$A/speech-therapy-cantonese-routines-plate.jpg" --font "$CJK" --jitter 0.35 \
  --title-bottom 0.31 --max-size 140 \
  --series 學前 --series-colour "$YIN" --series-size "$SERIES_SIZE" \
  --title 日常歌 --colour '#235325' \
  --out "$P/speech-therapy-cantonese-routines/cover.jpg"

# 聖誕歌 is the other optical exception. Its hat sits high and wide, so the title
# is capped at 124 px and lifted 16 px: measured between the *visible* mark and
# the brim, that is where the two gaps read equal. Everything else stays on the
# geometric centring.
python3 "$S/build_cover.py" \
  --bg "$A/cantonese-christmas-songs-plate.jpg" --font "$CJK" --jitter 0.35 \
  --title-bottom 0.34 --max-size 124 --title-nudge 16 \
  --series 志安哥哥 --series-colour "$ZHI" --series-size "$SERIES_SIZE" \
  --title 聖誕歌 --colour '#FDFCEA' \
  --out "$P/cantonese-christmas-songs/cover.jpg"
#
# 童謠: Alice Mak's full-bleed McDull portrait on pink. The artwork carries its
# own ground, so there is no vignette or mount to fight; the title sits above.
python3 "$S/build_cover.py" \
  --bg "$A/cantonese-nursery-rhymes-plate.jpg" \
  --title-bottom 0.30 --max-size 150 --font "$CJK" --jitter 0.35 \
  --title 童謠 --colour '#20303A' \
  --out "$P/cantonese-nursery-rhymes/cover.jpg"

# The Power Of Love is the grown-ups card, now on the official Mario Kart 8
# Deluxe key art: Mario and Peach over the neon track. The ground is night
# sky, so the title flips to cream on a dark halo, in the open band above the
# couple.
python3 "$S/build_cover.py" \
  --bg "$A/the-power-of-love-plate.jpg" \
  --title "THE POWER" "OF LOVE" --colour '#FBF3DE' --max-size 118 \
  --title-bottom 0.42 --halo '#2A1B26' --halo-width 6 \
  --out "$P/the-power-of-love/cover.jpg"
