#!/usr/bin/env bash
# Source-only build. The private drawing check is optional and runs separately.
set -euo pipefail
cd "$(dirname "$0")/../../.."
study=campuses/gulou/study
bash tools/storage.sh
/usr/bin/python3 -I -c 'import cairo, PIL'
mkdir -p build/gulou
run=$(mktemp -d build/gulou/run-XXXXXX)
echo "Study output: $run"

stage() {
    local name=$1
    shift
    if ! .venv/bin/python -I tools/measure.py "$run" "$name" "$@" >"$run/$name.log" 2>&1; then
        tail -n 20 "$run/$name.log" >&2
        return 1
    fi
    tail -n 1 "$run/$name.log"
}
stage surfaces .venv/bin/python -I "$study/textures.py" "$run"
stage model .venv-bpy/bin/python -I "$study/model.py" "$run"
stage render .venv-bpy/bin/python -I "$study/render.py" "$run" \
    --width "${WIDTH:-1536}" --samples "${SAMPLES:-10}"
stage folio /usr/bin/python3 -I "$study/sheets.py" "$run"
stage transfer .venv-bpy/bin/python -I "$study/inspect_asset.py" "$run"
echo "Review $run/north-study.pdf and $run/exchange/report.json"
bash tools/storage.sh
