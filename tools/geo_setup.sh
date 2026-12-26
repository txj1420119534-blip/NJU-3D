#!/usr/bin/env bash
# Standalone data tools. Never install these wheels into Blender's Python.
set -euo pipefail
tools_dir=$(cd "$(dirname "$0")" && pwd)
cd "${1:-$tools_dir/..}"
if [[ ! -e .venv && ! -L .venv ]]; then
    uv venv --python 3.12 .venv
fi
if [[ ! -f .venv/pyvenv.cfg ]] || ! .venv/bin/python -c 'import sys; sys.exit(sys.version_info[:2] != (3, 12))'; then
    echo "Expected a Python 3.12 virtual environment at .venv. Existing path left intact." >&2
    exit 1
fi
uv pip install --python .venv/bin/python --only-binary :all: --require-hashes -r "$tools_dir/geo.lock"
uv pip check --python .venv/bin/python
