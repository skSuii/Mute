"""Generates all pixel-style textures for the 高一（3）班 classroom into 教室/textures/.

Outputs (PNG):
  screen_welcome.png   一体机欢迎页（32x19 px 屏幕区域）
  board_left.png       左侧绿板「今日课程」
  board_right.png      右侧绿板「温馨提示」
  bulletin_board.png   后墙板报「我们的高一（3）班」
  window_view.png      窗外风景（天空/云/远山/树/教学楼）
  door_plate.png       门牌「高一（3）班」
  bookshelf_sign.png   图书角小牌
  poster_daily.png     墙上海报「每天进步一点点」
  clock.png            挂钟表盘

Run:  blender_python scripts/build_classroom_textures.py
(needs Pillow, kept locally in scripts/_pylib; added to sys.path below)
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "_pylib"))

from PIL import Image, ImageDraw, ImageFilter, ImageFont  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "教室", "textures")
os.makedirs(OUT, exist_ok=True)

FONTS = "C:/Windows/Fonts/"
F_KAI = FONTS + "simkai.ttf"
F_BOLD = FONTS + "msyhbd.ttc"
F_YAHEI = FONTS + "msyh.ttc"
F_HEI = FONTS + "simhei.ttf"

random.seed(20261219)


def font(path, size):
    return ImageFont.truetype(path, size)


def text_c(draw, xy, s, f, fill, anchor="mm", stroke=0, stroke_fill=None):
    draw.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=stroke_fill)


def vgrad(w, h, top, bottom):
    img = Image.new("RGB", (w, h))
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        c = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        for x in range(w):
            px[x, y] = c
    return img


def speckle(img, n, colors, alpha=(25, 70), region=None):
    """Sprinkle tiny chalk / cork speckles."""
    w, h = img.size
    x0, y0, x1, y1 = region or (0, 0, w, h)
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(n):
        x = random.randint(x0, x1 - 1)
        y = random.randint(y0, y1 - 1)
        c = random.choice(colors)
        a = random.randint(*alpha)
        r = random.choice([1, 1, 1, 2])
        d.ellipse((x - r, y - r, x + r, y + r), fill=c + (a,))
    return Image.alpha_composite(img.convert("RGBA"), layer)


def pushpin(d, x, y, col, r=5):
    d.ellipse((x - r + 1, y - r + 2, x + r + 1, y + r + 2), fill=(90, 60, 40, 90))
    d.ellipse((x - r, y - r, x + r, y + r), fill=col + (255,))
    d.ellipse((x - r + 2, y - r + 2, x - 1, y - 1), fill=(255, 255, 255, 150))


def tape(d, x, y, w, h, col=(247, 226, 170, 190)):
    d.rectangle((x, y, x + w, y + h), fill=col)


def star(d, cx, cy, r, col, width=2):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    for i in range(0, 10, 2):
        d.line([pts[i], pts[(i + 1) % 10], pts[(i + 2) % 10]], fill=col, width=width, joint="curve")


def heart(d, cx, cy, s, col):
    d.ellipse((cx - s, cy - s, cx + 0.1 * s, cy + 0.1 * s), fill=col)
    d.ellipse((cx - 0.1 * s, cy - s, cx + s, cy + 0.1 * s), fill=col)
    d.polygon([(cx - 0.97 * s, cy - 0.1 * s), (cx + 0.97 * s, cy - 0.1 * s), (cx, cy + s)], fill=col)


def flower(d, cx, cy, r, petal, center, stem=None, width=3):
    if stem:
        d.line([(cx, cy + r * 0.6), (cx - 2, cy + stem)], fill=(120, 160, 110, 235), width=width)
        d.line([(cx, cy + stem * 0.55), (cx - r * 1.2, cy + stem * 0.4)], fill=(120, 160, 110, 235), width=width)
    for k in range(5):
        a = k * 2 * math.pi / 5 - math.pi / 2
        px, py = cx + r * 0.72 * math.cos(a), cy + r * 0.72 * math.sin(a)
        d.ellipse((px - r * 0.55, py - r * 0.55, px + r * 0.55, py + r * 0.55), fill=petal)
    d.ellipse((cx - r * 0.36, cy - r * 0.36, cx + r * 0.36, cy + r * 0.36), fill=center)


# ============================================================================
# 1. 一体机欢迎页 (640 x 380)
# ============================================================================
def make_screen():
    W, H = 640, 380
    img = vgrad(W, H, (255, 246, 228), (255, 218, 198)).convert("RGBA")
    d = ImageDraw.Draw(img)
    # soft sun rays / bokeh circles
    for cx, cy, r, col in [(560, 60, 46, (255, 226, 170, 110)), (604, 40, 26, (255, 236, 190, 120)),
                           (52, 330, 40, (255, 236, 210, 90)), (600, 330, 30, (255, 236, 210, 90))]:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)
    # clouds (blocky)
    cloud = (255, 252, 244, 230)
    for (x, y) in [(84, 58), (486, 86), (300, 26)]:
        for dx, dy, w, h in [(0, 10, 64, 16), (10, 0, 40, 14), (25, 22, 52, 12)]:
            d.rounded_rectangle((x + dx, y + dy, x + dx + w, y + dy + h), radius=6, fill=cloud)
    # card
    d.rounded_rectangle((34, 44, 606, 336), radius=26, fill=(255, 252, 246, 240),
                        outline=(244, 205, 176, 255), width=4)
    d.rounded_rectangle((46, 56, 594, 324), radius=20, outline=(250, 224, 204, 255), width=2)
    # headline
    text_c(d, (320, 118), "高二（3）班", font(F_BOLD, 80), (186, 92, 76, 255), anchor="mm")
    text_c(d, (320, 196), "欢 迎 你  ·  新 学 期 一 起 加 油", font(F_BOLD, 34), (140, 106, 86, 255), anchor="mm")
    d.line([(150, 232), (490, 232)], fill=(242, 201, 170, 255), width=3)
    text_c(d, (320, 262), "愿你在这里，每天都有一点小进步", font(F_YAHEI, 25), (164, 128, 108, 255), anchor="mm")
    heart(d, 530, 260, 8, (238, 150, 150, 255))
    text_c(d, (320, 302), "—— 班主任 & 全体同学", font(F_KAI, 23), (190, 150, 126, 255), anchor="mm")
    # little sprout in the left-bottom of card
    g1, g2 = (150, 190, 130, 255), (108, 160, 110, 255)
    d.line([(86, 306), (86, 276)], fill=g2, width=4)
    d.ellipse((66, 262, 86, 280), fill=g1)
    d.ellipse((86, 256, 108, 276), fill=g1)
    # flowers right-bottom
    flower(d, 560, 288, 12, (250, 190, 200, 255), (255, 220, 130, 255))
    flower(d, 584, 304, 8, (255, 220, 150, 255), (244, 160, 120, 255))
    img.convert("RGB").save(os.path.join(OUT, "screen_welcome.png"))


# ============================================================================
# 2. 绿板贴图 (448 x 304)
# ============================================================================
def chalk_board_base(W=448, H=304):
    img = vgrad(W, H, (124, 166, 140), (110, 152, 128)).convert("RGBA")
    d = ImageDraw.Draw(img)
    # eraser smudges
    for _ in range(14):
        x = random.randint(-30, W)
        y = random.randint(0, H)
        w = random.randint(60, 160)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(layer).ellipse((x, y, x + w, y + random.randint(16, 34)), fill=(228, 238, 228, 22))
        layer = layer.filter(ImageFilter.GaussianBlur(8))
        img = Image.alpha_composite(img, layer)
    img = speckle(img, 520, [(240, 240, 225), (225, 240, 230)], alpha=(14, 42))
    return img


CHALK = (246, 243, 230, 245)
CHALK_Y = (252, 232, 150, 240)
CHALK_P = (250, 190, 200, 240)
CHALK_B = (186, 224, 238, 235)
CHALK_G = (196, 234, 190, 235)


def chalk_text(img, xy, s, f, fill=CHALK, anchor="mm"):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.text((xy[0] + 1, xy[1] + 1), s, font=f, fill=fill, anchor=anchor)
    d.text(xy, s, font=f, fill=fill, anchor=anchor)
    return Image.alpha_composite(img, layer)


def make_board_left():
    W, H = 448, 304
    img = chalk_board_base(W, H)
    d = ImageDraw.Draw(img, "RGBA")
    img = chalk_text(img, (224, 44), "今 日 课 程", font(F_KAI, 40), CHALK)
    d = ImageDraw.Draw(img, "RGBA")
    # wavy underline
    pts = [(132 + i * 4, 74 + (3 if i % 2 else -3)) for i in range(47)]
    d.line(pts, fill=CHALK_Y, width=3)
    rows = [("1", "语文", "2", "数学"), ("3", "英语", "4", "物理"), ("5", "化学", "6", "体育"), ("7", "历史", "8", "自习")]
    f_num = font(F_KAI, 26)
    f_sub = font(F_KAI, 30)
    for i, (n1, s1, n2, s2) in enumerate(rows):
        y = 108 + i * 42
        d.ellipse((86, y - 15, 116, y + 15), outline=CHALK_Y, width=2)
        d.text((101, y), n1, font=f_num, fill=CHALK_Y, anchor="mm")
        d.text((176, y), s1, font=f_sub, fill=CHALK, anchor="mm")
        d.ellipse((242, y - 15, 272, y + 15), outline=CHALK_Y, width=2)
        d.text((257, y), n2, font=f_num, fill=CHALK_Y, anchor="mm")
        d.text((332, y), s2, font=f_sub, fill=CHALK, anchor="mm")
    d.line([(70, 104), (70, 104 + 3 * 42 + 16)], fill=(230, 240, 228, 70), width=2)
    img = chalk_text(img, (300, 266), "今天也要加油呀！", font(F_KAI, 28), CHALK_P)
    d = ImageDraw.Draw(img, "RGBA")
    flower(d, 48, 258, 12, CHALK_P, CHALK_Y, stem=28)
    flower(d, 88, 272, 9, CHALK_Y, CHALK_P, stem=16)
    star(d, 400, 268, 11, CHALK_Y)
    star(d, 424, 246, 6, CHALK_Y)
    img.convert("RGB").save(os.path.join(OUT, "board_left.png"))


def make_board_right():
    W, H = 448, 304
    img = chalk_board_base(W, H)
    img = chalk_text(img, (224, 44), "温 馨 提 示", font(F_KAI, 40), CHALK)
    d = ImageDraw.Draw(img, "RGBA")
    pts = [(136 + i * 4, 74 + (3 if i % 2 else -3)) for i in range(45)]
    d.line(pts, fill=CHALK_P, width=3)
    items = ["值日生记得擦黑板、倒垃圾", "放学别忘关窗、关灯、锁门", "明天美术课，带上彩笔哦", "天气转凉，记得添一件外套", "课间多喝水，多笑笑 ~"]
    for i, s in enumerate(items):
        y = 108 + i * 34
        d.ellipse((58, y - 5, 68, y + 5), fill=[CHALK_Y, CHALK_P, CHALK_B, CHALK_G, CHALK_Y][i])
        d.text((84, y), s, font=font(F_KAI, 25), fill=CHALK, anchor="lm")
    flower(d, 392, 246, 15, CHALK_P, CHALK_Y, stem=34)
    flower(d, 430, 258, 11, CHALK_B, CHALK_Y, stem=22)
    # little smiling sun bottom-left
    sx, sy = 66, 264
    d.ellipse((sx - 17, sy - 17, sx + 17, sy + 17), outline=CHALK_Y, width=3)
    d.ellipse((sx - 8, sy - 6, sx - 4, sy - 2), fill=CHALK_Y)
    d.ellipse((sx + 4, sy - 6, sx + 8, sy - 2), fill=CHALK_Y)
    d.arc((sx - 8, sy - 2, sx + 8, sy + 10), 20, 160, fill=CHALK_Y, width=2)
    for k in range(8):
        a = k * math.pi / 4
        d.line([(sx + 24 * math.cos(a), sy + 24 * math.sin(a)), (sx + 32 * math.cos(a), sy + 32 * math.sin(a))],
               fill=CHALK_Y, width=3)
    heart(d, 190, 272, 7, CHALK_P)
    heart(d, 232, 262, 5, CHALK_P)
    img.convert("RGB").save(os.path.join(OUT, "board_right.png"))


# ============================================================================
# 3. 后墙板报 (480 x 192)
# ============================================================================
def make_bulletin():
    W, H = 480, 192
    img = Image.new("RGBA", (W, H), (227, 190, 143, 255))
    d = ImageDraw.Draw(img, "RGBA")
    # cork mottling
    for _ in range(260):
        x, y = random.randint(0, W), random.randint(0, H)
        r = random.randint(2, 7)
        col = random.choice([(214, 172, 124, 90), (238, 206, 162, 90), (205, 162, 116, 80)])
        d.ellipse((x - r, y - r * 0.7, x + r, y + r * 0.7), fill=col)
    img = speckle(img, 700, [(160, 120, 80), (250, 228, 190)], alpha=(20, 55))

    def paper(box, col, rot=0.0, outline=(236, 226, 210, 255)):
        x0, y0, x1, y1 = box
        w, h = x1 - x0, y1 - y0
        p = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        pd = ImageDraw.Draw(p)
        pd.rectangle((0, 0, w - 1, h - 1), fill=col, outline=outline, width=2)
        if rot:
            p = p.rotate(rot, expand=True, resample=Image.NEAREST)
        img.alpha_composite(p, (x0 - (p.width - w) // 2, y0 - (p.height - h) // 2))

    # title banner
    paper((26, 8, 454, 40), (255, 249, 236, 255), outline=(243, 205, 170, 255))
    d = ImageDraw.Draw(img, "RGBA")
    text_c(d, (240, 24), "我们的高二（3）班  ·  温暖每一天", font(F_BOLD, 22), (180, 92, 70, 255))
    pushpin(d, 36, 24, (220, 90, 90)); pushpin(d, 444, 24, (220, 90, 90))
    tape(d, 176, 4, 30, 10); tape(d, 282, 4, 30, 10)
    # ---- 班级公约 (x 10..142, y 48..186)
    paper((10, 48, 142, 186), (255, 246, 214, 255))
    d = ImageDraw.Draw(img, "RGBA")
    text_c(d, (76, 66), "班 级 公 约", font(F_BOLD, 16), (150, 96, 60, 255))
    d.line([(24, 80), (128, 80)], fill=(224, 190, 140, 255), width=2)
    for i, s in enumerate(["按时到班", "专心听讲", "互助友爱", "认真值日", "常常微笑"]):
        d.ellipse((26, 95 + i * 17, 32, 101 + i * 17), fill=[(250, 190, 90), (240, 130, 130), (120, 180, 210), (130, 200, 160), (200, 160, 220)][i])
        text_c(d, (40, 98 + i * 17), s, font(F_KAI, 16), (122, 92, 70, 255), anchor="lm")
    pushpin(d, 20, 56, (250, 200, 90)); pushpin(d, 132, 56, (120, 170, 220))
    # ---- 本月小寿星 (x 150..292, y 48..112)
    paper((150, 48, 292, 112), (255, 232, 235, 255))
    d = ImageDraw.Draw(img, "RGBA")
    text_c(d, (164, 66), "本月小寿星", font(F_BOLD, 16), (190, 100, 116, 255), anchor="lm")
    text_c(d, (164, 93), "10月 · 3位同学", font(F_KAI, 15), (150, 102, 112, 255), anchor="lm")
    pushpin(d, 158, 56, (240, 120, 150))
    # ---- 图书推荐 (x 302..470, y 48..112)
    paper((302, 48, 470, 112), (214, 238, 226, 255))
    d = ImageDraw.Draw(img, "RGBA")
    text_c(d, (318, 66), "图书推荐", font(F_BOLD, 16), (70, 132, 108, 255), anchor="lm")
    text_c(d, (318, 93), "推荐《小王子》", font(F_KAI, 16), (72, 118, 100, 255), anchor="lm")
    bx, by = 451, 90
    d.polygon([(bx - 11, by - 7), (bx, by - 3), (bx + 11, by - 7), (bx + 11, by + 8), (bx, by + 12), (bx - 11, by + 8)],
              fill=(255, 252, 244, 255), outline=(90, 140, 120, 255))
    d.line([(bx, by - 3), (bx, by + 12)], fill=(90, 140, 120, 255), width=2)
    pushpin(d, 310, 56, (120, 190, 160))
    # ---- 运动会合影（小照片）
    def mini_photo(box, sky, ground, caption, kind):
        x0, y0, x1, y1 = box
        paper(box, (255, 252, 246, 255))
        d2 = ImageDraw.Draw(img, "RGBA")
        d2.rectangle((x0 + 5, y0 + 5, x1 - 5, y1 - 20), fill=sky)
        d2.rectangle((x0 + 5, y1 - 42, x1 - 5, y1 - 20), fill=ground)
        if kind == "sports":
            d2.ellipse((x1 - 40, y0 + 10, x1 - 22, y0 + 28), fill=(255, 226, 150, 255))
            for k, tx in enumerate([(x0 + x1) // 2 - 24, (x0 + x1) // 2, (x0 + x1) // 2 + 24]):
                col = [(247, 200, 218, 255), (168, 220, 196, 255), (163, 201, 236, 255)][k]
                d2.rectangle((tx - 7, y1 - 42, tx + 7, y1 - 24), fill=col)
                d2.rectangle((tx - 5, y0 + 22, tx + 5, y0 + 32), fill=(255, 224, 206, 255))
                d2.rectangle((tx - 6, y0 + 18, tx + 6, y0 + 23), fill=(60, 48, 44, 255))
            # tiny podium
            d2.rectangle((x1 - 46, y1 - 42, x1 - 22, y1 - 20), fill=(246, 210, 150, 255))
        else:
            # autumn outing: trees + sun + clouds
            d2.ellipse((x0 + 16, y0 + 12, x0 + 34, y0 + 30), fill=(255, 230, 160, 255))
            for tx, th in [(x0 + 40, 34), (x0 + 62, 44), (x1 - 54, 38)]:
                d2.rectangle((tx - 3, y1 - 20 - 10, tx + 3, y1 - 20), fill=(150, 110, 80, 255))
                d2.rectangle((tx - 14, y1 - 20 - 10 - th + 8, tx + 14, y1 - 20 - 10), fill=(246, 180, 120, 255))
                d2.rectangle((tx - 9, y1 - 20 - 10 - th, tx + 9, y1 - 20 - 10 - th + 12), fill=(250, 204, 132, 255))
        text_c(d2, ((x0 + x1) // 2, y1 - 10), caption, font(F_KAI, 14), (120, 96, 80, 255))

    mini_photo((150, 120, 292, 186), (206, 232, 246, 255), (168, 208, 150, 255), "运动会合影", "sports")
    mini_photo((302, 120, 470, 186), (214, 232, 244, 255), (206, 182, 142, 255), "秋游 · 我们的笑脸", "trip")
    d = ImageDraw.Draw(img, "RGBA")
    tape(d, 200, 114, 34, 11); tape(d, 370, 114, 34, 11)
    pushpin(d, 158, 128, (250, 190, 90)); pushpin(d, 462, 128, (120, 160, 220))
    img.convert("RGB").save(os.path.join(OUT, "bulletin_board.png"))


# ============================================================================
# 4. 窗外风景 (512 x 256)
# ============================================================================
def make_window_view():
    W, H = 512, 256
    img = vgrad(W, H, (150, 208, 240), (255, 236, 208)).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    # sun
    d.ellipse((392, 34, 452, 94), fill=(255, 240, 200, 110))
    d.ellipse((404, 46, 440, 82), fill=(255, 244, 214, 255))
    # blocky clouds
    for (x, y, s) in [(40, 40, 1.0), (210, 70, 0.8), (330, 108, 0.7), (470, 52, 0.9)]:
        for dx, dy, w, h in [(0, 8, 46, 10), (8, 2, 26, 8), (18, 16, 36, 7)]:
            d.rounded_rectangle((x + dx * s, y + dy * s, x + (dx + w) * s, y + (dy + h) * s), radius=4,
                                fill=(255, 252, 246, 235))
    # far hills
    d.polygon([(0, 190), (60, 150), (120, 176), (200, 140), (290, 180), (360, 152), (440, 182), (512, 160), (512, 256), (0, 256)],
              fill=(176, 210, 190, 255))
    d.polygon([(0, 214), (90, 186), (170, 206), (260, 184), (350, 210), (450, 190), (512, 204), (512, 256), (0, 256)],
              fill=(150, 196, 166, 255))
    # school building silhouette
    d.rectangle((150, 176, 300, 230), fill=(252, 246, 232, 255))
    d.polygon([(140, 176), (225, 146), (310, 176)], fill=(226, 150, 120, 255))
    for row in range(2):
        for col in range(5):
            d.rectangle((164 + col * 26, 186 + row * 18, 176 + col * 26, 196 + row * 18), fill=(160, 204, 228, 255))
    # trees
    for tx, ty, s in [(60, 228, 1.2), (110, 236, 0.9), (344, 228, 1.1), (404, 236, 0.9), (466, 226, 1.2), (28, 240, 0.8)]:
        d.rectangle((tx - 4 * s, ty - 14 * s, tx + 4 * s, ty), fill=(150, 112, 84, 255))
        d.rectangle((tx - 16 * s, ty - 42 * s, tx + 16 * s, ty - 12 * s), fill=(112, 170, 126, 255))
        d.rectangle((tx - 10 * s, ty - 52 * s, tx + 10 * s, ty - 36 * s), fill=(132, 186, 140, 255))
    # ground strip
    d.rectangle((0, 240, 512, 256), fill=(166, 206, 150, 255))
    img.convert("RGB").save(os.path.join(OUT, "window_view.png"))


# ============================================================================
# 5. 门牌 / 图书角牌 / 海报 / 挂钟
# ============================================================================
def make_door_plate():
    W, H = 192, 56
    img = Image.new("RGB", (W, H), (246, 238, 224))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((2, 2, W - 3, H - 3), radius=12, fill=(255, 250, 240), outline=(201, 150, 110), width=4)
    text_c(d, (W // 2, H // 2 - 1), "高二（3）班", font(F_BOLD, 30), (150, 92, 70))
    # little sprouts
    for sx in (18, W - 18):
        d.line([(sx, 40), (sx, 24)], fill=(120, 170, 120), width=3)
        d.ellipse((sx - 8, 16, sx, 24), fill=(150, 196, 140))
        d.ellipse((sx, 18, sx + 8, 26), fill=(150, 196, 140))
    img.save(os.path.join(OUT, "door_plate.png"))


def make_bookshelf_sign():
    W, H = 200, 56
    img = Image.new("RGB", (W, H), (246, 238, 224))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((1, 1, W - 2, H - 2), radius=10, fill=(255, 247, 232), outline=(214, 170, 126), width=3)
    # book icon
    for i, c in enumerate([(240, 150, 140), (168, 206, 226), (248, 216, 140)]):
        d.rectangle((14 + i * 8, 16, 14 + i * 8 + 6, 40), fill=c, outline=(120, 96, 80))
    text_c(d, (112, H // 2), "图书角 · 读一本好书", font(F_BOLD, 19), (140, 100, 76))
    img.save(os.path.join(OUT, "bookshelf_sign.png"))


def make_poster_daily():
    W, H = 200, 264
    img = vgrad(W, H, (255, 246, 228), (220, 240, 226)).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle((6, 6, W - 7, H - 7), outline=(180, 210, 186, 255), width=4)
    text_c(d, (W // 2, 52), "每天进步", font(F_BOLD, 36), (92, 140, 112, 255))
    text_c(d, (W // 2, 96), "一点点", font(F_BOLD, 36), (92, 140, 112, 255))
    d.line([(46, 126), (154, 126)], fill=(180, 210, 186, 255), width=3)
    # sprout in pot
    px, py = W // 2, 196
    d.polygon([(px - 30, py - 18), (px + 30, py - 18), (px + 22, py + 22), (px - 22, py + 22)], fill=(236, 168, 128, 255),
              outline=(180, 120, 90, 255))
    d.rectangle((px - 34, py - 24, px + 34, py - 12), fill=(244, 186, 148, 255), outline=(180, 120, 90, 255))
    d.line([(px, py - 24), (px, py - 72)], fill=(110, 160, 110, 255), width=5)
    d.ellipse((px - 36, py - 84, px - 2, py - 58), fill=(150, 200, 140, 255))
    d.ellipse((px + 2, py - 96, px + 38, py - 68), fill=(170, 214, 156, 255))
    text_c(d, (W // 2, 240), "—— 今天的你也很棒", font(F_KAI, 18), (126, 156, 134, 255))
    img.convert("RGB").save(os.path.join(OUT, "poster_daily.png"))


def make_clock():
    W = 128
    img = Image.new("RGB", (W, W), (201, 155, 109))  # wooden square plaque behind the dial
    d = ImageDraw.Draw(img)
    cx = cy = W // 2
    d.ellipse((6, 6, W - 6, W - 6), fill=(255, 249, 236), outline=(94, 70, 58), width=5)
    d.ellipse((13, 13, W - 13, W - 13), outline=(232, 210, 184), width=2)
    for k in range(12):
        a = k * math.pi / 6
        r0 = 44 if k % 3 else 40
        r1 = 52
        d.line([(cx + r0 * math.sin(a), cy - r0 * math.cos(a)), (cx + r1 * math.sin(a), cy - r1 * math.cos(a))],
               fill=(94, 70, 58), width=4 if k % 3 == 0 else 2)
    # hands: 10:10 (cozy morning)
    for ang, ln, wd in [(-60, 28, 6), (60, 40, 4)]:
        a = math.radians(ang)
        d.line([(cx, cy), (cx + ln * math.sin(a), cy - ln * math.cos(a))], fill=(94, 70, 58), width=wd)
    d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=(214, 110, 96))
    img.save(os.path.join(OUT, "clock.png"))


if __name__ == "__main__":
    make_screen()
    make_board_left()
    make_board_right()
    make_bulletin()
    make_window_view()
    make_door_plate()
    make_bookshelf_sign()
    make_poster_daily()
    make_clock()
    print("[textures] written to", OUT)
    for f in sorted(os.listdir(OUT)):
        print("  ", f)