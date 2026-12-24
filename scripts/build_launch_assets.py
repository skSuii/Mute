# -*- coding: utf-8 -*-
"""启动页 v2「桌上的电视」· 界面 / 3D 场景素材生成器

输出（场景/启动页/assets/）：
  title_weikanzai.png   像素标题「未刊载」（SimHei 36px 阈值化 → 4× 最近邻，墨黑 + 粉硬投影）
  title_mute.png        像素字标「MUTE」（手绘 5×7 像素字，干枯玫瑰色）
  btn_settings.png      设置按钮像素齿轮（39×39，纯白，Godot 按状态上色）
  btn_back.png          返回箭头（设置面板用）
  ui_mouse.png          像素鼠标（点击提示用，纯白 48×60）
  ui_vignette.png       1280×720 四周柔和压暗
  ui_wall_paper.png     3D 墙面贴图（1600×900 = 10×5.625 单位 @160 px/单位）：
                        暖奶油稿纸渐变 + 40px 稿纸格线 + 粉色双层光晕 + 像素星
  ui_tv_badge.png       电视机下沿铭牌，只有像素「MUTE」（124×40，无中文）
  ui_paper_lines.png    桌上稿纸顶页（格线 + 像素“手写字” + 玫红印章）

运行： python scripts/build_launch_assets.py
"""
import math
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "scripts", "_pylib"))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

ASSETS = os.path.join(BASE, "场景", "启动页", "assets")
os.makedirs(ASSETS, exist_ok=True)

FONT_HEI = "C:/Windows/Fonts/simhei.ttf"


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgba(h, a=255):
    return hexc(h) + (a,)


def px_text(s, size, color, k=1, threshold=112, shadow=None, shadow_off=2):
    f = ImageFont.truetype(FONT_HEI, size)
    tmp = Image.new("L", (8, 8))
    tw = int(ImageDraw.Draw(tmp).textlength(s, font=f))
    asc, desc = f.getmetrics()
    m = Image.new("L", (tw + 12, asc + desc + 10), 0)
    ImageDraw.Draw(m).text((4, 4), s, font=f, fill=255)
    m = m.point(lambda v: 255 if v >= threshold else 0)
    m = m.crop(m.getbbox())
    if k > 1:
        m = m.resize((m.width * k, m.height * k), Image.NEAREST)
    pad = shadow_off if shadow else 0
    out = Image.new("RGBA", (m.width + pad, m.height + pad), (0, 0, 0, 0))
    if shadow:
        out.paste(Image.new("RGBA", m.size, rgba(shadow)), (shadow_off, shadow_off), m)
    out.paste(Image.new("RGBA", m.size, rgba(color)), (0, 0), m)
    return out


# =====================================================================
# 1. 像素标题「未刊载」
# =====================================================================
def build_title():
    f = ImageFont.truetype(FONT_HEI, 36)
    tmp = Image.new("L", (10, 10))
    td = ImageDraw.Draw(tmp)
    tw = int(td.textlength("未刊载", font=f))
    w, h = tw + 8, 36 + 16
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).text((4, 2), "未刊载", font=f, fill=255)
    m = m.point(lambda v: 255 if v >= 118 else 0)
    m = m.crop(m.getbbox())
    k = 4
    m4 = m.resize((m.width * k, m.height * k), Image.NEAREST)
    pad = 12
    W, H = m4.width + pad * 2 + 8, m4.height + pad * 2 + 8
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = Image.new("RGBA", m4.size, rgba("#F2A9C4"))
    ink = Image.new("RGBA", m4.size, rgba("#26232D"))
    out.paste(sh, (pad + 8, pad + 8), m4)
    out.paste(ink, (pad, pad), m4)
    out.save(os.path.join(ASSETS, "title_weikanzai.png"))
    print("title_weikanzai.png", out.size)


# =====================================================================
# 2. 像素字标「MUTE」
# =====================================================================
GLYPHS = {
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
}


