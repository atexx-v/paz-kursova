import math

import pytest

from paz_nav.core.metrics import RunMetrics, travelled_distance, valid_lidar_minimum


def test_travelled_distance():
    assert travelled_distance([(0, 0), (3, 4), (3, 6)]) == pytest.approx(7.0)
    assert travelled_distance([(1, 1)]) == 0.0


def test_valid_lidar_minimum_filters_invalid_values():
    ranges = [math.inf, math.nan, 0.05, 0.8, 1.4, 20.0]
    assert valid_lidar_minimum(ranges, 0.1, 10.0) == pytest.approx(0.8)
    assert valid_lidar_minimum([math.inf, 0.01], 0.1, 10.0) is None
    assert valid_lidar_minimum([], 0.1, 10.0) is None


def test_run_metrics_accumulate_and_summarize():
    metrics = RunMetrics(parameter_name="tolerance", parameter_value=0.2)
    metrics.add_planning(5.0, 12.0, 100, 3, 4, 2, first=True)
    metrics.add_planning(2.5, 8.0, 40, 1, 1, 1, first=False)
    metrics.update_min_lidar(None)
    metrics.update_min_lidar(0.9)
    metrics.update_min_lidar(0.7)
    metrics.update_min_lidar(1.2)
    metrics.waypoint_errors_m.extend([0.1, 0.2])
    summary = metrics.summary()
    assert summary["planned_length_m"] == pytest.approx(5.0)
    assert summary["replans"] == 1
    assert summary["planning_time_ms"] == pytest.approx(20.0)
    assert summary["expanded_cells"] == 140
    assert summary["orthogonal_moves"] == 3 and summary["diagonal_moves"] == 4
    assert summary["turns"] == 2
    assert summary["min_lidar_m"] == pytest.approx(0.7)
    assert summary["max_waypoint_error_m"] == pytest.approx(0.2)
    assert summary["mean_waypoint_error_m"] == pytest.approx(0.15)


def test_empty_summary_has_no_errors():
    summary = RunMetrics().summary()
    assert summary["max_waypoint_error_m"] is None and summary["mean_waypoint_error_m"] is None
