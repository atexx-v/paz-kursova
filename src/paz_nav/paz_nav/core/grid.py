import math
from dataclasses import dataclass
from typing import List, Optional, Sequence, Tuple

FREE = 0
OCCUPIED = 100
UNKNOWN = -1
OCCUPIED_THRESHOLD = 65

Cell = Tuple[int, int]
Point = Tuple[float, float]


@dataclass(frozen=True)
class GridSpec:
    width: int
    height: int
    resolution: float
    origin_x: float
    origin_y: float


class Grid:
    def __init__(self, spec: GridSpec, data: Optional[List[int]] = None, fill: int = FREE):
        if spec.width <= 0 or spec.height <= 0:
            raise ValueError("розміри карти мають бути додатними")
        if spec.resolution <= 0:
            raise ValueError("роздільна здатність має бути додатною")
        self.spec = spec
        if data is None:
            self.data = [fill] * (spec.width * spec.height)
        else:
            if len(data) != spec.width * spec.height:
                raise ValueError("довжина даних не збігається з розмірами карти")
            self.data = list(data)

    @property
    def width(self) -> int:
        return self.spec.width

    @property
    def height(self) -> int:
        return self.spec.height

    @property
    def resolution(self) -> float:
        return self.spec.resolution

    def copy(self) -> "Grid":
        return Grid(self.spec, self.data)

    def in_bounds(self, col: int, row: int) -> bool:
        return 0 <= col < self.spec.width and 0 <= row < self.spec.height

    def index(self, col: int, row: int) -> int:
        return row * self.spec.width + col

    def value(self, col: int, row: int) -> int:
        if not self.in_bounds(col, row):
            return OCCUPIED
        return self.data[self.index(col, row)]

    def set_value(self, col: int, row: int, value: int) -> None:
        if self.in_bounds(col, row):
            self.data[self.index(col, row)] = value

    def is_occupied(self, col: int, row: int) -> bool:
        return self.value(col, row) >= OCCUPIED_THRESHOLD

    def is_unknown(self, col: int, row: int) -> bool:
        return self.value(col, row) == UNKNOWN

    def world_to_cell(self, x: float, y: float) -> Cell:
        col = math.floor((x - self.spec.origin_x) / self.spec.resolution)
        row = math.floor((y - self.spec.origin_y) / self.spec.resolution)
        return int(col), int(row)

    def cell_to_world(self, col: int, row: int) -> Point:
        x = self.spec.origin_x + (col + 0.5) * self.spec.resolution
        y = self.spec.origin_y + (row + 0.5) * self.spec.resolution
        return x, y

    def occupied_cells(self) -> List[Cell]:
        width = self.spec.width
        return [(i % width, i // width) for i, v in enumerate(self.data) if v >= OCCUPIED_THRESHOLD]


def expand_to_include(grid: Grid, points: Sequence[Point], margin: float) -> Grid:
    spec = grid.spec
    res = spec.resolution
    min_x = min([spec.origin_x] + [p[0] - margin for p in points])
    min_y = min([spec.origin_y] + [p[1] - margin for p in points])
    max_x = max([spec.origin_x + spec.width * res] + [p[0] + margin for p in points])
    max_y = max([spec.origin_y + spec.height * res] + [p[1] + margin for p in points])
    shift_cols = int(math.ceil((spec.origin_x - min_x) / res - 1e-9))
    shift_rows = int(math.ceil((spec.origin_y - min_y) / res - 1e-9))
    width = shift_cols + int(math.ceil((max_x - spec.origin_x) / res - 1e-9))
    height = shift_rows + int(math.ceil((max_y - spec.origin_y) / res - 1e-9))
    width = max(width, spec.width + shift_cols)
    height = max(height, spec.height + shift_rows)
    if shift_cols == 0 and shift_rows == 0 and width == spec.width and height == spec.height:
        return grid.copy()
    new_spec = GridSpec(width, height, res, spec.origin_x - shift_cols * res, spec.origin_y - shift_rows * res)
    result = Grid(new_spec, fill=UNKNOWN)
    for row in range(spec.height):
        start = result.index(shift_cols, row + shift_rows)
        result.data[start:start + spec.width] = grid.data[row * spec.width:(row + 1) * spec.width]
    return result
