import pytest

from paz_nav.core.grid import FREE, Grid, GridSpec, OCCUPIED, UNKNOWN
from helpers import make_grid, with_walls


def test_world_to_cell_uses_floor_and_origin():
    grid = make_grid(10, 10, 0.5, origin=(-1.0, -2.0))
    assert grid.world_to_cell(-1.0, -2.0) == (0, 0)
    assert grid.world_to_cell(-0.51, -1.51) == (0, 0)
    assert grid.world_to_cell(-0.5, -1.5) == (1, 1)
    assert grid.world_to_cell(-1.2, -2.2) == (-1, -1)


def test_cell_to_world_returns_center_and_round_trips():
    grid = make_grid(10, 10, 0.5, origin=(-1.0, -2.0))
    x, y = grid.cell_to_world(2, 3)
    assert (x, y) == pytest.approx((0.25, -0.25))
    assert grid.world_to_cell(x, y) == (2, 3)


def test_in_bounds_and_value_outside_is_occupied():
    grid = make_grid(4, 3)
    assert grid.in_bounds(3, 2)
    assert not grid.in_bounds(4, 0)
    assert not grid.in_bounds(0, -1)
    assert grid.value(-1, 0) == OCCUPIED
    assert grid.is_occupied(99, 99)


def test_set_value_ignores_outside_cells():
    grid = make_grid(3, 3)
    grid.set_value(10, 10, OCCUPIED)
    assert grid.data == [FREE] * 9


def test_occupied_threshold_and_unknown():
    grid = make_grid(3, 3)
    grid.set_value(0, 0, 64)
    grid.set_value(1, 0, 65)
    grid.set_value(2, 0, UNKNOWN)
    assert not grid.is_occupied(0, 0)
    assert grid.is_occupied(1, 0)
    assert grid.is_unknown(2, 0)
    assert not grid.is_occupied(2, 0)


def test_occupied_cells_lists_all_walls():
    grid = with_walls(make_grid(3, 3), [(1, 1), (2, 0)])
    assert sorted(grid.occupied_cells()) == [(1, 1), (2, 0)]


def test_copy_is_independent():
    grid = make_grid(2, 2)
    clone = grid.copy()
    clone.set_value(0, 0, OCCUPIED)
    assert grid.value(0, 0) == FREE


@pytest.mark.parametrize("spec", [GridSpec(0, 1, 1.0, 0, 0), GridSpec(1, 0, 1.0, 0, 0), GridSpec(1, 1, 0.0, 0, 0)])
def test_invalid_spec_rejected(spec):
    with pytest.raises(ValueError):
        Grid(spec)


def test_data_length_must_match():
    with pytest.raises(ValueError):
        Grid(GridSpec(2, 2, 1.0, 0, 0), [0, 0, 0])


def test_expand_to_include_adds_unknown_cells_and_keeps_data():
    from paz_nav.core.grid import expand_to_include, UNKNOWN
    grid = make_grid(4, 4, 1.0, origin=(0.0, 0.0), fill=0)
    grid.set_value(1, 1, 100)
    result = expand_to_include(grid, [(-3.5, 6.2)], 0.5)
    assert result.spec.origin_x <= -4.0 and result.spec.origin_y == 0.0
    col, row = result.world_to_cell(1.5, 1.5)
    assert result.value(col, row) == 100
    col, row = result.world_to_cell(-3.5, 6.2)
    assert result.in_bounds(col, row) and result.value(col, row) == UNKNOWN
    assert result.world_to_cell(0.5, 0.5) != (0, 0)


def test_expand_to_include_returns_copy_when_points_inside():
    from paz_nav.core.grid import expand_to_include
    grid = make_grid(6, 6, 1.0, origin=(0.0, 0.0))
    result = expand_to_include(grid, [(3.0, 3.0)], 0.5)
    assert result.data == grid.data and result is not grid
