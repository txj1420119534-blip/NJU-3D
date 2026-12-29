#!/usr/bin/env bash
# Local trusted CPU renderer, Debian 13 amd64. No system package changes.
set -euo pipefail
s=$(dirname "$0")
# A macro stage can use new motion and UV flags. Reuse the same
# reader only when its sources and compiler recipe are unchanged.
signature(){
    (
        cd "$s"
        export LC_ALL=C
        sha256sum compiler.sh *.cpp *.hpp scope/*.cpp scope/*.hpp
    ) | sha256sum | cut -d' ' -f1
}
if [[ $1 == --signature ]];then signature;exit 0;fi
recipe=$(signature)
mkdir -p "$1"
cache=$(realpath "$1")
for name in motion bake sweep survey print;do test ! -e "$cache/$name";done
include=/usr/include
if [[ ! -f "$include/embree4/rtcore.h" ]]; then
    dpkg-query -W -f='${Version}' libembree4-4 | grep -Fx '4.3.3+dfsg-1'
    # Headers only. The shared library is a Blender system dependency.
    url='https://deb.debian.org/debian/pool/main/e/embree/libembree-dev_4.3.3+dfsg-1_amd64.deb'
    if [[ -n ${EMBREE_HEADERS_DEB:-} ]];then
        cp -- "$EMBREE_HEADERS_DEB" "$cache/headers.deb"
    else
        curl --retry 2 --max-time 100 -fsSL "$url" -o "$cache/headers.deb"
    fi
    (cd "$cache"; echo '674a8b3d1a00612f46730da29f4cc146267b4917bbf0242113d0568429e78726  headers.deb' | sha256sum -c -)
    dpkg-deb -x "$cache/headers.deb" "$cache/includes"
    include="$cache/includes/usr/include"
fi
for name in motion bake sweep survey print;do
    file="$s/$name.cpp"
    if [[ $name == print ]];then file="$s/scope/print.cpp";fi
    g++ -std=c++17 -O3 -march=native -ffast-math -Wall -Wextra -Wno-unused-parameter -fopenmp -I"$include" "$file" -l:libembree4.so.4 -o "$cache/$name"
done
test "$(signature)" = "$recipe"
printf '%s\n' "$recipe" > "$cache/recipe.sha256"
