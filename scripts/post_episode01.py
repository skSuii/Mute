# -*- coding: utf-8 -*-
"""《下课铃没响》第 1 集 后期：黑白定格区间(两段: 讲台定格 + 按表) / 回彩闪光 / 粉笔拖尾 / 片尾黑屏「制作：思艺」
全片无片名卡、无地点字幕、无 Zzz 浮字、无训话字幕。
输入：renders_v4/color/f%04d.png（1600x900 RGB）、renders_v4/masks/f%04d.png（RGBA，712-928 与 1454-1508）、renders_v4/zd、renders_v4/chalk_proj.json
输出：renders_v4/final/f%04d.png
用法：python post_episode01.py [--start 1 --end 1560 --workers 8 --out DIR --color DIR --masks DIR]
"""
import os, sys, json, math, argparse, time
sys.path.insert(0, r'C:\Users\14853\Documents\Mute\scripts\_pylib')
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from concurrent.futures import ProcessPoolExecutor

W, H = 1600, 900
F_W, F_H = W, H
FPS = 24.0
F_TOTAL = 1560
FADE_BW_0, FADE_BW_1 = 716, 738          # 去色过程（第一段：讲台定格）
F_RESTORE = 925                           # 回彩（第一段）
# 第二段黑白：f1457 按下表钮 -> 1458 起去色 -> 1466 全黑白 -> 1502 再按 -> 1506 白闪回彩
FADE2_0, FADE2_1, RESTORE2 = 1458, 1466, 1506
BW_SEGS = ((FADE_BW_0, FADE_BW_1, F_RESTORE), (FADE2_0, FADE2_1, RESTORE2))
CHALK_F0, CHALK_F1 = 322, 342             # 拖尾区间
SRC_MASK_0, SRC_MASK_1 = 712, 928         # 遮罩可用范围

FONTS = {
    'bold': r'C:\Windows\Fonts\msyhbd.ttc',
    'reg': r'C:\Windows\Fonts\msyh.ttc',
    'light': r'C:\Windows\Fonts\msyhl.ttc',
    'kai': r'C:\Windows\Fonts\simkai.ttf',
    'hei': r'C:\Windows\Fonts\simhei.ttf',
}
_font_cache = {}


def font(key, size):
    k = (key, size)
    if k not in _font_cache:
        _font_cache[k] = ImageFont.truetype(FONTS[key], size)
    return _font_cache[k]


def smooth(x, a, b):
    if b == a:
        return 0.0 if x < a else 1.0
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def clamp01(x):
    return np.clip(x, 0.0, 1.0)


# --------------------------------------------------------------------------
# 预计算：暗角、标题渐变等（每个进程各自一份）
# --------------------------------------------------------------------------
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
_rr = np.sqrt(((_xx - W * 0.5) / (W * 0.5)) ** 2 + ((_yy - H * 0.5) / (H * 0.5)) ** 2) / math.sqrt(2.0)
VIG_BW = (1.0 - 0.36 * clamp01((_rr - 0.30) / 0.70) ** 1.6).astype(np.float32)   # 黑白段暗角
VIG_C = (1.0 - 0.16 * clamp01((_rr - 0.45) / 0.55) ** 1.6).astype(np.float32)     # 彩色段轻微暗角
# 片头中心柔光暗底
TITLE_SCRIM = clamp01(1.0 - np.sqrt(((_xx - W * 0.5) / (W * 0.62)) ** 2 + ((_yy - H * 0.46) / (H * 0.55)) ** 2))
TITLE_SCRIM = (TITLE_SCRIM ** 1.3 * 0.52).astype(np.float32)
# 底部渐变（字幕底）
BOTTOM_SCRIM = (clamp01((_yy - H * 0.72) / (H * 0.28)) ** 1.5 * 0.46).astype(np.float32)
# 片尾暗底
END_SCRIM = (0.34 + 0.34 * clamp01(1.0 - _rr * 0.9)).astype(np.float32)
# 左下角地点条渐变
LOC_SCRIM = (clamp01(1.0 - _xx / (W * 0.42)) ** 1.4 * clamp01((_yy - H * 0.70) / (H * 0.30)) ** 0.8 * 0.42).astype(np.float32)


def scrim_layer(alpha_arr):
    """float 0..1 单通道 -> RGBA 黑底 scrim 叠加图"""
    a8 = (clamp01(alpha_arr) * 255.0 + 0.5).astype(np.uint8)
    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[..., 3] = a8
    return Image.fromarray(rgba, 'RGBA')


