import csv
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
RUNS = os.path.join(DOCS, "results", "runs")
FIGURES = os.path.join(DOCS, "figures")

WALLS = [
    (-10.0, 0.0, 0.2, 20.0), (0.0, -10.0, 20.0, 0.2), (10.0, -1.5, 0.2, 17.0), (0.0, 10.0, 20.0, 0.2),
    (1.5, -7.0, 17.0, 0.2), (-7.0, 0.0, 0.2, 14.0), (3.0, -4.0, 14.0, 0.2), (-4.0, 0.0, 0.2, 8.0),
    (4.5, -1.0, 11.0, 0.2), (-1.0, 3.0, 0.2, 8.0), (-4.0, 8.5, 0.2, 3.0), (0.0, 4.0, 2.0, 0.2),
    (6.0, 7.0, 8.0, 0.2), (5.0, 4.5, 0.2, 5.0),
]


PINKS = LinearSegmentedColormap.from_list("pinks", ["#f9c6dc", "#ec407a", "#880e4f"])
BAR_PINKS = ["#f8a5c8", "#ec5f9c", "#ad1457"]


def load_run(name):
    base = os.path.join(RUNS, name)
    with open(os.path.join(base, "metrics.json"), encoding="utf-8") as stream:
        metrics = json.load(stream)
    with open(os.path.join(base, "trajectory.csv"), encoding="utf-8") as stream:
        rows = list(csv.reader(stream))[1:]
    trajectory = [(float(t), float(x), float(y), float(z)) for t, x, y, z in rows]
    paths = []
    path_file = os.path.join(base, "paths.json")
    if os.path.exists(path_file):
        with open(path_file, encoding="utf-8") as stream:
            paths = json.load(stream)
    map_data = None
    map_file = os.path.join(base, "map.json")
    if os.path.exists(map_file):
        with open(map_file, encoding="utf-8") as stream:
            map_data = json.load(stream)
    events = []
    with open(os.path.join(base, "events.log"), encoding="utf-8") as stream:
        for line in stream:
            time_text, _, rest = line.partition(" ")
            events.append((float(time_text), rest.strip()))
    return {"metrics": metrics, "trajectory": trajectory, "paths": paths, "map": map_data, "events": events}


def draw_map(ax, map_data):
    width, height = map_data["width"], map_data["height"]
    res = map_data["resolution"]
    grid = np.array(map_data["data"]).reshape(height, width)
    image = np.where(grid == -1, 0.78, np.where(grid >= 65, 0.0, 1.0))
    ax.imshow(image, cmap="gray", vmin=0, vmax=1, origin="lower",
              extent=[map_data["origin_x"], map_data["origin_x"] + width * res,
                      map_data["origin_y"], map_data["origin_y"] + height * res])


def route_figure(name, title_file):
    run = load_run(name)
    fig, ax = plt.subplots(figsize=(7.2, 7.2), dpi=160)
    if run["map"] is not None:
        draw_map(ax, run["map"])
    xs = [p[1] for p in run["trajectory"]]
    ys = [p[2] for p in run["trajectory"]]
    ax.plot(xs, ys, color="#c2185b", linewidth=1.4, label="траєкторія дрона")
    metrics = run["metrics"]
    start = metrics.get("start")
    if start:
        ax.plot(start[0], start[1], "s", color="#4a0e2e", markersize=8, label="старт")
    for index, target in enumerate(metrics.get("targets", []), start=1):
        ax.plot(target[0], target[1], "o", color="#ff4f9a", markersize=7)
        ax.annotate(str(index), (target[0], target[1]), textcoords="offset points", xytext=(6, 6), fontsize=10,
                    color="#880e4f", fontweight="bold")
    ax.plot([], [], "o", color="#ff4f9a", label="контрольні точки")
    for obstacle in metrics.get("obstacles", []):
        ax.add_patch(Rectangle((obstacle[0] - 0.2, obstacle[1] - 0.2), 0.4, 0.4, color="#f06292", zorder=5))
    if metrics.get("obstacles"):
        ax.plot([], [], "s", color="#f06292", label="додана перешкода")
    ax.set_xlim(-10.5, 10.5)
    ax.set_ylim(-10.5, 10.5)
    ax.set_aspect("equal")
    ax.set_xlabel("x, м")
    ax.set_ylabel("y, м")
    ax.grid(True, alpha=0.25)
    ax.legend(loc="lower right", fontsize=8, framealpha=0.9)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGURES, title_file), facecolor="white")
    plt.close(fig)


