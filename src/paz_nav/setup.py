from glob import glob

from setuptools import find_packages, setup

package_name = "paz_nav"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/launch", glob("launch/*.py")),
        ("share/" + package_name + "/config", glob("config/*.yaml")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="Вишневський А. Г.",
    maintainer_email="vishnevskiy721@gmail.com",
    description="Автономний політ за маршрутом у Gazebo з ArduPilot SITL",
    license="Apache-2.0",
    tests_require=["pytest"],
    entry_points={
        "console_scripts": [
            "paz_mission = paz_nav.nodes.mission_node:main",
            "paz_planner = paz_nav.nodes.planner_node:main",
            "paz_follower = paz_nav.nodes.follower_node:main",
            "paz_safety = paz_nav.nodes.safety_node:main",
            "paz_logger = paz_nav.nodes.logger_node:main",
            "paz_odom_tf = paz_nav.nodes.odom_tf_node:main",
            "paz_obstacle = paz_nav.nodes.obstacle_node:main",
        ],
    },
)
