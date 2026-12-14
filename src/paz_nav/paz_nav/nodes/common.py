import json
import os
from typing import Any, Dict

import yaml
from ament_index_python.packages import get_package_share_directory
from nav_msgs.msg import OccupancyGrid
from rclpy.node import Node
from std_msgs.msg import String

from ..core.config import MissionConfig, config_from_dict
from ..core.grid import Grid, GridSpec

OVERRIDES = {
    "tolerance": 0.0,
    "max_speed": 0.0,
    "safe_offset": 0.0,
    "takeoff_altitude": 0.0,
    "smoothing": "",
}

EVENT_TOPIC = "/paz/event"
STATE_TOPIC = "/paz/state"
GOAL_TOPIC = "/paz/goal"
PATH_TOPIC = "/paz/path"
PLAN_INFO_TOPIC = "/paz/plan_info"
CONTROL_TOPIC = "/paz/control"
REPLAN_TOPIC = "/paz/replan"
MIN_DISTANCE_TOPIC = "/paz/min_distance"


def default_config_path() -> str:
    return os.path.join(get_package_share_directory("paz_nav"), "config", "params.yaml")


def load_config(node: Node) -> MissionConfig:
    node.declare_parameter("config_file", "")
    for name, default in OVERRIDES.items():
        node.declare_parameter(name, default)
    path = node.get_parameter("config_file").value or default_config_path()
    with open(path, "r", encoding="utf-8") as stream:
        data: Dict[str, Any] = yaml.safe_load(stream)
    for name, default in OVERRIDES.items():
        value = node.get_parameter(name).value
        if isinstance(default, str):
            if value:
                data[name] = value
        elif value and value > 0:
            data[name] = float(value)
    return config_from_dict(data)


def grid_from_message(message: OccupancyGrid) -> Grid:
    info = message.info
    spec = GridSpec(info.width, info.height, info.resolution, info.origin.position.x, info.origin.position.y)
    return Grid(spec, list(message.data))


def event_message(kind: str, **fields) -> String:
    payload = {"type": kind}
    payload.update(fields)
    message = String()
    message.data = json.dumps(payload, ensure_ascii=False)
    return message


def parse_event(message: String) -> Dict[str, Any]:
    try:
        return json.loads(message.data)
    except json.JSONDecodeError:
        return {"type": "invalid", "raw": message.data}
