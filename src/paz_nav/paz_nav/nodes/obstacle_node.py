import math
import random
import subprocess
import time
from typing import List, Optional

import rclpy
from nav_msgs.msg import Odometry, Path
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from std_msgs.msg import String

from . import common

SDF_TEMPLATE = (
    '<sdf version="1.9"><model name="{name}"><static>true</static><link name="link">'
    '<collision name="collision"><geometry><box><size>{size} {size} {height}</size></box></geometry></collision>'
    '<visual name="visual"><geometry><box><size>{size} {size} {height}</size></box></geometry>'
    '<material><ambient>0.8 0.1 0.1 1</ambient><diffuse>0.8 0.1 0.1 1</diffuse></material></visual>'
    '</link></model></sdf>'
)


class ObstacleNode(Node):
    def __init__(self):
        super().__init__("paz_obstacle")
        self.declare_parameter("mode", "none")
        self.declare_parameter("world", "maze")
        self.declare_parameter("x", 0.0)
        self.declare_parameter("y", 0.0)
        self.declare_parameter("size", 0.4)
        self.declare_parameter("height", 2.0)
        self.declare_parameter("trigger_waypoint", 1)
        self.declare_parameter("delay", 3.0)
        self.declare_parameter("seed", 1)
        self.declare_parameter("min_ahead", 1.5)
        self.declare_parameter("max_ahead", 2.5)
        self.mode = self.get_parameter("mode").value
        self.world = self.get_parameter("world").value
        self.size = float(self.get_parameter("size").value)
        self.height = float(self.get_parameter("height").value)
        self.random = random.Random(int(self.get_parameter("seed").value))
        self.ahead = self.random.uniform(float(self.get_parameter("min_ahead").value),
                                         float(self.get_parameter("max_ahead").value))
        self.trigger_waypoint = int(self.get_parameter("trigger_waypoint").value)
        self.delay = float(self.get_parameter("delay").value)
        self.position = None
        self.path: List[tuple] = []
        self.spawned = 0
        self.placed: List[tuple] = []
        self.dynamic_done = False
        self.follow_since: Optional[float] = None
        self.reached = 0
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                             reliability=ReliabilityPolicy.RELIABLE)
        self.create_subscription(Odometry, "/odometry", self.on_odometry, 10)
        self.create_subscription(Path, common.PATH_TOPIC, self.on_path, latched)
        self.create_subscription(String, common.STATE_TOPIC, self.on_state, latched)
        self.create_subscription(String, common.EVENT_TOPIC, self.on_event, 20)
        self.event_publisher = self.create_publisher(String, common.EVENT_TOPIC, 10)
        self.create_timer(0.5, self.tick)
        self.static_done = False
        if self.mode in ("static", "both"):
            self.create_timer(0.3, self.spawn_static_once)

    def on_odometry(self, message: Odometry) -> None:
        position = message.pose.pose.position
        self.position = (position.x, position.y)

    def on_path(self, message: Path) -> None:
        self.path = [(pose.pose.position.x, pose.pose.position.y) for pose in message.poses]

    def on_state(self, message: String) -> None:
        if message.data == "FOLLOW":
            if self.follow_since is None and self.reached >= self.trigger_waypoint:
                self.follow_since = time.monotonic()
        else:
            self.follow_since = None

    def on_event(self, message: String) -> None:
        if common.parse_event(message).get("type") == "waypoint_reached":
            self.reached += 1

    def spawn(self, x: float, y: float, z: float = 1.0) -> bool:
        self.spawned += 1
        name = "paz_obstacle_%d" % self.spawned
        sdf = SDF_TEMPLATE.format(name=name, size=self.size, height=self.height).replace('"', '\\"')
        request = 'sdf: "%s", pose: {position: {x: %.3f, y: %.3f, z: %.3f}}' % (sdf, x, y, z)
        command = ["gz", "service", "-s", "/world/%s/create" % self.world, "--reqtype", "gz.msgs.EntityFactory",
                   "--reptype", "gz.msgs.Boolean", "--timeout", "3000", "--req", request]
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired) as error:
            self.get_logger().error("Не вдалося створити перешкоду: %s" % error)
            return False
        ok = "true" in result.stdout.lower()
        self.get_logger().info("Перешкода %s у (%.2f; %.2f): %s" % (name, x, y, "створено" if ok else result.stdout.strip()))
        if ok:
            self.placed.append((x, y))
            self.event_publisher.publish(common.event_message("obstacle_spawned", x=x, y=y, name=name))
        return ok

    def spawn_static_once(self) -> None:
        if self.static_done:
            return
        self.static_done = True
        self.spawn(float(self.get_parameter("x").value), float(self.get_parameter("y").value))

    def point_ahead(self):
        if self.position is None or len(self.path) < 2:
            return None
        nearest = min(range(len(self.path)),
                      key=lambda i: math.hypot(self.path[i][0] - self.position[0], self.path[i][1] - self.position[1]))
        remaining = self.ahead
        px, py = self.position
        for target in self.path[nearest + 1:]:
            distance = math.hypot(target[0] - px, target[1] - py)
            if distance >= remaining and distance > 1e-6:
                t = remaining / distance
                return px + (target[0] - px) * t, py + (target[1] - py) * t
            remaining -= distance
            px, py = target
        return None

    def tick(self) -> None:
        if self.mode not in ("dynamic", "both") or self.dynamic_done or self.follow_since is None:
            return
        if time.monotonic() - self.follow_since < self.delay:
            return
        point = self.point_ahead()
        if point is None or self.position is None:
            return
        if math.hypot(point[0] - self.position[0], point[1] - self.position[1]) < 0.8 * self.ahead:
            return
        for placed in self.placed:
            if math.hypot(point[0] - placed[0], point[1] - placed[1]) < 1.0:
                return
        self.dynamic_done = True
        self.spawn(point[0], point[1])


def main(args=None):
    rclpy.init(args=args)
    node = ObstacleNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
