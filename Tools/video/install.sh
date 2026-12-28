#!/bin/zsh
# install.sh — a fresh copy of the debug app (this app only; the simulator is shared and is not erased).
source "${0:A:h}/env.sh"
xcrun simctl terminate $UDID $BUNDLE 2>/dev/null
xcrun simctl uninstall $UDID $BUNDLE 2>/dev/null
xcrun simctl install $UDID "$APP"
xcrun simctl privacy $UDID revoke location $BUNDLE 2>/dev/null
# The Sky screen has no lens in a simulator and shows this picture when it finds it.
CONTAINER=$(xcrun simctl get_app_container $UDID $BUNDLE data)
if [ -f "$WORK/standin-sky.jpg" ]; then cp "$WORK/standin-sky.jpg" "$CONTAINER/tmp/sunplot-standin-sky.jpg"; fi
