# -*- coding: utf-8 -*-
"""合成 Mute 电视机「频道音效」素材（单声道 44.1kHz 16bit PCM，写进 音频/）

产出（共 16 个 WAV）：
  · 5 个新频道片头音：tv_ident_music / tv_ident_docu / tv_ident_cook / tv_ident_sport / tv_ident_shop
    （原有 title / news / weather / ad / anime / bars 6 个片头音保留不动）
  · 11 个频道「节目音」循环：tv_prog_<频道 id>.wav，时长与 电视节目.gd 的 SEGS 完全一致，
    手动锁台循环播放时音画同长同绕，无缝衔接（事件环绕叠加 + 噪声首尾交叉淡化）

用法：  python scripts/build_tv_channel_sounds.py
"""
import os
import wave
import numpy as np

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "音频")

# 频道段时长（与 场景/启动页/电视节目.gd 的 SEGS 对齐）
DUR = {
    "title": 4.2, "news": 9.0, "weather": 6.5, "ad": 6.5, "anime": 6.5, "music": 8.0,
    "docu": 8.5, "cook": 7.5, "sport": 7.0, "shop": 6.5, "bars": 4.2,
}


# =====================================================================
# 基础工具
# =====================================================================
def write_wav(name, x, peak=0.5):
    x = np.asarray(x, dtype=np.float64)
    m = float(np.max(np.abs(x)))
    if m > 0:
        x = x / m * peak
    x = np.clip(x, -1.0, 1.0)
    d = (x * 32767.0).astype(np.int16)
    path = os.path.join(OUT, name)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(d.tobytes())
    f = d.astype(np.float64) / 32768.0
    rms = float(np.sqrt(np.mean(f ** 2)))
    # 头尾 5ms 是否有突变（循环素材必须≈0 落差）
    seam = abs(float(f[0] - f[-1])) if len(f) > 1 else 0.0
    print("%-22s %5.2fs peak=%.2f rms=%.3f seam=%.4f %6d bytes" % (
        name, len(d) / SR, peak, rms, seam, os.path.getsize(path)))


def band(x, lo=0.0, hi=None, slope=4.0):
    n = len(x)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / SR)
    g = np.ones_like(f)
    if lo > 0.0:
        g *= (f / lo) ** slope / (1.0 + (f / lo) ** slope)
    if hi is not None:
        g *= 1.0 / (1.0 + (f / hi) ** slope)
    return np.fft.irfft(X * g, n)


def loop_noise(n, lo, hi, seed, fade_s=0.35, slope=3.0):
    """周期化的带通噪声：多生成 fade_s 秒尾段与首段交叉淡化，接缝处无缝。"""
    rng = np.random.default_rng(seed)
    f = int(fade_s * SR)
    x = rng.standard_normal(n + f)
    x = band(x, lo, hi, slope)
    x /= max(np.std(x), 1e-9)
    w = np.linspace(0.0, 1.0, f) ** 0.5
    head = x[:f] * w + x[n:n + f] * (1.0 - w)
    y = x[:n].copy()
    y[:f] = head
    return y


def cycles(t, T, k, ph=0.0):
    return np.sin(2.0 * np.pi * k * t / T + ph)


def new_buf(dur):
    return np.zeros(int(round(dur * SR)), dtype=np.float64)


def place(buf, t0, sig, gain=1.0, wrap=True):
    """把 sig 叠到总线上；wrap=True 时超出末尾的尾巴绕回开头（循环无缝）。
    起点本身必须在 [0, 时长) 内，起点越界的事件直接忽略（不参与环绕）。"""
    n = len(buf)
    start = int(round(t0 * SR))
    if wrap:
        start %= n
    if start >= n or start < 0:
        return
    m = min(len(sig), n - start)
    buf[start:start + m] += sig[:m] * gain
    if wrap and m < len(sig):
        rest = sig[m:]
        m2 = min(len(rest), start)
        buf[:m2] += rest[:m2] * gain
        if len(rest) > m2:      # 比整圈还长：再绕一圈（尽量简化，只补到起点）
            left = rest[m2:]
            m3 = min(len(left), n - m2)
            buf[m2:m2 + m3] += left[:m3] * gain


NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(name):
    """'C5' / 'F#4' / 'Bb3' -> 频率。"""
    body = name[:-1]
    octv = int(name[-1])
    base = NOTE[body[0]]
    if len(body) > 1:
        base += 1 if body[1] == "#" else -1
    midi = (octv + 1) * 12 + base
    return 440.0 * 2.0 ** ((midi - 69) / 12.0)


def nt(name, dur, amp, wave_kind, **kw):
    return WAVES[wave_kind](hz(name), dur, amp, **kw)


# =====================================================================
# 乐器（全部纯函数：给定频率 / 时长 / 振幅 -> 浮点数组）
# =====================================================================
def epiano(f, dur, amp=0.2, decay=None):
    n = int(dur * SR)
    t = np.arange(n) / SR
    index = 1.5 * np.exp(-t / 0.16) + 0.22
    car = np.sin(2.0 * np.pi * f * t + index * np.sin(2.0 * np.pi * f * t))
    body = 0.20 * np.sin(2.0 * np.pi * 2.0 * f * t + 0.3) * np.exp(-t / 0.35)
    env = (1.0 - np.exp(-t / 0.004)) * np.exp(-t / (decay if decay else dur * 0.42))
    rel = np.clip((dur - t) / 0.04, 0.0, 1.0)
    return (car + body) * env * rel * amp


def bell(f, dur, amp=0.2, decay=None, ratios=(1.0, 2.76, 5.4, 8.9), weights=(1.0, 0.42, 0.20, 0.09)):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    d = decay if decay else dur * 0.5
    for r, w in zip(ratios, weights):
        if f * r < 15000.0:
            x += w * np.sin(2.0 * np.pi * f * r * t) * np.exp(-t * (2.6 + r * 1.6) / d)
    env = (1.0 - np.exp(-t / 0.002)) * np.clip((dur - t) / 0.02, 0.0, 1.0)
    return x * env * amp


