#!/usr/bin/env bash
# No system install. The only downloaded asset is an optional, pinned header package.
set -euo pipefail
src=$(dirname "$(realpath "$0")")
mkdir -p "$1"
cache=$(realpath "$1")
test ! -e "$cache/pukou-film"
include=/usr/include
if [ ! -f "$include/embree4/rtcore.h" ]; then
    version=$(dpkg-query -W -f='${Version}' libembree4-4)
    test "$version" = '4.3.3+dfsg-1'
    target="$cache/embree-dev.deb"
    if [ ! -e "$target" ]; then
        curl -fsSL --max-time 60 'https://deb.debian.org/debian/pool/main/e/embree/libembree-dev_4.3.3+dfsg-1_amd64.deb' -o "$target"
    fi
    printf '%s  %s\n' '674a8b3d1a00612f46730da29f4cc146267b4917bbf0242113d0568429e78726' "$target" | sha256sum -c -
    include="$cache/headers/usr/include"
    if [ ! -f "$include/embree4/rtcore.h" ]; then
        dpkg-deb -x "$target" "$cache/headers"
    fi
fi
if [ "${2:-}" = "--headers" ]; then exit 0; fi
g++ -std=c++17 -O3 -march=native -Wall -Wextra -fopenmp -I"$include" "$src/film.cpp" -l:libembree4.so.4 -o "$cache/pukou-film"
