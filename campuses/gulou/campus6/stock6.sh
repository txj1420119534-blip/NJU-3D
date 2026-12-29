#!/usr/bin/env bash
# Prepare a fresh scratch directory for the external camera. No system changes.
set -euo pipefail
if [[ $# != 2 ]];then echo "usage: bash stock6.sh ASSEMBLY WORK" >&2;exit 2;fi
scene=$(realpath "$1")
dest=$(realpath -m "$2")
cd "$(dirname "$0")/../../.."
s=campuses/gulou/campus6
p=campuses/gulou/campus4
py=.venv/bin/python
bp=.venv-bpy/bin/python
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-4}
mkdir -- "$dest"
test -s "$scene/campus.blend"
# Library working copies put surveys at their root. The portable Blender
# release keeps the same files under 数据 next to the camera records.
site=$scene
if [[ ! -f "$site/metric.json" && -f "$scene/数据/metric.json" ]]; then
    site="$scene/数据"
fi
for file in district.json metric.json garden.json; do test -s "$site/$file";done
test -s "$scene/north.blend"
if [[ -f "${EMBREE_INCLUDE:-/usr/include}/embree4/rtcore.h" ]]; then
    headers=${EMBREE_INCLUDE:-/usr/include}
else
    bash campuses/gulou/campus5/compiler.sh "$dest"
    headers="$dest/includes/usr/include"
fi
for unit in film6 negative_check;do
    g++ -std=c++17 -O3 -march=native -ffast-math -fopenmp -Wall -Wextra \
        -I"$headers" "$s/$unit.cpp" -l:libembree4.so.4 -o "$dest/$unit"
done
if [[ -n "${NJU_MAP_ATLAS:-}" ]];then
    cp --reflink=auto -- "$NJU_MAP_ATLAS" "$dest/maps.bin"
else
    "$py" -I "$p/optics.py" maps "$dest/maps"
    "$py" -I "$p/optics.py" atlas "$dest/maps" "$dest/maps.bin"
fi
# Use a separate camera scratch area. Link to editorial files read-only.
for file in district.json metric.json garden.json;do ln -s -- "$site/$file" "$dest/$file";done
ln -s -- "$scene/north.blend" "$dest/north.blend"
"$bp" -I "$s/lamplight.py" "$scene" "$site" "$dest/rig.json"
"$py" -I "$s/rooms6.py" "$dest/rig.json" "$dest/interior"
"$py" -I "$s/reflectors6.py" "$dest/interior.light" "$dest/front.light"
"$bp" -I "$s/stream6.py" "$scene/campus.blend" "$dest/survey.geo"
"$bp" -I "$s/emulsion6.py" "$dest" "$dest/film.bin"
(cd "$dest";sha256sum -- film6 negative_check maps.bin rig.json interior.light front.light survey.geo survey.parts.json film.bin >inputs.sha256)
