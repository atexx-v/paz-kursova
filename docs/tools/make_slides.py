import html
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
FIGURES = os.path.join(DOCS, "figures")
OUT = os.path.join(DOCS, "presentation")
PAGES = os.path.join(OUT, "pages")
SLIDES = os.path.join(OUT, "slides")
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
sys.path.insert(0, HERE)

from make_figures import load_run

PINK = "#ff2d78"
INK = "#101014"

CSS = """
@font-face { font-family: 'Montserrat'; src: url('../fonts/Montserrat.ttf'); font-weight: 100 900; }
* { box-sizing: border-box; margin: 0; padding: 0; }
body { --bg: #fff; --fg: #101014; --acc: #ff2d78; --num: #101014; --stext: #101014; --muted: #8a8a96; --glyph: #ffe3ee;
       --wall: #101014; --route: #ff2d78; --dot: #101014; --chip: #ffe3ee; --chipfg: #c2185b; --mark: rgba(255,45,120,.18);
       --card: rgba(255,45,120,.06); }
body.pink { --bg: #f06b98; --fg: #101014; --acc: #101014; --num: #fff; --stext: #fff; --muted: #4d1429; --glyph: #f58cb0;
            --wall: #101014; --route: #fff; --dot: #101014; --chip: rgba(255,255,255,.28); --chipfg: #101014;
            --mark: rgba(16,16,20,.16); --card: rgba(255,255,255,.18); }
html, body { width: 1920px; height: 1080px; background: var(--bg); overflow: hidden; }
body { font-family: 'Montserrat', sans-serif; color: var(--fg); position: relative; }
body:not(.pink) { background-image: radial-gradient(#f6d7e3 2.5px, transparent 2.5px); background-size: 56px 56px; background-position: 28px 28px; }
body.pink { background-image: linear-gradient(135deg, #f0658f 0%, #f78cb1 100%); }
.blob { position: absolute; z-index: 0; border-radius: 50%; }
body:not(.pink) .blob { background: radial-gradient(circle, rgba(255,45,120,.20) 0%, rgba(255,45,120,0) 68%); }
body.pink .blob { background: radial-gradient(circle, rgba(255,255,255,.35) 0%, rgba(255,255,255,0) 68%); }
.p { color: var(--acc); background: linear-gradient(transparent 66%, var(--mark) 66%); }
.u { font-size: 0.46em; color: var(--acc); margin-left: 0.12em; letter-spacing: 0; font-weight: 800; background: none; }
.num { white-space: nowrap; color: var(--num); }
.code { display: flex; flex-direction: column; gap: 22px; }
.code div { font-family: 'Menlo', 'Courier New', monospace; font-size: 44px; font-weight: 700; padding: 26px 40px; border-radius: 28px; background: var(--chip); color: var(--fg); }
.code .s { color: var(--acc); }
.chips { display: flex; flex-wrap: wrap; gap: 14px; margin-top: 30px; }
.chip { font-size: 30px; font-weight: 700; padding: 12px 26px; border-radius: 40px; background: var(--chip); color: var(--chipfg); }
.deco { position: absolute; z-index: 0; }
.deco svg { display: block; width: 100%; height: 100%; }
.deco { border-radius: 56px; background: var(--card); padding: 34px; }
.glyph { position: absolute; z-index: 0; font-weight: 900; line-height: 0.8; letter-spacing: -10px; color: var(--glyph); white-space: nowrap; }
.head::before { content: ''; display: inline-block; width: 26px; height: 26px; border-radius: 50%; background: var(--acc); margin-right: 22px; vertical-align: middle; position: relative; top: -6px; }
.head { position: absolute; z-index: 2; left: 100px; top: 84px; font-size: 100px; font-weight: 900; line-height: 1.0;
        letter-spacing: -3px; max-width: 1180px; }
.body { position: absolute; z-index: 2; left: 100px; right: 100px; top: 250px; bottom: 90px; display: flex; flex-direction: column;
        justify-content: center; }
.bar { width: 120px; height: 14px; background: var(--acc); margin-bottom: 40px; border-radius: 7px; }
.big .num { font-weight: 900; line-height: 0.92; letter-spacing: -8px; }
.big .label { font-size: 58px; font-weight: 800; margin-top: 30px; line-height: 1.12; letter-spacing: -1px; }
.big .sub { font-size: 36px; font-weight: 500; color: var(--muted); margin-top: 18px; line-height: 1.3; }
.statement .text { color: var(--stext); font-size: 112px; font-weight: 900; line-height: 1.08; letter-spacing: -3px; max-width: 1500px; }
.statement .sub { font-size: 38px; font-weight: 500; color: var(--muted); margin-top: 36px; }
.cols { display: flex; gap: 40px; align-items: flex-start; }
.col { flex: 1; }
.col .num { font-weight: 900; line-height: 1; letter-spacing: -5px; }
.col .label { font-size: 40px; font-weight: 800; margin-top: 22px; line-height: 1.2; }
.col .sub { font-size: 28px; font-weight: 500; color: var(--muted); margin-top: 10px; }
.col.base .num { color: var(--acc); }
.col .num .u { color: var(--acc); }
.title .h { font-size: 128px; font-weight: 900; line-height: 1.02; letter-spacing: -5px; }
.title .sub { font-size: 38px; font-weight: 500; color: var(--muted); margin-top: 44px; line-height: 1.35; max-width: 1100px; }
.title .who { font-size: 36px; font-weight: 800; margin-top: 64px; line-height: 1.45; }
.image { position: absolute; z-index: 2; left: 100px; right: 100px; top: 240px; bottom: 80px; display: flex; gap: 48px; }
.image .pic { flex: 1 1 0; display: flex; flex-direction: column; min-width: 0; min-height: 0; }
.image img { flex: 1 1 0; min-height: 0; width: 100%; height: 100%; object-fit: contain; }
.image .c2 { font-size: 30px; font-weight: 700; color: #8a8a96; text-align: center; margin-top: 12px; }
"""


