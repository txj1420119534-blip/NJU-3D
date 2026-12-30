#!/usr/bin/env bash
# Optional still renderer. Use the CPU library shipped with the project's
# bpy wheel. No system changes. Keep headers and binaries in the build tree.
set -euo pipefail
umask 077
if [[ $# != 2 ]];then
    echo 'Usage: bash campuses/xianlin/film/scope/silver.sh TOUR NEW-BUILD' >&2
    exit 2
fi
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
tour=$(realpath -e -- "$1")
lib=$(realpath -e -- "${OIDN_LIB:-.venv-bpy/lib/python3.11/site-packages/bpy/lib}")
test -f "$lib/libOpenImageDenoise.so.2"
include=/usr/include
if [[ ! -f "$include/embree4/rtcore.h" ]]; then
    include="$tour/compiler/bin/includes/usr/include"
fi
test -s "$include/embree4/rtcore.h"
# Resolve the caller's header path before entering the build directory.
headers=
if [[ -n ${OIDN_HEADERS:-} ]]; then
    headers=$(realpath -e -- "$OIDN_HEADERS")
    test -s "$headers/oidn.h" && test -s "$headers/config.h.in" || {
        echo "Expected oidn.h and config.h.in under $headers" >&2
        exit 1
    }
fi
mkdir -- "$2"
out=$(realpath -e -- "$2")
(
    cd "$out"
    for f in oidn.h config.h.in;do
        if [[ -n $headers ]];then
            cp -- "$headers/$f" "$f"
        else
            curl -fsSL --retry 2 --max-time 60 -o "$f" \
                "https://raw.githubusercontent.com/RenderKit/oidn/v2.3.3/include/OpenImageDenoise/$f"
        fi
    done
    sha256sum -c - <<'SUM'
eb6c4cf4ec3a0b4e186663b2f38977a3b82856fa1559679adb24211296d7d18b  oidn.h
2b8522a66a53400e98d5b4d8781a9e7fb9916b6b2ac0ff3afcabdfaa4431de22  config.h.in
SUM
    # Expand the public C header for CPU, shared library, default C ABI.
    sed -E -e 's/@OIDN_VERSION_MAJOR@/2/g;s/@OIDN_VERSION_(MINOR|PATCH)@/3/g' \
        -e 's/@OIDN_VERSION_NUMBER@/20303/g;s/@OIDN_VERSION_NOTE@//g' \
        -e 's/#cmakedefine (OIDN_DEVICE_CPU|OIDN_FILTER_RT)$/#define \1 1/' \
        -e '/#cmakedefine/d;s/@OIDN_API_NAMESPACE@//g' config.h.in > config.h
)
g++ -std=c++17 -O3 -march=native -ffast-math -Wall -Wextra -Wno-unused-parameter -fopenmp \
    -DXL_STILL_OIDN -I"$include" -I"$out" "$here/print.cpp" -l:libembree4.so.4 \
    -L"$lib" "-Wl,-rpath,$lib" -l:libOpenImageDenoise.so.2 -o "$out/silver"
