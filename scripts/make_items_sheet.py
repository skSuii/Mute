"""Contact sheet of the item library -> 物品/renders/items_sheet.png

Reads 物品/<name>/renders/<name>.png for the 50 items in build_items.py registry order
(shell -> furniture -> wall decor -> desk props).  Uses Pillow from scripts/_pylib.
v10: titles updated for the voxel-refined redesign (7 textured planes, 挂钟 now full 3-D).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "_pylib"))
sys.path.insert(0, HERE)
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from paths import ITEMS_DIR, ITEMS_SHEET  # noqa: E402

GROUPS = [
    ("建筑外壳", ["地板", "天花板", "前墙", "后墙", "门墙", "窗墙", "窗", "门", "窗外景板"]),
    ("家具与软装", ["双人课桌", "椅子", "讲台", "讲桌", "书架", "阅读长凳", "抱枕", "豆袋沙发",
                    "茶几", "落地灯", "大盆栽", "小盆栽", "地毯", "坐垫", "毛绒熊"]),
    ("墙面装饰", ["一体机", "黑板", "挂钟", "喇叭", "板报", "彩旗", "灯串", "书架招牌",
                  "挂钩", "帆布包", "双肩包", "海报", "门牌", "相框"]),
    ("桌面小物", ["书本", "书堆", "笔记本", "笔", "马克杯", "保温杯", "笔袋", "午睡枕",
                  "草莓牛奶", "铜铃", "点名册", "笔筒"]),
]
entries = [(n, g) for g, names in GROUPS for n in names]

BG = (31, 29, 37)
CARD = (43, 40, 52)
TILE = 280
PAD = 16
COLS = 5
ROWS = (len(entries) + COLS - 1) // COLS
TITLE_H = 96
CAP_H = 58
W = PAD + COLS * (TILE + PAD)
H = TITLE_H + ROWS * (TILE + CAP_H + PAD) + PAD
OUT = ITEMS_SHEET
os.makedirs(os.path.dirname(OUT), exist_ok=True)

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)
try:
    f_title = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 28)
    f_name = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 24)
    f_tag = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 16)
except Exception:
    f_title = f_name = f_tag = ImageFont.load_default()

d.text((PAD + 6, 20), "Mute · 物品图鉴　50 件（v10 体素精修重设计 · 每种物件独立一件）", font=f_title, fill=(250, 240, 224))
d.text((PAD + 6, 62), "物品/<名称>/<名称>.blend + renders/<名称>.png　·　建筑外壳 9 件　·　家具与软装 15 件　·　墙面装饰 14 件　·　桌面小物 12 件　·　7 件贴图 + 挂钟全 3D",
       font=f_tag, fill=(196, 184, 205))

for i, (name, group) in enumerate(entries):
    r, c = divmod(i, COLS)
    x = PAD + c * (TILE + PAD)
    y = TITLE_H + r * (TILE + CAP_H + PAD)
    d.rounded_rectangle((x - 4, y - 4, x + TILE + 4, y + TILE + CAP_H + 2), radius=14, fill=CARD)
    p = os.path.join(ITEMS_DIR, name, "renders", name + ".png")
    if os.path.exists(p):
        im = Image.open(p).convert("RGB").resize((TILE, TILE), Image.LANCZOS)
        img.paste(im, (x, y))
    d.text((x + 14, y + TILE + 4), name, font=f_name, fill=(255, 244, 228))
    d.text((x + 14, y + TILE + 34), group, font=f_tag, fill=(196, 184, 205))

img.save(OUT)
print("[items_sheet] saved", OUT, img.size, "entries", len(entries))