# --------------------------------------------------------------------------
# 文字工具
# --------------------------------------------------------------------------
def draw_spaced(draw, cx, baseline, text, fnt, fill, spacing=0.0, center=True, shadow=True, stroke=0, stroke_fill=None):
    widths = [fnt.getlength(ch) for ch in text]
    total = sum(widths) + spacing * max(len(text) - 1, 0)
    x = cx - total * 0.5 if center else cx
    r, g, b, a = fill
    if shadow:
        sa = int(a * 0.62)
        xx = x
        for ch, w in zip(text, widths):
            draw.text((xx + 1.5, baseline + 3.0), ch, font=fnt, fill=(8, 8, 10, sa), anchor='ls')
            xx += w + spacing
    xx = x
    for ch, w in zip(text, widths):
        if stroke and stroke_fill is not None:
            draw.text((xx, baseline), ch, font=fnt, fill=fill, anchor='ls', stroke_width=stroke, stroke_fill=stroke_fill)
        else:
            draw.text((xx, baseline), ch, font=fnt, fill=fill, anchor='ls')
        xx += w + spacing
    return total


def text_overlay(text_items, glow=None):
    """text_items: list of dict(cx, y, text, font, size, fill(rgb), alpha, spacing, center, shadow)
    glow: list of same items drawn into blurred glow layer"""
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if glow:
        gl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(gl)
        for it in glow:
            a = int(255 * it.get('glow_a', 0.0))
            if a > 0:
                draw_spaced(gd, it['cx'], it['y'], it['text'], font(it['font'], it['size']),
                            (255, 250, 235, a), spacing=it.get('spacing', 0), center=True, shadow=False)
        gl = gl.filter(ImageFilter.GaussianBlur(16))
        ov = Image.alpha_composite(ov, gl)
    d = ImageDraw.Draw(ov)
    for it in text_items:
        a = it.get('alpha', 0.0)
        if a <= 0.002:
            continue
        r, g, b = it.get('fill', (246, 242, 230))
        stroke = it.get('stroke', 0)
        stroke_fill = None
        if stroke:
            stroke_fill = (18, 14, 12, int(255 * min(a, 1.0) * it.get('stroke_a', 0.88)))
        draw_spaced(d, it['cx'], it['y'], it['text'], font(it['font'], it['size']),
                    (r, g, b, int(255 * min(a, 1.0))), spacing=it.get('spacing', 0),
                    center=it.get('center', True), shadow=it.get('shadow', True),
                    stroke=stroke, stroke_fill=stroke_fill)
    return ov


def line_overlay(x0, x1, y, alpha, color=(235, 228, 210), width=2):
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if alpha <= 0.002:
        return ov
    d = ImageDraw.Draw(ov)
    d.line([(x0, y), (x1, y)], fill=color + (int(255 * min(alpha, 1.0)),), width=width)
    return ov


# --------------------------------------------------------------------------
# 黑白 & 去色过渡
# --------------------------------------------------------------------------
def bw_grade(arr, seed):
    """arr float32 0..1 RGB -> 黑白调色（微冷调、对比、暗角、颗粒）"""
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    # 对比 S 曲线（保持高光不过曝、暗部稍沉）
    lum = np.clip((lum - 0.42) * 1.16 + 0.44, 0.0, 1.0)
    lum = lum * lum * (3 - 2 * lum) * 0.35 + lum * 0.65
    lum = lum * VIG_BW
    rs = np.random.default_rng(seed)
    grain = rs.normal(0.0, 0.011, size=(F_H, F_W)).astype(np.float32)
    lum = np.clip(lum + grain * (0.55 + 0.45 * (1.0 - np.abs(lum - 0.5) * 2.0)), 0.0, 1.0)
    out = np.empty_like(arr)
    out[..., 0] = lum * 0.972
    out[..., 1] = lum * 0.990
    out[..., 2] = lum * 1.022
    return np.clip(out, 0.0, 1.0)