def mallet(f, dur, amp=0.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.sin(2.0 * np.pi * f * t) * np.exp(-t / 0.30)
    x += 0.32 * np.sin(2.0 * np.pi * 4.0 * f * t) * np.exp(-t / 0.035)
    x += 0.10 * np.sin(2.0 * np.pi * 9.2 * f * t) * np.exp(-t / 0.012)
    env = (1.0 - np.exp(-t / 0.0015)) * np.clip((dur - t) / 0.02, 0.0, 1.0)
    return x * env * amp


def woodblock(f, dur, amp=0.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.sin(2.0 * np.pi * f * t) * np.exp(-t / 0.018) + 0.4 * np.sin(2.0 * np.pi * f * 2.4 * t) * np.exp(-t / 0.008)
    return x * (1.0 - np.exp(-t / 0.0008)) * amp


def flute(f, dur, amp=0.2, rng=None, breath=0.05):
    n = int(dur * SR)
    t = np.arange(n) / SR
    vib = 1.0 + 0.0055 * np.sin(2.0 * np.pi * 5.1 * t + 0.4) * np.clip(t / 0.16, 0.0, 1.0)
    ph = 2.0 * np.pi * f * np.cumsum(vib) / SR
    x = np.sin(ph) + 0.26 * np.sin(2.0 * ph + 0.2) + 0.09 * np.sin(3.0 * ph + 0.5) + 0.03 * np.sin(5.0 * ph)
    e = np.clip(t / 0.05, 0.0, 1.0) * np.clip((dur - t) / 0.09, 0.0, 1.0)
    e *= 0.76 + 0.24 * np.exp(-t / 0.30)
    x = x * e
    if rng is not None and breath > 0.0:
        b = band(rng.standard_normal(n), f * 1.1, min(f * 3.8, 9000.0), 2.0)
        b = b / max(float(np.std(b)), 1e-9)
        x = x + b * breath * 0.45 * e
    return x * amp


def pluck(f, dur, amp=0.2, decay=0.9):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for k in range(1, 9):
        if f * k > 12000.0:
            break
        x += (1.0 / k ** 1.15) * np.sin(2.0 * np.pi * f * k * t + 0.3 * k) * np.exp(-t * (2.1 + 0.7 * k) / decay)
    env = (1.0 - np.exp(-t / 0.0015)) * np.clip((dur - t) / 0.05, 0.0, 1.0)
    return x * env * amp


def square(f, dur, amp=0.2, decay=None, duty=0.5, release=0.025):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for k in range(1, 16):
        fk = f * k
        if fk > 13000.0:
            break
        a = 1.0 / k if duty == 0.5 else (2.0 / (k * np.pi)) * np.sin(np.pi * k * duty)
        x += a * np.sin(2.0 * np.pi * fk * t)
    env = np.clip(t / 0.005, 0.0, 1.0) * np.clip((dur - t) / release, 0.0, 1.0)
    if decay:
        env *= np.exp(-t / decay)
    return x * env * amp


def tri(f, dur, amp=0.2, decay=None, release=0.02):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for k in range(1, 13, 2):
        fk = f * k
        if fk > 12000.0:
            break
        x += ((-1.0) ** ((k - 1) // 2)) * np.sin(2.0 * np.pi * fk * t) / (k * k)
    x *= 8.0 / (np.pi ** 2)
    env = np.clip(t / 0.005, 0.0, 1.0) * np.clip((dur - t) / release, 0.0, 1.0)
    if decay:
        env *= np.exp(-t / decay)
    return x * env * amp


def pad(f, dur, amp=0.15, attack=0.6, release=0.8, detune=0.004, bright=0.28):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for d in (-detune, 0.0, detune):
        ff = f * (1.0 + d)
        x += np.sin(2.0 * np.pi * ff * t + 0.4)
        x += bright * 0.55 * np.sin(2.0 * np.pi * 2.0 * ff * t + 1.1)
        x += bright * 0.34 * np.sin(2.0 * np.pi * 3.0 * ff * t + 2.0)
        x += bright * 0.22 * np.sin(2.0 * np.pi * 4.0 * ff * t + 0.2)
    e = np.clip(t / attack, 0.0, 1.0) ** 1.25 * np.clip((dur - t) / release, 0.0, 1.0) ** 1.25
    return x * e * amp / 3.0


def kick(amp=0.3, f0=118.0, f1=46.0, decay=0.055, dur=0.22):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t / 0.022)
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t / decay) * (1.0 - np.exp(-t / 0.0012)) * amp


def clap(rng, amp=0.2, dur=0.16):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = band(rng.standard_normal(n), 850.0, 4200.0, 2.0)
    x = x / max(float(np.std(x)), 1e-9)
    e = np.zeros(n)
    for d in (0.0, 0.011, 0.025):
        u = t - d
        m = u >= 0.0
        e[m] += np.exp(-u[m] / 0.026) * 0.62
    e *= np.exp(-t / 0.055)
    return x * e * amp


def hat(rng, amp=0.1, dur=0.06, decay=0.018):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = band(rng.standard_normal(n), 5200.0, 12000.0, 2.0)
    x = x / max(float(np.std(x)), 1e-9)
    return x * np.exp(-t / decay) * (1.0 - np.exp(-t / 0.001)) * amp


def snare(rng, amp=0.18, dur=0.12, tone=190.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = band(rng.standard_normal(n), 1300.0, 6500.0, 2.0)
    x = x / max(float(np.std(x)), 1e-9) * np.exp(-t / 0.038)
    x += 0.6 * np.sin(2.0 * np.pi * tone * t) * np.exp(-t / 0.025)
    return x * (1.0 - np.exp(-t / 0.001)) * amp


def blub(rng, amp=0.15, f0=240.0, f1=520.0, dur=0.075):
    """锅里冒泡：短促上滑正弦。"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 + (f1 - f0) * (t / dur) ** 0.7
    ph = 2.0 * np.pi * np.cumsum(f) / SR
    e = (1.0 - np.exp(-t / 0.003)) * np.exp(-t / (dur * 0.36))
    return np.sin(ph) * e * amp


def chirp_bird(rng, f_hi=3200.0, notes=3):
    seg = []
    for i in range(notes):
        d = rng.uniform(0.045, 0.085)
        n = int(d * SR)
        t = np.arange(n) / SR
        f0 = f_hi * rng.uniform(0.82, 1.0) * (1.0 + 0.06 * i)
        f = f0 * (1.0 + 0.28 * np.sin(np.pi * t / d) * rng.uniform(0.6, 1.0))
        ph = 2.0 * np.pi * np.cumsum(f) / SR
        e = np.sin(np.pi * np.clip(t / d, 0.0, 1.0)) ** 1.4
        seg.append(np.sin(ph) * e)
        seg.append(np.zeros(int(rng.uniform(0.025, 0.055) * SR)))
    return np.concatenate(seg)


def whistle(rng, dur=0.3, f=2680.0, amp=0.22):
    """裁判哨：高频颤音 + 气噪。"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    trem = 1.0 + 0.045 * np.sin(2.0 * np.pi * 36.0 * t + 0.3)
    ph = 2.0 * np.pi * f * np.cumsum(trem) / SR
    x = np.sin(ph) + 0.34 * np.sin(2.0 * ph + 0.2) + 0.12 * np.sin(3.0 * ph)
    air = band(rng.standard_normal(n), f * 0.8, f * 1.5, 2.0)
    air = air / max(float(np.std(air)), 1e-9)
    x = x + 0.32 * air
    env = np.clip(t / 0.012, 0.0, 1.0) * np.clip((dur - t) / 0.05, 0.0, 1.0)
    return x * env * amp


WAVES = {
    "epiano": epiano, "bell": bell, "mallet": mallet, "wood": woodblock, "flute": flute,
    "pluck": pluck, "square": square, "tri": tri, "pad": pad,
}


# =====================================================================
# 片头音（5 个新频道；一过性，与原有 6 个片头音同一量级：峰值 0.3~0.5）
# =====================================================================
def gen_ident_music():
    """未刊音乐：电钢琴上行琶音 + 暖底 + 一点黑胶沙沙。"""
    T = 1.45
    buf = new_buf(T)
    rng = np.random.default_rng(1101)
    for i, (nm, t0) in enumerate([("C5", 0.02), ("E5", 0.16), ("G5", 0.30), ("B5", 0.44), ("D6", 0.60)]):
        place(buf, t0, epiano(hz(nm), 0.95, 0.30 - 0.025 * i), wrap=False)
    place(buf, 0.0, pad(hz("C3"), 1.25, 0.12, attack=0.05, release=0.45, bright=0.12), wrap=False)
    place(buf, 0.50, bell(hz("G6"), 0.8, 0.055), wrap=False)
    hiss = band(rng.standard_normal(int(T * SR)), 2200.0, 9000.0, 2.0)
    hiss = hiss / np.std(hiss) * 0.010 * np.clip(np.arange(int(T * SR)) / SR / 0.05, 0, 1)
    buf += hiss
    return buf


def gen_ident_docu():
    """山海纪行：竹笛五声上行 + 低音铺底 + 一声远鸟。"""
    T = 1.75
    buf = new_buf(T)
    rng = np.random.default_rng(1202)
    place(buf, 0.0, pad(hz("D3"), 1.6, 0.16, attack=0.18, release=0.55, bright=0.16), wrap=False)
    for nm, t0, d in [("A4", 0.02, 0.36), ("C5", 0.33, 0.30), ("D5", 0.60, 0.34), ("E5", 0.90, 0.44), ("D5", 1.30, 0.40)]:
        place(buf, t0, flute(hz(nm), d, 0.26, rng=rng, breath=0.05), wrap=False)
        place(buf, t0 + 0.16, flute(hz(nm), d, 0.07, rng=rng, breath=0.02), wrap=False)   # 山谷回声
    place(buf, 0.55, chirp_bird(rng, 3300.0, 2) * 0.09, wrap=False)
    return buf


def gen_ident_cook():
    """深夜食堂：木琴 G 大调三音 + 瓷碗轻碰 + 一点油锅起锅的沙沙。"""
    T = 1.25
    buf = new_buf(T)
    rng = np.random.default_rng(1303)
    for nm, t0 in [("G4", 0.02), ("B4", 0.15), ("D5", 0.28), ("G5", 0.43)]:
        place(buf, t0, mallet(hz(nm), 0.7, 0.30), wrap=False)
    place(buf, 0.60, bell(hz("D6"), 0.55, 0.085, ratios=(1.0, 2.3, 4.1), weights=(1.0, 0.3, 0.12)), wrap=False)
    n = int(T * SR)
    siz = band(rng.standard_normal(n), 2600.0, 7800.0, 2.2)
    siz = siz / np.std(siz) * 0.045
    t = np.arange(n) / SR
    siz *= np.clip(t / 0.08, 0, 1) * np.clip((T - t) / 0.55, 0, 1) * (0.75 + 0.25 * np.sin(2 * np.pi * 7.0 * t))
    buf += siz
    return buf


def gen_ident_sport():
    """校园体育：裁判哨两连 + 鼓点 + 看台人声涌起。"""
    T = 1.45
    buf = new_buf(T)
    rng = np.random.default_rng(1404)
    place(buf, 0.02, whistle(rng, 0.16, 2720.0, 0.26), wrap=False)
    place(buf, 0.24, whistle(rng, 0.30, 2820.0, 0.28), wrap=False)
    place(buf, 0.0, kick(0.24, 128.0, 52.0, 0.07, 0.25), wrap=False)
    place(buf, 0.52, kick(0.20, 118.0, 50.0, 0.06, 0.22), wrap=False)
    # 看台：带通噪声慢起慢落（“哇——”）
    n = int(T * SR)
    t = np.arange(n) / SR
    crowd = band(rng.standard_normal(n), 320.0, 2800.0, 2.2)
    crowd = crowd / np.std(crowd)
    ce = np.clip(t / 0.42, 0, 1) ** 1.6 * np.exp(-np.clip(t - 0.55, 0, None) / 0.42)
    ce *= 0.72 + 0.28 * np.sin(2 * np.pi * 4.2 * t + 0.7) * np.sin(2 * np.pi * 1.3 * t)
    buf += crowd * ce * 0.13
    for tt in (0.08, 0.12, 0.16, 0.20, 0.30, 0.34, 0.38):
        place(buf, tt, snare(rng, 0.085, 0.07, 200.0), wrap=False)
    return buf


def gen_ident_shop():
    """电视购物：收银机“叮”两声 + 亮晶晶上行琶音。"""
    T = 1.35
    buf = new_buf(T)
    rng = np.random.default_rng(1505)
    place(buf, 0.02, bell(hz("C7"), 0.55, 0.16, ratios=(1.0, 2.01, 3.0), weights=(1.0, 0.5, 0.2), decay=0.30), wrap=False)
    place(buf, 0.11, bell(hz("G7"), 0.60, 0.15, ratios=(1.0, 2.01, 3.0), weights=(1.0, 0.45, 0.18), decay=0.30), wrap=False)
    for i in range(7):   # 硬币碎响
        tt = 0.14 + rng.uniform(0.0, 0.16)
        place(buf, tt, bell(rng.uniform(5200.0, 7200.0), 0.12, 0.045, ratios=(1.0,), weights=(1.0,)), wrap=False)
    for nm, t0 in [("C5", 0.36), ("E5", 0.45), ("G5", 0.54), ("C6", 0.63), ("E6", 0.72), ("G6", 0.81), ("C7", 0.92)]:
        place(buf, t0, square(hz(nm), 0.17, 0.085, decay=0.11, duty=0.25), wrap=False)
        place(buf, t0, bell(hz(nm), 0.30, 0.08), wrap=False)
    place(buf, 0.36, tri(hz("C3"), 0.6, 0.16, decay=0.4), wrap=False)
    return buf


# =====================================================================
# 11 个频道节目音（循环，时长 = 频道段时长）
# =====================================================================
def gen_prog_title():
    """未刊电视（台标）：Fmaj7 暖垫 + 慢四音铃 + 磁带底噪。"""
    T = DUR["title"]
    buf = new_buf(T)
    n = len(buf)
    t = np.arange(n) / SR
    for nm, a in [("F3", 0.105), ("A3", 0.080), ("C4", 0.070), ("E4", 0.060)]:
        place(buf, 0.0, pad(hz(nm), T, a, attack=0.7, release=1.0, bright=0.22))
    # 低音 F2：频率量化成整圈周期的整数倍，循环接缝处相位连续
    f_sub = round(hz("F2") * T) / T
    place(buf, 0.0, np.sin(2 * np.pi * f_sub * t) * (0.10 + 0.03 * cycles(t, T, 1, 0.5)), 1.0)
    for nm, t0, a in [("C5", 0.35, 0.11), ("E5", 1.30, 0.10), ("G5", 2.25, 0.095), ("E5", 3.20, 0.085)]:
        place(buf, t0, bell(hz(nm), 1.5, a, decay=0.75))
        place(buf, t0 + 0.33, bell(hz(nm), 1.2, a * 0.32, decay=0.55))
    buf += loop_noise(n, 2600.0, 9000.0, 2101, 0.4, 2.0) * 0.018 * (0.8 + 0.2 * cycles(t, T, 1, 1.1))
    return buf


def gen_prog_news():
    """未刊新闻：演播室弦垫 + 每半秒的钟摆滴答 + 电传机 + 提词“叮咚” + 低鼓。"""
    T = DUR["news"]
    buf = new_buf(T)
    n = len(buf)
    t = np.arange(n) / SR
    rng = np.random.default_rng(2202)
    for nm, a in [("C3", 0.10), ("G3", 0.085), ("C4", 0.07), ("Eb4", 0.055)]:
        place(buf, 0.0, pad(hz(nm), T, a, attack=0.6, release=0.8, bright=0.24))
    # 轻微颤音（整段周期，循环无缝）
    buf *= 1.0 + 0.06 * cycles(t, T, 9, 0.0) * 0.5
    # 滴答：每 0.5s 一下，两音交替
    for i in range(int(T / 0.5)):
        f = 1850.0 if i % 2 == 0 else 1480.0
        place(buf, i * 0.5 + 0.02, woodblock(f, 0.06, 0.052 if i % 2 == 0 else 0.036))
    # 电传机：三阵疾打
    for b0 in (1.25, 4.15, 7.05):
        tt = b0
        for _ in range(16):
            place(buf, tt, hat(rng, rng.uniform(0.05, 0.11), 0.025, 0.008), 0.9)
            tt += rng.uniform(0.018, 0.034)
    # 提词叮咚（E5 → C5）
    for t0 in (2.15, 5.75):
        place(buf, t0, bell(hz("E5"), 0.9, 0.12, decay=0.5))
        place(buf, t0 + 0.23, bell(hz("C5"), 1.0, 0.13, decay=0.55))
    # 低鼓：每 3 秒一记
    for t0 in (0.0, 3.0, 6.0, 8.5):
        place(buf, t0, kick(0.18, 96.0, 52.0, 0.14, 0.4))
    buf += loop_noise(n, 180.0, 1400.0, 2203, 0.4, 2.0) * 0.020
    return buf


def gen_prog_weather():
    """天气预报：Fmaj9 暖垫 + 五声风铃 + 轻风 + 低音。"""
    T = DUR["weather"]
    buf = new_buf(T)
    n = len(buf)
    t = np.arange(n) / SR
    for nm, a in [("F3", 0.085), ("A3", 0.065), ("C4", 0.060), ("G4", 0.045)]:
        place(buf, 0.0, pad(hz(nm), T, a, attack=0.8, release=1.0, bright=0.2))
    f_sub = round(hz("F2") * T) / T
    place(buf, 0.0, np.sin(2 * np.pi * f_sub * t) * 0.095 * (1.0 + 0.12 * cycles(t, T, 1, 1.3)))
    pent = ["F5", "G5", "A5", "C6", "D6", "F6"]
    runs = [
        (0.10, [0, 1, 2, 3], 0.088, 0.20),
        (1.55, [3, 2, 1, 0], 0.073, 0.24),
        (2.90, [2, 3, 4, 5], 0.085, 0.19),
        (4.25, [5, 4, 3, 2], 0.075, 0.22),
        (5.45, [1, 2, 3, 2, 1], 0.070, 0.17),
    ]
    for t0, idxs, amp, step in runs:
        for j, ix in enumerate(idxs):
            place(buf, t0 + j * step, bell(hz(pent[ix]), 1.7, amp, decay=0.85))
            place(buf, t0 + j * step + 0.24, bell(hz(pent[ix]), 1.2, amp * 0.3, decay=0.5))
    breeze = loop_noise(n, 280.0, 1500.0, 2303, 0.5, 2.0)
    buf += breeze * 0.034 * (0.72 + 0.28 * cycles(t, T, 2, 0.4) * 0.6 + 0.12 * cycles(t, T, 1, 2.0))
    return buf


def gen_prog_ad():
    """广告时间：草莓牛奶！C-Am-F-G 轻快叫卖（120 BPM，八分音符旋律）。"""
    T = DUR["ad"]
    buf = new_buf(T)
    rng = np.random.default_rng(2404)
    beat = 0.5
    chords = [("C", ["C3", "E3", "G3"]), ("Am", ["A2", "C3", "E3"]), ("F", ["F2", "A2", "C3"]),
              ("G", ["G2", "B2", "D3"]), ("C", ["C3", "E3", "G3"]), ("F", ["F2", "A2", "C3"]),
              ("G", ["G2", "B2", "D3"])]
    for i, (_, notes) in enumerate(chords):
        t0 = i * 1.0
        b = notes[0]
        # 贝斯：蹦跳的根音
        for k in range(2):
            place(buf, t0 + k * 0.5, tri(hz(b), 0.42, 0.155, decay=0.26))
        # 和弦短音（反拍）
        for k in range(2):
            for nm in notes[1:]:
                place(buf, t0 + k * 0.5 + 0.25, square(hz(nm), 0.14, 0.036, decay=0.07, duty=0.25))
    # 主旋律（每 0.25s 一个八分音符，26 个 = 6.5s 整）
    mel = ["E5", "G5", "C6", "G5", "E5", None, "G5", "E5",
           "C5", "E5", "A5", "E5", "C5", None, "E5", "C5",
           "F5", "A5", "C6", "A5", "F5", None, "A5", "C6",
           "B5", "G5"]
    for i, nm in enumerate(mel):
        if nm is None:
            continue
        t0 = i * 0.25
        place(buf, t0, square(hz(nm), 0.20, 0.105, decay=0.14, duty=0.5))
        place(buf, t0, bell(hz(nm), 0.25, 0.055, ratios=(1.0, 2.0), weights=(1.0, 0.3), decay=0.14))
    # 拍手与沙锤
    for b in range(13):
        tb = b * 0.5
        if b % 2 == 1:
            place(buf, tb, clap(rng, 0.11))
        place(buf, tb, hat(rng, 0.05, 0.05, 0.014))
        place(buf, tb + 0.25, hat(rng, 0.032, 0.04, 0.012))
    # 广告开头“叮！”
    place(buf, 0.0, bell(hz("C6"), 0.7, 0.12, decay=0.4))
    return buf


def gen_prog_anime():
    """动画剧场：C-Am-F-G 四小节芯片音（147.7 BPM，主旋 square + 贝斯 tri + 轻鼓）。"""
    T = DUR["anime"]
    buf = new_buf(T)
    rng = np.random.default_rng(2505)
    bar = T / 4.0          # 1.625s
    beat = bar / 4.0       # 0.40625s
    e8 = beat / 2.0
    bars = [
        ("C", ["C3", "E3", "G3"], ["E5", "G5", "C6", "G5", "E5", "G5", "A5", "G5"]),
        ("Am", ["A2", "C3", "E3"], ["E5", "A5", "C6", "A5", "E5", "A5", "G5", "E5"]),
        ("F", ["F2", "A2", "C3"], ["F5", "A5", "C6", "A5", "F5", "A5", "G5", "F5"]),
        ("G", ["G2", "B2", "D3"], ["D5", "G5", "B5", "G5", "D5", "G5", "C6", None]),
    ]
    for bi, (_, chord, mel) in enumerate(bars):
        b0 = bi * bar
        # 贝斯：1、3 拍根音 + 4 拍五度
        place(buf, b0, tri(hz(chord[0]), beat * 0.85, 0.18, decay=0.28))
        place(buf, b0 + beat * 2, tri(hz(chord[0]), beat * 0.85, 0.16, decay=0.26))
        place(buf, b0 + beat * 3, tri(hz(chord[1]), beat * 0.6, 0.13, decay=0.2))
        # 和弦琶音（很轻）
        for k in range(4):
            place(buf, b0 + k * beat, square(hz(chord[1 + k % 2]), beat * 0.9, 0.036, decay=0.09, duty=0.25))
        # 主旋
        for i, nm in enumerate(mel):
            if nm is None:
                continue
            place(buf, b0 + i * e8, square(hz(nm), e8 * 0.92, 0.105, decay=0.10, duty=0.5))
            place(buf, b0 + i * e8, tri(hz(nm), e8 * 0.92, 0.060, decay=0.10))
        # 鼓：1/3 拍小鼓 + 八分沙锤
        place(buf, b0, kick(0.15, 110.0, 50.0, 0.05, 0.2))
        place(buf, b0 + beat * 2, kick(0.14, 110.0, 50.0, 0.05, 0.2))
        for k in range(8):
            place(buf, b0 + k * e8, hat(rng, 0.040 if k % 2 == 0 else 0.026, 0.045, 0.012))
        place(buf, b0 + beat, snare(rng, 0.075, 0.09, 210.0))
        place(buf, b0 + beat * 3, snare(rng, 0.085, 0.09, 210.0))
    # 开场小星星
    for j, nm in enumerate(["C6", "E6", "G6", "C7"]):
        place(buf, j * 0.07, bell(hz(nm), 0.5, 0.075, decay=0.25))
    return buf


def gen_prog_music():
    """未刊音乐：Am7-Fmaj7-Cmaj7-G6 电钢琴流行循环（120 BPM，四小节）。"""
    T = DUR["music"]
    buf = new_buf(T)
    n = len(buf)
    rng = np.random.default_rng(2606)
    bar = 2.0
    beat = 0.5
    prog = [
        ("Am7", ["A2", "A3", "C4", "E4", "G4"]),
        ("Fmaj7", ["F2", "F3", "A3", "C4", "E4"]),
        ("Cmaj7", ["C3", "C4", "E4", "G4", "B4"]),
        ("G6", ["G2", "G3", "B3", "D4", "E4"]),
    ]
    for bi, (_, notes) in enumerate(prog):
        b0 = bi * bar
        root = notes[0]
        # 电钢琴和弦：第 1 拍滚奏 + 第 2.5 拍轻回响
        for j, nm in enumerate(notes[1:]):
            place(buf, b0 + 0.012 * j, epiano(hz(nm), 1.8, 0.088, decay=0.85))
        for j, nm in enumerate(notes[1:]):
            place(buf, b0 + 1.25 + 0.010 * j, epiano(hz(nm), 0.75, 0.048, decay=0.38))
        # 贝斯：根音 + 半拍经过音
        f_r = hz(root)
        place(buf, b0, tri(f_r, 0.46, 0.185, decay=0.34))
        place(buf, b0 + 0.75, tri(f_r, 0.22, 0.125, decay=0.16))
        place(buf, b0 + 1.0, tri(f_r, 0.46, 0.170, decay=0.32))
        place(buf, b0 + 1.75, tri(f_r * 1.5, 0.22, 0.110, decay=0.16))
    # 旋律：电钢琴单音（A 小调五声）
    mel = [
        (0.00, "E5", 0.42), (0.50, "D5", 0.42), (0.75, "C5", 0.62), (1.50, "A4", 0.45),
        (2.00, "C5", 0.42), (2.50, "E5", 0.42), (2.75, "G5", 0.62), (3.50, "E5", 0.45),
        (4.00, "G5", 0.42), (4.50, "E5", 0.42), (4.75, "D5", 0.62), (5.50, "C5", 0.45),
        (6.00, "D5", 0.42), (6.50, "B4", 0.42), (6.75, "D5", 0.62), (7.40, "E5", 0.55),
    ]
    for t0, nm, d in mel:
        place(buf, t0, epiano(hz(nm), d + 0.5, 0.125, decay=0.5))
        place(buf, t0 + 0.02, bell(hz(nm), 0.4, 0.028, decay=0.2))
    # 鼓：轻柔的 half-time（1 拍底鼓 + 3 拍 rim + 八分沙锤）
    for bi in range(4):
        b0 = bi * bar
        place(buf, b0, kick(0.20, 104.0, 46.0, 0.06, 0.26))
        place(buf, b0 + 1.0, kick(0.13, 100.0, 46.0, 0.05, 0.22))
        place(buf, b0 + 1.0, snare(rng, 0.085, 0.11, 185.0))
        place(buf, b0 + 1.5, snare(rng, 0.045, 0.07, 185.0))
        for k in range(8):
            place(buf, b0 + k * 0.25, hat(rng, 0.040 if k % 2 == 0 else 0.026, 0.05, 0.014))
    # 黑胶底噪
    t = np.arange(n) / SR
    buf += loop_noise(n, 1800.0, 8000.0, 2607, 0.4, 2.0) * 0.011 * (0.8 + 0.2 * cycles(t, T, 3, 0.2))
    for _ in range(26):        # 零星爆豆
        tt = rng.uniform(0.0, T)
        place(buf, tt, bell(rng.uniform(900.0, 2400.0), 0.02, rng.uniform(0.018, 0.045), ratios=(1.0,), weights=(1.0,)))
    return buf


def gen_prog_docu():
    """山海纪行：低音铺底 + 海浪 + 山风 + 远鸟 + 古筝五声散板。"""
    T = DUR["docu"]
    buf = new_buf(T)
    n = len(buf)
    t = np.arange(n) / SR
    rng = np.random.default_rng(2707)
    # 低音 drone（D2 + A2），周期性呼吸；频率量化成整圈周期的整数倍，循环无缝
    for nm, a in [("D2", 0.14), ("A2", 0.085), ("D3", 0.065)]:
        f = round(hz(nm) * T) / T
        buf += np.sin(2 * np.pi * f * t + 0.3) * a * (0.72 + 0.28 * cycles(t, T, 1, 0.0))
    # 海浪：慢涌
    wave = loop_noise(n, 140.0, 2400.0, 2708, 0.5, 1.6)
    wenv = 0.55 + 0.30 * cycles(t, T, 2, 0.3) + 0.15 * cycles(t, T, 3, 1.2)
    buf += wave * wenv * 0.075
    # 山风：更高一缕
    wind = loop_noise(n, 480.0, 1800.0, 2709, 0.5, 2.2)
    buf += wind * 0.030 * (0.55 + 0.45 * cycles(t, T, 1, 2.0) * 0.7 + 0.2)
    # 古筝散板（D 五声）
    phrases = [
        (0.25, ["D4", "A4"]), (0.72, ["E4"]), (2.55, ["E4", "G4", "A4"]), (3.25, ["D5", "A4"]),
        (4.95, ["G4", "E4"]), (5.45, ["D5"]), (6.60, ["A4", "G4", "E4"]), (7.65, ["D4"]),
    ]
    for t0, notes in phrases:
        for j, nm in enumerate(notes):
            f = hz(nm)
            place(buf, t0 + j * 0.20, pluck(f, 1.8, 0.155 if j == 0 else 0.12, decay=1.1))
            place(buf, t0 + j * 0.20 + 0.26, pluck(f, 1.4, 0.045, decay=0.8))
    # 远鸟
    for t0, hi, k in [(1.15, 3100.0, 2), (3.85, 3400.0, 3), (6.05, 2900.0, 2), (7.30, 3600.0, 2)]:
        place(buf, t0, chirp_bird(rng, hi, k) * 0.075)
    # 低钵
    for t0 in (0.0, 4.25):
        place(buf, t0, bell(hz("D3"), 2.4, 0.085, ratios=(1.0, 2.0, 2.9, 4.2), weights=(1.0, 0.4, 0.2, 0.1), decay=1.6))
    return buf


def gen_prog_cook():
    """深夜食堂：油锅滋滋 + 汤锅咕嘟 + 切菜 + 锅盖轻响（深夜厨房 ASMR）。"""
    T = DUR["cook"]
    buf = new_buf(T)
    n = len(buf)
    t = np.arange(n) / SR
    rng = np.random.default_rng(2808)
    # 油锅：高带噪声，慢起伏
    siz = loop_noise(n, 2800.0, 8800.0, 2809, 0.4, 2.0)
    senv = 0.62 + 0.22 * cycles(t, T, 3, 0.2) + 0.16 * cycles(t, T, 7, 1.4) + 0.10 * cycles(t, T, 1, 0.8)
    buf += siz * senv * 0.075
    # 汤锅：中低带噪声，更闷
    boil = loop_noise(n, 160.0, 700.0, 2810, 0.4, 2.0)
    buf += boil * 0.035 * (0.7 + 0.3 * cycles(t, T, 2, 1.0))
    # 冒泡：随机咕嘟
    tt = 0.15
    while tt < T - 0.1:
        f0 = rng.uniform(170.0, 330.0)
        place(buf, tt, blub(rng, rng.uniform(0.08, 0.16), f0, f0 * rng.uniform(1.7, 2.4), rng.uniform(0.055, 0.09)))
        tt += rng.uniform(0.16, 0.42)
    # 切菜：两阵（墩、墩、墩、墩）
    for t0 in (2.35, 5.15):
        for j in range(4):
            tk = t0 + j * 0.21 + rng.uniform(-0.01, 0.01)
            thud = kick(0.16, 210.0, 120.0, 0.026, 0.1)
            place(buf, tk, thud)
            place(buf, tk, hat(rng, 0.05, 0.03, 0.008))
    # 锅盖 / 木勺轻响
    for t0, f, a in [(1.55, 620.0, 0.075), (4.72, 520.0, 0.065), (6.55, 760.0, 0.06)]:
        place(buf, t0, woodblock(f, 0.12, a))
        place(buf, t0 + 0.012, woodblock(f * 1.5, 0.08, a * 0.45))
    # 瓷碗轻碰
    for t0, f, a in [(0.85, 2350.0, 0.05), (3.65, 2650.0, 0.045), (6.10, 2200.0, 0.05)]:
        place(buf, t0, bell(f, 0.5, a, ratios=(1.0, 2.32), weights=(1.0, 0.3), decay=0.22))
    return buf


def gen_prog_sport():
    """校园体育：看台人浪 + 哨声 + 鼓点 + 呐喊涌动。"""
    T = DUR["sport"]
    buf = new_buf(T)
    n = len(buf)
    t = np.arange(n) / SR
    rng = np.random.default_rng(2909)
    # 看台底噪（宽带人声感）
    crowd = loop_noise(n, 260.0, 2400.0, 2910, 0.5, 2.0)
    cenv = 0.72 + 0.18 * cycles(t, T, 3, 0.2) + 0.10 * cycles(t, T, 5, 1.1)
    buf += crowd * cenv * 0.105
    # 两波“呐喊”：中高频带噪声涌起
    for t0, d, a in [(1.05, 1.35, 0.110), (4.55, 1.25, 0.100)]:
        m = int(d * SR)
        u = np.arange(m) / SR
        v = rng.standard_normal(m)
        v = band(v, 420.0, 3200.0, 2.0)
        v = v / np.std(v)
        e = np.clip(u / (d * 0.38), 0, 1) ** 1.5 * np.exp(-np.clip(u - d * 0.42, 0, None) / (d * 0.30))
        e *= 0.72 + 0.28 * np.sin(2 * np.pi * 5.3 * u) * np.sin(2 * np.pi * 1.4 * u + 0.6)
        place(buf, t0, v * e * a)
    # 裁判哨
    place(buf, 0.55, whistle(rng, 0.28, 2700.0, 0.20))
    place(buf, 3.75, whistle(rng, 0.36, 2820.0, 0.21))
    # 大鼓：每拍一记（0.5s）
    for b in range(14):
        tb = b * 0.5
        if b % 4 == 0:
            place(buf, tb, kick(0.24, 122.0, 48.0, 0.08, 0.28))
        elif b % 4 == 2:
            place(buf, tb, kick(0.16, 110.0, 50.0, 0.06, 0.24))
    # 小鼓滚奏
    for b0 in (0.0, 2.0, 4.0, 6.0):
        for j in range(8):
            place(buf, b0 + j * 0.0625, snare(rng, 0.070 + 0.02 * (j / 8.0), 0.06, 205.0))
    return buf


def gen_prog_shop():
    """电视购物：超快节奏叫卖盘 + 收银机叮 + 硬币 + 亮和弦（120 BPM）。"""
    T = DUR["shop"]
    buf = new_buf(T)
    rng = np.random.default_rng(3001)
    prog = [("G", "G2", ["B3", "D4", "G4"]), ("Em", "E2", ["B3", "E4", "G4"]), ("C", "C3", ["E4", "G4", "C5"]),
            ("D", "D3", ["F#4", "A4", "D5"]), ("G", "G2", ["B3", "D4", "G4"]), ("D", "D3", ["F#4", "A4", "D5"]),
            ("G", "G2", ["B3", "D4", "G4"])]
    for i, (_, root, tri_notes) in enumerate(prog):
        t0 = i * 1.0
        for k in range(4):   # 每拍蹦跳低音
            place(buf, t0 + k * 0.25 + 0.0, tri(hz(root), 0.21, 0.155 if k % 2 == 0 else 0.115, decay=0.15))
        # 反拍和弦
        for k in range(2):
            for nm in tri_notes:
                place(buf, t0 + 0.25 + k * 0.5, square(hz(nm), 0.15, 0.032, decay=0.08, duty=0.25))
    # 主旋：十六分/八分快速上行乐句
    mel = ["G5", "B5", "D6", "B5", "G5", "B5", "D6", "G6",
           "E5", "G5", "B5", "G5", "E5", "G5", "B5", "E6",
           "E5", "G5", "C6", "G5", "E5", "G5", "C6", "E6",
           "F#5", "A5", "D6", "A5", "F#5", "A5", "D6", "F#6",
           "G6", "D6", "B5", "D6", "G6", "B5", "D6", "G6",
           "A5", "D6", "F#6", "D6", "A5", "D6", "F#6", "A6",
           "G6", "D6", "B5", "D6"]
    for i, nm in enumerate(mel):
        t0 = i * 0.125
        place(buf, t0, square(hz(nm), 0.115, 0.082, decay=0.075, duty=0.25))
        place(buf, t0, bell(hz(nm), 0.20, 0.040, decay=0.1))
    # 拍手 & 沙锤
    for b in range(13):
        tb = b * 0.5
        if b % 2 == 1:
            place(buf, tb, clap(rng, 0.115))
        place(buf, tb, hat(rng, 0.045, 0.045, 0.012))
        place(buf, tb + 0.25, hat(rng, 0.032, 0.04, 0.012))
    # 收银机“叮叮” + 硬币
    for t0 in (0.06, 3.06, 6.06):
        place(buf, t0, bell(hz("D7"), 0.5, 0.105, ratios=(1.0, 2.01, 3.0), weights=(1.0, 0.5, 0.2), decay=0.26))
        place(buf, t0 + 0.085, bell(hz("A7"), 0.5, 0.10, ratios=(1.0, 2.01), weights=(1.0, 0.4), decay=0.26))
    for _ in range(10):
        place(buf, rng.uniform(0.1, T - 0.2), bell(rng.uniform(5200.0, 7600.0), 0.1, 0.028, ratios=(1.0,), weights=(1.0,)))
    return buf


def gen_prog_bars():
    """信号测试：1kHz 测试音 + 440Hz 低音 + 50Hz 市电哼声，分段通断（总长 4.2s）。"""
    T = DUR["bars"]
    n = int(round(T * SR))
    buf = np.zeros(n)
    t = np.arange(n) / SR
    # 50Hz 低哼底（整段）
    buf += (np.sin(2 * np.pi * 50.0 * t) * 0.020 + np.sin(2 * np.pi * 150.0 * t) * 0.008) * (1.0 + 0.1 * np.sin(2 * np.pi * 0.25 * t))
    def tone(t0, t1, f, amp):
        m0 = int(t0 * SR)
        m1 = min(n, int(t1 * SR))
        u = np.arange(m1 - m0) / SR
        seg = np.sin(2 * np.pi * f * u) + 0.12 * np.sin(2 * np.pi * 3 * f * u) * 0.5
        e = np.clip(u / 0.008, 0, 1) * np.clip((u[-1] - u) / 0.012 + 0.0, 0, 1)
        seg *= e * amp
        buf[m0:m1] += seg
    tone(0.00, 1.10, 1000.0, 0.200)
    tone(1.25, 2.35, 1000.0, 0.200)
    tone(2.50, 3.10, 440.0, 0.210)
    tone(3.25, 4.12, 1000.0, 0.200)
    # 切音瞬间的轻微冲击
    rng = np.random.default_rng(3102)
    for t0 in (0.0, 1.25, 2.50, 3.25):
        place(buf, t0, hat(rng, 0.05, 0.02, 0.006), wrap=False)
    return buf


# =====================================================================
if __name__ == "__main__":
    # 峰值按「和原有 6 个片头音差不多的响度」反推：新片头 rms≈0.045~0.05，
# 节目音循环 rms≈0.052~0.056（持续循环，比片头略低一点，压在主旋律下面不抢戏）
    write_wav("tv_ident_music.wav", gen_ident_music(), 0.22)
    write_wav("tv_ident_docu.wav", gen_ident_docu(), 0.13)
    write_wav("tv_ident_cook.wav", gen_ident_cook(), 0.20)
    write_wav("tv_ident_sport.wav", gen_ident_sport(), 0.31)
    write_wav("tv_ident_shop.wav", gen_ident_shop(), 0.24)

    write_wav("tv_prog_title.wav", gen_prog_title(), 0.22)
    write_wav("tv_prog_news.wav", gen_prog_news(), 0.26)
    write_wav("tv_prog_weather.wav", gen_prog_weather(), 0.20)
    write_wav("tv_prog_ad.wav", gen_prog_ad(), 0.38)
    write_wav("tv_prog_anime.wav", gen_prog_anime(), 0.36)
    write_wav("tv_prog_music.wav", gen_prog_music(), 0.32)
    write_wav("tv_prog_docu.wav", gen_prog_docu(), 0.26)
    write_wav("tv_prog_cook.wav", gen_prog_cook(), 0.34)
    write_wav("tv_prog_sport.wav", gen_prog_sport(), 0.34)
    write_wav("tv_prog_shop.wav", gen_prog_shop(), 0.38)
    write_wav("tv_prog_bars.wav", gen_prog_bars(), 0.10)

    print("done ->", os.path.normpath(OUT))