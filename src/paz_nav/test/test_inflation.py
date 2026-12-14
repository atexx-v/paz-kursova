import pytest

from paz_nav.core.grid import FREE, OCCUPIED
from paz_nav.core.inflation import disk_offsets, inflate
from helpers import make_grid, with_walls


def test_zero_radius_keeps_map():
    grid = with_walls(make_grid(5, 5), [(2, 2)])
    assert inflate(grid, 0.0).data == grid.data


def test_single_cell_becomes_disk():
    grid = with_walls(make_grid(9, 9, 0.1), [(4, 4)])
    result = inflate(grid, 0.2)
    assert result.is_occupied(4, 4)
    assert result.is_occupied(6, 4)
    assert result.is_occupied(4, 2)
    assert not result.is_occupied(6, 6)
    assert not result.is_occupied(7, 4)


def test_inflation_does_not_modify_input_and_clips_borders():
    grid = with_walls(make_grid(5, 5), [(0, 0)])
    result = inflate(grid, 2.0)
    assert grid.value(1, 0) == FREE
    assert result.value(2, 0) == OCCUPIED
    assert len(result.data) == 25


def test_disk_offsets_symmetry_and_negative_radius():
    offsets = disk_offsets(1.0, 1.0)
    assert (1, 0) in offsets and (-1, 0) in offsets and (0, 1) in offsets
    assert (1, 1) not in offsets
    with pytest.raises(ValueError):
        disk_offsets(-0.1, 1.0)


def test_release_disc_frees_inflated_cells_but_keeps_real_obstacles():
    from paz_nav.core.inflation import release_disc
    raw = with_walls(make_grid(21, 21, 0.1), [(10, 14)])
    inflated = inflate(raw, 0.3)
    assert inflated.is_occupied(10, 12)
    released = release_disc(inflated, raw, (1.05, 1.25), 0.1)
    assert not released.is_occupied(10, 12)
    assert released.is_occupied(10, 14)
    assert inflated.is_occupied(10, 12)


def test_release_disc_ignores_cells_outside_the_map():
    from paz_nav.core.inflation import release_disc
    raw = make_grid(5, 5, 0.1)
    inflated = inflate(with_walls(make_grid(5, 5, 0.1), [(0, 0)]), 0.2)
    released = release_disc(inflated, raw, (0.0, 0.0), 1.0)
    assert len(released.data) == 25
