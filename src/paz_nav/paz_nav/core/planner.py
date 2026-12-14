import heapq
import itertools
import math
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

from .grid import Cell, Grid

SQRT2 = math.sqrt(2.0)

ORTHOGONAL_STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))
DIAGONAL_STEPS = ((1, 1), (1, -1), (-1, 1), (-1, -1))


def manhattan(a: Cell, b: Cell) -> float:
    return float(abs(a[0] - b[0]) + abs(a[1] - b[1]))


def diagonal(a: Cell, b: Cell) -> float:
    dx = abs(a[0] - b[0])
    dy = abs(a[1] - b[1])
    return float(dx + dy) + (SQRT2 - 2.0) * min(dx, dy)


def euclidean(a: Cell, b: Cell) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def zero(a: Cell, b: Cell) -> float:
    return 0.0


HEURISTICS: Dict[str, Callable[[Cell, Cell], float]] = {
    "manhattan": manhattan,
    "diagonal": diagonal,
    "euclidean": euclidean,
    "zero": zero,
}


@dataclass(frozen=True)
class PlannerConfig:
    neighbors: int = 8
    heuristic: str = "diagonal"
    weight: float = 1.0
    allow_unknown: bool = True
    unknown_cost: float = 2.0

    def validate(self) -> None:
        if self.neighbors not in (4, 8):
            raise ValueError("кількість сусідів має бути 4 або 8")
        if self.heuristic not in HEURISTICS:
            raise ValueError("невідома евристика: %s" % self.heuristic)
        if self.weight < 0:
            raise ValueError("вага евристики не може бути від'ємною")
        if self.unknown_cost < 1.0:
            raise ValueError("вартість невідомої клітини не може бути меншою за 1")


@dataclass
class PlanResult:
    found: bool
    cells: List[Cell] = field(default_factory=list)
    cost: float = 0.0
    expanded: int = 0
    elapsed_ms: float = 0.0
    orthogonal_moves: int = 0
    diagonal_moves: int = 0


def count_moves(cells: List[Cell]) -> Tuple[int, int]:
    orthogonal = 0
    diagonal_moves = 0
    for a, b in zip(cells, cells[1:]):
        if a[0] != b[0] and a[1] != b[1]:
            diagonal_moves += 1
        else:
            orthogonal += 1
    return orthogonal, diagonal_moves


class Planner:
    def __init__(self, config: PlannerConfig):
        config.validate()
        self.config = config
        self._heuristic = HEURISTICS[config.heuristic]

    def _passable(self, grid: Grid, col: int, row: int) -> bool:
        if not grid.in_bounds(col, row):
            return False
        if grid.is_occupied(col, row):
            return False
        if grid.is_unknown(col, row) and not self.config.allow_unknown:
            return False
        return True

    def _step_cost(self, grid: Grid, col: int, row: int, length: float) -> float:
        if grid.is_unknown(col, row):
            return length * self.config.unknown_cost
        return length

    def _neighbors(self, grid: Grid, cell: Cell):
        col, row = cell
        for dc, dr in ORTHOGONAL_STEPS:
            nc, nr = col + dc, row + dr
            if self._passable(grid, nc, nr):
                yield (nc, nr), 1.0
        if self.config.neighbors == 8:
            for dc, dr in DIAGONAL_STEPS:
                nc, nr = col + dc, row + dr
                if not self._passable(grid, nc, nr):
                    continue
                if not self._passable(grid, col + dc, row) or not self._passable(grid, col, row + dr):
                    continue
                yield (nc, nr), SQRT2

    def plan(self, grid: Grid, start: Cell, goal: Cell) -> PlanResult:
        started = time.perf_counter()
        if not self._passable(grid, *start) or not self._passable(grid, *goal):
            return PlanResult(False, elapsed_ms=(time.perf_counter() - started) * 1000.0)
        weight = self.config.weight
        counter = itertools.count()
        open_heap: List[Tuple[float, int, Cell]] = [(weight * self._heuristic(start, goal), next(counter), start)]
        best_cost: Dict[Cell, float] = {start: 0.0}
        parent: Dict[Cell, Optional[Cell]] = {start: None}
        closed = set()
        expanded = 0
        while open_heap:
            _, _, current = heapq.heappop(open_heap)
            if current in closed:
                continue
            closed.add(current)
            expanded += 1
            if current == goal:
                cells = self._rebuild(parent, goal)
                orthogonal, diagonal_moves = count_moves(cells)
                return PlanResult(
                    True, cells, best_cost[goal], expanded,
                    (time.perf_counter() - started) * 1000.0, orthogonal, diagonal_moves)
            for neighbor, length in self._neighbors(grid, current):
                if neighbor in closed:
                    continue
                cost = best_cost[current] + self._step_cost(grid, neighbor[0], neighbor[1], length)
                if cost < best_cost.get(neighbor, math.inf):
                    best_cost[neighbor] = cost
                    parent[neighbor] = current
                    priority = cost + weight * self._heuristic(neighbor, goal)
                    heapq.heappush(open_heap, (priority, next(counter), neighbor))
        return PlanResult(False, expanded=expanded, elapsed_ms=(time.perf_counter() - started) * 1000.0)

    @staticmethod
    def _rebuild(parent: Dict[Cell, Optional[Cell]], goal: Cell) -> List[Cell]:
        cells = []
        node: Optional[Cell] = goal
        while node is not None:
            cells.append(node)
            node = parent[node]
        cells.reverse()
        return cells
