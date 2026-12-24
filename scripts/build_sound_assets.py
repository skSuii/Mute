# -*- coding: utf-8 -*-
"""Mute（未刊载）· 声音素材构建器（全部为 CC0 真实录音采样加工）
=====================================================================
素材来源：scripts/sound_sources/ 下的 CC0 授权原始素材（见 CREDITS.txt）
  · Kenney 音效包（CC0）：interface-sounds / impact-sounds / rpg-audio / digital-audio / ui-audio
  · OpenGameArt 环境录音（CC0）：wind1 / wind2（夜风）、fire-1（篝火噼啪）、fire（壁炉）
  · OpenGameArt 音乐录音（CC0）：Kistol《Snowfall (Looped ver.)》（主界面配乐）、pauliuw《The Field Of Dreams》（试玩场配乐）
构建脚本会把压缩包解到系统临时目录（不放进 res://，避免 Godot 把原始素材当游戏资源导入），
用内置的 imageio-ffmpeg 解码后，经裁剪 / 滤波 / 变速变调 / 交叉淡化 / 混音加工成 音频/*.wav。

输出目录：音频/（16-bit PCM WAV / 44100 Hz）
  · 启动页电视 13：tv_boot / tv_off / tv_static_loop / tv_glitch / tv_tune / tv_signal / tv_knob
                   + 六个频道片头 tv_ident_title / news / weather / ad / anime / bars
  · 进入过场 2：enter_black / enter_riser
  · 界面 5：ui_click / ui_toggle / ui_open / ui_close / ui_init
  · 桌面小物 8：fx_milk / fx_mug / fx_paper / fx_cup / fx_book / fx_pencil / fx_pot / fx_drawer
  · 试玩场 14：step_walk_1..4 / step_run_1..4 / jump / land / lantern_loop / field_air_loop
  · 配乐 2：bgm_title（Snowfall 40.0 s 闭环）/ bgm_field（The Field Of Dreams 44.0 s 闭环）
  全部 42 个 WAV（40 个音效 / 循环 + 2 首配乐）都由上面的 CC0 录音素材加工而成，不含自造正弦波音源。
  循环环境声（tv_static_loop / lantern_loop / field_air_loop）与两首配乐用等功率交叉淡化做环形无缝。

用法：
  python scripts\\build_sound_assets.py            # 重新生成全部 wav
  python scripts\\build_sound_assets.py --list     # 只列出将生成的文件与规格
  python scripts\\build_sound_assets.py --only tv_boot,fx_milk
"""
import os
import sys
import math
import wave
import time
import zipfile
import tempfile
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "_pylib"))
import numpy as np
import imageio_ffmpeg

SR = 44100
OUT_DIR = os.path.join(ROOT, "音频")
SRC_DIR = os.path.join(HERE, "sound_sources")
TWO_PI = 2.0 * math.pi
_FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

# =====================================================================
# 基础工具
# =====================================================================
def nsamp(dur):
    return int(round(dur * SR))


def tt(dur):
    return np.arange(nsamp(dur), dtype=np.float64) / SR


def midi(m):
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


def rng_of(seed):
    return np.random.default_rng(seed)


