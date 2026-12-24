# -*- coding: utf-8 -*-
"""Mute（未刊载）应用图标生成器 · v6

设计说明
--------
迭代：v1 角色头像（思艺）→ v2 对话气泡（像社交软件）→ v3 稿纸页（太平、像办公软件）
→ v4 拉链嘴唇 / v5 非人物三草案（均被否决）→ v6 回到人物。

v6 不再手绘像素头像，而是直接用游戏里那位 3D 体素主角「思艺」的模型本体
（res://角色/思艺/exports/protagonist.glb，Idle 第 0 帧），
由 scripts/render_icon_bust.gd 在 Godot 的透明底 SubViewport 里渲染出头肩像
（图标/xiyi_bust_1536.png，灯光与配色与启动页 v1 完全一致），再合成到稿纸底上：

  · 底：暖奶油稿纸 #FAF1E2 + 24 px 格线 #EFE2CE（与启动页同一套「稿纸」语言）
  · 粉色双层光晕（中心 (256, 274)，外圈 r 210 / 内圈 r 194）托住头肩
  · 右上角玫红书签丝带（V 形尾，压在头发后面）
  · 点缀：少量白色 / 玫粉像素四角星与小方块
  · 主体：思艺头肩像（原始 1536 px → LANCZOS 缩到 512 画布 582 px），
         墨黑长发 + 呆毛、玫粉短夹克、干枯玫瑰长围巾、永远闭合的玫粉小嘴
  · 3D 渲染带透明通道，不另加描边 / 硬投影，保留体素块面的真实明暗。

输出
----
  icon.svg                  512×512 矢量图标（底为矢量，人物为内嵌 base64 PNG，自包含）
  图标/icon_512.png         512×512 主图
  图标/icon_256.png / 128 / 64 / 48 / 32 / 16   多尺寸导出
  图标/icon.ico             多尺寸 Windows 图标
  图标/icon_sheet.png       图标展示板（深浅底对照 + 小尺寸可读性 + 用色）

依赖
----
  图标/xiyi_bust_1536.png   先运行：
      godot --path <工程> -s scripts/render_icon_bust.gd
  再运行： python scripts/build_icon.py
"""
import base64
import io
import json
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "scripts", "_pylib"))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

OUT_DIR = os.path.join(BASE, "图标")
SVG_PATH = os.path.join(BASE, "icon.svg")
BUST_PATH = os.path.join(OUT_DIR, "xiyi_bust_1536.png")
LAYOUT_PATH = os.path.join(OUT_DIR, "xiyi_bust_1536.layout.json")

# ---------------------------------------------------------------- palette
C = {
    "paper": "#FAF1E2", "paper_grid": "#EFE2CE",
    "halo": "#F9D9E4", "halo_ring": "#FCE7EE",
    "spark": "#FFFFFF", "spark2": "#F2A9C4",
    "ink": "#26232D",
    "ribbon": "#C2427E", "ribbon_light": "#E0619F", "ribbon_dark": "#9A2F63",
}

CANVAS = 512
RADIUS = 112
HALO_CX, HALO_CY = 256.0, 282.0

# 人物贴放（512 画布坐标）：原始 1536 渲染图 → 缩放 582/1536，左上 (-30, -11)
BUST_SRC = 1536.0
BUST_DST = 548.0
BUST_X, BUST_Y = -13.0, -4.0

shapes = []         # ("r", x, y, w, h, color) | ("p", [(x,y)...], color) | ("c", cx, cy, r, color)


def RP(x, y, w, h, c):
    shapes.append(("r", float(x), float(y), float(w), float(h), C.get(c, c)))


def CX(cx, cy, r, c):
    shapes.append(("c", float(cx), float(cy), float(r), C.get(c, c)))


def POLY(pts, c):
    shapes.append(("p", [(float(px), float(py)) for px, py in pts], C.get(c, c)))


def sparkle(cx, cy, arm, thick, c, cell=6):
    """像素四角星（由方块拼成，保持像素风）"""
    for i in range(-arm, arm + 1):
        RP(cx + i * cell, cy - thick / 2, cell, thick, c)
        RP(cx - thick / 2, cy + i * cell, thick, cell, c)


