#!/bin/zsh
source "${0:A:h}/env.sh"
kill -INT $(cat "$OUT/rec.pid") 2>/dev/null
sleep 2.5
ls -la "$OUT"/*.mp4 | tail -3
