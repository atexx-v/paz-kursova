import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
ROOT = os.path.dirname(DOCS)
sys.path.insert(0, HERE)

import fitz

import content_design
import content_front
import content_results
from docbuilder import Builder

TEMPLATE = os.path.join(DOCS, "assets", "template.docx")
FIGURES = os.path.join(DOCS, "figures")
OUT_DIR = os.path.join(DOCS, "output")
OUT_DOCX = os.path.join(OUT_DIR, "zapyska_kursovyi_vyshnevskiy_ir33.docx")
OUT_PDF = os.path.join(OUT_DIR, "zapyska_kursovyi_vyshnevskiy_ir33.pdf")
REPO_URL = "https://github.com/atexx-v/paz-kursova"
TOPIC = "Розроблення та дослідження системи автономного керування безпілотним літальним апаратом у симуляційному середовищі"
DISCIPLINE = "Програмно-апаратне забезпечення систем рухомих об’єктів"


def task_page(b):
    b.heading1("Завдання на курсовий проєкт", toc=False)
    b.text("Тема: %s." % TOPIC)
    b.text("Варіант: 5.")
    b.text("Базовий маршрут: R05 – (4,6; −1,4) → (6,4; −0,4) → (8,2; 0,5) → (7,0; 1,4) → (4,6; 0,8) м.")
    b.text("Алгоритм планування: B – A*, діагональна евристика, 8 сусідів, вага евристики 1,0.")
    b.text("Базовий безпечний відступ від перешкод: 0,6 м.")
    b.text("Базова гранична швидкість руху за маршрутом: 0,5 м/с.")
    b.text("Досліджуваний параметр: допустима помилка досягнення маршрутної точки (0,10; 0,20; 0,40 м).")
    b.text("Обов’язкові сценарії: маршрут без додаткової перешкоди; статична перешкода; перешкода, додана під час "
           "польоту; щонайменше три запуски з різними значеннями досліджуваного параметра, зокрема один запуск із "
           "його базовим значенням.")


def annotation(b, pages, counts):
    b.heading1("Анотація", toc=False)
    b.text("Пояснювальну записку до курсового проєкту «%s» викладено на %d сторінках. Вона містить %d рисунків, "
           "%d таблиць, %d джерел та додатки А–Г." % (TOPIC, pages, counts["figures"], counts["tables"],
                                                       counts["sources"]))
    b.text("Мета роботи – розробити та дослідити систему автономного керування БПЛА, яка виконує зліт, "
           "проходить маршрут з п’яти контрольних точок, будує карту за даними віртуального LiDAR, планує шлях "
           "алгоритмом A* з діагональною евристикою, реагує на нові перешкоди та виконує посадку. Систему "
           "реалізовано мовою Python на основі ROS 2 Humble, Gazebo Sim Harmonic і ArduPilot SITL.")
    b.text("Результати: реалізовано модульне ядро планування з автоматизованими тестами, вузли ROS 2 для місії, "
           "планування, виконання маршруту й безпеки, скрипти розгортання та запуску; виконано серію експериментів "
           "із різними значеннями допустимої помилки досягнення точки; записано два відео польотів. Репозиторій: %s." % REPO_URL)
    b.text("Ключові слова: БПЛА, ROS 2, Gazebo, ArduPilot SITL, SLAM, LiDAR, A*, планування шляху, "
           "перебудова маршруту.")


def appendices(b, ctx):
    b.heading1("Додатки")
    b.heading2("А", "Структура репозиторію та інструкція запуску")
    b.text("Репозиторій: %s. Відео польотів (V1 – без перешкод, V2 – зі статичною й динамічною перешкодою) лежать у папці docs/video репозиторію." % REPO_URL)
    b.code([
        "kursova/",
        "  README.md",
        "  src/paz_nav/",
        "    paz_nav/core/        grid, inflation, planner, smoothing, route,",
        "                         follower, mission, metrics, config",
        "    paz_nav/nodes/       mission, planner, follower, safety,",
        "                         logger, odom_tf, obstacle",
        "    config/              params.yaml, slam.yaml",
        "    launch/              mission.launch.py",
        "    test/                модульні тести (pytest)",
        "  scripts/               env, start_sim, run_mission, build, test, deploy",
    ])
    b.text("Запуск у віртуальній машині Ubuntu 22.04 (ROS 2 Humble, Gazebo Harmonic, ArduPilot SITL):")
    b.code([
        "scripts/deploy.sh                 # копіювання проєкту у VM",
        "scripts/build.sh                  # збирання пакета paz_nav",
        "scripts/start_sim.sh              # Gazebo, SITL, міст ROS 2",
        "scripts/run_mission.sh T2         # політ за маршрутом R05",
        "scripts/run_mission.sh T5 tolerance:=0.10",
        "scripts/stop_sim.sh               # зупинка",
        "scripts/test.sh                   # модульні тести і покриття",
    ])
    b.heading2("Б", "Конфігурація варіанта")
    with open(os.path.join(ROOT, "src", "paz_nav", "config", "params.yaml"), encoding="utf-8") as stream:
        b.code(stream.read().rstrip().split("\n"), 10.0)
    b.heading2("В", "Модульні тести та покриття")
    b.text(ctx["tests_text"])
    b.table("Модульні тести", ctx["tests_rows"], [5.5, 2.5, 8.5], size=11)
    b.text(ctx["coverage_text"])
    b.heading2("Г", "Фрагмент коду планувальника")
    with open(os.path.join(ROOT, "src", "paz_nav", "paz_nav", "core", "planner.py"), encoding="utf-8") as stream:
        source = stream.read().split("\n")
    start = next(i for i, line in enumerate(source) if "def plan(" in line)
    end = next(i for i, line in enumerate(source) if "def _rebuild" in line) - 1
    b.code([line for line in source[start:end] if line.strip() != "@staticmethod"], 9.0)


