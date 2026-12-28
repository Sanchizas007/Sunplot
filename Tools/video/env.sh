# Shared by the recording scripts. The one iPhone 17 Pro (iOS 26.5) every app uses; never erased here.
export UDID=288C11F3-89CB-48F4-AD40-43BEBCB0EAB4
export BUNDLE=app.sunplot
# Work folder: where the debug build, the raw recordings and the output live (not in git).
export WORK=${SUNPLOT_VIDEO_WORK:-/private/tmp/claude-501/s/682545184773/scratchpad}
export APP=$WORK/sim/Build/Products/Debug-iphonesimulator/Sunspot.app
export OUT=$WORK/video
mkdir -p "$OUT"
