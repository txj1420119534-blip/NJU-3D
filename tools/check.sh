#!/usr/bin/env bash
# Build and re-open a fresh copy of the Gulou pilot.
set -euo pipefail
cd "$(dirname "$0")/.."
profile=()
if [[ ${1:-} == --lts ]]; then
    bash tools/storage.sh
    profile=(.venv-bpy/bin/python -I tools/measure.py)
    runner=(.venv-bpy/bin/python -I)
    [[ -x ${runner[0]} ]] || { echo "Run bash tools/cloud_setup.sh first" >&2; exit 1; }
else
    bin="${BLENDER:-}"
    if [[ -z "$bin" ]]; then bin="$(bash tools/setup_blender.sh "$@")"; fi
    "$bin" --version | head -n 1
    runner=("$bin" -b --factory-startup --disable-autoexec --python-exit-code 1 -P)
fi
folder="build/gulou"
mkdir -p "$folder"
dest="$(mktemp -d "$folder/run-XXXXXX")"
echo "Building $dest"
run_stage() {
    local name=$1
    shift
    if (( ${#profile[@]} )); then
        "${profile[@]}" "$dest" "$name" "${runner[@]}" "$@"
    else
        "${runner[@]}" "$@"
    fi
}
run_stage generate campuses/gulou/north.py -- --out "$dest" --width "${WIDTH:-840}" --samples "${SAMPLES:-6}"
run_stage verify tools/verify.py -- "$dest"
printf '\nVerified %s\n' "$dest"
