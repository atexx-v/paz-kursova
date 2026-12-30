import os

FR = [
    ["FR-1", "Перевірка готовності ArduPilot і потрібних тем та сервісів ROS 2",
     "mission_node: очікування /scan, /map, /ap/v1/status і сервісів, виклик prearm_check", "T1"],
    ["FR-2", "Режим GUIDED, arm і зліт на задану висоту",
     "mission_node: послідовність ModeSwitch → ArmMotors → Takeoff", "T2"],
    ["FR-3", "Одометрія, LiDAR, карта, TF",
     "підписки на /odometry, /scan, /map; odom_tf; slam_toolbox", "T1"],
    ["FR-4", "Маршрут щонайменше з чотирьох точок",
     "params.yaml: route_offsets (5 точок); перевірка у config_from_dict", "T2"],
    ["FR-5", "Модель сусідства та евристика за варіантом",
     "PlannerConfig: neighbors = 8, heuristic = diagonal, weight = 1,0", "модульні тести"],
    ["FR-6", "Побудова шляху алгоритмом варіанта",
     "Planner.plan, planner_node", "T2, T3"],
    ["FR-7", "Рух зі зменшенням швидкості біля точки",
     "follower: v = min(v_max, k·d)", "T2"],
    ["FR-8", "Контроль досягнення точки з допуском",
     "is_reached, утримання hold_time у follower_node", "T2, T5"],
    ["FR-9", "Перебудова шляху після зміни карти",
     "planner_node.check_path, WAIT_REPLAN у MissionLogic", "T4"],
    ["FR-10", "Зупинка перед перешкодою за LiDAR",
     "safety_node: stop_distance, critical_distance", "T4"],
    ["FR-11", "Автоматична посадка після останньої точки",
     "стан LAND, режим LAND", "T2"],
    ["FR-12", "Безпечний стан при втраті даних, тайм-ауті, відсутності шляху",
     "MissionLogic.abort, тайм-аути у mission_node", "модульні тести"],
    ["FR-13", "Журналювання станів, команд, помилок, результатів",
     "logger_node: events.log, trajectory.csv, metrics.json", "усі"],
]

NFR = [
    ["NFR-1", "Повторний запуск без ручного введення команд", "scripts/start_sim.sh, run_mission.sh"],
    ["NFR-2", "Параметри винесено з коду", "config/params.yaml, параметри ROS 2, аргументи launch"],
    ["NFR-3", "Запуск з репозиторію за інструкцією", "README.md, scripts/deploy.sh, build.sh"],
    ["NFR-4", "Коректне завершення вузлів", "mission_node завершує роботу після посадки або помилки"],
    ["NFR-5", "Незалежне тестування компонентів", "каталог paz_nav/core без залежності від ROS 2"],
    ["NFR-6", "Польоти лише в симуляції", "використано лише Gazebo Sim і ArduPilot SITL"],
    ["NFR-7", "Поділ за відповідальністю", "вісім модулів core і сім вузлів"],
    ["NFR-8", "Заміна алгоритму без змін у виконанні", "PlannerConfig: сусіди, евристика, вага"],
    ["NFR-9", "Нові маршрути та сценарії без переписування", "route_offsets, obstacle_node, launch-аргументи"],
    ["NFR-10", "Обмежена відповідальність, без дублювання", "малі функції та класи в core"],
    ["NFR-11", "Алгоритми тестуються без симулятора", "70+ модульних тестів без ROS 2"],
    ["NFR-12", "Автоматизовані модульні тести", "pytest, покриття виміряно pytest-cov"],
]

NODES = [
    ["odom_tf", "Одометрія → TF odom → base_link, статичний map → odom"],
    ["slam_toolbox", "Побудова та оновлення карти /map за /scan і TF"],
    ["planner", "Розширення карти, A*, скорочення шляху; виявлення блокування шляху"],
    ["path_follower", "Команди швидкості, перемикання проміжних вузлів, перевірка допуску"],
    ["safety_monitor", "Мінімальна відстань за LiDAR, зупинка, тайм-аут датчиків"],
    ["mission_manager", "Автомат станів місії, сервіси ArduPilot, перемикання цілей"],
    ["logger", "Траєкторія, події, показники експерименту"],
    ["obstacle_spawner", "Створення статичної та динамічної перешкоди в Gazebo"],
]

