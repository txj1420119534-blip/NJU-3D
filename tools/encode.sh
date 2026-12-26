#!/usr/bin/env bash
# Encode a complete set of 120 Blender PNGs. Keep originals for inspection.
set -euo pipefail
cd "$(dirname "$0")/.."
run=${1:?Pass the verified run directory}
frames="$run/frames"
movie="$run/walk.mp4"
for i in {0001..0120}; do
    [[ -s "$frames/$i.png" ]] || { echo "Missing frame $i" >&2; exit 1; }
done
ffmpeg -v error -xerror -n -framerate 24 -start_number 1 -i "$frames/%04d.png" \
    -frames:v 120 -an -map_metadata -1 -c:v libx264 -pix_fmt yuv420p -crf 17 \
    -movflags +faststart "$movie"
# Count decoded frames, not just container metadata.
stats=$(ffprobe -v error -count_frames -select_streams v:0 \
    -show_entries stream=codec_name,width,height,pix_fmt,avg_frame_rate,duration,nb_read_frames \
    -of csv=p=0 "$movie")
echo "$stats"
[[ "$stats" == h264,576,324,yuv420p,24/1,5.000000,120 ]]
