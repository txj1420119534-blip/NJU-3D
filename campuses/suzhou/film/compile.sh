#!/usr/bin/env bash
# Debian bookworm/trixie + Embree 4. No mutation of the Blender virtualenv.
set -euo pipefail
target="${1:?path to new binary}"
include="${2:-/usr/include}"
if [[ -e "$target" ]]; then echo "Use a new binary path" >&2; exit 1; fi
if [[ ! -r "$include/embree4/rtcore.h" ]]; then
  echo 'Embree 4 headers missing. Pass a directory containing embree4/rtcore.h.' >&2
  exit 1
fi
mkdir -p "$(dirname "$target")"
g++ -std=c++17 -Wall -Wextra -O3 -fno-math-errno -march=native -fopenmp -I"$include" \
  "$(dirname "$0")/preview.cpp" -l:libembree4.so.4 -o "$target"
