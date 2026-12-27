#!/usr/bin/env bash
# Debian 13 amd64, Embree 4.3.3, g++, FFmpeg. Use a new cache for each edition.
set -euo pipefail
if [[ $# != 3 ]]; then echo "Usage: $0 FOLDER CACHE proof|movie" >&2; exit 2; fi
folder=$(realpath "$1")
cache=$(realpath -m "$2")
cd "$(dirname "$0")/../../.."
s=campuses/gulou/campus3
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
    g++ -std=c++17 -O3 -march=native -ffast-math -Wall -fopenmp -I"$include" "$s/motion.cpp" -l:libembree4.so.4 -o "$cache/motion"
    .venv-bpy/bin/python -I "$s/assemble3.py" "$folder" --verify-only --geometry "$cache/campus.geo"
    (cd "$folder"; sha256sum -- *.blend poses.txt shot.json) >"$cache/inputs"
    "$cache/motion" "$cache/campus.geo" "$folder/poses.txt" 480 270 0 912 24 2>"$cache/proof.log" |
        ffmpeg -v error -n -f rawvideo -pixel_format rgb24 -video_size 480x270 -i - -threads 2 -q:v 2 "$cache/proof/%03d.jpg"
    grep 'warnings 0' "$cache/proof.log"
    echo "Inspect $cache/proof before movie. Frames are one second apart."
    ;;
movie)
    grep 'warnings 0' "$cache/proof.log"
    (cd "$folder"; sha256sum -c --quiet "$cache/inputs")
    test ! -e "$folder/Gulou.mp4"
    "$cache/motion" "$cache/campus.geo" "$folder/poses.txt" 1280 720 0 912 1 2>"$cache/movie.log" |
        ffmpeg -v error -n -f rawvideo -pixel_format rgb24 -video_size 1280x720 -framerate 24 -i - -an \
           -vf 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p' -c:v libx264 -crf 16 -preset veryfast \
           -pix_fmt yuv420p -color_primaries bt709 -colorspace bt709 -color_trc bt709 -movflags +faststart \
           -threads 2 "$cache/encoded.mp4"
    count=$(ffprobe -v error -count_frames -select_streams v:0 -show_entries stream=nb_read_frames -of csv=p=0 "$cache/encoded.mp4")
    test "$count" = 912
    cp -n "$cache/encoded.mp4" "$folder/Gulou.mp4"
    ;;
*) exit 2;;
esac
