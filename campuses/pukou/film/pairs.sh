#!/usr/bin/env bash
# Assemble a comparison plate. Use model renders only for publication.
set -euo pipefail
if (( $# < 8 || ($# - 5) % 3 != 0 )); then
    echo "pairs.sh OUT.jpg TITLE NOTE OLD NEW [CAPTION OLD.png NEW.png] ..." >&2; exit 2
fi
out="$1"; title="$2"; note="$3"; old="$4"; new="$5"; shift 5
test ! -e "$out"
regular=/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc
bold=/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc
export MAGICK_THREAD_LIMIT=1
cols=$(( $# / 3 ))
width=1536
g=9
w=$((width/cols-2*g))
total=$(((w+2*g)*cols))
read -r a b < <(identify -format '%w %h\n' "$2")
h=$((w*b/a))
one=();two=()
for ((j=0;j<cols;j++)); do
    read -r p q < <(identify -format '%w %h\n' "$2")
    read -r r s < <(identify -format '%w %h\n' "$3")
    if (( p!=r || q!=s || p*b!=q*a )); then
        echo "Mismatched resolution $2 $3" >&2; exit 3
    fi
    one+=(-label "$old    /    $1" "$2")
    two+=(-label "$new    /    $1" "$3")
    shift 3
done
{
    convert -size "$total"x110 xc:'#132d37' -font "$bold" -fill '#faf9f4' -pointsize 32 -annotate +24+47 "$title" \
      -font "$regular" -fill '#a6cdc5' -pointsize 20 -annotate +26+84 "$note" miff:-
    montage -font "$regular" -fill '#323f42' -background '#f5f3ed' -pointsize 20 "${one[@]}" "${two[@]}" \
      -tile "${cols}x2" -geometry "${w}x${h}+${g}+${g}" miff:-
    convert -size "$total"x57 xc:'#e8e6df' -font "$regular" -fill '#314653' -pointsize 15 \
      -annotate +23+23 'NJU-3D    /    PUKOU     ·     © OpenStreetMap contributors   ·   ODbL 1.0   ·   openstreetmap.org/copyright' \
      -annotate +23+43 'Terrain derived from Copernicus WorldDEM-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018 · European Union and ESA  /  see survey/NOTICE.txt' miff:-
} | convert miff:- -background '#f5f3ed' -gravity center -append -strip -sampling-factor 4:4:4 -quality 89 "$out"
identify "$out"
