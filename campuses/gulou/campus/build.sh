#!/usr/bin/env bash
# Rebuild the editable campus without reference photographs or network access.
set -euo pipefail
cd "$(dirname "$0")/../../.."
s=campuses/gulou/campus
py=.venv/bin/python
bp=.venv-bpy/bin/python
if (( $# > 1 )); then
    echo 'Usage: bash campuses/gulou/campus/build.sh [NEW_DIRECTORY]' >&2
    exit 2
fi
bash tools/storage.sh
if [[ $# == 1 ]]; then
    run=$1
    mkdir -- "$run"
else
    mkdir -p build/gulou
    run=$(mktemp -d build/gulou/run-XXXXXX)
fi
echo "Gulou output: $run"
stage() {
    local key=$1
    shift
    if ! "$py" -I tools/measure.py "$run" "$key" "$@" >"$run/$key.log" 2>&1; then
        tail -20 "$run/$key.log" >&2
        return 1
    fi
    tail -1 "$run/$key.log"
}
stage survey "$py" -I "$s/survey.py" "$run"
stage atlas "$py" -I "$s/atlas.py" "$run/metric.json" "$run/atlas.html"
for key in north hall west; do
    stage "$key" "$bp" -I "$s/$key.py" "$run"
done
stage checks "$bp" -I "$s/check.py" "$run" "$run/checks.json"
stage plans "$py" -I "$s/north_plans.py" "$run/north.blend" "$run/north-plans.png"
stage campus "$bp" -I "$s/assemble.py" "$run/metric.json" "$run"
echo "Open $run/campus.blend. Keep all four .blend files together."
