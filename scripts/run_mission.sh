#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)"
source "$DIR/env.sh"
SCENARIO="${1:-T2}"
shift
OUT="$PAZ_RUNS/${SCENARIO}_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$OUT"
ros2 launch paz_nav mission.launch.py scenario:="$SCENARIO" output_dir:="$OUT" "$@" 2>&1 | tee "$OUT/launch.log"
echo "Результати: $OUT"
