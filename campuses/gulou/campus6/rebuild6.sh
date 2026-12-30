#!/usr/bin/env bash
# Build the full Gulou H assembly in a new directory, or stop after the
# survey / local building studies. Reads the previous generations in place.
set -euo pipefail
if (( $# < 3 || $# > 4 ));then
    echo "Usage: bash rebuild6.sh V4 V5 NEW [survey|blocks|campus]" >&2
    exit 2
fi
mode=${4:-campus}
case "$mode" in survey|blocks|campus) ;; *) echo "Choose survey, blocks or campus" >&2;exit 2;;esac
old=$(realpath -- "$1")
v=$(realpath -- "$2")
job=$(realpath -m -- "$3")
s=$(cd -- "$(dirname -- "$0")" && pwd)
root=$(cd "$s/../../.." && pwd)
py=$root/.venv/bin/python
bp=$root/.venv-bpy/bin/python
test -x "$py" && test -s "$old/fit.json" && test -s "$v/metric.json" || {
    echo 'Need the GIS environment, V4/fit.json and V5/metric.json' >&2;exit 2;
}
if [[ $mode != survey ]];then test -x "$bp";fi
if [[ $mode == campus ]];then
    for lib in north hall east west museum quads;do
        test -s "$v/$lib.blend" && test -s "$v/$lib-craft.json" || {
            echo "Missing $lib.blend or its fifth-draft receipt" >&2;exit 2;
        }
    done
    test -s "$v/campus.blend"
    headers=${EMBREE_INCLUDE:-/usr/include}
    if [[ ! -f $headers/embree4/rtcore.h && -f $v/work/includes/usr/include/embree4/rtcore.h ]];then
        headers=$v/work/includes/usr/include
    fi
    if [[ ! -f $headers/embree4/rtcore.h ]];then
        echo 'Point EMBREE_INCLUDE at the directory containing embree4/rtcore.h' >&2
        exit 2
    fi
fi
mkdir -- "$job"
cd "$root"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=${OMP_NUM_THREADS:-4}
site="$job/site"
cal="$job/registration.json"
blocks="$job/blocks"

# Geometry controls from the original measurements, without reference photos.
"$py" -I "$s/siting.py" "$v" "$site"
"$py" -I "$s/crest6.py" fit "$old/fit.json" "$cal"
"$py" -I "$s/neighbours.py" "$site/metric.json" "$site/apron.json"
"$py" -I "$s/skyline6.py" "$site/apron.json" "$cal" "$site/skyline.json"
"$py" -I "$s/fringe6.py" "$site/metric.json" "$site/apron.json" "$site/edge.json"
if [[ $mode == survey ]];then echo "Survey: $site";exit 0;fi

# Local collection instances, reopening checks and the stair walk.
"$bp" -I "$s/district.py" "$site/metric.json" "$blocks" --views doubleStair lib --width 640 --samples 5
"$bp" -I "$s/clearance.py" "$blocks"
"$py" -I - "$blocks" <<'PY'
import json, sys
from pathlib import Path
root = Path(sys.argv[1])
buildings = json.loads((root / 'district.json').read_bytes())['buildings']
routes = json.loads((root / 'clearance.json').read_bytes())
if len(buildings) != 120 or len({b['way'] for b in buildings}) != 120:
    raise ValueError("Expected all 120 district buildings")
if len({(r['way'], r['title']) for r in routes if r['positions'] > 0}) != 4:
    raise ValueError("Missing stair survey")
PY
"$bp" -I "$s/horizon.py" "$site/apron.json" "$job/city" \
    --skyline "$site/skyline.json" --margin "$site/edge.json"
"$bp" -I "$s/public6.py" "$job/public"
if [[ $mode == blocks ]];then echo "Buildings: $blocks";exit 0;fi

# Keep a fresh chain for every run. Re-open the six edited libraries before
# their assembly. The source V5 libraries are left untouched on disk.
g++ -std=c++17 -O3 -march=native -ffast-math -fopenmp -Wall -Wextra -I"$headers" \
    "$s/negative_check.cpp" -l:libembree4.so.4 -o "$job/negative_check"
"$bp" -I "$s/census.py" "$v" "$job/stock"
"$py" -I "$s/avenues.py" "$site" "$job/stock" "$job/public" "$job/garden"
"$bp" -I "$s/publicway.py" "$job/garden"
for lib in north hall east west museum quads;do
    "$bp" -I "$s/heritage6.py" "$job/heritage" "$lib" --previous "$v" --calibration "$cal"
done
"$bp" -I "$s/assemble6.py" "$job/D" --previous "$v" --site "$site" --district "$blocks" \
    --surround "$job/city" --heritage "$job/heritage" --garden "$job/garden"
"$bp" -I "$s/assemble6.py" "$job/D"
"$py" -I "$s/lawn6.py" "$job/D/metric.json" "$cal" "$job/court"
"$py" -I "$s/bedmarks6.py" "$job/court" "$job/D" "$job/stock" "$job/beds"
"$bp" -I "$s/court6.py" "$job/D" "$job/court" "$job/beds" "$job/F"
"$bp" -I "$s/assemble6.py" "$job/F" --export
"$py" -I "$s/stands6.py" "$job/F" "$job/stock" "$job/stands"
"$job/negative_check" "$job/F/survey.geo" "$job/stands/support.txt" "$job/stands/support.csv"
"$bp" -I "$s/streetscene6.py" "$job/F" "$job/stands" "$job/G"
"$bp" -I "$s/assemble6.py" "$job/G"
"$py" -I "$s/square6.py" "$job/G" "$job/stock" "$job/square.json"
"$bp" -I "$s/vestibule6.py" "$job/G" "$job/square.json" "$job/H"
"$bp" -I "$s/assemble6.py" "$job/H" --export
echo "Gulou VI H assembly: $job/H/campus.blend"
