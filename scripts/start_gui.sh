#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)"
source "$DIR/env.sh"

"$DIR/stop_session.sh" "$PAZ_RUN/gui.pid" quiet
setsid bash -c 'Xvfb :99 -screen 0 1280x720x24 & sleep 2; DISPLAY=:99 exec gz sim -v4 -g --gui-config '"$DIR/gui.config" \
    > "$PAZ_LOG/gui.log" 2>&1 < /dev/null &
sleep 1
ps -o sid= -p $! | tr -d ' ' > "$PAZ_RUN/gui.pid"
sleep 8
echo "Вікно Gazebo відкрито на віртуальному дисплеї :99"
