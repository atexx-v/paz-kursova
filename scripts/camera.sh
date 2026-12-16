#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)"
source "$DIR/env.sh"
export DISPLAY=:99
MODE="${1:-top}"
MODEL="${MODEL:-iris}"

quat() {
    python3 - "$1" "$2" <<'PY'
import math
import sys

yaw, pitch = float(sys.argv[1]), float(sys.argv[2])
cy, sy = math.cos(yaw / 2), math.sin(yaw / 2)
cp, sp = math.cos(pitch / 2), math.sin(pitch / 2)
print("x: %.5f, y: %.5f, z: %.5f, w: %.5f" % (-sy * sp, cy * sp, sy * cp, cy * cp))
PY
}

pose() {
    gz service -s /gui/move_to/pose --reqtype gz.msgs.GUICamera --reptype gz.msgs.Boolean --timeout 3000 \
        --req "pose: {position: {x: $1, y: $2, z: $3}, orientation: {$(quat "$4" "$5")}}" > /dev/null
}

follow() {
    gz service -s /gui/follow --reqtype gz.msgs.StringMsg --reptype gz.msgs.Boolean --timeout 3000 \
        --req "data: \"$MODEL\"" > /dev/null
    gz service -s /gui/follow/offset --reqtype gz.msgs.Vector3d --reptype gz.msgs.Boolean --timeout 3000 \
        --req "x: $1, y: $2, z: $3" > /dev/null
}

unfollow() {
    gz service -s /gui/follow --reqtype gz.msgs.StringMsg --reptype gz.msgs.Boolean --timeout 3000 \
        --req 'data: ""' > /dev/null
}

case "$MODE" in
    top)
        unfollow
        pose 0 0 18.5 0 1.5708
        ;;
    oblique)
        unfollow
        pose 14 -17 14 2.26 0.62
        ;;
    pocket)
        unfollow
        pose 1.5 2.5 10 0 1.5708
        ;;
    west)
        unfollow
        pose -6.5 2 11 0 1.5708
        ;;
esac
