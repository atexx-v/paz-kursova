import math
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional

from .grid import Point


def travelled_distance(positions: List[Point]) -> float:
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(positions, positions[1:]))


def valid_lidar_minimum(ranges: List[float], range_min: float, range_max: float) -> Optional[float]:
    valid = [r for r in ranges if math.isfinite(r) and range_min <= r <= range_max]
    if not valid:
        return None
    return min(valid)


@dataclass
class RunMetrics:
    parameter_name: str = ""
    parameter_value: float = 0.0
    planned_length_m: float = 0.0
    travelled_m: float = 0.0
    planning_time_ms: float = 0.0
    expanded_cells: int = 0
    replans: int = 0
    orthogonal_moves: int = 0
    diagonal_moves: int = 0
    turns: int = 0
    mission_time_s: float = 0.0
    min_lidar_m: Optional[float] = None
    waypoint_errors_m: List[float] = field(default_factory=list)
    success: bool = False

    def add_planning(self, length_m: float, time_ms: float, expanded: int,
                     orthogonal: int, diagonal: int, turns: int, first: bool) -> None:
        self.planning_time_ms += time_ms
        self.expanded_cells += expanded
        if first:
            self.orthogonal_moves += orthogonal
            self.diagonal_moves += diagonal
            self.planned_length_m += length_m
            self.turns += turns
        else:
            self.replans += 1

    def update_min_lidar(self, value: Optional[float]) -> None:
        if value is None:
            return
        if self.min_lidar_m is None or value < self.min_lidar_m:
            self.min_lidar_m = value

    def summary(self) -> Dict[str, object]:
        data = asdict(self)
        errors = self.waypoint_errors_m
        data["max_waypoint_error_m"] = max(errors) if errors else None
        data["mean_waypoint_error_m"] = sum(errors) / len(errors) if errors else None
        return data
