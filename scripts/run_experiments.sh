#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)"
source "$DIR/env.sh"

STATIC_X=0.75
STATIC_Y=2.10

run_case() {
    NAME="$1"
    shift
    "$DIR/start_sim.sh" || return 1
    "$DIR/run_mission.sh" "$NAME" "$@"
    "$DIR/stop_sim.sh" quiet
}

run_video() {
    NAME="$1"
    shift
    "$DIR/start_sim.sh" || return 1
    "$DIR/start_gui.sh"
    "$DIR/record_video.sh" start "$PAZ_RUNS/$NAME.mp4"
    sleep 3
    "$DIR/run_mission.sh" "$NAME" "$@"
    "$DIR/record_video.sh" stop
    "$DIR/stop_gui.sh"
    "$DIR/stop_sim.sh" quiet
}

case "${1:-all}" in
    t1)
        "$DIR/start_sim.sh" && "$DIR/check_start.sh" "$PAZ_RUNS/T1_check.txt"
        "$DIR/stop_sim.sh" quiet
        ;;
    t2) run_case T2 ;;
    t3) run_case T3 obstacle_mode:=static obstacle_x:=$STATIC_X obstacle_y:=$STATIC_Y start_delay:=4.0 ;;
    t4) run_case T4 obstacle_mode:=dynamic obstacle_seed:=${2:-7} ;;
    t5)
        for tolerance in 0.10 0.20 0.40; do
            run_case "T5_tol_${tolerance}" tolerance:="$tolerance" parameter_name:=tolerance
        done
        ;;
    v1) "$DIR/demo_flight.sh" V1_plain ;;
    v2) "$DIR/demo_flight.sh" V2_obstacles obstacle_mode:=both obstacle_x:=$STATIC_X obstacle_y:=$STATIC_Y \
            obstacle_seed:=${2:-7} start_delay:=4.0 ;;
    all)
        "$0" t1
        "$0" t2
        "$0" t3
        "$0" t4
        "$0" t5
        ;;
esac
