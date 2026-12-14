#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)"
PAZ_RUN="${PAZ_DIR:-$HOME/paz}/run"
QUIET="${1:-}"

"$DIR/stop_session.sh" "$PAZ_RUN/sim.pid" "$QUIET"
"$DIR/stop_session.sh" "$PAZ_RUN/mission.pid" "$QUIET"
rm -f /dev/shm/fastrtps_* /dev/shm/sem.fastrtps_* /tmp/launch_params_*
( source /opt/ros/humble/setup.bash; ros2 daemon stop ) > /dev/null 2>&1
[ "$QUIET" = quiet ] || echo "Симуляцію зупинено."
exit 0
