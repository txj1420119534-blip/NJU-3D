#!/usr/bin/env bash
# Build a checked cut, then render interruptible frame ranges.
set -euo pipefail
cd "$(dirname "$0")/../../.."
umask 077
x=campuses/xianlin
src=$x/film
py=(.venv/bin/python -I -B)
bl=(.venv-bpy/bin/python -I -B)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=${OMP_NUM_THREADS:-4} MKL_NUM_THREADS=1

usage(){
    cat <<'HELP'
Usage from the repository root
  bash campuses/xianlin/film/tour.sh prepare FILM BUILD MAPS [--portable DIRECTORY] [--resume]
  bash campuses/xianlin/film/tour.sh render FILM [encode.py options, e.g. --width 1280 --height 720 --spp 1 --select 0]
  bash campuses/xianlin/film/tour.sh sound FILM
  bash campuses/xianlin/film/tour.sh finish FILM NEW.mp4
  bash campuses/xianlin/film/tour.sh digest FILM COMPLETED.mp4 NEW_DIRECTORY
  bash campuses/xianlin/film/tour.sh axis FILM COMPLETED.mp4 NEW_DIRECTORY
BUILD is a finished directory produced by campuses/xianlin/build.sh.
The optional portable edition replaces the source geometry while retaining
the camera stations, paths and actors from that exact BUILD.
Use a new FILM directory. Once the work folder is created, repeat render
with identical settings to verify and resume the picture. Removing the
optional --select flag completes all segments. Use sound and finish once.
HELP
}
if [[ $# -lt 2 ]];then usage;exit 0;fi
command=$1
film=$(realpath -m -- "$2")
shift 2
bin=$film/compiler/bin
tex=$film/resources
stage=$film/scene/cache
edit=$film/edit
track=$film/sound

mixdown(){
    local cut=$1 dir=$2
    mkdir "$dir"
    "${py[@]}" "$src/cues.py" "$cut" "$dir/cues.csv"
    "${py[@]}" "$src/score.py" "$dir/cues.csv" "$dir/score.wav"
    "${py[@]}" "$src/listen.py" "$cut" "$dir/score.wav" "$dir/steps.wav"
    "${py[@]}" "$src/normalize.py" "$dir/steps.wav" "$dir/master.wav"
}

compile(){
    bash "$src/compiler.sh" "$bin"
}
resources(){
    "${py[@]}" "$src/maps.py" "$maps" "$tex/layers.xl"
    "${py[@]}" "$src/plume.py" "$tex/spray.xl"
    "${bl[@]}" "$src/grade.py" "$tex/look.xl"
}
scene(){
    local verify=()
    if [[ -n $edition ]];then verify+=(--portable);fi
    "${bl[@]}" "$src/export.py" "$base" "$stage" "${verify[@]}"
    "$bin/bake" "$stage/stage.xl" "$tex/layers.xl" "$stage/fill.xl"
}
route(){
    "${py[@]}" "$src/cinema.py" "$b/buildings/library" "$d/lecture.json" "$edit/cut.json" \
        "$x/campus/views.json" "$d"/{garden,residence,east}/cameras.json \
        "$d/registered.json" "$d/avenue/cameras.json" "$d/south/view.json" \
        --cache "$stage" --actions "$d/rail/rail.npz" --actions "$d/avenue/cars.npz" \
        --actions "$d/walk/people.npz"
    "$bin/sweep" "$stage/stage.xl" "$tex/layers.xl" "$edit/cut.xl" > "$edit/planes.csv"
    "${py[@]}" "$src/check.py" "$edit/cut.json" "$edit/planes.csv" --strict --output "$edit/bounds.json"
    "${py[@]}" "$x/people/support.py" "$stage" "$tex/layers.xl" "$bin/survey" \
        "$d/walk/people.npz" "$d/lanes.json" "$edit/footing.json" --strict
    "${py[@]}" "$src/chapters.py" "$edit/cut.json" "$src/titles.json" "$edit/chapters"
}
stamp(){
    echo 'Tour 01'
    sha256sum "$b/version.txt" "$base" "$b/campus/audit.json" \
        "$d/lecture.json" "$d"/{rail/rail,avenue/cars,walk/people}.npz \
        "$d"/{garden,residence,east,avenue}/cameras.json "$d/registered.json" "$d/south/view.json" \
        "$b"/buildings/{library/library,library/service}.json "$x/campus/views.json" \
        "$x"/{people/support,campus/actions,campus/hydraulics,campus/alignment}.py \
        "$src"/scope/*.{cpp,hpp} \
        "$src"/{*.cpp,*.hpp,compiler.sh,cinema.py,director.py,reel.py,export.py,titles.json,chapters.py,check.py,maps.py,grade.py,plume.py}
    find "$b/buildings" "$d/approaches" -name '*.blend' -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum
    if [[ -n $edition ]];then
        sha256sum "$edition/libraries.json" "$edition"/Libraries/*.blend "$x/campus/edition.py"
    fi
    printf '%s\n' "$maps"
}
part(){
    local sub=$1 task=$2
    if [[ -f $film/$sub.ok ]];then
        echo "Reuse $sub"
        return
    fi
    if [[ -e $film/$sub ]];then
        mv -T "$film/$sub" "$film/$sub.stopped-$(date -u +%Y%m%dT%H%M%SZ)-$$"
    fi
    date -u "+%FT%TZ $sub"
    mkdir "$film/$sub"
    (set -eE
     trap 'echo "Inspect $film/$sub/output.log" >&3' ERR
     "$task"
    ) 3>&2 > "$film/$sub/output.log" 2>&1
    tail -4 "$film/$sub/output.log"
    date -u +%FT%TZ > "$film/$sub.ok"
}

if [[ $command == prepare ]];then
    if [[ $# -lt 2 ]];then usage;exit 2;fi
    b=$(realpath -e -- "$1")
    d=$b/landscape
    maps=$(realpath -e -- "$2")
    base=$b/campus/Xianlin.blend
    shift 2
    edition=
    if [[ ${1:-} == --portable ]];then
        if [[ $# -lt 2 ]];then usage;exit 2;fi
        edition=$(realpath -e -- "$2")
        base=$edition/Xianlin.blend
        shift 2
    fi
    if [[ $# != 0 && ( $# != 1 || ${1:-} != --resume ) ]];then usage;exit 2;fi
    [[ -s $b/campus.ok && -s $base ]] || { echo "Finish the campus build first" >&2;exit 2; }
    if [[ ${1:-} == --resume ]];then
        stamp | cmp - "$film/source.txt"
    else
        mkdir -p "$(dirname "$film")"
        mkdir "$film"
        stamp > "$film/source.txt"
    fi
    part compiler compile
    part resources resources
    part scene scene
    part edit route
    exit 0
fi
if [[ ! -s $film/edit.ok ]];then echo 'Prepare and verify the movie first.' >&2;exit 2;fi
case $command in
    render)
        # The renderer can run for days. Pass it the process so that an
        # edit of this launcher cannot change what Bash reads on return.
        exec "${py[@]}" "$src/encode.py" "$stage/stage.xl" "$tex/layers.xl" "$tex/look.xl" "$stage/fill.xl" \
            "$edit/cut.xl" "$edit/cut.json" "$film/picture" --engine "$bin/motion" \
            --plume "$tex/spray.xl" --dest "$film/show.mp4" "$@"
        ;;
    sound)
        mixdown "$edit/cut.json" "$track"
        ;;
    digest|axis)
        [[ $# -eq 2 ]] || { usage; exit 2; }
        clip=$2
        name=Xianlin-104.mp4
        selection=(--crf 17)
        if [[ $command == axis ]];then
            name=Xianlin-Axis.mp4
            selection=(--axis --crf 18)
        fi
        "${py[@]}" "$src/travel.py" "$1" "$edit/cut.json" "$clip" --width 1280 "${selection[@]}" --chapters
        mixdown "$clip/digest.json" "$clip/sound"
        "${py[@]}" "$src/chronicle.py" "$clip/digest.mp4" "$clip/digest.json" "$clip/sound/master.wav" \
            "$clip/$name" --chapters "$clip/chapters"
        "${py[@]}" "$src/screen.py" "$clip/$name" "$clip/digest.json" "$clip/playback"
        ;;
    finish)
        "${py[@]}" "$src/chronicle.py" "$film/show.mp4" "$edit/cut.json" "$track/master.wav" "$1" --chapters "$edit/chapters"
        "${py[@]}" "$src/screen.py" "$1" "$edit/cut.json" "$film/playback"
        ;;
    *) usage; exit 2;;
esac
