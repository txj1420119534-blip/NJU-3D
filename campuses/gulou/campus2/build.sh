#!/usr/bin/env bash
# Build self-contained detail files, the relative libraries and QA sidecars.
# bash campuses/gulou/campus2/build.sh PATH_TO_NEW_DIRECTORY [Gulou-01]
set -euo pipefail
if [[ $# -lt 1 || $# -gt 2 ]]; then
    echo "Usage: $0 NEW_OUTPUT_DIRECTORY [CAMPUS_01_DIRECTORY]" >&2
    exit 2
fi
out=$(realpath -m "$1")
extras=()
if [[ $# == 2 ]]; then
    previous=$(realpath "$2")
    for k in north hall; do test -s "$previous/$k.blend"; done
    extras=(--previous "$previous")
fi
cd "$(dirname "$0")/../../.."
s=campuses/gulou/campus2
py=.venv/bin/python
bp=.venv-bpy/bin/python
test -x "$py" && test -x "$bp" || { echo 'Run tools/accept.sh and check the two Python environments.' >&2; exit 1; }
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3
mkdir -- "$out"
stage() {
    local name=$1
    shift
    "$py" -I tools/measure.py "$out" "$name" "$@"
}
stage survey "$py" -I "$s/terrain.py" "$out"
stage relief "$py" -I "$s/relief.py" "$out/metric.json" "$out/terrain.png"
for k in north hall; do
    stage "$k" "$bp" -I "$s/heritage.py" "$k" "$out" "${extras[@]}"
done
stage west "$bp" -I "$s/west2.py" "$out"
stage west-check "$bp" -I "$s/west_scale.py" "$out/west.blend" "$out/west-qa.json"
for k in east museum quads; do
    stage "$k" "$bp" -I "$s/$k.py" "$out"
done
stage collection-check "$bp" -I "$s/quad_check.py" "$out/quads.blend" "$out/quads-qa.json"
stage eastern-check "$bp" -I "$s/east_check.py" "$out" "$out/east-museum-check.json"
stage assembly "$bp" -I "$s/world.py" "$out"
echo "Open $out/campus.blend alongside its six libraries."
