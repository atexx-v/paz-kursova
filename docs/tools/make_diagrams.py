import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "figures")

BLUE = "#fde0ec"
GREEN = "#f8bbd9"
ORANGE = "#f48fb1"
GRAY = "#f3e5ea"


def box(ax, x, y, w, h, text, color, size=10):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                facecolor=color, edgecolor="#5b1f3a", linewidth=1.2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size)


def arrow(ax, start, end, label="", rad=0.0, label_offset=(0, 0.12), size=8, both=False):
    style = "<|-|>" if both else "-|>"
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle=style, mutation_scale=14, linewidth=1.2,
                                 color="#5b1f3a", connectionstyle="arc3,rad=%s" % rad))
    if label:
        mx = (start[0] + end[0]) / 2 + label_offset[0]
        my = (start[1] + end[1]) / 2 + label_offset[1]
        ax.text(mx, my, label, ha="center", va="center", fontsize=size, color="#3b1226",
                bbox=dict(facecolor="white", edgecolor="none", pad=0.8))


def new_axes(width, height):
    fig, ax = plt.subplots(figsize=(width, height), dpi=200)
    ax.set_xlim(0, width)
    ax.set_ylim(0, height)
    ax.axis("off")
    return fig, ax


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(os.path.join(OUT, name))


def architecture():
    fig, ax = new_axes(11, 7.2)
    box(ax, 0.2, 5.6, 2.6, 1.2, "Gazebo Sim\nсвіт maze, дрон,\nвіртуальний LiDAR", BLUE)
    box(ax, 0.2, 3.6, 2.6, 1.2, "ArduPilot SITL\n(ArduCopter)", BLUE)
    box(ax, 0.2, 1.6, 2.6, 1.2, "micro-ROS агент\nDDS-міст /ap/v1/*", BLUE)
    box(ax, 4.0, 5.6, 2.6, 1.0, "slam_toolbox\n(SLAM, /map)", GREEN)
    box(ax, 4.0, 4.1, 2.6, 1.0, "odom_tf\nTF odom→base_link", GREEN)
    box(ax, 4.0, 2.4, 2.6, 1.2, "planner\nA* (варіант B),\nінфляція карти", ORANGE)
    box(ax, 4.0, 0.5, 2.6, 1.2, "path_follower\nшвидкість, допуск", ORANGE)
    box(ax, 8.2, 5.6, 2.6, 1.2, "mission_manager\nавтомат станів,\nсервіси /ap/v1/*", ORANGE)
    box(ax, 8.2, 3.9, 2.6, 1.0, "safety_monitor\nLiDAR, тайм-аути", ORANGE)
    box(ax, 8.2, 2.2, 2.6, 1.0, "logger\nтраєкторія, метрики", GRAY)
    box(ax, 8.2, 0.5, 2.6, 1.0, "obstacle_spawner\nперешкоди в Gazebo", GRAY)
    ax.add_patch(FancyBboxPatch((7.35, 0.5), 0.3, 6.3, boxstyle="round,pad=0.02,rounding_size=0.05",
                                facecolor="#fff0f6", edgecolor="#5b1f3a", linewidth=1.2))
    ax.text(7.5, 3.65, "ROS 2 теми /paz/*: goal, path, event, control, state", rotation=90,
            ha="center", va="center", fontsize=8.5)
    arrow(ax, (1.5, 5.6), (1.5, 4.8), "gz-sim", both=True)
    arrow(ax, (1.5, 3.6), (1.5, 2.8), "MAVLink / DDS", both=True)
    arrow(ax, (2.8, 6.2), (4.0, 6.1), "/scan")
    arrow(ax, (2.8, 2.4), (4.0, 4.5), "/odometry", label_offset=(-0.1, 0.25))
    arrow(ax, (5.3, 5.1), (5.3, 5.6), "TF", label_offset=(0.25, 0))
    arrow(ax, (6.6, 6.0), (6.6, 3.2), "/map", rad=-0.3, label_offset=(0.35, 0))
    arrow(ax, (5.3, 2.4), (5.3, 1.7), "/paz/path", label_offset=(0.55, 0))
    arrow(ax, (4.0, 1.0), (2.8, 1.9), "/ap/v1/cmd_vel", label_offset=(-0.2, -0.15))
    arrow(ax, (6.6, 3.0), (7.35, 3.0), both=True)
    arrow(ax, (6.6, 1.1), (7.35, 1.1), both=True)
    arrow(ax, (7.65, 6.2), (8.2, 6.2), both=True)
    arrow(ax, (7.65, 4.4), (8.2, 4.4), both=True)
    arrow(ax, (7.65, 2.7), (8.2, 2.7), both=True)
    arrow(ax, (7.65, 1.0), (8.2, 1.0), both=True)
    save(fig, "architecture.png")


def states():
    fig, ax = new_axes(13.4, 5.8)
    names = {
        "INIT": (0.2, 4.6), "WAIT_READY": (3.0, 4.6), "TAKEOFF": (5.8, 4.6), "PLAN": (8.6, 4.6),
        "FOLLOW": (8.6, 2.4), "WAIT_REPLAN": (4.6, 2.4), "LAND": (11.6, 2.4), "DONE": (11.6, 0.3),
        "SAFE_STATE": (4.6, 0.3),
    }
    colors = {"DONE": GREEN, "SAFE_STATE": ORANGE}
    for name, (x, y) in names.items():
        box(ax, x, y, 1.6, 0.8, name, colors.get(name, BLUE), 9)
    arrow(ax, (1.8, 5.0), (3.0, 5.0))
    arrow(ax, (4.6, 5.0), (5.8, 5.0), "готовність", label_offset=(0, 0.25))
    arrow(ax, (7.4, 5.0), (8.6, 5.0), "зліт завершено", label_offset=(0, 0.25))
    arrow(ax, (9.6, 4.6), (9.6, 3.2), "шлях знайдено", label_offset=(0.85, 0))
    arrow(ax, (9.0, 3.2), (9.0, 4.6), "точка досягнута,\nє наступна", rad=-0.35, label_offset=(-1.2, 0))
    arrow(ax, (8.6, 3.0), (6.2, 3.0), "шлях заблоковано", label_offset=(0, 0.2))
    arrow(ax, (6.2, 2.7), (8.6, 2.7), "новий шлях", label_offset=(0, -0.2))
    arrow(ax, (10.2, 2.8), (11.6, 2.8), "остання точка", label_offset=(0, 0.25))
    arrow(ax, (12.4, 2.4), (12.4, 1.1), "приземлився", label_offset=(0.0, 0))
    arrow(ax, (5.4, 2.4), (5.4, 1.1), "тайм-аут,\nнемає шляху", label_offset=(0.0, 0))
    save(fig, "states.png")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    architecture()
    states()
