# Sunplot store videos

Three different films, three different slots (App Review 2.3.4 and the toolkit in
`../../../Store-Video-Toolkit/README.md` say which is which):

| Film | Made by | What may be in it |
|---|---|---|
| **App Preview** 886×1920, ~22 s | `app_preview.py` | recordings of the app itself only, plus type and a drawn backdrop; no stock, no people |
| **Header 21:9** 3840×1646 and **search 3:2** 1920×1280 | `creative.py` | stock footage with real people, type, a phone with app recordings; no drawn art |

## Recording the app (one shared iPhone 17 Pro, iOS 26.5; one simulator booted at a time)

1. `xcodebuild … -derivedDataPath $WORK/sim build` for the Debug app, boot the simulator, `./install.sh`
   (uninstalls and reinstalls this app only; the simulator is shared and is never erased).
2. For each scene: `./launch.sh <today|map|sky|year|plants|compare>`, wait ~9 s, `./rec-start.sh NAME`,
   do the gesture with the simulator control tool (slider sweeps in `Map`, a scroll in `Today` and
   `Plants`), `./rec-stop.sh`. Screens that never move record as a single frame; `prep.sh` stretches them.
3. `./prep.sh today map year compare plants` → constant 30 fps, the clock/signal/battery removed
   (`delogo`), into `$WORK/vclean/`.
4. `python3 app_preview.py all` → `$WORK/apv/Sunplot-AppPreview-886x1920.mp4`.
5. Stock: Pexels files in `$WORK/stock-raw/<id>-<quality>.mp4` (ids in `stock-credits.txt`; each batch in an
   empty folder, never open them with anything but ffmpeg), then `python3 creative.py all` →
   `$WORK/cre/Sunplot-header-21x9-3840x1646.mp4` and `…-search-3x2-1920x1280.mp4`.

`$WORK` is `SUNPLOT_VIDEO_WORK` (see `env.sh`). Nothing here is uploaded by a script: header and search go
into App Store Connect by hand (web, "Header and Search Results"), the App Preview through the version page.

## The Sky scene

`sky.mp4` is the one scene still missing. The Sky screen has no lens in a simulator and shows a picture instead
(`Tools/make-standin-sky.py`, credit in `Tools/standin-photo-credit.txt`); the source photograph lived in
`screenshots/source/`, which is not in git and has been deleted from the disk. Put the photo back, run
`make-standin-sky.py`, copy `standin-sky.jpg` to `$WORK/`, then `./install.sh`, record `sky`, `./prep.sh sky`,
and rebuild: `app_preview.py` picks `sky.mp4` up by itself.

## The in-app event

`event_art.py` draws the two 1920×1080 cards; the texts for 16 languages are in `store/event-spring-2027.json`
(not in git). Dates: published 15 Feb, runs 1–31 Mar 2027.
