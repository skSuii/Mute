# -*- coding: utf-8 -*-
"""Generate the handwritten note page texture used in the final shot."""
import os, sys, math, random
sys.path.insert(0, r'C:\Users\14853\Documents\Mute\scripts\_pylib')
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np

OUT_DIR = r'C:\Users\14853\Documents\Mute\空区间\assets'
os.makedirs(OUT_DIR, exist_ok=True)
W, H = 1000, 700
rng = np.random.default_rng(42)
random.seed(42)

# warm paper base with subtle fiber noise
base = np.zeros((H, W, 3), dtype=np.float32)
base[..., 0] = 255; base[..., 1] = 248; base[..., 2] = 236
noise = rng.normal(0, 2.2, (H, W, 1))
base = np.clip(base + noise, 0, 255).astype(np.uint8)
img = Image.fromarray(base, 'RGB').convert('RGBA')

d = ImageDraw.Draw(img, 'RGBA')
# soft ruled lines
for y in range(98, H-30, 78):
    d.line([(54, y), (W-44, y-2)], fill=(203, 190, 170, 120), width=2)
# margin line
d.line([(88, 34), (94, H-30)], fill=(210, 134, 142, 110), width=3)
# subtle page-edge shading
shade = Image.new('RGBA', (W, H), (0, 0, 0, 0))
sd = ImageDraw.Draw(shade)
for i in range(38):
    a = int(40 * (1 - i / 38) ** 2)
    sd.line([(i, 0), (i, H)], fill=(90, 66, 44, a))
    sd.line([(W-1-i, 0), (W-1-i, H)], fill=(90, 66, 44, a))
    sd.line([(0, i), (W, i)], fill=(90, 66, 44, int(a*0.6)))
img = Image.alpha_composite(img, shade)

KAI = r'C:\Windows\Fonts\simkai.ttf'
HEI = r'C:\Windows\Fonts\simhei.ttf'
f_small = ImageFont.truetype(KAI, 44)
f_title = ImageFont.truetype(KAI, 92)
f_body = ImageFont.truetype(KAI, 94)

# hand-written ink layer with slight wobble
ink = Image.new('RGBA', (W, H), (0, 0, 0, 0))
dk = ImageDraw.Draw(ink)

def wobble_text(xy, text, font, fill, wobble=1.2):
    """draw each character with tiny vertical offsets so it feels handwritten"""
    x, y = xy
    for ch in text:
        bbox = dk.textbbox((0, 0), ch, font=font)
        cw = bbox[2] - bbox[0]
        dy = random.uniform(-wobble, wobble)
        dk.text((x, y + dy), ch, font=font, fill=fill)
        x += cw + 2

# timestamp
wobble_text((146, 104), "19:43  ——  19:46", f_small, (116, 96, 86, 235), 0.8)
# title
dk.text((132, 170), "空区间", font=f_title, fill=(180, 62, 98, 240))
dk.text((454, 208), "00:03:00", font=f_small, fill=(180, 62, 98, 235))
# underline swash
dk.line([(140, 278), (694, 268)], fill=(180, 62, 98, 170), width=4)
# body
dk.text((126, 342), "灯空着，", font=f_body, fill=(38, 46, 62, 240))
dk.text((126, 492), "不等于路上没人。", font=f_body, fill=(38, 46, 62, 240))
# tiny hand-drawn star / dash at lower right
sx, sy = 918, 592
for ang in range(0, 360, 45):
    r1, r2 = (4, 20) if ang % 90 == 0 else (6, 13)
    a = math.radians(ang)
    dk.line([(sx + math.cos(a)*r1, sy + math.sin(a)*r1), (sx + math.cos(a)*r2, sy + math.sin(a)*r2)],
            fill=(180, 62, 98, 200), width=3)

# soften + tiny ink bleed
ink_soft = ink.filter(ImageFilter.GaussianBlur(0.45))
img = Image.alpha_composite(img, ink_soft)
img = Image.alpha_composite(img, ink)
img.convert('RGB').save(os.path.join(OUT_DIR, 'note_page.png'), quality=95)
print('saved', os.path.join(OUT_DIR, 'note_page.png'))