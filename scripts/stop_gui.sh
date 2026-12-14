#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)"
PAZ_RUN="${PAZ_DIR:-$HOME/paz}/run"
"$DIR/stop_session.sh" "$PAZ_RUN/gui.pid" quiet
exit 0
