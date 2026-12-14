import csv
import json
import os
import time
from typing import List, Optional

import rclpy
from nav_msgs.msg import OccupancyGrid, Odometry, Path
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from std_msgs.msg import Float32, String

from ..core.metrics import RunMetrics, travelled_distance
from . import common


class LoggerNode(Node):
    def __init__(self):
        super().__init__("paz_logger")
        self.config = common.load_config(self)
        self.declare_parameter("output_dir", "runs/manual")
        self.declare_parameter("scenario", "T2")
        self.declare_parameter("parameter_name", "tolerance")
        self.output_dir = self.get_parameter("output_dir").value
        self.scenario = self.get_parameter("scenario").value
        os.makedirs(self.output_dir, exist_ok=True)
        self.started = time.monotonic()
        self.takeoff_time: Optional[float] = None
        self.landed_time: Optional[float] = None
        self.positions: List[tuple] = []
        self.trajectory = open(os.path.join(self.output_dir, "trajectory.csv"), "w", newline="", encoding="utf-8")
        self.writer = csv.writer(self.trajectory)
        self.writer.writerow(["t", "x", "y", "z"])
        self.events = open(os.path.join(self.output_dir, "events.log"), "w", encoding="utf-8")
        name = self.get_parameter("parameter_name").value
        value = getattr(self.config, name, 0.0)
        self.metrics = RunMetrics(parameter_name=name, parameter_value=float(value) if isinstance(value, float) else 0.0)
        self.finished = False
        self.last_sample = 0.0
        self.start_point = None
        self.targets: List[list] = []
        self.obstacles: List[list] = []
        self.paths: List[dict] = []
        self.last_map: Optional[OccupancyGrid] = None
        transient = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                               reliability=ReliabilityPolicy.RELIABLE)
        self.create_subscription(OccupancyGrid, "/map", self.on_map, transient)
        self.create_subscription(Path, common.PATH_TOPIC, self.on_path, transient)
        self.create_subscription(Odometry, "/odometry", self.on_odometry, 10)
        self.create_subscription(String, common.EVENT_TOPIC, self.on_event, 50)
        self.create_subscription(String, common.STATE_TOPIC, self.on_state, 10)
        self.create_subscription(Float32, common.MIN_DISTANCE_TOPIC, self.on_distance, 10)

    def elapsed(self) -> float:
        return time.monotonic() - self.started

    def write_event(self, text: str) -> None:
        self.events.write("%.2f %s\n" % (self.elapsed(), text))
        self.events.flush()

    def on_odometry(self, message: Odometry) -> None:
        position = message.pose.pose.position
        now = self.elapsed()
        if now - self.last_sample >= 0.1:
            self.last_sample = now
            self.writer.writerow(["%.2f" % now, "%.3f" % position.x, "%.3f" % position.y, "%.3f" % position.z])
            if self.takeoff_time is not None and self.landed_time is None:
                self.positions.append((position.x, position.y))

    def on_map(self, message: OccupancyGrid) -> None:
        self.last_map = message

    def on_path(self, message: Path) -> None:
        points = [[pose.pose.position.x, pose.pose.position.y] for pose in message.poses]
        self.paths.append({"t": round(self.elapsed(), 2), "points": points})

    def on_state(self, message: String) -> None:
        self.write_event("state " + message.data)
        if message.data == "TAKEOFF" and self.takeoff_time is None:
            self.takeoff_time = self.elapsed()

    def on_distance(self, message: Float32) -> None:
        if self.takeoff_time is not None and self.landed_time is None:
            self.metrics.update_min_lidar(float(message.data))

    def on_event(self, message: String) -> None:
        event = common.parse_event(message)
        self.write_event(json.dumps(event, ensure_ascii=False))
        kind = event.get("type")
        if kind == "mission_started":
            self.start_point = event["start"]
            self.targets = event["targets"]
        elif kind == "obstacle_spawned":
            self.obstacles.append([event["x"], event["y"], self.elapsed()])
        elif kind == "plan_ready":
            self.metrics.add_planning(event["length"], event["time_ms"], event["expanded"], event["orthogonal"],
                                      event["diagonal"], event["turns"], bool(event.get("first")))
        elif kind == "waypoint_reached":
            self.metrics.waypoint_errors_m.append(float(event["error"]))
        elif kind == "mission_done":
            self.landed_time = self.elapsed()
            self.metrics.success = len(self.metrics.waypoint_errors_m) >= len(self.config.route_offsets)
            self.finish()
        elif kind == "mission_failed":
            self.landed_time = self.elapsed()
            self.metrics.success = False
            self.finish()

    def finish(self) -> None:
        if self.finished:
            return
        self.finished = True
        self.metrics.travelled_m = travelled_distance(self.positions)
        start = self.takeoff_time if self.takeoff_time is not None else 0.0
        self.metrics.mission_time_s = (self.landed_time or self.elapsed()) - start
        summary = self.metrics.summary()
        summary["scenario"] = self.scenario
        summary["tolerance"] = self.config.tolerance
        summary["safe_offset"] = self.config.safe_offset
        summary["max_speed"] = self.config.max_speed
        summary["start"] = self.start_point
        summary["targets"] = self.targets
        summary["obstacles"] = self.obstacles
        with open(os.path.join(self.output_dir, "metrics.json"), "w", encoding="utf-8") as stream:
            json.dump(summary, stream, ensure_ascii=False, indent=2)
        self.trajectory.flush()
        with open(os.path.join(self.output_dir, "paths.json"), "w", encoding="utf-8") as stream:
            json.dump(self.paths, stream)
        if self.last_map is not None:
            info = self.last_map.info
            with open(os.path.join(self.output_dir, "map.json"), "w", encoding="utf-8") as stream:
                json.dump({"width": info.width, "height": info.height, "resolution": info.resolution,
                           "origin_x": info.origin.position.x, "origin_y": info.origin.position.y,
                           "data": list(self.last_map.data)}, stream)
        self.get_logger().info("Метрики записано: %s" % self.output_dir)

    def destroy_node(self):
        self.trajectory.close()
        self.events.close()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = LoggerNode()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, rclpy.executors.ExternalShutdownException):
        pass
    finally:
        if not node.finished:
            node.finish()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
