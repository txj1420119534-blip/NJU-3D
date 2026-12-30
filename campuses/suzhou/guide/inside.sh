#!/usr/bin/env bash
# Read the exact contact stream and layout used for the 59-stop graph.
set -euo pipefail
set -C
here="$(cd "$(dirname "$0")" && pwd)"
web="$here/../web"
p="${PYTHON:-.venv/bin/python}"
site="${1:?SJ01 site}"
graph="${2:?directory from guide/run.sh}"
out="${3:?new test directory}"
include="${4:-/usr/include}"
test -s "$graph/contacts.bin"
test -s "$graph/layout.txt"
test -f "$include/embree4/rtcore.h"
"$p" -I "$web/levelcheck.py" "$graph/contacts.bin" "$out" --layout "$graph/layout.txt"
g++ -std=c++17 -Wall -Wextra -O2 -fno-math-errno -march=native -fopenmp -I"$include" \
  "$here/inside.cpp" -l:libembree4.so.4 -o "$out/inside"
"$out/inside" "$site/mesh.bin" "$out/static.txt" "$out/moving.txt" <"$out/poses.txt" >"$out/verify.csv"
"$p" -I "$web/levelreport.py" "$site" "$out" "$out/final-indoor.json" --summary "$out/summary.json"
"$p" -I "$here/figures_check.py" "$site" "$graph" "$out/final-figures.json"
