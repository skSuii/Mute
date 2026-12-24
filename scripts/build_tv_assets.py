# -*- coding: utf-8 -*-
"""启动页 v2「桌上的电视」· 电视节目素材生成器

输出（场景/启动页/assets/tv/）：
  scanlines.png / noise_0..5.png      CRT 扫描线 + 角落压暗 + 玻璃反光；6 帧雪花
  tv_ident_bg.png                     标题台标底：稿纸 + 格线 + 粉晕 + 像素星 + 书签丝带
  tv_title_footer.png                 台标小字「MUTE BROADCASTING · 第 01 话」
  tv_news_bg.png / tv_news_desk.png / tv_anchor.png / tv_anchor_blink.png
  tv_news_headline_1.png / _2.png / tv_ticker.png      未刊新闻演播室 + 主播 + 头条卡 + 滚动字幕
  tv_weather_bg.png / tv_sun.png / tv_cloud_big.png / tv_cloud_small.png
  tv_weather_title.png / tv_weather_temp.png / tv_weather_cond.png / tv_weather_days.png
  tv_ad_bg.png / tv_milk.png / tv_ad_title.png / tv_ad_sub.png / tv_ad_price.png
  tv_cat_bg.png / tv_cat_1.png / tv_cat_2.png / tv_cat_title.png / tv_cat_sub.png
  tv_bars_bg.png                      信号测试彩条
  tv_bug_news / weather / ad / anime / bars / title .png + tv_onair.png + tv_clock.png

运行： python scripts/build_tv_assets.py
"""
import math
import os
import random
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "scripts", "_pylib"))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

OUT = os.path.join(BASE, "场景", "启动页", "assets", "tv")
os.makedirs(OUT, exist_ok=True)

F_HEI = "C:/Windows/Fonts/simhei.ttf"
W, H = 512, 384

INK = "#26232D"
PAPER = "#FAF1E2"
PAPER_GRID = "#EFE2CE"
ROSE = "#C2427E"
ROSE_L = "#E0619F"
ROSE_D = "#9A2F63"
PINK = "#F7C8DA"
PINK_L = "#FBD6E4"
PINK_S = "#FCE7EE"
HALO = "#F9D9E4"
SCARF = "#9E4E68"
DENIM = "#82AAD6"
DENIM_L = "#A0C1E3"
CREAM = "#FFF6E8"
MINT = "#BFE3D0"
YELLOW = "#FFE08A"


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgba(h, a=255):
    return hexc(h) + (a,)


# ------------------------------------------------------------------ 像素字
def px_text(s, size, color, k=1, threshold=112, shadow=None, shadow_off=2, font=F_HEI):
    """SimHei 小字号 → 阈值化 → 可选 k 倍最近邻放大（像素字）。返回 RGBA（紧裁）。"""
    f = ImageFont.truetype(font, size)
    tmp = Image.new("L", (8, 8))
    tw = int(ImageDraw.Draw(tmp).textlength(s, font=f))
    asc, desc = f.getmetrics()
    m = Image.new("L", (tw + 12, asc + desc + 10), 0)
    ImageDraw.Draw(m).text((4, 4), s, font=f, fill=255)
    m = m.point(lambda v: 255 if v >= threshold else 0)
    bb = m.getbbox()
    if bb is None:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    m = m.crop(bb)
    if k > 1:
        m = m.resize((m.width * k, m.height * k), Image.NEAREST)
    pad = shadow_off if shadow else 0
    out = Image.new("RGBA", (m.width + pad, m.height + pad), (0, 0, 0, 0))
    if shadow:
        out.paste(Image.new("RGBA", m.size, rgba(shadow)), (shadow_off, shadow_off), m)
    out.paste(Image.new("RGBA", m.size, rgba(color)), (0, 0), m)
    return out


def plate(text, size, fg, bg, pad_x=10, pad_y=5, border=None, bw=3, shadow=None, soff=(4, 4), threshold=112):
    t = px_text(text, size, fg, threshold=threshold)
    w = t.width + pad_x * 2
    h = t.height + pad_y * 2
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    if shadow:
        d.rectangle([soff[0], soff[1], soff[0] + w - 1, soff[1] + h - 1], fill=rgba(shadow))
    d.rectangle([0, 0, w - 1, h - 1], fill=rgba(bg))
    if border:
        d.rectangle([0, 0, w - 1, h - 1], outline=rgba(border), width=bw)
    out.alpha_composite(t, (pad_x, pad_y))
    return out


def save(img, name):
    img.save(os.path.join(OUT, name))
    print("  ", name, img.size)


