#!/bin/bash
# render.sh CLIP   Renders one clip (see the list below) and encodes app/CLIP.webm. Needs ffmpeg and requirements.txt.
set -euo pipefail
cd "$(dirname "$0")"; C=${1:-}
case "$C" in
  wave|lick) N=96 FPS=24 ;;
  drink) N=97 FPS=24; [ -d out/wag ] || { echo 'run render.sh wag first, drink ends with it' >&2; exit 1; } ;;
  enjoy) N=72 FPS=24 ;;
  bat) N=60 FPS=24 ;;
  wag) N=48 FPS=24 ;;
  idle|sleep) N=48 FPS=12 ;;
  read) N=72 FPS=12 ;;
  take) N=30 FPS=24 ;; # put.webm is the same clip backwards
  doze) N=36 FPS=24 ;; # wake.webm is the same clip backwards
  *) echo "usage: render.sh wave|lick|drink|enjoy|bat|wag|idle|sleep|doze|take|read" >&2; exit 1 ;;
esac
encode() { ffmpeg -v error -y -framerate "$FPS" -i "$1/%03d.png" "${@:3}" -c:v libvpx-vp9 -row-mt 1 -pix_fmt yuva420p -crf 24 -b:v 0 "../app/$2.webm"; }
export ACT=$C; mkdir -p "out/$C"; pids=()
for k in 0 1 2; do python cat.py a "out/$C" 480 14 .6 - $((N*k/3)):$((N*(k+1)/3)) "$FPS" & pids+=($!); done
for p in "${pids[@]}"; do wait "$p"; done
F="out/$C"; if [ "$C" = drink ]; then F=out/drink-held; python drink_hold.py out/drink out/wag "$F"; fi
python fade.py "$F" "out/$C-faded"
encode "out/$C-faded" "$C"
if [ "$C" = wave ]; then cp "out/$C-faded/000.png" ../app/rest.png; fi
if [ "$C" = doze ]; then encode "out/$C-faded" wake -vf reverse; fi
if [ "$C" = take ]; then encode "out/$C-faded" put -vf reverse; fi