def load_keep_alpha(masks_dir, zd_root, f):
    """思艺可见区域 = 思艺遮罩 alpha × 深度更靠前（未被老师等前景遮挡）。
    深度图 zd_siyi / zd_other 为 16 位灰度（值已除以 clip_end 缩放）；不存在时退回纯遮罩。"""
    p = os.path.join(masks_dir, 'f%04d.png' % f)
    if not os.path.exists(p):
        return None
    im = Image.open(p)
    if im.mode != 'RGBA':
        return None
    a = np.asarray(im.getchannel('A'), dtype=np.float32) / 255.0
    if a.max() < 0.05 or a.sum() < 500:
        return None
    sp = os.path.join(zd_root, 'zd_siyi', 'f%04d.png' % f) if zd_root else None
    op = os.path.join(zd_root, 'zd_other', 'f%04d.png' % f) if zd_root else None
    if sp and op and os.path.exists(sp) and os.path.exists(op):
        ds = np.asarray(Image.open(sp)).astype(np.float32)
        do = np.asarray(Image.open(op)).astype(np.float32)
        if ds.shape == a.shape and do.shape == a.shape:
            # 思艺比“其他物体”更靠近相机 → 她可见；回退一点点容差应对锯齿
            front = (ds + 4.0 < do) & (ds < 65000.0)
            keep = a * front.astype(np.float32)
            if keep.sum() > 0.12 * a.sum():
                return keep
    return a


def dilate_alpha(a, blur=11, grow=17):
    a8 = (clamp01(a) * 255.0).astype(np.uint8)
    im = Image.fromarray(a8, 'L')
    if grow and grow > 1:
        im = im.filter(ImageFilter.MaxFilter(grow))
    if blur and blur > 0:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    return np.asarray(im, dtype=np.float32) / 255.0


def bw_full_frame(arr, f, masks_dir, occl_dir):
    """全黑白帧：思艺（+手里的表）保留彩色，其余去色"""
    bw = bw_grade(arr, seed=1000 + f)
    keep = load_keep_alpha(masks_dir, occl_dir, f)
    if keep is not None and keep.sum() > 300:
        ad = dilate_alpha(keep, blur=2.5, grow=5)
        gfac = (1.0 - ad)[..., None]
        return np.clip(arr * (1.0 - gfac) + bw * gfac, 0.0, 1.0)
    return bw


def apply_bw_transition(arr, f, masks_dir, occl_dir, f0=None, f1=None):
    """以思艺为中心向内去色；返回处理后数组（f0/f1 缺省为第一段 716-738）"""
    if f0 is None:
        f0, f1 = FADE_BW_0, FADE_BW_1
    bw = bw_grade(arr, seed=1000 + f)
    p = clamp01((f - f0 + 0.5) / float(f1 - f0))  # f0 帧已开始一点点
    p = float(p)
    pe = p ** 0.85
    keep = load_keep_alpha(masks_dir, occl_dir, f)
    if keep is not None and keep.sum() > 300:
        ys, xs = np.nonzero(keep > 0.15)
        cx, cy = float(xs.mean()), float(ys.mean())
        rx = max(float(np.abs(xs - cx).max()) + 26.0, 70.0)
        ry = max(float(np.abs(ys - cy).max()) + 26.0, 70.0)
        d = np.sqrt(((_xx - cx) / rx) ** 2 + ((_yy - cy) / ry) ** 2).astype(np.float32)
        ad = dilate_alpha(keep, blur=2.5, grow=5)
        thr = 1.92 - 1.02 * pe          # 波前阈值：从 1.92 收到 0.90
        w = 0.16
        gfac = clamp01((d - (thr - w)) / (2 * w))
        gfac = gfac * gfac * (3 - 2 * gfac)
        # 后半段兜底：思艺轮廓以外全部锁定为灰
        fillf = smooth(p, 0.45, 1.0)
        gfac = np.maximum(gfac, (1.0 - ad) * fillf)
        gfac = gfac * (1.0 - ad)
        gfac = clamp01(gfac)
    else:
        # 画面中没有思艺（理论上只发生在 F913 之后，过渡早已完成）——全体按进度去色
        gfac = np.full((F_H, F_W), pe, dtype=np.float32)
    out = arr * (1.0 - gfac[..., None]) + bw * gfac[..., None]
    return out


