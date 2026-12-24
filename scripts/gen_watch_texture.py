# -*- coding: utf-8 -*-
"""旧怀表背面刻字贴图：黄铜底 + 刻字「你是其中之一」
输出：你是其中之一/assets/watch_back.png (512x512)
"""
import os, sys, math, random
sys.path.insert(0, r'C:\Users\14853\Documents\Mute\scripts\_pylib')
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = r'C:\Users\14853\Documents\Mute\你是其中之一\assets\watch_back.png'
S = 512
rnd = random.Random(1943)

# --- base brass disc with radial shading
base = Image.new('RGB', (S, S), (0, 0, 0))
px = base.load()
for y in range(S):
    for x in range(S):
        dx = (x - S / 2) / (S / 2)
        dy = (y - S / 2) / (S / 2)
        r = math.sqrt(dx * dx + dy * dy)
        if r > 1.0:
            continue
        ang = math.atan2(dy, dx)
        # brushed radial sheen + soft light from top-left
        sheen = 0.5 + 0.5 * math.sin(ang * 34.0 + r * 9.0)
        light = max(0.0, 1.0 - math.hypot(dx + 0.35, dy + 0.35) / 1.5)
        v = 0.80 + 0.16 * light + 0.035 * sheen - 0.16 * (r ** 3)
        edge = min(1.0, (1.0 - r) / 0.035)
        v *= 0.55 + 0.45 * edge
        R = int(max(0, min(255, 176 * v + rnd.uniform(-3, 3))))
        G = int(max(0, min(255, 137 * v + rnd.uniform(-3, 3))))
        B = int(max(0, min(255, 74 * v + rnd.uniform(-2, 2))))
        px[x, y] = (R, G, B)

im = base
d = ImageDraw.Draw(im, 'RGBA')

# --- concentric engraved rings
def ring(cx, cy, rad, width, col):
    d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=col, width=width)

ring(S / 2, S / 2, 236, 6, (70, 48, 18, 150))
ring(S / 2, S / 2, 243, 2, (255, 228, 160, 120))
ring(S / 2, S / 2, 212, 3, (80, 56, 22, 130))
ring(S / 2, S / 2, 216, 2, (255, 232, 170, 105))

# --- decorative dots left/right of the text
def dot(cx, cy, r, col):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)

for sx in (-1, 1):
    dot(S / 2 + sx * 168, 256, 5, (72, 50, 20, 190))
    dot(S / 2 + sx * 168 + 1, 255, 3, (255, 230, 165, 120))

# --- engraved text "你是其中之一"
FONT = r'C:\Windows\Fonts\simkai.ttf'
txt = '你是其中之一'
fsize = 88
font = ImageFont.truetype(FONT, fsize)
tmp = Image.new('L', (S, S), 0)
td = ImageDraw.Draw(tmp)
bb = td.textbbox((0, 0), txt, font=font)
tw, th = bb[2] - bb[0], bb[3] - bb[1]
tx = (S - tw) / 2 - bb[0]
ty = (S - th) / 2 - bb[1] - 4
# fit width if needed
if tw > 380:
    fsize = int(fsize * 380.0 / tw)
    font = ImageFont.truetype(FONT, fsize)
    tmp = Image.new('L', (S, S), 0)
    td = ImageDraw.Draw(tmp)
    bb = td.textbbox((0, 0), txt, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = (S - tw) / 2 - bb[0]
    ty = (S - th) / 2 - bb[1] - 4
td.text((tx, ty), txt, font=font, fill=255)
# highlight lip (light bottom-right in engraved groove) then dark cut
hi = tmp.filter(ImageFilter.GaussianBlur(1.0))
hi_layer = Image.new('RGBA', (S, S), (255, 233, 175, 0))
hi_layer.putalpha(hi.point(lambda v: int(v * 0.55)))
im = Image.alpha_composite(im.convert('RGBA'), Image.composite(hi_layer, Image.new('RGBA', (S, S), (0, 0, 0, 0)), Image.new('L', (S, S), 0)))
# shift highlight +2,+2
off = Image.new('RGBA', (S, S), (0, 0, 0, 0))
off.paste(hi_layer, (2, 3))
im = Image.alpha_composite(im, off)
dark = tmp.filter(ImageFilter.GaussianBlur(0.6))
dk_layer = Image.new('RGBA', (S, S), (38, 25, 10, 0))
dk_layer.putalpha(dark.point(lambda v: int(v * 0.94)))
im = Image.alpha_composite(im, dk_layer)

# --- subtle patina scratches
sc = Image.new('RGBA', (S, S), (0, 0, 0, 0))
sd = ImageDraw.Draw(sc)
for _ in range(46):
    a0 = rnd.uniform(0, 2 * math.pi)
    rr = rnd.uniform(40, 205)
    cx0, cy0 = S / 2 + math.cos(a0) * rr, S / 2 + math.sin(a0) * rr
    ln = rnd.uniform(8, 34)
    a1 = a0 + rnd.uniform(-0.9, 0.9)
    sd.line((cx0, cy0, cx0 + math.cos(a1) * ln, cy0 + math.sin(a1) * ln),
            fill=(255, 232, 170, rnd.randint(18, 40)) if rnd.random() < 0.5 else (60, 40, 14, rnd.randint(18, 42)), width=1)
im = Image.alpha_composite(im, sc)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
im.convert('RGB').save(OUT)
print('saved', OUT, im.size, os.path.getsize(OUT))