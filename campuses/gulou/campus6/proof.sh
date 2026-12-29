#!/usr/bin/env bash
# Stationary comparisons. Arguments are input V, assembled VI, new staging folder.
set -euo pipefail
if [[ $# != 3 ]];then echo "usage: bash proof.sh V VI STAGING" >&2;exit 2;fi
old=$(realpath "$1")
new=$(realpath "$2")
dest=$(realpath -m "$3")
cd "$(dirname "$0")/../../.."
s=campuses/gulou/campus6
p=campuses/gulou/campus4
py=.venv/bin/python
bp=.venv-bpy/bin/python
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-3} OPENBLAS_NUM_THREADS=1
mkdir -- "$dest"
if [[ -f "$old/work/includes/usr/include/embree4/rtcore.h" ]]; then
    headers="$old/work/includes/usr/include"
elif [[ -f /usr/include/embree4/rtcore.h ]]; then
    headers=/usr/include
else
    bash campuses/gulou/campus5/compiler.sh "$dest"
    headers="$dest/includes/usr/include"
fi
g++ -std=c++17 -O3 -march=native -ffast-math -Wall -fopenmp -I"$headers" "$s/sight.cpp" -l:libembree4.so.4 -o "$dest/sight"
"$py" -I "$p/optics.py" maps "$dest/maps"
"$py" -I "$p/optics.py" atlas "$dest/maps" "$dest/maps.bin"
"$py" -I "$s/sight.py" "$new" "$dest/changes.txt" axis library mengNear under lounge class dome rabe eightLeft hostel
"$py" -I "$s/sight.py" "$new" "$dest/registration.txt"
for key in V VI;do
    if [[ "$key" == V ]];then source_dir="$old";else source_dir="$new";fi
    "$bp" -I campuses/gulou/campus5/export5.py "$source_dir/campus.blend" "$dest/$key.geo"
    for spec in 'registration 584 344 1' 'changes 744 438 4';do
        read -r group width height spp <<< "$spec"
        out="$dest/$group-$key"
        mkdir "$out"
        "$dest/sight" "$dest/$key.geo" "$dest/maps.bin" "$dest/$group.txt" "$width" "$height" "$spp" "$dest/$key.field" 2>"$out/measurements.log" \
            | ffmpeg -nostdin -loglevel error -n -f rawvideo -pixel_format rgb24 -video_size "${width}x${height}" -i - -threads 1 -q:v 1 "$out/%03d.jpg"
        test "$(find "$out" -maxdepth 1 -name '*.jpg' |wc -l)" -eq "$(wc -l <"$dest/$group.txt")"
    done
done
"$py" -I "$s/pairs.py" "$dest/changes-V" "$dest/changes-VI" "$dest/fixed.jpg"
(cd "$dest";sha256sum -- sight *.geo *.txt maps.bin fixed.jpg >checksums.txt)
