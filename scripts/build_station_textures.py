"""Generates pixel-style textures for 明德二中站（地下侧式站台）into 车站/textures/.

Outputs (PNG):
  station_name.png       墙上大站名牌「明德二中」
  route_map.png          线路图
  notice_board.png       乘客须知（四条）
  console_idle.png       值班台 CRT：「上行 三段 · 空闲」
  console_occupied.png   值班台 CRT：「上行 三段 · 占用」
  monitor_without_siyi.png / monitor_with_siyi.png   四分屏监控
  terminal_idle.png      手持终端屏：「值班终端 · 上行 三段 · 空闲」
  pids_idle.png          吊挂乘客信息屏：「上行 三段 · 空闲 / 下一班：特快列车 即将进站」
  clock_stopped.png      停在 12:00 的站台挂钟
  exit_sign.png          绿色「出口 EXIT →」
  slogan.png             「高高兴兴上学 平平安安回家」褪色标语
  notice_danger.png      「危险 请勿靠近」封条
  train_card.png         车次牌
  ticket.png             路条（三段 · 只过一人 · 每过一段 · 须有人看见你）
  vending.png            自动售货机正面
  door_plate.png         从教室复制来的「高一（3）班」门牌

Run:  blender_python scripts/build_station_textures.py
"""
import math
import os
import random
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "_pylib"))

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "车站", "textures")
os.makedirs(OUT, exist_ok=True)

FONTS = "C:/Windows/Fonts/"
F_KAI = FONTS + "simkai.ttf"
F_BOLD = FONTS + "msyhbd.ttc"
F_YAHEI = FONTS + "msyh.ttc"
F_HEI = FONTS + "simhei.ttf"
F_MONO = FONTS + "consola.ttf"

random.seed(20261219)


def font(path, size):
    return ImageFont.truetype(path, size)


def text_c(draw, xy, s, f, fill, anchor="mm", stroke=0, stroke_fill=None):
    draw.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=stroke_fill)


