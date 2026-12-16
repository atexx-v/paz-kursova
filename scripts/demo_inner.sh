#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)"
source "$DIR/env.sh"
NAME="$1"
shift

show() {
    printf '\n\033[1;95m$ %s\033[0m\n' "$*"
}

FILTER='^\[paz_(mission|obstacle|logger|safety_monitor)-[0-9]+\] \[(INFO|WARN|ERROR)\] \[[0-9.]+\]'
CLEAN='s/^\[([a-z_]+)-[0-9]+\] \[([A-Z]+)\] \[[0-9.]+\] \[[a-z_]+\]: /\1 \2: /'

show "scripts/start_sim.sh"
"$DIR/start_sim.sh" 2>&1 | tail -4
"$DIR/start_gui.sh" > /dev/null 2>&1
show "scripts/run_mission.sh $NAME $*"
"$DIR/camera_timeline.sh" > /dev/null 2>&1 &
"$DIR/run_mission.sh" "$NAME" "$@" 2>&1 | grep --line-buffered -E "$FILTER" | sed -u -E "$CLEAN"
show "scripts/show_metrics.sh"
"$DIR/show_metrics.sh"
sleep 12