def build_mute():
    cell = 5
    gap = 2
    text = "MUTE"
    wcells = len(text) * 5 + (len(text) - 1) * gap
    hcells = 7
    img = Image.new("RGBA", (wcells * cell, hcells * cell), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    col = rgba("#9E4E68")
    for i, ch in enumerate(text):
        g = GLYPHS[ch]
        ox = i * (5 + gap)
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == "1":
                    d.rectangle([(ox + c) * cell, r * cell, (ox + c + 1) * cell - 1, (r + 1) * cell - 1], fill=col)
    img.save(os.path.join(ASSETS, "title_mute.png"))
    print("title_mute.png", img.size)


# =====================================================================
# 3. 像素按钮图标（纯白，Godot 里按状态改 modulate 上色）
# =====================================================================
def _icon_canvas(n=13):
    return Image.new("L", (n, n), 0)


def _finish(mask, name, cell=3):
    w, h = mask.size
    out = Image.new("RGBA", (w * cell, h * cell), (0, 0, 0, 0))
    white = Image.new("RGBA", (w * cell, h * cell), (255, 255, 255, 255))
    m = mask.resize((w * cell, h * cell), Image.NEAREST)
    out.paste(white, (0, 0), m)
    out.save(os.path.join(ASSETS, name))
    print(name, out.size)


def build_icons():
    # settings ⚙（像素齿轮）
    n = 13
    m = _icon_canvas(n)
    d = ImageDraw.Draw(m)
    d.ellipse([2, 2, 10, 10], fill=255)
    for (x0, y0, x1, y1) in [(5, 0, 7, 3), (5, 9, 7, 12), (0, 5, 3, 7), (9, 5, 12, 7)]:
        d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=255)
    for (x0, y0) in [(1, 1), (9, 1), (1, 9), (9, 9)]:
        d.rectangle([x0 + 1, y0 + 1, x0 + 2, y0 + 2], fill=255)
    d.ellipse([4, 4, 8, 8], fill=0)
    _finish(m, "btn_settings.png")

    # 返回 ◀
    m = _icon_canvas()
    ImageDraw.Draw(m).polygon([(11, 1), (3, 6), (11, 11)], fill=255)
    _finish(m, "btn_back.png", cell=2)

    # 鼠标（点击提示）
    mw, mh = 16, 20
    mm = Image.new("L", (mw, mh), 0)
    d = ImageDraw.Draw(mm)
    # 外壳（阶梯圆角）
    d.rectangle([4, 2, 11, 3], fill=255)
    d.rectangle([2, 4, 13, 17], fill=255)
    d.rectangle([4, 18, 11, 19], fill=255)
    # 挖空内部
    d.rectangle([4, 4, 11, 16], fill=0)
    # 只留左边线 & 底边线（右边线保留）
    # 左键填充
    d.rectangle([3, 5, 7, 10], fill=255)
    # 中缝
    d.rectangle([8, 4, 8, 11], fill=255)
    # 滚轮
    d.rectangle([7, 12, 8, 14], fill=255)
    # 点击小光芒（左上 / 右上）
    d.point((1, 0), fill=255)
    d.point((0, 1), fill=255)
    d.point((1, 1), fill=255)
    d.point((14, 0), fill=255)
    d.point((15, 1), fill=255)
    d.point((14, 1), fill=255)
    _finish(mm, "ui_mouse.png", cell=3)


# =====================================================================
# 4. 四周压暗 ui_vignette.png（1280×720）
# =====================================================================
def build_vignette():
    W, H = 1280, 720
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = img.load()
    col = (26, 19, 34)
    for y in range(H):
        dy = (y - H / 2) / (H / 2)
        for x in range(W):
            dx = (x - W / 2) / (W / 2)
            r = math.sqrt(dx * dx * 0.86 + dy * dy)
            if r > 0.58:
                t = min(1.0, (r - 0.58) / 0.62)
                a = int((t ** 1.7) * 148)
                if a > 0:
                    px[x, y] = col + (a,)
    # 底部略压
    for y in range(H - 90, H):
        t = (y - (H - 90)) / 90.0
        for x in range(W):
            r, g, b, a = px[x, y]
            a2 = int(t * 46)
            if a2 > a:
                px[x, y] = col + (a2,)
    img.save(os.path.join(ASSETS, "ui_vignette.png"))
    print("ui_vignette.png", img.size)


