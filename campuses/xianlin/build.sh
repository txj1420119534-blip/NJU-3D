#!/usr/bin/env bash
# Independent Xianlin assembly. Run from the repository root in a fresh work folder.
set -euo pipefail
cd "$(dirname "$0")/../.."
export OPENBLAS_NUM_THREADS=1 BLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=1
x=campuses/xianlin
s=$x/campus
py=(.venv/bin/python -I -B)
bl=(.venv-bpy/bin/python -I -B)
for exe in .venv/bin/python .venv-bpy/bin/python; do
    if [[ ! -x $exe ]]; then echo "Missing $exe. See tools/cloud_setup.sh." >&2; exit 2; fi
done

usage(){
    cat <<'HELP'
Usage: bash campuses/xianlin/build.sh WORKDIR [OPTIONS]
  --maps DIR       Reuse the SHA-checked CC0 texture cache at DIR
  --fetch          Download missing cache files from documented sources
  --private DIR    Derive lettering from authorised local private materials
  --joinery        Use the detailed lake room lattice and tiled eaves
  --through STEP   Finish after inputs, buildings, landscape, campus or render
  --resume         Reuse finished stages of the identical revision and options
The default build leaves externally supplied inscription art blank.
HELP
}
if [[ $# == 0 || $1 == --help ]]; then usage; exit 0; fi
out=$(realpath -m -- "$1")
shift
maps=$out/maps
owner=
fetch=()
stop=campus
resume=0
joinery=0
while [[ $# -gt 0 ]]; do
    case $1 in
        --maps) maps=$(realpath -m -- "$2"); shift 2 ;;
        --fetch) fetch=(--fetch); shift ;;
        --private) owner=$(realpath -e -- "$2"); shift 2 ;;
        --through) stop=$2; shift 2 ;;
        --joinery) joinery=1; shift ;;
        --resume) resume=1; shift ;;
        *) usage >&2; exit 2 ;;
    esac
done
case $stop in inputs|buildings|landscape|campus|render) ;; *) usage >&2; exit 2 ;; esac
if (( resume )); then
    [[ -f $out/version.txt ]] || { echo "Missing build inventory" >&2; exit 2; }
else
    mkdir -p "$(dirname "$out")"
    mkdir "$out"
fi
if [[ -n $owner ]]; then
    umask 077
    plaque=(jingwen/l4_r_{09,10,11}_0{6,7}.jpg)
    if [[ -e $owner/jingwen/relief.json ]]; then
        for photo in "${plaque[@]}"; do
            if [[ -e $owner/$photo ]]; then
                echo 'Keep the Jingwen contours separate from the original tiles' >&2
                exit 2
            fi
        done
        plaque=(jingwen/relief.json)
    fi
    for name in inscriptions.json scroll.json credits.txt notice.json six.json garden.json \
        shaw/outlines.json shaw/credits.txt metro/flank.json "${plaque[@]}"; do
        if [[ ! -s $owner/$name ]];then
            echo "Missing authorised input: $name" >&2
            exit 2
        fi
    done
fi
version(){
    echo 'XL01 / 1.0'
    echo "joinery $joinery"
    printf 'root %s\nmaps %s\nprivate %s\n' "$out" "$maps" "$owner"
    find "$x" -path "$x/film" -prune -o -type f \( -name '*.py' -o -name '*.json' -o -name '*.csv' -o -name '*.npz' -o -name '*.sh' \) \
        -print0 | LC_ALL=C sort -z | xargs -0 sha256sum
    if [[ -n $owner ]]; then
        (cd "$owner"; find . -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum)
    fi
}
if (( resume )); then
    version | cmp - "$out/version.txt" || { echo "Build inputs changed. Use a new work directory." >&2; exit 2; }
else
    version > "$out/version.txt"
fi
printf 'Build root %s\n' "$out"
stage(){
    local name=$1
    shift
    if [[ -f $out/$name.ok ]]; then
        printf 'Reuse %s\n' "$name"
    else
        if [[ -d $out/$name ]]; then
            # Preserve interrupted work. Never reuse a partially written blend.
            mv -T -- "$out/$name" "$out/$name.interrupted-$(date -u +%Y%m%dT%H%M%SZ)-$$"
        fi
        mkdir "$out/$name"
        printf '%s build %s\n' "$(date -u +%FT%TZ)" "$name"
        # Do not put the build function on the left of a pipeline. Bash
        # would suppress errexit in its body. Logs survive a disconnect.
        # A failed stage must not create an .ok stamp. The command lives
        # in its own shell, with errexit inherited by the stage function.
        (
            set -eE
            trap 'echo "Error in $name. Inspect $out/$name/output.log" >&3' ERR
            "$@"
        ) 3>&2 > "$out/$name/output.log" 2>&1
        tail -n 4 "$out/$name/output.log"
        date -u +%FT%TZ > "$out/$name.ok"
    fi
    if [[ $stop == "$name" ]]; then exit 0; fi
}