def esc(text):
    value = html.escape(text)
    return re.sub(r"\*\*(.+?)\*\*", r'<span class="p">\1</span>', value)


def num(text):
    if "|" in text:
        value, unit = text.split("|", 1)
        return "%s<span class='u'>%s</span>" % (html.escape(value), html.escape(unit))
    return html.escape(text)


def drone_svg():
    props = ""
    for index, (x, y) in enumerate([(78, 78), (322, 78), (78, 322), (322, 322)]):
        angle = 20 + index * 37
        props += ("<g transform='translate(%d %d)'><circle r='64' fill='%s' fill-opacity='.16' stroke='%s' stroke-width='3'/>"
                  "<ellipse rx='60' ry='10' fill='%s' transform='rotate(%d)'/>"
                  "<ellipse rx='60' ry='10' fill='%s' transform='rotate(%d)'/>"
                  "<circle r='11' fill='%s' stroke='#fff' stroke-width='4'/></g>" % (x, y, PINK, PINK, INK, angle, INK, angle + 90, PINK))
    return ("<svg viewBox='0 0 400 400'>"
            "<g transform='rotate(45 200 200)'><rect x='36' y='187' width='328' height='26' rx='13' fill='%s'/></g>"
            "<g transform='rotate(-45 200 200)'><rect x='36' y='187' width='328' height='26' rx='13' fill='%s'/></g>"
            "%s<rect x='136' y='158' width='128' height='84' rx='30' fill='%s' stroke='#fff' stroke-width='6'/>"
            "<circle cx='200' cy='200' r='20' fill='%s'/><circle cx='200' cy='200' r='8' fill='#fff'/>"
            "<rect x='176' y='166' width='48' height='7' rx='3.5' fill='#fff' fill-opacity='.75'/></svg>"
            % (INK, INK, props, PINK, INK))


def prop_svg():
    return ("<svg viewBox='-100 -100 200 200'><g transform='rotate(25)'>"
            "<ellipse cx='48' cy='0' rx='52' ry='15' fill='%s'/><ellipse cx='-48' cy='0' rx='52' ry='15' fill='%s'/>"
            "<circle r='17' fill='%s'/><circle r='7' fill='#fff'/></g></svg>" % (PINK, PINK, INK))


