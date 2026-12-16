#!/bin/bash
DIR="$(cd "$(dirname "$0")" && pwd)"
source "$DIR/env.sh"
RUN="${1:-$(ls -td "$PAZ_RUNS"/*/ | head -1)}"
python3 - "$RUN" <<'PY'
import json
import sys

run = sys.argv[1]
m = json.load(open(run + "/metrics.json", encoding="utf-8"))
rows = [
    ("успіх", "так" if m["success"] else "ні"),
    ("довжина запланованого шляху, м", "%.1f" % m["planned_length_m"]),
    ("пройдена відстань, м", "%.1f" % m["travelled_m"]),
    ("час планування, мс", "%.0f" % m["planning_time_ms"]),
    ("розгорнуто клітин", m["expanded_cells"]),
    ("перебудов шляху", m["replans"]),
    ("кроків гориз./верт.", m["orthogonal_moves"]),
    ("діагональних кроків", m["diagonal_moves"]),
    ("поворотів після скорочення", m["turns"]),
    ("час місії, с", "%.0f" % m["mission_time_s"]),
    ("мін. відстань за LiDAR, м", "%.2f" % m["min_lidar_m"]),
    ("похибки в точках, м", " ".join("%.3f" % e for e in m["waypoint_errors_m"])),
]
print()
print("Показники польоту")
print("-" * 50)
for name, value in rows:
    print("%-34s %s" % (name, value))
PY
