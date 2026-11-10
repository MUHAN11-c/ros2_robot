#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 DiffBot launch 的进程、插件和数据关系画成可打印的 A4 PDF。

页面单位是 pt（1 pt = 1/72 英寸）。A4 为 595.27 x 841.89 pt。
左右边距 42 pt，约 14.8 mm，适合家用打印机不裁切正文。
事实来自本实验的 diffbot.launch.py、控制器 YAML，以及 Jazzy 的 spawner / controller_manager。
"""

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import Color, white
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

# 微软雅黑负责正文，黑体负责标题。两者都覆盖简体中文与本图里的英文标识符。
pdfmetrics.registerFont(TTFont("YaHei", "/home/mu/.local/share/fonts/chinese/msyh.ttf"))
pdfmetrics.registerFont(TTFont("Hei", "/home/mu/.local/share/fonts/chinese/SimHei.ttf"))
pdfmetrics.registerFont(
    TTFont("Mono", "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf")
)

PAGE_W, PAGE_H = A4
LEFT = 42
RIGHT = 42
CONTENT_W = PAGE_W - LEFT - RIGHT
FOOTER_TOP = 46  # 正文不得低于这条线

INK = Color(0.11, 0.14, 0.19)
MUTED = Color(0.32, 0.38, 0.45)
RULE = Color(0.83, 0.86, 0.90)
PAPER = Color(0.985, 0.982, 0.972)

# 颜色同时承担类别：绿=常驻进程，橙=短命进程，蓝=控制器插件，青=硬件插件，灰=显示。
RESIDENT = Color(0.12, 0.45, 0.32)
RESIDENT_BG = Color(0.91, 0.96, 0.93)
TRANSIENT = Color(0.72, 0.34, 0.12)
TRANSIENT_BG = Color(0.99, 0.95, 0.90)
PLUGIN = Color(0.12, 0.31, 0.54)
PLUGIN_BG = Color(0.91, 0.95, 0.98)
HARDWARE = Color(0.08, 0.42, 0.42)
HARDWARE_BG = Color(0.90, 0.96, 0.95)
VIEWER = Color(0.29, 0.32, 0.36)
VIEWER_BG = Color(0.95, 0.95, 0.96)
SOURCE = Color(0.45, 0.38, 0.24)
SOURCE_BG = Color(0.97, 0.95, 0.91)

OUT = Path(__file__).with_name("diffbot-launch-关系图.pdf")
TOTAL_PAGES = 4


def wrap(text, font, size, max_w):
    """按宽度折行。英文标识符尽量整词换行，中文按字换行。"""
    lines = []
    for para in text.split("\n"):
        if para == "":
            lines.append("")
            continue
        tokens = []
        ascii_buf = ""
        for ch in para:
            # 空格单独成词，便于行尾丢掉；其余 ASCII 粘成标识符。
            if " " < ch <= "~":
                ascii_buf += ch
            else:
                if ascii_buf:
                    tokens.append(ascii_buf)
                    ascii_buf = ""
                tokens.append(ch)
        if ascii_buf:
            tokens.append(ascii_buf)

        current = ""
        for tok in tokens:
            if current and pdfmetrics.stringWidth(current + tok, font, size) <= max_w:
                current += tok
                continue
            if current:
                lines.append(current.rstrip())
                current = ""
            if tok.strip() == "":
                continue
            piece = tok.lstrip()
            if pdfmetrics.stringWidth(piece, font, size) <= max_w:
                current = piece
                continue
            # 单个标识符比行宽还长时才拆开。
            buf = ""
            for ch in piece:
                if pdfmetrics.stringWidth(buf + ch, font, size) <= max_w:
                    buf += ch
                else:
                    if buf:
                        lines.append(buf)
                    buf = ch
            current = buf
        if current.strip():
            lines.append(current.rstrip())
    return lines


def card_body_height(n_lines, body_size):
    """与 draw_card 的正文起点一致：距顶 48 pt 起笔，末行下留 12 pt。"""
    step = body_size + 3.4
    return 48 + max(0, n_lines - 1) * step + 12


def chrome(c, page, section):
    """页眉页脚。页眉线以下、页脚线以上才放正文。"""
    c.setFillColor(INK)
    c.setFont("Hei", 8)
    c.drawString(LEFT, PAGE_H - 28, "DIFFBOT")
    c.setFillColor(MUTED)
    c.setFont("YaHei", 8)
    c.drawString(LEFT + 52, PAGE_H - 28, "diffbot.launch.py")
    c.setFillColor(INK)
    c.setFont("YaHei", 8)
    c.drawRightString(PAGE_W - RIGHT, PAGE_H - 28, section)
    c.setStrokeColor(INK)
    c.setLineWidth(1.1)
    c.line(LEFT, PAGE_H - 36, PAGE_W - RIGHT, PAGE_H - 36)

    c.setStrokeColor(RULE)
    c.setLineWidth(0.6)
    c.line(LEFT, 32, PAGE_W - RIGHT, 32)
    c.setFillColor(MUTED)
    c.setFont("YaHei", 7.5)
    c.drawString(LEFT, 18, "依据本实验 launch、控制器 YAML 与 Jazzy controller_manager 源码整理")
    c.drawRightString(PAGE_W - RIGHT, 18, f"{page}  /  {TOTAL_PAGES}")


def rounded_card(c, x, y, w, h, accent, bg):
    """y 为底边。左边 3 pt 色条用来在黑白打印时仍能区分类别。"""
    c.setFillColor(bg)
    c.setStrokeColor(accent)
    c.setLineWidth(1.15)
    c.roundRect(x, y, w, h, 6, fill=1, stroke=1)
    c.setFillColor(accent)
    c.rect(x + 1.4, y + 8, 3.2, h - 16, fill=1, stroke=0)


def draw_card(c, x, y, w, h, accent, bg, kicker, title, body, body_size=8.4):
    """固定高度卡片。正文放不下时打印警告，方便改版面而不是静默裁切。"""
    rounded_card(c, x, y, w, h, accent, bg)
    text_w = w - 24
    c.setFillColor(accent)
    c.setFont("Hei", 7.4)
    c.drawString(x + 14, y + h - 16, kicker)
    c.setFillColor(INK)
    c.setFont("Hei", 10)
    title_w = pdfmetrics.stringWidth(title, "Hei", 10)
    if title_w > text_w:
        print(f"标题超宽 {title!r}: {title_w:.1f} > {text_w:.1f}")
    c.drawString(x + 14, y + h - 32, title)
    c.setFillColor(INK)
    c.setFont("YaHei", body_size)
    cursor = y + h - 48
    for line in body:
        if pdfmetrics.stringWidth(line, "YaHei", body_size) > text_w + 0.5:
            print(f"正文超宽 {line!r}")
        if cursor < y + 8:
            print(f"正文超高，被卡片裁切: {line!r}")
            break
        c.drawString(x + 14, cursor, line)
        cursor -= body_size + 3.4


def down_arrow(c, x, y_from, y_to):
    """从上往下的实线箭头。y_from > y_to，箭头尖在 y_to。"""
    c.setStrokeColor(INK)
    c.setFillColor(INK)
    c.setLineWidth(1.05)
    head = 6.5
    c.line(x, y_from, x, y_to + head - 0.5)
    path = c.beginPath()
    path.moveTo(x, y_to)
    path.lineTo(x - 3.8, y_to + head)
    path.lineTo(x + 3.8, y_to + head)
    path.close()
    c.drawPath(path, fill=1, stroke=0)


def label_near(c, x, y, text, align="left"):
    c.setFillColor(MUTED)
    c.setFont("YaHei", 7.4)
    if align == "left":
        c.drawString(x, y, text)
    else:
        c.drawRightString(x, y, text)


def legend(c, x, y):
    """图例基线 y。返回占用高度。"""
    items = [
        (RESIDENT, RESIDENT_BG, "常驻进程"),
        (TRANSIENT, TRANSIENT_BG, "短命进程"),
        (PLUGIN, PLUGIN_BG, "控制器插件"),
        (HARDWARE, HARDWARE_BG, "硬件插件"),
        (VIEWER, VIEWER_BG, "只显示"),
        (SOURCE, SOURCE_BG, "输入文件"),
    ]
    cursor = x
    for accent, bg, name in items:
        c.setFillColor(bg)
        c.setStrokeColor(accent)
        c.setLineWidth(0.9)
        c.roundRect(cursor, y - 3, 12, 12, 2, fill=1, stroke=1)
        c.setFillColor(INK)
        c.setFont("YaHei", 8)
        c.drawString(cursor + 16, y, name)
        cursor += 16 + pdfmetrics.stringWidth(name, "YaHei", 8) + 14
    return 16


def page_overview(c):
    chrome(c, 1, "01   谁在谁里面")
    y = PAGE_H - 58
    c.setFillColor(INK)
    c.setFont("Hei", 18)
    c.drawString(LEFT, y, "四个进程，一套控制回路")
    y -= 16
    c.setFillColor(MUTED)
    c.setFont("YaHei", 8)
    cmd = "ros2 launch ros2_control_demo_example_2 diffbot.launch.py    use_mock_hardware:=true    gui:=true"
    c.drawString(LEFT, y, cmd)

    y -= 12
    lead = (
        "ros2_control_node 已经启动，只说明工厂开门：它订阅 /robot_description，加载硬件，并以 10 Hz 空转。"
        "控制器不会因此出现。spawner 是并列的另一个进程，通过服务把两个插件装进工厂，成功后退出。"
    )
    lead_lines = wrap(lead, "YaHei", 9, CONTENT_W - 20)
    lead_h = 10 + len(lead_lines) * 13 + 8
    y -= lead_h
    c.setFillColor(PAPER)
    c.setStrokeColor(RULE)
    c.setLineWidth(0.8)
    c.roundRect(LEFT, y, CONTENT_W, lead_h, 5, fill=1, stroke=1)
    c.setFillColor(INK)
    c.setFont("YaHei", 9)
    text_y = y + lead_h - 16
    for line in lead_lines:
        c.drawString(LEFT + 10, text_y, line)
        text_y -= 13

    y -= 18
    legend(c, LEFT, y)
    y -= 18

    gap_col = 16
    col_w = (CONTENT_W - gap_col) / 2
    left_x = LEFT
    right_x = LEFT + col_w + gap_col
    src_h = card_body_height(2, 8.4)
    src_bottom = y - src_h
    draw_card(
        c, left_x, src_bottom, col_w, src_h, SOURCE, SOURCE_BG,
        "模型输入", "diffbot.urdf.xacro",
        ["launch 传入 use_mock_hardware:=true", "xacro 展开成一整份 URDF 文本"],
    )
    draw_card(
        c, right_x, src_bottom, col_w, src_h, SOURCE, SOURCE_BG,
        "控制器输入", "diffbot_controllers.yaml",
        ["类型、左右轮关节名、轮距与轮半径", "由 spawner 的 --param-file 送入"],
    )

    arrow_gap = 30
    mid_h = 108
    mid_top = src_bottom - arrow_gap
    mid_bottom = mid_top - mid_h
    down_arrow(c, left_x + col_w / 2, src_bottom - 2, mid_top + 2)
    down_arrow(c, right_x + col_w / 2, src_bottom - 2, mid_top + 2)
    label_near(c, left_x + col_w / 2 + 8, (src_bottom + mid_top) / 2 - 2, "xacro 命令")
    label_near(c, right_x + col_w / 2 - 8, (src_bottom + mid_top) / 2 - 2, "--param-file", "right")

    draw_card(
        c, left_x, mid_bottom, col_w, mid_h, RESIDENT, RESIDENT_BG,
        "常驻进程", "robot_state_publisher",
        ["把 URDF 发到 /robot_description", "订阅 /joint_states", "发布连杆 TF 到 /tf 与 /tf_static"],
    )
    draw_card(
        c, right_x, mid_bottom, col_w, mid_h, TRANSIENT, TRANSIENT_BG,
        "短命进程    装完即退出", "spawner",
        ["与 ros2_control_node 并列，不是它的子进程", "调用 load、configure、switch 服务", "exit 0 之后不再出现在进程列表里"],
    )

    factory_gap = 32
    view_bottom = 50
    view_h = 56
    factory_bottom = view_bottom + view_h + 16
    factory_top = mid_bottom - factory_gap
    factory_h = factory_top - factory_bottom
    if factory_h < 210:
        print("第 1 页工厂框过矮", factory_h)
    down_arrow(c, left_x + col_w / 2, mid_bottom - 2, factory_top + 2)
    down_arrow(c, right_x + col_w / 2, mid_bottom - 2, factory_top + 2)
    label_near(c, left_x + col_w / 2 + 8, (mid_bottom + factory_top) / 2 + 2, "/robot_description")
    label_near(c, right_x + col_w / 2 - 8, (mid_bottom + factory_top) / 2 + 2, "三个服务", "right")

    c.setFillColor(RESIDENT_BG)
    c.setStrokeColor(RESIDENT)
    c.setLineWidth(1.6)
    c.roundRect(LEFT, factory_bottom, CONTENT_W, factory_h, 8, fill=1, stroke=1)
    c.setFillColor(RESIDENT)
    c.setFont("Hei", 8)
    c.drawString(LEFT + 14, factory_top - 16, "常驻进程")
    c.setFillColor(INK)
    c.setFont("Hei", 12)
    c.drawString(LEFT + 62, factory_top - 17, "ros2_control_node")
    c.setFillColor(MUTED)
    c.setFont("YaHei", 8)
    c.drawRightString(PAGE_W - RIGHT - 14, factory_top - 16, "节点名 controller_manager    update_rate = 10 Hz")

    inner_top = factory_top - 30
    inner_bottom = factory_bottom + 32
    inner_h = inner_top - inner_bottom
    inner_gap = 10
    inner_w = (CONTENT_W - 28 - 2 * inner_gap) / 3
    inner_x = LEFT + 14
    cards = [
        (HARDWARE, HARDWARE_BG, "硬件插件", "GenericSystem",
         ["mock_components", "由 URDF 的 ros2_control 段加载", "速度命令单位 rad/s", "位置由 dt = 0.1 s 积分"]),
        (PLUGIN, PLUGIN_BG, "控制器插件", "joint_state_broadcaster",
         ["读硬件状态接口", "发布 /joint_states", "位置 rad，速度 rad/s", "不订阅 /cmd_vel"]),
        (PLUGIN, PLUGIN_BG, "控制器插件", "diffbot_base_controller",
         ["类型 DiffDriveController", "订阅重映射后的 /cmd_vel", "写出左右轮速度 rad/s", "另发 /odom 与里程计 TF"]),
    ]
    for accent, bg, kicker, title, body in cards:
        # 英文插件名较长，标题用 8.5 pt，避免顶出卡片。
        rounded_card(c, inner_x, inner_bottom, inner_w, inner_h, accent, bg)
        c.setFillColor(accent)
        c.setFont("Hei", 7.2)
        c.drawString(inner_x + 12, inner_top - 14, kicker)
        c.setFillColor(INK)
        c.setFont("Hei", 8.2)
        if pdfmetrics.stringWidth(title, "Hei", 8.2) > inner_w - 20:
            print("内卡标题超宽", title)
        c.drawString(inner_x + 12, inner_top - 28, title)
        c.setFillColor(INK)
        c.setFont("YaHei", 7.6)
        line_y = inner_top - 44
        for line in body:
            if pdfmetrics.stringWidth(line, "YaHei", 7.6) > inner_w - 20:
                print("内卡正文超宽", line)
            c.drawString(inner_x + 12, line_y, line)
            line_y -= 11
        inner_x += inner_w + inner_gap

    c.setFillColor(RESIDENT)
    c.setFont("YaHei", 7.6)
    caption = "绿框内是同一个操作系统进程。spawner 不在框内；它退出后，框里的插件仍被每 0.1 s 调用一次。"
    if pdfmetrics.stringWidth(caption, "YaHei", 7.6) > CONTENT_W - 28:
        print("工厂说明超宽")
    c.drawString(LEFT + 14, factory_bottom + 12, caption)

    down_arrow(c, LEFT + CONTENT_W / 2, factory_bottom - 1, view_bottom + view_h + 1)
    rounded_card(c, LEFT, view_bottom, CONTENT_W, view_h, VIEWER, VIEWER_BG)
    c.setFillColor(VIEWER)
    c.setFont("Hei", 8)
    c.drawString(LEFT + 14, view_bottom + view_h - 16, "只显示")
    c.setFillColor(INK)
    c.setFont("Hei", 9)
    c.drawString(LEFT + 58, view_bottom + view_h - 16, "rviz2")
    view_lines = wrap(
        "gui:=true 才启动。读取 /tf、/odom 和模型，不写硬件，也不加载控制器。gui:=false 时这一框不存在。",
        "YaHei", 8, CONTENT_W - 24,
    )
    c.setFillColor(INK)
    c.setFont("YaHei", 8)
    line_y = view_bottom + view_h - 32
    for line in view_lines:
        if line_y < view_bottom + 6:
            print("显示框超高", line)
            break
        c.drawString(LEFT + 14, line_y, line)
        line_y -= 11

    if view_bottom < FOOTER_TOP:
        print("第 1 页侵入页脚", view_bottom)


def page_startup(c):
    chrome(c, 2, "02   启动时谁等谁")
    y = PAGE_H - 58
    c.setFillColor(INK)
    c.setFont("Hei", 18)
    c.drawString(LEFT, y, "工厂先开门，订单后到")
    y -= 18
    intro = "四个进程几乎同时被 launch 拉起。图中的先后是它们互相等待的结果，不是 launch 文件里的强制顺序。"
    c.setFillColor(MUTED)
    c.setFont("YaHei", 9)
    for line in wrap(intro, "YaHei", 9, CONTENT_W):
        c.drawString(LEFT, y, line)
        y -= 13

    steps = [
        (RESIDENT, RESIDENT_BG, "同时拉起",
         "launch 同时启动 robot_state_publisher、ros2_control_node、spawner，以及 gui 为 true 时的 rviz2。文件里没有“等管理器就绪再启动 spawner”的边，spawner 会自己等服务。"),
        (RESIDENT, RESIDENT_BG, "空工厂",
         "ros2_control_node 的节点名是 controller_manager，参数只有 update_rate = 10。它开始订阅 /robot_description。此时还没有差速控制器，10 Hz 循环无插件可调用。日志：Subscribing to '/robot_description'。"),
        (RESIDENT, RESIDENT_BG, "图纸到达",
         "robot_state_publisher 执行 xacro，把 URDF 字符串发到 /robot_description。这条消息只保留最后一份，晚到的订阅者也能收到。base_link 有惯量时会出现 KDL 警告，不阻止本页后面的步骤。"),
        (HARDWARE, HARDWARE_BG, "硬件就位",
         "管理器读取 URDF 的 ros2_control 段，加载 mock_components/GenericSystem，并开放三个服务：load_controller、configure_controller、switch_controller。日志：Resource Manager has been successfully initialized。"),
        (TRANSIENT, TRANSIENT_BG, "下单并离开",
         "spawner 写入 YAML 和重映射 -r ~/cmd_vel:=/cmd_vel，再对 joint_state_broadcaster 与 diffbot_base_controller 依次 load、configure、activate。日志出现 Configured and activated 后，该进程退出，返回码 0。"),
        (PLUGIN, PLUGIN_BG, "自己生产",
         "此后只剩 ros2_control_node。每 0.1 s：读硬件，调用两个控制器的 update，再写回硬件。ros2 control list_controllers 中两者都是 active；进程列表里已经没有 spawner。"),
    ]

    y -= 8
    rail_x = LEFT + 11
    card_x = LEFT + 36
    card_w = CONTENT_W - 36
    body_size = 8.6
    prepared = []
    cursor = y
    for accent, bg, title, body in steps:
        lines = wrap(body, "YaHei", body_size, card_w - 24)
        h = card_body_height(len(lines), body_size)
        cursor -= h
        prepared.append((accent, bg, title, lines, cursor, h))
        cursor -= 8
    if cursor < FOOTER_TOP:
        print("第 2 页侵入页脚", cursor)

    c.setStrokeColor(RULE)
    c.setLineWidth(1.4)
    c.line(rail_x, y - 4, rail_x, prepared[-1][4] + 8)

    n = 1
    for accent, bg, title, lines, bottom, h in prepared:
        cy = bottom + h / 2
        c.setFillColor(white)
        c.setStrokeColor(accent)
        c.setLineWidth(1.4)
        c.circle(rail_x, cy, 8, fill=1, stroke=1)
        c.setFillColor(accent)
        c.setFont("Hei", 8)
        c.drawCentredString(rail_x, cy - 3, str(n))
        draw_card(c, card_x, bottom, card_w, h, accent, bg, f"步骤 {n}", title, lines, body_size=8.6)
        n += 1

    # 时间线下面紧接着放等价命令，避免命令贴在页脚、中间却空一截。
    box_h = 72
    box_bottom = prepared[-1][4] - 12 - box_h
    if box_bottom >= FOOTER_TOP:
        rounded_card(c, LEFT, box_bottom, CONTENT_W, box_h, INK, PAPER)
        c.setFillColor(INK)
        c.setFont("Hei", 8.5)
        c.drawString(LEFT + 14, box_bottom + box_h - 16, "和 launch 里两个 Node 等价的命令")
        commands = [
            "ros2 run controller_manager ros2_control_node --ros-args -p update_rate:=10",
            "ros2 run controller_manager spawner joint_state_broadcaster diffbot_base_controller \\",
            "    --param-file <yaml> --controller-ros-args '-r ~/cmd_vel:=/cmd_vel'",
        ]
        c.setFont("Mono", 7.2)
        ty = box_bottom + box_h - 32
        for line in commands:
            if pdfmetrics.stringWidth(line, "Mono", 7.2) > CONTENT_W - 28:
                print("命令超宽", line)
            c.drawString(LEFT + 14, ty, line)
            ty -= 11


def page_runtime(c):
    chrome(c, 3, "03   spawner 退出之后")
    y = PAGE_H - 58
    c.setFillColor(INK)
    c.setFont("Hei", 18)
    c.drawString(LEFT, y, "一条速度指令怎么走完")
    y -= 18
    c.setFillColor(MUTED)
    c.setFont("YaHei", 9)
    c.drawString(LEFT, y, "这一页没有 spawner。它已经退出。下面每一步都发生在仍存活的进程里。")

    left_w = 338
    rail_x = LEFT + left_w + 14
    rail_w = CONTENT_W - left_w - 14
    flow_top = y - 16

    steps = [
        (VIEWER, VIEWER_BG, "操作者", "/cmd_vel",
         ["TwistStamped，不是旧的 Twist", "线速度 m/s，角速度 rad/s", "重映射前是 ~/cmd_vel"]),
        (PLUGIN, PLUGIN_BG, "控制器插件", "diffbot_base_controller",
         ["限幅：线速度 ±1.0 m/s", "角速度 ±1.0 rad/s", "轮距 0.10 m，半径 0.015 m", "输出左右轮速度，单位 rad/s"]),
        (RESIDENT, RESIDENT_BG, "常驻进程", "controller_manager",
         ["控制节拍 10 Hz，周期 0.1 s", "顺序：读硬件 → update → 写硬件", "两个控制器的 update 都在这一拍里"]),
        (HARDWARE, HARDWARE_BG, "硬件插件", "GenericSystem",
         ["calculate_dynamics = true", "位置 ← 位置 + 角速度 × 0.1 s", "位置单位 rad"]),
        (PLUGIN, PLUGIN_BG, "控制器插件", "joint_state_broadcaster",
         ["收集轮子位置与速度", "发布 /joint_states", "供 robot_state_publisher 计算 TF"]),
        (RESIDENT, RESIDENT_BG, "常驻进程 + 显示", "TF 与 rviz2",
         ["robot_state_publisher 发布 /tf", "rviz2 画出底盘和轮子", "gui:=false 时没有窗口，TF 仍在"]),
    ]

    box_h = 92
    arrow_h = 14
    cursor_top = flow_top
    for accent, bg, kicker, title, body in steps:
        bottom = cursor_top - box_h
        draw_card(c, LEFT, bottom, left_w, box_h, accent, bg, kicker, title, body, body_size=8.1)
        cursor_top = bottom - arrow_h
    # 箭头画在卡片间隙中央。最后一张下面不再画。
    top = flow_top
    for _ in range(len(steps) - 1):
        gap_from = top - box_h
        gap_to = gap_from - arrow_h
        down_arrow(c, LEFT + left_w / 2, gap_from - 1, gap_to + 2)
        top = gap_to

    rail_bottom = flow_top - (len(steps) * box_h + (len(steps) - 1) * arrow_h)
    if rail_bottom < FOOTER_TOP:
        print("第 3 页侵入页脚", rail_bottom)

    notes = [
        ("与第 2 步同时", "里程计不走编码器",
         ["open_loop = true", "用车体指令积分位姿", "发布 /odom", "以及 odom 到 base_link"]),
        ("停车条件", "0.5 s 没新指令",
         ["cmd_vel_timeout = 0.5 s", "超时后目标速度写零", "再经过同一套限幅"]),
        ("两个频率", "不要当成同一件事",
         ["update_rate = 10 Hz", "是整机 read/update/write", "YAML 里 publish_rate = 50", "实际发不出超过 10 Hz"]),
    ]
    note_top = flow_top
    for kicker, title, lines in notes:
        note_h = 36 + len(lines) * 11
        note_bottom = note_top - note_h
        rounded_card(c, rail_x, note_bottom, rail_w, note_h, PLUGIN, PAPER)
        c.setFillColor(PLUGIN)
        c.setFont("Hei", 7.2)
        c.drawString(rail_x + 12, note_top - 14, kicker)
        c.setFillColor(INK)
        c.setFont("Hei", 8.5)
        if pdfmetrics.stringWidth(title, "Hei", 8.5) > rail_w - 22:
            print("侧栏标题超宽", title)
        c.drawString(rail_x + 12, note_top - 28, title)
        c.setFont("YaHei", 7.5)
        line_y = note_top - 42
        for line in lines:
            if pdfmetrics.stringWidth(line, "YaHei", 7.5) > rail_w - 22:
                print("侧栏超宽", line)
            c.drawString(rail_x + 12, line_y, line)
            line_y -= 11
        note_top = note_bottom - 8

    formula_h = note_top - 8 - rail_bottom
    if formula_h > 78:
        formula_h = min(formula_h, 132)
        formula_bottom = note_top - 8 - formula_h
        rounded_card(c, rail_x, formula_bottom, rail_w, formula_h, HARDWARE, HARDWARE_BG)
        c.setFillColor(HARDWARE)
        c.setFont("Hei", 7.2)
        c.drawString(rail_x + 12, formula_bottom + formula_h - 14, "第 2 步里的差速关系")
        c.setFillColor(INK)
        c.setFont("YaHei", 7.4)
        formula = [
            "b = 0.10 m，r = 0.015 m",
            "v 为车体线速度，m/s",
            "ω 为偏航角速度，rad/s",
            "左轮线速度 = v - ω·b/2",
            "右轮线速度 = v + ω·b/2",
            "轮角速度 = 该侧线速度 / r",
            "轮角速度单位 rad/s",
        ]
        fy = formula_bottom + formula_h - 30
        for line in formula:
            if fy < formula_bottom + 8:
                print("公式框超高", line)
                break
            if pdfmetrics.stringWidth(line, "YaHei", 7.4) > rail_w - 22:
                print("公式超宽", line)
            c.drawString(rail_x + 12, fy, line)
            fy -= 11


def table(c, x, y_top, col_ws, rows):
    """rows[0] 是表头。返回表格底边的 y。"""
    y = y_top
    pad_x = 4
    pad_y = 3.5
    heights = []
    wrapped = []
    for r, row in enumerate(rows):
        font = "Hei" if r == 0 else "YaHei"
        size = 7.6
        cell_lines = []
        max_lines = 1
        for text, w in zip(row, col_ws):
            lines = wrap(text, font, size, w - 2 * pad_x)
            cell_lines.append(lines)
            max_lines = max(max_lines, len(lines) or 1)
        wrapped.append(cell_lines)
        heights.append(max_lines * 10.2 + 2 * pad_y)

    for r, (cell_lines, rh) in enumerate(zip(wrapped, heights)):
        y -= rh
        if r == 0:
            c.setFillColor(INK)
        elif r % 2 == 0:
            c.setFillColor(Color(0.965, 0.97, 0.975))
        else:
            c.setFillColor(white)
        c.rect(x, y, sum(col_ws), rh, fill=1, stroke=0)
        cx = x
        font = "Hei" if r == 0 else "YaHei"
        for lines, w in zip(cell_lines, col_ws):
            c.setFillColor(white if r == 0 else INK)
            c.setFont(font, 7.6)
            ty = y + rh - pad_y - 8
            for line in lines:
                c.drawString(cx + pad_x, ty, line)
                ty -= 10.2
            cx += w
    c.setStrokeColor(Color(0.75, 0.79, 0.84))
    c.setLineWidth(0.7)
    c.rect(x, y, sum(col_ws), y_top - y, fill=0, stroke=1)
    # 列线
    cx = x
    c.setStrokeColor(Color(0.86, 0.88, 0.91))
    c.setLineWidth(0.4)
    for w in col_ws[:-1]:
        cx += w
        c.line(cx, y, cx, y_top)
    return y


def section_label(c, y, text):
    c.setFillColor(INK)
    c.setFont("Hei", 11)
    c.drawString(LEFT, y, text)
    return y - 8


def page_reference(c):
    chrome(c, 4, "04   对照表")
    y = PAGE_H - 56
    c.setFillColor(INK)
    c.setFont("Hei", 18)
    c.drawString(LEFT, y, "话题、服务、角色")
    y -= 16
    c.setFillColor(MUTED)
    c.setFont("YaHei", 8.5)
    c.drawString(LEFT, y, "打印后可按这三张表核对 ros2 node list、ros2 topic list 和 ros2 control list_controllers。")

    y = section_label(c, y - 20, "话题")
    y = table(
        c, LEFT, y, [118, 148, 122, 123],
        [
            ["话题", "消息里有什么", "谁发布", "谁订阅"],
            ["/robot_description", "整份 URDF 文本\nstd_msgs/String", "robot_state_publisher", "controller_manager\nrviz2"],
            ["/cmd_vel", "车体速度\nTwistStamped", "操作者", "diffbot_base_controller"],
            ["/joint_states", "轮位置 rad\n轮速度 rad/s", "joint_state_broadcaster", "robot_state_publisher"],
            ["/odom", "里程计位姿与速度\n开环积分", "diffbot_base_controller", "rviz2 等"],
            ["/tf、/tf_static", "连杆变换，以及\nodom → base_link", "状态发布器\n差速控制器", "rviz2"],
        ],
    )

    y = section_label(c, y - 16, "只在装载时存在的服务    调用方是 spawner")
    y = table(
        c, LEFT, y, [230, 281],
        [
            ["服务", "作用"],
            ["/controller_manager/load_controller", "按名字创建插件，进入 unconfigured"],
            ["/controller_manager/configure_controller", "读参数，进入 inactive"],
            ["/controller_manager/switch_controller", "占用硬件接口并 activate，进入 active"],
        ],
    )

    y = section_label(c, y - 16, "角色")
    y = table(
        c, LEFT, y, [132, 78, 301],
        [
            ["名字", "寿命", "和谁的关系"],
            ["diffbot.launch.py", "启动瞬间", "编排脚本，拉起下面的进程，自己不是节点"],
            ["robot_state_publisher", "一直", "产出 URDF 与 TF，消费 /joint_states"],
            ["ros2_control_node", "一直", "硬件循环、插件容器、服务端。节点名 controller_manager"],
            ["spawner", "只在启动", "服务客户端。把两个控制器装进上面的进程后退出"],
            ["GenericSystem", "URDF 到达后", "硬件插件，位于管理器进程内部"],
            ["两个控制器", "spawn 之后", "同在管理器进程内，各自也是一个 ROS 节点"],
            ["rviz2", "gui 为 true", "只读显示。不写硬件，不加载控制器"],
        ],
    )

    lines = [
        "1. 先看第 1 页绿框：框内才是 ros2_control_node 这一个进程。",
        "2. 再看第 2 页第 5 步：spawner 只负责把插件送进这个已经在运行的进程。",
        "3. 最后看第 3 页：速度指令不再经过 spawner，直接进入仍活着的差速控制器。",
    ]
    box_h = 22 + len(lines) * 13 + 8
    box_bottom = y - 12 - box_h
    if box_bottom < FOOTER_TOP:
        print("第 4 页侵入页脚", box_bottom)
    c.setFillColor(PAPER)
    c.setStrokeColor(RULE)
    c.setLineWidth(0.8)
    c.roundRect(LEFT, box_bottom, CONTENT_W, box_h, 5, fill=1, stroke=1)
    c.setFillColor(INK)
    c.setFont("Hei", 9)
    c.drawString(LEFT + 10, box_bottom + box_h - 16, "读图顺序")
    c.setFont("YaHei", 8.2)
    ty = box_bottom + box_h - 32
    for line in lines:
        c.drawString(LEFT + 10, ty, line)
        ty -= 13


def main():
    c = canvas.Canvas(str(OUT), pagesize=A4)
    c.setTitle("DiffBot launch 关系图")
    c.setAuthor("ros2-learning-hub")
    c.setSubject("diffbot.launch.py 进程、插件、话题与服务")
    page_overview(c)
    c.showPage()
    page_startup(c)
    c.showPage()
    page_runtime(c)
    c.showPage()
    page_reference(c)
    c.save()
    print(OUT)


if __name__ == "__main__":
    main()