# ================================================================== 1. CRT 覆盖层
def build_crt():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    px = im.load()
    for y in range(H):
        for x in range(W):
            a = 0
            if y % 3 == 2:
                a = 34
            # 椭圆暗角
            dx = (x - W / 2) / (W / 2)
            dy = (y - H / 2) / (H / 2)
            r = math.sqrt(dx * dx + dy * dy)
            if r > 0.72:
                a = max(a, int(min(1.0, (r - 0.72) / 0.62) ** 1.5 * 150))
            if a > 0:
                px[x, y] = (20, 15, 28, a)
    # 玻璃反光斜带
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    gd.polygon([(0, 0), (150, 0), (0, 168)], fill=(255, 255, 255, 12))
    gd.polygon([(214, 0), (262, 0), (0, 274), (0, 236)], fill=(255, 255, 255, 7))
    im = Image.alpha_composite(im, gl)
    save(im, "scanlines.png")

    rng = random.Random(20261221)
    for fi in range(6):
        n = Image.new("RGB", (128, 96))
        np_ = n.load()
        b = rng.randint(-18, 18)
        for yy in range(96):
            rowb = b + rng.randint(-8, 8)
            for xx in range(128):
                v = max(12, min(238, rng.randint(36, 216) + rowb))
                np_[xx, yy] = (v, v - 6, min(255, v + 12))
        n = n.resize((W, H), Image.NEAREST).convert("RGBA")
        # 一条滚动暗带
        band = Image.new("RGBA", (W, 42), (10, 8, 16, 36))
        n.alpha_composite(band, (0, (fi * 67 + 30) % H))
        save(n, "noise_%d.png" % fi)


# ================================================================== 2. 标题台标
def px_rect(d, x, y, w, h, col):
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=rgba(col))


