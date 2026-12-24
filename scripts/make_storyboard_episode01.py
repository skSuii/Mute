# -*- coding: utf-8 -*-
"""生成《下课铃没响》第 1 集 分镜预览.png：20 个镜头各取 1 张成片帧，5 列 × 4 行联系表。"""
import os, sys
sys.path.insert(0, r'C:\Users\14853\Documents\Mute\scripts\_pylib')
from PIL import Image, ImageDraw, ImageFont

W_DIR = r'C:\Users\14853\AppData\Local\Doubao\User Data\Default\.doubao\agent_mode\workspace\.sessions\38461161131794434\agents\m_0cwrOvILeUF'
FINAL_DIR = os.path.join(W_DIR, 'renders_v4', 'final')
OUT = r'C:\Users\14853\Documents\Mute\下课铃没响\分镜预览.png'

SHOTS = [
    ('S01', '雨夜自习·老师巡逻', 30),
    ('S02', '思艺打瞌睡', 190),
    ('S03', '老师发现', 280),
    ('S04', '粉笔命中', 338),
    ('S05', '惊起离座', 448),
    ('S06a', '过道跟拍·同学侧目', 580),
    ('S06b', '走上讲台', 660),
    ('S07', '老师指斥', 712),
    ('S08a', '世界褪色·定格', 790),
    ('S08b', '悄悄探看讲桌', 830),
    ('S09', '向定格的手指挥手', 872),
    ('S10', '时钟跳字', 935),
    ('S11', '举手想解释', 1013),
    ('S12', '训话特写', 1100),
    ('S13', '训话全景·踱步', 1200),
    ('S14', '被叫下台', 1335),
    ('S15', '回座·桌上多了一只方块表', 1404),
    ('S16', '拿起表·纳闷', 1444),
    ('S17', '按一下·世界黑白', 1478),
    ('S18', '再按一下·颜色回来', 1514),
    ('S19', '收尾·看着表', 1532),
    ('S20', '制作：思艺', 1556),
]

F_BOLD = r'C:\Windows\Fonts\msyhbd.ttc'
F_REG = r'C:\Windows\Fonts\msyh.ttc'
COLS, ROWS = 5, 5
CELL_W, CELL_H = 420, 236
CAP_H = 58
GAP = 16
MARGIN = 32
HEADER = 104
FOOTER = 50
BG = (18, 20, 26)
CAP_BG = (28, 31, 39)


def main():
    width = MARGIN * 2 + COLS * CELL_W + (COLS - 1) * GAP
    height = HEADER + ROWS * (CELL_H + CAP_H) + (ROWS - 1) * GAP + FOOTER + MARGIN
    sheet = Image.new('RGB', (width, height), BG)
    d = ImageDraw.Draw(sheet)
    fb_title = ImageFont.truetype(F_BOLD, 40)
    fb_sub = ImageFont.truetype(F_REG, 23)
    fb_cap = ImageFont.truetype(F_BOLD, 21)
    fb_small = ImageFont.truetype(F_REG, 17)
    title = '《下课铃没响》第 1 集 · 分镜预览'
    d.text((MARGIN, 24), title, font=fb_title, fill=(246, 242, 232))
    tw = d.textlength(title, font=fb_title)
    d.text((MARGIN + tw + 26, 38), '22 镜 · 1600×900 · 24 fps · 65.0 s', font=fb_sub, fill=(168, 172, 184))
    d.line([(MARGIN, HEADER - 16), (width - MARGIN, HEADER - 16)], fill=(70, 74, 86), width=2)
    for i, (sid, name, f) in enumerate(SHOTS):
        r, c = divmod(i, COLS)
        x0 = MARGIN + c * (CELL_W + GAP)
        y0 = HEADER + r * (CELL_H + CAP_H + GAP)
        p = os.path.join(FINAL_DIR, 'f%04d.png' % f)
        if not os.path.exists(p):
            print('missing', p); sys.exit(1)
        im = Image.open(p).convert('RGB').resize((CELL_W, CELL_H), Image.LANCZOS)
        sheet.paste(im, (x0, y0))
        d.rectangle([x0, y0 + CELL_H, x0 + CELL_W - 1, y0 + CELL_H + CAP_H - 1], fill=CAP_BG)
        d.text((x0 + 10, y0 + CELL_H + 7), '%s · %s' % (sid, name), font=fb_cap, fill=(244, 240, 230))
        t = (f - 1) / 24.0
        d.text((x0 + 10, y0 + CELL_H + 34), 'F%04d  ·  %d:%04.1f' % (f, int(t // 60), t % 60), font=fb_small, fill=(150, 156, 170))
    d.text((MARGIN, height - FOOTER - 2), '制作：思艺   |   正片无片名卡、无字幕；片尾黑屏仅一行「制作：思艺」；片名仅作作品名，不进正片', font=fb_small, fill=(118, 124, 138))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sheet.save(OUT)
    print('saved', OUT, sheet.size, os.path.getsize(OUT))


if __name__ == '__main__':
    main()