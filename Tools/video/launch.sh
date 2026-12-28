#!/bin/zsh
# launch.sh <screen> — the demo garden on one screen, English, the same fixed day every time.
#   screens: today map sky year plants compare paywall
source "${0:A:h}/env.sh"
xcrun simctl terminate $UDID $BUNDLE 2>/dev/null
xcrun simctl launch $UDID $BUNDLE -SunspotDemoData YES -SunspotDemoScreen "$1" -AppleLanguages "(en)" -AppleLocale en_US
