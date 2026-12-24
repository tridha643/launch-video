#!/bin/bash
# encode.sh frames_dir master.wav out.mp4 -> H.264 file sized for an X upload
set -e; N=$(ls "$1"/*.png | wc -l)
ffmpeg -v error -y -framerate 30 -i "$1/%05d.png" -i "$2" -vf "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p" -c:v libx264 -preset slow -crf 14 -maxrate 24M -bufsize 48M -profile:v high -level 4.2 -g 60 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -c:a aac -b:a 320k -ar 48000 -movflags +faststart -frames:v "$N" "$3"
"$(dirname "$0")/.venv/bin/python" "$(dirname "$0")/check.py" "$3"
