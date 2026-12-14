import os
import sys
import time
from typing import Optional

import rclpy
from ardupilot_msgs.msg import Status
from ardupilot_msgs.srv import ArmMotors, ModeSwitch, Takeoff
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import OccupancyGrid, Odometry
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Empty, String
from std_srvs.srv import Trigger

from ..core.mission import MissionLogic, State
from ..core.route import absolute_targets
from . import common

GUIDED_MODE = 4
LAND_MODE = 9


class MissionNode(Node):
    def __init__(self):
        super().__init__("paz_mission")
        self.config = common.load_config(self)
        self.logic = MissionLogic(len(self.config.route_offsets), self.config.max_replans)
        self.targets = None
        self.position = None
        self.altitude = 0.0
        self.status: Optional[Status] = None
        self.have_scan = False
        self.have_map = False
        self.busy = False
        self.step = "guided"
        self.prearm_ok = False
        self.state_entered = time.monotonic()
        self.mission_started: Optional[float] = None
        self.last_replan_request = 0.0
        self.goal_published = False
        self.land_requested = False
        self.exit_at: Optional[float] = None

        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                             reliability=ReliabilityPolicy.RELIABLE)
        map_qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                             reliability=ReliabilityPolicy.RELIABLE)
        self.create_subscription(Odometry, "/odometry", self.on_odometry, 10)
        self.create_subscription(Status, "/ap/v1/status", self.on_status, 10)
        self.create_subscription(LaserScan, "/scan", self.on_scan, 10)
        self.create_subscription(OccupancyGrid, "/map", self.on_map, map_qos)
        self.create_subscription(String, common.EVENT_TOPIC, self.on_event, 20)
        self.goal_publisher = self.create_publisher(PoseStamped, common.GOAL_TOPIC, latched)
        self.control_publisher = self.create_publisher(String, common.CONTROL_TOPIC, 10)
        self.state_publisher = self.create_publisher(String, common.STATE_TOPIC, latched)
        self.event_publisher = self.create_publisher(String, common.EVENT_TOPIC, 10)
        self.replan_publisher = self.create_publisher(Empty, common.REPLAN_TOPIC, 10)
        self.prearm_client = self.create_client(Trigger, "/ap/v1/prearm_check")
        self.mode_client = self.create_client(ModeSwitch, "/ap/v1/mode_switch")
        self.arm_client = self.create_client(ArmMotors, "/ap/v1/arm_motors")
        self.takeoff_client = self.create_client(Takeoff, "/ap/v1/experimental/takeoff")
        self.create_timer(0.2, self.loop)
        self.log_state()

    def on_odometry(self, message: Odometry) -> None:
        position = message.pose.pose.position
        self.position = (position.x, position.y)
        self.altitude = position.z
        if self.targets is None:
            self.targets = absolute_targets(self.position, self.config.route_offsets,
                                            self.config.sign_x, self.config.sign_y)
            self.get_logger().info("Старт (%.2f; %.2f), цілі: %s" % (
                self.position[0], self.position[1],
                ", ".join("(%.2f; %.2f)" % t for t in self.targets)))

    def on_status(self, message: Status) -> None:
        self.status = message

    def on_scan(self, _message: LaserScan) -> None:
        self.have_scan = True

    def on_map(self, _message: OccupancyGrid) -> None:
        self.have_map = True

    def log_state(self) -> None:
        self.state_entered = time.monotonic()
        self.goal_published = False
        self.state_publisher.publish(String(data=self.logic.state.value))
        self.get_logger().info("Стан місії: %s (точка %d/%d)" % (
            self.logic.state.value, min(self.logic.index + 1, self.logic.waypoint_count),
            self.logic.waypoint_count))

    def services_ready(self) -> bool:
        return all(c.service_is_ready() for c in (
            self.prearm_client, self.mode_client, self.arm_client, self.takeoff_client))

    def call(self, client, request, callback) -> None:
        self.busy = True
        future = client.call_async(request)
        future.add_done_callback(callback)

    def abort(self, reason: str) -> None:
        if self.logic.finished and self.exit_at is not None:
            return
        self.get_logger().error("Безпечне завершення: %s" % reason)
        if not self.logic.finished:
            self.logic.abort(reason)
        self.control_publisher.publish(String(data="hold"))
        self.event_publisher.publish(common.event_message("mission_failed", reason=reason))
        self.log_state()
        self.land_requested = False
        self.exit_at = time.monotonic() + 25.0

    def loop(self) -> None:
        now = time.monotonic()
        if self.exit_at is not None and now >= self.exit_at:
            self.get_logger().info("Місію завершено, вихід")
            sys.stdout.flush()
            sys.stderr.flush()
            os._exit(0)
        if self.logic.finished:
            self.finish_landing()
            return
        if self.mission_started and now - self.mission_started > self.config.mission_timeout:
            self.abort("перевищено час місії")
            return
        if self.status is not None and self.mission_started and not self.status.armed \
                and self.logic.state in (State.PLAN, State.FOLLOW, State.WAIT_REPLAN):
            self.abort("неочікуване роззброєння дрона")
            return
        state = self.logic.state
        if state is State.INIT:
            self.logic.start()
            self.log_state()
        elif state is State.WAIT_READY:
            self.wait_ready()
        elif state is State.TAKEOFF:
            self.take_off(now)
        elif state is State.PLAN:
            self.plan(now)
        elif state is State.FOLLOW:
            self.follow(now)
        elif state is State.WAIT_REPLAN:
            self.wait_replan(now)
        elif state is State.LAND:
            self.land()

    def wait_ready(self) -> None:
        if self.busy or self.targets is None or not (self.have_scan and self.have_map) or self.status is None:
            return
        if not self.services_ready():
            return
        if not self.prearm_ok:
            self.call(self.prearm_client, Trigger.Request(), self.on_prearm)
            return
        self.logic.on_ready()
        self.mission_started = time.monotonic()
        self.event_publisher.publish(common.event_message(
            "mission_started", start=list(self.position), targets=[list(point) for point in self.targets]))
        self.step = "guided"
        self.log_state()

    def on_prearm(self, future) -> None:
        self.busy = False
        try:
            self.prearm_ok = bool(future.result().success)
        except Exception as error:
            self.get_logger().warn("prearm: %s" % error)
            self.prearm_ok = False

    def take_off(self, now: float) -> None:
        if now - self.state_entered > self.config.takeoff_timeout:
            self.abort("перевищено час зльоту")
            return
        if self.busy:
            return
        if self.step == "guided":
            request = ModeSwitch.Request()
            request.mode = GUIDED_MODE
            self.call(self.mode_client, request, self.on_guided)
        elif self.step == "arm":
            request = ArmMotors.Request()
            request.arm = True
            self.call(self.arm_client, request, self.on_arm)
        elif self.step == "takeoff":
            request = Takeoff.Request()
            request.alt = float(self.config.takeoff_altitude)
            self.call(self.takeoff_client, request, self.on_takeoff)
        elif self.step == "climb":
            if self.altitude >= self.config.takeoff_altitude - 0.2:
                self.control_publisher.publish(String(data="start"))
                self.logic.on_takeoff_done()
                self.log_state()

    def on_guided(self, future) -> None:
        self.busy = False
        try:
            response = future.result()
            ok = response.status and response.curr_mode == GUIDED_MODE
        except Exception:
            ok = False
        if ok:
            self.step = "arm"
        else:
            self.abort("не вдалося перейти в GUIDED")

    def on_arm(self, future) -> None:
        self.busy = False
        try:
            ok = bool(future.result().result)
        except Exception:
            ok = False
        if ok:
            self.step = "takeoff"
        else:
            self.abort("відмова arm двигунів")

    def on_takeoff(self, future) -> None:
        self.busy = False
        try:
            ok = bool(future.result().status)
        except Exception:
            ok = False
        if ok:
            self.step = "climb"
        else:
            self.abort("відмова команди зльоту")

    def current_goal(self) -> PoseStamped:
        x, y = self.targets[self.logic.index]
        message = PoseStamped()
        message.header.frame_id = "map"
        message.header.stamp = self.get_clock().now().to_msg()
        message.pose.position.x = float(x)
        message.pose.position.y = float(y)
        return message

    def plan(self, now: float) -> None:
        if not self.goal_published:
            self.goal_publisher.publish(self.current_goal())
            self.goal_published = True
            self.state_entered = now
            return
        if now - self.state_entered > self.config.segment_timeout:
            self.abort("перевищено час ділянки")

    def follow(self, now: float) -> None:
        if now - self.state_entered > self.config.segment_timeout:
            self.abort("перевищено час ділянки")

    def wait_replan(self, now: float) -> None:
        if now - self.state_entered > self.config.replan_timeout:
            self.abort("маршрут не перебудовано вчасно")
            return
        if now - self.state_entered < self.config.replan_settle:
            return
        if now - self.last_replan_request > 3.0:
            self.last_replan_request = now
            self.replan_publisher.publish(Empty())

    def on_event(self, message: String) -> None:
        event = common.parse_event(message)
        kind = event.get("type")
        state = self.logic.state
        if kind == "plan_ready" and state in (State.PLAN, State.WAIT_REPLAN):
            self.logic.on_plan_result(True)
            self.control_publisher.publish(String(data="resume"))
            self.log_state()
        elif kind == "plan_failed" and state in (State.PLAN, State.WAIT_REPLAN):
            self.abort("шлях не знайдено: %s" % event.get("reason", ""))
        elif kind == "waypoint_reached" and state is State.FOLLOW:
            self.logic.on_waypoint_reached()
            self.log_state()
        elif kind in ("path_blocked", "obstacle_stop", "critical_distance") and state is State.FOLLOW:
            self.control_publisher.publish(String(data="hold"))
            self.logic.on_blocked()
            self.last_replan_request = 0.0
            self.log_state()
            if self.logic.finished:
                self.abort(self.logic.reason or "перевищено кількість перебудов")
        elif kind == "sensor_timeout" and state not in (State.DONE, State.SAFE_STATE, State.INIT):
            self.abort("втрата даних сенсорів")

    def land(self) -> None:
        if self.busy:
            return
        if not self.land_requested:
            self.control_publisher.publish(String(data="stop"))
            request = ModeSwitch.Request()
            request.mode = LAND_MODE
            self.land_requested = True
            self.call(self.mode_client, request, self.on_land_mode)
            return
        flying = self.status.flying if self.status is not None else True
        if (not flying) or self.altitude < 0.12:
            self.logic.on_landed()
            self.log_state()
            self.event_publisher.publish(common.event_message("mission_done"))
            self.exit_at = time.monotonic() + 4.0

    def on_land_mode(self, future) -> None:
        self.busy = False
        try:
            ok = future.result().status
        except Exception:
            ok = False
        if not ok:
            self.get_logger().error("Не вдалося увімкнути LAND")

    def finish_landing(self) -> None:
        if self.logic.state is State.SAFE_STATE and not self.land_requested and not self.busy \
                and self.mode_client.service_is_ready():
            request = ModeSwitch.Request()
            request.mode = LAND_MODE
            self.land_requested = True
            self.call(self.mode_client, request, self.on_land_mode)


def main(args=None):
    rclpy.init(args=args)
    node = MissionNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(0)
