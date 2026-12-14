import math
from typing import List, Tuple

from .grid import Grid, OCCUPIED


def disk_offsets(radius_m: float, resolution: float) -> List[Tuple[int, int]]:
    if radius_m < 0:
        raise ValueError("радіус розширення не може бути від'ємним")
    reach = int(math.ceil(radius_m / resolution))
    limit = radius_m / resolution
    offsets = []
    for dr in range(-reach, reach + 1):
        for dc in range(-reach, reach + 1):
            if math.hypot(dc, dr) <= limit + 1e-9:
                offsets.append((dc, dr))
    return offsets


def inflate(grid: Grid, radius_m: float) -> Grid:
    result = grid.copy()
    if radius_m <= 0:
        return result
    offsets = disk_offsets(radius_m, grid.resolution)
    for col, row in grid.occupied_cells():
        for dc, dr in offsets:
            result.set_value(col + dc, row + dr, OCCUPIED)
    return result


def release_disc(inflated: Grid, raw: Grid, center: Tuple[float, float], radius_m: float) -> Grid:
    result = inflated.copy()
    col, row = raw.world_to_cell(*center)
    for dc, dr in disk_offsets(radius_m, raw.resolution):
        nc, nr = col + dc, row + dr
        if not raw.in_bounds(nc, nr) or raw.is_occupied(nc, nr):
            continue
        result.set_value(nc, nr, raw.value(nc, nr))
    return result
