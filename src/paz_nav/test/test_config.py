import pytest

from paz_nav.core.config import config_from_dict

ROUTE = [[4.6, -1.4], [6.4, -0.4], [8.2, 0.5], [7.0, 1.4], [4.6, 0.8]]


def base(**extra):
    data = {"route_offsets": ROUTE}
    data.update(extra)
    return data


def test_valid_config_builds_planner_config():
    config = config_from_dict(base(safe_offset=0.6, max_speed=0.5, tolerance=0.2))
    planner = config.planner_config()
    assert planner.neighbors == 8 and planner.heuristic == "diagonal" and planner.weight == 1.0
    assert config.route_offsets[0] == (4.6, -1.4)


@pytest.mark.parametrize("extra", [
    {"safe_offset": 0.2}, {"max_speed": 0.2}, {"max_speed": 1.5}, {"tolerance": 0.0},
    {"smoothing": "fast"}, {"heuristic": "chebyshev"}, {"neighbors": 6}])
def test_invalid_values_rejected(extra):
    with pytest.raises(ValueError):
        config_from_dict(base(**extra))


def test_route_required_and_minimum_length():
    with pytest.raises(ValueError):
        config_from_dict({})
    with pytest.raises(ValueError):
        config_from_dict({"route_offsets": ROUTE[:3]})
