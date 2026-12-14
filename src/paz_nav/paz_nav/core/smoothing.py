import math
from typing import List

from .grid import Cell, Grid, Point

MODES = ("none", "once", "converge")


def remove_collinear(cells: List[Cell]) -> List[Cell]:
    if len(cells) <= 2:
        return list(cells)
    result = [cells[0]]
    for previous, current, following in zip(cells, cells[1:], cells[2:]):
        step_in = (current[0] - previous[0], current[1] - previous[1])
        step_out = (following[0] - current[0], following[1] - current[1])
        if step_in != step_out:
            result.append(current)
    result.append(cells[-1])
    return result


def line_of_sight(grid: Grid, a: Cell, b: Cell) -> bool:
    ax, ay = grid.cell_to_world(*a)
    bx, by = grid.cell_to_world(*b)
    distance = math.hypot(bx - ax, by - ay)
    steps = max(1, int(math.ceil(distance / (grid.resolution * 0.5))))
    for i in range(steps + 1):
        t = i / steps
        col, row = grid.world_to_cell(ax + (bx - ax) * t, ay + (by - ay) * t)
        if grid.is_occupied(col, row):
            return False
    return True


def _remove_visible_nodes(grid: Grid, cells: List[Cell]) -> List[Cell]:
    if len(cells) <= 2:
        return list(cells)
    result = [cells[0]]
    index = 1
    while index < len(cells) - 1:
        if line_of_sight(grid, result[-1], cells[index + 1]):
            index += 1
            continue
        result.append(cells[index])
        index += 1
    result.append(cells[-1])
    return result


def smooth(grid: Grid, cells: List[Cell], mode: str = "converge") -> List[Cell]:
    if mode not in MODES:
        raise ValueError("невідомий режим згладжування: %s" % mode)
    reduced = remove_collinear(cells)
    if mode == "none":
        return reduced
    current = _remove_visible_nodes(grid, reduced)
    if mode == "once":
        return current
    while True:
        following = _remove_visible_nodes(grid, current)
        if following == current:
            return current
        current = following


def to_world(grid: Grid, cells: List[Cell]) -> List[Point]:
    return [grid.cell_to_world(col, row) for col, row in cells]


def path_length(points: List[Point]) -> float:
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(points, points[1:]))


def count_turns(points: List[Point], angle_epsilon: float = 1e-6) -> int:
    turns = 0
    previous_heading = None
    for a, b in zip(points, points[1:]):
        if math.hypot(b[0] - a[0], b[1] - a[1]) < 1e-9:
            continue
        heading = math.atan2(b[1] - a[1], b[0] - a[0])
        if previous_heading is not None:
            delta = abs(math.atan2(math.sin(heading - previous_heading), math.cos(heading - previous_heading)))
            if delta > angle_epsilon:
                turns += 1
        previous_heading = heading
    return turns
