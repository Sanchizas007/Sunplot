#!/bin/zsh
# Store videos must not show the simulator's status bar (clock 9:41, signal, Wi-Fi, charging battery).
# Under it every screen is a flat dark-green background, so delogo fills the two boxes cleanly and the Dynamic Island stays.
# usage: clean-statusbar.sh IN130.mp4 OUT130n.mp4   (1206x2622 recordings, already fps=30)
ffmpeg -v error -y -i "$1" -vf "delogo=x=140:y=64:w=166:h=68,delogo=x=850:y=64:w=268:h=68" -r 30 -c:v libx264 -crf 12 -preset slow -pix_fmt yuv420p "$2"
