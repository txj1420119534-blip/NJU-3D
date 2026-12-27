#!/usr/bin/env bash
# NEW must not exist. Optional SOURCE is a clean Campus 02 delivery.
set -euo pipefail
if [[ $# -lt 1 || $# -gt 2 ]]; then echo "Usage: $0 NEW [SOURCE02]" >&2; exit 2; fi
dest=$(realpath -m "$1")
if [[ $# -eq 2 ]]; then original=$(realpath "$2"); fi
cd "$(dirname "$0")/../../.."
s=campuses/gulou/campus3
py=.venv/bin/python
bp=.venv-bpy/bin/python
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1
mkdir -- "$dest"
if [[ $# -eq 1 ]]; then
    original="$dest/rebuilt-02"
    bash campuses/gulou/campus2/build.sh "$original"
fi
stage() {
    local label=$1
    shift
    "$py" -I tools/measure.py "$dest" "$label" "$@"
}
stage survey "$py" -I "$s/survey3.py" "$original" "$dest"
stage path "$py" -I "$s/path3.py" "$dest/metric.json" "$dest"
for key in north hall west east museum quads; do
    stage "lib-$key" "$bp" -I "$s/library.py" "$original" "$dest" "$key"
done
stage west-bays "$bp" -I "$s/craft_bays.py" "$dest/west.blend" "$dest/west-bays.json"
stage west-plot "$py" -I "$s/craft_bays.py" "$dest/west-bays.json" "$dest/west-bays.png"
stage roofs "$bp" -I "$s/survey_roofs.py" "$dest" "$dest/roof.json"
stage quad-check "$bp" -I "$s/../campus2/quad_check.py" "$dest/quads.blend" "$dest/final-quads.json"
stage east-check "$bp" -I "$s/../campus2/east_check.py" "$dest" "$dest/final-east.json"
stage assembly "$bp" -I "$s/assemble3.py" "$dest"
stage journey "$py" -I "$s/journey.py" "$dest" "$dest"
echo "Open $dest/campus.blend together with its six relative libraries."
