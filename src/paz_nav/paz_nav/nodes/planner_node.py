import math
import time
from typing import List, Optional

import rclpy
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import OccupancyGrid, Odometry, Path
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from std_msgs.msg import Empty, String

from ..core.follower import path_blocked
from ..core.grid import Grid, expand_to_include
from ..core.inflation import inflate, release_disc
from ..core.planner import Planner
from ..core.route import nearest_free_point
from ..core.smoothing import count_turns, path_length, smooth, to_world
from . import common


class PlannerNode(Node):
    def __init__(self):
        super().__init__("paz_planner")
        self.config = common.load_config(self)
        self.planner = Planner(self.config.planner_config())
        self.grid: Optional[Grid] = None
        self.inflated: Optional[Grid] = None
        self.base: Optional[Grid] = None
        self.position = None
        self.goal = None
        self.path_points: List[tuple] = []
        self.first_plan_for_goal = True

        map_qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                             reliability=ReliabilityPolicy.RELIABLE)
        latched = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL,
                             reliability=ReliabilityPolicy.RELIABLE)
        self.create_subscription(OccupancyGrid, "/map", self.on_map, map_qos)
        self.create_subscription(Odometry, "/odometry", self.on_odometry, 10)
        self.create_subscription(PoseStamped, common.GOAL_TOPIC, self.on_goal, latched)
        self.create_subscription(Empty, common.REPLAN_TOPIC, self.on_replan, 10)
        self.path_publisher = self.create_publisher(Path, common.PATH_TOPIC, latched)
        self.info_publisher = self.create_publisher(String, common.PLAN_INFO_TOPIC, 10)
        self.event_publisher = self.create_publisher(String, common.EVENT_TOPIC, 10)
        self.create_timer(0.5, self.check_path)
        self.get_logger().info("Planner: %d сусідів, евристика %s, вага %.1f, відступ %.2f м, згладжування %s" % (
            self.config.neighbors, self.config.heuristic, self.config.weight,
            self.config.safe_offset, self.config.smoothing))

    def on_map(self, message: OccupancyGrid) -> None:
        self.grid = common.grid_from_message(message)
        self.rebuild_inflated()

    def rebuild_inflated(self) -> None:
        if self.grid is None:
            return
        required = [point for point in (self.position, self.goal) if point is not None]
        base = expand_to_include(self.grid, required, 1.0) if required else self.grid
        self.base = base
        self.inflated = inflate(base, self.config.safe_offset)
        if self.goal is not None:
            self.inflated = release_disc(self.inflated, base, self.goal, self.config.safe_offset)

    def on_odometry(self, message: Odometry) -> None:
        position = message.pose.pose.position
        self.position = (position.x, position.y)

    def on_goal(self, message: PoseStamped) -> None:
        self.goal = (message.pose.position.x, message.pose.position.y)
        self.first_plan_for_goal = True
        self.rebuild_inflated()
        self.plan()

    def on_replan(self, _message: Empty) -> None:
        self.plan()

    def usable_cell(self, point):
        col, row = self.inflated.world_to_cell(*point)
        if self.inflated.in_bounds(col, row) and not self.inflated.is_occupied(col, row):
            return col, row
        free = nearest_free_point(self.inflated, point, self.config.safe_offset + 0.3)
        if free is None:
            return None
        return self.inflated.world_to_cell(*free)

    def plan(self) -> None:
        if self.inflated is None or self.position is None or self.goal is None:
            self.get_logger().warn("Planner: немає карти, одометрії або цілі")
            self.event_publisher.publish(common.event_message("plan_failed", reason="немає даних"))
            return
        self.inflated = release_disc(self.inflated, self.base, self.position, self.config.safe_offset)
        start = self.usable_cell(self.position)
        goal = self.usable_cell(self.goal)
        if start is None or goal is None:
            self.event_publisher.publish(common.event_message("plan_failed", reason="старт або ціль у перешкоді"))
            return
        result = self.planner.plan(self.inflated, start, goal)
        if not result.found:
            self.event_publisher.publish(common.event_message(
                "plan_failed", reason="шлях не знайдено", expanded=result.expanded))
            return
        cells = smooth(self.inflated, result.cells, self.config.smoothing)
        points = to_world(self.inflated, cells)
        points[-1] = self.goal
        self.path_points = points
        length = path_length(points)
        turns = count_turns(points)
        self.publish_path(points)
        info = common.event_message(
            "plan_ready", length=length, expanded=result.expanded, time_ms=result.elapsed_ms,
            orthogonal=result.orthogonal_moves, diagonal=result.diagonal_moves, turns=turns,
            first=self.first_plan_for_goal, points=len(points))
        self.info_publisher.publish(info)
        self.event_publisher.publish(info)
        self.first_plan_for_goal = False

    def publish_path(self, points) -> None:
        message = Path()
        message.header.frame_id = "map"
        message.header.stamp = self.get_clock().now().to_msg()
        for x, y in points:
            pose = PoseStamped()
            pose.header = message.header
            pose.pose.position.x = float(x)
            pose.pose.position.y = float(y)
            message.poses.append(pose)
        self.path_publisher.publish(message)

    def check_path(self) -> None:
        if self.inflated is None or not self.path_points or self.position is None:
            return

        def is_free(point) -> bool:
            if math.hypot(point[0] - self.position[0], point[1] - self.position[1]) < self.config.safe_offset:
                return True
            col, row = self.inflated.world_to_cell(*point)
            return not self.inflated.is_occupied(col, row)

        dense = self.densify(self.path_points)
        nearest = min(range(len(dense)), key=lambda i: (dense[i][0] - self.position[0]) ** 2 +
                      (dense[i][1] - self.position[1]) ** 2)
        ahead = dense[nearest:nearest + int(3.0 / (self.inflated.resolution * 2))]
        if path_blocked(is_free, ahead, 0) is not None:
            self.get_logger().warn("Planner: шлях заблоковано новою перешкодою")
            self.path_points = []
            self.event_publisher.publish(common.event_message("path_blocked"))

    def densify(self, points):
        step = self.inflated.resolution * 2.0
        dense = []
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            distance = max(((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5, 1e-9)
            count = max(1, int(distance / step))
            for i in range(count):
                t = i / count
                dense.append((ax + (bx - ax) * t, ay + (by - ay) * t))
        dense.append(points[-1])
        return dense


def main(args=None):
    rclpy.init(args=args)
    node = PlannerNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
