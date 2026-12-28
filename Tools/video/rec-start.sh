#!/bin/zsh
# rec-start.sh NAME — begins recording the simulator screen into $OUT/NAME.mp4
source "${0:A:h}/env.sh"
rm -f "$OUT/$1.mp4"
nohup xcrun simctl io $UDID recordVideo --codec=h264 --force "$OUT/$1.mp4" > "$OUT/$1.rec.log" 2>&1 &
echo $! > "$OUT/rec.pid"
sleep 1
echo "recording $1 pid $(cat $OUT/rec.pid)"