TOPICS = [
    ["/odometry", "nav_msgs/Odometry", "Gazebo (міст)", "odom_tf, planner, follower, safety, mission, logger"],
    ["/scan", "sensor_msgs/LaserScan", "Gazebo (міст)", "slam_toolbox, safety, mission"],
    ["/map", "nav_msgs/OccupancyGrid", "slam_toolbox", "planner, mission"],
    ["/paz/goal", "geometry_msgs/PoseStamped", "mission", "planner, follower"],
    ["/paz/path", "nav_msgs/Path", "planner", "follower, obstacle_spawner"],
    ["/paz/event", "std_msgs/String (JSON)", "усі вузли", "mission, logger, obstacle_spawner"],
    ["/paz/control", "std_msgs/String", "mission, safety", "follower"],
    ["/paz/state", "std_msgs/String", "mission", "logger, obstacle_spawner"],
    ["/ap/v1/cmd_vel", "geometry_msgs/TwistStamped", "follower", "ArduPilot (micro-ROS)"],
    ["/ap/v1/status", "ardupilot_msgs/Status", "ArduPilot", "mission"],
]


def chapter2(b, figures_dir):
    b.heading1("Вимоги та проєктування системи", numbered=True)

    b.heading2("2.1", "Функціональні вимоги")
    b.text("Вимоги сформульовано за розділом 5 методичних вказівок і наведено в таблиці %s. Для кожної вимоги визначено, яким компонентом "
           "вона реалізується та яким сценарієм перевіряється. Опис сценаріїв Т1–Т5 наведено в підрозділі 3.3." % b.table_label())
    b.table("Функціональні вимоги та їх реалізація", [["Код", "Вимога", "Реалізація", "Перевірка"]] + FR,
            [1.5, 5.0, 6.8, 2.7], size=11)

    b.heading2("2.2", "Нефункціональні вимоги")
    b.text("Нефункціональні вимоги стосуються якості коду, конфігурованості й відтворюваності (таблиця %s). Основний підхід: "
           "уся логіка планування, обробки карти, обчислення похибки та перемикання станів розміщена в пакеті "
           "paz_nav.core, який не імпортує ROS 2. Вузли ROS 2 лише передають дані між повідомленнями та цими класами." % b.table_label())
    b.table("Нефункціональні вимоги та їх реалізація", [["Код", "Вимога", "Реалізація"]] + NFR,
            [1.8, 6.5, 8.2], size=11)

    b.heading2("2.3", "Архітектура системи")
    b.text("Система складається з трьох груп компонентів. Перша група – симуляція: Gazebo Sim, ArduPilot SITL та "
           "агент micro-ROS. Друга – перцепція: перетворення одометрії на TF і побудова карти. Третя – власні вузли "
           "планування та керування. Структурну схему наведено на рисунку %s." % b.figure_label())
    b.figure(os.path.join(figures_dir, "architecture.png"), "Структурна схема системи", 15.0)
    b.text("Склад вузлів та їх призначення подано в таблиці %s. Кожен вузол виконує одну задачу, що відповідає "
           "рекомендованій архітектурі методичних вказівок." % b.table_label())
    b.table("Вузли системи", [["Вузол", "Призначення"]] + NODES, [4.0, 12.5], size=12)

    b.heading2("2.4", "Обмін даними між вузлами")
    b.text("Вузли обмінюються стандартними повідомленнями ROS 2. Для подій і керуючих команд використано "
           "std_msgs/String з коротким JSON-об’єктом: тип події та потрібні поля. Це дозволило не вводити власні "
           "типи повідомлень і додавати нові події без зміни інтерфейсів. Перелік тем подано в таблиці %s."
           % b.table_label())
    b.table("Теми ROS 2", [["Тема", "Тип", "Публікує", "Підписані"]] + TOPICS, [3.2, 4.3, 3.2, 5.8], size=10.5)
    b.text("Тема /paz/goal і /paz/state опубліковані з якістю сервісу transient local, тому вузол, що запустився "
           "пізніше, одразу отримує поточну ціль і стан. Карта /map також має transient local, як і в slam_toolbox.")

    b.heading2("2.5", "Автомат станів місії")
    b.text("Логіку місії реалізовано як скінченний автомат у класі MissionLogic. Стани: INIT, WAIT_READY, TAKEOFF, "
           "PLAN, FOLLOW, WAIT_REPLAN, LAND, DONE та SAFE_STATE. Переходи показано на рисунку %s. Події, що не "
           "відповідають поточному стану, ігноруються, а термінальні стани DONE і SAFE_STATE не можуть бути змінені."
           % b.figure_label())
    b.figure(os.path.join(figures_dir, "states.png"), "Діаграма станів місії", 15.0)
    b.text("Перехід у SAFE_STATE виконується в разі відсутності шляху, перевищення часу зльоту, ділянки чи місії, "
           "втрати даних сенсорів, неочікуваного роззброєння або перевищення дозволеної кількості перебудов "
           "маршруту (за замовчуванням 10). У безпечному стані горизонтальний рух зупиняється, а дрон переводиться "
           "в режим LAND.")
