#!/bin/bash
# sheet.sh name "f1,f2,..." [cols] [workers] [tile width] -> out/name.jpg. width 390 = how it looks on a phone
set -e; cd "$(dirname "$0")"; D=out/t_$1; C=${3:-2}; rm -rf "$D"
node render.mjs --list "$2" --out "$D" --workers "${4:-3}"
N=$(ls "$D" | wc -l); ffmpeg -v error -y -pattern_type glob -i "$D/*.png" -vf "scale=${5:-960}:-1:flags=lanczos,tile=${C}x$(((N+C-1)/C))" -frames:v 1 "out/$1.jpg"; rm -rf "$D"; echo "out/$1.jpg"
