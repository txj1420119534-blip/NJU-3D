#!/usr/bin/env bash
# Linux Cloud background toolchain, independent from system Blender.
set -euo pipefail
cd "$(dirname "$0")/.."
for cmd in uv ffmpeg ffprobe git; do
    command -v "$cmd" >/dev/null || { echo "Missing $cmd" >&2; exit 1; }
done
encoders=$(ffmpeg -hide_banner -encoders)
grep -qw libx264 <<<"$encoders"
if [[ ! -e .venv-bpy ]]; then
    uv venv --python 3.11.18 .venv-bpy
fi
py=.venv-bpy/bin/python
if [[ ! -f .venv-bpy/pyvenv.cfg ]] || ! "$py" -I -c 'import sys; sys.exit(sys.version_info[:2] != (3, 11))'; then
    echo "Expected a dedicated Python 3.11 environment at .venv-bpy. Existing path left intact." >&2
    exit 1
fi
# PyPI 4.5.16's cp311 Linux wheel declares cp39 inside WHEEL. uv would
# reinstall it on every run. Reuse only a matching hash-locked installation.
stamp=.venv-bpy/.nju-lock
if ! sha256sum --check --status "$stamp" 2>/dev/null ||
   ! diff -q <(awk '/^[a-z]/{print $1}' tools/bpy.lock) <(uv pip freeze -q --python "$py"); then
    uv pip install --python "$py" --only-binary :all: --require-hashes -r tools/bpy.lock
    sha256sum tools/bpy.lock > "$stamp"
fi
if ! report=$(uv pip check -q --python "$py" 2>&1); then
    echo "$report" >&2
    expected='Found 1 incompatibility
The package `bpy` was built for a different platform'
    [[ "$report" == "$expected" ]] || exit 1
    grep -Fxq 'Tag: cp39-cp39-manylinux_2_28_x86_64' .venv-bpy/lib/python3.11/site-packages/bpy-4.5.16.dist-info/WHEEL
    echo "Known bpy 4.5.16 wheel metadata discrepancy. Checking actual cp311 runtime." >&2
fi
"$py" -I -c 'import bpy, sys
print(sys.version, bpy.app.version_string)
if bpy.app.version != (4, 5, 16) or not bpy.app.background or not bpy.app.build_options.cycles:
    raise RuntimeError("Expected background bpy 4.5.16 with Cycles")'
bash tools/geo_setup.sh
.venv/bin/python -I tools/geo_check.py
