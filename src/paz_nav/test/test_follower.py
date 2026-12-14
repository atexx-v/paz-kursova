import math

import pytest

from paz_nav.core.follower import (limit_speed, next_waypoint_index, path_blocked, speed_for_distance, velocity_towards)


def test_speed_profile_slows_down_near_target():
    assert speed_for_distance(5.0, 0.5, 0.8) == pytest.approx(0.5)
    assert speed_for_distance(0.25, 0.5, 0.8) == pytest.approx(0.2)
    assert speed_for_distance(0.0, 0.5, 0.8) == 0.0
    assert speed_for_distance(0.05, 0.5, 0.8, v_min=0.1) == pytest.approx(0.1)
    with pytest.raises(ValueError):
        speed_for_distance(1.0, 0.0, 0.8)


def test_velocity_points_to_target_and_respects_limit():
    vx, vy = velocity_towards((0.0, 0.0), (3.0, 4.0), 0.5, 0.8)
    assert math.hypot(vx, vy) == pytest.approx(0.5)
    assert vx / vy == pytest.approx(0.75)
    assert velocity_towards((1.0, 1.0), (1.0, 1.0), 0.5, 0.8) == (0.0, 0.0)


def test_next_waypoint_index_advances_only_near_points():
    path = [(1.0, 0.0), (2.0, 0.0), (5.0, 0.0)]
    assert next_waypoint_index((0.9, 0.0), path, 0, 0.3) == 1
    assert next_waypoint_index((0.0, 0.0), path, 0, 0.3) == 0
    assert next_waypoint_index((4.9, 0.0), path, 2, 0.3) == 2


def test_limit_speed():
    assert limit_speed((0.3, 0.4), 0.5) == pytest.approx((0.3, 0.4))
    assert math.hypot(*limit_speed((3.0, 4.0), 0.5)) == pytest.approx(0.5)
    assert limit_speed((0.0, 0.0), 0.5) == (0.0, 0.0)


def test_path_blocked_reports_first_blocked_index():
    points = [(0, 0), (1, 0), (2, 0), (3, 0)]
    assert path_blocked(lambda p: p[0] != 2, points, 0) == 2
    assert path_blocked(lambda p: True, points, 0) is None
    assert path_blocked(lambda p: p[0] != 1, points, 2) is None
