import math
import time
from typing import Optional

import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Float32, String

from ..core.metrics import valid_lidar_minimum
from . import common


class SafetyNode(Node):
    SENSOR_TIMEOUT = 2.0
    FRONT_HALF_ANGLE = math.radians(60.0)

    def __init__(self):
        super().__init__("paz_safety")
        self.config = common.load_config(self)
        self.last_scan = None
        self.last_odometry = None
        self.velocity = (0.0, 0.0)
        self.position = None
        self.stopped = False
        self.sensor_lost = False
        self.create_subscription(LaserScan, "/scan", self.on_scan, 10)
        self.create_subscription(Odometry, "/odometry", self.on_odometry, 10)
        self.distance_publisher = self.create_publisher(Float32, common.MIN_DISTANCE_TOPIC, 10)
        self.control_publisher = self.create_publisher(String, common.CONTROL_TOPIC, 10)
        self.event_publisher = self.create_publisher(String, common.EVENT_TOPIC, 10)
        self.create_timer(0.5, self.check_sensors)

    def on_odometry(self, message: Odometry) -> None:
        self.last_odometry = time.monotonic()
        position = message.pose.pose.position
        self.position = (position.x, position.y)
        twist = message.twist.twist.linear
        self.velocity = (twist.x, twist.y)

    def sector_minimum(self, message: LaserScan) -> Optional[float]:
        speed = math.hypot(*self.velocity)
        if speed < 0.05:
            return valid_lidar_minimum(list(message.ranges), message.range_min, message.range_max)
        heading = math.atan2(self.velocity[1], self.velocity[0])
        selected = []
        for index, value in enumerate(message.ranges):
            angle = message.angle_min + index * message.angle_increment
            delta = math.atan2(math.sin(angle - heading), math.cos(angle - heading))
            if abs(delta) <= self.FRONT_HALF_ANGLE:
                selected.append(value)
        return valid_lidar_minimum(selected, message.range_min, message.range_max)

    def on_scan(self, message: LaserScan) -> None:
        self.last_scan = time.monotonic()
        self.sensor_lost = False
        overall = valid_lidar_minimum(list(message.ranges), message.range_min, message.range_max)
        if overall is not None:
            self.distance_publisher.publish(Float32(data=float(overall)))
        front = self.sector_minimum(message)
        if front is None:
            return
        if front < self.config.critical_distance:
            self.event_publisher.publish(common.event_message("critical_distance", distance=front))
            self.control_publisher.publish(String(data="hold"))
        elif front < self.config.stop_distance and not self.stopped:
            self.stopped = True
            self.control_publisher.publish(String(data="hold"))
            self.event_publisher.publish(common.event_message("obstacle_stop", distance=front))
        elif front >= self.config.stop_distance + 0.1:
            self.stopped = False

    def check_sensors(self) -> None:
        if self.last_scan is None or self.last_odometry is None:
            return
        now = time.monotonic()
        if (now - self.last_scan > self.SENSOR_TIMEOUT or now - self.last_odometry > self.SENSOR_TIMEOUT) \
                and not self.sensor_lost:
            self.sensor_lost = True
            self.control_publisher.publish(String(data="hold"))
            self.event_publisher.publish(common.event_message("sensor_timeout"))


def main(args=None):
    rclpy.init(args=args)
    node = SafetyNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
