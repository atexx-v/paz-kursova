#!/bin/bash
set -eo pipefail
export DEBIAN_FRONTEND=noninteractive
LOG="$HOME/provision.log"
exec > >(tee -a "$LOG") 2>&1

stage_base() {
  sudo apt-get update
  sudo apt-get install -y locales software-properties-common curl gnupg lsb-release git python3-pip python3-venv \
    build-essential cmake wget unzip default-jdk xvfb x11vnc xdotool ffmpeg scrot imagemagick
  sudo locale-gen en_US.UTF-8
  sudo update-locale LANG=en_US.UTF-8
  sudo add-apt-repository -y universe
  sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key -o /usr/share/keyrings/ros-archive-keyring.gpg
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo "$UBUNTU_CODENAME") main" \
    | sudo tee /etc/apt/sources.list.d/ros2.list >/dev/null
  sudo apt-get update
  sudo apt-get install -y ros-humble-ros-base ros-dev-tools ros-humble-slam-toolbox ros-humble-rviz2 \
    ros-humble-tf2-ros ros-humble-tf2-tools python3-pytest python3-pytest-cov python3-yaml
}

stage_gazebo() {
  sudo curl -sSL https://packages.osrfoundation.org/gazebo.gpg -o /usr/share/keyrings/pkgs-osrf-archive-keyring.gpg
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/pkgs-osrf-archive-keyring.gpg] http://packages.osrfoundation.org/gazebo/ubuntu-stable $(lsb_release -cs) main" \
    | sudo tee /etc/apt/sources.list.d/gazebo-stable.list >/dev/null
  sudo apt-get update
  sudo apt-get install -y gz-harmonic
}

stage_xrce() {
  cd "$HOME"
  if [ ! -d Micro-XRCE-DDS-Gen ]; then
    git clone --recursive https://github.com/eProsima/Micro-XRCE-DDS-Gen.git
  fi
  cd Micro-XRCE-DDS-Gen
  ./gradlew assemble
  grep -q "Micro-XRCE-DDS-Gen/scripts" "$HOME/.bashrc" || echo 'export PATH=$HOME/Micro-XRCE-DDS-Gen/scripts:$PATH' >> "$HOME/.bashrc"
}

stage_workspace() {
  source /opt/ros/humble/setup.bash
  mkdir -p "$HOME/ros2_ws/src"
  cd "$HOME/ros2_ws"
  if [ ! -d src/ardupilot_gz ]; then
    vcs import --input https://raw.githubusercontent.com/ArduPilot/ardupilot_gz/main/ros2_gz.repos --recursive src
  fi
  ls src
}

stage_pin() {
  cd "$HOME/ros2_ws/src"
  pin() { if [ -d "$1" ]; then (cd "$1" && git fetch --all --quiet && git checkout "$2" && git submodule update --init --recursive); else echo "немає $1"; fi; }
  pin ardupilot 665c0dee
  pin ardupilot_gz 8df4dc1
  pin ardupilot_gazebo cc0290d
  pin ros_gz 28e586a
  pin micro_ros_agent c93ee76
}

stage_deps() {
  source /opt/ros/humble/setup.bash
  export GZ_VERSION=harmonic
  cd "$HOME/ros2_ws"
  if [ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]; then sudo rosdep init; fi
  sudo wget -q https://raw.githubusercontent.com/osrf/osrf-rosdep/master/gz/00-gazebo.list -O /etc/ros/rosdep/sources.list.d/00-gazebo.list
  rosdep update
  rosdep install --from-paths src --ignore-src -y -r
  if [ -f src/ardupilot/Tools/environment_install/install-prereqs-ubuntu.sh ]; then
    (cd src/ardupilot && USER=$(whoami) Tools/environment_install/install-prereqs-ubuntu.sh -y)
  fi
}

stage_build() {
  source /opt/ros/humble/setup.bash
  export GZ_VERSION=harmonic
  export PATH=$HOME/Micro-XRCE-DDS-Gen/scripts:$PATH
  cd "$HOME/ros2_ws"
  colcon build --packages-up-to ardupilot_gz_bringup --parallel-workers 2
}

for stage in "$@"; do
  echo "=== STAGE $stage $(date +%T)"
  "stage_$stage"
  echo "=== DONE $stage $(date +%T)"
done
echo "=== ALL REQUESTED STAGES FINISHED"
