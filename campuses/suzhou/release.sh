#!/usr/bin/env bash
# Suzhou only. Run from the repository root using one fresh run for the set.
set -euo pipefail
export OMP_NUM_THREADS=3 OPENBLAS_NUM_THREADS=1
z=campuses/suzhou
p=.venv/bin/python
b=.venv-bpy/bin/python
mode=${1:?prepare|film|resume|blend|glb|web|walk|review|storage}
r=${2:?build/suzhou/run-<new-name>}
[[ $r =~ ^build/suzhou/run-[A-Za-z0-9_-]+$ ]] || { echo 'Use build/suzhou/run-<name>' >&2; exit 2; }
site=$r/site
q=$r/qa
guard() {
    df -h .
    if compgen -G 'build/*' > /dev/null; then du -sh build/*; fi
    bash tools/storage.sh --list
}
if [[ $mode == prepare ]]; then
    [[ ! -e $r && ! -L $r ]] || { echo 'Use a new output directory' >&2; exit 2; }
    # Preserve the repository-wide start check, including its exit status.
    if ! storage=$(guard 2>&1); then echo "$storage" >&2; exit 1; fi
    echo "$storage"
    (( $(df -Pk . | awk 'NR==2 {print $4}') >= 14*1024*1024 )) || {
        echo 'Reserve 12 GiB for this set plus 2 GiB of headroom.' >&2
        exit 1
    }
    mkdir -p build/suzhou
    mkdir "$r"
    mkdir "$r/logs" "$q"
    printf '%s\n' "$storage" > "$r/logs/storage-before.log"
    git rev-parse HEAD > "$r/revision.txt"
    git ls-files -z "$z" | xargs -0 -r sha256sum > "$r/source.sha256"
    bash "$z/film/compile.sh" "$r/ray" "${3:-/usr/include}"
    "$p" -I "$z/campus/build.py" "$site"
    sha256sum "$site"/{mesh.bin,campus.json} "$r/ray" "$z"/film/{frame.py,movie.py} > "$r/frozen.sha256"
    "$p" -I "$z/campus/check.py" "$site" --report "$q/site.json"
    "$p" -I "$z/film/probe.py" "$r/ray" "$site" "$q/probe"
    "$p" -I "$z/film/frame.py" "$r/ray" "$site" "$q/keys" \
        1 60 120 2260 5027 6329 -w 1920 -s 9 -j 4 --motion --preview-jpeg
    echo "Inspect the six key frames and $q/keys/renderer.log before film."
    exit
fi
if [[ $mode == storage ]]; then
    guard
    exit
fi
[[ -f $q/keys/run.json && ! -L $r ]]
sha256sum --check "$r/frozen.sha256"
case "$mode" in
    film|resume)
        options=()
        if [[ $mode == resume ]]; then options+=(--resume); fi
        "$p" -I -u "$z/film/movie.py" "$r/ray" "$site" "$r/film" \
            -w 1920 -s 9 -j 4 --crf 17 --preview-jpeg "${options[@]}"
        ;;
    blend)
        "$b" -I "$z/campus/blender.py" "$site" "$r/blend" --assets
        "$b" -I "$z/campus/blender.py" "$site" "$r/blend/Suzhou.blend"
        "$p" -I "$z/exchange/residences.py" "$site" "$q/residences.json" --catalog "$r/blend/catalog.json"
        "$b" -I "$z/exchange/verify.py" "$site" "$r/blend" "$q/blend" --blend
        "$b" -I "$z/exchange/verify.py" "$site" "$r/blend" "$q/blend_site" --blend --keys campus
        "$p" -I "$z/exchange/blendzip.py" "$r/blend" "$q/blend_site" "$q/blend" "$r/Suzhou-Blender.zip"
        ;;
    glb)
        "$p" -I "$z/exchange/glb.py" "$site" "$r/Suzhou-GLB.zip"
        "$b" -I "$z/exchange/verify.py" "$site" "$r/Suzhou-GLB.zip" "$q/glb"
        "$b" -I "$z/exchange/verify.py" "$site" "$r/Suzhou-GLB.zip" "$q/glb_site" --keys campus
        ;;
    web) "$p" -I "$z/web/pack.py" "$site" "$r/Suzhou.html" ;;
    walk)
        "$p" -I "$z/web/inspect.py" "$site" --report "$q/walk-full.json"
        "$p" -I "$z/survey/furniture.py" "$site" "$q/bearing.json" --strict
        "$p" -I "$z/web/people.py" "$site" "$q/figures.json"
        "$p" -I "$z/film/walktest.py" "$site" "$q/film-walk.json"
        "$p" -I "$z/web/accessible.py" "$site" "$q/access.json"
        "$p" -I "$z/web/accessible.py" "$site" "$q/access-library.json" --library
        "$p" -I "$z/web/accessible.py" "$site" "$q/access-platforms.json" --platforms
        "$p" -I "$z/web/accessible.py" "$site" "$q/access-seventeen.json" --seventeen
        "$p" -I "$z/web/walkreport.py" "$q" "$q/mobility.json"
        "$p" -I "$z/survey/seatwalk.py" "$r/ray" "$site" "$q/walk-full.json" "$q/seats"
        ;;
    review)
        "$p" -I "$z/film/review.py" "$site" "$r/film" "$q/decoded" --final "$r/film/${3:-cut_01}"
        ;;
    *) echo "Unknown release stage $mode" >&2; exit 2 ;;
esac
