#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)"
source "$DIR/env.sh"
NAME="$1"
shift

"$DIR/stop_session.sh" "$PAZ_RUN/xvfb.pid" quiet
setsid Xvfb :99 -screen 0 1920x1080x24 > "$PAZ_LOG/xvfb.log" 2>&1 < /dev/null &
sleep 1
ps -o sid= -p $! | tr -d ' ' > "$PAZ_RUN/xvfb.pid"
sleep 2

setsid ffmpeg -y -loglevel error -f x11grab -framerate 15 -video_size 1920x1080 -i :99 \
    -c:v libx264 -preset veryfast -crf 23 -pix_fmt yuv420p "$PAZ_RUNS/$NAME.mp4" > "$PAZ_LOG/ffmpeg.log" 2>&1 < /dev/null &
echo $! > "$PAZ_RUN/ffmpeg.pid"
sleep 2

DISPLAY=:99 xterm -geometry 106x72+1280+0 -fa 'DejaVu Sans Mono' -fs 9 -bg '#2b0a1d' -fg '#ffd6e8' \
    -e bash "$DIR/demo_inner.sh" "$NAME" "$@"

"$DIR/record_video.sh" stop
"$DIR/stop_gui.sh"
"$DIR/stop_sim.sh" quiet
"$DIR/stop_session.sh" "$PAZ_RUN/xvfb.pid" quiet
