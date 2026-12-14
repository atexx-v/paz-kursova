#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)"
source "$DIR/env.sh"
OUT="${1:-$PAZ_RUNS/T1_check.txt}"
{
    echo "Теми:"
    for topic in /odometry /scan /tf /ap/v1/status /ap/v1/cmd_vel; do
        if ros2 topic list 2>/dev/null | grep -qx "$topic"; then echo "  є $topic"; else echo "  НЕМАЄ $topic"; fi
    done
    echo "Сервіси:"
    for service in /ap/v1/prearm_check /ap/v1/mode_switch /ap/v1/arm_motors /ap/v1/experimental/takeoff; do
        if ros2 service list 2>/dev/null | grep -qx "$service"; then echo "  є $service"; else echo "  НЕМАЄ $service"; fi
    done
    echo "Частота /scan:"
    timeout 6 ros2 topic hz /scan 2>/dev/null | grep "average rate" | tail -1
    echo "Частота /odometry:"
    timeout 6 ros2 topic hz /odometry 2>/dev/null | grep "average rate" | tail -1
    echo "Готовність до arm:"
    timeout 8 ros2 service call /ap/v1/prearm_check std_srvs/srv/Trigger 2>/dev/null | grep -o "success=[A-Za-z]*"
    echo "Положення дрона:"
    timeout 5 ros2 topic echo --once /odometry --field pose.pose.position 2>/dev/null | tr '\n' ' '
    echo
} | tee "$OUT"