a=$out/inputs
b=$out/buildings
d=$out/landscape
p=$out/campus
v=$a/map/vectors.json
districts=(landmarks humanities science approaches upland)
signs=-
inks=()
poster=()
rail=(--film)
jw=(--survey)
garden=()
faculty=()
if [[ -n $owner ]]; then
    if [[ -s $owner/faculty.json ]]; then faculty=(--faculty "$owner/faculty.json"); fi
    signs=$owner/inscriptions.json
    inks=(--ink "$owner/scroll.json")
    poster=(--notice "$owner/notice.json")
    rail+=(--marks "$owner/metro")
    jw+=(--plaque "$owner/jingwen")
    garden=(--contours "$owner/garden.json")
fi
if (( joinery )); then garden+=(--joinery); fi
inputs(){
    # Survey is frozen. No live geocoder or map service is needed.
    "${py[@]}" "$x/survey/build.py" "$a/map"
    "${py[@]}" "$x/du_xia_01/block.py" "$a/library-frame.json"
    "${py[@]}" "$x/library/plan.py" "$a/library-frame.json" "$a/library-plan.json" --visitors
    "${py[@]}" "$s/cache.py" "$maps" "${fetch[@]}"
}
buildings(){
    mkdir "$b"/{landmarks,science,approaches,upland}
    "${bl[@]}" "$x/library/build.py" "$a/library-plan.json" "$b/library" "${inks[@]}"
    "${py[@]}" "$x/library/case_fit.py" "$b/library/library.json" > "$b/library/cases.json"
    "${bl[@]}" "$x/library/sweep.py" "$b/library" "$b/library/sweep.json"
    "${py[@]}" "$x/landmarks/prepare.py" "$v" "$b/plates.json" "$b/landmarks/landmarks.json"
    "${bl[@]}" "$x/landmarks/build.py" "$b/plates.json" "$b/landmarks/landmarks.blend" --film --gym-survey --classroom --conference --dorm-survey
    "${bl[@]}" "$x/landmarks/check.py" "$b/landmarks/landmarks.blend" "$b/landmarks/landmarks.json" "$b/landmarks/audit.json"
    "${py[@]}" "$x/landmarks/windows.py" "$b/landmarks/landmarks.blend" "$b/landmarks/windows.json"
    "${py[@]}" "$x/humanities/project.py" "$v" "$b/humanities-plates.json" "$b/humanities-index.json"
    "${bl[@]}" "$x/humanities/build.py" "$b/humanities-plates.json" "$b/humanities"
    if [[ -n $owner ]]; then
        "${bl[@]}" "$x/inscription/stamp.py" "$owner/six.json" "$b/six" "$b/humanities/humanities.blend" "$b/landmarks/landmarks.blend"
        "${bl[@]}" "$x/inscription/shaw.py" apply "$owner/shaw" "$b/six/landmarks.blend" "$b/shaw"
        "${bl[@]}" "$x/landmarks/check.py" "$b/shaw/landmarks.blend" "$b/shaw/landmarks.json" "$b/shaw/validation.json"
    fi
    for part in science upland approaches;do
        "${py[@]}" "$x/$part/selection.py" "$v" "$b/$part/groups.json" "$b/$part/$part.json"
    done
    "${bl[@]}" "$x/science/build.py" "$b/science/groups.json" "$b/science/science.blend" "${faculty[@]}"
    "${bl[@]}" "$x/upland/build.py" "$b/upland/groups.json" "$b/upland/upland.blend"
    parts=()
    for part in "${districts[@]}"; do parts+=("$b/$part/$part.json");done
    "${py[@]}" "$s/index.py" "$v" "$b/groups.json" "${parts[@]}"
}
ground=("$v" "$b/library/library.json" "$b/groups.json" "$d/grid")
landscape(){
    "${py[@]}" "$s/ground.py" "${ground[@]}"
    "${py[@]}" "$s/cartography.py" "${ground[@]}"
    "${py[@]}" "$x/east/check.py" "$d/east" --vectors "$v"
    "${py[@]}" "$x/east/museum/measure.py" "$d/conference"
    "${py[@]}" "$x/teaching/fit.py" "$b/plates.json" "$d/lens.json"
    "${py[@]}" "$s/register.py" "$d/grid" "$d/lens.json" "$d/conference/cameras.json" "$d/registered.json" "$d/lecture.json"
    "${py[@]}" "$x/registration/entry_vr.py" "$d/south"
    mkdir "$d/approaches"
    "${py[@]}" "$x/approaches/stage.py" "$v" "$b/approaches/approaches.json" "$b/approaches/groups.json" "$d/grid" "$d/approaches/stage.json"
    "${bl[@]}" "$x/approaches/build.py" "$d/approaches/stage.json" "$d/approaches/approaches.blend"
    "${bl[@]}" "$x/approaches/check.py" "$d/approaches/approaches.blend" "$d/approaches/stage.json" "$d/approaches/audit"
    "${py[@]}" "$x/sport/build.py" "${ground[@]}" "$d/sport"
    "${py[@]}" "$x/skyline/build.py" "${ground[@]}" "$d/skyline"
    "${py[@]}" "$x/transit/build.py" "$d/transit"
    "${py[@]}" "$x/transit/moving.py" "$d/approaches/stage.json" "$d/rail" "${rail[@]}"
    "${py[@]}" "$s/land.py" "${ground[@]}" "$d/surface"
    for component in gates civic;do
        "${py[@]}" "$s/$component.py" "${ground[@]}" "$signs" "$d/$component"
    done
    "${py[@]}" "$s/axis.py" "${ground[@]}" "$signs" "$d/axis" "${poster[@]}"
    "${py[@]}" "$s/summit.py" "${ground[@]}" "$d/summit"
    "${py[@]}" "$s/jingwen.py" "${ground[@]}" "$d/jingwen" "${jw[@]}"
    "${py[@]}" "$s/crossings.py" "${ground[@]}" "$d/crossings" --classroom
    "${py[@]}" "$s/street.py" "${ground[@]}" "$d/surface" "$d/street"
    "${py[@]}" "$s/botany.py" "$d/nursery"
    "${py[@]}" "$s/groves.py" "${ground[@]}" "$d/surface" "$d/groves"
    "${py[@]}" "$s/shore.py" "${ground[@]}" "$d/surface" "$d/shore"
    "${py[@]}" "$x/garden/build.py" "${ground[@]}" "$d/surface" "$d/garden/ready" "${garden[@]}"
    "${py[@]}" "$x/residence/build.py" "${ground[@]}" "$d/surface" "$d/residence"
    "${py[@]}" "$x/avenue/build.py" "${ground[@]}" "$d/surface" "$d/groves" "$d/street" "$d/nursery" "$d/avenue"
    "${py[@]}" "$x/avenue/clear.py" "$d/shore" "$d/avenue" "$d/nursery" "$d/bank"
    "${py[@]}" "$x/avenue/clear.py" "$d/avenue/models" "$d/avenue" "$d/nursery" "$d/sidewalk"
    "${py[@]}" "$x/avenue/foliage.py" "$d/nursery" "$d/avenue" "$d/grid" "$d/trees" \
        --layers "$d/groves" "$d/garden/ready" "$d/residence/ready" "$d/axis" \
        --views "$s/views.json" "$d/garden/cameras.json" "$d/residence/cameras.json" \
            "$d/east/cameras.json" "$d/registered.json" "$d/avenue/cameras.json" "$d/south/view.json" "$b/library/library.json"
    "${py[@]}" "$x/people/lanes.py" "${ground[@]}" "$d/avenue/pedestrians.json" "$d/lanes.json"
    "${py[@]}" "$x/people/blocking.py" "$d/lanes.json" "$d/walk" --traffic "$d/avenue/cars.npz"
}
campus(){
    linked=(--library "$b/library/library.blend")
    for part in "${districts[@]}";do
        lib="$b/$part";index="$lib/$part.json"
        if [[ $part == approaches ]];then lib="$d/approaches";fi
        if [[ $part == landmarks && -n $owner ]];then lib="$b/shaw";index="$lib/$part.json";fi
        if [[ $part == humanities && -n $owner ]];then lib="$b/six";index="$lib/$part.json";fi
        linked+=(--district "$lib/$part.blend" "$index")
    done
    components=("$d"/{gates,civic,trees/3,surface,summit,jingwen,crossings,sport,skyline,transit,street,nursery,trees/0,bank,trees/1,rail/models,trees/2,sidewalk,walk/models})
    clips=(--actions "$d/rail/rail.npz" --actions "$d/avenue/cars.npz" --actions "$d/walk/people.npz")
    views=(--views "$s/views.json" --views "$d/garden/cameras.json" --views "$d/residence/cameras.json"
           --views "$d/east/cameras.json" --views "$d/registered.json" --views "$d/avenue/cameras.json" --views "$d/south/view.json")
    "${bl[@]}" "$s/studio.py" "$p/Xianlin.blend" "$d/grid" "$maps" "${components[@]}" "${linked[@]}" \
        "${clips[@]}" "${views[@]}" --show --garden --camera Inscription
    audit=()
    if [[ -n $owner ]]; then audit+=(--glyphs "$signs" --save-triangles "$p/gilding.npz");fi
    "${bl[@]}" "$s/review.py" "$p/Xianlin.blend" "$p/audit.json" "${clips[@]}" "${audit[@]}" \
        --views Inscription SouthVR RailAbove RailPlatform du_studyline du_seminar JingwenAtrium Life_Hub LakeBlue Teach_lecture WestStep JinDaWalk
}
render(){
    "${bl[@]}" "$s/render.py" "$p/Xianlin.blend" "$out/render/day" \
        RailAbove Inscription Axis du_studyline LakeBlue -w 720 -s 4 --frame 266
    "${bl[@]}" "$s/render.py" "$p/Xianlin.blend" "$out/render/show" \
        LakeBlue --fountain --mood blue -w 720 -s 4 --frame 159
}
stage inputs inputs
stage buildings buildings
stage landscape landscape
stage campus campus
stage render render
