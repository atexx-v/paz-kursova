import math
from typing import List, Optional, Sequence, Tuple

from .grid import Grid, Point


def absolute_targets(start: Point, offsets: Sequence[Tuple[float, float]],
                     sign_x: float = -1.0, sign_y: float = -1.0) -> List[Point]:
    if len(offsets) < 4:
        raise ValueError("маршрут має містити щонайменше чотири контрольні точки")
    x0, y0 = start
    return [(x0 + sign_x * dx, y0 + sign_y * dy) for dx, dy in offsets]


def target_error(actual: Point, target: Point) -> float:
    return math.hypot(actual[0] - target[0], actual[1] - target[1])


def is_reached(actual: Point, target: Point, tolerance: float) -> bool:
    if tolerance <= 0:
        raise ValueError("допуск має бути додатним")
    return target_error(actual, target) <= tolerance


def nearest_free_point(grid: Grid, point: Point, search_radius: float) -> Optional[Point]:
    col, row = grid.world_to_cell(*point)
    if grid.in_bounds(col, row) and not grid.is_occupied(col, row):
        return point
    reach = int(math.ceil(search_radius / grid.resolution))
    best = None
    best_distance = math.inf
    for dr in range(-reach, reach + 1):
        for dc in range(-reach, reach + 1):
            nc, nr = col + dc, row + dr
            if not grid.in_bounds(nc, nr) or grid.is_occupied(nc, nr):
                continue
            distance = math.hypot(dc, dr)
            if distance < best_distance:
                best_distance = distance
                best = (nc, nr)
    if best is None:
        return None
    return grid.cell_to_world(*best)
