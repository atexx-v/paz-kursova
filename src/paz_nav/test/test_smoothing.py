import math

import pytest

from paz_nav.core.smoothing import (count_turns, line_of_sight, path_length, remove_collinear, smooth, to_world)
from paz_nav.core.planner import Planner, PlannerConfig
from helpers import make_grid, with_walls


def test_remove_collinear_keeps_corners_and_ends():
    cells = [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2), (3, 3)]
    assert remove_collinear(cells) == [(0, 0), (2, 0), (2, 2), (3, 3)]


def test_remove_collinear_short_paths_unchanged():
    assert remove_collinear([(0, 0)]) == [(0, 0)]
    assert remove_collinear([(0, 0), (4, 4)]) == [(0, 0), (4, 4)]


def test_line_of_sight_free_and_blocked():
    grid = with_walls(make_grid(10, 10), [(5, 5)])
    assert line_of_sight(grid, (0, 0), (9, 0))
    assert not line_of_sight(grid, (0, 5), (9, 5))


def test_smooth_modes_never_lengthen_and_stay_collision_free():
    grid = with_walls(make_grid(30, 30), [(10, r) for r in range(0, 22)] + [(20, r) for r in range(8, 30)])
    path = Planner(PlannerConfig(neighbors=8, heuristic="diagonal")).plan(grid, (1, 1), (28, 28)).cells
    none = smooth(grid, path, "none")
    once = smooth(grid, path, "once")
    converge = smooth(grid, path, "converge")
    assert len(converge) <= len(once) <= len(none) <= len(path)
    assert path_length(to_world(grid, converge)) <= path_length(to_world(grid, none)) + 1e-9
    for a, b in zip(converge, converge[1:]):
        assert line_of_sight(grid, a, b)
    assert converge[0] == path[0] and converge[-1] == path[-1]


def test_smooth_open_field_reduces_to_two_points():
    grid = make_grid(20, 20)
    path = Planner(PlannerConfig(neighbors=4, heuristic="manhattan")).plan(grid, (0, 0), (10, 7)).cells
    assert smooth(grid, path, "converge") == [(0, 0), (10, 7)]


def test_smooth_rejects_unknown_mode():
    with pytest.raises(ValueError):
        smooth(make_grid(), [(0, 0), (1, 1)], "fast")


def test_path_length_and_turns():
    points = [(0.0, 0.0), (3.0, 0.0), (3.0, 4.0)]
    assert path_length(points) == pytest.approx(7.0)
    assert count_turns(points) == 1
    assert count_turns([(0.0, 0.0), (1.0, 0.0), (2.0, 0.0)]) == 0
    assert count_turns([(0.0, 0.0), (0.0, 0.0), (1.0, 0.0)]) == 0
    assert count_turns([]) == 0
    assert path_length([(1.0, 1.0)]) == 0.0
    assert math.isclose(path_length([(0, 0), (1, 1)]), math.sqrt(2))
