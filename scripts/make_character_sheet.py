"""Contact sheet of the 16 named characters (角色/<名字>/renders/<名字>.png) -> 角色/renders/characters_sheet.png

Uses Pillow from scripts/_pylib (run with Blender's bundled python).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "_pylib"))
sys.path.insert(0, HERE)
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import classmates_roster as R  # noqa: E402
from paths import ROLES_DIR, CHARACTER_SHEET  # noqa: E402

OUT = CHARACTER_SHEET
os.makedirs(os.path.dirname(OUT), exist_ok=True)


def preview_path(name):
    return os.path.join(ROLES_DIR, name, "renders", name + ".png")

BG = (31, 29, 37)
CARD = (43, 40, 52)
TILE = 300
PAD = 16
COLS, ROWS = 4, 4
TITLE_H = 86
CAP_H = 86
W = PAD + COLS * (TILE + PAD)
H = TITLE_H + ROWS * (TILE + CAP_H + PAD) + PAD

TAGS = {
    "罗杰": "寸头 · 短袖Polo · 运动鞋",
    "陈宇航": "侧分短发 · 领带开衫 · 眼镜",
    "苏晓彤": "波波头 · 粉色星星发夹 · 卫衣",
    "唐可欣": "高马尾 · 蝴蝶结 · 百褶裙",
    "顾言": "寸头 · 黄卫衣 · 条纹运动裤",
    "赵明远": "齐刘海短发 · Polo · 运动鞋",
    "许星然": "双丸子头 · 开衫 + 百褶裙",
    "何雨桐": "波波头 · 发箍 · 眼镜 · 开衫",
    "沈嘉树": "蓬松碎短发 · Polo",
    "陆思远": "中分短发 · 眼镜 · Polo",
    "王梓涵": "高马尾 · 绿卫衣 + 百褶裙",
    "李诗雨": "波波头 · 双发夹 · 粉Polo + 百褶裙",
    "张浩然": "乱短发 · 橘粉卫衣 · 运动裤",
    "吴天宇": "柔顺短发 · 蓝卫衣 · 运动裤",
    "林伊伊": "思艺的同桌 · 双马尾 + 蝴蝶结",
    "沈知夏": "班主任 · 眼镜 · 低发髻 · 长裙",
}
entries = [(n, "男" if g == "m" else "女", TAGS.get(n, "")) for n, g, _s, _c in R.STUDENTS]
entries.append((R.TEACHER_NAME, "女", TAGS.get(R.TEACHER_NAME, "")))

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)
try:
    f_title = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 28)
    f_name = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 25)
    f_tag = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 16)
except Exception:
    f_title = f_name = f_tag = ImageFont.load_default()

d.text((PAD + 6, 22), "高一（3）班 · 角色图鉴　15 位同学 + 班主任沈知夏（v10 主角级配置 · v12 发型重构）", font=f_title, fill=(250, 240, 224))

for i, (name, gender, tag) in enumerate(entries):
    r, c = divmod(i, COLS)
    x = PAD + c * (TILE + PAD)
    y = TITLE_H + r * (TILE + CAP_H + PAD)
    d.rounded_rectangle((x - 4, y - 4, x + TILE + 4, y + TILE + CAP_H + 2), radius=14, fill=CARD)
    p = preview_path(name)
    if os.path.exists(p):
        im = Image.open(p).convert("RGB").resize((TILE, TILE), Image.LANCZOS)
        img.paste(im, (x, y))
    d.text((x + 14, y + TILE + 6), name, font=f_name, fill=(255, 244, 228))
    sub = f"{gender} · {tag}" if tag else gender
    d.text((x + 14, y + TILE + 44), sub, font=f_tag, fill=(196, 184, 205))

img.save(OUT)
print("[sheet] saved", OUT, img.size)