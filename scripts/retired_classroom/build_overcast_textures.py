"""阴天版教室（S-A）的新贴图 → 教室/textures/   ——【意象版：不出现任何术语】
  window_overcast.png    512x256  窗外：灰青阴天、湿操场、雨丝
  screen_off.png         640x380  智慧屏没开：黑屏玻璃（场 0–1 用这张）
  screen_signal.png      640x380  备用：屏保旧插画「铁会记住脚步」+ 红字「灯空着，不等于路上没人。」（当前未上场）
  board_signal.png       448x304  右黑板（黑色板面）：整块板只有两个大字「自习」（没有其他任何字）
  board_left_signal.png  448x304  左黑板（黑色板面）：也只有两个大字「自习」（没有课表、没有任何别的字）
Run:  blender_python scripts/build_overcast_textures.py
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "_pylib"))

from PIL import Image, ImageDraw, ImageFilter  # noqa: E402
import build_classroom_textures as B  # noqa: E402
from build_classroom_textures import (  # noqa: E402
    font, text_c, vgrad, speckle, chalk_board_base, chalk_text,
    CHALK, CHALK_Y, CHALK_P, CHALK_B, CHALK_G, star, flower, heart,
    F_KAI, F_BOLD, F_YAHEI, F_HEI, OUT,
)

random.seed(20261220)


# ============================================================================
# 1. window_overcast.png (512 x 256)
# ============================================================================
def make_window_overcast():
    W, H = 512, 256
    img = vgrad(W, H, (96, 112, 126), (172, 180, 182)).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")

    def cloud(cx, cy, w, h, col):
        d.ellipse((cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2), fill=col)
        d.ellipse((cx - w // 3, cy - h * 0.85, cx + w // 5, cy + h * 0.2), fill=col)
        d.ellipse((cx - w // 6, cy - h * 0.35, cx + w // 2 - 8, cy + h * 0.5), fill=col)

    # heavy layered clouds
    cloud(70, 44, 190, 46, (100, 112, 124, 240))
    cloud(238, 32, 220, 52, (86, 98, 112, 245))
    cloud(410, 50, 200, 50, (108, 120, 130, 240))
    cloud(160, 88, 170, 30, (132, 142, 150, 225))
    cloud(330, 96, 190, 30, (124, 136, 144, 225))
    cloud(470, 98, 130, 26, (140, 150, 156, 215))
    cloud(30, 92, 120, 26, (136, 146, 152, 215))
    # drizzle haze band
    d.rectangle((0, 120, W, 168), fill=(156, 166, 170, 70))

    # far hills
    d.polygon([(0, 152), (64, 128), (140, 148), (218, 122), (296, 146), (372, 124),
               (450, 148), (512, 130), (512, 180), (0, 180)], fill=(96, 114, 110, 255))
    d.polygon([(0, 162), (90, 146), (190, 164), (290, 142), (400, 162), (512, 148),
               (512, 184), (0, 184)], fill=(86, 104, 100, 255))

    # teaching building (right side) — desaturated, all windows dark
    d.rectangle((316, 114, 456, 180), fill=(166, 168, 164, 255))
    d.rectangle((306, 106, 466, 120), fill=(112, 102, 98, 255))
    d.rectangle((322, 120, 450, 124), fill=(126, 126, 122, 255))
    for wy in (130, 146, 162):
        for wx in range(328, 444, 17):
            lit = random.random() < 0.10
            d.rectangle((wx, wy, wx + 9, wy + 9), fill=(214, 206, 170, 255) if lit else (86, 100, 110, 255))
    d.rectangle((382, 164, 396, 180), fill=(70, 80, 84, 255))

    # trees (dull green, wet)
    def tree(tx, ty, s):
        d.rectangle((tx - s * 0.14, ty, tx + s * 0.14, ty + s * 1.1), fill=(76, 68, 62, 255))
        for dx, dy, r in ((0, -0.5, 0.72), (-0.55, -0.15, 0.5), (0.55, -0.1, 0.52), (0.0, 0.05, 0.55)):
            d.ellipse((tx + dx * s - r * s, ty + dy * s - r * s, tx + dx * s + r * s, ty + dy * s + r * s),
                      fill=(72, 98, 86, 255))
        for dx, dy, r in ((-0.2, -0.6, 0.3), (0.3, -0.3, 0.26)):
            d.ellipse((tx + dx * s - r * s, ty + dy * s - r * s, tx + dx * s + r * s, ty + dy * s + r * s),
                      fill=(92, 118, 104, 255))

    tree(52, 144, 46)
    tree(128, 150, 38)
    tree(214, 146, 42)
    tree(272, 150, 32)

    # wet playground / track field
    d.rectangle((0, 180, W, H), fill=(116, 124, 122, 255))
    d.polygon([(0, 196), (W, 184), (W, 212), (0, 226)], fill=(100, 108, 108, 255))      # track lane
    d.line([(0, 208), (W, 196)], fill=(182, 188, 184, 150), width=2)
    # puddles
    for (px, py, pw, ph) in ((70, 224, 90, 12), (250, 210, 70, 9), (380, 232, 100, 13), (180, 240, 60, 8)):
        d.ellipse((px - pw // 2, py - ph // 2, px + pw // 2, py + ph // 2), fill=(150, 164, 172, 200))
        d.ellipse((px - pw // 3, py - ph // 2 + 1, px + pw // 6, py - 1), fill=(188, 200, 206, 170))

    # rain streaks
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    for _ in range(210):
        x = random.randint(-10, W + 10)
        y = random.randint(0, H)
        ln = random.randint(9, 22)
        ld.line([(x, y), (x - 4, y + ln)], fill=(214, 224, 232, random.randint(40, 86)), width=1)
    img = Image.alpha_composite(img, layer)
    # cool wash
    wash = Image.new("RGBA", (W, H), (98, 120, 138, 30))
    img = Image.alpha_composite(img, wash)
    img = speckle(img, 260, [(220, 228, 232)], alpha=(8, 24))
    img.convert("RGB").save(os.path.join(OUT, "window_overcast.png"))


# ============================================================================
# 2. screen_signal.png (640 x 380) — 一体机屏保：旧插画「铁会记住脚步」
# ============================================================================
def _rail_panel(d, x0, x1, cx, lit):
    """小画：两条钢轨 + 一个小人 + 右上角一盏灯。
    lit=True  有人踩上去，脚下有声波、灯亮「占用」
    lit=False 也有人踩上去，脚下无声、灯不亮，仍写着「空闲」
    """
    yA, yB = 238, 278
    for x in range(x0 + 8, x1, 22):
        d.line([(x, yA - 7), (x, yA + 7)], fill=(52, 92, 82, 255), width=3)
        d.line([(x, yB - 7), (x, yB + 7)], fill=(52, 92, 82, 255), width=3)
    d.line([(x0, yA), (x1, yA)], fill=(150, 222, 208, 255), width=5)
    d.line([(x0, yB), (x1, yB)], fill=(150, 222, 208, 255), width=5)

    if lit:
        # 踩着铁的小人（粉外套、红围巾、黑发——和思艺同一套配色）
        d.rectangle((cx - 7, 246, cx - 1, 268), fill=(255, 224, 206, 255))
        d.rectangle((cx + 1, 246, cx + 7, 268), fill=(255, 224, 206, 255))
        d.rounded_rectangle((cx - 9, 216, cx + 9, 246), radius=5, fill=(247, 200, 218, 255))
        d.rectangle((cx - 7, 244, cx + 7, 249), fill=(198, 66, 74, 255))
        d.rectangle((cx - 7, 202, cx + 7, 218), fill=(255, 224, 206, 255))
        d.rectangle((cx - 10, 192, cx + 10, 204), fill=(44, 40, 46, 255))
        # 脚下的"脚步声"
        for k, dx in enumerate((15, 21, 27)):
            d.arc((cx - 8 - dx - 7, 250, cx - 8 - dx + 7, 272), 120, 240, fill=(252, 232, 150, 255), width=2)
            d.arc((cx + 8 + dx - 7, 250, cx + 8 + dx + 7, 272), 300, 60, fill=(252, 232, 150, 255), width=2)
    else:
        faint = (92, 112, 106, 255)
        d.rectangle((cx - 7, 246, cx - 1, 268), fill=faint)
        d.rectangle((cx + 1, 246, cx + 7, 268), fill=faint)
        d.rounded_rectangle((cx - 9, 216, cx + 9, 246), radius=5, fill=faint)
        d.rectangle((cx - 7, 202, cx + 7, 218), fill=faint)
        d.rectangle((cx - 10, 192, cx + 10, 204), fill=faint)
        # 四角虚线框：看得见，却没被算进去
        for bx0, by0, sx, sy in ((cx - 18, 190, 1, 1), (cx + 18, 190, -1, 1),
                                 (cx - 18, 276, 1, -1), (cx + 18, 276, -1, -1)):
            d.line([(bx0, by0), (bx0 + 8 * sx, by0)], fill=(150, 220, 190, 255), width=2)
            d.line([(bx0, by0), (bx0, by0 + 8 * sy)], fill=(150, 220, 190, 255), width=2)

    # 右上角的小灯
    lx, ly, r = x1 - 26, 178, 12
    if lit:
        d.ellipse((lx - r - 5, ly - r - 5, lx + r + 5, ly + r + 5), fill=(255, 110, 84, 70))
        d.ellipse((lx - r, ly - r, lx + r, ly + r), fill=(255, 110, 84, 255))
        text_c(d, (lx - 24, ly), "占用", font(F_BOLD, 20), (255, 120, 100, 255), anchor="rm")
    else:
        d.ellipse((lx - r, ly - r, lx + r, ly + r), outline=(110, 230, 170, 255), width=3)
        text_c(d, (lx - 24, ly), "空闲", font(F_BOLD, 20), (120, 230, 175, 255), anchor="rm")


def make_screen_signal():
    W, H = 640, 380
    img = Image.new("RGBA", (W, H), (12, 30, 26, 255))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(0, H, 4):
        d.line([(0, y), (W, y)], fill=(0, 0, 0, 20))
    # header bar
    d.rectangle((0, 0, W, 46), fill=(16, 46, 40, 255))
    text_c(d, (22, 23), "明德二中 · 自习课", font(F_BOLD, 22), (150, 230, 200, 255), anchor="lm")
    text_c(d, (W - 22, 23), "高一（3）班", font(F_HEI, 16), (86, 150, 128, 255), anchor="rm")
    # titles
    text_c(d, (W // 2, 86), "铁 会 记 住 脚 步", font(F_BOLD, 46), (238, 250, 240, 255))
    text_c(d, (W // 2, 130), "谁踩上去，值班台的灯就亮一格", font(F_YAHEI, 22), (252, 232, 150, 255))
    # two panels
    d.rounded_rectangle((34, 152, 314, 330), radius=8, fill=(10, 24, 22, 235), outline=(44, 92, 78, 255), width=2)
    d.rounded_rectangle((326, 152, 606, 330), radius=8, fill=(10, 24, 22, 235), outline=(44, 92, 78, 255), width=2)
    _rail_panel(d, 56, 292, 174, True)
    _rail_panel(d, 348, 584, 466, False)
    text_c(d, (174, 314), "有人踩上去 → 灯亮了：占用", font(F_YAHEI, 15), (252, 232, 150, 255))
    text_c(d, (466, 314), "有人踩上去 → 灯没亮：仍写「空闲」", font(F_YAHEI, 15), (150, 230, 190, 255))
    # footer
    text_c(d, (W // 2, 356), "灯空着，不等于路上没人。", font(F_YAHEI, 23), (255, 128, 108, 255))
    img.convert("RGB").save(os.path.join(OUT, "screen_signal.png"))


def make_screen_off():
    """screen_off.png 640x380 —— 智慧屏没开：黑屏一块，只有一点玻璃反光，没有任何字。"""
    W, H = 640, 380
    img = Image.new("RGBA", (W, H), (10, 11, 13, 255))
    for (x0, w0, a) in ((60, 150, 16), (250, 46, 10)):
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        ld.polygon([(x0, 0), (x0 + w0, 0), (x0 + w0 - 190, H), (x0 - 190, H)], fill=(150, 170, 185, a))
        layer = layer.filter(ImageFilter.GaussianBlur(26))
        img = Image.alpha_composite(img, layer)
    img = speckle(img, 80, [(170, 180, 190)], alpha=(6, 18))
    img.convert("RGB").save(os.path.join(OUT, "screen_off.png"))


# ============================================================================
# 2b. 阴天版的黑板板面：黑色（像没开的智慧屏），只留很淡的粉笔灰痕
# ============================================================================
def chalk_board_black(W=448, H=304):
    img = vgrad(W, H, (30, 32, 34), (21, 23, 25)).convert("RGBA")
    for _ in range(12):
        x = random.randint(-30, W)
        y = random.randint(0, H)
        w = random.randint(60, 150)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(layer).ellipse((x, y, x + w, y + random.randint(16, 34)),
                                      fill=(200, 205, 205, 11))
        layer = layer.filter(ImageFilter.GaussianBlur(10))
        img = Image.alpha_composite(img, layer)
    img = speckle(img, 420, [(225, 225, 220), (200, 205, 205)], alpha=(8, 26))
    return img


# ============================================================================
# 3. board_signal.png (448 x 304) — 右黑板（黑色板面）：只有两个字「自习」
# ============================================================================
def make_board_signal():
    W, H = 448, 304
    img = chalk_board_black(W, H)
    # 整块板只写了两个字：自习。粉笔写的，很大；没有落款，没人知道是谁写的。
    img = chalk_text(img, (132, 150), "自", font(F_KAI, 172), CHALK)
    img = chalk_text(img, (316, 156), "习", font(F_KAI, 172), CHALK)
    img.convert("RGB").save(os.path.join(OUT, "board_signal.png"))


# ============================================================================
# 4. board_left_signal.png (448 x 304) — 左黑板（黑色板面）：也只有两个字「自习」
# ============================================================================
def make_board_left_signal():
    W, H = 448, 304
    img = chalk_board_black(W, H)
    # 左板和右板一样，整块板只写了「自习」两个大字——没有课表、没有落款、没有别的任何字。
    img = chalk_text(img, (140, 160), "自", font(F_KAI, 164), CHALK)
    img = chalk_text(img, (312, 148), "习", font(F_KAI, 164), CHALK)
    img.convert("RGB").save(os.path.join(OUT, "board_left_signal.png"))


if __name__ == "__main__":
    make_window_overcast()
    make_screen_signal()
    make_screen_off()
    make_board_signal()
    make_board_left_signal()
    print("[overcast] textures ->", OUT)