def maze_svg(highlight=False):
    walls = json.load(open(os.path.join(HERE, "maze_walls.json")))
    lines = "".join("<line x1='%s' y1='%s' x2='%s' y2='%s'/>" % (a, -b, c, -d) for a, b, c, d in walls)
    run = load_run("V2")
    path = " ".join("%.2f,%.2f" % (x, -y) for _, x, y, _ in run["trajectory"][::12])
    extra = ("<polyline points='%s' fill='none' stroke='var(--route)' stroke-width='0.34' stroke-linecap='round' "
             "stroke-linejoin='round'/>" % path)
    for tx, ty in run["metrics"]["targets"]:
        extra += "<circle cx='%.2f' cy='%.2f' r='0.62' fill='var(--route)' stroke='var(--bg)' stroke-width='0.2'/>" % (tx, -ty)
    extra += "<circle cx='0' cy='0' r='0.7' fill='var(--dot)' stroke='var(--bg)' stroke-width='0.2'/>"
    if highlight:
        extra += "<line x1='-7' y1='-7' x2='-7' y2='7' stroke='var(--route)' stroke-width='0.7' stroke-linecap='round'/>"
    return ("<svg viewBox='-11 -11 22 22'><g stroke='var(--wall)' stroke-width='0.36' stroke-linecap='round'>%s</g>%s</svg>"
            % (lines, extra))


def deco(kind, x, y, size, rotate=0):
    if kind not in ("maze", "maze_wall"):
        return ""
    svg = maze_svg(kind == "maze_wall")
    return ("<div class='deco' style='left:%dpx;top:%dpx;width:%dpx;height:%dpx'>%s</div>" % (x, y, size, size, svg))


def glyph(text, x, y, size, rotate=0):
    vertical = "top:-60px" if y < 300 else "bottom:-70px"
    return ("<div class='glyph' style='right:70px;%s;font-size:%dpx'>%s</div>"
            % (vertical, min(size, 520), html.escape(text)))


def head(text):
    return "<div class='head'>%s</div>" % esc(text)


def chips(sub):
    if not sub:
        return ""
    return "<div class='chips'>%s</div>" % "".join("<span class='chip'>%s</span>" % esc(part) for part in sub.split(" · "))


def big(title, number, label, sub="", size=420, unit=None):
    unit_html = "<span class='u'>%s</span>" % html.escape(unit.strip()) if unit else ""
    return (head(title) + "<div class='body big'><div class='num' style='font-size:%dpx'>%s%s</div>"
            "<div class='label'>%s</div>%s</div>" % (size, num(number), unit_html, esc(label), chips(sub)))


def statement(text, sub="", size=112, title=None, maxw=1500):
    return ((head(title) if title else "") + "<div class='body statement' style='top:%dpx'><div class='text' style='font-size:%dpx;max-width:%dpx'>%s</div>%s</div>"
            % (330 if title else 140, size, maxw, esc(text), chips(sub)))


def triple(title, items, size=210, base=None):
    cols = []
    for index, item in enumerate(items):
        number, label = item[0], item[1]
        sub = item[2] if len(item) > 2 else ""
        css = "col base" if base == index else "col"
        cols.append("<div class='%s'><div class='num' style='font-size:%dpx'>%s</div><div class='label'>%s</div>%s</div>"
                    % (css, size, num(number), esc(label), "<div class='sub'>%s</div>" % esc(sub) if sub else ""))
    return head(title) + "<div class='body'><div class='cols'>%s</div></div>" % "".join(cols)


def image(title, files, captions=None):
    pics = []
    for index, name in enumerate(files):
        c2 = "<div class='c2'>%s</div>" % esc(captions[index]) if captions else ""
        pics.append("<div class='pic'><img src='file://%s'>%s</div>" % (os.path.join(FIGURES, name), c2))
    return head(title) + "<div class='image'>%s</div>" % "".join(pics)


def blob(index):
    spots = [(1300, -300, 900), (-300, 600, 800), (1400, 500, 900), (-250, -250, 800)]
    x, y, size = spots[index % len(spots)]
    return "<div class='blob' style='left:%dpx;top:%dpx;width:%dpx;height:%dpx'></div>" % (x, y, size, size)


def code(title, lines):
    rows = "".join("<div>%s%s</div>" % ("<span class='s'>$</span> " if line.startswith("scripts") else "&emsp;", html.escape(line)) for line in lines)
    return head(title) + "<div class='body'><div class='code'>%s</div></div>" % rows


def comma(text):
    return text.replace(".", ",")


