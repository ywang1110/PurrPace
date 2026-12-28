#!/bin/bash
# render.sh wave|lick   Renders one 4-second clip (96 frames) and encodes app/<clip>.webm. Needs ffmpeg and requirements.txt.
set -euo pipefail
cd "$(dirname "$0")"; C=$1; [ "$C" = wave ] || [ "$C" = lick ] || { echo "usage: render.sh wave|lick" >&2; exit 1; }
export ACT=$C; mkdir -p "out/$C"; pids=()
for r in 0:32 32:64 64:96; do python cat.py a "out/$C" 480 14 .6 - $r 24 & pids+=($!); done
for p in "${pids[@]}"; do wait "$p"; done
python fade.py "out/$C" "out/$C-faded"
ffmpeg -v error -y -framerate 24 -i "out/$C-faded/%03d.png" -c:v libvpx-vp9 -row-mt 1 -pix_fmt yuva420p -crf 24 -b:v 0 "../app/$C.webm"
[ "$C" = wave ] && cp "out/$C-faded/000.png" ../app/rest.png || true
