import pytest

from paz_nav.core.route import absolute_targets, is_reached, nearest_free_point, target_error
from helpers import make_grid, with_walls

R05 = [(4.6, -1.4), (6.4, -0.4), (8.2, 0.5), (7.0, 1.4), (4.6, 0.8)]


def test_absolute_targets_follow_formula_with_signs():
    targets = absolute_targets((1.0, 2.0), R05)
    assert targets[0] == pytest.approx((1.0 - 4.6, 2.0 + 1.4))
    mirrored = absolute_targets((1.0, 2.0), R05, 1.0, 1.0)
    assert mirrored[2] == pytest.approx((9.2, 2.5))
    assert len(targets) == 5


def test_route_needs_four_points():
    with pytest.raises(ValueError):
        absolute_targets((0, 0), R05[:3])


def test_target_error_and_reached_boundary():
    assert target_error((3.0, 4.0), (0.0, 0.0)) == pytest.approx(5.0)
    assert is_reached((0.2, 0.0), (0.0, 0.0), 0.2)
    assert not is_reached((0.2001, 0.0), (0.0, 0.0), 0.2)
    with pytest.raises(ValueError):
        is_reached((0, 0), (0, 0), 0.0)


def test_nearest_free_point_keeps_free_point():
    grid = make_grid(10, 10)
    assert nearest_free_point(grid, (3.2, 3.2), 1.0) == (3.2, 3.2)


def test_nearest_free_point_moves_out_of_wall():
    grid = with_walls(make_grid(10, 10), [(5, 5)])
    moved = nearest_free_point(grid, (5.5, 5.5), 2.0)
    assert moved is not None and moved != (5.5, 5.5)
    col, row = grid.world_to_cell(*moved)
    assert not grid.is_occupied(col, row)


def test_nearest_free_point_none_when_surrounded():
    grid = make_grid(5, 5, fill=100)
    assert nearest_free_point(grid, (2.5, 2.5), 1.0) is None