# =====================================================================
# 5. 3D 墙面贴图 ui_wall_paper.png（1600×900 → 世界 10 × 5.625 单位）
# =====================================================================
def build_wall():
    W, H = 1600, 900
    pxu = 160.0  # 每世界单位像素
    top, bot = hexc("#F9EFDF"), hexc("#EEDCC5")
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        c = tuple(int(round(top[i] + (bot[i] - top[i]) * y / (H - 1))) for i in range(3))
        for x in range(W):
            px[x, y] = c
    img = img.convert("RGBA")
    d = ImageDraw.Draw(img)

    # 稿纸格线（40px = 0.25 单位，2px 线，偏移 8）
    grid = hexc("#E7D3B8") + (150,)
    for i in range(-1, W // 40 + 2):
        gx = 8 + i * 40
        d.rectangle([gx, 0, gx + 1, H], fill=grid)
    for i in range(-1, H // 40 + 2):
        gy = 8 + i * 40
        d.rectangle([0, gy, W, gy + 1], fill=grid)

    # 大粉晕：世界 (-0.19, 1.364) → 贴图像素
    def w2p(wx, wy):
        return (int(round((wx + 5.0) * pxu)), int(round((4.1625 - wy) * pxu)))

    cx, cy = w2p(-0.19, 1.364)
    d.ellipse([cx - 330, cy - 330, cx + 330, cy + 330], fill=rgba("#FBE5EC"))
    d.ellipse([cx - 301, cy - 301, cx + 301, cy + 301], fill=rgba("#F8D9E4"))
    # 光晕边上的低对比小方块
    for (wx, wy, ms, c) in [(-2.35, 2.62, 10, "#FBE5EC"), (1.95, 2.15, 10, "#FBE5EC"),
                            (-2.62, 1.07, 8, "#FBE5EC"), (2.42, 1.42, 8, "#FBE5EC"),
                            (2.12, 0.72, 8, "#FBE5EC"), (-2.05, 0.66, 8, "#FBE5EC")]:
        p = w2p(wx, wy)
        d.rectangle([p[0], p[1], p[0] + ms, p[1] + ms], fill=rgba(c))

    # 像素四角星
    def spark(wx, wy, arm, thick, cell, col):
        p = w2p(wx, wy)
        for i in range(-arm, arm + 1):
            for (ox, oy, w_, h_) in [(i * cell, -thick // 2, cell, thick), (-thick // 2, i * cell, thick, cell)]:
                d.rectangle([p[0] + ox, p[1] + oy, p[0] + ox + w_ - 1, p[1] + oy + h_ - 1], fill=rgba(col))

    spark(-2.62, 2.78, 2, 12, 6, "#FFFFFF")
    spark(2.28, 2.86, 1, 12, 6, "#F2A9C4")
    spark(-2.9, 0.92, 1, 12, 6, "#F2A9C4")
    spark(2.66, 0.56, 1, 12, 6, "#FFFFFF")
    spark(-1.72, 3.02, 1, 12, 6, "#F2A9C4")
    spark(1.42, 3.08, 1, 12, 6, "#FFFFFF")
    # 小方块纸屑
    for (wx, wy, ms, c) in [(-2.2, 2.34, 8, "#FFFFFF"), (1.66, 2.72, 8, "#F2A9C4"),
                            (-1.42, 2.56, 8, "#FFFFFF"), (2.9, 1.86, 8, "#FBE5EC"),
                            (-2.86, 1.62, 6, "#FFFFFF"), (0.42, 3.3, 6, "#F2A9C4")]:
        p = w2p(wx, wy)
        d.rectangle([p[0], p[1], p[0] + ms, p[1] + ms], fill=rgba(c))

    img.convert("RGB").save(os.path.join(ASSETS, "ui_wall_paper.png"))
    print("ui_wall_paper.png", img.size, "halo px", (cx, cy))


# =====================================================================
# 6. 电视机铭牌 ui_tv_badge.png（124×40 → 世界 0.62 × 0.20）—— 只有像素 MUTE，无中文
# =====================================================================
def build_tv_badge():
    W, H = 124, 40
    im = Image.new("RGBA", (W, H), rgba("#FFF6E8"))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W - 1, H - 1], outline=rgba("#B79E86"), width=2)
    d.rectangle([3, 3, W - 4, H - 4], outline=rgba("#E8D5BC"), width=1)
    # 像素 MUTE（cell=4，5×7 字形）：4*20 + 3*4 = 92 宽、28 高，居中
    cell = 4
    x = (W - 92) // 2
    y0 = (H - 28) // 2
    for ch in "MUTE":
        g = GLYPHS[ch]
        for r, row in enumerate(g):
            for c, v in enumerate(row):
                if v == "1":
                    d.rectangle([x + c * cell, y0 + r * cell, x + (c + 1) * cell - 1, y0 + (r + 1) * cell - 1],
                                fill=rgba("#C2427E"))
        x += 5 * cell + 4
    im.save(os.path.join(ASSETS, "ui_tv_badge.png"))
    print("ui_tv_badge.png", im.size)


# =====================================================================
# 7. 稿纸顶页 ui_paper_lines.png（256×180）
# =====================================================================
def build_paper_lines():
    W, H = 256, 180
    im = Image.new("RGBA", (W, H), rgba("#FFF9EE"))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W - 1, H - 1], outline=rgba("#E4D2B8"), width=2)
    for y in range(26, H - 12, 24):
        d.rectangle([10, y, W - 11, y + 1], fill=rgba("#EBDCC5"))
    # 玫红页边线
    d.rectangle([26, 6, 27, H - 7], fill=rgba("#F2A9C4"))
    # 像素“手写”短划
    rng_col = ["#5E5260", "#7A6C7E", "#5E5260", "#8E7F92"]
    import random
    rng = random.Random(7)
    for row, y in enumerate([32, 56, 80, 104, 128]):
        x = 38
        n = rng.randint(4, 6)
        for i in range(n):
            w_ = rng.randint(10, 26)
            d.rectangle([x, y, x + w_, y + 3], fill=rgba(rng_col[(row + i) % 4]))
            x += w_ + rng.randint(7, 12)
    # 玫红印章（右下）
    d.rectangle([190, 118, 232, 158], outline=rgba("#C2427E"), width=4)
    d.rectangle([198, 128, 224, 131], fill=rgba("#C2427E"))
    d.rectangle([208, 122, 214, 154], fill=rgba("#C2427E"))
    d.rectangle([200, 144, 222, 147], fill=rgba("#C2427E"))
    im.save(os.path.join(ASSETS, "ui_paper_lines.png"))
    print("ui_paper_lines.png", im.size)


if __name__ == "__main__":
    build_title()
    build_mute()
    build_icons()
    build_vignette()
    build_wall()
    build_tv_badge()
    build_paper_lines()
    print("done →", ASSETS)