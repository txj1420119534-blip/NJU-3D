#!/usr/bin/env bash
# Assemble in a NEW directory. Input libraries in SOURCE03 are read-only.
set -euo pipefail
if [[ $# -lt 1 || $# -gt 2 ]]; then echo "Usage: $0 NEW [SOURCE03]" >&2; exit 2; fi
dest=$(realpath -m "$1")
if [[ $# -eq 2 ]]; then original=$(realpath "$2"); fi
cd "$(dirname "$0")/../../.."
s=campuses/gulou/campus4
p=campuses/gulou/campus3
py=.venv/bin/python
bp=.venv-bpy/bin/python
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
mkdir -- "$dest"
work="$dest/work"
mkdir "$work" "$work/site"
site="$work/site"
if [[ $# -eq 1 ]]; then
    original="$work/rebuilt-03"
    bash "$p/build.sh" "$original"
fi
stage() {
    local label=$1
    shift
    "$py" -I tools/measure.py "$work" "$label" "$@"
}
stage maps "$py" -I "$s/optics.py" maps "$work/maps"
stage survey "$py" -I "$s/survey4.py" "$original" "$site"
stage base-path "$py" -I "$p/path3.py" "$site/metric.json" "$site"
stage profile "$py" -I "$s/survey_profile.py" "$site"
stage north "$bp" -I "$s/north.py" "$original/north.blend" "$work/threshold"
stage hall "$bp" -I "$s/north_hall.py" "$work/threshold/north.blend" "$work/hall"
stage sign "$bp" -I "$s/north_sign.py" "$work/hall/north.blend" "$work/fitted"
cp "$work/hall/north.json" "$dest/hall-details.json"
# The 03 archive may include the reviewed, sill-corrected library.
sills="$original/sill"
if [[ -f "$sills/sill.json" && -f "$sills/quads.blend" ]]; then
    "$py" -I - "$original" <<'PYTHON'
import hashlib,json,sys
from pathlib import Path
root=Path(sys.argv[1])
info=json.loads((root/'sill/sill.json').read_text())
for name,tag in [('quads.blend','source_sha256'),('sill/quads.blend','sha256')]:
    if hashlib.sha256((root/name).read_bytes()).hexdigest()!=info[tag]:
        raise ValueError('Sill library provenance mismatch')
if info['after']['coplanar_pairs']:raise ValueError('Sill intersections')
PYTHON
else
    sills="$work/sill"
    stage sills "$bp" -I "$p/sill.py" "$original/quads.blend" "$sills"
fi
cp "$original"/{east,west,hall,museum}.blend "$sills/quads.blend" "$work/threshold/north.blend" "$site/"
stage base "$bp" -I "$p/assemble3.py" "$site"
cp "$site"/{metric.json,gate.json,grove.json,survey.json,terrain.png,atlas.html,hall.blend,east.blend,west.blend,quads.blend} "$dest/"
cp "$site/museum.blend" "$s/maps.json" "$work/fitted"/north.{blend,json} "$dest/"
cp "$work/threshold/north.json" "$dest/threshold.json"
cp campuses/gulou/campus/{gulou.geojson,DATA.md} "$dest/"
stage shot "$py" -I "$s/optics.py" path "$site" "$dest"
stage assembly "$bp" -I "$s/assemble.py" "$site" "$dest" "$work/maps" "$work/final.geo"
stage planting "$bp" -I "$s/grove4_check.py" "$dest" "$dest/vegetation.json"
stage match "$py" -I "$s/north_match.py" "$work/match"
cp "$work/match/fit.json" "$dest/"
stage course "$py" -I "$s/course.py" "$dest" "$dest"
echo "Open $dest/campus.blend with its six libraries. Keep work/ separate from the delivery."
