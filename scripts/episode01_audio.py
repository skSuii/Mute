# -*- coding: utf-8 -*-
"""《下课铃没响》第 1 集 音频合成（numpy + wave）：65.0s / 48kHz / 立体声
输出：下课铃没响/下课铃没响_第1集_audio.wav
（v4：结尾改为拿起方块怀表→按一下表钮→环境被抽走变黑白(短促下坠+低频 drone)→再按一下→"啵"地回彩+暖钟音）
"""
import os, sys, math, wave, random
sys.path.insert(0, r'C:\Users\14853\Documents\Mute\scripts\_pylib')
import numpy as np

SR = 48000
FPS = 24.0
F_END = 1560
DUR = 65.0
N = int(DUR * SR)
OUT_DIR = r'C:\Users\14853\Documents\Mute\下课铃没响'
OUT_WAV = os.path.join(OUT_DIR, '下课铃没响_第1集_audio.wav')
rng = np.random.default_rng(20261219)

t_all = np.arange(N, dtype=np.float64) / SR


def ft(frame):
    return (frame - 1) / FPS


def smooth(t, a, b):
    x = np.clip((t - a) / max(b - a, 1e-6), 0.0, 1.0)
    return x * x * (3 - 2 * x)


def midi(m):
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


class Mix:
    def __init__(self):
        self.L = np.zeros(N, dtype=np.float64)
        self.R = np.zeros(N, dtype=np.float64)

    def add(self, sig, t0, gain=1.0, pan=0.0):
        i0 = int(round(t0 * SR))
        if i0 >= N:
            return
        if i0 < 0:
            sig = sig[-i0:]
            i0 = 0
        n = min(len(sig), N - i0)
        if n <= 0:
            return
        gl = gain * math.cos((pan + 1) * math.pi / 4)
        gr = gain * math.sin((pan + 1) * math.pi / 4)
        self.L[i0:i0 + n] += sig[:n] * gl
        self.R[i0:i0 + n] += sig[:n] * gr

    def add_stereo(self, l, r, t0=0.0, gain=1.0):
        i0 = max(0, int(round(t0 * SR)))
        n = min(len(l), N - i0)
        self.L[i0:i0 + n] += l[:n] * gain
        self.R[i0:i0 + n] += r[:n] * gain


def bandpass_fft(x, lo, hi, order=4):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1.0 / SR)
    f = np.maximum(f, 1e-3)
    H = 1.0 / (1.0 + (lo / f) ** order) / (1.0 + (f / hi) ** order)
    return np.fft.irfft(X * H, len(x))


def exp_env(t, attack, decay):
    return (1.0 - np.exp(-t / max(attack, 1e-4))) * np.exp(-t / max(decay, 1e-4))


def noise(n):
    return rng.standard_normal(n)


# ============================================================================
# 1. Ambience: rain + room tone
# ============================================================================
print('[audio] ambience...')
bwgate = 1.0 - (smooth(t_all, ft(716) - 0.05, ft(736) + 0.15) - smooth(t_all, ft(925) - 0.08, ft(925) + 0.55))
# v4 second B&W (click #1 -> click #2): rain / room tone gets pulled out too
bwgate = np.clip(bwgate - (smooth(t_all, ft(1457) + 0.02, ft(1464) + 0.10) - smooth(t_all, ft(1506) - 0.05, ft(1506) + 0.30)), 0.0, 1.0)
# slightly lower rain during opening/closing? keep even
rainL = np.zeros(N, dtype=np.float64); rainR = np.zeros(N, dtype=np.float64)
for ch in (0, 1):
    w = noise(N)
    body = bandpass_fft(w, 160, 1400, 2) * 0.55
    hiss = bandpass_fft(noise(N), 1200, 6500, 2) * 0.30
    low = bandpass_fft(noise(N), 60, 240, 2) * 0.35
    x = body + hiss + low
    # slow modulation
    lfo = 0.82 + 0.18 * np.sin(2 * np.pi * (0.07 + 0.02 * ch) * t_all + ch * 1.3)
    x *= lfo
    if ch == 0: rainL = x
    else: rainR = x
# add window droplets (random pings) for texture
dropL = np.zeros(N); dropR = np.zeros(N)
for _ in range(140):
    td = rng.uniform(0.2, 64.0)
    dt = rng.uniform(0.02, 0.05)
    td_arr = np.arange(int(dt * SR)) / SR
    f0 = rng.uniform(900, 3200)
    s = np.sin(2 * np.pi * f0 * td_arr) * np.exp(-td_arr / (dt * 0.28)) * rng.uniform(0.02, 0.07)
    i0 = int(td * SR)
    pan = rng.uniform(-0.8, 0.8)
    gl = math.cos((pan + 1) * math.pi / 4); gr = math.sin((pan + 1) * math.pi / 4)
    n = min(len(s), N - i0)
    dropL[i0:i0 + n] += s[:n] * gl; dropR[i0:i0 + n] += s[:n] * gr
scale_rain = 0.22
rainL = (rainL * scale_rain + dropL) * bwgate
rainR = (rainR * scale_rain + dropR) * bwgate
# room tone hum
hum = (np.sin(2 * np.pi * 50 * t_all) * 0.012 + np.sin(2 * np.pi * 100 * t_all + 0.3) * 0.006 +
       np.sin(2 * np.pi * 150 * t_all + 1.1) * 0.003) * bwgate

mix = Mix()
mix.L += rainL + hum
mix.R += rainR + hum


