#!/bin/bash
unset AMENT_PREFIX_PATH COLCON_PREFIX_PATH CMAKE_PREFIX_PATH PYTHONPATH LD_LIBRARY_PATH \
      GZ_SIM_RESOURCE_PATH GZ_SIM_SYSTEM_PLUGIN_PATH SDF_PATH
source /opt/ros/humble/setup.bash
export GZ_VERSION=harmonic
source "$HOME/ros2_ws/install/setup.bash"
export GZ_SIM_RESOURCE_PATH="$GZ_SIM_RESOURCE_PATH:$HOME/ros2_ws/install/ardupilot_gazebo/share"
export PATH="$PATH:$HOME/.local/bin"
if [ -f "$HOME/paz_ws/install/setup.bash" ]; then
    source "$HOME/paz_ws/install/setup.bash"
fi

export PAZ_DIR="${PAZ_DIR:-$HOME/paz}"
export PAZ_RUN="$PAZ_DIR/run"
export PAZ_LOG="$PAZ_DIR/logs"
export PAZ_RUNS="$PAZ_DIR/runs"
mkdir -p "$PAZ_RUN" "$PAZ_LOG" "$PAZ_RUNS"
