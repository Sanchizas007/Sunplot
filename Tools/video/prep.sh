#!/bin/zsh
# prep.sh — turns the raw recordings in $OUT into what app_preview.py reads from $WORK/vclean:
# constant 30 fps, and no clock, signal or battery of the simulator (store videos must not show them:
# under the status bar every screen here is flat, so delogo fills the two boxes cleanly and the
# Dynamic Island stays). A recording of a screen that never moves is a single frame; those get a
# long still tail that the film trims.
source "${0:A:h}/env.sh"
DELOGO="delogo=x=140:y=64:w=166:h=68,delogo=x=850:y=64:w=268:h=68"
for n in "$@"; do
  PAD=""
  case $n in year|compare|sky) PAD=",tpad=stop_mode=clone:stop_duration=6" ;; esac
  ffmpeg -v error -y -i "$OUT/$n.mp4" -vf "fps=30${PAD},${DELOGO}" -r 30 -c:v libx264 -crf 12 -preset slow -pix_fmt yuv420p "$WORK/vclean/$n.mp4" 2>&1
done