def sparkle(d, cx, cy, arm, thick, col, cell=6):
    for i in range(-arm, arm + 1):
        px_rect(d, cx + i * cell, cy - thick // 2, cell, thick, col)
        px_rect(d, cx - thick // 2, cy + i * cell, thick, cell, col)


def build_ident():
    im = Image.new("RGBA", (W, H), rgba(PAPER))
    d = ImageDraw.Draw(im)
    for i in range(-1, 22):
        p = 8 + i * 24
        d.rectangle([p, 0, p + 1, H], fill=rgba(PAPER_GRID))
        d.rectangle([0, p, W, p + 1], fill=rgba(PAPER_GRID))
    # 双层粉晕
    d.ellipse([256 - 152, 182 - 152, 256 + 152, 182 + 152], fill=rgba(PINK_S))
    d.ellipse([256 - 134, 182 - 134, 256 + 134, 182 + 134], fill=rgba(HALO))
    # 低对比小方块
    for (mx, my, ms) in [(100, 150, 8), (404, 236, 8), (58, 236, 6), (446, 150, 6)]:
        px_rect(d, mx, my, ms, ms, PINK_S)
    # 像素星
    sparkle(d, 36, 44, 1, 12, "#FFFFFF")
    sparkle(d, 486, 330, 1, 12, ROSE_L)
    sparkle(d, 60, 334, 1, 12, "#F2A9C4")
    sparkle(d, 452, 322, 1, 12, "#FFFFFF")
    px_rect(d, 22, 310, 8, 8, "#F2A9C4")
    px_rect(d, 482, 60, 8, 8, "#F2A9C4")
    px_rect(d, 94, 350, 6, 6, "#FFFFFF")
    # 书签丝带
    x0, x1 = 432, 466
    mid = (x0 + x1) / 2
    d.polygon([(x0, 0), (x1, 0), (x1, 116), (mid, 96), (x0, 116)], fill=rgba(ROSE))
    d.polygon([(x1 - 10, 0), (x1, 0), (x1, 116), (x1 - 10, 108)], fill=rgba(ROSE_L))
    d.polygon([(x0, 0), (x0 + 6, 0), (x0 + 6, 114), (x0, 116)], fill=rgba(ROSE_D))
    for (dx, dy) in [(0, -6), (6, 0), (-6, 0), (0, 6)]:
        for (ox, oy) in [(dx - 3, dy - 3)]:
            px_rect(d, 449 + ox, 40 + oy, 6, 6, ROSE_L)
    # 底部台标脚注衬底不要；脚注由 tv_title_footer.png 在引擎里叠
    save(im, "tv_ident_bg.png")

    ft = px_text("MUTE BROADCASTING  ·  第 01 话", 20, SCARF)
    save(ft, "tv_title_footer.png")


# ================================================================== 3. 未刊新闻
def build_news():
    # ---- 背景（演播室墙）----
    im = Image.new("RGB", (W, H), hexc("#221F33"))
    px = im.load()
    top, bot = hexc("#3A3556"), hexc("#211E31")
    for y in range(H):
        c = tuple(int(round(top[i] + (bot[i] - top[i]) * y / (H - 1))) for i in range(3))
        for x in range(W):
            px[x, y] = c
    im = im.convert("RGBA")
    d = ImageDraw.Draw(im)
    # 背景圆拱
    d.ellipse([256 - 206, 150 - 152, 256 + 206, 150 + 152], fill=rgba("#403B5D"))
    d.ellipse([256 - 172, 150 - 120, 256 + 172, 150 + 120], fill=rgba("#48426A"))
    # 灯束
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.polygon([(0, 0), (132, 0), (330, 384), (110, 384)], fill=(255, 255, 255, 9))
    ld.polygon([(340, 0), (398, 0), (512, 290), (512, 384)], fill=(255, 255, 255, 7))
    im = Image.alpha_composite(im, lay)
    d = ImageDraw.Draw(im)
    # 顶部台标小字（放在左角标与右时钟之间）
    t = px_text("MUTE NEWS", 16, "#8F7BAE")
    im.alpha_composite(t, (324 - t.width // 2, 14))
    # 地板
    d.rectangle([0, 336, W, H], fill=rgba("#1A1828"))
    d.rectangle([0, 336, W, 338], fill=rgba("#C2427E"))
    save(im, "tv_news_bg.png")

    # ---- 演播桌（透明底，盖在主播前面）----
    desk = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(desk)
    dd.rectangle([24, 252, 487, 268], fill=rgba("#F6E6D2"))       # 桌面
    dd.rectangle([24, 252, 487, 255], fill=rgba("#FFF7EC"))
    dd.rectangle([24, 268, 487, 340], fill=rgba("#B8799A"))       # 桌体
    dd.rectangle([24, 322, 487, 340], fill=rgba("#9C6084"))       # 底部暗边
    dd.rectangle([24, 268, 31, 340], fill=rgba(ROSE))             # 左侧玫红条
    dd.rectangle([480, 268, 487, 340], fill=rgba(ROSE))
    # 桌牌
    badge = plate("MUTE NEWS · 未刊新闻", 16, CREAM, ROSE, 12, 6, border=INK, bw=3)
    desk.alpha_composite(badge, (256 - badge.width // 2, 280))
    save(desk, "tv_news_desk.png")

    # ---- 主播（正/眨眼）----
    def anchor(closed=False):
        a = Image.new("RGBA", (160, 236), (0, 0, 0, 0))
        ad = ImageDraw.Draw(a)
        SKIN, SKIN_D = "#FFDCC8", "#F3C2A8"
        HAIR, HAIR_L = "#26232D", "#443D52"
        # 西装肩
        ad.rectangle([26, 132, 133, 236], fill=rgba("#353053"))
        ad.rectangle([26, 132, 40, 236], fill=rgba("#2C2845"))
        ad.rectangle([119, 132, 133, 236], fill=rgba("#2C2845"))
        ad.rectangle([40, 132, 119, 150], fill=rgba("#3D3860"))
        # 衬衫
        ad.rectangle([66, 128, 94, 182], fill=rgba("#FFF4E4"))
        ad.polygon([(66, 156), (94, 156), (84, 180), (76, 180)], fill=rgba("#F4E6D2"))
        # 领带
        ad.rectangle([75, 138, 85, 150], fill=rgba(ROSE_L))
        ad.rectangle([77, 150, 83, 192], fill=rgba(ROSE))
        ad.rectangle([79, 192, 81, 200], fill=rgba(ROSE))
        # 西装翻领
        ad.polygon([(56, 130), (70, 128), (78, 164), (58, 168)], fill=rgba("#4A4470"))
        ad.polygon([(104, 130), (90, 128), (82, 164), (102, 168)], fill=rgba("#4A4470"))
        # 口袋巾
        ad.rectangle([98, 158, 110, 164], fill=rgba(PINK_L))
        ad.rectangle([66, 176, 72, 180], fill=rgba(ROSE_L))
        # 脖子
        ad.rectangle([68, 116, 92, 134], fill=rgba(SKIN_D))
        # 头（阶梯圆角）
        ad.rectangle([52, 62, 108, 120], fill=rgba(SKIN))
        ad.rectangle([56, 56, 104, 64], fill=rgba(SKIN))
        for (cx, cy) in [(46, 102), (108, 102)]:  # 耳
            ad.rectangle([cx, cy, cx + 7, cy + 14], fill=rgba(SKIN_D))
        # 头发
        ad.rectangle([48, 44, 112, 62], fill=rgba(HAIR))
        ad.rectangle([44, 54, 112, 78], fill=rgba(HAIR))
        ad.rectangle([44, 78, 56, 108], fill=rgba(HAIR))
        ad.rectangle([106, 78, 116, 100], fill=rgba(HAIR))
        ad.rectangle([56, 70, 96, 78], fill=rgba(HAIR))  # 刘海
        ad.rectangle([60, 62, 92, 70], fill=rgba(HAIR_L))
        ad.rectangle([70, 44, 96, 50], fill=rgba(HAIR_L))
        # 眉
        ad.rectangle([60, 84, 74, 88], fill=rgba("#9C736C"))
        ad.rectangle([86, 84, 100, 88], fill=rgba("#9C736C"))
        # 眼
        if closed:
            ad.rectangle([60, 96, 74, 100], fill=rgba("#6E4F58"))
            ad.rectangle([86, 96, 100, 100], fill=rgba("#6E4F58"))
        else:
            ad.rectangle([60, 92, 74, 106], fill=rgba("#1F1929"))
            ad.rectangle([86, 92, 100, 106], fill=rgba("#1F1929"))
            ad.rectangle([62, 94, 67, 99], fill=rgba("#FFFFFF"))
            ad.rectangle([88, 94, 93, 99], fill=rgba("#FFFFFF"))
            ad.rectangle([68, 102, 74, 106], fill=rgba("#352B42"))
            ad.rectangle([94, 102, 100, 106], fill=rgba("#352B42"))
        # 腮红 + 嘴
        ad.rectangle([54, 106, 62, 112], fill=rgba("#F5B5C6"))
        ad.rectangle([98, 106, 106, 112], fill=rgba("#F5B5C6"))
        ad.rectangle([74, 112, 86, 116], fill=rgba("#B55A78"))
        # 耳麦（小蜜蜂）
        ad.rectangle([108, 88, 116, 96], fill=rgba("#3A3344"))
        ad.rectangle([112, 94, 118, 116], fill=rgba("#3A3344"))
        ad.rectangle([104, 112, 112, 118], fill=rgba("#3A3344"))
        ad.rectangle([102, 114, 108, 120], fill=rgba(ROSE_L))
        return a

    save(anchor(False), "tv_anchor.png")
    save(anchor(True), "tv_anchor_blink.png")

    # ---- 头条卡 ----
    def headline(tag, lines, size=30):
        texts = [px_text(s, size, INK) for s in lines]
        tagt = px_text(tag, 17, CREAM)
        tw = tagt.width + 16
        lw = max(t.width for t in texts)
        w = max(tw, lw) + 34
        lh = max(t.height for t in texts) + 6
        h = 12 + tagt.height + 8 + 8 + len(lines) * lh + 10
        out = Image.new("RGBA", (w + 5, h + 5), (0, 0, 0, 0))
        d = ImageDraw.Draw(out)
        d.rectangle([5, 5, w + 4, h + 4], fill=rgba(ROSE_L))
        d.rectangle([0, 0, w - 1, h - 1], fill=rgba(PAPER), outline=rgba(INK), width=4)
        d.rectangle([10, 10, 10 + tw - 1, 10 + tagt.height + 7], fill=rgba(ROSE))
        out.alpha_composite(tagt, (18, 13))
        y = 12 + tagt.height + 14
        for t in texts:
            out.alpha_composite(t, ((w - t.width) // 2, y))
            y += lh
        return out

    save(headline("今日头条", ["校刊《未刊载》", "第 1 期仍在排版"]), "tv_news_headline_1.png")
    save(headline("校园快讯", ["午休铃一响", "全班都安静了"]), "tv_news_headline_2.png")

    # ---- 滚动字幕条 ----
    items = [
        "本站讯 · 校刊《未刊载》第 1 期 仍在排版",
        "高一（3）班 今日值日：全员到齐",
        "食堂 草莓牛奶 已售罄",
        "放学铃 17:30 准时响起",
        "校广播站 午间点歌 正在征集",
        "明日 多云转晴 12~21℃",
        "更多新闻 请锁定 未刊新闻",
    ]
    parts = []
    total = 24
    for it in items:
        t = px_text(it, 22, PAPER)
        parts.append(t)
        total += t.width + 18 + 24 + 18
    total += 24
    strip = Image.new("RGBA", (total, 34), (0, 0, 0, 0))
    x = 24
    for t in parts:
        strip.alpha_composite(t, (x, (34 - t.height) // 2))
        x += t.width + 18
        # 玫粉菱形分隔
        sd = ImageDraw.Draw(strip)
        sd.rectangle([x, 13, x + 7, 20], fill=rgba(ROSE_L))
        sd.rectangle([x + 3, 10, x + 4, 23], fill=rgba(ROSE_L))
        sd.rectangle([x - 3, 14, x + 10, 19], fill=rgba(ROSE_L))
        x += 24 + 18
    save(strip, "tv_ticker.png")


# ================================================================== 4. 天气预报
def build_weather():
    im = Image.new("RGB", (W, H), hexc("#B9D7EE"))
    px = im.load()
    top, bot = hexc("#A9CDEA"), hexc("#DCEBF4")
    for y in range(H):
        c = tuple(int(round(top[i] + (bot[i] - top[i]) * y / (H - 1))) for i in range(3))
        for x in range(W):
            px[x, y] = c
    im = im.convert("RGBA")
    d = ImageDraw.Draw(im)
    # 远处的云带
    for (x, y, w, h, c) in [(20, 60, 120, 10, "#C4DDEF"), (300, 40, 150, 8, "#C4DDEF"),
                            (360, 110, 110, 8, "#CFE4F2"), (60, 170, 90, 8, "#CFE4F2")]:
        d.rectangle([x, y, x + w, y + h], fill=rgba(c))
    # 地面
    d.rectangle([0, 300, W, H], fill=rgba(PAPER))
    d.rectangle([0, 300, W, 304], fill=rgba("#F2A9C4"))
    for gy in range(322, H, 22):
        d.rectangle([0, gy, W, gy + 1], fill=rgba(PAPER_GRID))
    for gx in range(10, W, 40):
        d.rectangle([gx, 304, gx + 1, H], fill=rgba(PAPER_GRID))
    save(im, "tv_weather_bg.png")

    # 太阳（像素阶梯圆 + 光芒 + 小脸）
    cell = 4
    n = 34
    sun = Image.new("RGBA", (n * cell, n * cell), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sun)
    c = n / 2.0
    for yy in range(n):
        for xx in range(n):
            dx, dy = xx + 0.5 - c, yy + 0.5 - c
            r = math.hypot(dx, dy)
            if r <= 8.2:
                col = "#FFE7A0"
            elif r <= 10.4:
                col = "#FFD97E"
            elif r <= 13.4 and r > 11.6:
                # 8 道光芒
                ang = math.atan2(dy, dx)
                k = int(round(ang / (math.pi / 4)))
                da = abs(ang - k * math.pi / 4)
                if da < 0.17:
                    col = "#FFD97E"
                else:
                    continue
            else:
                continue
            sd.rectangle([xx * cell, yy * cell, (xx + 1) * cell - 1, (yy + 1) * cell - 1], fill=rgba(col))
    # 脸
    for (ex, ey) in [(12, 15), (19, 15)]:
        sd.rectangle([ex * cell, ey * cell, ex * cell + 5, ey * cell + 7], fill=rgba(INK))
    sd.rectangle([9 * cell, 18 * cell, 10 * cell + 3, 18 * cell + 3], fill=rgba("#F59CB4"))
    sd.rectangle([23 * cell, 18 * cell, 24 * cell + 3, 18 * cell + 3], fill=rgba("#F59CB4"))
    sd.rectangle([15 * cell, 19 * cell, 18 * cell + 3, 19 * cell + 3], fill=rgba("#C2743E"))
    save(sun, "tv_sun.png")

    # 云
    def cloud(cw, ch, name, c1="#FFFFFF", c2="#E4EDF7"):
        cc = 4
        img = Image.new("RGBA", (cw * cc, ch * cc), (0, 0, 0, 0))
        cd = ImageDraw.Draw(img)
        # 底排整条
        cd.rectangle([4 * cc, (ch - 5) * cc, (cw - 5) * cc, (ch - 1) * cc], fill=rgba(c2))
        cd.rectangle([4 * cc, (ch - 6) * cc, (cw - 5) * cc, (ch - 3) * cc], fill=rgba(c1))
        for (bx, by, bw, bh) in [(7, ch - 10, cw - 14, 5), (10, ch - 13, cw // 2 - 8, 4), (cw // 2, ch - 12, cw // 2 - 12, 3)]:
            cd.rectangle([bx * cc, by * cc, (bx + bw) * cc, (by + bh) * cc], fill=rgba(c1))
        save(img, name)

    cloud(34, 15, "tv_cloud_big.png")
    cloud(24, 11, "tv_cloud_small.png")

    # 标题牌
    title = plate("天气预报", 34, INK, PAPER, 18, 8, border=INK, bw=4, shadow=ROSE_L, soff=(5, 5))
    # 左侧加玫红小方块
    extra = Image.new("RGBA", (title.width + 22, title.height), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(extra)
    d2.rectangle([4, 4, 4 + 5, title.height - 5], fill=rgba(ROSE_L))
    d2.rectangle([4, 4, 4 + 5, title.height - 5], fill=rgba(ROSE_L))
    extra.alpha_composite(title, (20, 0))
    save(extra, "tv_weather_title.png")

    save(px_text("19℃", 96, INK, shadow="#FFFFFF", shadow_off=5), "tv_weather_temp.png")
    save(px_text("多云转晴", 38, INK, shadow="#FFFFFF", shadow_off=3), "tv_weather_cond.png")
    save(px_text("东南风 2 级 · 湿度 62%", 19, "#4E6C86"), "tv_weather_info.png")

    # 三日预报条
    days = [("今天", "19℃", "sun"), ("明天", "21℃", "sun"), ("后天", "18℃", "cloud")]
    cw, ch = 148, 86
    days_img = Image.new("RGBA", (cw * 3 + 14 * 2 + 4, ch + 4), (0, 0, 0, 0))
    for i, (day, temp, ic) in enumerate(days):
        x = i * (cw + 14)
        chip = Image.new("RGBA", (cw + 4, ch + 4), (0, 0, 0, 0))
        cd = ImageDraw.Draw(chip)
        cd.rectangle([4, 4, cw + 3, ch + 3], fill=rgba("#F2A9C4"))
        cd.rectangle([0, 0, cw - 1, ch - 1], fill=rgba(CREAM), outline=rgba(INK), width=3)
        dt = px_text(day, 20, ROSE_D)
        chip.alpha_composite(dt, ((cw - dt.width) // 2, 8))
        # 小图标
        if ic == "sun":
            cd.ellipse([22, 36, 46, 60], fill=rgba("#FFD97E"))
            cd.ellipse([27, 41, 41, 55], fill=rgba("#FFE7A0"))
        else:
            cd.rectangle([18, 46, 52, 56], fill=rgba("#FFFFFF"))
            cd.rectangle([24, 38, 40, 50], fill=rgba("#FFFFFF"))
            cd.rectangle([34, 42, 46, 52], fill=rgba("#FFFFFF"))
            cd.rectangle([18, 54, 52, 58], fill=rgba("#D4E0EE"))
        tt = px_text(temp, 34, INK)
        chip.alpha_composite(tt, (cw - tt.width - 14, (ch - tt.height) // 2 + 4))
        days_img.alpha_composite(chip, (x, 0))
    save(days_img, "tv_weather_days.png")


# ================================================================== 5. 草莓牛奶广告
def build_ad():
    im = Image.new("RGBA", (W, H), rgba("#FFEDF3"))
    d = ImageDraw.Draw(im)
    cx, cy = 150, 190
    nseg = 20
    R = 560
    for i in range(nseg):
        a0 = 2 * math.pi * i / nseg
        a1 = 2 * math.pi * (i + 1) / nseg
        col = "#FFDCE9" if i % 2 == 0 else "#FFEDF3"
        pts = [(cx, cy), (cx + R * math.cos(a0), cy + R * math.sin(a0)),
               (cx + R * math.cos(a1), cy + R * math.sin(a1))]
        d.polygon(pts, fill=rgba(col))
    # 顶底饰带
    for y0, hh in [(0, 16), (H - 16, 16)]:
        d.rectangle([0, y0, W, y0 + hh - 1], fill=rgba(ROSE_L))
        for x in range(8, W, 32):
            d.rectangle([x, y0 + 5, x + 12, y0 + 10], fill=rgba(PINK_L))
    # 静态闪烁星
    for (sx, sy, ss, c) in [(36, 60, 10, "#FFFFFF"), (470, 44, 8, "#FFE08A"), (30, 300, 8, "#FFE08A"),
                            (480, 320, 10, "#FFFFFF"), (250, 34, 8, "#FFFFFF"), (462, 132, 6, "#FFFFFF")]:
        d.rectangle([sx, sy, sx + ss, sy + ss], fill=rgba(c))
    save(im, "tv_ad_bg.png")

    # 牛奶盒（透明底，170×232）
    m = Image.new("RGBA", (176, 236), (0, 0, 0, 0))
    md = ImageDraw.Draw(m)
    BODY, BODY_D, SHADE = "#FFF7EE", "#F2E0CF", "#E6D0BC"
    # 屋顶
    md.polygon([(38, 98), (138, 98), (114, 62), (62, 62)], fill=rgba(BODY))
    md.polygon([(38, 98), (138, 98), (134, 104), (42, 104)], fill=rgba(SHADE))
    md.rectangle([62, 52, 114, 64], fill=rgba(BODY))
    md.rectangle([62, 52, 114, 56], fill=rgba("#FFFFFF"))
    md.rectangle([114, 62, 138, 98], fill=rgba(SHADE))
    md.rectangle([62, 62, 114, 98], fill=rgba("#FFFDF8"))
    # 吸管
    md.rectangle([132, 26, 142, 56], fill=rgba(ROSE_L))
    md.rectangle([132, 26, 135, 56], fill=rgba(PINK_L))
    md.rectangle([112, 56, 142, 64], fill=rgba(ROSE_L))
    md.rectangle([120, 22, 142, 30], fill=rgba(ROSE_L))
    # 盒身
    md.rectangle([38, 104, 138, 230], fill=rgba(BODY))
    md.rectangle([38, 104, 44, 230], fill=rgba("#FFFFFF"))
    md.rectangle([132, 104, 138, 230], fill=rgba(SHADE))
    md.rectangle([38, 224, 138, 230], fill=rgba(SHADE))
    # 正面粉标
    md.rectangle([48, 112, 128, 220], fill=rgba("#F9AEC9"))
    md.rectangle([48, 112, 128, 118], fill=rgba("#FBD0DF"))
    md.rectangle([48, 214, 128, 220], fill=rgba("#F18FB4"))
    # 草莓
    md.polygon([(88, 122), (70, 132), (68, 148), (76, 164), (88, 172), (100, 164), (108, 148), (106, 132)], fill=rgba("#E0476F"))
    md.rectangle([78, 130, 84, 134], fill=rgba("#FFD3DD"))
    md.rectangle([92, 140, 99, 144], fill=rgba("#FFD3DD"))
    md.rectangle([80, 150, 86, 154], fill=rgba("#FFD3DD"))
    md.polygon([(88, 114), (76, 122), (84, 126), (88, 122), (92, 126), (100, 122)], fill=rgba("#7BBE8E"))
    md.rectangle([86, 110, 90, 118], fill=rgba("#5FA676"))
    # 小脸
    md.rectangle([63, 176, 73, 188], fill=rgba(INK))
    md.rectangle([65, 178, 68, 182], fill=rgba("#FFFFFF"))
    md.rectangle([103, 176, 113, 188], fill=rgba(INK))
    md.rectangle([105, 178, 108, 182], fill=rgba("#FFFFFF"))
    md.rectangle([56, 190, 64, 195], fill=rgba("#E0476F"))
    md.rectangle([112, 190, 120, 195], fill=rgba("#E0476F"))
    md.rectangle([83, 194, 93, 198], fill=rgba("#B93B5E"))
    md.rectangle([86, 196, 90, 201], fill=rgba("#B93B5E"))
    save(m, "tv_milk.png")

    save(px_text("草莓牛奶", 66, INK, shadow="#FFFFFF", shadow_off=5), "tv_ad_title.png")
    save(plate("新 装 上 市", 30, CREAM, ROSE, 18, 8, border=INK, bw=4, shadow=INK, soff=(4, 4)), "tv_ad_sub.png")

    # 价格爆炸贴
    pr = Image.new("RGBA", (172, 172), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pr)
    cx = cy = 86
    pts = []
    for i in range(24):
        a = 2 * math.pi * i / 24
        r = 78 if i % 2 == 0 else 62
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pd.polygon(pts, fill=rgba(INK))
    pts2 = []
    for i in range(24):
        a = 2 * math.pi * i / 24
        r = 72 if i % 2 == 0 else 57
        pts2.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    pd.polygon(pts2, fill=rgba("#FFE08A"))
    t1 = px_text("限时特价", 17, ROSE_D)
    pr.alpha_composite(t1, (cx - t1.width // 2, 42))
    t2 = px_text("￥3.5", 40, INK)
    pr.alpha_composite(t2, (cx - t2.width // 2, 68))
    save(pr, "tv_ad_price.png")


# ================================================================== 6. 动画剧场 · 放学后的我们
def build_cat():
    im = Image.new("RGB", (W, H), hexc("#E7D6F4"))
    px = im.load()
    top, bot = hexc("#E2D0F4"), hexc("#F9E5EF")
    for y in range(H):
        c = tuple(int(round(top[i] + (bot[i] - top[i]) * y / (H - 1))) for i in range(3))
        for x in range(W):
            px[x, y] = c
    im = im.convert("RGBA")
    d = ImageDraw.Draw(im)
    # 月亮 / 太阳
    d.ellipse([408 - 46, 92 - 46, 408 + 46, 92 + 46], fill=rgba("#FBE7C8"))
    d.ellipse([408 - 34, 92 - 34, 408 + 34, 92 + 34], fill=rgba("#FDF1DA"))
    # 远云
    for (x, y, w, h) in [(30, 74, 110, 10), (180, 46, 70, 8), (300, 120, 90, 8)]:
        d.rectangle([x, y, x + w, y + h], fill=rgba("#F3E6F8"))
    # 地面
    d.rectangle([0, 288, W, H], fill=rgba(PAPER))
    d.rectangle([0, 288, W, 292], fill=rgba("#F2A9C4"))
    for gy in range(310, H, 22):
        d.rectangle([0, gy, W, gy + 1], fill=rgba(PAPER_GRID))
    for gx in range(8, W, 40):
        d.rectangle([gx, 292, gx + 1, H], fill=rgba(PAPER_GRID))
    # 左边栅栏
    for fxp in range(14, 150, 34):
        d.rectangle([fxp, 244, fxp + 12, 288], fill=rgba("#F3B9CE"))
        d.rectangle([fxp, 244, fxp + 12, 250], fill=rgba("#FBD9E5"))
    d.rectangle([6, 256, 162, 266], fill=rgba("#E7A1BC"))
    # 右边小屋
    d.rectangle([378, 204, 492, 288], fill=rgba("#F7D9E4"))
    d.polygon([(360, 208), (435, 152), (510, 208)], fill=rgba(ROSE))
    d.rectangle([462, 150, 478, 190], fill=rgba(SCARF))
    d.rectangle([462, 150, 478, 156], fill=rgba("#B96B84"))
    d.rectangle([396, 222, 440, 266], fill=rgba("#FFE08A"), outline=rgba(INK), width=3)
    d.rectangle([417, 222, 420, 266], fill=rgba(INK))
    d.rectangle([396, 243, 440, 246], fill=rgba(INK))
    d.rectangle([458, 228, 484, 288], fill=rgba("#9E4E68"))
    d.rectangle([466, 246, 476, 252], fill=rgba("#F5CF6E"))
    save(im, "tv_cat_bg.png")

    # 白猫两帧（朝右走）
    def cat(frame):
        c = Image.new("RGBA", (150, 112), (0, 0, 0, 0))
        cd = ImageDraw.Draw(c)
        W1, SH = "#FFF8F0", "#EDE0D2"
        bob = 0 if frame == 0 else 2
        # 尾巴
        if frame == 0:
            cd.rectangle([24, 42, 44, 56], fill=rgba(W1))
            cd.rectangle([12, 26, 28, 42], fill=rgba(W1))
            cd.rectangle([12, 26, 28, 32], fill=rgba(SH))
        else:
            cd.rectangle([22, 62, 44, 76], fill=rgba(W1))
            cd.rectangle([8, 76, 24, 92], fill=rgba(W1))
            cd.rectangle([8, 86, 24, 92], fill=rgba(SH))
        # 身体
        cd.rectangle([44, 48 + bob, 104, 90 + bob], fill=rgba(W1))
        cd.rectangle([44, 80 + bob, 104, 90 + bob], fill=rgba(SH))
        # 腿（两帧前后交错）
        legs = [(50, 90), (62, 90), (86, 90), (96, 90)] if frame == 0 else [(56, 90), (64, 90), (82, 90), (92, 90)]
        for (lx, ly) in legs:
            cd.rectangle([lx, ly + bob, lx + 9, ly + 14], fill=rgba(W1))
            cd.rectangle([lx, ly + 11 + bob, lx + 9, ly + 14 + bob], fill=rgba(SH))
        # 头
        cd.rectangle([82, 26, 138, 74], fill=rgba(W1))
        cd.rectangle([86, 22, 134, 30], fill=rgba(W1))
        # 耳朵
        cd.polygon([(88, 26), (88, 8), (104, 24)], fill=rgba(W1))
        cd.polygon([(116, 24), (132, 8), (132, 26)], fill=rgba(W1))
        cd.polygon([(92, 24), (92, 15), (100, 24)], fill=rgba("#F6A9C0"))
        cd.polygon([(120, 24), (128, 15), (128, 24)], fill=rgba("#F6A9C0"))
        # 脸
        cd.rectangle([98, 42, 105, 53], fill=rgba(INK))
        cd.rectangle([121, 42, 128, 53], fill=rgba(INK))
        cd.rectangle([100, 43, 103, 46], fill=rgba("#FFFFFF"))
        cd.rectangle([123, 43, 126, 46], fill=rgba("#FFFFFF"))
        cd.rectangle([111, 56, 117, 60], fill=rgba("#F06E97"))
        cd.rectangle([92, 56, 99, 61], fill=rgba("#F9C9D6"))
        cd.rectangle([128, 56, 135, 61], fill=rgba("#F9C9D6"))
        # 胡须
        cd.rectangle([136, 56, 148, 58], fill=rgba(INK))
        cd.rectangle([136, 64, 148, 66], fill=rgba(INK))
        # 项圈 + 铃铛
        cd.rectangle([82, 68, 90, 90], fill=rgba(ROSE_L))
        cd.rectangle([82, 78, 92, 88], fill=rgba("#FFE08A"))
        cd.rectangle([85, 81, 88, 84], fill=rgba(INK))
        return c

    save(cat(0), "tv_cat_1.png")
    save(cat(1), "tv_cat_2.png")

    save(px_text("《放学后的我们》", 38, INK, shadow="#FFFFFF", shadow_off=4), "tv_cat_title.png")
    save(px_text("每周五 17:30 · 第 3 话「值日生」", 20, "#5A3F66"), "tv_cat_sub.png")


# ================================================================== 7. 信号测试彩条
def build_bars():
    im = Image.new("RGBA", (W, H), rgba(INK))
    d = ImageDraw.Draw(im)
    cols = ["#FAF1E2", "#FFE08A", "#BFE3D0", "#A7D2EA", "#F7C8DA", "#C2427E", "#9E4E68"]
    bw = W / 7.0
    for i, c in enumerate(cols):
        d.rectangle([int(i * bw), 0, int((i + 1) * bw) - 1, 232], fill=rgba(c))
    # 第二带：反色块
    cols2 = ["#9E4E68", "#26232D", "#F7C8DA", "#FFFFFF", "#82AAD6", "#BFE3D0", "#FAF1E2"]
    for i, c in enumerate(cols2):
        d.rectangle([int(i * bw), 232, int((i + 1) * bw) - 1, 262], fill=rgba(c))
    # 第三带：灰阶
    gray = ["#2E2A38", "#524C60", "#7A7488", "#A39DAF", "#C9C4D2", "#E8E4EC", "#FAF8F4"]
    for i, c in enumerate(gray):
        d.rectangle([int(i * bw), 262, int((i + 1) * bw) - 1, 278], fill=rgba(c))
    t = px_text("信号测试 · 请稍候", 36, PAPER)
    im.alpha_composite(t, (256 - t.width // 2, 292))
    t2 = px_text("MUTE BROADCASTING NETWORK · CH 00", 16, ROSE_L)
    im.alpha_composite(t2, (256 - t2.width // 2, 338))
    t3 = px_text("（拍一拍电视机 也许就好了）", 17, "#BFB2C8")
    im.alpha_composite(t3, (256 - t3.width // 2, 358))
    save(im, "tv_bars_bg.png")


# ================================================================== 8. 频道角标
def build_bugs():
    bugs = [
        ("tv_bug_news.png", "未刊新闻 · CH 01"),
        ("tv_bug_weather.png", "天气预报 · CH 02"),
        ("tv_bug_ad.png", "广告时间 · CH 03"),
        ("tv_bug_anime.png", "动画剧场 · CH 04"),
        ("tv_bug_bars.png", "信号测试 · CH 00"),
        ("tv_bug_title.png", "未刊电视 · CH 05"),
    ]
    for name, text in bugs:
        t = px_text(text, 19, CREAM)
        w = t.width + 46
        h = 34
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, w - 1, h - 1], fill=(38, 35, 45, 230))
        d.rectangle([10, (h - 10) // 2, 19, (h - 10) // 2 + 9], fill=rgba(ROSE_L))
        im.alpha_composite(t, (28, (h - t.height) // 2))
        save(im, name)

    # ON AIR（玫红）
    t = px_text("ON AIR", 19, CREAM)
    im = Image.new("RGBA", (t.width + 48, 34), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, im.width - 1, 33], fill=rgba(ROSE))
    d.rectangle([10, 11, 19, 20], fill=rgba("#FFE08A"))
    im.alpha_composite(t, (28, (34 - t.height) // 2))
    save(im, "tv_onair.png")

    # 时钟
    t = px_text("19:30", 19, CREAM)
    im = Image.new("RGBA", (t.width + 24, 34), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, im.width - 1, 33], fill=(38, 35, 45, 230))
    im.alpha_composite(t, (12, (34 - t.height) // 2))
    save(im, "tv_clock.png")


if __name__ == "__main__":
    print("tv assets →", OUT)
    build_crt()
    build_ident()
    build_news()
    build_weather()
    build_ad()
    build_cat()
    build_bars()
    build_bugs()
    print("done.")