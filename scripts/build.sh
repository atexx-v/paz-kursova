#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)"
source "$DIR/env.sh"
mkdir -p "$HOME/paz_ws/src"
ln -sfn "$PAZ_DIR/src/paz_nav" "$HOME/paz_ws/src/paz_nav"
cd "$HOME/paz_ws"
colcon build --symlink-install --packages-select paz_nav