# =================================================================
# 1. 底：圆角稿纸 + 格线 + 粉色光晕 + 像素星
# =================================================================
def draw_background():
    RP(0, 0, CANVAS, CANVAS, "paper")
    # 稿纸格线（24px 网格，2px 线）
    grid = 24
    off = 8
    for i in range(-1, 24):
        x = off + i * grid
        RP(x, 0, 2, CANVAS, "paper_grid")
        RP(0, x, CANVAS, 2, "paper_grid")
    # 光晕：外圈浅粉 + 内圈粉（托住思艺的头肩）
    CX(HALO_CX, HALO_CY, 224, "halo_ring")
    CX(HALO_CX, HALO_CY, 208, "halo")
    # 光晕外沿的低对比小方块（只在人物两侧露出）
    for (mx, my, ms) in [(104, 86, 8), (430, 372, 8), (56, 232, 6), (472, 268, 6)]:
        RP(mx, my, ms, ms, "halo_ring")
    # 像素四角星（少量，别抢脸）
    sparkle(70, 112, 2, 12, "spark")        # 左上 白（主星）
    sparkle(404, 60, 1, 12, "spark2")       # 右上 玫粉
    sparkle(66, 352, 1, 12, "spark2")       # 左中 玫粉
    sparkle(468, 424, 1, 12, "spark")       # 右下 白
    # 小方块点缀
    RP(150, 54, 8, 8, "spark2")
    RP(478, 322, 6, 6, "spark2")


# =================================================================
# 2. 书签丝带（右上角垂下，压在人物后面）
# =================================================================
def draw_bookmark():
    x0, x1 = 428, 464
    top, bot, notch = 24, 172, 146
    mid = (x0 + x1) / 2.0
    POLY([(x0, top), (x1, top), (x1, bot), (mid, notch), (x0, bot)], "ribbon")
    # 右侧亮条
    POLY([(x1 - 12, top), (x1, top), (x1, bot), (x1 - 12, bot - 9)], "ribbon_light")
    # 左侧暗边
    POLY([(x0, top), (x0 + 6, top), (x0 + 6, bot - 3), (x0, bot)], "ribbon_dark")
    # 丝带上的小菱形
    cx, cy = 446, 66
    for (dx, dy) in [(0, -6), (6, 0), (-6, 0), (0, 6)]:
        RP(cx + dx - 3, cy + dy - 3, 6, 6, "ribbon_light")


# =================================================================
# assemble
# =================================================================
def build_shapes():
    shapes.clear()
    draw_background()
    draw_bookmark()
    return list(shapes)


