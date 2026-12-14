#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)"
source "$DIR/env.sh"
ACTION="${1:-start}"
OUT="${2:-$PAZ_RUNS/video.mp4}"

case "$ACTION" in
    start)
        setsid ffmpeg -y -loglevel error -f x11grab -framerate 15 -video_size 1280x720 -i :99 \
            -c:v libx264 -preset veryfast -pix_fmt yuv420p "$OUT" > "$PAZ_LOG/ffmpeg.log" 2>&1 < /dev/null &
        echo $! > "$PAZ_RUN/ffmpeg.pid"
        echo "Запис у $OUT"
        ;;
    stop)
        if [ -f "$PAZ_RUN/ffmpeg.pid" ]; then
            kill -INT "$(cat "$PAZ_RUN/ffmpeg.pid")" 2>/dev/null
            rm -f "$PAZ_RUN/ffmpeg.pid"
            sleep 2
        fi
        echo "Запис зупинено"
        ;;
esac