def grime(img, n=220, dark=(40, 55, 50), light=(230, 235, 225), alpha=(10, 40)):
    """Sprinkle soft blotches + speckles for a damp, old station feel."""
    w, h = img.size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(n):
        x = random.randint(0, w - 1)
        y = random.randint(0, h - 1)
        rx = random.randint(2, max(3, w // 22))
        ry = random.randint(1, max(2, h // 28))
        col = random.choice([dark, dark, light])
        a = random.randint(*alpha)
        d.ellipse((x - rx, y - ry, x + rx, y + ry), fill=col + (a,))
    for _ in range(n * 3):
        x = random.randint(0, w - 1)
        y = random.randint(0, h - 1)
        d.point((x, y), fill=random.choice([dark, light]) + (random.randint(20, 70),))
    return Image.alpha_composite(img.convert("RGBA"), layer)


def rust_edges(img, cols=((120, 74, 44), (150, 98, 56), (90, 60, 40)), amount=0.5):
    """Rust creeping in from the corners/edges."""
    w, h = img.size
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(int(60 * amount)):
        side = random.choice(["b", "l", "r", "t"])
        c = random.choice(cols)
        a = random.randint(40, 140)
        s = random.randint(4, max(6, w // 18))
        if side == "b":
            x, y = random.randint(0, w), h - random.randint(0, 6)
            d.ellipse((x - s, y - s // 2, x + s, y + s // 2), fill=c + (a,))
        elif side == "t":
            x, y = random.randint(0, w), random.randint(0, 4)
            d.ellipse((x - s, y - s // 2, x + s, y + s // 2), fill=c + (a,))
        elif side == "l":
            x, y = random.randint(0, 5), random.randint(0, h)
            d.ellipse((x - s // 2, y - s, x + s // 2, y + s), fill=c + (a,))
        else:
            x, y = w - random.randint(0, 5), random.randint(0, h)
            d.ellipse((x - s // 2, y - s, x + s // 2, y + s), fill=c + (a,))
    return Image.alpha_composite(img.convert("RGBA"), layer)


# ============================================================================
# 1. 站名大牌 (640 x 180)
# ============================================================================
def make_station_name():
    W, H = 640, 180
    img = Image.new("RGBA", (W, H), (228, 222, 206, 255))
    d = ImageDraw.Draw(img, "RGBA")
    # teal bands top & bottom (线路色)
    d.rectangle((0, 0, W, 16), fill=(47, 107, 102, 255))
    d.rectangle((0, H - 16, W, H), fill=(47, 107, 102, 255))
    # inner border
    d.rectangle((10, 24, W - 11, H - 25), outline=(31, 36, 34, 255), width=3)
    text_c(d, (W // 2, 78), "明 德 二 中", font(F_BOLD, 84), (27, 32, 31, 255))
    text_c(d, (W // 2, 140), "MINGDE ERZHONG", font(F_BOLD, 24), (27, 32, 31, 255))
    text_c(d, (W - 30, 32), "终点站", font(F_HEI, 18), (140, 44, 38, 255), anchor="ra")
    img = grime(img, 260, alpha=(8, 30))
    img = rust_edges(img, amount=0.9)
    img.convert("RGB").save(os.path.join(OUT, "station_name.png"))


# ============================================================================
# 2. 线路图 (480 x 300)
# ============================================================================
def make_route_map():
    W, H = 480, 300
    img = Image.new("RGBA", (W, H), (226, 233, 228, 255))
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle((0, 0, W, 52), fill=(47, 107, 102, 255))
    text_c(d, (22, 26), "明德二中站 · 线路图", font(F_BOLD, 28), (240, 243, 238, 255), anchor="lm")
    text_c(d, (W - 20, 27), "Line 0", font(F_BOLD, 18), (190, 220, 214, 255), anchor="rm")
    # line
    y = 150
    d.line([(36, y), (444, y)], fill=(47, 107, 102, 255), width=8)
    stations = [
        ("老榕树", 66, 1), ("人民广场", 124, -1), ("体育中心", 182, 1), ("大学城", 240, -1),
        ("少年宫", 298, 1), ("图书馆", 354, -1), ("明德二中", 414, 0),
    ]
    f_st = font(F_KAI, 20)
    for name, x, up in stations:
        if up == 0:
            d.ellipse((x - 12, y - 12, x + 12, y + 12), fill=(176, 54, 46, 255), outline=(255, 255, 255, 255), width=3)
            text_c(d, (x, y - 32), name, font(F_BOLD, 24), (140, 42, 36, 255))
            text_c(d, (x, y + 28), "终点站", font(F_HEI, 18), (140, 42, 36, 255))
        else:
            d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=(240, 243, 238, 255), outline=(47, 107, 102, 255), width=4)
            ty = y - 26 if up > 0 else y + 24
            text_c(d, (x, ty), name, f_st, (50, 62, 58, 255))
    # little note under the terminal
    text_c(d, (414, y + 56), "本站为终点站，所有乘客均已登记。", font(F_KAI, 17), (90, 104, 98, 255))
    text_c(d, (36, 268), "● 普通站　　● 本站　　— 运营线路", font(F_KAI, 17), (80, 96, 90, 255), anchor="lm")
    img = grime(img, 160, alpha=(8, 24))
    img.convert("RGB").save(os.path.join(OUT, "route_map.png"))


# ============================================================================
# 3. 乘客须知 (300 x 420)
# ============================================================================
def make_notice_board():
    W, H = 300, 420
    img = Image.new("RGBA", (W, H), (221, 230, 224, 255))
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle((0, 0, W - 1, H - 1), outline=(38, 58, 54, 255), width=5)
    d.rectangle((10, 10, W - 11, H - 11), outline=(120, 140, 134, 255), width=2)
    text_c(d, (W // 2, 46), "乘 客 须 知", font(F_BOLD, 34), (28, 44, 40, 255))
    d.line([(36, 74), (W - 36, 74)], fill=(38, 58, 54, 255), width=3)
    items = [
        ("1", ["本站为终点站，", "所有乘客均已登记。"]),
        ("2", ["灯空着，", "不等于路上没人。"]),
        ("3", ["请勿在钢轨上停留。"]),
        ("4", ["若值班员说你", "「踩不响」，", "请不要应声。"]),
    ]
    f = font(F_KAI, 22)
    y = 94
    for num, lines in items:
        d.ellipse((22, y - 2, 48, y + 24), fill=(38, 58, 54, 255))
        text_c(d, (35, y + 11), num, font(F_BOLD, 19), (232, 238, 232, 255))
        for i, line in enumerate(lines):
            d.text((62, y + i * 26), line, font=f, fill=(30, 42, 38, 255))
        y += 26 * len(lines) + 13
    text_c(d, (W - 26, H - 30), "明德二中站 · 站长室", font(F_KAI, 17), (70, 86, 80, 255), anchor="rm")
    img = grime(img, 130, alpha=(8, 24))
    img.convert("RGB").save(os.path.join(OUT, "notice_board.png"))


# ============================================================================
# 4. 联锁控制台 CRT (400 x 260) — idle / occupied
# ============================================================================
def _crt_base(W, H, header="明德二中站 值班台", time_s="14:07:12"):
    img = Image.new("RGBA", (W, H), (5, 20, 14, 255))
    d = ImageDraw.Draw(img, "RGBA")
    # subtle scanlines
    for yy in range(0, H, 3):
        d.line([(0, yy), (W, yy)], fill=(0, 0, 0, 46))
    # vignette frame
    d.rectangle((0, 0, W - 1, H - 1), outline=(24, 70, 52, 255), width=6)
    g = (108, 255, 180, 255)
    text_c(d, (18, 24), header, font(F_HEI, 20), g, anchor="lm")
    text_c(d, (W - 16, 24), time_s, font(F_MONO, 18), g, anchor="rm")
    d.line([(14, 42), (W - 14, 42)], fill=g, width=2)
    return img, d, g


def _draw_schematic(d, state):
    """state: 'idle' or 'occupied'."""
    W = 400
    g = (108, 255, 180, 255)
    r = (255, 86, 72, 255)
    y = 120
    xe = [44, 146, 254, 356]
    # sections
    d.line([(xe[0], y), (xe[3], y)], fill=g, width=5)
    for x in xe:
        d.line([(x, y - 14), (x, y + 14)], fill=g, width=4)
    labels = [("一段", 95), ("二段", 200), ("三段", 305)]
    for name, x in labels:
        text_c(d, (x, y - 32), name, font(F_HEI, 18), g)
    # little train-occupied dots for 1 & 2
    for x in (95, 200):
        d.rectangle((x - 12, y - 7, x + 12, y + 7), fill=g)
        text_c(d, (x, y + 26), "占用", font(F_HEI, 17), g)
    # section 3
    if state == "occupied":
        d.line([(254, y), (356, y)], fill=r, width=7)
        d.rectangle((278, y - 12, 332, y + 12), fill=r)
        text_c(d, (305, y + 30), "占 用", font(F_BOLD, 21), r)
        d.rectangle((254, y - 16, 356, y + 44), outline=r, width=2)
    else:
        d.rectangle((278, y - 12, 332, y + 12), outline=g, width=2)
        text_c(d, (305, y + 30), "空 闲", font(F_BOLD, 21), g)
    # footer
    text_c(d, (18, 196), "上行 ↑　去路：空着", font(F_HEI, 18), g, anchor="lm")
    if state == "occupied":
        text_c(d, (18, 222), "!! 三段占用 · 脚步 +1 !!", font(F_BOLD, 20), r, anchor="lm")
    else:
        text_c(d, (18, 222), "数脚箱：安静　口信：未启用", font(F_HEI, 18), g, anchor="lm")


def make_console():
    W, H = 400, 260
    for state in ("idle", "occupied"):
        img, d, g = _crt_base(W, H)
        _draw_schematic(d, state)
        img = grime(img, 40, dark=(0, 0, 0), light=(160, 255, 210), alpha=(6, 22))
        img.convert("RGB").save(os.path.join(OUT, f"console_{state}.png"))


# ============================================================================
# 5. 监控四分屏 (400 x 300)
# ============================================================================
def _cctv_bg(W, H):
    img = Image.new("RGBA", (W, H), (6, 10, 9, 255))
    d = ImageDraw.Draw(img, "RGBA")
    return img, d


def _draw_student_blob(d, x, y, s=1.0, col=(150, 158, 152), head=(172, 180, 174)):
    """Tiny grey CCTV silhouette: head + torso + legs."""
    d.ellipse((x - 7 * s, y - 34 * s, x + 7 * s, y - 19 * s), fill=head)
    d.rectangle((x - 9 * s, y - 19 * s, x + 9 * s, y + 6 * s), fill=col)
    d.rectangle((x - 8 * s, y + 6 * s, x - 2 * s, y + 19 * s), fill=head)
    d.rectangle((x + 2 * s, y + 6 * s, x + 8 * s, y + 19 * s), fill=head)


def _draw_platform_cam(d, x0, y0, w, h, with_siyi=False, show_gap=True, cam_label="CAM-02 站台东"):
    # sky/wall/floor bands
    d.rectangle((x0, y0, x0 + w, y0 + h), fill=(22, 28, 26, 255))
    d.rectangle((x0, y0 + 16, x0 + w, y0 + 54), fill=(46, 54, 51, 255))       # wall
    d.rectangle((x0, y0 + 54, x0 + w, y0 + 78), fill=(30, 36, 34, 255))       # dark band
    d.rectangle((x0, y0 + 78, x0 + w, y0 + h - 14), fill=(66, 74, 71, 255))   # platform floor
    # perspective lines on floor
    for xx in range(x0 + 10, x0 + w, 26):
        d.line([(xx, y0 + h - 14), (x0 + w // 2 + (xx - (x0 + w // 2)) // 3, y0 + 78)], fill=(40, 46, 44, 255), width=1)
    d.line([(x0, y0 + 80), (x0 + w, y0 + 80)], fill=(120, 126, 118, 255), width=3)  # yellow line (grey on cctv)
    # row of students (grey blobs) — one gap where Siyi stands in the story
    yb = y0 + h - 24
    xs = [x0 + 26 + i * 30 for i in range(6)]
    gap = 3
    for i, xx in enumerate(xs):
        if show_gap and i == gap and not with_siyi:
            continue
        sc = 0.98 - abs(i - 2.5) * 0.05
        _draw_student_blob(d, xx, yb, s=sc)
        d.line([(xx - 8, yb - 8), (xx + 8, yb - 8)], fill=(226, 230, 224, 255), width=4)  # 车次牌
    if not show_gap:
        pass
    elif with_siyi:
        gx = xs[gap]
        gy = yb
        # tiny colored girl: pink jacket, red scarf, blue shorts, black hair
        d.rectangle((gx - 8, gy - 18, gx + 8, gy - 1), fill=(247, 200, 218, 255))       # jacket
        d.rectangle((gx - 6, gy - 27, gx + 6, gy - 17), fill=(44, 40, 46, 255))         # hair
        d.rectangle((gx - 5, gy - 23, gx + 5, gy - 18), fill=(255, 224, 206, 255))      # face
        d.rectangle((gx - 6, gy - 18, gx + 6, gy - 15), fill=(198, 66, 74, 255))        # scarf
        d.rectangle((gx - 7, gy - 1, gx + 7, gy + 8), fill=(111, 143, 184, 255))        # shorts
        d.rectangle((gx - 8, gy + 8, gx - 2, gy + 19), fill=(255, 224, 206, 255))
        d.rectangle((gx + 2, gy + 8, gx + 8, gy + 19), fill=(255, 224, 206, 255))
    else:
        # empty gap brackets + red dashed box + "无人"
        gx = xs[gap]
        d.rectangle((gx - 16, yb - 38, gx + 16, yb + 20), outline=(226, 90, 76, 255), width=2)
        text_c(d, (gx, yb - 46), "无人", font(F_HEI, 15), (240, 110, 96, 255))
    text_c(d, (x0 + 8, y0 + 10), cam_label, font(F_HEI, 14), (190, 220, 210, 255), anchor="lm")


def _draw_track_cam(d, x0, y0, w, h):
    d.rectangle((x0, y0, x0 + w, y0 + h), fill=(14, 18, 17, 255))
    # tunnel arch
    d.pieslice((x0 + w // 2 - 42, y0 + 26, x0 + w // 2 + 42, y0 + 110), 180, 360, fill=(4, 6, 6, 255))
    d.rectangle((x0 + w // 2 - 42, y0 + 68, x0 + w // 2 + 42, y0 + 100), fill=(4, 6, 6, 255))
    # bed + rails converging
    d.polygon([(x0, y0 + h - 12), (x0 + w, y0 + h - 12), (x0 + w // 2 + 40, y0 + 98), (x0 + w // 2 - 40, y0 + 98)], fill=(42, 48, 46, 255))
    for s in (-1, 1):
        d.line([(x0 + w // 2 + s * 62, y0 + h - 14), (x0 + w // 2 + s * 14, y0 + 98)], fill=(168, 176, 170, 255), width=3)
    # signal dot
    d.ellipse((x0 + w // 2 + 26, y0 + 44, x0 + w // 2 + 36, y0 + 54), fill=(230, 70, 60, 255))
    text_c(d, (x0 + 8, y0 + 10), "CAM-03 三段", font(F_HEI, 14), (190, 220, 210, 255), anchor="lm")


def _draw_door_cam(d, x0, y0, w, h):
    d.rectangle((x0, y0, x0 + w, y0 + h), fill=(20, 26, 25, 255))
    d.rectangle((x0, y0 + 80, x0 + w, y0 + h - 12), fill=(62, 70, 67, 255))
    # door
    dx0 = x0 + w // 2 - 22
    d.rectangle((dx0, y0 + 46, dx0 + 44, y0 + h - 14), fill=(150, 150, 142, 255), outline=(40, 40, 36, 255), width=3)
    d.rectangle((dx0 + 12, y0 + 58, dx0 + 32, y0 + 84), fill=(230, 232, 226, 255))
    d.ellipse((dx0 + 36, y0 + 94, dx0 + 41, y0 + 99), fill=(200, 200, 190, 255))
    text_c(d, (x0 + 8, y0 + 10), "CAM-04 教室门", font(F_HEI, 14), (190, 220, 210, 255), anchor="lm")


def make_monitor():
    W, H = 400, 300
    for name, with_s in (("monitor_without_siyi.png", False), ("monitor_with_siyi.png", True)):
        img, d = _cctv_bg(W, H)
        d.rectangle((0, 0, W - 1, H - 1), outline=(36, 48, 44, 255), width=4)
        qw, qh = 190, 140
        _draw_platform_cam(d, 6, 8, qw, qh, with_siyi=False, show_gap=False, cam_label="CAM-01 站台西")
        _draw_platform_cam(d, 204, 8, qw, qh, with_siyi=with_s, show_gap=True, cam_label="CAM-02 站台东")
        _draw_track_cam(d, 6, 154, qw, qh)
        _draw_door_cam(d, 204, 154, qw, qh)
        # scanlines
        for yy in range(0, H, 3):
            d.line([(0, yy), (W, yy)], fill=(0, 0, 0, 40))
        # REC + timestamp
        d.ellipse((W - 96, 10, W - 86, 20), fill=(220, 62, 54, 255))
        text_c(d, (W - 80, 15), "REC", font(F_MONO, 14), (230, 230, 224, 255), anchor="lm")
        text_c(d, (W - 10, H - 12), "2026-12-19 14:07:22", font(F_MONO, 13), (206, 216, 210, 255), anchor="rm")
        img.convert("RGB").save(os.path.join(OUT, name))


# ============================================================================
# 6. 便携终端 (200 x 140)
# ============================================================================
def make_terminal():
    W, H = 200, 140
    img = Image.new("RGBA", (W, H), (7, 16, 12, 255))
    d = ImageDraw.Draw(img, "RGBA")
    g = (108, 255, 180, 255)
    d.rectangle((0, 0, W - 1, H - 1), outline=(70, 90, 80, 255), width=5)
    text_c(d, (W // 2, 22), "值班终端", font(F_HEI, 18), g)
    d.line([(14, 38), (W - 14, 38)], fill=g, width=2)
    text_c(d, (W // 2, 58), "上行 三段", font(F_HEI, 20), g)
    text_c(d, (W // 2, 96), "空 闲", font(F_BOLD, 38), g)
    text_c(d, (W // 2, 126), "灯空着 ≠ 路上没人", font(F_KAI, 16), (96, 196, 150, 255))
    for yy in range(0, H, 3):
        d.line([(0, yy), (W, yy)], fill=(0, 0, 0, 40))
    img.convert("RGB").save(os.path.join(OUT, "terminal_idle.png"))


# ============================================================================
# 7. 吊挂 PIDS (420 x 120)
# ============================================================================
def make_pids():
    W, H = 420, 120
    img = Image.new("RGBA", (W, H), (8, 10, 10, 255))
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle((0, 0, W - 1, H - 1), outline=(52, 60, 58, 255), width=6)
    d.line([(12, 60), (W - 12, 60)], fill=(40, 48, 46, 255), width=2)
    text_c(d, (18, 32), "上行 三段", font(F_HEI, 28), (108, 255, 180, 255), anchor="lm")
    text_c(d, (W - 18, 32), "空 闲", font(F_BOLD, 34), (108, 255, 180, 255), anchor="rm")
    text_c(d, (18, 88), "下一班：特快列车　即将进站", font(F_HEI, 26), (255, 196, 84, 255), anchor="lm")
    for yy in range(0, H, 3):
        d.line([(0, yy), (W, yy)], fill=(0, 0, 0, 46))
    img.convert("RGB").save(os.path.join(OUT, "pids_idle.png"))


# ============================================================================
# 8. 停摆挂钟 (200 x 200) — 12:00
# ============================================================================
def make_clock():
    W = H = 200
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse((4, 4, W - 5, H - 5), fill=(52, 60, 58, 255))
    d.ellipse((12, 12, W - 13, H - 13), fill=(232, 230, 220, 255))
    cx = cy = 100
    for i in range(60):
        a = math.radians(i * 6)
        r0 = 78 if i % 5 == 0 else 82
        r1 = 88
        w = 4 if i % 5 == 0 else 1
        d.line([(cx + r0 * math.sin(a), cy - r0 * math.cos(a)), (cx + r1 * math.sin(a), cy - r1 * math.cos(a))],
               fill=(34, 40, 38, 255), width=w)
    # hands at 12:00 (hour + minute both straight up), red second hand stuck at ~7s
    d.line([(cx, cy), (cx, cy - 46)], fill=(30, 34, 32, 255), width=8)
    d.line([(cx, cy), (cx, cy - 70)], fill=(30, 34, 32, 255), width=4)
    a = math.radians(228)
    d.line([(cx, cy), (cx + 66 * math.sin(a), cy - 66 * math.cos(a))], fill=(190, 54, 46, 255), width=3)
    d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=(30, 34, 32, 255))
    # crack
    d.line([(132, 36), (118, 62), (126, 80), (110, 104)], fill=(120, 124, 116, 255), width=2)
    d.line([(118, 62), (98, 58)], fill=(120, 124, 116, 255), width=1)
    img = grime(img, 60, alpha=(8, 30))
    img.save(os.path.join(OUT, "clock_stopped.png"))


# ============================================================================
# 9. 出口指示 (320 x 110)
# ============================================================================
def make_exit_sign():
    W, H = 320, 110
    img = Image.new("RGBA", (W, H), (28, 108, 68, 255))
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle((0, 0, W - 1, H - 1), outline=(220, 232, 224, 255), width=5)
    # running-man-ish icon: simple arrow + door
    d.rectangle((20, 24, 44, 86), outline=(230, 240, 232, 255), width=5)
    d.polygon([(52, 74), (96, 74), (96, 62), (122, 82), (96, 102), (96, 90), (52, 90)], fill=(230, 240, 232, 255))
    text_c(d, (136, 42), "出口", font(F_BOLD, 40), (236, 244, 236, 255), anchor="lm")
    text_c(d, (240, 42), "EXIT", font(F_BOLD, 30), (236, 244, 236, 255), anchor="lm")
    text_c(d, (136, 84), "明德二中站", font(F_HEI, 18), (200, 226, 212, 255), anchor="lm")
    img = grime(img, 50, alpha=(8, 22))
    img.convert("RGB").save(os.path.join(OUT, "exit_sign.png"))


# ============================================================================
# 10. 褪色标语 (800 x 100)
# ============================================================================
def make_slogan():
    W, H = 800, 100
    img = Image.new("RGBA", (W, H), (127, 139, 133, 255))   # 与墙面同色，贴上去像直接刷在墙上
    d = ImageDraw.Draw(img, "RGBA")
    text_c(d, (W // 2, 50), "高高兴兴上学　 平平安安回家", font(F_BOLD, 54), (112, 46, 42, 235))
    # peeling patches (wall colour back on top)
    for _ in range(46):
        x = random.randint(0, W - 60)
        y = random.randint(0, H - 10)
        w = random.randint(14, 70)
        h = random.randint(4, 14)
        d.ellipse((x, y, x + w, y + h), fill=(127, 139, 133, random.randint(150, 245)))
    img = grime(img, 180, alpha=(8, 26))
    img.convert("RGB").save(os.path.join(OUT, "slogan.png"))


# ============================================================================
# 11. 危险封条 (260 x 110)
# ============================================================================
def make_notice_danger():
    W, H = 260, 110
    img = Image.new("RGBA", (W, H), (214, 190, 62, 255))
    d = ImageDraw.Draw(img, "RGBA")
    for x in range(-H, W + H, 24):
        d.polygon([(x, 14), (x + 12, 14), (x + 12 - H, H - 14), (x - H, H - 14)], fill=(28, 30, 30, 255))
    d.rectangle((12, 16, W - 13, H - 17), fill=(236, 228, 210, 255), outline=(28, 30, 30, 255), width=3)
    text_c(d, (W // 2, 42), "危险  请勿靠近", font(F_BOLD, 34), (150, 36, 30, 255))
    text_c(d, (W // 2, 77), "站台尽头 · 禁止通行", font(F_HEI, 20), (40, 44, 42, 255))
    img = grime(img, 50, alpha=(8, 22))
    img.convert("RGB").save(os.path.join(OUT, "notice_danger.png"))


# ============================================================================
# 12. 车次牌 (120 x 180)
# ============================================================================
def make_train_card():
    W, H = 120, 180
    img = Image.new("RGBA", (W, H), (244, 239, 226, 255))
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle((3, 3, W - 4, H - 4), outline=(178, 50, 44, 255), width=6)
    d.rectangle((14, 14, W - 15, H - 15), outline=(178, 50, 44, 255), width=2)
    text_c(d, (W // 2, 38), "车 次", font(F_BOLD, 28), (178, 50, 44, 255))
    d.line([(24, 58), (W - 24, 58)], fill=(178, 50, 44, 255), width=2)
    text_c(d, (W // 2, 100), "074", font(F_BOLD, 58), (36, 40, 38, 255))
    d.line([(24, 136), (W - 24, 136)], fill=(178, 50, 44, 255), width=2)
    text_c(d, (W // 2, 154), "明德二中 → 终点", font(F_HEI, 16), (60, 66, 62, 255))
    # punch hole + string
    d.ellipse((W // 2 - 5, 8, W // 2 + 5, 18), fill=(214, 210, 198, 255), outline=(120, 110, 96, 255), width=2)
    img = grime(img, 35, alpha=(6, 18))
    img.convert("RGB").save(os.path.join(OUT, "train_card.png"))


# ============================================================================
# 13. 路票 (240 x 320)
# ============================================================================
def make_ticket():
    W, H = 240, 320
    img = Image.new("RGBA", (W, H), (232, 217, 176, 255))
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(180):
        x, y = random.randint(0, W - 1), random.randint(0, H - 1)
        d.point((x, y), fill=(206, 186, 140, 255))
    d.rectangle((10, 10, W - 11, H - 11), outline=(156, 48, 42, 255), width=4)
    d.rectangle((20, 20, W - 21, H - 21), outline=(156, 48, 42, 255), width=1)
    text_c(d, (W // 2, 62), "路　条", font(F_KAI, 58), (156, 48, 42, 255))
    d.line([(36, 102), (W - 36, 102)], fill=(156, 48, 42, 255), width=2)
    text_c(d, (W // 2, 136), "三段 · 只过一人", font(F_KAI, 24), (48, 44, 38, 255))
    text_c(d, (W // 2, 178), "凭条通行 · 当日有效", font(F_KAI, 19), (60, 54, 46, 255))
    text_c(d, (W // 2, 218), "每过一段 · 须有人看见你", font(F_KAI, 16), (90, 80, 68, 255))
    # round red stamp
    sx, sy, r = 168, 262, 34
    d.ellipse((sx - r, sy - r, sx + r, sy + r), outline=(178, 52, 44, 230), width=3)
    text_c(d, (sx, sy - 9), "明德二中站", font(F_BOLD, 13), (178, 52, 44, 230))
    text_c(d, (sx, sy + 11), "值班", font(F_BOLD, 15), (178, 52, 44, 230))
    text_c(d, (26, 262), "No.0003", font(F_MONO, 16), (80, 70, 58, 255), anchor="lm")
    img = grime(img, 50, alpha=(8, 28))
    img.convert("RGB").save(os.path.join(OUT, "ticket.png"))


# ============================================================================
# 14. 自动售货机正面 (260 x 480)
# ============================================================================
def make_vending():
    W, H = 260, 480
    img = Image.new("RGBA", (W, H), (214, 226, 226, 255))
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle((0, 0, W - 1, H - 1), outline=(70, 86, 84, 255), width=6)
    d.rectangle((0, 0, W, 52), fill=(60, 112, 128, 255))
    text_c(d, (W // 2, 26), "冰 饮 · 自 动 售 货", font(F_BOLD, 26), (240, 246, 246, 255))
    # display window
    wx0, wy0, wx1, wy1 = 18, 66, 196, 386
    d.rectangle((wx0, wy0, wx1, wy1), fill=(232, 242, 240, 255), outline=(52, 70, 68, 255), width=4)
    cols = [(214, 72, 66), (244, 170, 74), (110, 178, 120), (96, 150, 206), (238, 200, 96), (168, 120, 190), (242, 240, 232)]
    for row in range(4):
        ry = wy0 + 14 + row * 76
        d.line([(wx0 + 6, ry + 56), (wx1 - 6, ry + 56)], fill=(150, 164, 160, 255), width=3)
        for k in range(5):
            bx = wx0 + 12 + k * 33
            col = random.choice(cols)
            d.rounded_rectangle((bx, ry + 8, bx + 22, ry + 54), radius=5, fill=col)
            d.rectangle((bx + 5, ry + 2, bx + 17, ry + 10), fill=col)
            d.rectangle((bx + 4, ry + 24, bx + 18, ry + 38), fill=(246, 244, 236, 255))
    # button column + coin slot
    d.rectangle((202, 66, 244, 386), fill=(70, 86, 84, 255))
    for row in range(4):
        for k in range(2):
            d.rectangle((208 + k * 17, 80 + row * 76 + k * 26, 220 + k * 17, 92 + row * 76 + k * 26), fill=(220, 224, 218, 255))
    text_c(d, (W // 2, 412), "投币 / 扫码", font(F_HEI, 22), (40, 52, 50, 255))
    d.rectangle((60, 432, 200, 462), fill=(44, 52, 50, 255))
    d.rectangle((100, 438, 160, 456), fill=(20, 24, 24, 255))
    text_c(d, (W - 28, 448), "¥", font(F_BOLD, 22), (70, 112, 128, 255))
    # soft blue-white glow overlay
    layer = Image.new("RGBA", (W, H), (170, 224, 236, 36))
    img = Image.alpha_composite(img, layer)
    img.convert("RGB").save(os.path.join(OUT, "vending.png"))


# ============================================================================
# 15. 计轴计数器小屏 (220 x 140) — zero / one
# ============================================================================
def make_axle_counter():
    W, H = 220, 140
    for state, digits, hot in (("zero", "0000", False), ("one", "0001", True)):
        img = Image.new("RGBA", (W, H), (6, 16, 12, 255))
        d = ImageDraw.Draw(img, "RGBA")
        for yy in range(0, H, 3):
            d.line([(0, yy), (W, yy)], fill=(0, 0, 0, 40))
        frame = (255, 92, 74, 255) if hot else (60, 110, 90, 255)
        d.rectangle((0, 0, W - 1, H - 1), outline=frame, width=5)
        text_c(d, (14, 22), "数脚步的箱子", font(F_HEI, 19), (150, 230, 200, 255), anchor="lm")
        text_c(d, (W - 14, 22), "STEP", font(F_MONO, 14), (90, 170, 140, 255), anchor="rm")
        d.line([(12, 40), (W - 12, 40)], fill=(70, 130, 108, 255), width=2)
        col = (255, 110, 84, 255) if hot else (108, 255, 180, 255)
        text_c(d, (W // 2, 80), digits, font(F_MONO, 66), col)
        if hot:
            text_c(d, (W // 2, 120), "三段  +1 步  →  占用", font(F_BOLD, 17), (255, 120, 96, 255))
        else:
            text_c(d, (W // 2, 120), "三段 · 还没有脚步声", font(F_HEI, 15), (110, 200, 160, 255))
        img.convert("RGB").save(os.path.join(OUT, f"axle_{state}.png"))


# ============================================================================
# 16. 列车侧窗 (300 x 188) — 空车厢 + 白纸「快跑」
# ============================================================================
def make_train_window():
    W, H = 300, 188
    img = Image.new("RGBA", (W, H), (10, 18, 17, 255))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(H):
        t = y / (H - 1)
        d.line([(0, y), (W, y)], fill=(int(10 + 10 * t), int(18 + 14 * t), int(17 + 14 * t), 255))
    # faint diagonal reflections on dirty glass
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for x0, w in ((34, 26), (150, 14), (232, 20)):
        ld.polygon([(x0, 0), (x0 + w, 0), (x0 + w + 46, H), (x0 + 46, H)], fill=(150, 180, 174, 20))
    img = Image.alpha_composite(img, layer)
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle((0, 0, W - 1, H - 1), outline=(46, 56, 54, 255), width=7)
    d.rectangle((7, 7, W - 8, H - 8), outline=(20, 28, 27, 255), width=2)
    # white paper, slightly tilted, 「快跑」 written top-to-bottom
    paper = Image.new("RGBA", (122, 150), (0, 0, 0, 0))
    pd = ImageDraw.Draw(paper)
    pd.rectangle((3, 3, 118, 146), fill=(240, 236, 224, 255), outline=(196, 190, 172, 255), width=2)
    pd.line([(61, 6), (60, 143)], fill=(214, 208, 192, 255), width=1)
    f = font(F_KAI, 58)
    text_c(pd, (61, 42), "快", f, (26, 26, 28, 255))
    text_c(pd, (61, 104), "跑", f, (26, 26, 28, 255))
    pd.rectangle((18, -8, 54, 10), fill=(236, 214, 140, 190))
    pd.rectangle((68, -8, 104, 10), fill=(236, 214, 140, 190))
    paper = paper.rotate(-4, resample=Image.BICUBIC, expand=False)
    img.alpha_composite(paper, (88, 20))
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon([(98, 18), (136, 20), (134, 34), (96, 32)], fill=(232, 210, 138, 200))
    d.polygon([(172, 16), (212, 14), (214, 30), (174, 32)], fill=(232, 210, 138, 200))
    img = grime(img, 90, dark=(20, 30, 28), light=(170, 190, 184), alpha=(6, 26))
    img.convert("RGB").save(os.path.join(OUT, "train_window_run.png"))


# ============================================================================
# 17. 列车车头目的屏 (320 x 76) — 橙色点阵「特快」
# ============================================================================
def make_train_dest():
    W, H = 320, 76
    img = Image.new("RGBA", (W, H), (8, 8, 8, 255))
    d = ImageDraw.Draw(img, "RGBA")
    text_c(d, (W // 2, H // 2 - 2), "特　快", font(F_HEI, 54), (255, 168, 62, 255))
    for x in range(0, W, 4):
        d.line([(x, 0), (x, H)], fill=(0, 0, 0, 130), width=1)
    for y in range(0, H, 4):
        d.line([(0, y), (W, y)], fill=(0, 0, 0, 130), width=1)
    d.rectangle((0, 0, W - 1, H - 1), outline=(30, 30, 28, 255), width=4)
    img.convert("RGB").save(os.path.join(OUT, "train_dest.png"))


if __name__ == "__main__":
    make_station_name()
    make_route_map()
    make_notice_board()
    make_console()
    make_monitor()
    make_terminal()
    make_pids()
    make_clock()
    make_exit_sign()
    make_slogan()
    make_notice_danger()
    make_train_card()
    make_ticket()
    make_vending()
    make_axle_counter()
    make_train_window()
    make_train_dest()
    src = os.path.join(ROOT, "教室", "textures", "door_plate.png")
    dst = os.path.join(OUT, "door_plate.png")
    if os.path.exists(src):
        shutil.copyfile(src, dst)
    print("[station-tex] done ->", OUT)
    for f in sorted(os.listdir(OUT)):
        print("   ", f)