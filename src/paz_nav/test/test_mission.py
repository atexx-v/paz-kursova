import pytest

from paz_nav.core.mission import MissionLogic, State


def run_to_follow(mission):
    mission.start()
    mission.on_ready()
    mission.on_takeoff_done()
    mission.on_plan_result(True)


def test_happy_path_visits_every_waypoint_then_lands():
    mission = MissionLogic(5)
    run_to_follow(mission)
    assert mission.state is State.FOLLOW
    for _ in range(4):
        assert mission.on_waypoint_reached() is State.PLAN
        mission.on_plan_result(True)
    assert mission.on_waypoint_reached() is State.LAND
    assert mission.on_landed() is State.DONE
    assert mission.finished and mission.index == 5


def test_blocked_path_triggers_replan_and_continues():
    mission = MissionLogic(5)
    run_to_follow(mission)
    assert mission.on_blocked() is State.WAIT_REPLAN
    assert mission.on_plan_result(True) is State.FOLLOW
    assert mission.replans == 1


def test_failed_plan_goes_to_safe_state_with_reason():
    mission = MissionLogic(5)
    mission.start()
    mission.on_ready()
    mission.on_takeoff_done()
    assert mission.on_plan_result(False) is State.SAFE_STATE
    assert "не знайдено" in mission.reason


def test_too_many_replans_abort():
    mission = MissionLogic(5, max_replans=2)
    run_to_follow(mission)
    for _ in range(2):
        mission.on_blocked()
        mission.on_plan_result(True)
    assert mission.on_blocked() is State.SAFE_STATE


def test_terminal_state_is_final():
    mission = MissionLogic(5)
    mission.start()
    mission.abort("помилка")
    assert mission.on_ready() is State.SAFE_STATE
    assert mission.abort("ще раз") is State.SAFE_STATE
    assert mission.reason == "помилка"


def test_events_in_wrong_state_are_ignored():
    mission = MissionLogic(5)
    assert mission.on_ready() is State.INIT
    assert mission.on_takeoff_done() is State.INIT
    assert mission.on_waypoint_reached() is State.INIT
    assert mission.on_blocked() is State.INIT
    assert mission.on_landed() is State.INIT
    assert mission.on_plan_result(True) is State.INIT
    assert mission.start() is State.WAIT_READY
    assert mission.start() is State.WAIT_READY


def test_history_records_transitions():
    mission = MissionLogic(5)
    run_to_follow(mission)
    assert mission.history == [State.INIT, State.WAIT_READY, State.TAKEOFF, State.PLAN, State.FOLLOW]


def test_waypoint_count_validated():
    with pytest.raises(ValueError):
        MissionLogic(3)