def assemble(page_map, pages, ctx):
    b = Builder(TEMPLATE)
    b.title_page(DISCIPLINE, TOPIC, "ІР-33", "Артем Вишневський", "доктор філософії, асистент", "Антон Шихмат", "2026")
    task_page(b)
    annotation(b, pages, ctx["counts"])
    b.counts = {"figures": 0, "tables": 0, "sources": 0}
    content_front.intro(b)
    content_front.chapter1(b)
    content_design.chapter2(b, FIGURES)
    content_results.chapter3(b, ctx, FIGURES)
    content_results.conclusions(b, ctx)
    b.heading1("Список використаних джерел")
    b.sources(content_front.SOURCES)
    appendices(b, ctx)
    entries = [(level, title, page_map.get(title, 0)) for level, title in b.headings
               if not re.match(r"^[А-Г]\. ", title)]
    return b, entries


def build_once(page_map, pages, ctx, with_toc=True):
    b, entries = assemble(page_map, pages, ctx)
    if with_toc:
        insert_toc(b, entries)
    os.makedirs(OUT_DIR, exist_ok=True)
    b.save(OUT_DOCX)
    normalize_fonts(OUT_DOCX)
    return b, entries


def insert_toc(b, entries):
    body = b.doc.element.body
    children = list(body.iterchildren())
    anchor = None
    for element in children:
        text = "".join(t.text or "" for t in element.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"))
        if text.strip() == "Вступ":
            anchor = element
            break
    b.toc(entries)
    new = list(body.iterchildren())
    moved = [e for e in new if e not in children]
    for element in moved:
        body.remove(element)
    for element in moved:
        anchor.addprevious(element)


def normalize_fonts(path):
    import shutil
    import zipfile
    fonts = ('<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="Times New Roman" '
             'w:cs="Times New Roman"/>')
    temp = path + ".tmp"
    with zipfile.ZipFile(path) as source, zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as target:
        for item in source.infolist():
            data = source.read(item.filename)
            if item.filename.startswith("word/") and item.filename.endswith(".xml"):
                text = data.decode("utf-8")
                text = re.sub(r"<w:rFonts\b[^>]*/>", fonts, text)
                if item.filename == "word/theme/theme1.xml":
                    text = re.sub(r'(<a:latin typeface=")[^"]*(")', r"\1Times New Roman\2", text)
                data = text.encode("utf-8")
            elif item.filename == "word/theme/theme1.xml":
                text = data.decode("utf-8")
                text = re.sub(r'(<a:latin typeface=")[^"]*(")', r"\1Times New Roman\2", text)
                data = text.encode("utf-8")
            target.writestr(item, data)
    shutil.move(temp, path)


def render_pdf():
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", OUT_DIR, OUT_DOCX],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def locate_pages(titles):
    document = fitz.open(OUT_PDF)
    normalized = [re.sub(r"\s+", " ", document[i].get_text()).upper() for i in range(document.page_count)]
    toc_end = next(i for i, text in enumerate(normalized) if "МЕТА КУРСОВОГО ПРОЄКТУ" in text) - 1
    pages = {}
    for title in titles:
        key = re.sub(r"\s+", " ", title).upper()[:40]
        for number in range(toc_end + 1, document.page_count):
            if key in normalized[number]:
                pages[title] = number + 1
                break
    return document.page_count, pages


def main():
    ctx = content_results.load_context(ROOT)
    ctx["counts"] = {"figures": 0, "tables": 0, "sources": 0}
    page_map, pages = {}, 0
    for _ in range(3):
        b, entries = build_once(page_map, pages, ctx)
        render_pdf()
        pages, page_map = locate_pages([title for _, title, _ in entries])
        ctx["counts"] = dict(b.counts)
    leftovers = [title for _, title, _ in entries if title not in page_map]
    print("pages:", pages, "counts:", ctx["counts"], "missing in toc:", leftovers)


if __name__ == "__main__":
    main()
