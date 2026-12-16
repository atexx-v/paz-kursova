#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)"
source "$DIR/env.sh"

"$DIR/stop_session.sh" "$PAZ_RUN/gui.pid" quiet
if [ -e /tmp/.X11-unix/X99 ]; then
    GUI_CMD='exec gz sim -v4 -g --gui-config '"$DIR/gui.config"
else
    GUI_CMD='Xvfb :99 -screen 0 1920x1080x24 & sleep 2; exec gz sim -v4 -g --gui-config '"$DIR/gui.config"
fi
setsid bash -c "DISPLAY=:99; export DISPLAY; $GUI_CMD" > "$PAZ_LOG/gui.log" 2>&1 < /dev/null &
sleep 1
ps -o sid= -p $! | tr -d ' ' > "$PAZ_RUN/gui.pid"
sleep 8
echo "Вікно Gazebo відкрито на віртуальному дисплеї :99"
