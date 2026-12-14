import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
ROOT = os.path.dirname(DOCS)
PACKAGE = os.path.join(ROOT, "src", "paz_nav")
RUNS = os.path.join(DOCS, "results", "runs")
sys.path.insert(0, HERE)

import narrative
from make_figures import load_run

TEST_DESCRIPTIONS = {
    "test_grid.py": "перетворення координат, межі, розширення сітки",
    "test_inflation.py": "розширення перешкод, звільнення зони цілі",
    "test_planner.py": "A*: вартість, діагоналі, сусіди, евристики, вага, невідомі клітини",
    "test_smoothing.py": "видалення колінеарних точок, пряма видимість, режими згладжування",
    "test_route.py": "абсолютні цілі, похибка, перевірка досягнення, найближча вільна точка",
    "test_follower.py": "профіль швидкості, перемикання вузлів, блокування шляху",
    "test_mission.py": "автомат станів, перебудова, безпечний стан",
    "test_metrics.py": "підрахунок показників експерименту",
    "test_config.py": "перевірка параметрів і діапазонів",
}


def fmt(value, digits=2):
    return ("%." + str(digits) + "f") % value if value is not None else "–"


def comma(text):
    return text.replace(".", ",")


def run_tests():
    report = os.path.join(DOCS, "results", "coverage.json")
    command = [sys.executable, "-m", "pytest", "test", "-q", "--cov=paz_nav.core", "--cov-report=json:" + report,
               "--junitxml=" + os.path.join(DOCS, "results", "junit.xml")]
    subprocess.run(command, cwd=PACKAGE, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with open(report, encoding="utf-8") as stream:
        coverage = json.load(stream)
    import xml.etree.ElementTree as ET
    root = ET.parse(os.path.join(DOCS, "results", "junit.xml")).getroot()
    counts = {}
    for case in root.iter("testcase"):
        name = case.get("classname").split(".")[-1] + ".py"
        counts[name] = counts.get(name, 0) + 1
    return coverage, counts


def main():
    coverage, counts = run_tests()
    total = sum(counts.values())
    percent = coverage["totals"]["percent_covered"]
    rows = [["Файл", "Тестів", "Що перевіряється"]]
    for name in sorted(counts):
        rows.append([name, str(counts[name]), TEST_DESCRIPTIONS.get(name, "")])
    rows.append(["Разом", str(total), ""])
    module_lines = []
    for path, data in sorted(coverage["files"].items()):
        module_lines.append("%s – %s %%" % (os.path.basename(path), comma("%.0f" % data["summary"]["percent_covered"])))

    runs = {name: load_run(name) for name in ("T2", "T3", "T4", "T5_tol_0.10", "T5_tol_0.20", "T5_tol_0.40", "V1", "V2")}

    def metric_rows(names, labels):
        header = ["Показник"] + labels
        lines = [
            ("Довжина запланованого шляху, м", lambda m: fmt(m["planned_length_m"], 1)),
            ("Фактично пройдена відстань, м", lambda m: fmt(m["travelled_m"], 1)),
            ("Час планування, мс", lambda m: fmt(m["planning_time_ms"], 0)),
            ("Розгорнуто клітин", lambda m: str(m["expanded_cells"])),
            ("Перебудов шляху", lambda m: str(m["replans"])),
            ("Горизонтальних і вертикальних кроків", lambda m: str(m["orthogonal_moves"])),
            ("Діагональних кроків", lambda m: str(m["diagonal_moves"])),
            ("Поворотів після скорочення", lambda m: str(m["turns"])),
            ("Час місії, с", lambda m: fmt(m["mission_time_s"], 0)),
            ("Мінімальна відстань за LiDAR, м", lambda m: fmt(m["min_lidar_m"], 2)),
            ("Середня похибка в точках, м", lambda m: fmt(m["mean_waypoint_error_m"], 3)),
            ("Найбільша похибка в точках, м", lambda m: fmt(m["max_waypoint_error_m"], 3)),
            ("Результат", lambda m: "успіх" if m["success"] else "невдача"),
        ]
        out = [header]
        for label, getter in lines:
            out.append([label] + [comma(getter(runs[name]["metrics"])) for name in names])
        return out

    tables = []
    tables.append({"caption": "Показники польотів у сценаріях Т2, Т3 і Т4",
                   "rows": metric_rows(["T2", "T3", "T4"], ["Т2", "Т3", "Т4"]), "widths": [8.5, 2.6, 2.6, 2.6], "size": 10.5})
    t5 = ["T5_tol_0.10", "T5_tol_0.20", "T5_tol_0.40"]
    tables.append({"caption": "Показники польотів у сценарії Т5 для трьох значень допустимої помилки",
                   "rows": metric_rows(t5, ["0,10 м", "0,20 м", "0,40 м"]), "widths": [8.5, 2.6, 2.6, 2.6], "size": 10.5})
    error_rows = [["Точка", "Т2", "Т3", "Т4", "Т5, 0,10", "Т5, 0,20", "Т5, 0,40"]]
    for index in range(5):
        row = [str(index + 1)]
        for name in ("T2", "T3", "T4", "T5_tol_0.10", "T5_tol_0.20", "T5_tol_0.40"):
            errors = runs[name]["metrics"]["waypoint_errors_m"]
            row.append(comma(fmt(errors[index], 3)) if index < len(errors) else "–")
        error_rows.append(row)
    tables.append({"caption": "Похибка досягнення контрольних точок, м", "rows": error_rows,
                   "widths": [1.6, 2.4, 2.4, 2.4, 2.6, 2.6, 2.6], "size": 10.5})

    targets = runs["T2"]["metrics"]["targets"]
    point_rows = [["Точка", "Зміщення (Δx; Δy), м", "Цільові координати (x; y), м", "Зауваження"]]
    offsets = [(4.6, -1.4), (6.4, -0.4), (8.2, 0.5), (7.0, 1.4), (4.6, 0.8)]
    notes = ["", "", "", "на стіні, змінено до Δx = 6,3", ""]
    adjusted = [(4.6, -1.4), (6.4, -0.4), (8.2, 0.5), (6.3, 1.4), (4.6, 0.8)]
    for index, (offset, target) in enumerate(zip(offsets, targets)):
        shown = adjusted[index]
        point_rows.append([str(index + 1), "%s; %s" % (comma(("%.1f" % offsets[index][0])),
                                                       comma(("%.1f" % offsets[index][1]))),
                           "%s; %s" % (comma("%.2f" % target[0]), comma("%.2f" % target[1])), notes[index] or "–"])
    tables.insert(0, {"caption": "Контрольні точки маршруту R05 і їхні координати в лабіринті",
                      "rows": point_rows, "widths": [1.5, 3.8, 4.4, 6.8], "size": 10.5})

    base = runs["T2"]["metrics"]
    video_rows = [["Показник", "V1", "V2"]]
    for label, key, digits in (("Довжина запланованого шляху, м", "planned_length_m", 1), ("Фактично пройдена відстань, м", "travelled_m", 1),
                               ("Перебудов шляху", "replans", 0), ("Час місії, с", "mission_time_s", 0),
                               ("Мінімальна відстань за LiDAR, м", "min_lidar_m", 2),
                               ("Найбільша похибка в точках, м", "max_waypoint_error_m", 3)):
        video_rows.append([label] + [comma(fmt(runs[n]["metrics"][key], digits)) for n in ("V1", "V2")])
    video_rows.append(["Результат"] + ["успіх" if runs[n]["metrics"]["success"] else "невдача" for n in ("V1", "V2")])
    video_table = {"caption": "Показники польотів, записаних на відео", "rows": video_rows, "widths": [8.5, 3.0, 3.0], "size": 10.5}
    blocks, analysis, conclusions = narrative.build(runs, tables, total, percent, video_table)
    summary = {
        "env_rows": [
            ["Параметр", "Значення"],
            ["Комп’ютер", "Mac на Apple Silicon"],
            ["Віртуалізація", "QEMU 11.1 з прискоренням HVF"],
            ["Гостьова система", "Ubuntu 22.04.5 LTS (aarch64), 6 ядер, 7 ГБ пам’яті"],
            ["ROS 2", "Humble Hawksbill, Python 3.10.12"],
            ["Симулятор", "Gazebo Sim 8.16.0 (Harmonic), світ maze"],
            ["Польотний контролер", "ArduPilot SITL, ArduCopter V4.8.0-dev (665c0dee)"],
            ["Інтеграція", "ardupilot_gz (8df4dc1), micro-ROS агент"],
            ["Карта", "slam_toolbox 2.6.10, роздільна здатність 0,05 м"],
            ["Датчик", "двовимірний LiDAR, 360°, дальність 0,5–10 м, 15 Гц"],
            ["Тести", "pytest, pytest-cov"],
        ],
        "tests_text": "Модульні тести охоплюють пакет paz_nav.core і запускаються командою scripts/test.sh без "
                      "симулятора. Усього тестів: %d, усі успішні. Загальне покриття – %s %%. Таблицю тестів і покриття "
                      "по модулях наведено нижче." % (total, comma("%.1f" % percent)),
        "tests_rows": rows,
        "coverage_text": "Покриття коду за модулями: %s." % "; ".join(module_lines),
        "walls_text": "Маршрут R05 за формулами методички веде в західну частину лабіринту. Координати контрольних "
                      "точок перевірено за геометрією світу: третя точка лежить у зовнішньому коридорі, друга і "
                      "п’ята – у середньому. Четверта точка (−7,0; −1,4) припадає на стіну x = −7 м (товщина 0,2 м), "
                      "тому до польоту її змінено на (−6,3; −1,4): відступ від поверхні стіни становить 0,6 м, "
                      "що дорівнює базовому безпечному відступу. Перша, друга і п’ята точки лежать на 0,5 м від "
                      "поверхні стіни, тобто всередині розширеної зони, тому планувальник звільняє від розширення "
                      "коло радіусом 0,6 м навколо цілі та навколо дрона.",
        "blocks": blocks,
        "analysis": analysis,
        "conclusions": conclusions,
    }
    with open(os.path.join(DOCS, "results", "summary.json"), "w", encoding="utf-8") as stream:
        json.dump(summary, stream, ensure_ascii=False, indent=1)
    print("tests", total, "coverage", percent)
    for name, run in runs.items():
        m = run["metrics"]
        print(name, m["success"], round(m["mission_time_s"], 1), round(m["travelled_m"], 1),
              round(m["planned_length_m"], 1), m["replans"], round(m["min_lidar_m"], 2),
              [round(e, 3) for e in m["waypoint_errors_m"]])


if __name__ == "__main__":
    main()
