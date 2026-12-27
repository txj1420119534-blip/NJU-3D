#!/usr/bin/env bash
# Frame numbers in filenames are zero-based, last excluded. Preserve temporal
# context across checkpoints using the last 24 frames as a preroll.
set -euo pipefail
if [[ $# != 3 ]];then echo "usage: $0 FOLDER CACHE proof|movie" >&2;exit 2;fi
folder=$(realpath "$1")
cache=$(realpath -m "$2")
cd "$(dirname "$0")/../../.."
s=campuses/gulou/campus5
p=campuses/gulou/campus4
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1
py=.venv/bin/python
bp=.venv-bpy/bin/python
n=$(wc -l <"$folder/poses.txt")
lens(){
    "$cache/lens" "$cache/final.geo" "$cache/maps.bin" "$folder/poses.txt" "$@"
}
case "$3" in
proof)
    mkdir -- "$cache"
    mkdir "$cache/proof"
    bash "$s/compiler.sh" "$cache"
    "$bp" -I "$s/assemble5.py" "$folder"
    "$bp" -I "$s/export5.py" "$folder/campus.blend" "$cache/final.geo"
    "$py" -I "$p/optics.py" maps "$cache/maps"
    "$py" -I "$p/optics.py" atlas "$cache/maps" "$cache/maps.bin"
    (cd "$cache"; sha256sum -- lens final.geo maps.bin) >"$cache/render-inputs"
    (cd "$folder"; sha256sum -- *.blend poses.txt shot.json) >"$cache/inputs"
    lens 512 288 0 "$n" 120 2>"$cache/proof.log" |
        ffmpeg -nostdin -v error -n -f rawvideo -pixel_format rgb24 -video_size 512x288 -i - -threads 2 -q:v 2 "$cache/proof/%03d.jpg"
    test "$(grep -c 'warnings 0' "$cache/proof.log")" = 3
    echo "Inspect the contact frames in $cache/proof before running movie."
    ;;
movie)
    test "$(grep -c 'warnings 0' "$cache/proof.log")" = 3
    (cd "$folder"; sha256sum -c --quiet "$cache/inputs")
    (cd "$cache"; sha256sum -c --quiet render-inputs)
    test ! -e "$cache/video.mp4"
    list=$(mktemp "$cache/cuts-XXXXXX")
    for ((i=0;i<n;i+=900));do
        stop=$((i+900))
        if ((stop>n));then stop=$n;fi
        pre=24
        if ((i==0));then pre=0;fi
        name=$(printf "part-%05d-%05d" "$i" "$stop")
        if [[ ! -f "$cache/$name.mp4" ]];then
            temp=$(mktemp -d "$cache/render-XXXXXX")
            lens 1920 1080 "$((i-pre))" "$stop" 1 2x 2>"$temp/motion.log" |
                ffmpeg -nostdin -v error -n -f rawvideo -pixel_format rgb24 -video_size 1920x1080 -framerate 24 -i - -an \
                -vf "trim=start_frame=$pre,setpts=PTS-STARTPTS,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" \
                -fps_mode cfr -r 24 -video_track_timescale 12288 -c:v libx264 -crf 16 -preset veryfast -pix_fmt yuv420p -color_primaries bt709 -colorspace bt709 -color_trc bt709 \
                -threads 2 "$temp/video.mp4"
            mv -n "$temp/motion.log" "$cache/$name.log"
            mv -n "$temp/video.mp4" "$cache/$name.mp4"
        fi
        # Older FFmpeg trim output can leave the final MP4 sample at zero
        # duration. Its edit list then hides the last B-frame on playback.
        # Recover the original H.264 packets in a new file without encoding.
        src="$cache/$name.mp4"
        info=$(ffprobe -v error -select_streams v:0 -show_entries stream=avg_frame_rate,time_base -of csv=p=0 "$src")
        if [[ "$info" != "24/1,1/12288" ]];then
            test "${info##*,}" = 1/12288
            name="timed-$name"
            if [[ ! -e "$cache/$name.mp4" ]];then
                stage=$(mktemp -d "$cache/timing-XXXXXX")
                ffmpeg -v error -nostdin -xerror -n -ignore_editlist 1 -i "$src" -c:v copy \
                    -bsf:v 'setts=duration=512:pts=PTS:dts=DTS' -video_track_timescale 12288 "$stage/out.mp4"
                mv -n "$stage/out.mp4" "$cache/$name.mp4"
            fi
            # Verify the encoded pictures, including presentation order.
            for path in "$src" "$cache/$name.mp4";do
                ffprobe -v error -ignore_editlist 1 -show_packets -show_data_hash sha256 \
                    -show_entries packet=pts,dts,data_hash -of csv=p=0 "$path" | sha256sum
            done > "$cache/$name.check"
            test "$(sort -u "$cache/$name.check" | wc -l)" = 1
        fi
        count=$(ffprobe -v error -threads 3 -count_frames -select_streams v:0 -show_entries stream=nb_read_frames,avg_frame_rate -of csv=p=0 "$cache/$name.mp4")
        if [[ "$count" != "24/1,$((stop-i))" ]];then
            echo "Unexpected rate or decoded count in $name: $count" >&2
            exit 1
        fi
        printf 'file %s.mp4\n' "$name" >>"$list"
        echo "$stop / $n"
    done
    ffmpeg -v error -n -f concat -safe 1 -i "$list" -c copy -movflags +faststart "$cache/video.mp4"
    ;;
*) exit 2;;
esac