def final_paths_figure(name, title_file):
    run = load_run(name)
    fig, ax = plt.subplots(figsize=(7.2, 7.2), dpi=160)
    if run["map"] is not None:
        draw_map(ax, run["map"])
    for wall in WALLS:
        ax.add_patch(Rectangle((wall[0] - wall[2] / 2, wall[1] - wall[3] / 2), wall[2], wall[3],
                               fill=False, edgecolor="#555555", linewidth=0.6, linestyle="--"))
    colors = PINKS(np.linspace(0.15, 1.0, max(len(run["paths"]), 1)))
    for color, item in zip(colors, run["paths"]):
        points = item["points"]
        ax.plot([p[0] for p in points], [p[1] for p in points], "-", color=color, linewidth=0.9, alpha=0.8)
    ax.set_xlim(-10.5, 10.5)
    ax.set_ylim(-10.5, 10.5)
    ax.set_aspect("equal")
    ax.set_xlabel("x, м")
    ax.set_ylabel("y, м")
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGURES, title_file), facecolor="white")
    plt.close(fig)


def tolerance_figure(names, title_file):
    values, times, lengths, errors = [], [], [], []
    for name in names:
        metrics = load_run(name)["metrics"]
        values.append(metrics["tolerance"])
        times.append(metrics["mission_time_s"])
        lengths.append(metrics["travelled_m"])
        errors.append(metrics["mean_waypoint_error_m"])
    order = np.argsort(values)
    labels = ["%.2f" % values[i] for i in order]
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.4), dpi=160)
    data = [("Час місії, с", [times[i] for i in order], "#f8a5c8"),
            ("Пройдена відстань, м", [lengths[i] for i in order], "#ec5f9c"),
            ("Середня похибка в точках, м", [errors[i] for i in order], "#ad1457")]
    for ax, (label, series, color) in zip(axes, data):
        ax.bar(labels, series, color=color, width=0.55)
        for index, value in enumerate(series):
            ax.text(index, value, "%.2f" % value if value < 10 else "%.1f" % value, ha="center", va="bottom",
                    fontsize=8)
        ax.set_xlabel("допустима помилка, м")
        ax.set_title(label, fontsize=10)
        ax.set_ylim(0, max(series) * 1.2)
        ax.grid(True, axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGURES, title_file), facecolor="white")
    plt.close(fig)


def errors_figure(names, labels, title_file):
    fig, ax = plt.subplots(figsize=(7.5, 3.4), dpi=160)
    width = 0.8 / len(names)
    for offset, (name, label) in enumerate(zip(names, labels)):
        errors = load_run(name)["metrics"]["waypoint_errors_m"]
        positions = np.arange(1, len(errors) + 1) + (offset - (len(names) - 1) / 2) * width
        ax.bar(positions, errors, width=width, label=label, color=BAR_PINKS[offset % 3])
    ax.set_xlabel("номер контрольної точки")
    ax.set_ylabel("похибка e, м")
    ax.set_xticks(range(1, 6))
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGURES, title_file), facecolor="white")
    plt.close(fig)


def main():
    selection = json.load(open(os.path.join(DOCS, "results", "selection.json"), encoding="utf-8"))
    os.makedirs(FIGURES, exist_ok=True)
    route_figure(selection["T2"], "route_T2.png")
    route_figure(selection["T3"], "route_T3.png")
    route_figure(selection["T4"], "route_T4.png")
    route_figure("V2", "route_V2.png")
    final_paths_figure(selection["T2"], "plans_T2.png")
    tolerance_figure(selection["T5"], "tolerance.png")
    errors_figure(selection["T5"], ["допуск %s м" % name.split("_")[-1] for name in selection["T5"]], "errors.png")
    print("ok")


if __name__ == "__main__":
    main()