# =================================================================
# SVG output（底为矢量，人物为内嵌 base64 PNG）
# =================================================================
def bust_svg_image():
    """给 SVG 内嵌用的 512 画布尺寸人物图（RGBA PNG → base64）"""
    raw = Image.open(BUST_PATH).convert("RGBA")
    n = int(round(BUST_DST * 2))  # 1024，够 512 矢量图标用
    im = raw.resize((n, n), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def write_svg(shapes, path):
    def f(v):
        s = ("%.2f" % v).rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s

    b64 = bust_svg_image()
    lines = []
    lines.append('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="512" height="512" viewBox="0 0 512 512">')
    lines.append('  <title>Mute · 未刊载 — icon</title>')
    lines.append('  <defs><clipPath id="r"><rect x="0" y="0" width="512" height="512" rx="%d" ry="%d"/></clipPath></defs>' % (RADIUS, RADIUS))
    lines.append('  <g clip-path="url(#r)">')
    for sh in shapes:
        if sh[0] == "r":
            _, x, y, w, h, c = sh
            lines.append('    <rect x="%s" y="%s" width="%s" height="%s" fill="%s"/>' % (f(x), f(y), f(w), f(h), c))
        elif sh[0] == "p":
            _, pts, c = sh
            p = " ".join("%s,%s" % (f(px), f(py)) for px, py in pts)
            lines.append('    <polygon points="%s" fill="%s"/>' % (p, c))
        elif sh[0] == "c":
            _, cx, cy, r, c = sh
            lines.append('    <circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (f(cx), f(cy), f(r), c))
    lines.append('    <image x="%s" y="%s" width="%s" height="%s" preserveAspectRatio="none" href="data:image/png;base64,%s" xlink:href="data:image/png;base64,%s"/>' % (
        f(BUST_X), f(BUST_Y), f(BUST_DST), f(BUST_DST), b64, b64))
    lines.append('  </g>')
    lines.append('  <rect x="0.5" y="0.5" width="511" height="511" rx="%d" ry="%d" fill="none"/>' % (RADIUS, RADIUS))
    lines.append('</svg>')
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


# =================================================================
# PNG raster（底：2048 超采样 → 1024；人物：LANCZOS 缩放合成；圆角遮罩）
# =================================================================
def render_master(master=1024, ss=2):
    """返回 master×master 的 RGBA 图"""
    W = master * ss
    k = W / float(CANVAS)
    bg = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(bg)
    for sh in build_shapes():
        if sh[0] == "r":
            _, x, y, w, h, c = sh
            x0, y0 = int(round(x * k)), int(round(y * k))
            x1, y1 = int(round((x + w) * k)), int(round((y + h) * k))
            if x1 > x0 and y1 > y0:
                d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=c)
        elif sh[0] == "p":
            _, pts, c = sh
            d.polygon([(px * k, py * k) for px, py in pts], fill=c)
        elif sh[0] == "c":
            _, cx, cy, r, c = sh
            d.ellipse([(cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k], fill=c)
    if ss > 1:
        bg = bg.resize((master, master), Image.LANCZOS)

    # 人物合成
    raw = Image.open(BUST_PATH).convert("RGBA")
    kk = master / float(CANVAS)
    n = int(round(BUST_DST * kk))
    char = raw.resize((n, n), Image.LANCZOS)
    layer = Image.new("RGBA", (master, master), (0, 0, 0, 0))
    layer.paste(char, (int(round(BUST_X * kk)), int(round(BUST_Y * kk))), char)
    img = Image.alpha_composite(bg, layer)

    # rounded-corner mask
    mask = Image.new("L", (master, master), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([0, 0, master - 1, master - 1], radius=RADIUS * kk, fill=255)
    img.putalpha(mask)
    return img


def _font(path, size, index=0):
    try:
        return ImageFont.truetype(path, size, index=index)
    except Exception:
        return ImageFont.load_default()


def build_sheet(master):
    """图标展示板 1600×1120"""
    W, H = 1600, 1120
    sheet = Image.new("RGB", (W, H), "#F6EDDD")
    d = ImageDraw.Draw(sheet)

    f_title = _font("C:/Windows/Fonts/msyhbd.ttc", 50)
    f_h = _font("C:/Windows/Fonts/msyhbd.ttc", 22)
    f_body = _font("C:/Windows/Fonts/msyh.ttc", 19)
    f_small = _font("C:/Windows/Fonts/msyh.ttc", 16)
    f_mono = _font("C:/Windows/Fonts/consola.ttf", 15)

    INK = "#26232D"
    ROSE = "#9E4E68"
    SUB = "#8A7B86"
    LINE = "#E2D2BC"

    # ---- 稿纸格线（淡） ----
    for gx in range(0, W, 40):
        d.line([(gx, 0), (gx, H)], fill="#F1E5D2", width=1)
    for gy in range(0, H, 40):
        d.line([(0, gy), (W, gy)], fill="#F1E5D2", width=1)

    # ---- 标题区 ----
    d.text((72, 48), "Mute · 未刊载", font=f_title, fill=INK)
    d.text((476, 66), "应用图标 · APP ICON", font=f_h, fill=ROSE)
    d.text((478, 98), "v6  /  主角思艺 · 头肩像  /  512 × 512  /  corner 112 px", font=f_body, fill=SUB)
    d.line([(72, 140), (W - 72, 140)], fill=LINE, width=2)

    def icon_at(size):
        return master.resize((size, size), Image.LANCZOS)

    # ---- 左：470 浅底大图（带柔和投影） ----
    bx, by, bs = 76, 186, 470
    d.rounded_rectangle([bx + 8, by + 14, bx + bs + 8, by + bs + 14], radius=104, fill="#E7D6C0")
    ic = icon_at(bs)
    sheet.paste(ic, (bx, by), ic)
    d.text((bx, by + bs + 28), "浅色底（稿纸 / 教室墙 #F6EDDD）", font=f_body, fill=INK)

    # ---- 中：470 深底大图 ----
    dx, dy, ds = 590, 186, 470
    d.rounded_rectangle([dx, dy, dx + ds, dy + ds], radius=104, fill="#1F1D25")
    d.rounded_rectangle([dx + 1, dy + 1, dx + ds - 1, dy + ds - 1], radius=103, outline="#3A3546", width=2)
    sheet.paste(ic, (dx, dy), ic)
    d.text((dx, dy + ds + 28), "深色底（影棚 #1F1D25）", font=f_body, fill=INK)

    # ---- 右列：尺寸 / 用色 / 设计要点 ----
    rx = 1104
    d.text((rx, 178), "多尺寸 · SIZES", font=f_h, fill=ROSE)
    sizes = [128, 96, 64, 48, 32, 16]
    xx, yy = rx, 216
    for sz in sizes:
        ic2 = icon_at(sz)
        sheet.paste(ic2, (xx, yy), ic2)
        d.text((xx, yy + sz + 5), "%d" % sz, font=f_mono, fill=SUB)
        xx += sz + 12
    # 深色小条
    d.rounded_rectangle([rx, 426, W - 72, 510], radius=20, fill="#1F1D25")
    xx = rx + 20
    for sz in (64, 48, 32, 16):
        ic2 = icon_at(sz)
        sheet.paste(ic2, (xx, 426 + (84 - sz) // 2), ic2)
        xx += sz + 28

    # 用色
    d.text((rx, 538), "用色 · PALETTE", font=f_h, fill=ROSE)
    swatches = [
        ("paper", "#FAF1E2"), ("paper_grid", "#EFE2CE"),
        ("halo_ring", "#FCE7EE"), ("halo", "#F9D9E4"),
        ("spark", "#FFFFFF"), ("spark2", "#F2A9C4"),
        ("ribbon", "#C2427E"), ("ribbon_light", "#E0619F"),
        ("ribbon_dark", "#9A2F63"), ("hair", "#2A2430"),
        ("skin", "#FFE0CE"), ("mouth", "#D96C98"),
        ("jacket", "#F7C8DA"), ("scarf", "#9E4E68"),
        ("denim", "#82AAD6"), ("ink", "#26232D"),
    ]
    for i, (nm, hx) in enumerate(swatches):
        col = i % 2
        row = i // 2
        sx = rx + col * 206
        sy = 576 + row * 32
        d.rounded_rectangle([sx, sy, sx + 24, sy + 24], radius=6, fill=hx, outline="#D8C7B5", width=1)
        d.text((sx + 32, sy + 4), nm, font=f_mono, fill=INK)

    # 设计要点
    ny = 576 + 8 * 32 + 26
    d.text((rx, ny), "设计要点 · NOTES", font=f_h, fill=ROSE)
    notes = [
        "· 主角思艺：游戏内 3D 体素模型本体（protagonist.glb）",
        "  Idle 第 0 帧，Godot 透明底渲染，不是手绘 / AI 图。",
        "· 墨黑长发 + 呆毛、玫粉短夹克、干枯玫瑰围巾、永远闭合",
        "  的玫粉小嘴 —— 没说出口，所以故事「未刊载」。",
        "· 底沿用启动页 v1：稿纸 + 格线 + 粉晕 + 玫红书签丝带",
        "  + 少量像素星；人物在前、丝带压发，保留 3D 明暗。",
        "· 重出：跑 scripts/render_icon_bust.gd 出透明底人物图，",
        "  再跑 scripts/build_icon.py 生成全部尺寸与展示板。",
    ]

    for i, t in enumerate(notes):
        d.text((rx, ny + 36 + i * 21), t, font=f_small, fill=INK)

    # ---- 页脚 ----
    d.line([(72, H - 56), (W - 72, H - 56)], fill=LINE, width=2)
    d.text((72, H - 44), "Mute（未刊载）· 图标 v6 · scripts/build_icon.py 可一键重出", font=f_small, fill=SUB)
    d.text((W - 72 - 430, H - 44), "PALETTE: README §5 · 40-COLOR FLAT", font=f_mono, fill=SUB)

    out = os.path.join(OUT_DIR, "icon_sheet.png")
    sheet.save(out)
    return out


def main():
    if not os.path.exists(BUST_PATH):
        raise SystemExit("缺少人物渲染图 %s，请先运行 scripts/render_icon_bust.gd" % BUST_PATH)
    os.makedirs(OUT_DIR, exist_ok=True)
    shapes = build_shapes()
    write_svg(shapes, SVG_PATH)
    master = render_master(1024, ss=2)
    master.resize((512, 512), Image.LANCZOS).save(os.path.join(OUT_DIR, "icon_512.png"))
    for sz in (256, 128, 64, 48, 32, 16):
        master.resize((sz, sz), Image.LANCZOS).save(os.path.join(OUT_DIR, "icon_%d.png" % sz))
    master.save(os.path.join(OUT_DIR, "icon_1024.png"))
    ico_sizes = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    master.resize((256, 256), Image.LANCZOS).save(os.path.join(OUT_DIR, "icon.ico"), sizes=ico_sizes)
    dbg = os.path.join(OUT_DIR, "_preview_1024.png")
    if os.path.exists(dbg):
        os.remove(dbg)
    sheet = build_sheet(master)
    print("icon written:", SVG_PATH)
    print("icon sheet:", sheet)


if __name__ == "__main__":
    main()