def build():
    runs = {name: load_run(name) for name in ("T2", "T3", "T4", "T5_tol_0.10", "T5_tol_0.20", "T5_tol_0.40")}
    metrics = {name: run["metrics"] for name, run in runs.items()}
    errors = [sum(metrics[n]["waypoint_errors_m"]) / len(metrics[n]["waypoint_errors_m"])
              for n in ("T5_tol_0.10", "T5_tol_0.20", "T5_tol_0.40")]
    times = [metrics[n]["mission_time_s"] for n in ("T2", "T3", "T4")]

    slides = []

    def add(section, weight, body, decor=""):
        slides.append({"section": section, "weight": weight, "body": blob(len(slides)) + decor + body})

    title = ("<div class='body title' style='top:0;bottom:0'><div class='bar'></div>"
             "<div class='h'>Автономний політ <span class='p'>дрона</span><br>в лабіринті</div>"
             "<div class='who'>Курсовий проєкт · варіант 5<br><span style='font-weight:500;color:#6b6b76'>"
             "Вишневський Артем, ІР-33 · Керівник: Антон Шихмат</span></div></div>")
    add("A", 14, title, glyph("</>", 0, 600, 520))
    add("A", 10, statement("Дрон **сам** злітає, **летить** по точках, **будує карту**, **обходить** перешкоди й **сідає**",
                           title="Що робить система"),
        glyph("[ ]", 1280, 650, 560, 8) + deco("prop", 1560, 700, 300, 20))
    add("A", 5, big("Маршрут", "5", "контрольних точок", "варіант R05", 460), deco("maze", 1000, 250, 800))
    add("A", 6, big("Алгоритм", "A*", "варіант B", "діагональна евристика · 8 сусідів · вага 1,0", 460),
        glyph("{ }", 1060, 220, 640, -4) + deco("drone", 1380, 640, 440, 16))
    add("A", 5, big("Відступ від стін", "0,6", "безпечна відстань", "", 480, "м"), deco("prop", 1330, 500, 620, 10))
    add("A", 5, big("Швидкість", "0,5", "гранична швидкість руху", "", 480, "м/с"), deco("drone", 1330, 620, 640, -10))
    add("A", 9, triple("Що досліджуємо", [("0,10|м", "допуск"), ("0,20|м", "базовий допуск"), ("0,40|м", "допуск")], 200, base=1),
        glyph("//", 1180, 560, 560) + deco("prop", 120, 760, 300))
    add("A", 9, statement("Точка 4 лежала **на стіні**. Зсув до польоту: Δx **7,0 → 6,3**", "це описано в записці",
                          title="Одна правка маршруту", maxw=1050), deco("maze_wall", 1200, 520, 640))
    add("B", 14, image("Архітектура", ["architecture.png"]), deco("prop", 1540, 60, 260) + glyph("[ ]", 1280, -20, 360))
    add("B", 9, triple("Надійність", [("74", "модульні тести"), ("98,9|%", "покриття коду core"), ("7", "вузлів ROS 2")], 230),
        glyph("{ }", 980, 520, 640) + deco("drone", 1520, 790, 360, 12))
    add("C", 9, big("Як думає дрон", "f = g + h", "A*: пройдена вартість + евристика", "h = dx + dy + (√2 − 2) × min(dx, dy)", 250),
        glyph("A*", 1180, 460, 700) + deco("prop", 1580, 40, 260))
    add("C", 7, big("Карта", "+0,6", "стіни розширюються", "", 420, "м"), deco("maze", 1260, 360, 600))
    add("C", 8, statement("Зона довкола цілі **звільняється**: точки 1, 2 і 5 лежать за **0,5 м** від стін",
                          title="Особливий випадок", size=96), deco("prop", 1480, 60, 330))
    add("C", 8, statement("Шлях **скорочується**, доки між точками є **пряма видимість**", title="Скорочення шляху", size=104),
        glyph("[ ]", 1280, 620, 560, 6))
    add("C", 10, statement("Нова перешкода → **стоп** → **1,5 с** на карту → **новий шлях**", title="Реакція на перешкоду", size=104, maxw=1150),
        deco("drone", 1300, 560, 560, -8))
    add("D", 12, image("Автомат станів", ["states.png"]), deco("prop", 1560, 40, 250))
    add("D", 9, triple("Безпека", [("0,5|м", "зупинка перед перешкодою"), ("0,3|м", "критична відстань"),
                                   ("SAFE", "збій → безпечна посадка")], 230),
        glyph("//", 1200, 560, 560) + deco("prop", 130, 780, 280))
    add("E", 12, statement("**Запуск**, **зліт**, **перешкоди**, **нова траєкторія**, **посадка**", title="Демонстрація", size=104, maxw=1150),
        deco("drone", 1300, 520, 620, -10))
    add("E", 10, code("Запуск із репозиторію", ["scripts/start_sim.sh",
                                                 "scripts/run_mission.sh V2 obstacle_mode:=both",
                                                 "obstacle_x:=0.75 obstacle_y:=2.10"]),
        glyph("</>", 0, 600, 520))
    add("F", 8, big("Результат", "5/5", "точок у кожному польоті", "усі польоти успішні", 480), deco("drone", 1130, 300, 760, 12))
    add("F", 10, triple("Час місії", [("%.0f|с" % times[0], "Т2 · без перешкод"), ("%.0f|с" % times[1], "Т3 · статична"),
                                      ("%.0f|с" % times[2], "Т4 · динамічна")], 250)
        + "<div class='chips' style='position:absolute;left:100px;bottom:96px;z-index:2'><span class='chip'>"
          "серія експериментів Т2–Т4 · у відео окремі запуски: 219 і 234 с</span></div>", glyph("[ ]", 1260, 660, 420))
    add("F", 6, big("Точність", "≈0,1", "найбільша похибка в точці", "", 460, "м"), deco("prop", 1330, 540, 560, 14))
    add("F", 6, big("Дистанція", "0,5", "найближче за даними LiDAR", "", 460, "м"), deco("maze", 1180, 380, 620))
    add("F", 9, image("Траєкторії", ["route_V2.png", "route_T4.png"],
                      ["відео V2 · статична і динамічна", "сценарій Т4 · динамічна"]))
    add("F", 9, image("Допустима помилка", ["tolerance.png"]), deco("prop", 1560, 40, 250))
    add("F", 10, triple("Середня похибка", [(comma("%.3f|м" % errors[0]), "допуск 0,10 м"),
                                            (comma("%.3f|м" % errors[1]), "допуск 0,20 м (база)"),
                                            (comma("%.3f|м" % errors[2]), "допуск 0,40 м")], 170, base=1),
        glyph("//", 1200, 600, 520))
    add("G", 10, triple("Підсумок", [("5/5", "точок у польоті"), ("0,19|м", "найбільша похибка"), ("98,9|%", "покриття тестами")], 220),
        deco("prop", 1560, 40, 260))
    add("G", 9, "<div class='body title' style='top:200px'><div class='bar'></div><div class='h'>Дякую<br>за <span class='p'>увагу</span></div>"
                "<div class='who'><span class='p'>github.com/atexx-v/paz-kursova</span></div></div>",
        deco("drone", 1060, 260, 820, -14) + glyph("</>", 1300, 30, 420, 6))

    pink = {3, 6, 10, 13, 20, 23, 27}
    themes = ["pink" if index in pink else "" for index in range(1, len(slides) + 1)]
    assert len(themes) == len(slides), (len(themes), len(slides))
    os.makedirs(PAGES, exist_ok=True)
    os.makedirs(SLIDES, exist_ok=True)
    plan = []
    for index, slide in enumerate(slides, 1):
        path = os.path.join(PAGES, "p%02d.html" % index)
        with open(path, "w", encoding="utf-8") as stream:
            stream.write("<!doctype html><html lang='uk'><head><meta charset='utf-8'><style>%s</style></head><body class='%s'>%s</body></html>"
                         % (CSS, themes[index - 1], slide["body"]))
        png = os.path.join(SLIDES, "s%02d.png" % index)
        for attempt in range(4):
            result = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                                     "--allow-file-access-from-files", "--no-first-run", "--user-data-dir=/tmp/paz_chrome",
                                     "--force-device-scale-factor=1", "--window-size=1920,1080",
                                     "--virtual-time-budget=4000", "--screenshot=%s" % png, "file://%s" % path],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if result.returncode == 0 and os.path.exists(png):
                break
        else:
            raise RuntimeError("не вдалося відрендерити слайд %d" % index)
        plan.append({"index": index, "section": slide["section"], "weight": slide["weight"],
                     "image": os.path.relpath(png, OUT)})
    with open(os.path.join(OUT, "timeline.json"), "w", encoding="utf-8") as stream:
        json.dump(plan, stream, ensure_ascii=False, indent=1)
    print("слайдів:", len(slides))


if __name__ == "__main__":
    build()
