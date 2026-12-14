from dataclasses import dataclass, field
from typing import List, Tuple

from .planner import HEURISTICS, PlannerConfig
from .smoothing import MODES

MIN_SAFE_OFFSET = 0.3
MIN_SPEED = 0.3
MAX_SPEED = 1.0


@dataclass(frozen=True)
class MissionConfig:
    route_offsets: Tuple[Tuple[float, float], ...]
    variant: int = 0
    route_id: str = ""
    sign_x: float = -1.0
    sign_y: float = -1.0
    takeoff_altitude: float = 1.5
    safe_offset: float = 0.6
    max_speed: float = 0.5
    tolerance: float = 0.20
    hold_time: float = 1.0
    speed_gain: float = 0.8
    min_speed: float = 0.1
    smoothing: str = "converge"
    neighbors: int = 8
    heuristic: str = "diagonal"
    weight: float = 1.0
    allow_unknown: bool = True
    unknown_cost: float = 2.0
    critical_distance: float = 0.35
    stop_distance: float = 0.6
    takeoff_timeout: float = 40.0
    segment_timeout: float = 90.0
    mission_timeout: float = 600.0
    replan_timeout: float = 15.0
    replan_settle: float = 1.5
    max_replans: int = 10

    def planner_config(self) -> PlannerConfig:
        return PlannerConfig(self.neighbors, self.heuristic, self.weight, self.allow_unknown, self.unknown_cost)

    def validate(self) -> None:
        if len(self.route_offsets) < 4:
            raise ValueError("маршрут має містити щонайменше чотири контрольні точки")
        if self.safe_offset < MIN_SAFE_OFFSET:
            raise ValueError("безпечний відступ не може бути меншим за %.1f м" % MIN_SAFE_OFFSET)
        if not MIN_SPEED <= self.max_speed <= MAX_SPEED:
            raise ValueError("гранична швидкість має бути в діапазоні %.1f-%.1f м/с" % (MIN_SPEED, MAX_SPEED))
        if self.tolerance <= 0:
            raise ValueError("допуск має бути додатним")
        if self.smoothing not in MODES:
            raise ValueError("невідомий режим згладжування: %s" % self.smoothing)
        if self.heuristic not in HEURISTICS:
            raise ValueError("невідома евристика: %s" % self.heuristic)
        self.planner_config().validate()


def config_from_dict(data: dict) -> MissionConfig:
    values = dict(data)
    offsets = values.pop("route_offsets", None)
    if offsets is None:
        raise ValueError("у конфігурації відсутній маршрут route_offsets")
    route = tuple((float(p[0]), float(p[1])) for p in offsets)
    config = MissionConfig(route_offsets=route, **values)
    config.validate()
    return config
