#!/usr/bin/env bash
# The travelling edit, its actors, textures and the diffuse volume stay read-only.
set -euo pipefail
umask 077
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
src=$(dirname "$here")
py=(.venv/bin/python -I -B)
bl=(.venv-bpy/bin/python -I -B)
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=${OMP_NUM_THREADS:-4}
usage(){
    cat <<'HELP'
Run from the repository root, using a prepared Xianlin film directory.
  bash campuses/xianlin/film/scope/run.sh prepare TOUR NEW [new-sequence.json]
  bash campuses/xianlin/film/scope/run.sh prepare TOUR NEW --feature SEQUENCE AFTER RAIN SUNSET
  bash campuses/xianlin/film/scope/run.sh stills TOUR CUT [--width 2048 --samples 16 --frames 51 531 871]
  bash campuses/xianlin/film/scope/run.sh control TOUR CUT [same options as stills]
  bash campuses/xianlin/film/scope/run.sh render TOUR CUT [--select 0 1 2]
  bash campuses/xianlin/film/scope/run.sh publish TOUR CUT
  bash campuses/xianlin/film/scope/run.sh album TOUR CUT NEW.html [--film CUT/publish/Scope.mp4]
  bash campuses/xianlin/film/scope/run.sh blender TOUR CUT PORTABLE
  bash campuses/xianlin/film/scope/run.sh proof TOUR CUT PORTABLE [proof.py options]
Each cut holds its own cameras, score, macro stage, output and SHA-256 manifest.
Keep both directories. Choose a fresh CUT when the edit or quality changes.
Set SCOPE_RUSHES to keep completed render segments in a separate persistent directory.
Set SCOPE_STREET=1 for the Jinda Road close-up geometry at prepare time.
Set SCOPE_BOOKS=1 for curved bindings in the library.
Set SCOPE_GARDEN=1 for close-up pines and lacquer in the lake garden.
Set SCOPE_CRANE=1 for the bronze ornament on the east pavilion.
Set SCOPE_CANOPY=1 for the foreground camphor on the south bank.
Set SCOPE_DEW=1 for rounded petals and refracting beads on the lotus.
HELP
}
if (( $# < 3 ));then usage;exit 0;fi
mode=$1
tour=$(realpath -e -- "$2")
cut=$(realpath -m -- "$3")
shift 3
original=$tour/compiler/bin
bin=$original
if [[ -x "$cut/compiler/print" ]];then bin=$cut/compiler;fi
maps=$tour/resources
cache=$tour/scene/cache
edit=$cut/edit
song=$cut/track
stage=$cut/close.xl
# Guard against a modified source edit, mismatched textures or accidental
# substitution of a signed build. This is a consistency check only.
stamp(){
    # Relative names keep the comparison valid after moving both
    # directories, without exposing the working directory in this receipt.
    (
        cd "$tour"
        sha256sum source.txt edit/{cut.json,cut.xl} compiler/bin/motion \
            resources/{spray,layers,look}.xl scene/cache/{stage.xl,stage.json,fill.xl}
    )
    (cd "$bin" && sha256sum print sweep)
    (cd "$cut" && sha256sum close.xl edit/{cut.xl,cut.json,bounds.json} track/{master.wav,music.flac} plan.json)
}
if [[ $mode != prepare ]]; then
    stamp | cmp - "$cut/inputs.sha256"
fi
case $mode in
    prepare)
        if [[ ${1:-} == --feature ]];then
            (( $# == 5 )) || { usage >&2;exit 2; }
        else
            (( $# <= 1 )) || exit 2
        fi
        test -x "$original/motion" && test -s "$cache/fill.xl" && test -s "$tour/edit/cut.xl" || {
            echo 'Finish tour.sh prepare first.' >&2
            exit 2
        }
        mkdir "$cut"
        if [[ ! -x "$bin/print" || ! -x "$bin/sweep" || ! -r "$bin/recipe.sha256" ]] ||
           ! bash "$src/compiler.sh" --signature | cmp -s - "$bin/recipe.sha256";then
            # An existing travel build is immutable. Compile beside this
            # new edit. Use its original renderer for the control pictures.
            bin=$cut/compiler
            if [[ -f "$original/headers.deb" && -z ${EMBREE_HEADERS_DEB:-} ]];then
                export EMBREE_HEADERS_DEB="$original/headers.deb"
            fi
            bash "$src/compiler.sh" "$bin"
        fi
        if [[ ${1:-} == --feature ]];then
            # Trim after evaluating the full camera paths. Keep the separate
            # 90-second cues and score as a unit, including the audio receipt.
            "${py[@]}" "$here/feature.py" prepare "$song" "${@:2}" --tour "$tour"
            mv -T -- "$song/edit" "$edit"
            cp -- "$song/cut.json" "$cut/plan.json"
        else
            cp -- "${1:-$here/sequence.json}" "$cut/plan.json"
            "${py[@]}" "$here/program.py" "$tour/edit" "$cache" "$edit" --plan "$cut/plan.json" --strip 0 0.5 1
        fi
        close_options=()
        case ${SCOPE_STREET:-0} in
            1) close_options+=(--street);;
            0) ;;
            *) echo 'Use 0 or 1 for SCOPE_STREET.' >&2; exit 2;;
        esac
        case ${SCOPE_BOOKS:-0} in
            1) close_options+=(--books);;
            0) ;;
            *) echo 'Use 0 or 1 for SCOPE_BOOKS.' >&2; exit 2;;
        esac
        case ${SCOPE_GARDEN:-0} in
            1) close_options+=(--garden);;
            0) ;;
            *) echo 'Use 0 or 1 for SCOPE_GARDEN.' >&2; exit 2;;
        esac
        case ${SCOPE_CRANE:-0} in
            1) close_options+=(--crane);;
            0) ;;
            *) echo 'Use 0 or 1 for SCOPE_CRANE.' >&2; exit 2;;
        esac
        case ${SCOPE_CANOPY:-0} in
            1) close_options+=(--canopy);;
            0) ;;
            *) echo 'Use 0 or 1 for SCOPE_CANOPY.' >&2; exit 2;;
        esac
        case ${SCOPE_DEW:-0} in
            1) close_options+=(--dew);;
            0) ;;
            *) echo 'Use 0 or 1 for SCOPE_DEW.' >&2; exit 2;;
        esac
        "${py[@]}" "$here/macro.py" "$cache" "$stage" "${close_options[@]}"
        "$bin/sweep" "$stage" "$maps/layers.xl" "$edit/cut.xl" > "$edit/rays.csv"
        "${py[@]}" "$src/check.py" "$edit/cut.json" "$edit/rays.csv" --strict --output "$edit/bounds.json"
        if [[ ${1:-} != --feature ]];then
            mkdir "$song"
            "${py[@]}" "$here/music.py" "$edit/cut.json" "$song/source.wav"
            "${py[@]}" "$src/normalize.py" "$song/source.wav" "$song/master.wav"
            ffmpeg -v error -nostdin -n -i "$song/master.wav" -c:a flac -compression_level 8 -threads 1 "$song/music.flac"
        fi
        stamp > "$cut/inputs.sha256"
        ;;
    stills|control)
        look=scope
        engine=$bin/print
        if [[ $mode == control ]];then look=travel;engine=$original/motion;fi
        "${py[@]}" "$here/stills.py" "$tour" "$edit" "$cut/$mode" --mode "$look" --engine "$engine" --geometry "$stage" "$@"
        ;;
    render)
        # Keep only compressed segments, logs and receipts on a persistent
        # volume. encode.py compares the plan before reusing any segment.
        rushes=${SCOPE_RUSHES:-$cut/picture}
        samples=()
        if cmp -s -- "$cut/plan.json" "$here/sequence.json";then
            samples=(--double Stroke Steel Canal)
        fi
        # The renderer can run for days. Pass it the process so that an
        # edit of this launcher cannot change what Bash reads on return.
        exec "${py[@]}" "$src/encode.py" "$stage" "$maps/layers.xl" "$maps/look.xl" "$cache/fill.xl" \
            "$edit/cut.xl" "$edit/cut.json" "$rushes" --engine "$bin/print" --plume "$maps/spray.xl" \
            --width 2048 --height 858 --threads "$OMP_NUM_THREADS" --chunk 129 --overlap 8 \
            --deep --spp 4 --crf 14 "${samples[@]}" --sound "$song/master.wav" --dest "$cut/Scope.mp4" "$@"
        ;;
    publish)
        (( $# == 0 )) || exit 2
        "${py[@]}" "$here/transfer.py" "$edit/cut.json" "$cut/Scope.mp4" "$cut/publish"
        "${py[@]}" "$src/screen.py" "$cut/publish/Scope.mp4" "$edit/cut.json" "$cut/screen"
        ;;
    album)
        (( $# >= 1 )) || exit 2
        "${py[@]}" "$here/album.py" "$edit/cut.json" "$cut/control" "$cut/stills" "$@"
        ;;
    blender)
        (( $# == 1 )) || exit 2
        "${bl[@]}" "$here/plates.py" -- "$1" "$edit/cut.json" --music "$song/music.flac" --macro
        ;;
    proof)
        (( $# >= 1 )) || exit 2
        "${bl[@]}" "$here/proof.py" -- "$@" --expected "$edit/cut.json"
        ;;
    *) usage >&2;exit 2;;
esac
