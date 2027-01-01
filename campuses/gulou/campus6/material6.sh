#!/usr/bin/env bash
# Optional surface branch. Does not write to the supplied campus, scene,
# camera files, existing charts or image libraries.
set -euo pipefail
if (( $# < 3 || $# > 6 ));then
    echo 'Usage: bash material6.sh SCANS H NEW [studio | film | gallery [maps.bin roll]]' >&2
    exit 2
fi
s=$(cd -- "$(dirname -- "$0")" && pwd)
root=$(cd "$s/../../.." && pwd)
py=$root/.venv/bin/python
bp=$root/.venv-bpy/bin/python
scans=$(realpath -m -- "$1")
stage=$(realpath -m -- "$2")
out=$(realpath -m -- "$3")
mode=${4:-studio}
case "$mode" in
    studio|film) (( $# <= 4 )) ;;
    gallery) (( $# == 6 )) || { echo 'Supply maps.bin and the edit folder' >&2;exit 2; }
        maps=$(realpath -- "$5")
        roll=$(realpath -- "$6")
        for k in "$maps" "$roll/camera.txt" "$roll/edit.json";do test -s "$k";done
        for k in survey.geo film.bin sight06H.field front.light;do test -s "$stage/$k";done ;;
    *) echo 'Choose studio, film or gallery' >&2;exit 2 ;;
esac
test -x "$py"
test -x "$bp"
if [[ $mode != studio ]];then
    test -s "$stage/survey.parts.json"
    headers=${EMBREE_INCLUDE:-/usr/include}
    if ! test -f "$headers/embree4/rtcore.h";then
        echo 'Set EMBREE_INCLUDE to the include directory for Embree 4' >&2
        exit 2
    fi
fi
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=${OMP_NUM_THREADS:-4}
export OMP_WAIT_POLICY=passive GOMP_SPINCOUNT=0
mkdir -- "$out"
stock="$out/stock"
"$py" -I "$s/patina6.py" fetch "$scans"
"$py" -I "$s/patina6.py" bake "$scans" "$stock" --plants
"$bp" -I "$s/bindery6.py" "$out/Gulou-Finishes.blend" --new "$scans" "$stock" \
    --threads "$OMP_NUM_THREADS" --samples 14 --width 1568 --proof "$out/samples.png"
"$bp" -I "$s/bindery6.py" "$out/Gulou-Finishes.blend"
if [[ $mode == studio ]];then exit 0;fi
"$py" -I "$s/finishlist6.py" "$stage/survey.parts.json" "$stock/slots.hpp"
common=(-std=c++17 -O3 -march=native -ffast-math -fopenmp -Wall -Wextra -I"$headers")
load=(-include "$stock/surface.hpp" -include "$stock/slots.hpp" -DNJU_CONTACT6)
camera(){
    local unit=$1 name=$2
    shift 2
    g++ "${common[@]}" "$@" "$s/$unit.cpp" -l:libembree4.so.4 -lz -o "$out/$name"
}
camera film6 film6Control
camera film6 film6G "${load[@]}"
camera film6 film6Linear "${load[@]}" -DNJU_SEPARATE6 -DNEGATIVE6_PLATES
camera lane6 lane6G "${load[@]}"
camera lane6 lane6EntryG "${load[@]}" -DNJU_STRIPE6
camera surfaceid6 surfaceid6
if [[ $mode == film ]];then exit 0;fi
"$py" -I "$s/surfaceproof6.py" "$stage" "$maps" "$roll" \
    "$out/film6Control" "$out/film6G" "$stock" "$out/gallery" \
    --jpeg --width 2048 --samples 10
"$out/surfaceid6" "$stage/survey.geo" "$out/gallery/camera.txt" >"$out/coverage.csv"
"$py" -I "$s/finishlist6.py" "$stage/survey.parts.json" "$out/coverage.json" \
    --coverage "$out/coverage.csv" "$out/gallery/evidence.json"
"$py" -I "$s/surfacebook6.py" "$out/gallery" "$out/Gulou-Surface.html" "$roll"
"$py" -I "$s/surfacebook6.py" "$out/gallery" "$out/Surface.html" "$roll" --width 1024
