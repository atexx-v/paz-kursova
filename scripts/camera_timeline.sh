#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)"
START=$(date +%s)
for step in "0 oblique" "25 pocket" "60 top" "125 west" "200 top"; do
    AT="${step%% *}"
    MODE="${step##* }"
    NOW=$(( $(date +%s) - START ))
    [ "$AT" -gt "$NOW" ] && sleep $(( AT - NOW ))
    "$DIR/camera.sh" "$MODE"
done
