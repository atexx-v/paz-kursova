from enum import Enum
from typing import List, Optional


class State(Enum):
    INIT = "INIT"
    WAIT_READY = "WAIT_READY"
    TAKEOFF = "TAKEOFF"
    PLAN = "PLAN"
    FOLLOW = "FOLLOW"
    WAIT_REPLAN = "WAIT_REPLAN"
    LAND = "LAND"
    DONE = "DONE"
    SAFE_STATE = "SAFE_STATE"


TERMINAL_STATES = (State.DONE, State.SAFE_STATE)


class MissionLogic:
    def __init__(self, waypoint_count: int, max_replans: int = 10):
        if waypoint_count < 4:
            raise ValueError("маршрут має містити щонайменше чотири контрольні точки")
        self.waypoint_count = waypoint_count
        self.max_replans = max_replans
        self.state = State.INIT
        self.index = 0
        self.replans = 0
        self.reason: Optional[str] = None
        self.history: List[State] = [State.INIT]

    def _go(self, state: State) -> State:
        if self.state in TERMINAL_STATES:
            return self.state
        self.state = state
        self.history.append(state)
        return state

    @property
    def finished(self) -> bool:
        return self.state in TERMINAL_STATES

    def start(self) -> State:
        if self.state is State.INIT:
            return self._go(State.WAIT_READY)
        return self.state

    def on_ready(self) -> State:
        if self.state is State.WAIT_READY:
            return self._go(State.TAKEOFF)
        return self.state

    def on_takeoff_done(self) -> State:
        if self.state is State.TAKEOFF:
            return self._go(State.PLAN)
        return self.state

    def on_plan_result(self, found: bool) -> State:
        if self.state not in (State.PLAN, State.WAIT_REPLAN):
            return self.state
        if found:
            return self._go(State.FOLLOW)
        return self.abort("шлях до точки %d не знайдено" % (self.index + 1))

    def on_waypoint_reached(self) -> State:
        if self.state is not State.FOLLOW:
            return self.state
        self.index += 1
        if self.index >= self.waypoint_count:
            return self._go(State.LAND)
        return self._go(State.PLAN)

    def on_blocked(self) -> State:
        if self.state is not State.FOLLOW:
            return self.state
        self.replans += 1
        if self.replans > self.max_replans:
            return self.abort("перевищено кількість перебудов маршруту")
        return self._go(State.WAIT_REPLAN)

    def on_landed(self) -> State:
        if self.state is State.LAND:
            return self._go(State.DONE)
        return self.state

    def abort(self, reason: str) -> State:
        if self.state in TERMINAL_STATES:
            return self.state
        self.reason = reason
        return self._go(State.SAFE_STATE)
