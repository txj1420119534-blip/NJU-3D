#!/usr/bin/env bash
# Debian 13 amd64, Embree 4.3.3, g++, FFmpeg. Use a new cache for each edition.
set -euo pipefail
if [[ $# != 3 ]]; then echo "Usage: $0 FOLDER CACHE proof|movie" >&2; exit 2; fi
folder=$(realpath "$1")
cache=$(realpath -m "$2")
cd "$(dirname "$0")/../../.."
s=campuses/gulou/campus4
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
case "$3" in
proof)
    mkdir -- "$cache"
    mkdir "$cache/proof"
    include=/usr/include
    if [[ ! -f "$include/embree4/rtcore.h" ]]; then
        dpkg-query -W -f='${Version}' libembree4-4 | grep -Fx '4.3.3+dfsg-1'
        # Headers only. The shared library is a Blender system dependency.
        url='https://deb.debian.org/debian/pool/main/e/embree/libembree-dev_4.3.3+dfsg-1_amd64.deb'
        curl -fsSL "$url" -o "$cache/headers.deb"
        (cd "$cache"; echo '674a8b3d1a00612f46730da29f4cc146267b4917bbf0242113d0568429e78726  headers.deb' | sha256sum -c -)
        dpkg-deb -x "$cache/headers.deb" "$cache/includes"
        include="$cache/includes/usr/include"
    fi
    g++ -std=c++17 -O3 -march=native -ffast-math -Wall -fopenmp -I"$include" "$s/lens.cpp" -l:libembree4.so.4 -o "$cache/lens"
    .venv-bpy/bin/python -I "$s/../campus3/assemble3.py" "$folder" --verify-only
    .venv-bpy/bin/python -I "$s/export4.py" "$folder/campus.blend" "$cache/campus.geo"
    .venv/bin/python -I "$s/optics.py" maps "$cache/maps"
    .venv/bin/python -I "$s/optics.py" atlas "$cache/maps" "$cache/maps.bin"
    (cd "$cache"; sha256sum -- lens campus.geo maps.bin) >"$cache/render-inputs"
    (cd "$folder"; sha256sum -- *.blend poses.txt shot.json) >"$cache/inputs"
    "$cache/lens" "$cache/campus.geo" "$cache/maps.bin" "$folder/poses.txt" 576 324 0 912 24 2>"$cache/proof.log" |
        ffmpeg -v error -n -f rawvideo -pixel_format rgb24 -video_size 576x324 -i - -threads 2 -q:v 2 "$cache/proof/%03d.jpg"
    test "$(grep -c 'warnings 0' "$cache/proof.log")" = 3
    echo "Inspect $cache/proof before movie. Frames are one second apart."
    ;;
movie)
    test "$(grep -c 'warnings 0' "$cache/proof.log")" = 3
    (cd "$folder"; sha256sum -c --quiet "$cache/inputs")
    (cd "$cache"; sha256sum -c --quiet render-inputs)
    test ! -e "$folder/Gulou.mp4"
    "$cache/lens" "$cache/campus.geo" "$cache/maps.bin" "$folder/poses.txt" 1920 1080 0 912 1 2>"$cache/movie.log" |
        ffmpeg -v error -n -f rawvideo -pixel_format rgb24 -video_size 1920x1080 -framerate 24 -i - -an \
           -vf 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p' -c:v libx264 -crf 16 -preset veryfast \
           -pix_fmt yuv420p -color_primaries bt709 -colorspace bt709 -color_trc bt709 -movflags +faststart \
           -threads 2 "$cache/Gulou.mp4"
    count=$(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 "$cache/Gulou.mp4")
    test "$count" = 912
    .venv/bin/python -I "$s/screen.py" "$cache" "$cache/screen"
    cp -n "$cache/screen"/{Gulou.mp4,movie.json} "$folder/"
    ;;
*) exit 2;;
esac
