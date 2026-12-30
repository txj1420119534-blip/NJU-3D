#!/usr/bin/env bash
# Full ground-travel audit on the exact rendered assembly.
set -euo pipefail
set -C
entry="$(cd "$(dirname "$0")" && pwd)"
p="${PYTHON:-.venv/bin/python}"
model="${1:?pass a scene directory containing mesh.bin and campus.json}"
out="${2:?use a new output directory}"
include="${3:-/usr/include}"
source="${4:-$entry/pathways.json}"
test -s "$model/mesh.bin"
test -s "$model/campus.json"
test -s "$source"
test -f "$include/embree4/rtcore.h"
mkdir "$out"
cp "$source" "$out/pathways.json"
g++ -std=c++17 -Wall -Wextra -O2 -fno-math-errno -march=native -fopenmp -I"$include" \
  "$entry/clearance.cpp" -l:libembree4.so.4 -o "$out/height"
"$p" -I "$entry/network.py" prepare "$model" "$out/contacts.bin" "$out/layout.txt"
NJU_SUZHOU_SAMPLES="$out/verify.txt" "$p" -I "$entry/network.py" verify "$out/contacts.bin" \
  "$out/pathways.json" "$out/verify.json"
"$out/height" "$model/mesh.bin" "$out/layout.txt" <"$out/verify.txt" >"$out/verify.csv"
"$p" -I "$entry/proof.py" "$model" "$out" --links-only
"$p" -I "$entry/network.py" journeys "$out/contacts.bin" "$out" "$out/journeys"
"$p" -I "$entry/proof.py" "$model" "$out" --target "$out/final-guide.json" --summary "$out/summary.json"
