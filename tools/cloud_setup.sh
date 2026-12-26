#!/usr/bin/env bash
# Linux Cloud background toolchain, independent from system Blender.
set -euo pipefail
tools_dir=$(cd "$(dirname "$0")" && pwd)
# Optional target allows installing from a pinned bootstrap bundle on legacy main.
cd "${1:-$tools_dir/..}"
for cmd in uv ffmpeg ffprobe git; do
    command -v "$cmd" >/dev/null || { echo "Missing $cmd" >&2; exit 1; }
done
encoders=$(ffmpeg -hide_banner -encoders)
grep -qw libx264 <<<"$encoders"

py=.venv-bpy/bin/python
if [[ ! -e .venv-bpy && ! -L .venv-bpy ]]; then
    uv venv --python 3.11.18 .venv-bpy
elif [[ -f .venv-bpy/pyvenv.cfg && -L "$py" && ! -e "$py" ]]; then
    # A restored workspace may lack the managed interpreter in the user's home.
    # Only repopulate the known uv location. Never retarget an unknown venv.
    managed=$(uv python dir)
    if [[ $(readlink "$py") == "$managed/cpython-3.11-linux-x86_64-gnu/bin/python3.11" ||
          $(readlink "$py") == "$managed/cpython-3.11.18-linux-x86_64-gnu/bin/python3.11" ]]; then
        uv python install --no-bin 3.11.18
    fi
fi
if [[ ! -f .venv-bpy/pyvenv.cfg ]] || ! "$py" -I -c 'import sys; sys.exit(sys.version_info[:3] != (3, 11, 18))'; then
    echo "Expected Python 3.11.18 at .venv-bpy. Check the interpreter link. Existing path left intact." >&2
    exit 1
fi

# PyPI 4.5.16's cp311 Linux wheel declares cp39 inside WHEEL. uv would
# reinstall it on every run. Check the lock digest and all installed versions.
lock="$tools_dir/bpy.lock"
stamp=.venv-bpy/.nju-lock
digest="$(sha256sum "$lock")"
signature="${digest%% *}  tools/bpy.lock"
versions_match() {
    diff -q <(awk '/^[a-z]/{print $1}' "$lock") <(uv pip freeze --color never -q --python "$py")
}
if [[ ! -f $stamp || $(<"$stamp") != "$signature" ]] || ! versions_match; then
    uv pip install --python "$py" --only-binary :all: --require-hashes -r "$lock"
    versions_match || { echo "Unexpected packages in .venv-bpy. Preserve it and use a dedicated environment." >&2; exit 1; }
    printf '%s\n' "$signature" > "$stamp"
fi
if ! report=$(uv pip check --color never -q --python "$py" 2>&1); then
    echo "$report" >&2
    expected='Found 1 incompatibility
The package `bpy` was built for a different platform'
    [[ "$report" == "$expected" ]] || exit 1
    info=.venv-bpy/lib/python3.11/site-packages/bpy-4.5.16.dist-info
    grep -Fxq 'Tag: cp39-cp39-manylinux_2_28_x86_64' "$info/WHEEL"
    grep -Fxq 'Requires-Python: ==3.11.*' "$info/METADATA"
    echo "Known bpy 4.5.16 wheel metadata discrepancy. Checking actual cp311 runtime." >&2
fi
"$py" -I -c 'import bpy, sys
print(sys.version, bpy.app.version_string)
if bpy.app.version != (4, 5, 16) or not bpy.app.background or not bpy.app.build_options.cycles:
    raise RuntimeError("Expected background bpy 4.5.16 with Cycles")'
bash "$tools_dir/geo_setup.sh" "$PWD"
.venv/bin/python -I "$tools_dir/geo_check.py"