# ============================================================================
# 2. Instruments
# ============================================================================
def rhodes(freq, dur, amp=1.0, bright=1.0, attack=0.008, decay=None, detune=0.0, pan=0.0, vibrato=0.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    if decay is None:
        decay = dur * 0.55
    f = freq * (1.0 + detune)
    ph = 2 * np.pi * f * t
    if vibrato > 0:
        ph += vibrato * np.sin(2 * np.pi * 4.6 * t) * np.clip(t / 0.15, 0, 1)
    sig = (np.sin(ph) * 1.0 + np.sin(2 * ph + 0.2) * 0.34 * bright * np.exp(-t / (decay * 0.5)) +
           np.sin(3 * ph) * 0.13 * bright * np.exp(-t / (decay * 0.28)) +
           np.sin(4.0 * ph + 0.5) * 0.05 * bright * np.exp(-t / (decay * 0.18)))
    # tine "ping"
    sig += np.sin(2 * np.pi * f * 7.0 * t) * 0.06 * bright * np.exp(-t / 0.035)
    env = (1 - np.exp(-t / attack)) * np.exp(-t / decay)
    # gentle release at the tail
    rel = np.clip((dur - t) / 0.06, 0, 1)
    return sig * env * rel * amp


def pad(freqs, dur, amp=1.0, attack=0.5, release=0.8, bright=0.35):
    n = int(dur * SR)
    t = np.arange(n) / SR
    L = np.zeros(n); R = np.zeros(n)
    for i, f in enumerate(freqs):
        for k, det in enumerate((-0.0025, 0.0025)):
            ph = 2 * np.pi * f * (1 + det) * t + i * 0.9 + k
            sig = np.sin(ph) + 0.28 * bright * np.sin(2 * ph) + 0.10 * bright * np.sin(3 * ph)
            if k == 0: L += sig
            else: R += sig
    env = smooth(t, 0, attack) * (1 - smooth(t, dur - release, dur))
    env *= (1 + 0.05 * np.sin(2 * np.pi * 0.21 * t))
    L = L / max(len(freqs), 1) * env * amp
    R = R / max(len(freqs), 1) * env * amp
    return L, R


def bell(freq, dur, amp=1.0, decay=None, pan=0.0):
    n = int(dur * SR); t = np.arange(n) / SR
    if decay is None: decay = dur * 0.45
    parts = [(1.0, 1.0, 1.0), (2.0, 0.42, 0.6), (2.76, 0.22, 0.35), (4.07, 0.12, 0.22), (5.4, 0.06, 0.15)]
    sig = np.zeros(n)
    for r, a, dscale in parts:
        sig += a * np.sin(2 * np.pi * freq * r * t) * np.exp(-t / (decay * dscale))
    sig *= (1 - np.exp(-t / 0.004)) * np.clip((dur - t) / 0.05, 0, 1)
    return sig * amp


def click(freq, dur, amp=1.0, decay=None, noise_amt=0.5):
    n = int(dur * SR); t = np.arange(n) / SR
    if decay is None: decay = dur * 0.25
    sig = np.sin(2 * np.pi * freq * t) * np.exp(-t / decay)
    sig += noise(n) * noise_amt * np.exp(-t / (decay * 0.45))
    sig *= (1 - np.exp(-t / 0.001)) * np.clip((dur - t) / 0.004, 0, 1)
    return sig * amp


# ============================================================================
# 3. Music
# ============================================================================
print('[audio] music...')
music = Mix()

# --- 3.1 soft intro arpeggio S1-S2 (0.0 - 9.0)
chords_intro = [
    (0.0, 2.4, [50, 53, 57, 60, 64]),      # Dm9
    (2.4, 2.4, [46, 50, 53, 57, 62]),      # Bbmaj9-ish
    (4.8, 2.1, [41, 45, 48, 52, 57]),      # Fmaj7
    (6.9, 2.1, [48, 52, 55, 57, 62]),      # Cadd9
]
for t0, d, notes in chords_intro:
    L, R = pad([midi(m) for m in notes[:4]], d + 0.4, amp=0.075, attack=0.7, release=0.7, bright=0.3)
    music.add_stereo(L, R, t0 - 0.1)
    # arpeggio: 8 notes over chord
    pat = [0, 1, 2, 3, 4, 3, 2, 1]
    for i in range(8):
        tt = t0 + i * d / 8.0
        if tt > 29.7: break
        m = notes[pat[i]] + 12
        s = rhodes(midi(m), 1.6, amp=0.10 if i % 2 else 0.125, bright=0.75, decay=0.9)
        music.add(s, tt, gain=1.0, pan=(-0.35 if i % 2 == 0 else 0.35))

# --- 3.2 S3 tension (9.0 - 13.0) sparse low Rhodes
for tt, m, a in [(9.15, 38, 0.14), (10.0, 45, 0.10), (10.9, 41, 0.10), (11.85, 36, 0.12)]:
    s = rhodes(midi(m), 2.2, amp=a, bright=0.4, decay=1.4)
    music.add(s, tt, pan=-0.1)

# --- 3.3 S4-S6 build (13.0 - 29.75)
chords_mid = [
    (13.0, 2.4, [50, 53, 57, 60, 64], 0.105),
    (15.4, 2.4, [46, 50, 53, 57, 60], 0.105),
    (17.8, 2.3, [43, 46, 50, 53, 58], 0.11),
    (20.1, 2.3, [48, 52, 55, 57, 62], 0.115),
    (22.4, 2.4, [41, 45, 48, 52, 57], 0.115),
    (24.8, 2.4, [45, 48, 52, 55, 60], 0.12),
    (27.2, 2.5, [50, 53, 57, 60, 64], 0.12),
]
for ci, (t0, d, notes, amp) in enumerate(chords_mid):
    L, R = pad([midi(m) for m in notes[:4]], d + 0.35, amp=0.085, attack=0.45, release=0.55, bright=0.4)
    music.add_stereo(L, R, t0 - 0.05)
    pat = [0, 2, 1, 3, 2, 4, 3, 1] if ci % 2 == 0 else [0, 1, 2, 4, 3, 2, 4, 1]
    for i in range(8):
        tt = t0 + i * d / 8.0
        if tt > 29.62: break
        m = notes[pat[i]] + 12
        s = rhodes(midi(m), 1.4, amp=amp * (1.05 if i % 4 == 0 else 0.9), bright=0.9, decay=0.75)
        music.add(s, tt, pan=(-0.4 if i % 2 == 0 else 0.4))
    # soft bass note
    sb = rhodes(midi(notes[0] - 12), 1.9, amp=0.16, bright=0.35, decay=1.3)
    music.add(sb, t0, pan=0.0)

# --- 3.4 return at F925 (38.5) bright sparkle + S10 quirky backing (40.0 - 53.2)
t_ret = ft(925)
for i, m in enumerate([77, 81, 84, 89, 84, 81, 77]):
    music.add(bell(midi(m), 1.4, amp=0.068 if i else 0.10, decay=0.7), t_ret + i * 0.075, pan=-0.5 + i * 0.16)
L, R = pad([midi(53), midi(57), midi(60), midi(64), midi(67)], 3.4, amp=0.11, attack=0.08, release=1.0, bright=0.5)
music.add_stereo(L, R, t_ret, gain=1.0)
for i in range(6):
    tt = t_ret + 0.35 + i * 0.42
    music.add(rhodes(midi([69, 72, 76, 77, 76, 72][i]), 1.0, amp=0.085, bright=1.0, decay=0.55),
              tt, pan=(-0.3 if i % 2 else 0.3))

# quirky scolding backing: staccato bass + muted chords, light and bouncy, 96 bpm grid 0.3125
beat = 0.3125
t_scr0, t_scr1 = ft(961), ft(1279)
prog = [
    ([50, 53, 57], 38), ([46, 50, 53], 34), ([48, 52, 55], 36), ([45, 49, 52], 33),
    ([50, 53, 57], 38), ([43, 46, 50], 31), ([46, 50, 53], 34), ([45, 49, 52], 33),
]
step_i = 0
tt = t_scr0
while tt < t_scr1 - 0.1:
    bar = int((tt - t_scr0) / (beat * 8)) % len(prog)
    chord, bass = prog[bar]
    pos = step_i % 8
    # bass on 1 & 3 (staccato), muted chord plucks on off-beats
    if pos in (0, 4):
        s = rhodes(midi(bass), 0.42, amp=0.17, bright=0.55, decay=0.20, attack=0.004)
        music.add(s, tt, pan=0.0)
    if pos in (2, 3, 6, 7):
        for j, m in enumerate(chord):
            s = rhodes(midi(m + 12), 0.26, amp=0.07, bright=1.15, decay=0.10, attack=0.003)
            music.add(s, tt + j * 0.004, pan=(-0.35 + 0.35 * j))
    if pos == 5 and bar % 2 == 1:
        music.add(click(1800, 0.06, 0.06, decay=0.012), tt, pan=0.25)
    tt += beat / 2.0
    step_i += 1
# gentle resolution 53.25-59.0
for i, m in enumerate([57, 60, 64, 69, 67, 64, 62, 60]):
    music.add(rhodes(midi(m), 2.2, amp=0.10 - i * 0.006, bright=0.55, decay=1.5), ft(1280) + 0.1 + i * 0.52,
              pan=(-0.3 if i % 2 else 0.3))
L, R = pad([midi(50), midi(57), midi(62), midi(65)], 6.2, amp=0.075, attack=1.2, release=1.6, bright=0.3)
music.add_stereo(L, R, ft(1280) + 0.2)

# v4: quiet "huh?" phrase while she inspects the blocky watch (59.7-60.6), then hush for the second B&W
music.add(rhodes(midi(69), 1.6, amp=0.055, bright=0.5, decay=1.2), ft(1434) + 0.05, pan=-0.2)
music.add(rhodes(midi(72), 1.6, amp=0.050, bright=0.5, decay=1.2), ft(1434) + 0.33, pan=0.2)
music.add(rhodes(midi(76), 2.0, amp=0.055, bright=0.45, decay=1.5), ft(1450), pan=0.0)
# outro: after colour snaps back (f1506 = 62.71s) a warm, settled pad + three soft bells to the fade at 65.0
L, R = pad([midi(50), midi(57), midi(64), midi(65), midi(69), midi(76)], 2.9, amp=0.085, attack=0.18, release=1.1, bright=0.42)
music.add_stereo(L, R, ft(1506) - 0.04)
for tt, m, a in [(ft(1506) + 0.06, 81, 0.085), (ft(1506) + 0.38, 76, 0.07), (ft(1506) + 0.72, 74, 0.06)]:
    music.add(bell(midi(m), 1.8, amp=a, decay=1.0), tt, pan=rng.uniform(-0.3, 0.3))

# music swells slightly then ducks during B&W (global envelope)
m_gate = (1.0 - 0.35 * (smooth(t_all, ft(716) - 0.1, ft(718) + 0.1) - smooth(t_all, ft(925) - 0.05, ft(925) + 0.25)))
# hard silence between 29.85 and 38.48 for music
m_sil = 1.0 - (smooth(t_all, ft(716) + 0.05, ft(716) + 0.45) - smooth(t_all, ft(925) - 0.12, ft(925) - 0.0))
# smoother: music fades out by 29.85..30.45, returns at 38.48
m_sil = 1.0 - (smooth(t_all, ft(716) + 0.08, ft(716) + 0.55) - smooth(t_all, ft(925) - 0.1, ft(925) - 0.0))
# v4: music also hushes during the second B&W (click #1 f1457 -> colour f1506)
m_sil2 = 1.0 - (smooth(t_all, ft(1458) + 0.02, ft(1463) + 0.10) - smooth(t_all, ft(1506) - 0.06, ft(1506) - 0.01))
m_sil = m_sil * m_sil2
mix.L += music.L * m_sil
mix.R += music.R * m_sil


# ============================================================================
# 4. Clock ticks
# ============================================================================
print('[audio] clock ticks...')
clk = Mix()
tick_t = 0.0
k = 0
while tick_t < ft(716) - 0.15:
    f0 = 2300 if k % 2 == 0 else 1750
    s = click(f0, 0.05, 0.075 if k % 2 == 0 else 0.058, decay=0.008, noise_amt=0.6)
    clk.add(s, tick_t, pan=0.15)
    tick_t += 1.0
    k += 1
# resume ticks after colour returns
tick_t = ft(937) + 0.4
while tick_t < 64.3:
    f0 = 2300 if k % 2 == 0 else 1750
    s = click(f0, 0.05, 0.05 if tick_t < 59 else 0.022, decay=0.008, noise_amt=0.6)
    clk.add(s, tick_t, pan=0.15)
    tick_t += 1.0
    k += 1
# fast clock spin F925-937
spin = Mix()
t_spin0 = ft(925)
t_spin1 = ft(937) + 0.02
tt = t_spin0
j = 0
while tt < t_spin1:
    prog = (tt - t_spin0) / (t_spin1 - t_spin0)
    f0 = 2500 + 900 * prog + (150 if j % 2 else 0)
    s = click(f0, 0.035, 0.11 + 0.05 * prog, decay=0.006, noise_amt=0.5)
    spin.add(s, tt, pan=0.15 + 0.2 * math.sin(j))
    tt += 0.055 - 0.03 * prog
    j += 1
mix.L += clk.L + spin.L
mix.R += clk.R + spin.R


# ============================================================================
# 5. SFX
# ============================================================================
print('[audio] sfx...')
sfx = Mix()

# --- S3: chalk picked up + whoosh at F280
t_whoosh = ft(280)
n_w = int(0.42 * SR); tw = np.arange(n_w) / SR
env_w = np.sin(np.clip(tw / 0.42, 0, 1) * np.pi) ** 1.4
wn = noise(n_w)
w_low = bandpass_fft(wn, 500, 2200, 2)
w_hi = bandpass_fft(noise(n_w), 1800, 5200, 2)
swell = np.clip(tw / 0.22, 0, 1)
w_sig = (w_low * (1 - 0.4 * swell) + w_hi * 0.7 * swell) * env_w
w_sig += np.sin(2 * np.pi * (900 * tw - 1200 * tw * tw)) * 0.12 * env_w
sfx.add(w_sig, t_whoosh - 0.30, gain=0.42, pan=-0.25)
sfx.add(w_sig * 0.25, t_whoosh - 0.30 + 0.035, gain=0.42, pan=0.2)

# --- S4: hit at F338
t_hit = ft(338)
n_h = int(0.25 * SR); th = np.arange(n_h) / SR
thump = np.sin(2 * np.pi * (150 * th - 180 * th * th)) * np.exp(-th / 0.035)
thw = noise(n_h) * np.exp(-th / 0.022) * 0.8
clack = (np.sin(2 * np.pi * 1900 * th) + 0.6 * np.sin(2 * np.pi * 2750 * th)) * np.exp(-th / 0.018)
hit_sig = thump * 0.9 + thw * 0.7 + clack * 0.5
sfx.add(hit_sig, t_hit, gain=0.55, pan=0.1)
# dust burst
n_d = int(0.55 * SR); td = np.arange(n_d) / SR
dust = bandpass_fft(noise(n_d), 2600, 9000, 2) * np.exp(-td / 0.16) * (1 - np.exp(-td / 0.01))
sfx.add(dust, t_hit + 0.01, gain=0.22, pan=0.15)
# second bounce / roll to desk (f342..355)
sfx.add(click(1500, 0.06, 0.10, decay=0.012), ft(355), pan=0.25)

# --- S4: sit-up jolt & chair scrape
t_jolt = ft(341)
n_j = int(0.3 * SR); tj = np.arange(n_j) / SR
jolt = np.sin(2 * np.pi * (430 * tj + 1900 * tj * tj)) * np.exp(-tj / 0.05) * 0.5
jolt += bandpass_fft(noise(n_j), 350, 1600, 2) * exp_env(tj, 0.01, 0.11) * 0.55
sfx.add(jolt, t_jolt, gain=0.30, pan=0.1)
# stand-up scrape F368-384
n_s = int(0.55 * SR); ts = np.arange(n_s) / SR
scrape = bandpass_fft(noise(n_s), 280, 1300, 2) * (0.3 + 0.7 * np.abs(np.sin(2 * np.pi * 7 * ts))) * exp_env(ts, 0.05, 0.28)
sfx.add(scrape, ft(368), gain=0.16, pan=0.1)

# --- Footsteps helper
def footstep(wood=False, amp=1.0):
    n_f = int(0.16 * SR); tf_ = np.arange(n_f) / SR
    low = np.sin(2 * np.pi * (105 - 160 * tf_) * tf_) * np.exp(-tf_ / 0.045)
    mid = bandpass_fft(noise(n_f), 300, 1600 if wood else 900, 2) * np.exp(-tf_ / (0.022 if wood else 0.035))
    sig = low * 0.9 + mid * 0.7
    if wood:
        sig += np.sin(2 * np.pi * 420 * tf_) * np.exp(-tf_ / 0.03) * 0.6
        sig += np.sin(2 * np.pi * 760 * tf_) * np.exp(-tf_ / 0.02) * 0.3
    return sig * amp


def steps(times, gain=0.22, wood=False, pan0=0.0, pan1=0.0, rng_jitter=0.015):
    n = len(times)
    for i, tt in enumerate(times):
        p = pan0 + (pan1 - pan0) * (i / max(n - 1, 1))
        sfx.add(footstep(wood, 1.0), tt + rng.uniform(-rng_jitter, rng_jitter), gain=gain * (0.9 + 0.1 * rng.random()), pan=p)


# S5: desk-side steps, then across back row & into aisle
steps([ft(372) + 0.02, ft(380) + 0.02], gain=0.14, pan0=0.3, pan1=0.2)                # standing up shuffle
steps(np.arange(ft(428), ft(454), 0.28), gain=0.16, pan0=0.35, pan1=0.2)                 # from desk to back aisle
steps(np.arange(ft(458), ft(500), 0.26), gain=0.17, pan0=0.25, pan1=-0.25)               # across the back
steps(np.arange(ft(514), ft(642), 0.375), gain=0.20, pan0=0.0, pan1=0.0)                 # down the central aisle
# S6b steps + wooden platform
sfx.add(footstep(False), ft(645), gain=0.19, pan=0.05)
sfx.add(footstep(True), ft(651), gain=0.24, pan=0.05)
sfx.add(footstep(True), ft(657), gain=0.22, pan=0.0)
sfx.add(footstep(True), ft(663), gain=0.18, pan=-0.05)
# S10c teacher pacing stomps (lightly)
for ff in (1164, 1188, 1208, 1228, 1250):
    sfx.add(footstep(True), ft(ff), gain=0.16, pan=-0.2)
# S10c Siyi exits: steps down the platform
sfx.add(footstep(True), ft(1268), gain=0.20, pan=0.1)
sfx.add(footstep(False), ft(1271), gain=0.18, pan=0.08)
sfx.add(footstep(False), ft(1275), gain=0.17, pan=0.05)
# S11 walking away: decreasing steps
ts11 = np.arange(ft(1281), ft(1366), 0.375)
for i, tt in enumerate(ts11):
    prog = i / max(len(ts11) - 1, 1)
    sfx.add(footstep(False), tt, gain=0.19 * (1 - 0.55 * prog), pan=rng.uniform(-0.08, 0.08))

# Chair creak when sitting F1392/1398
n_c = int(0.4 * SR); tc = np.arange(n_c) / SR
creak = np.sin(2 * np.pi * (240 * tc + 140 * np.sin(2 * np.pi * 6 * tc) * tc)) * 0.4 + bandpass_fft(noise(n_c), 250, 900, 2) * 0.4
creak *= np.sin(np.clip(tc / 0.4, 0, 1) * np.pi) * 0.6
sfx.add(creak, ft(1390), gain=0.18, pan=0.15)
# pillow / notebook slap on desk
sfx.add(click(320, 0.12, 0.15, decay=0.03, noise_amt=1.4), ft(1396), pan=0.1)

# --- S8a/S8b (new): tiptoe to the right end of the teacher's desk, peek, scurry back, wave at the frozen finger ---
for tt, gg, pp in [(ft(792), 0.085, 0.28), (ft(800), 0.075, 0.24), (ft(808), 0.085, 0.20), (ft(816), 0.075, 0.16)]:
    sfx.add(footstep(True, 1.0), tt, gain=gg, pan=pp)
for tt, pp in [(ft(844), 0.12), (ft(848), 0.05), (ft(852), -0.02)]:
    sfx.add(footstep(False, 1.0), tt, gain=0.10, pan=pp)
for tt in (ft(866), ft(878), ft(884)):
    n_sw = int(0.22 * SR); tsw = np.arange(n_sw) / SR
    sw = bandpass_fft(noise(n_sw), 900, 4200, 2) * np.sin(np.clip(tsw / 0.22, 0, 1) * np.pi) ** 1.5
    sfx.add(sw, tt, gain=0.09, pan=0.05)
# --- S10a (new): two half-raised hands — small cloth rustles ---
for tt in (ft(982), ft(1011)):
    n_sw = int(0.20 * SR); tsw = np.arange(n_sw) / SR
    sw = bandpass_fft(noise(n_sw), 700, 3000, 2) * np.sin(np.clip(tsw / 0.20, 0, 1) * np.pi) ** 1.6
    sfx.add(sw, tt, gain=0.075, pan=0.1)

# --- S12 (v4): blocky brass watch — grasped from the desk, soft chain jingle, two crisp button clicks (tap1 -> B&W, tap2 -> colour) ---
t_clink = ft(1417)
n_ck = int(0.28 * SR); tck = np.arange(n_ck) / SR
clink = (np.sin(2 * np.pi * 3920 * tck) * np.exp(-tck / 0.045) + 0.55 * np.sin(2 * np.pi * 5880 * tck) * np.exp(-tck / 0.028)
         + 0.35 * np.sin(2 * np.pi * 2650 * tck) * np.exp(-tck / 0.06))
clink += bandpass_fft(noise(n_ck), 4000, 11000, 2) * np.exp(-tck / 0.006) * 0.6
sfx.add(clink, t_clink, gain=0.11, pan=0.12)
for k_, dt_ in enumerate([0.0, 0.045, 0.10, 0.16]):
    n_j_ = int(0.09 * SR); tj_ = np.arange(n_j_) / SR
    jing = (np.sin(2 * np.pi * (5200 + 320 * k_) * tj_) + 0.6 * np.sin(2 * np.pi * (7100 - 260 * k_) * tj_)) * np.exp(-tj_ / 0.018)
    sfx.add(jing, t_clink + 0.20 + dt_, gain=0.045 * (1 - 0.15 * k_), pan=0.18)
# lifting the watch off the desk: two soft chain rattles
for dt_ in (ft(1423), ft(1429)):
    n_j_ = int(0.07 * SR); tj_ = np.arange(n_j_) / SR
    jing = (np.sin(2 * np.pi * 4600 * tj_) + 0.5 * np.sin(2 * np.pi * 6700 * tj_)) * np.exp(-tj_ / 0.014)
    sfx.add(jing, dt_, gain=0.028, pan=0.12)

def watch_click(pitch=1.0):
    """crisp little mechanical push-button 'ka-da'"""
    tc = np.arange(int(0.16 * SR)) / SR
    sc_ = np.zeros(len(tc))
    for fq, du, am, dc, na in [(2300 * pitch, 0.05, 0.55, 0.006, 0.45), (1180 * pitch, 0.07, 0.50, 0.012, 0.30)]:
        c_ = click(fq, du, am, decay=dc, noise_amt=na)
        sc_[:min(len(c_), len(sc_))] += c_[:len(sc_)]
    sc_ = sc_ + np.sin(2 * np.pi * 520 * pitch * tc) * np.exp(-tc / 0.020) * 0.25
    return sc_
sfx.add(watch_click(1.0), ft(1457), gain=0.34, pan=0.16)     # click #1 -> B&W
sfx.add(watch_click(1.08), ft(1502), gain=0.36, pan=0.16)    # click #2 -> colour

# scolding desk slams F1042 & F1124
for ff, gg in ((1042, 0.32), (1124, 0.30)):
    n_m = int(0.35 * SR); tm = np.arange(n_m) / SR
    slam = np.sin(2 * np.pi * 78 * tm) * np.exp(-tm / 0.09) * 1.0 + bandpass_fft(noise(n_m), 250, 2200, 2) * np.exp(-tm / 0.035) * 0.9 + np.sin(2 * np.pi * 300 * tm) * np.exp(-tm / 0.05) * 0.35
    sfx.add(slam, ft(ff), gain=gg, pan=-0.3)

mix.L += sfx.L
mix.R += sfx.R


# ============================================================================
# 6. B&W "empty interval" sound design (F716 - F925)
# ============================================================================
print('[audio] empty interval drone...')
bw = Mix()
t0 = ft(716)
# descending sound-suck + sub drop
n_suck = int(1.7 * SR); ts = np.arange(n_suck) / SR
sweep_phase = 2 * np.pi * (1800 * ts - 950 * ts * ts)   # falling chirp-ish
suck_noise = noise(n_suck)
# crossfade between low and high filtered copies to mimic falling filter
lo_n = bandpass_fft(suck_noise, 60, 500, 2); hi_n = bandpass_fft(suck_noise, 800, 5000, 2)
fall = np.exp(-ts / 0.5)
suck = (hi_n * fall + lo_n * (1 - fall)) * (1 - np.exp(-ts / 0.05)) * np.exp(-ts / 0.62)
sub_f = 92 * np.exp(-ts / 0.62) + 27
sub_phase = 2 * np.pi * np.cumsum(sub_f) / SR
sub = np.sin(sub_phase) * (1 - np.exp(-ts / 0.08)) * np.exp(-ts / 0.95)
bw.add(suck, t0 - 0.08, gain=0.40, pan=0.0)
bw.add(sub, t0 - 0.02, gain=0.52, pan=0.0)
# freeze boom at F736
t_fr = ft(736)
n_b = int(2.4 * SR); tb = np.arange(n_b) / SR
boom = np.sin(2 * np.pi * 47 * tb) * np.exp(-tb / 0.85) * (1 - np.exp(-tb / 0.02))
boom += np.sin(2 * np.pi * 70.5 * tb) * np.exp(-tb / 0.4) * 0.4
bw.add(boom, t_fr, gain=0.35, pan=0.0)

# sustained drone 29.9 -> 38.55
t_d0 = t0 + 0.15; t_d1 = ft(925) + 0.02; d_d = t_d1 - t_d0
n_dr = int(d_d * SR); tdr = np.arange(n_dr) / SR
env_dr = smooth(tdr, 0, 1.2) * (1 - smooth(tdr, d_d - 0.35, d_d))
droneL = np.zeros(n_dr); droneR = np.zeros(n_dr)
for f, a, lf, ph in [(41.2, 0.55, 0.11, 0.0), (61.8, 0.42, 0.07, 1.2), (82.4, 0.26, 0.13, 2.1),
                     (123.5, 0.12, 0.17, 0.5), (164.8, 0.055, 0.09, 1.7), (247.0, 0.03, 0.23, 2.6)]:
    amp_l = a * (0.75 + 0.25 * np.sin(2 * np.pi * lf * tdr + ph))
    amp_r = a * (0.75 + 0.25 * np.sin(2 * np.pi * lf * (tdr + 0.7) + ph + 0.6))
    droneL += np.sin(2 * np.pi * f * 0.9985 * tdr + ph) * amp_l
    droneR += np.sin(2 * np.pi * f * 1.0015 * tdr + ph + 0.4) * amp_r
droneL *= env_dr * 0.21; droneR *= env_dr * 0.21
bw.add_stereo(droneL, droneR, t_d0)
# airy frozen shimmer
shim = bandpass_fft(noise(n_dr), 2500, 6500, 2) * env_dr * 0.012
bw.add(shim, t_d0, gain=1.0, pan=0.3)

# slow pendulum
for k, tt in enumerate([ft(740) + 0.15, ft(740) + 1.95, ft(740) + 3.75, ft(740) + 5.55, ft(740) + 7.2]):
    n_pd = int(1.6 * SR); tpd = np.arange(n_pd) / SR
    pd = np.sin(2 * np.pi * 310 * tpd) * np.exp(-tpd / 0.10) * 0.5 + np.sin(2 * np.pi * 620 * tpd) * np.exp(-tpd / 0.05) * 0.25
    pd += bandpass_fft(noise(n_pd), 500, 2500, 2) * np.exp(-tpd / 0.03) * 0.4
    pd += np.sin(2 * np.pi * 78 * tpd) * np.exp(-tpd / 0.25) * 0.35
    bw.add(pd, tt, gain=0.16 * (1 - 0.08 * k), pan=(-0.25 if k % 2 == 0 else 0.25))

# glassy chimes
for tt, f, a in [(ft(760), 1568.0, 0.055), (ft(806), 2093.0, 0.045), (ft(850), 2637.0, 0.04),
                 (ft(884), 1568.0, 0.045), (ft(902), 2349.0, 0.035)]:
    bw.add(bell(f, 2.6, amp=a, decay=1.4), tt, pan=rng.uniform(-0.5, 0.5))

mix.L += bw.L
mix.R += bw.R


# ============================================================================
# 7. Return at F925: pop + bright chime, then scolding voice
# ============================================================================
ret = Mix()
n_pop = int(0.28 * SR); tp_ = np.arange(n_pop) / SR
pop = np.sin(2 * np.pi * (620 * tp_ + 5600 * tp_ * tp_)) * np.exp(-tp_ / 0.045) * (1 - np.exp(-tp_ / 0.003))
pop += noise(n_pop) * np.exp(-tp_ / 0.012) * 0.5
ret.add(pop, t_ret, gain=0.42, pan=0.1)
for i, (m, a) in enumerate([(84, 0.15), (88, 0.11), (91, 0.10), (96, 0.075)]):
    ret.add(bell(midi(m), 2.0, amp=a, decay=1.0), t_ret + 0.008 * i, pan=0.1)
# white flash whoosh (very short)
ret.add(bandpass_fft(noise(int(0.25 * SR)), 3000, 10000, 2) * exp_env(np.arange(int(0.25 * SR)) / SR, 0.005, 0.06),
        t_ret, gain=0.15, pan=0.0)
# 'ding' at end of spin
ret.add(bell(midi(88), 1.4, amp=0.11, decay=0.55), t_spin1 + 0.01, pan=0.15)
mix.L += ret.L; mix.R += ret.R

# ============================================================================
# 7b. Second B&W (watch click #1 f1457 -> f1466 full -> click #2 f1502 -> colour f1506)
# ============================================================================
print('[audio] second freeze drone...')
bw2 = Mix()
t_b2 = ft(1458) - 0.02            # ~60.69s
# short falling suck + sub drop (smaller than the first freeze)
n_s2 = int(0.55 * SR); ts2 = np.arange(n_s2) / SR
hi2 = bandpass_fft(noise(n_s2), 900, 5200, 2); lo2 = bandpass_fft(noise(n_s2), 70, 520, 2)
fall2 = np.exp(-ts2 / 0.16)
suck2 = (hi2 * fall2 + lo2 * (1 - fall2)) * (1 - np.exp(-ts2 / 0.02)) * np.exp(-ts2 / 0.22)
bw2.add(suck2, t_b2 - 0.02, gain=0.30, pan=0.0)
sub2_f = 96 * np.exp(-ts2 / 0.22) + 30
sub2 = np.sin(2 * np.pi * np.cumsum(sub2_f) / SR) * (1 - np.exp(-ts2 / 0.03)) * np.exp(-ts2 / 0.34)
bw2.add(sub2, t_b2, gain=0.36, pan=0.0)
# freeze boom at f1462
n_b2 = int(1.2 * SR); tb2 = np.arange(n_b2) / SR
boom2 = np.sin(2 * np.pi * 48 * tb2) * np.exp(-tb2 / 0.42) * (1 - np.exp(-tb2 / 0.015))
boom2 += np.sin(2 * np.pi * 72 * tb2) * np.exp(-tb2 / 0.22) * 0.4
bw2.add(boom2, ft(1462), gain=0.24, pan=0.0)
# short drone f1461 -> f1505.5
t_d0_2 = ft(1461); d_d2 = (ft(1506) - 0.03) - t_d0_2
n_dr2 = int(d_d2 * SR); tdr2 = np.arange(n_dr2) / SR
env_dr2 = smooth(tdr2, 0, 0.22) * (1 - smooth(tdr2, d_d2 - 0.20, d_d2))
drL2 = np.zeros(n_dr2); drR2 = np.zeros(n_dr2)
for f, a, lf, ph in [(43.0, 0.52, 0.15, 0.0), (64.5, 0.40, 0.10, 1.2), (86.0, 0.24, 0.17, 2.1),
                     (129.5, 0.11, 0.21, 0.5), (172.0, 0.05, 0.13, 1.7)]:
    drL2 += np.sin(2 * np.pi * f * 0.9985 * tdr2 + ph) * a * (0.75 + 0.25 * np.sin(2 * np.pi * lf * tdr2 + ph))
    drR2 += np.sin(2 * np.pi * f * 1.0015 * tdr2 + ph + 0.4) * a * (0.75 + 0.25 * np.sin(2 * np.pi * lf * (tdr2 + 0.7) + ph + 0.6))
bw2.add_stereo(drL2 * env_dr2 * 0.17, drR2 * env_dr2 * 0.17, t_d0_2)
shim2 = bandpass_fft(noise(n_dr2), 2600, 6500, 2) * env_dr2 * 0.010
bw2.add(shim2, t_d0_2, gain=1.0, pan=0.3)
# two slow pendulum pings + three glassy chimes in the freeze
for k, tt in enumerate([ft(1466) + 0.16, ft(1478) + 0.16]):
    n_pd2 = int(1.0 * SR); tpd2 = np.arange(n_pd2) / SR
    pd2 = np.sin(2 * np.pi * 310 * tpd2) * np.exp(-tpd2 / 0.10) * 0.5 + np.sin(2 * np.pi * 620 * tpd2) * np.exp(-tpd2 / 0.05) * 0.25
    pd2 += np.sin(2 * np.pi * 80 * tpd2) * np.exp(-tpd2 / 0.20) * 0.35
    bw2.add(pd2, tt, gain=0.115, pan=(-0.22 if k % 2 == 0 else 0.22))
for tt, f, a in [(ft(1469), 2093.0, 0.036), (ft(1482), 1568.0, 0.032), (ft(1494), 2637.0, 0.026)]:
    bw2.add(bell(f, 1.8, amp=a, decay=1.0), tt, pan=rng.uniform(-0.45, 0.45))
mix.L += bw2.L; mix.R += bw2.R

# 7c. Colour snaps back at f1506: pop + warm chime + white flash whoosh
ret2 = Mix()
t_r2 = ft(1506)
n_pop2 = int(0.28 * SR); tp2_ = np.arange(n_pop2) / SR
pop2 = np.sin(2 * np.pi * (640 * tp2_ + 5200 * tp2_ * tp2_)) * np.exp(-tp2_ / 0.045) * (1 - np.exp(-tp2_ / 0.003))
pop2 += noise(n_pop2) * np.exp(-tp2_ / 0.012) * 0.5
ret2.add(pop2, t_r2, gain=0.36, pan=0.1)
for i, (m, a) in enumerate([(84, 0.12), (88, 0.09), (91, 0.08), (96, 0.06)]):
    ret2.add(bell(midi(m), 1.8, amp=a, decay=1.0), t_r2 + 0.008 * i, pan=0.1)
n_w2 = int(0.22 * SR); tw2 = np.arange(n_w2) / SR
ret2.add(bandpass_fft(noise(n_w2), 2800, 10000, 2) * exp_env(tw2, 0.004, 0.05), t_r2, gain=0.12, pan=0.0)
mix.L += ret2.L; mix.R += ret2.R


# ============================================================================
# 8. Scolding gibberish voice (formant additive synthesis)
# ============================================================================
print('[audio] scolding voice...')
voice = Mix()


def syllable(dur, f_start, f_end, amp=1.0, vowel='a', breath=0.04, vib=0.0, glottal=1.0):
    n_v = int(dur * SR); tv = np.arange(n_v) / SR
    u = tv / dur
    f0 = f_start + (f_end - f_start) * (u ** 0.85)
    if vib > 0:
        f0 = f0 * (1 + vib * np.sin(2 * np.pi * 6.2 * tv) * np.clip(tv / 0.08, 0, 1))
    # formant table
    formants = {
        'a': [(780, 130, 1.0), (1250, 160, 0.62), (2650, 240, 0.28)],
        'o': [(520, 110, 1.0), (920, 140, 0.55), (2550, 240, 0.20)],
        'e': [(540, 110, 1.0), (1850, 180, 0.55), (2600, 240, 0.28)],
        'u': [(360, 95, 1.0), (780, 130, 0.45), (2400, 230, 0.16)],
        'i': [(320, 90, 1.0), (2250, 190, 0.50), (2950, 250, 0.30)],
    }[vowel]
    phase = 2 * np.pi * np.cumsum(f0) / SR
    sig = np.zeros(n_v)
    # harmonics up to 4200 Hz
    maxh = int(4200 / min(f_start, f_end))
    for k in range(1, maxh + 1):
        fk = f0 * k  # time-varying
        # approximate formant gains using mean frequency of harmonic for stability
        fm = (f_start + f_end) * 0.5 * k
        g = 0.0
        for (F, B, G) in formants:
            g += G * np.exp(-((fm - F) / B) ** 2)
        g += 0.06 * math.exp(-k / 13.0)  # base glottal tilt
        if g < 0.004:
            continue
        sig += g * np.sin(k * phase) / (k ** 0.55)
    sig *= glottal
    # amplitude envelope: quick attack, slight fall, consonant-ish onset
    env = (1 - np.exp(-tv / 0.018)) * (0.72 + 0.28 * np.exp(-tv / (dur * 0.45)))
    env *= np.clip((dur - tv) / 0.035, 0, 1)
    # breath noise shaped by high-pass
    br = bandpass_fft(noise(n_v), 1800, 6000, 2) * breath * (0.5 + 0.5 * np.exp(-tv / 0.04))
    sig = sig * env + br * env
    # normalize energy a bit
    pk = np.max(np.abs(sig)) + 1e-9
    return sig / pk * amp


# syllable schedule (time, duration, f_start, f_end, vowel, amp, pause-inducing)
syl = []
# S10a: 40.0 - 44.0 (13 syllables) energetic
schedule_a = [
    (0.00, 0.26, 'a', 1.0), (0.27, 0.16, 'e', 0.85), (0.44, 0.22, 'o', 0.95), (0.68, 0.15, 'a', 0.8),
    (0.85, 0.28, 'e', 1.0), (1.16, 0.14, 'i', 0.8), (1.31, 0.20, 'a', 0.95), (1.54, 0.16, 'o', 0.85),
    (1.71, 0.30, 'a', 1.0), (2.04, 0.14, 'e', 0.8), (2.18, 0.22, 'o', 0.9), (2.43, 0.15, 'e', 0.85),
    (2.60, 0.27, 'a', 1.0), (2.92, 0.14, 'o', 0.8), (3.08, 0.25, 'a', 0.95), (3.36, 0.18, 'e', 0.85),
    (3.56, 0.36, 'o', 1.0),
]
for dt_, d, v, a in schedule_a:
    syl.append((ft(961) + dt_, d, v, a * 0.85, 248 + 18 * math.sin(dt_ * 3.1), 205 + 14 * math.cos(dt_ * 2.3)))
# S10b: 44.0 - 48.0 (12 syllables, with gaps for her reactions)
schedule_b = [
    (0.05, 0.24, 'a', 1.0), (0.32, 0.16, 'e', 0.85), (0.50, 0.22, 'o', 0.95), (0.76, 0.15, 'a', 0.8),
    (0.96, 0.26, 'e', 1.0), (1.30, 0.18, 'i', 0.85), (1.65, 0.30, 'a', 1.05), (2.00, 0.15, 'o', 0.85),
    (2.18, 0.22, 'e', 0.95), (2.44, 0.16, 'a', 0.85), (2.66, 0.24, 'o', 1.0), (3.05, 0.30, 'e', 1.05),
    (3.40, 0.20, 'a', 0.95), (3.64, 0.26, 'o', 0.95),
]
for dt_, d, v, a in schedule_b:
    syl.append((ft(1057) + dt_, d, v, a * 0.82, 235 + 22 * math.sin(dt_ * 2.9 + 0.5), 195 + 16 * math.sin(dt_ * 2.1)))
# S10c: 48.0 - 52.2 (13 syllables, louder / moving)
schedule_c = [
    (0.05, 0.24, 'a', 1.0), (0.30, 0.18, 'o', 0.9), (0.50, 0.22, 'e', 1.0), (0.76, 0.16, 'a', 0.85),
    (0.95, 0.28, 'e', 1.05), (1.26, 0.15, 'i', 0.85), (1.43, 0.24, 'a', 1.0), (1.70, 0.20, 'o', 0.95),
    (1.94, 0.24, 'e', 1.0), (2.24, 0.16, 'a', 0.9), (2.43, 0.26, 'o', 1.05), (2.74, 0.18, 'e', 0.9),
    (2.95, 0.34, 'a', 1.1), (3.34, 0.18, 'e', 0.95), (3.56, 0.30, 'o', 1.05), (3.88, 0.16, 'a', 0.9),
]
for dt_, d, v, a in schedule_c:
    syl.append((ft(1153) + dt_, d, v, a * 0.86, 250 + 20 * math.sin(dt_ * 3.4 + 1.0), 205 + 18 * math.sin(dt_ * 2.6)))

for i, (tt, d, v, a, f1, f2) in enumerate(syl):
    s = syllable(d, f1, f2, amp=a, vowel=v, breath=0.05, vib=0.012 if d > 0.24 else 0.0)
    # slight pan movement: teacher mostly left / centre
    pan = -0.18 + 0.10 * math.sin(i * 0.9)
    voice.add(s, tt, gain=0.36, pan=pan)

# sad descending "wah-wah-wah-waaaaah" (F1230-ish: 51.5 - 53.25)
t_wah = ft(1232) + 0.05
wah_notes = [(0.30, 245, 215, 'o', 0.95), (0.32, 212, 182, 'o', 0.85), (0.34, 180, 152, 'a', 0.8),
             (0.78, 152, 96, 'a', 0.9)]
acc = 0.0
for d, f1, f2, v, a in wah_notes:
    s = syllable(d, f1, f2, amp=a, vowel=v, breath=0.03, vib=0.02 if d > 0.5 else 0.0)
    voice.add(s, t_wah + acc, gain=0.40, pan=-0.2 + 0.05 * (acc / 1.7))
    acc += d + 0.04
# reverb-ish echoes of voice (simple delays)
for delay, g in ((0.11, 0.11), (0.23, 0.06)):
    dly = int(delay * SR)
    voice.L[dly:] += voice.L[:-dly] * g * 0.6 + voice.R[:-dly] * g * 0.4
    voice.R[dly:] += voice.R[:-dly] * g * 0.6 + voice.L[:-dly] * g * 0.4
    # use copies to avoid feedback from already-modified arrays
mix.L += voice.L
mix.R += voice.R


# ============================================================================
# 9. Master: fade in/out, gentle dynamics, soft clip
# ============================================================================
print('[audio] mastering...')
# opening fade in (first 0.5s), end fade out (64.0 - 65.0)
fade_in = smooth(t_all, 0.0, 0.45)
fade_out = 1.0 - smooth(t_all, DUR - 1.15, DUR - 0.05)
L = mix.L * fade_in * fade_out
R = mix.R * fade_in * fade_out

# gentle master soft-clip & normalize to peak ~ -1.0 dBFS
peak_raw = max(np.max(np.abs(L)), np.max(np.abs(R)))
print('[audio] raw peak', round(float(peak_raw), 3), 'rms', round(float(np.sqrt(np.mean((L**2 + R**2) / 2))), 4))

target_peak = 0.92
# soft knee compressor via tanh above threshold
drive = 1.25
L = np.tanh(L * drive)
R = np.tanh(R * drive)
peak = max(np.max(np.abs(L)), np.max(np.abs(R)))
scale = target_peak / peak
L *= scale; R *= scale
peak2 = max(np.max(np.abs(L)), np.max(np.abs(R)))
rms = np.sqrt(np.mean((L ** 2 + R ** 2) / 2))
print('[audio] final peak', round(float(peak2), 4), 'rms', round(float(rms), 4), 'dBFS peak', round(20 * math.log10(peak2), 2))

# write wav 16-bit stereo
pcm = np.empty(N * 2, dtype=np.int16)
pcm[0::2] = np.clip(L * 32767.0, -32767, 32767).astype(np.int16)
pcm[1::2] = np.clip(R * 32767.0, -32767, 32767).astype(np.int16)
with wave.open(OUT_WAV, 'wb') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
    wf.writeframes(pcm.tobytes())
print('[audio] saved', OUT_WAV, os.path.getsize(OUT_WAV))