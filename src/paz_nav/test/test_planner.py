import math

import pytest

from paz_nav.core.planner import (HEURISTICS, Planner, PlannerConfig, count_moves, diagonal, manhattan)
from helpers import make_grid, with_unknown, with_walls

A = PlannerConfig(neighbors=4, heuristic="manhattan", weight=1.0)
B = PlannerConfig(neighbors=8, heuristic="diagonal", weight=1.0)
C = PlannerConfig(neighbors=8, heuristic="diagonal", weight=1.5)
D = PlannerConfig(neighbors=8, heuristic="zero", weight=0.0)


def test_heuristics_values():
    assert manhattan((0, 0), (3, 4)) == 7
    assert diagonal((0, 0), (3, 4)) == pytest.approx(1 + 3 * math.sqrt(2))
    assert diagonal((2, 2), (2, 2)) == 0
    assert set(HEURISTICS) == {"manhattan", "diagonal", "euclidean", "zero"}


def test_variant_b_straight_diagonal_cost_is_sqrt2_per_step():
    grid = make_grid(10, 10)
    result = Planner(B).plan(grid, (0, 0), (5, 5))
    assert result.found
    assert result.cost == pytest.approx(5 * math.sqrt(2))
    assert result.diagonal_moves == 5 and result.orthogonal_moves == 0


def test_four_neighbor_has_no_diagonal_moves():
    grid = make_grid(10, 10)
    result = Planner(A).plan(grid, (0, 0), (4, 3))
    assert result.found
    assert result.cost == pytest.approx(7)
    assert result.diagonal_moves == 0


def test_start_equals_goal():
    result = Planner(B).plan(make_grid(), (2, 2), (2, 2))
    assert result.found and result.cells == [(2, 2)] and result.cost == 0


def test_blocked_goal_or_start_not_found():
    grid = with_walls(make_grid(5, 5), [(4, 4), (0, 0)])
    assert not Planner(B).plan(grid, (1, 1), (4, 4)).found
    assert not Planner(B).plan(grid, (0, 0), (3, 3)).found
    assert not Planner(B).plan(grid, (9, 9), (3, 3)).found


def test_wall_without_gap_not_found():
    grid = with_walls(make_grid(7, 7), [(3, r) for r in range(7)])
    result = Planner(B).plan(grid, (0, 3), (6, 3))
    assert not result.found
    assert result.cells == []
    assert result.expanded > 0


def test_corner_cutting_is_forbidden():
    grid = with_walls(make_grid(3, 3), [(1, 0), (0, 1)])
    assert not Planner(B).plan(grid, (0, 0), (1, 1)).found
    grid = with_walls(make_grid(3, 3), [(1, 0)])
    result = Planner(B).plan(grid, (0, 0), (1, 1))
    assert result.found
    assert result.diagonal_moves == 0 and len(result.cells) == 3


def test_path_goes_through_gap():
    grid = with_walls(make_grid(9, 9), [(4, r) for r in range(9) if r != 6])
    result = Planner(B).plan(grid, (0, 0), (8, 0))
    assert result.found
    assert (4, 6) in result.cells
    assert all(not grid.is_occupied(c, r) for c, r in result.cells)


def test_dijkstra_matches_astar_cost_and_expands_more():
    grid = with_walls(make_grid(20, 20), [(10, r) for r in range(0, 15)])
    a_star = Planner(B).plan(grid, (1, 1), (18, 1))
    dijkstra = Planner(D).plan(grid, (1, 1), (18, 1))
    assert dijkstra.cost == pytest.approx(a_star.cost)
    assert dijkstra.expanded >= a_star.expanded


def test_weighted_astar_expands_not_more_and_cost_not_less():
    grid = with_walls(make_grid(30, 30), [(15, r) for r in range(0, 25)])
    base = Planner(B).plan(grid, (1, 1), (28, 1))
    weighted = Planner(C).plan(grid, (1, 1), (28, 1))
    assert weighted.expanded <= base.expanded
    assert weighted.cost >= base.cost - 1e-9


def test_unknown_cells_cost_more_or_blocked():
    grid = with_unknown(make_grid(7, 1), [(3, 0)])
    allowed = Planner(PlannerConfig(neighbors=4, heuristic="manhattan", unknown_cost=3.0)).plan(grid, (0, 0), (6, 0))
    assert allowed.found
    assert allowed.cost == pytest.approx(6 + 2)
    denied = Planner(PlannerConfig(neighbors=4, heuristic="manhattan", allow_unknown=False)).plan(grid, (0, 0), (6, 0))
    assert not denied.found


def test_count_moves():
    assert count_moves([(0, 0), (1, 0), (2, 1), (2, 2)]) == (2, 1)
    assert count_moves([(0, 0)]) == (0, 0)


@pytest.mark.parametrize("kwargs", [
    {"neighbors": 6}, {"heuristic": "unknown"}, {"weight": -1.0}, {"unknown_cost": 0.5}])
def test_config_validation(kwargs):
    with pytest.raises(ValueError):
        Planner(PlannerConfig(**kwargs))