# --------------------------------------------------------------------------
# 粉笔拖尾
# --------------------------------------------------------------------------
def chalk_trail_overlay(f, proj):
    if f < CHALK_F0 or f > CHALK_F1:
        return None
    pts = []
    for k in range(0, 7):
        ff = f - k
        key = str(ff)
        if key not in proj:
            continue
        nx, ny, hidden = proj[key]
        if hidden or nx < -0.02 or nx > 1.02 or ny < -0.02 or ny > 1.02:
            continue
        pts.append((nx * W, (1.0 - ny) * H))
    if len(pts) < 2:
        return None
    glow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow)
    n = len(pts)
    for i in range(n - 1, 0, -1):
        p0, p1 = pts[i], pts[i - 1]
        k = i  # 距当前帧的帧数
        a = (1.0 - k / float(n)) ** 1.6
        wdt = int(round(7 + 15 * a))
        dg.line([p0, p1], fill=(255, 252, 240, int(150 * a + 30)), width=wdt)
    glow2 = glow.filter(ImageFilter.GaussianBlur(6))
    core = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    dc = ImageDraw.Draw(core)
    for i in range(n - 1, 0, -1):
        p0, p1 = pts[i], pts[i - 1]
        k = i
        a = (1.0 - k / float(n)) ** 1.4
        wdt = max(1, int(round(2 + 6 * a)))
        dc.line([p0, p1], fill=(255, 255, 248, int(235 * a)), width=wdt)
    # 当前粉笔位置亮点
    x, y = pts[0]
    r = 6
    dc.ellipse([x - r - 3, y - r - 3, x + r + 3, y + r + 3], fill=(255, 255, 245, 110))
    dc.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 252, 240))
    ov = Image.alpha_composite(glow2, core)
    # 尾端整体随帧淡出（F338 命中后渐隐）
    if f > 338:
        fade = 1.0 - (f - 338) / float(CHALK_F1 - 338 + 1)
        if fade < 0.999:
            r_, g_, b_, a_ = ov.split()
            a_ = a_.point(lambda v: int(v * max(fade, 0.0)))
            ov = Image.merge('RGBA', (r_, g_, b_, a_))
    return ov


# --------------------------------------------------------------------------
# Zzz 飘字（S2 趴睡，位置可调）
# --------------------------------------------------------------------------
ZZZ_BASE = (1000, 250)     # (x, y) 第一枚 Z 的大致位置（1600x900 坐标）
ZZZ_PERIOD = 3.0           # 秒


def zzz_overlay(f):
    if f < 121 or f > 216:
        return None
    a_in = smooth(f, 121, 134)
    a_out = 1.0 - smooth(f, 202, 216)
    a_all = a_in * a_out
    if a_all <= 0.002:
        return None
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    t = (f - 1) / FPS
    for i in range(3):
        ph = (t / ZZZ_PERIOD + i * 0.36) % 1.0
        size = int(40 + 52 * ph)
        alpha = math.sin(ph * math.pi) ** 0.9
        alpha *= a_all
        if alpha <= 0.01:
            continue
        x = ZZZ_BASE[0] + 44 * i + 84 * ph + 10 * math.sin(ph * math.pi * 2 + i)
        y = ZZZ_BASE[1] - 12 * i - 138 * ph
        fnt = font('bold', size)
        d.text((x + 2, y + 3), 'Z', font=fnt, fill=(10, 15, 25, int(110 * alpha)), anchor='ls')
        d.text((x, y), 'Z', font=fnt, fill=(235, 244, 255, int(235 * alpha)), anchor='ls')
    return ov.filter(ImageFilter.GaussianBlur(0.4))


# --------------------------------------------------------------------------
# 叠加层：片头 / 地点 / 字幕 / 片尾
# --------------------------------------------------------------------------
def title_overlay(f):
    # 《你是其中之一》第 1 集：全片不设片名卡（片名只作为作品名，不进正片画面）
    return None


def location_overlay(f):
    # 无地点/时间字幕
    return None


def zzz_disabled_overlay(f):
    # Zzz 浮字已取消（不打字幕、不贴表情符号式贴纸）
    return None


def subtitle_overlay(f):
    # 无训话省略字幕
    return None


