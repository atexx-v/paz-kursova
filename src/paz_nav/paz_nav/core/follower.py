import math
from typing import List, Optional, Tuple

from .grid import Point


def speed_for_distance(distance: float, v_max: float, gain: float, v_min: float = 0.0) -> float:
    if v_max <= 0:
        raise ValueError("гранична швидкість має бути додатною")
    if distance <= 0:
        return 0.0
    return max(min(v_max, gain * distance), min(v_min, v_max))


def velocity_towards(position: Point, target: Point, v_max: float, gain: float,
                     v_min: float = 0.0) -> Tuple[float, float]:
    dx = target[0] - position[0]
    dy = target[1] - position[1]
    distance = math.hypot(dx, dy)
    if distance < 1e-9:
        return 0.0, 0.0
    speed = speed_for_distance(distance, v_max, gain, v_min)
    return speed * dx / distance, speed * dy / distance


def next_waypoint_index(position: Point, path: List[Point], current: int, switch_distance: float) -> int:
    index = current
    while index < len(path) - 1:
        if math.hypot(path[index][0] - position[0], path[index][1] - position[1]) > switch_distance:
            break
        index += 1
    return index


def limit_speed(velocity: Tuple[float, float], v_max: float) -> Tuple[float, float]:
    speed = math.hypot(*velocity)
    if speed <= v_max or speed < 1e-12:
        return velocity
    scale = v_max / speed
    return velocity[0] * scale, velocity[1] * scale


def path_blocked(is_free, points: List[Point], from_index: int) -> Optional[int]:
    for index in range(from_index, len(points)):
        if not is_free(points[index]):
            return index
    return None
