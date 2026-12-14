import math
import time
from typing import List, Optional

import rclpy
from geometry_msgs.msg import PoseStamped, TwistStamped
from nav_msgs.msg import Odometry, Path
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from std_msgs.msg import String

from ..core.follower import limit_speed, next_waypoint_index, velocity_towards
from ..core.route import target_error
from . import common


class FollowerNode(Node):
    PERIOD = 0.05
    SWITCH_DISTANCE = 0.25

    def __init__(self):
        super().__init__("paz_follower")
        self.config = common.load_config(self)
        self.position = None
        self.goal = None
        self.path: List[tuple] = []
        self.index = 0
        self.active = False
        self.hold = True
        self.reached_since: Optional[float] = None
        self.reported = False

        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                             reliability=ReliabilityPolicy.RELIABLE)
        self.create_subscription(Odometry, "/odometry", self.on_odometry, 10)
        self.create_subscription(Path, common.PATH_TOPIC, self.on_path, latched)
        self.create_subscription(PoseStamped, common.GOAL_TOPIC, self.on_goal, latched)
        self.create_subscription(String, common.CONTROL_TOPIC, self.on_control, 10)
        self.velocity_publisher = self.create_publisher(TwistStamped, "/ap/v1/cmd_vel", 10)
        self.event_publisher = self.create_publisher(String, common.EVENT_TOPIC, 10)
        self.create_timer(self.PERIOD, self.step)

    def on_odometry(self, message: Odometry) -> None:
        position = message.pose.pose.position
        self.position = (position.x, position.y)

    def on_goal(self, message: PoseStamped) -> None:
        self.goal = (message.pose.position.x, message.pose.position.y)
        self.path = []
        self.index = 0
        self.reached_since = None
        self.reported = False

    def on_path(self, message: Path) -> None:
        self.path = [(pose.pose.position.x, pose.pose.position.y) for pose in message.poses]
        self.index = 1 if len(self.path) > 1 else 0
        self.reached_since = None

    def on_control(self, message: String) -> None:
        command = message.data
        if command == "hold":
            self.hold = True
        elif command == "resume":
            self.hold = False
        elif command == "stop":
            self.hold = True
            self.active = False
        elif command == "start":
            self.active = True
            self.hold = False

    def publish_velocity(self, vx: float, vy: float) -> None:
        message = TwistStamped()
        message.header.frame_id = "map"
        message.header.stamp = self.get_clock().now().to_msg()
        message.twist.linear.x = float(vx)
        message.twist.linear.y = float(vy)
        self.velocity_publisher.publish(message)

    def step(self) -> None:
        if not self.active or self.position is None:
            return
        if self.hold or not self.path or self.goal is None:
            self.publish_velocity(0.0, 0.0)
            return
        error = target_error(self.position, self.goal)
        if error <= self.config.tolerance:
            self.publish_velocity(0.0, 0.0)
            self.confirm_reached(error)
            return
        self.reached_since = None
        self.index = next_waypoint_index(self.position, self.path, self.index, self.SWITCH_DISTANCE)
        target = self.path[self.index]
        vx, vy = velocity_towards(self.position, target, self.config.max_speed,
                                  self.config.speed_gain, self.config.min_speed)
        final_distance = math.hypot(self.goal[0] - self.position[0], self.goal[1] - self.position[1])
        if self.index == len(self.path) - 1:
            vx, vy = velocity_towards(self.position, self.goal, self.config.max_speed,
                                      self.config.speed_gain, self.config.min_speed)
        vx, vy = limit_speed((vx, vy), self.config.max_speed)
        self.publish_velocity(vx, vy)

    def confirm_reached(self, error: float) -> None:
        now = time.monotonic()
        if self.reached_since is None:
            self.reached_since = now
            return
        if now - self.reached_since >= self.config.hold_time and not self.reported:
            self.reported = True
            self.event_publisher.publish(common.event_message(
                "waypoint_reached", error=error, x=self.position[0], y=self.position[1]))


def main(args=None):
    rclpy.init(args=args)
    node = FollowerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