def ending_overlay(f):
    """片尾：画面收黑，黑屏只出一行「制作：思艺」（无片名、无口号）。"""
    if f < 1536:
        return None
    a_bg = smooth(f, 1536, 1545)          # 画面渐黑 1536-1545
    a_txt = smooth(f, 1541, 1547)         # 1547 起完整显示，保持到 1560（约 0.54s）
    rgba = np.zeros((H, W, 4), dtype=np.uint8)
    rgba[..., 3] = int(round(255 * clamp01(a_bg)))
    ov = Image.fromarray(rgba, 'RGBA')
    items = [
        dict(cx=W // 2, y=478, text='制作：思艺', font='kai', size=58, fill=(238, 234, 224), alpha=a_txt, spacing=10, shadow=False),
    ]
    if a_txt > 0.002:
        ov = Image.alpha_composite(ov, text_overlay(items))
    return ov


# --------------------------------------------------------------------------
# 单帧处理
# --------------------------------------------------------------------------
def process_frame(args):
    f, color_dir, masks_dir, occl_dir, out_dir, proj = args
    cp = os.path.join(color_dir, 'f%04d.png' % f)
    if not os.path.exists(cp):
        return (f, 'missing', 0.0)
    t0 = time.time()
    try:
        im = Image.open(cp).convert('RGB')
        if im.size != (W, H):
            im = im.resize((W, H), Image.LANCZOS)
        arr = np.asarray(im, dtype=np.float32) / 255.0

        # --- 黑白 / 回彩（两段：讲台定格 716-925；按表 1458-1506） ---
        flash = np.array([1.0, 0.97, 0.90], dtype=np.float32)
        handled = False
        for (s0, s1, sr) in BW_SEGS:
            if s0 <= f < s1:
                arr = apply_bw_transition(arr, f, masks_dir, occl_dir, s0, s1)
                arr = np.clip(arr, 0, 1); handled = True; break
            elif s1 <= f < sr:
                arr = bw_full_frame(arr, f, masks_dir, occl_dir); handled = True; break
            elif f == sr:
                w = 0.40 if sr == F_RESTORE else 0.46
                arr = arr * (1 - w) + flash[None, None, :] * w
                arr = arr * VIG_C[..., None]; handled = True; break
            elif f == sr + 1:
                w = 0.15 if sr == F_RESTORE else 0.20
                arr = arr * (1 - w) + flash[None, None, :] * w
                handled = True; break
        if not handled:
            if f > F_RESTORE:
                arr = arr * VIG_C[..., None]

        # --- 开头淡入（结尾收黑由 ending_overlay 完成） ---
        fin = smooth(f, 1, 11)
        if fin < 0.999:
            arr = arr * fin

        arr = np.clip(arr, 0.0, 1.0)
        base = Image.fromarray((arr * 255.0 + 0.5).astype(np.uint8), 'RGB').convert('RGBA')

        # --- 叠加层（按顺序）：只有粉笔拖尾与新片尾黑屏「制作：思艺」 ---
        layers = []
        layers.append(chalk_trail_overlay(f, proj))
        layers.append(ending_overlay(f))
        for ov in layers:
            if ov is not None:
                base = Image.alpha_composite(base, ov)

        out = base.convert('RGB')
        op = os.path.join(out_dir, 'f%04d.png' % f)
        out.save(op, optimize=False, compress_level=3)
        return (f, 'ok', time.time() - t0)
    except Exception as e:
        import traceback
        traceback.print_exc()
        return (f, 'error:%s' % e, time.time() - t0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--start', type=int, default=1)
    ap.add_argument('--end', type=int, default=F_TOTAL)
    ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--out', default=None)
    ap.add_argument('--color', default=None)
    ap.add_argument('--masks', default=None)
    ap.add_argument('--zd', default=None)
    ap.add_argument('--step', type=int, default=1)
    a = ap.parse_args()
    W_DIR = r'C:\Users\14853\AppData\Local\Doubao\User Data\Default\.doubao\agent_mode\workspace\.sessions\38461161131794434\agents\m_0cwrOvILeUF'
    R_DIR = os.path.join(W_DIR, 'renders_v4')
    color_dir = a.color or os.path.join(R_DIR, 'color')
    masks_dir = a.masks or os.path.join(R_DIR, 'masks')
    occl_dir = a.zd or os.path.join(R_DIR, 'zd')
    out_dir = a.out or os.path.join(R_DIR, 'final')
    os.makedirs(out_dir, exist_ok=True)
    proj_path = os.path.join(R_DIR, 'chalk_proj.json')
    proj = json.load(open(proj_path, 'r', encoding='utf-8')) if os.path.exists(proj_path) else {}
    frames = list(range(a.start, a.end + 1, a.step))
    tasks = [(f, color_dir, masks_dir, occl_dir, out_dir, proj) for f in frames]
    t0 = time.time()
    ok = 0; bad = []
    if a.workers <= 1:
        for t in tasks:
            f, st, dt = process_frame(t)
            if st == 'ok': ok += 1
            else: bad.append((f, st))
    else:
        with ProcessPoolExecutor(max_workers=a.workers) as ex:
            done = 0
            for f, st, dt in ex.map(process_frame, tasks, chunksize=4):
                done += 1
                if st == 'ok':
                    ok += 1
                else:
                    bad.append((f, st))
                if done % 100 == 0 or done == len(tasks):
                    el = time.time() - t0
                    print('[post] %d/%d ok=%d elapsed=%.1fs' % (done, len(tasks), ok, el), flush=True)
    print('[post] DONE %d-%d ok=%d bad=%s in %.1fs' % (a.start, a.end, ok, bad[:10], time.time() - t0), flush=True)


if __name__ == '__main__':
    main()