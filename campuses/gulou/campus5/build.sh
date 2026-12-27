#!/usr/bin/env bash
# Rebuild without touching a working library. Requires the 04 folder or its builder.
set -euo pipefail
if [[ $# -lt 1 || $# -gt 2 ]];then echo "usage: $0 NEW_DIRECTORY [SOURCE04]" >&2;exit 2;fi
dest=$(realpath -m "$1")
if [[ $# == 2 ]];then old=$(realpath "$2");fi
cd "$(dirname "$0")/../../.."
s=campuses/gulou/campus5
p=campuses/gulou/campus4
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
py=.venv/bin/python
bp=.venv-bpy/bin/python
mkdir -- "$dest"
work="$dest/work"
mkdir "$work"
if [[ $# == 1 ]];then
    old="$work/source04"
    bash "$p/build.sh" "$old"
fi
stage(){
    local label=$1
    shift
    "$py" -I tools/measure.py "$work" "$label" "$@"
}
bash "$s/compiler.sh" "$work"
for k in north hall west east museum quads;do
    stage "$k" "$bp" -I "$s/craft.py" "$old" "$dest" "$k"
done
cp "$old"/{gate.json,grove.json,atlas.html,maps.json,gulou.geojson,DATA.md} "$dest/"
stage roof "$bp" -I "$s/craft_roof.py" "$old/north.blend" "$dest/north.blend" "$old/fit.json" "$work/crest"
cp "$work/crest/roof.json" "$dest/"
stage scene "$bp" -I "$s/assemble5.py" "$old" "$dest" "$work" "$py"
stage clearance "$bp" -I "$s/grove5_check.py" "$dest" "$dest/vegetation.json"
stage course "$py" -I "$s/course.py" "$dest" "$dest"
echo "Launch campus.blend in the new directory. Leave work/ out of the archive."