def fade(x, fin=0.003, fout=0.015):
    x = np.array(x, dtype=np.float64)
    n = len(x)
    a = min(n // 2, int(round(fin * SR)))
    b = min(n // 2, int(round(fout * SR)))
    if a > 0:
        x[:a] *= 0.5 - 0.5 * np.cos(np.linspace(0.0, math.pi, a))
    if b > 0:
        x[-b:] *= 0.5 + 0.5 * np.cos(np.linspace(0.0, math.pi, b))
    return x


def norm_peak(x, peak=0.9):
    m = float(np.max(np.abs(x))) if len(x) else 0.0
    return x * (peak / m) if m > 1e-12 else x


def norm_rms(x, rms=0.16, peak_limit=0.92):
    x = np.asarray(x, dtype=np.float64)
    r = float(np.sqrt(np.mean(x * x))) if len(x) else 0.0
    if r > 1e-12:
        x = x * (rms / r)
    m = float(np.max(np.abs(x)))
    if m > peak_limit:
        x = x * (peak_limit / m)
    return x


def filt(x, lo=None, hi=None, order=2, circular=False):
    """FFT 零相位巴特沃斯幅频滤波（低切 lo / 高切 hi，order 越大越陡）"""
    x = np.asarray(x, dtype=np.float64)
    n = len(x)
    pad = 0 if circular else min(n, 4096)
    xp = x if circular else np.concatenate([np.zeros(pad), x, np.zeros(pad)])
    X = np.fft.rfft(xp)
    f = np.fft.rfftfreq(len(xp), 1.0 / SR)
    f = np.maximum(f, 1e-3)
    H = np.ones_like(f)
    if lo is not None and lo > 0.0:
        H = H / (1.0 + (lo / f) ** (2 * order))
    if hi is not None and hi < SR * 0.5:
        H = H / (1.0 + (f / hi) ** (2 * order))
    y = np.fft.irfft(X * H, len(xp))
    return y if circular else y[pad:pad + n]


def chirp(f0, f1, dur, kind="exp"):
    """扫频相位（f0→f1）"""
    t = tt(dur)
    if kind == "exp":
        fr = f0 * (f1 / f0) ** (t / max(dur, 1e-6))
    else:
        fr = f0 + (f1 - f0) * (t / max(dur, 1e-6))
    return TWO_PI * np.cumsum(fr) / SR


def env_exp(t, attack, decay, hold=0.0):
    att = 1.0 - np.exp(-t / max(attack, 1e-4))
    dec = np.exp(-np.maximum(t - hold, 0.0) / max(decay, 1e-4))
    return att * dec


def bell(freq, dur, partials, decay=0.5, attack=0.002, spread=1.0):
    """铃 / 碰杯类非谐泛音：partials = [(倍率, 振幅, 衰减倍率)]"""
    t = tt(dur)
    y = np.zeros_like(t)
    for mult, amp, dk in partials:
        f = freq * mult
        if f > SR * 0.45:
            continue
        y += amp * np.sin(TWO_PI * f * t) * np.exp(-t / max(decay * dk, 1e-3))
    y *= 1.0 - np.exp(-t / max(attack, 1e-4))
    return y * spread


def reverb(x, decay=1.6, wet=0.25, predelay=0.02, damp=4800.0, circular=False, seed=11, width=0.85):
    """卷积混响：x 单声道 → 返回 (L, R)。circular=True 时在长度 N 的环上卷积（无缝循环用）"""
    x = np.asarray(x, dtype=np.float64)
    n = len(x)
    rng = rng_of(seed)
    ir_n = int(decay * SR)
    ti = np.arange(ir_n, dtype=np.float64) / SR
    env = np.exp(-6.9 * ti / decay)
    pd = int(predelay * SR)
    ir_l = rng.standard_normal(ir_n) * env
    ir_r = rng.standard_normal(ir_n) * env
    # 让左右声道稍微相关（居中感），保留宽度
    m = 0.5 * (ir_l + ir_r)
    ir_l = m * width + ir_l * (1.0 - width)
    ir_r = m * width + ir_r * (1.0 - width)
    ir_l = filt(ir_l, lo=120.0, hi=damp, order=1)
    ir_r = filt(ir_r, lo=120.0, hi=damp, order=1)
    ir_l[:pd] = 0.0
    ir_r[:pd] = 0.0
    ir_l /= max(np.sqrt(np.sum(ir_l * ir_l)), 1e-9)
    ir_r /= max(np.sqrt(np.sum(ir_r * ir_r)), 1e-9)
    if circular:
        XL = np.fft.rfft(x, n) * np.fft.rfft(ir_l, n)
        XR = np.fft.rfft(x, n) * np.fft.rfft(ir_r, n)
        yl = np.fft.irfft(XL, n)
        yr = np.fft.irfft(XR, n)
    else:
        N = n + ir_n
        XL = np.fft.rfft(x, N) * np.fft.rfft(ir_l, N)
        XR = np.fft.rfft(x, N) * np.fft.rfft(ir_r, N)
        yl = np.fft.irfft(XL, N)[:n]
        yr = np.fft.irfft(XR, N)[:n]
    return x + wet * yl, x + wet * yr


class Mix:
    """立体声混音缓冲：既可普通叠加，也可环形折返叠加（wrap=True，循环 BGM 用）"""

    def __init__(self, dur, wrap=False):
        self.n = nsamp(dur)
        self.wrap = wrap
        self.L = np.zeros(self.n, dtype=np.float64)
        self.R = np.zeros(self.n, dtype=np.float64)

    def add(self, sig, t0=0.0, gain=1.0, pan=0.0):
        sig = np.asarray(sig, dtype=np.float64)
        n = len(sig)
        if n == 0:
            return
        ang = (pan + 1.0) * math.pi * 0.25
        gl = gain * math.cos(ang)
        gr = gain * math.sin(ang)
        i0 = int(round(t0 * SR))
        if self.wrap:
            i0 %= self.n
            idx = (i0 + np.arange(n)) % self.n
            self.L[idx] += sig[:n] * gl
            self.R[idx] += sig[:n] * gr
        else:
            if i0 < 0:
                sig = sig[-i0:]
                n = len(sig)
                i0 = 0
            if i0 >= self.n or n <= 0:
                return
            m = min(n, self.n - i0)
            self.L[i0:i0 + m] += sig[:m] * gl
            self.R[i0:i0 + m] += sig[:m] * gr

    def mono(self):
        return 0.5 * (self.L + self.R)

    def stereo(self):
        return self.L, self.R

    def add_bus(self, bus_l, bus_r, gain=1.0, wet=0.0, decay=1.8, circular=None):
        """把一条干声总线（已立体声）加混响后叠进本混音。wet=0 时只叠加。"""
        if wet > 0.0:
            wl, wr = reverb(bus_l, decay=decay, wet=wet, circular=self.wrap if circular is None else circular, seed=7)
            bus_l, bus_r = wl, wr
        self.L += bus_l * gain
        self.R += bus_r * gain


def write_wav(filename, data, stereo=False, peak=0.9):
    """data: float array mono (n,) 或 stereo (l, r)；写出 16-bit PCM WAV"""
    if stereo:
        if isinstance(data, np.ndarray) and data.ndim == 2:
            l, r = data[:, 0], data[:, 1]
        else:
            l, r = data
        n = max(len(l), len(r))
        l = np.pad(l, (0, n - len(l)))
        r = np.pad(r, (0, n - len(r)))
        arr = np.stack([l, r], axis=1)
        ch = 2
    else:
        arr = np.asarray(data)[:, None]
        ch = 1
    if peak is not None and peak > 0.0:
        arr = norm_peak(arr, peak)
    pcm = np.clip(np.round(arr * 32767.0), -32768, 32767).astype("<i2")
    path = os.path.join(OUT_DIR, filename)
    with wave.open(path, "wb") as w:
        w.setnchannels(ch)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return path


# =====================================================================
# 录音素材加载与加工（CC0 采样 → mono float64 @ 44.1 kHz）
# =====================================================================
_SOURCE_PACKS = {
    "interface": "interface-sounds.zip",
    "impact": "impact-sounds.zip",
    "rpg": "rpg-audio.zip",
    "digital": "digital-audio.zip",
    "ui": "ui-audio.zip",
    "oga": "oga.zip",
    "music": "music.zip",
}
_SRC_CACHE = os.path.join(tempfile.gettempdir(), "mute_sound_sources_v2")
_DECODED = {}


def _prepare_sources():
    """把 sound_sources/ 下的压缩包增量解到系统临时目录（只取 .ogg/.wav，跳过 preview 试听片段）"""
    os.makedirs(_SRC_CACHE, exist_ok=True)
    for pack, zname in _SOURCE_PACKS.items():
        d = os.path.join(_SRC_CACHE, pack)
        zpath = os.path.join(SRC_DIR, zname)
        if not os.path.exists(zpath):
            raise FileNotFoundError("缺少录音源压缩包（应在 scripts/sound_sources/）：" + zname)
        os.makedirs(d, exist_ok=True)
        with zipfile.ZipFile(zpath) as z:
            for info in z.infolist():
                base = os.path.basename(info.filename)
                low = base.lower()
                if not low.endswith((".ogg", ".wav", ".mp3", ".flac")) or "preview" in low:
                    continue
                dst = os.path.join(d, base)
                if os.path.exists(dst) and os.path.getsize(dst) == info.file_size:
                    continue
                with open(dst, "wb") as f:
                    f.write(z.read(info))


def raw(pack, fname):
    """解码一个录音源文件 → mono float64 @ 44100 Hz（结果缓存复用）"""
    _prepare_sources()
    key = pack + "/" + fname
    if key in _DECODED:
        return _DECODED[key]
    path = os.path.join(_SRC_CACHE, pack, fname)
    if not os.path.exists(path):
        raise FileNotFoundError("找不到录音源：" + key)
    proc = subprocess.run([_FFMPEG, "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                          capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError("ffmpeg 解码失败 " + key + ": " + proc.stderr.decode("utf-8", "ignore")[:200])
    x = np.frombuffer(proc.stdout, dtype="<f4").astype(np.float64)
    _DECODED[key] = x
    return x


def raw_stereo(pack, fname):
    """解码一个立体声录音源文件 → (n, 2) float64 @ 44100 Hz（结果缓存复用）"""
    _prepare_sources()
    key = "st|" + pack + "/" + fname
    if key in _DECODED:
        return _DECODED[key]
    path = os.path.join(_SRC_CACHE, pack, fname)
    if not os.path.exists(path):
        raise FileNotFoundError("找不到录音源：" + key)
    proc = subprocess.run([_FFMPEG, "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"],
                          capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError("ffmpeg 解码失败 " + key + ": " + proc.stderr.decode("utf-8", "ignore")[:200])
    x = np.frombuffer(proc.stdout, dtype="<f4").astype(np.float64).reshape(-1, 2).copy()
    _DECODED[key] = x
    return x


def cut(x, start=0.0, dur=None, fin=0.004, fout=0.03):
    """截取 [start, start+dur) 并做首尾淡入淡出"""
    i0 = max(0, int(round(start * SR)))
    i1 = len(x) if dur is None else min(len(x), i0 + nsamp(dur))
    return fade(x[i0:i1], fin, fout)


def S(pack, fname, start=0.0, dur=None, fin=0.004, fout=0.03):
    """取一段录音并归一化到 0.87 峰值，后续叠加时的增益才可预期"""
    return norm_peak(cut(raw(pack, fname), start, dur, fin, fout), 0.87)


def pitched(x, semitones):
    """变速变调（重采样，半音为单位；+12 = 快一倍 / 高八度，时长减半）"""
    r = 2.0 ** (semitones / 12.0)
    n = max(2, int(round(len(x) / r)))
    out = np.interp(np.arange(n) * r, np.arange(len(x)), x)
    return out


def put(buf, sig, t0=0.0, gain=1.0):
    """把一段信号叠加到缓冲区 t0 秒处（超出部分裁掉）"""
    i0 = int(round(t0 * SR))
    if i0 >= len(buf) or len(sig) == 0:
        return
    seg = sig[:len(buf) - i0]
    buf[i0:i0 + len(seg)] += seg * gain


def make_loop(x, dur, xf=0.45):
    """环形无缝：把开头 xf 秒与 x[dur:dur+xf] 做等功率交叉淡化，保证 out[-1] → out[0] 连续"""
    n = nsamp(dur)
    m = nsamp(xf)
    if len(x) < n + m:
        reps = int(math.ceil((n + m) / max(len(x), 1))) + 1
        x = np.tile(x, reps)
    out = x[:n].copy()
    th = np.linspace(0.0, math.pi * 0.5, m)
    out[:m] = x[:m] * np.sin(th) + x[n:n + m] * np.cos(th)
    return out


def swell(x, attack=0.05, release=0.2, power=1.0):
    """给一段信号套上「缓起 → 缓落」的包络（用于气流 / 风声 / 嘶声）"""
    n = len(x)
    t = np.arange(n) / SR
    a = np.clip(t / max(attack, 1e-4), 0.0, 1.0)
    r = np.clip((n / SR - t) / max(release, 1e-4), 0.0, 1.0)
    return x * (a * r) ** power


def _oga_fire():
    """优先用 29 s 壁炉录音 fire.wav（若存在且可解码），否则退回 2.87 s 篝火录音 fire-1.wav"""
    try:
        f = raw("oga", "fire.wav")
        if len(f) > nsamp(6.0):
            return f, "fire.wav"
    except Exception:
        pass
    return raw("oga", "fire-1.wav"), "fire-1.wav"


# =====================================================================
# 一、电视音效（启动页「桌上的电视」· 源：Kenney 录音）
# =====================================================================
def _tv_speaker(y, peak=0.70):
    """小电视喇叭：带通 220..5200 Hz + 轻微饱和 + 淡入淡出"""
    y = filt(y, lo=220, hi=5200, order=1)
    y = np.tanh(y * 1.4) / 1.4
    return fade(y, 0.003, 0.05)


def gen_tv_boot():
    """开机：开关继电器咔哒 + 消磁闷响 + 行扫描起振 + 雪花嘶声涌起"""
    dur = 0.95
    buf = np.zeros(nsamp(dur))
    put(buf, pitched(S("ui", "switch12.ogg", 0, 0.07, 0.0005, 0.02), -4.0), 0.0, 0.95)
    put(buf, S("rpg", "metalLatch.ogg", 0, 0.12, 0.001, 0.04), 0.006, 0.32)
    put(buf, pitched(S("impact", "impactSoft_heavy_002.ogg", 0, 0.6, 0.004, 0.18), -8.0, ), 0.012, 0.9)
    put(buf, pitched(S("digital", "powerUp12.ogg", 0, 0.75, 0.01, 0.22), -5.0), 0.03, 0.42)
    hiss = S("interface", "scratch_005.ogg", 0, 0.325, 0.002, 0.05)
    hiss = np.concatenate([pitched(hiss, 3.5), pitched(hiss, 5.0)])[:nsamp(0.52)]
    hiss = filt(hiss, lo=600, hi=6800, order=1)
    th = np.arange(len(hiss)) / SR
    hiss *= np.clip((th - 0.04) / 0.42, 0.0, 1.0) ** 1.5
    put(buf, fade(hiss, 0.02, 0.05), 0.42, 0.5)
    return fade(filt(buf, lo=45, hi=7500, order=1), 0.001, 0.08)


def gen_tv_off():
    """待机：开关咔哒 + 啸叫 / 音调下坠 + 余辉闷响 + 收尾嘶声"""
    dur = 0.62
    buf = np.zeros(nsamp(dur))
    put(buf, pitched(S("ui", "switch13.ogg", 0, 0.06, 0.0005, 0.02), -3.0), 0.0, 0.95)
    put(buf, pitched(S("digital", "lowDown.ogg", 0, 0.70, 0.004, 0.28), 9.0), 0.01, 0.55)
    put(buf, pitched(S("digital", "phaserDown2.ogg", 0, 0.31, 0.002, 0.16), 6.0), 0.0, 0.38)
    put(buf, pitched(S("impact", "impactSoft_heavy_001.ogg", 0, 0.5, 0.004, 0.2), -9.0), 0.015, 0.8)
    tail = S("interface", "scratch_004.ogg", 0, 0.30, 0.003, 0.02)
    tail *= np.exp(-np.arange(len(tail)) / SR / 0.07)
    put(buf, filt(tail, lo=500, hi=5200, order=1), 0.03, 0.32)
    return fade(filt(buf, lo=40, hi=7500, order=1), 0.001, 0.08)


def gen_tv_static_loop():
    """雪花底噪循环（2.0 s 无缝）：真实无线电静电录音 + 刮擦噪声颗粒，环形交叉淡化"""
    dur = 2.0
    parts = []
    for fn in ("spaceTrash1.ogg", "spaceTrash2.ogg", "spaceTrash3.ogg", "spaceTrash4.ogg"):
        parts.append(S("digital", fn, 0.05, 1.40, 0.03, 0.08))
    bed = np.concatenate(parts)          # ≈5.6 s
    scr = np.concatenate([S("interface", "scratch_004.ogg", 0, 0.325, 0.005, 0.02),
                          S("interface", "scratch_005.ogg", 0, 0.325, 0.005, 0.02)])
    grain = np.tile(scr, 10)
    grain = filt(grain, lo=1400, hi=6500, order=1)
    m = min(len(bed), len(grain))
    mix = bed[:m] * 0.86 + grain[:m] * 0.26
    y = make_loop(mix, dur, xf=0.5)
    y = np.tanh(y * 1.35) / 1.35
    return norm_peak(y, 0.82)


def gen_tv_glitch():
    """花屏：把录音里的 glitch / error / 电子音碎切成 10~45 ms 小块随机拼接，末尾一记滑落掐断"""
    dur = 0.40
    n = nsamp(dur)
    rng = rng_of(104)
    y = np.zeros(n)
    bursts = [raw("interface", f) for f in ("glitch_001.ogg", "glitch_002.ogg", "glitch_003.ogg", "glitch_004.ogg",
                                             "error_007.ogg", "error_004.ogg", "error_008.ogg", "scratch_001.ogg")]
    tones = [raw("digital", f) for f in ("phaserDown2.ogg", "phaseJump2.ogg", "zap1.ogg", "spaceTrash5.ogg", "powerUp6.ogg")]
    lim = int(0.33 * SR)
    pos = 0
    while pos < lim:
        seg_len = int(rng.integers(int(0.010 * SR), int(0.045 * SR)))
        seg_len = min(seg_len, lim - pos)
        src = bursts[int(rng.integers(0, len(bursts)))] if rng.random() < 0.62 else tones[int(rng.integers(0, len(tones)))]
        st0 = int(rng.integers(0, max(1, len(src) - seg_len)))
        seg = src[st0:st0 + seg_len].copy()
        if rng.random() < 0.45:
            seg = seg[::-1].copy()
        w = np.ones(len(seg))
        k = max(1, int(0.0015 * SR))
        w[:k] = np.linspace(0, 1, k)
        w[-k:] = np.linspace(1, 0, k)
        y[pos:pos + len(seg)] += seg * w * float(rng.uniform(0.55, 1.0))
        pos += len(seg)
    tail = pitched(S("digital", "phaserDown2.ogg", 0, 0.25, 0.002, 0.08), -5.0)
    k0 = int(0.31 * SR)
    mm = min(len(tail), n - k0)
    y[k0:k0 + mm] += tail[:mm] * 0.75
    y = np.tanh(y * 1.5) / 1.5
    return fade(y, 0.002, 0.015)


def gen_tv_tune():
    """手动换台：旋钮定位「哒」+ 0.24 s 雪花带通扫动 + 锁台两声轻「嘀嗒」"""
    dur = 0.30
    buf = np.zeros(nsamp(dur))
    put(buf, pitched(S("ui", "switch13.ogg", 0, 0.05, 0.0005, 0.02), -2.0), 0.0, 0.9)
    nb = S("interface", "scratch_005.ogg", 0, 0.325, 0.002, 0.03)
    nb = np.concatenate([pitched(nb, 0.0), pitched(nb, 2.0)])[:nsamp(0.27)]
    t = np.arange(len(nb)) / SR
    b_lo = filt(nb, lo=180, hi=1300, order=1)
    b_mid = filt(nb, lo=500, hi=3200, order=1)
    b_hi = filt(nb, lo=1300, hi=7500, order=1)
    w_lo = np.clip((0.24 - t) / 0.20, 0.0, 1.0) * 0.75
    w_hi = np.clip((t - 0.05) / 0.10, 0.0, 1.0) * np.clip((0.24 - t) / 0.05, 0.0, 1.0)
    w_mid = np.clip(1.0 - w_lo - w_hi, 0.0, 1.0)
    stat = b_lo * w_lo + b_mid * w_mid + b_hi * w_hi * 1.2
    env = np.clip(t / 0.008, 0, 1) * np.clip((0.235 - t) / 0.03, 0, 1)
    put(buf, fade(stat * env, 0.002, 0.02), 0.005, 1.15)
    put(buf, pitched(S("interface", "tick_002.ogg", 0, 0.05, 0.0005, 0.015), -2.0), 0.225, 0.7)
    put(buf, pitched(S("interface", "tick_004.ogg", 0, 0.06, 0.0005, 0.015), 0.0), 0.246, 0.42)
    return fade(buf, 0.001, 0.02)


def gen_tv_signal():
    """拨天线：金属轻碰「嗒」+ 真实静电 / 刮擦录音做 17 Hz 摇摆的沙沙声"""
    dur = 0.48
    buf = np.zeros(nsamp(dur))
    put(buf, pitched(S("impact", "impactMetal_light_004.ogg", 0, 0.21, 0.001, 0.06), 4.0), 0.0, 0.85)
    put(buf, S("rpg", "metalClick.ogg", 0.02, 0.16, 0.002, 0.08), 0.0, 0.5)
    st = filt(S("digital", "spaceTrash2.ogg", 0.10, 0.42, 0.010, 0.10), lo=380, hi=5200, order=1)
    st2 = filt(S("interface", "scratch_005.ogg", 0, 0.325, 0.01, 0.05), lo=600, hi=4500, order=1)
    t = np.arange(len(st)) / SR
    wob = 0.30 + 0.70 * (0.5 + 0.5 * np.sin(TWO_PI * 17.0 * t + 0.3))
    env = np.clip(t / 0.012, 0, 1) * np.clip((0.40 - t) / 0.12, 0, 1) ** 1.3
    put(buf, st * wob * env, 0.02, 1.2)
    m2 = min(len(st2), len(env))
    put(buf, st2[:m2] * wob[:m2] * env[:m2], 0.02, 0.45)
    return fade(buf, 0.001, 0.03)


def gen_tv_knob():
    """旋钮定位两声「嗒嗒」：两枚真实开关录音"""
    dur = 0.10
    buf = np.zeros(nsamp(dur))
    put(buf, pitched(S("ui", "switch13.ogg", 0, 0.05, 0.0005, 0.015), 2.0), 0.0, 0.95)
    put(buf, pitched(S("ui", "switch14.ogg", 0, 0.06, 0.0005, 0.015), 1.0), 0.030, 0.72)
    return fade(buf, 0.0008, 0.02)


def gen_tv_ident_title():
    """CH 05 未刊电视 · 台标：真实钟铃录音移调成三音上行 + 玻璃余韵"""
    dur = 1.10
    buf = np.zeros(nsamp(dur))
    bell = "impactBell_heavy_004.ogg"
    for tp, st, g in ((0.0, 0.0, 0.50), (0.14, 4.0, 0.46), (0.28, 7.0, 0.52), (0.42, 12.0, 0.28)):
        put(buf, pitched(S("impact", bell, 0, 0.29, 0.002, 0.14), st), tp, g)
    put(buf, pitched(S("interface", "glass_004.ogg", 0, 0.70, 0.02, 0.35), -5.0), 0.0, 0.26)
    return _tv_speaker(buf)


def gen_tv_ident_news():
    """CH 01 未刊新闻 · 片头：拨弦下行三音 + 电传打字连击"""
    dur = 0.92
    buf = np.zeros(nsamp(dur))
    for tp, st, g in ((0.0, 4.0, 0.72), (0.17, 1.0, 0.66), (0.34, -3.0, 0.52)):
        put(buf, pitched(S("interface", "pluck_001.ogg", 0, 0.10, 0.001, 0.05), st), tp, g)
    ticks = [raw("interface", f) for f in ("click_002.ogg", "click_004.ogg", "tick_002.ogg", "tick_004.ogg", "click_003.ogg")]
    for i in range(11):
        put(buf, norm_peak(cut(ticks[i % len(ticks)], 0, 0.03, 0.0005, 0.008), 0.87), 0.03 + i * 0.031, 0.30)
    return _tv_speaker(buf)


def gen_tv_ident_weather():
    """CH 02 天气预报 · 片头：拨弦上行琶音 + 真实微风"""
    dur = 0.98
    buf = np.zeros(nsamp(dur))
    pl = "pluck_002.ogg"
    for tp, st, g in ((0.0, 3.0, 0.50), (0.075, 5.0, 0.48), (0.15, 8.0, 0.50), (0.225, 12.0, 0.52), (0.30, 15.0, 0.56)):
        put(buf, pitched(S("interface", pl, 0, 0.16, 0.001, 0.08), st), tp, g)
    wind = swell(filt(S("oga", "wind2.wav", 3.0, 0.9, 0.05, 0.3), lo=500, hi=2600, order=1), 0.25, 0.45)
    put(buf, wind, 0.02, 0.34)
    return _tv_speaker(buf)


def gen_tv_ident_ad():
    """CH 03 广告时间 · 片头：蹦跳拨弦小调 + 水滴气泡 + 硬币亮晶晶"""
    dur = 1.02
    buf = np.zeros(nsamp(dur))
    seq = ((3.0, 0.00, 0.52), (7.0, 0.11, 0.48), (10.0, 0.22, 0.50), (7.0, 0.33, 0.42),
           (10.0, 0.46, 0.46), (15.0, 0.57, 0.54), (10.0, 0.73, 0.46))
    for st, tp, g in seq:
        put(buf, pitched(S("interface", "pluck_001.ogg", 0, 0.10, 0.001, 0.04), st), tp, g)
    for tp, st, g in ((0.02, 7.0, 0.40), (0.66, 9.0, 0.38)):
        put(buf, pitched(S("interface", "drop_002.ogg", 0, 0.19, 0.002, 0.03), st), tp, g)
    put(buf, pitched(S("rpg", "handleCoins2.ogg", 0, 0.33, 0.002, 0.12), 4.0), 0.42, 0.26)
    return _tv_speaker(buf)


def gen_tv_ident_anime():
    """CH 04 动画剧场 · 片头：玻璃铃录音移调成八音盒琶音"""
    dur = 0.98
    buf = np.zeros(nsamp(dur))
    src = "glass_003.ogg"
    seq = ((5.0, 0.00, 0.50), (9.0, 0.08, 0.45), (12.0, 0.16, 0.50), (14.0, 0.24, 0.42), (12.0, 0.32, 0.40),
           (9.0, 0.40, 0.38), (7.0, 0.48, 0.40), (5.0, 0.58, 0.45))
    for st, tp, g in seq:
        put(buf, pitched(S("interface", src, 0, 0.30, 0.001, 0.12), st), tp, g)
    put(buf, pitched(S("interface", "glass_004.ogg", 0, 0.70, 0.02, 0.30), -3.0), 0.0, 0.22)
    return _tv_speaker(buf)


def gen_tv_ident_bars():
    """CH 00 信号测试 · 片头：录音测试音（digital/tone1）+ 开关咔"""
    dur = 0.62
    buf = np.zeros(nsamp(dur))
    put(buf, S("digital", "tone1.ogg", 0.02, 0.56, 0.012, 0.025), 0.0, 0.92)
    put(buf, S("ui", "switch12.ogg", 0, 0.06, 0.0005, 0.015), 0.0, 0.5)
    return _tv_speaker(buf, peak=0.55)


# =====================================================================
# 二、进入过场（点击开始：花屏 0.38 → 黑屏 0.22 → 推镜 1.15 → 淡开 0.35）
# =====================================================================
def gen_enter_black():
    """黑屏瞬间：开关切断 + 重击降调闷响 + 低音下坠"""
    dur = 0.34
    buf = np.zeros(nsamp(dur))
    put(buf, pitched(S("ui", "switch13.ogg", 0, 0.05, 0.0005, 0.02), -3.0), 0.0, 0.85)
    put(buf, pitched(S("impact", "impactSoft_heavy_003.ogg", 0, 0.50, 0.004, 0.2), -7.0), 0.01, 0.95)
    put(buf, pitched(S("digital", "lowDown.ogg", 0, 0.45, 0.005, 0.25), 5.0), 0.0, 0.42)
    return fade(filt(buf, lo=40, hi=5500, order=1), 0.001, 0.06)


def gen_enter_riser():
    """推镜 1.15 s：真实风声渐强上升 + 电子上行音，1.15 s 处落地一记暖「咚」+ 钟铃"""
    dur = 1.70
    buf = np.zeros(nsamp(dur))
    wnd = raw("oga", "wind1.wav")
    seg = wnd[int(12.0 * SR): int(12.0 * SR) + nsamp(1.0)]
    seg = pitched(np.concatenate([seg, seg]), 4.0)[:nsamp(1.15)]
    seg = norm_peak(filt(seg, lo=180, hi=6500, order=1), 0.87)
    p = np.linspace(0.0, 1.0, len(seg))
    put(buf, seg * (p ** 1.7), 0.0, 0.62)
    put(buf, S("digital", "phaserUp3.ogg", 0, 0.55, 0.02, 0.12), 0.62, 0.26)
    put(buf, pitched(S("impact", "impactSoft_heavy_000.ogg", 0, 0.45, 0.004, 0.22), -10.0), 1.15, 0.92)
    put(buf, pitched(S("impact", "impactBell_heavy_004.ogg", 0, 0.29, 0.002, 0.16), 5.0), 1.15, 0.36)
    put(buf, pitched(S("interface", "glass_004.ogg", 0, 0.70, 0.01, 0.40), 2.0), 1.15, 0.22)
    return fade(buf, 0.02, 0.08)


# =====================================================================
# 三、界面音效（源：Kenney Interface Sounds 录音）
# =====================================================================
def gen_ui_click():
    return fade(filt(S("interface", "click_001.ogg", 0, 0.10, 0.0008, 0.02), lo=120, hi=9000, order=1), 0.0008, 0.02)


def gen_ui_toggle():
    return fade(S("interface", "toggle_001.ogg", 0, 0.16, 0.001, 0.03), 0.001, 0.03)


def gen_ui_open():
    return fade(S("interface", "open_002.ogg", 0, 0.26, 0.002, 0.05), 0.002, 0.05)


def gen_ui_close():
    return fade(S("interface", "close_002.ogg", 0, 0.22, 0.002, 0.05), 0.002, 0.05)


def gen_ui_init():
    """初始化确认：真实「确认」提示音 + 刮擦「唰」"""
    dur = 0.62
    buf = np.zeros(nsamp(dur))
    put(buf, S("interface", "confirmation_002.ogg", 0, 0.56, 0.002, 0.08), 0.0, 0.88)
    put(buf, pitched(S("interface", "scratch_004.ogg", 0, 0.25, 0.01, 0.15), 5.0), 0.02, 0.30)
    return fade(buf, 0.002, 0.06)


# =====================================================================
# 四、桌面小物（源：Kenney Impact / RPG / Interface 录音）
# =====================================================================
def gen_fx_milk():
    """草莓牛奶：纸盒「啵」+ 四连水滴「咕嘟」+ 吸管呼噜（全部为水滴 / 布料 / 刮擦录音变调）"""
    dur = 1.0
    buf = np.zeros(nsamp(dur))
    put(buf, pitched(S("interface", "drop_001.ogg", 0, 0.13, 0.002, 0.03), 5.0), 0.0, 0.55)
    put(buf, filt(S("rpg", "cloth2.ogg", 0, 0.30, 0.02, 0.1), lo=300, hi=3500, order=1), 0.0, 0.20)
    for i, tp in enumerate((0.07, 0.25, 0.43, 0.60)):
        g = pitched(S("interface", "drop_002.ogg", 0, 0.19, 0.002, 0.04), -5.0 + i * 1.5)
        put(buf, g, tp, 0.62 + 0.06 * i)
        put(buf, pitched(S("interface", "drop_003.ogg", 0, 0.19, 0.002, 0.04), 4.0 + i * 2.0), tp + 0.055, 0.22)
    slurp = swell(filt(S("interface", "scratch_005.ogg", 0, 0.325, 0.01, 0.1), lo=700, hi=2400, order=1), 0.08, 0.12)
    put(buf, slurp, 0.66, 0.16)
    return fade(buf, 0.001, 0.05)


def gen_fx_mug():
    """马克杯：陶瓷杯「叮」（玻璃/玻璃杯录音）+ 顿杯软击 + 真实风声做蒸汽「呼——」"""
    dur = 1.15
    buf = np.zeros(nsamp(dur))
    put(buf, S("impact", "impactGlass_light_002.ogg", 0, 0.23, 0.001, 0.06), 0.0, 0.62)
    put(buf, S("impact", "impactGlass_medium_001.ogg", 0, 0.54, 0.001, 0.2), 0.02, 0.34)
    put(buf, pitched(S("impact", "impactGlass_light_003.ogg", 0, 0.211, 0.001, 0.06), 2.0), 0.30, 0.30)
    put(buf, pitched(S("impact", "impactSoft_medium_003.ogg", 0, 0.14, 0.002, 0.04), -3.0), 0.0, 0.42)
    steam = swell(filt(S("oga", "wind2.wav", 8.0, 0.9, 0.05, 0.4), lo=900, hi=3600, order=1), 0.12, 0.45)
    put(buf, steam, 0.10, 0.30)
    return fade(buf, 0.001, 0.10)


def gen_fx_paper():
    """稿纸堆：两段真实翻书 / 翻页录音 + 纸页轻擦"""
    dur = 0.64
    buf = np.zeros(nsamp(dur))
    put(buf, S("rpg", "bookFlip1.ogg", 0, 0.36, 0.005, 0.10), 0.0, 0.85)
    put(buf, pitched(S("rpg", "bookFlip2.ogg", 0, 0.40, 0.02, 0.12), 1.0), 0.24, 0.55)
    put(buf, swell(filt(S("interface", "scratch_003.ogg", 0, 0.123, 0.004, 0.03), lo=1200, hi=6000, order=1), 0.01, 0.06), 0.21, 0.30)
    return fade(buf, 0.002, 0.05)


def gen_fx_cup():
    """笔筒：木筒一晃 + 三支铅笔错峰弹出（轻击录音变调）+ 落回 + 硬币般的笔杆碰响"""
    dur = 0.85
    buf = np.zeros(nsamp(dur))
    put(buf, pitched(S("impact", "impactWood_medium_000.ogg", 0, 0.30, 0.002, 0.1), -2.0), 0.0, 0.55)
    for i, tp in enumerate((0.025, 0.065, 0.105)):
        put(buf, pitched(S("impact", "impactGeneric_light_00%d.ogg" % i, 0, 0.16, 0.001, 0.04), 3.0 + i * 1.5), tp, 0.58 + i * 0.04)
    put(buf, pitched(S("rpg", "handleCoins2.ogg", 0, 0.30, 0.004, 0.12), 3.0), 0.06, 0.26)
    for i, tp in enumerate((0.325, 0.365, 0.405)):
        put(buf, pitched(S("impact", "impactWood_light_00%d.ogg" % (i + 1), 0, 0.22, 0.002, 0.08), 3.0 + i * 1.5), tp, 0.30)
    put(buf, pitched(S("impact", "impactWood_light_004.ogg", 0, 0.22, 0.002, 0.08), -4.0), 0.52, 0.42)
    return fade(buf, 0.001, 0.06)


def gen_fx_book():
    """书堆：三本依次落地（bookPlace 录音变调）+ 软击闷响 + 第二轮落回 + 翻页"""
    dur = 0.80
    buf = np.zeros(nsamp(dur))
    for i, (tp, fn, st, g) in enumerate(((0.0, "bookPlace1.ogg", 0.0, 0.70), (0.05, "bookPlace2.ogg", 1.0, 0.80), (0.10, "bookPlace3.ogg", 2.0, 0.92))):
        put(buf, pitched(S("rpg", fn, 0, 0.30, 0.001, 0.08), st), tp, g)
        put(buf, pitched(S("impact", "impactSoft_medium_00%d.ogg" % i, 0, 0.14, 0.002, 0.04), -5.0), tp, 0.34)
    put(buf, pitched(S("rpg", "bookPlace2.ogg", 0, 0.30, 0.001, 0.08), 2.0), 0.26, 0.42)
    put(buf, pitched(S("rpg", "bookPlace3.ogg", 0, 0.28, 0.001, 0.08), 3.0), 0.31, 0.36)
    put(buf, pitched(S("rpg", "bookPlace1.ogg", 0, 0.28, 0.001, 0.08), 4.0), 0.36, 0.48)
    put(buf, S("rpg", "bookFlip3.ogg", 0, 0.23, 0.004, 0.08), 0.30, 0.30)
    return fade(buf, 0.001, 0.06)


def gen_fx_pencil():
    """铅笔：真实刮擦录音升调做翻转「咻」+ 木面轻落「嗒」"""
    dur = 0.58
    buf = np.zeros(nsamp(dur))
    sw = S("interface", "scratch_004.ogg", 0, 0.325, 0.002, 0.06)
    sw = np.concatenate([pitched(sw, 2.0), pitched(sw, 6.0)])[:nsamp(0.42)]
    sw = filt(sw, lo=500, hi=4800, order=1)
    tt_ = np.arange(len(sw)) / SR
    sw *= np.sin(np.clip(tt_ / 0.42, 0.0, 1.0) * math.pi) ** 1.3
    put(buf, fade(sw, 0.01, 0.03), 0.0, 0.62)
    put(buf, pitched(S("impact", "impactWood_light_003.ogg", 0, 0.22, 0.001, 0.08), 5.0), 0.43, 0.62)
    put(buf, pitched(S("rpg", "bookPlace3.ogg", 0, 0.26, 0.001, 0.08), 3.0), 0.435, 0.30)
    return fade(buf, 0.002, 0.05)


def gen_fx_pot():
    """小盆栽：木头吱呀当「压扁回弹」+ 水滴「啵」开花 + 玻璃铃三连亮晶晶"""
    dur = 0.95
    buf = np.zeros(nsamp(dur))
    put(buf, pitched(S("rpg", "creak3.ogg", 0, 0.338, 0.004, 0.1), -3.0), 0.0, 0.58)
    put(buf, pitched(S("interface", "drop_002.ogg", 0, 0.19, 0.002, 0.04), 6.0), 0.12, 0.55)
    for tp, st, g in ((0.14, 7.0, 0.36), (0.21, 10.0, 0.32), (0.28, 15.0, 0.30), (0.36, 12.0, 0.24)):
        put(buf, pitched(S("interface", "glass_003.ogg", 0, 0.30, 0.001, 0.12), st), tp, g)
    return fade(buf, 0.002, 0.08)


def gen_fx_drawer():
    """抽屉：木轨吱呀拉出 → 木重击限位「咚」→ 吱呀弹回 → 木击 + 金属锁扣关严「嗒」"""
    dur = 0.74
    buf = np.zeros(nsamp(dur))
    out_slide = swell(filt(S("rpg", "creak2.ogg", 0.05, 0.24, 0.03, 0.03), lo=200, hi=3600, order=1), 0.04, 0.03)
    put(buf, out_slide, 0.0, 0.60)
    put(buf, pitched(S("impact", "impactWood_heavy_001.ogg", 0, 0.30, 0.002, 0.1), -3.0), 0.17, 0.72)
    put(buf, pitched(S("impact", "impactSoft_medium_002.ogg", 0, 0.14, 0.002, 0.04), -3.0), 0.17, 0.45)
    in_slide = swell(filt(S("rpg", "creak1.ogg", 0.05, 0.26, 0.04, 0.03), lo=220, hi=3200, order=1), 0.04, 0.04)
    put(buf, pitched(in_slide, 2.0), 0.27, 0.48)
    put(buf, pitched(S("impact", "impactWood_heavy_002.ogg", 0, 0.30, 0.002, 0.1), -2.0), 0.50, 0.82)
    put(buf, S("rpg", "metalLatch.ogg", 0, 0.14, 0.001, 0.04), 0.505, 0.42)
    put(buf, pitched(S("ui", "switch12.ogg", 0, 0.05, 0.0005, 0.015), 2.0), 0.535, 0.22)
    put(buf, pitched(S("ui", "switch14.ogg", 0, 0.05, 0.0005, 0.015), 1.0), 0.565, 0.20)
    return fade(buf, 0.001, 0.06)


# =====================================================================
# 五、试玩场：脚步 / 起跳 / 落地 / 提灯 / 夜风（源：Kenney 脚步 + OGA 环境录音）
# =====================================================================
def gen_step_walk(i):
    """行走脚步：impact-sounds 的 carpet 脚步录音（0~3 号），轻软贴合纸面 / 桌面"""
    fn = ("footstep_carpet_000.ogg", "footstep_carpet_001.ogg", "footstep_carpet_002.ogg", "footstep_carpet_003.ogg")[i]
    x = S("impact", fn, 0.0, 0.175, 0.002, 0.045)
    x = filt(x, lo=70, hi=5200, order=1)
    return fade(x, 0.0015, 0.04)


def gen_step_run(i):
    """奔跑脚步：impact-sounds 的 wood 脚步录音（1~4 号），重一点、略降调"""
    fn = ("footstep_wood_001.ogg", "footstep_wood_002.ogg", "footstep_wood_003.ogg", "footstep_wood_004.ogg")[i]
    x = S("impact", fn, 0.0, 0.21, 0.001, 0.05)
    x = pitched(filt(x, lo=55, hi=4800, order=1), (-2.0, -1.0, -2.5, -1.5)[i])
    return fade(x, 0.001, 0.06)


def gen_jump():
    """起跳：衣料摩擦（cloth 录音）+ 轻推地面（脚步录音升调）"""
    dur = 0.28
    buf = np.zeros(nsamp(dur))
    put(buf, filt(S("rpg", "cloth2.ogg", 0, 0.27, 0.012, 0.12), lo=250, hi=5200, order=1), 0.0, 0.85)
    put(buf, pitched(S("impact", "footstep_carpet_001.ogg", 0, 0.15, 0.002, 0.05), 4.0), 0.0, 0.40)
    return fade(buf, 0.004, 0.05)


def gen_land():
    """落地：软质重击降调「咚」+ 木面脚步录音做鞋底摩擦"""
    dur = 0.36
    buf = np.zeros(nsamp(dur))
    put(buf, pitched(S("impact", "impactSoft_heavy_000.ogg", 0, 0.46, 0.003, 0.22), -6.0), 0.0, 0.95)
    put(buf, filt(pitched(S("impact", "footstep_wood_001.ogg", 0, 0.24, 0.001, 0.06), -4.0), lo=60, hi=2600, order=1), 0.005, 0.55)
    return fade(buf, 0.001, 0.07)


def gen_lantern_loop():
    """提灯：真实篝火 / 壁炉噼啪录音 → 环形无缝（有壁炉录音 fire.wav 时取 3.0 s，否则取 2.0 s 篝火录音）"""
    fire, which = _oga_fire()
    if which == "fire.wav":
        dur, xf, start = 3.0, 0.5, 6.0
    else:
        dur, xf, start = 2.0, 0.45, 0.02
    n = nsamp(dur) + nsamp(xf)
    seg = fire[int(start * SR): int(start * SR) + n]
    seg = norm_peak(seg, 0.87)
    seg = filt(seg, lo=90, hi=5200, order=1)
    # 加一点低通「热气」厚度（同一段录音低通后叠回，不是外加音源）
    seg = seg + filt(seg, lo=60, hi=240, order=1) * 0.55
    y = make_loop(seg, dur, xf=xf)
    return norm_peak(y, 0.55)


def gen_field_air_loop():
    """试玩场夜风：OGA 60 s 真实风录音（wind1 + wind2）拼接 → 12 s 单声道环形无缝（供 3D 声源用）"""
    dur = 12.0
    w1 = raw("oga", "wind1.wav")
    w2 = raw("oga", "wind2.wav")
    a = w1[int(5.0 * SR): int(5.0 * SR) + nsamp(7.0)]
    b = w2[int(20.0 * SR): int(20.0 * SR) + nsamp(7.0)]
    seg = np.concatenate([a, b])             # 14 s
    seg = norm_peak(seg, 0.87)
    seg = filt(seg, lo=70, hi=4200, order=1)
    seg = seg + filt(seg, lo=50, hi=260, order=1) * 0.6
    y = make_loop(seg, dur, xf=1.0)
    # 环形慢呼吸（整数周期包络，保证无缝）
    t = np.arange(len(y)) / SR
    y *= 0.82 + 0.18 * np.sin(TWO_PI * t / dur * 2.0 + 0.7)
    return norm_peak(y, 0.60)


# =====================================================================
# 六、配乐（程序化作曲 + 合成）
# =====================================================================
def _ep(freq, dur, vel=0.5, bright=1.0):
    """电钢（FM Rhodes 风）"""
    t = tt(dur)
    mod_env = np.exp(-t / 0.55)
    mod = np.sin(TWO_PI * freq * 1.0 * t + 0.4) * (1.05 * bright * mod_env)
    car = np.sin(TWO_PI * freq * t + mod) * np.exp(-t / 1.35)
    # 电钢的「齿音」泛音
    tine = np.sin(TWO_PI * freq * 7.02 * t) * np.exp(-t / 0.035) * 0.07
    h2 = np.sin(TWO_PI * freq * 2.0 * t) * np.exp(-t / 0.4) * 0.12
    env = (1.0 - np.exp(-t / 0.012))
    trem = 1.0 + 0.05 * np.sin(TWO_PI * 4.3 * t)
    return (car + h2 + tine) * env * trem * vel


def _mb(freq, dur, vel=0.5):
    """八音盒 / 钢片琴"""
    t = tt(dur)
    y = np.sin(TWO_PI * freq * t) * np.exp(-t / 0.55)
    y += np.sin(TWO_PI * freq * 2.76 * t + 0.3) * 0.34 * np.exp(-t / 0.16)
    y += np.sin(TWO_PI * freq * 4.1 * t) * 0.14 * np.exp(-t / 0.06)
    return y * (1.0 - np.exp(-t / 0.003)) * vel


def _bass(freq, dur, vel=0.5):
    t = tt(dur)
    y = np.sin(TWO_PI * freq * t)
    y += 0.32 * np.sin(TWO_PI * 2 * freq * t) * np.exp(-t / 0.25)
    y += 0.10 * np.sin(TWO_PI * 3 * freq * t) * np.exp(-t / 0.08)
    return y * (1.0 - np.exp(-t / 0.008)) * np.exp(-t / 0.85) * vel


def _pad(freq, dur, vel=0.3, attack=1.1, release=1.3, rng=None, bright=0.2):
    t = tt(dur)
    rng = rng if rng is not None else rng_of(1)
    y = np.zeros_like(t)
    for det in (-0.0028, 0.0, 0.0031):
        ph = rng.uniform(0.0, TWO_PI)
        f = freq * (1.0 + det)
        y += np.sin(TWO_PI * f * t + ph)
        y += bright * np.sin(TWO_PI * 2 * f * t + ph * 0.7) * 0.35
        y += bright * 0.5 * np.sin(TWO_PI * 3 * f * t + ph * 1.3) * 0.18
    env = np.clip(t / attack, 0, 1) ** 1.4 * np.clip((dur - t) / release, 0, 1) ** 1.4
    trem = 1.0 + 0.05 * np.sin(TWO_PI * 0.23 * t + rng.uniform(0, 6))
    return y * env * trem * vel / 3.0


def _stereo_loop(x, dur, xf):
    """立体声环形无缝：把开头 xf 秒与 x[dur : dur+xf] 做等功率交叉淡化，保证 out[-1] → out[0] 连续"""
    n = nsamp(dur)
    m = nsamp(xf)
    if len(x) < n + m:
        reps = int(math.ceil((n + m) / max(len(x), 1))) + 1
        x = np.concatenate([x] * reps, axis=0)
    out = x[:n].copy()
    th = np.linspace(0.0, math.pi * 0.5, m)
    out[:m] = x[:m] * np.sin(th)[:, None] + x[n:n + m] * np.cos(th)[:, None]
    return out


def _music_loop(pack, fname, dur, xf, start):
    """取一段立体声真实录音 → 去直流 → 等功率环形交叉淡化 → 返回 (n, 2)"""
    x = raw_stereo(pack, fname)
    i0 = nsamp(start)
    seg = x[i0:i0 + nsamp(dur) + nsamp(xf)]
    if len(seg) < nsamp(dur) + nsamp(xf):
        raise RuntimeError("录音长度不足：" + fname)
    y = _stereo_loop(seg, dur, xf)
    return y - np.mean(y, axis=0, keepdims=True)


def gen_bgm_title():
    """主界面配乐「雪落桌边」：Kistol《Snowfall (Looped ver.)》CC0 录音，取 2–43.6 s 做 40.0 s 等功率环形循环"""
    y = _music_loop("music", "snowfall_looped.ogg", 40.0, 1.6, 2.0)
    return norm_rms(y, rms=0.115, peak_limit=0.86)


def gen_bgm_field():
    """试玩场配乐「梦原夜色」：pauliuw《The Field Of Dreams》CC0 录音，取 12–58.4 s 做 44.0 s 等功率环形循环"""
    y = _music_loop("music", "the_field_of_dreams.mp3", 44.0, 2.4, 12.0)
    return norm_rms(y, rms=0.095, peak_limit=0.86)


# =====================================================================
# 注册表：key -> (生成函数, 是否立体声, 峰值目标, 说明)
# =====================================================================
REGISTRY = [
    # —— 电视（录音采样）——
    ("tv_boot", gen_tv_boot, False, 0.9, "电视开机：继电器咔哒 + 消磁闷响 + 行扫描起振 + 雪花嘶声"),
    ("tv_off", gen_tv_off, False, 0.9, "电视待机：咔哒 + 下坠音 + 余辉闷响"),
    ("tv_static_loop", gen_tv_static_loop, False, None, "电视雪花底噪循环（2.0 s 无缝 · 静电录音 + 刮擦颗粒）"),
    ("tv_glitch", gen_tv_glitch, False, 0.88, "花屏：glitch / error 录音碎切随机拼接 + 末尾滑落"),
    ("tv_tune", gen_tv_tune, False, 0.88, "手动换台：定位咔 + 雪花扫动 + 锁台轻响"),
    ("tv_signal", gen_tv_signal, False, 0.88, "拨天线：金属轻碰 + 摇摆静电沙沙"),
    ("tv_knob", gen_tv_knob, False, 0.8, "旋钮定位两声「嗒嗒」"),
    ("tv_ident_title", gen_tv_ident_title, False, None, "CH 05 未刊电视 片头：钟铃三音上行 + 玻璃余韵"),
    ("tv_ident_news", gen_tv_ident_news, False, None, "CH 01 未刊新闻 片头：拨弦下行三音 + 电传打字"),
    ("tv_ident_weather", gen_tv_ident_weather, False, None, "CH 02 天气预报 片头：拨弦上行琶音 + 微风"),
    ("tv_ident_ad", gen_tv_ident_ad, False, None, "CH 03 广告时间 片头：蹦跳拨弦 + 水滴气泡 + 硬币亮晶晶"),
    ("tv_ident_anime", gen_tv_ident_anime, False, None, "CH 04 动画剧场 片头：玻璃铃八音盒琶音"),
    ("tv_ident_bars", gen_tv_ident_bars, False, None, "CH 00 信号测试：录音测试音 + 开关咔"),
    # —— 进入过场 ——
    ("enter_black", gen_enter_black, False, 0.88, "黑屏瞬间：切断 + 闷响"),
    ("enter_riser", gen_enter_riser, False, 0.9, "推镜 1.15 s：真实风声渐强 + 电子上行 + 落地闷咚 / 钟铃"),
    # —— 界面 ——
    ("ui_click", gen_ui_click, False, 0.72, "按钮 / 确认点击（Interface click 录音）"),
    ("ui_toggle", gen_ui_toggle, False, 0.72, "开关切换（Interface toggle 录音）"),
    ("ui_open", gen_ui_open, False, 0.66, "面板 / 暂停界面打开（Interface open 录音）"),
    ("ui_close", gen_ui_close, False, 0.66, "面板 / 暂停界面关闭（Interface close 录音）"),
    ("ui_init", gen_ui_init, False, 0.72, "初始化确认：confirmation 录音 + 刮擦唰"),
    # —— 桌面小物 ——
    ("fx_milk", gen_fx_milk, False, 0.85, "草莓牛奶：水滴变调啵 + 四连咕嘟 + 吸管呼噜"),
    ("fx_mug", gen_fx_mug, False, 0.82, "马克杯：玻璃杯叮 + 软击顿杯 + 风声蒸汽"),
    ("fx_paper", gen_fx_paper, False, 0.82, "稿纸堆：真实翻页录音两段 + 纸页轻擦"),
    ("fx_cup", gen_fx_cup, False, 0.85, "笔筒：木筒晃 + 三支铅笔错峰轻击 + 落回"),
    ("fx_book", gen_fx_book, False, 0.88, "书堆：三本落地书声 + 软击闷响 + 落回翻页"),
    ("fx_pencil", gen_fx_pencil, False, 0.8, "铅笔：刮擦录音做翻转咻 + 木面落桌嗒"),
    ("fx_pot", gen_fx_pot, False, 0.85, "小盆栽：木头吱呀回弹 + 水滴开花 + 玻璃铃亮晶晶"),
    ("fx_drawer", gen_fx_drawer, False, 0.85, "抽屉：木轨吱呀拉出 + 木击限位 + 吱呀弹回 + 锁扣关严"),
    # —— 试玩场 ——
    ("step_walk_1", lambda: gen_step_walk(0), False, 0.72, "脚步·走 1（carpet 脚步录音）"),
    ("step_walk_2", lambda: gen_step_walk(1), False, 0.72, "脚步·走 2（carpet 脚步录音）"),
    ("step_walk_3", lambda: gen_step_walk(2), False, 0.72, "脚步·走 3（carpet 脚步录音）"),
    ("step_walk_4", lambda: gen_step_walk(3), False, 0.72, "脚步·走 4（carpet 脚步录音）"),
    ("step_run_1", lambda: gen_step_run(0), False, 0.8, "脚步·跑 1（wood 脚步录音降调）"),
    ("step_run_2", lambda: gen_step_run(1), False, 0.8, "脚步·跑 2（wood 脚步录音降调）"),
    ("step_run_3", lambda: gen_step_run(2), False, 0.8, "脚步·跑 3（wood 脚步录音降调）"),
    ("step_run_4", lambda: gen_step_run(3), False, 0.8, "脚步·跑 4（wood 脚步录音降调）"),
    ("jump", gen_jump, False, 0.72, "起跳：衣料摩擦 + 轻推地面"),
    ("land", gen_land, False, 0.88, "落地：软击降调闷响 + 脚步底部摩擦"),
    ("lantern_loop", gen_lantern_loop, False, None, "提灯火焰噼啪（OGA 篝火 / 壁炉录音 · 环形无缝 · 单声道 3D）"),
    ("field_air_loop", gen_field_air_loop, False, None, "试玩场夜风（OGA 真实风录音 · 12 s 单声道环形无缝 · 3D 声源）"),
    # —— 配乐（CC0 真实录音音乐，等功率环形无缝）——
    ("bgm_title", gen_bgm_title, True, None, "主界面配乐「雪落桌边」：Kistol《Snowfall (Looped ver.)》CC0 录音 · 40.0 s 等功率环形循环"),
    ("bgm_field", gen_bgm_field, True, None, "试玩场配乐「梦原夜色」：pauliuw《The Field Of Dreams》CC0 录音 · 44.0 s 等功率环形循环"),
]


def main():
    args = sys.argv[1:]
    only = None
    if "--only" in args:
        only = set(args[args.index("--only") + 1].split(","))
    if "--list" in args:
        for key, fn, st, peak, desc in REGISTRY:
            print(f"{key:20s} {'stereo' if st else 'mono  '}  {desc}")
        return
    os.makedirs(OUT_DIR, exist_ok=True)
    t_all = time.time()
    rows = []
    total_bytes = 0
    for key, fn, stereo, peak, desc in REGISTRY:
        if only is not None and key not in only:
            continue
        t0 = time.time()
        data = fn()
        path = write_wav(key + ".wav", data, stereo=bool(stereo), peak=peak)
        size = os.path.getsize(path)
        total_bytes += size
        arr = np.asarray(data)
        dur = len(arr) / SR
        if peak is not None and peak > 0.0:
            arr = norm_peak(arr, peak)
        rms = float(np.sqrt(np.mean(arr * arr)))
        pk = float(np.max(np.abs(arr)))
        rows.append((key, dur, size, pk, rms, time.time() - t0, desc))
        print(f"  {key:20s} {dur:6.2f}s  {size/1024:7.1f} KB  peak={pk:.2f} rms={rms:.3f}  ({time.time()-t0:.1f}s)  {desc}")
    print(f"[build_sound_assets] {len(rows)} files → {OUT_DIR}  ({total_bytes/1024/1024:.2f} MB, {time.time()-t_all:.1f}s)")


if __name__ == "__main__":
    main()