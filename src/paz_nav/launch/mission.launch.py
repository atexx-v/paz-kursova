import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, EmitEvent, RegisterEventHandler, TimerAction
from launch.conditions import IfCondition
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

OVERRIDE_ARGUMENTS = {
    "tolerance": "0.0",
    "max_speed": "0.0",
    "safe_offset": "0.0",
    "takeoff_altitude": "0.0",
    "smoothing": "",
}


def generate_launch_description():
    share = get_package_share_directory("paz_nav")
    arguments = [DeclareLaunchArgument(name, default_value=value) for name, value in OVERRIDE_ARGUMENTS.items()]
    arguments += [
        DeclareLaunchArgument("config_file", default_value=os.path.join(share, "config", "params.yaml")),
        DeclareLaunchArgument("output_dir", default_value="runs/manual"),
        DeclareLaunchArgument("scenario", default_value="T2"),
        DeclareLaunchArgument("parameter_name", default_value="tolerance"),
        DeclareLaunchArgument("use_odom_tf", default_value="false"),
        DeclareLaunchArgument("obstacle_mode", default_value="none"),
        DeclareLaunchArgument("obstacle_x", default_value="0.0"),
        DeclareLaunchArgument("obstacle_y", default_value="0.0"),
        DeclareLaunchArgument("obstacle_seed", default_value="1"),
        DeclareLaunchArgument("obstacle_trigger", default_value="0"),
        DeclareLaunchArgument("obstacle_delay", default_value="3.0"),
        DeclareLaunchArgument("start_delay", default_value="0.5"),
    ]
    common = {
        "config_file": LaunchConfiguration("config_file"),
        "tolerance": LaunchConfiguration("tolerance"),
        "max_speed": LaunchConfiguration("max_speed"),
        "safe_offset": LaunchConfiguration("safe_offset"),
        "takeoff_altitude": LaunchConfiguration("takeoff_altitude"),
        "smoothing": LaunchConfiguration("smoothing"),
    }
    logger_parameters = dict(common)
    logger_parameters.update({
        "output_dir": LaunchConfiguration("output_dir"),
        "scenario": LaunchConfiguration("scenario"),
        "parameter_name": LaunchConfiguration("parameter_name"),
    })
    mission = Node(package="paz_nav", executable="paz_mission", output="screen", parameters=[common])
    obstacle = Node(package="paz_nav", executable="paz_obstacle", output="screen", parameters=[{
        "mode": LaunchConfiguration("obstacle_mode"),
        "x": LaunchConfiguration("obstacle_x"),
        "y": LaunchConfiguration("obstacle_y"),
        "seed": LaunchConfiguration("obstacle_seed"),
        "trigger_waypoint": LaunchConfiguration("obstacle_trigger"),
        "delay": LaunchConfiguration("obstacle_delay"),
    }])
    nodes = [
        Node(package="paz_nav", executable="paz_odom_tf", condition=IfCondition(LaunchConfiguration("use_odom_tf"))),
        Node(package="slam_toolbox", executable="async_slam_toolbox_node", name="slam_toolbox",
             parameters=[os.path.join(share, "config", "slam.yaml")], output="log"),
        Node(package="paz_nav", executable="paz_planner", output="screen", parameters=[common]),
        Node(package="paz_nav", executable="paz_follower", output="screen", parameters=[common]),
        Node(package="paz_nav", executable="paz_safety", output="screen", parameters=[common]),
        Node(package="paz_nav", executable="paz_logger", output="screen", parameters=[logger_parameters]),
        obstacle,
        TimerAction(period=LaunchConfiguration("start_delay"), actions=[mission]),
    ]
    shutdown = RegisterEventHandler(OnProcessExit(target_action=mission, on_exit=[EmitEvent(event=Shutdown())]))
    return LaunchDescription(arguments + nodes + [shutdown])
