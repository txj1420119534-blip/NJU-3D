#!/usr/bin/env bash
# Build and re-open a fresh copy of the Gulou pilot.
set -euo pipefail
cd "$(dirname "$0")/.."
bin="${BLENDER:-}"
if [[ -z "$bin" ]]; then bin="$(bash tools/setup_blender.sh "$@")"; fi
"$bin" --version | head -n 1
folder="build/gulou"
mkdir -p "$folder"
dest="$(mktemp -d "$folder/run-XXXXXX")"
"$bin" -b --factory-startup --disable-autoexec --python-exit-code 1 -P campuses/gulou/north.py -- --out "$dest" --width "${WIDTH:-840}" --samples "${SAMPLES:-6}"
"$bin" -b --factory-startup --disable-autoexec --python-exit-code 1 -P tools/verify.py -- "$dest"
printf '\nVerified %s\n' "$dest"
