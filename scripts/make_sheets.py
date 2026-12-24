"""Typesets the four labeled overview sheets into sheet/:

  sheet/01_turnaround_sheet.png      思艺 + 路人 front / side / back / 3-4 views
  sheet/02_pose_test_sheet.png       Idle / Walk / Run / Wave pose tests for both characters
  sheet/03_skin_layout_sheet.png     思艺 64x64 atlas map, region legend, materials, palette
  sheet/04_secondary_motion_sheet.png  hair sway strips, blink strip, gaze close-ups

Reads renders from 角色/思艺/renders (and 角色/思艺/renders/motion), 角色/路人/renders, atlas metadata from 角色/思艺/textures.
Run:  blender --background --factory-startup --python scripts/make_sheets.py [-- --only 1,2,3,4]
"""
import argparse
import json
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sheet_kit import Sheet  # noqa: E402
from paths import SHEETS_DIR, SIYI_TEXTURES, SIYI_RENDERS, LUREN_RENDERS  # noqa: E402

RENDERS = {"protag": SIYI_RENDERS, "npc": LUREN_RENDERS}
SHEETS = SHEETS_DIR
TEX = SIYI_TEXTURES
os.makedirs(SHEETS, exist_ok=True)

LAYOUT = json.load(open(os.path.join(TEX, "skin_layout.json"), encoding="utf-8"))
USAGE = json.load(open(os.path.join(TEX, "skin_usage.json"), encoding="utf-8"))
PAL = LAYOUT["palette"]

UI = dict(
    bg="#131118", card="#211E29", card_bd="#3A3548", img_bd="#373246", line="#2D2939",
    chip="#1B1822", chip_bd="#3C374B", text="#F5EFF6", text2="#C4BBD1", mute="#9189A5",
    faint="#6E6782", pink="#F4A9C6", pink_hi="#FFD6E6", rose="#C9789A", gray="#BCBAC7",
)
M = 64  # outer margin


# ----------------------------------------------------------------------------
# Small helpers
# ----------------------------------------------------------------------------
def lum(hexstr):
    h = hexstr.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return 0.299 * r + 0.587 * g + 0.114 * b


def text_w(S, s, cap, font="sans", tracking=1.0):
    ob, w = S.text(0, 0, s, cap, "#FFFFFF", font=font, tracking=tracking, measure=True)
    bpy.data.objects.remove(ob, do_unlink=True)
    return w


def draw_header(S, pill, title, subtitle_cn, meta_lines, accent=UI["pink"]):
    xr = S.W - M
    pw = text_w(S, pill, 13, "monob", 1.15) + 46
    S.rect(M, 50, pw, 32, "#2B1D2C", r=16, border=accent, bw=1.5)
    S.text(M + pw / 2.0, 66, pill, 13, accent, font="monob", align="center", tracking=1.15, valign="mid")
    S.text(M, 137, title, 46, UI["text"], font="sans", tracking=1.03)
    S.text(M, 178, subtitle_cn, 23, "#CBC2D7", font="cjk")
    for i, line in enumerate(meta_lines):
        S.text(xr, 82 + i * 26, line, 12.5, UI["mute"], font="mono", align="right")
    S.rect(M, 200, S.W - 2 * M, 2, UI["line"])


def draw_section(S, y, title_en, desc_cn, accent, dots=None):
    xr = S.W - M
    S.rect(M, y + 1, 6, 35, accent, r=3)
    _, w_en = S.text(M + 22, y + 31, title_en, 27, UI["text"], font="sans", tracking=1.04, measure=True)
    S.text(M + 22 + w_en + 20, y + 30, desc_cn, 21, UI["text2"], font="cjk")
    if dots:
        n = len(dots)
        dots_left = xr - 9 - (n - 1) * 25 - 9
        desc_end = M + 22 + w_en + 20 + text_w(S, desc_cn, 21, font="cjk")
        assert desc_end <= dots_left - 14, (title_en, round(desc_end), round(dots_left))
        for i, c in enumerate(dots):
            cx = xr - 9 - (n - 1 - i) * 25
            S.circle(cx, y + 19, 9, c, border="#5A536E" if (lum(c) > 0.72 or lum(c) < 0.20) else None, bw=1.3)


def draw_card(S, x, y, w, h, img_path, iw, ih, pad, label_en, label_cn, meta, accent=UI["pink"]):
    S.rect(x, y, w, h, UI["card"], r=18, border=UI["card_bd"], bw=1.5)
    S.image(x + pad, y + pad, iw, ih, img_path, r=10, border=UI["img_bd"], bw=1.2)
    ib = y + pad + ih
    S.text(x + pad + 8, ib + 28, label_en, 19, UI["text"], font="sans", tracking=1.06)
    S.text(x + pad + 8, ib + 52, label_cn, 17, UI["text2"], font="cjk")
    S.text(x + w - pad - 8, ib + 26, meta, 12.5, UI["mute"], font="mono", align="right")


def draw_footer(S, y_line, left, right):
    S.rect(M, y_line, S.W - 2 * M, 2, UI["line"])
    S.text(M, y_line + 30, left, 13, UI["mute"], font="mono")
    S.text(S.W - M, y_line + 30, right, 13, UI["pink"], font="monob", align="right", tracking=1.1)


# ----------------------------------------------------------------------------
# 01  TURNAROUND SHEET
# ----------------------------------------------------------------------------
def build_turnaround():
    W, H = 2400, 1910
    S = Sheet(W, H, "Sheet_Turnaround")
    draw_header(
        S, "SHEET 01 / 04",
        "PASTEL VOXEL CHARACTER SET",
        "粉彩体素角色套装 · 四视图转身表（思艺 / 路人 · T 字静态姿势）",
        [
            "SCALE   1 px = 0.05625 m  ·  body 32 px = 1.80 m  ·  hair crown 33.8 px / ahoge 34.6 px",
            "ORIGIN  ground centre z = 0  ·  facing −Y  ·  same block scale  ·  shared bone names",
            "RENDER  EEVEE  ·  flat PBR  ·  neutral studio  ·  no baked lighting",
        ],
    )
    cw, ch, gap = 547.0, 730.0, 26.6667
    iw, ih, pad = 524.0, 655.0, 11.5
    xs = [M + i * (cw + gap) for i in range(4)]

    # --- A: 思艺 (protagonist) ------------------------------------------------
    y_sec = 224
    draw_section(
        S, y_sec, "SIYI",
        "思艺（主角）· v12 层叠发冠 + 呆毛 · 墨黑长发（可轻摆）、小耳朵、蝴蝶结、墨黑眼·眨眼/高光、闭嘴、短夹克、围巾、短裤、创可贴",
        UI["pink"],
        dots=[PAL[k] for k in ("hair_base", "hair_light", "skin_base", "eye_black", "ribbon_base", "cheek_blush", "jacket_base", "scarf_base", "shorts_base", "bandage_base")],
    )
    y0 = y_sec + 46
    protag_cards = [
        ("protag_front", "FRONT", "正面", "AZ 0°  ·  T-POSE"),
        ("protag_side", "SIDE", "侧面（左侧 · 可见小耳朵、背后蝴蝶结与小腿创可贴）", "AZ +90°  ·  T-POSE"),
        ("protag_back", "BACK", "背面", "AZ 180°  ·  T-POSE"),
        ("protag_three_quarter", "3/4 VIEW", "左前四分之三视角（可见小耳朵）", "AZ +38°  ·  T-POSE"),
    ]
    for cx, (name, en, cn, meta) in zip(xs, protag_cards):
        draw_card(S, cx, y0, cw, ch, os.path.join(RENDERS["protag"], name + ".png"), iw, ih, pad, en, cn, meta, UI["pink"])
    y_after_a = y0 + ch

    # --- B: 路人 (NPC base) ----------------------------------------------------
    y_sec_b = y_after_a + 34
    draw_section(
        S, y_sec_b, "LUREN",
        "路人（NPC 基础体）· 中性灰 · 无贴图 / 无五官 / 无服饰 · 与思艺同原点与比例；保留原腰线核心骨架（髋 12.0 px，思艺 13.4 px）",
        UI["gray"], dots=[PAL["npc_gray"]],
    )
    y1 = y_sec_b + 46
    npc_cards = [
        ("npc_front", "FRONT", "正面", "AZ 0°  ·  T-POSE"),
        ("npc_side", "SIDE", "侧面（左侧）", "AZ +90°  ·  T-POSE"),
        ("npc_back", "BACK", "背面", "AZ 180°  ·  T-POSE"),
        ("npc_three_quarter", "3/4 VIEW", "右前四分之三视角", "AZ −38°  ·  T-POSE"),
    ]
    for cx, (name, en, cn, meta) in zip(xs, npc_cards):
        draw_card(S, cx, y1, cw, ch, os.path.join(RENDERS["npc"], name + ".png"), iw, ih, pad, en, cn, meta, UI["gray"])

    draw_footer(
        S, y1 + ch + 34,
        "SHARED  scale 0.05625 m/px · origin at ground centre · facing −Y · same joint names · SIYI waist +1.4 px (Walk/Run contact refit)",
        "01 / 04  ·  TURNAROUND",
    )
    S.render(os.path.join(SHEETS, "01_turnaround_sheet.png"))


# ----------------------------------------------------------------------------
# 02  POSE TEST SHEET
# ----------------------------------------------------------------------------
def build_poses():
    W, H = 2400, 1914
    S = Sheet(W, H, "Sheet_Poses")
    draw_header(
        S, "SHEET 02 / 04",
        "POSE TESTS & RIG ACTIONS",
        "动作姿态测试 · 待机 / 行走 / 奔跑 / 挥手 · 同一套动作定义同时驱动思艺与路人",
        [
            "FPS 24  ·  Idle 48f  ·  Walk 24f  ·  Run 16f  ·  Wave 36f",
            "RIGS  RIG_Protagonist 55 (20 core + 20 cloth/acc + 10 hair + 5 face)  ·  RIG_NPC 20",
            "ACTIONS  Idle/Walk/Run/Wave + NPC_*  ·  SIYI cloth + hair sway / blink / gaze",
        ],
    )
    cw, ch = 544.0, 730.0
    iw, ih, pad = 520.0, 650.0, 12.0
    gap = (W - 2 * M - 4 * cw) / 3.0
    xs = [M + i * (cw + gap) for i in range(4)]
    poses_siyi = [
        ("idle", "IDLE", "待机 · 呼吸起伏、发梢轻摆、眨眼 1/2 · F13 睁眼闭嘴", "48f LOOP  ·  F13", 12),
        ("walk", "WALK", "行走 · 对侧摆臂、围巾与后发随步摆动", "24f LOOP  ·  F1", 1),
        ("run", "RUN", "奔跑 · 前倾、后发后扬、侧发后飘", "16f LOOP  ·  F1", 1),
        ("wave", "WAVE", "挥手 · 右臂举起、发丝轻摆（F15 眨眼 / F21 看手）", "36f LOOP  ·  F1", 1),
    ]
    poses_npc = [
        ("idle", "IDLE", "待机 · 呼吸起伏、轻微摆臂", "48f LOOP  ·  F13", 12),
        ("walk", "WALK", "行走 · 对侧摆臂、步态起伏", "24f LOOP  ·  F1", 1),
        ("run", "RUN", "奔跑 · 前倾、屈肘、步幅", "16f LOOP  ·  F1", 1),
        ("wave", "WAVE", "挥手 · 右臂举起摆动", "36f LOOP  ·  F1", 1),
    ]
    poses = poses_siyi

    y_sec = 224
    draw_section(S, y_sec, "SIYI — PROTAGONIST · RIG ACTIONS", "思艺动作 · 围巾分段、头发次级运动、眨眼与高光视线、嘴·固定闭合", UI["pink"])
    y0 = y_sec + 46
    for cx, (key, en, cn, meta, _f) in zip(xs, poses):
        draw_card(S, cx, y0, cw, ch, os.path.join(RENDERS["protag"], "pose_protag_%s.png" % key), iw, ih, pad, en, cn, meta, UI["pink"])
    y_after_a = y0 + ch

    y_sec_b = y_after_a + 34
    draw_section(S, y_sec_b, "LUREN — NPC BASE · SAME ACTIONS", "路人 · 复用同一套动作库（NPC_ 前缀）· 仅核心骨骼驱动", UI["gray"])
    y1 = y_sec_b + 46
    for cx, (key, en, cn, meta, _f) in zip(xs, poses_npc):
        draw_card(S, cx, y1, cw, ch, os.path.join(RENDERS["npc"], "pose_npc_%s.png" % key), iw, ih, pad, en, cn, meta, UI["gray"])

    draw_footer(
        S, y1 + ch + 34,
        "RIG  rigid per-box weights (1.0) · vertex groups + armature modifier · loop key N+1 = key 1 · feet checked on ground",
        "02 / 04  ·  POSE TESTS",
    )
    S.render(os.path.join(SHEETS, "02_pose_test_sheet.png"))


# ----------------------------------------------------------------------------
# 03  SKIN LAYOUT SHEET
# ----------------------------------------------------------------------------
def region_usage():
    use = {}
    for obj, faces in USAGE["objects"].items():
        for f in faces:
            r = f.get("region")
            if r:
                use.setdefault(r, [])
                if obj not in use[r]:
                    use[r].append(obj)
    out = {}
    for r, objs in use.items():
        short = []
        for o in objs:
            s = o[:-2] if o.endswith(("_L", "_R")) else o
            if s not in short:
                short.append(s)
        if "UpperArm" in short and "Forearm" in short:
            short = ["sleeves" if s in ("UpperArm", "Forearm") else s for s in short]
            short = list(dict.fromkeys(short))
        out[r] = ", ".join(short)
    return out


def build_skin():
    W, H = 2400, 1910
    NR = len(LAYOUT["regions"])
    NP = len(PAL)
    NPARTS = len(USAGE["objects"])
    S = Sheet(W, H, "Sheet_SkinLayout")
    draw_header(
        S, "SHEET 03 / 04",
        "SKIN ATLAS, UV LAYOUT & PALETTE",
        f"思艺皮肤图集 · {NR} 个像素区域 · UV 规则 · 平涂 PBR 材质与调色板",
        [
            "ATLAS   64 × 64 px  ·  1 texel = 1 skin pixel = 0.05625 m  ·  Closest filtering  ·  no baked light",
            "UV      one region per box face  ·  2 px gutters + 1 px clamped edge padding  ·  unused #2A2730",
            "FILES   textures/protagonist_skin_atlas.png · skin_layout.json · skin_usage.json",
        ],
    )
    y_sec = 224
    draw_section(
        S, y_sec, f"SKIN ATLAS — 64 × 64 PX · {NR} REGIONS",
        "思艺皮肤图集放大 16 倍显示 · 圆形编号与右侧区域图例一一对应", UI["pink"],
    )

    # --- atlas card ---------------------------------------------------------
    AX, AY = float(M), 264.0
    SCALE = 16.0
    AW = 64 * SCALE
    CW_ = AW + 24.0
    CH_ = 12 + AW + 64
    S.rect(AX, AY, CW_, CH_, UI["card"], r=18, border=UI["card_bd"], bw=1.5)
    IX, IY = AX + 12, AY + 12
    S.image(IX, IY, AW, AW, os.path.join(TEX, "protagonist_skin_atlas_x8.png"), r=8, border=UI["img_bd"], bw=1.2)
    S.text(IX + 6, IY + AW + 34, "PROTAGONIST_SKIN_ATLAS.PNG · 64 × 64 PX (16×)", 16, UI["text"], font="sans", tracking=1.04)
    S.text(IX + AW - 6, IY + AW + 33, "未使用区域 #2A2730", 15, UI["text2"], font="cjk", align="right")

    regions = list(LAYOUT["regions"].items())  # ordered by shelf (y, x)
    for idx, (name, r) in enumerate(regions, start=1):
        x0 = IX + r["x"] * SCALE
        y0 = IY + r["y"] * SCALE
        w = r["w"] * SCALE
        h = r["h"] * SCALE
        if w >= 60 and h >= 60:
            cx, cy = x0 + 23, y0 + 23
        else:
            cx, cy = x0 + w / 2.0, y0 + h / 2.0
        S.circle(cx, cy, 12.0, "#17141F", border="#FFD3E4", bw=1.6, name="badge_bg")
        S.text(cx, cy, str(idx), 11.0, "#FFE6F0", font="semi", align="center", valign="mid")

    # --- legend -------------------------------------------------------------
    use = region_usage()
    LX, LY = 1152.0, 264.0
    colw = 580.0
    cols = [LX, LX + 594.0]
    half = (NR + 1) // 2
    for cx0 in cols:
        S.text(cx0 + 42, LY + 20, "REGION", 12, UI["faint"], font="mono", tracking=1.15)
        S.text(cx0 + 362, LY + 20, "SIZE", 12, UI["faint"], font="mono", align="right", tracking=1.15)
        S.text(cx0 + colw, LY + 20, "USED BY", 12, UI["faint"], font="mono", align="right", tracking=1.15)
    row_h = 29.5  # 55 regions (28 legend rows per column) still fit above the palette block
    y_rows = LY + 34
    for i, (name, r) in enumerate(regions):
        col = 0 if i < half else 1
        row = i if i < half else i - half
        cx0 = cols[col]
        ry = y_rows + row * row_h
        S.rect(cx0, ry + row_h - 1.0, colw, 1.0, "#231F2D")
        S.circle(cx0 + 16, ry + 16.5, 10.5, "#2A2536", border="#4A445B", bw=1.2)
        S.text(cx0 + 16, ry + 16.5, str(i + 1), 10.0, "#E9E2F0", font="semi", align="center", valign="mid")
        S.text(cx0 + 40, ry + 22.0, name, 13.5, "#F1EBF4", font="mono")
        S.text(cx0 + 362, ry + 22.0, "%dx%d" % (r["w"], r["h"]), 12.5, UI["mute"], font="mono", align="right")
        S.text(cx0 + colw, ry + 21.5, use.get(name, "—"), 13.0, "#BDB4CC", font="sans", align="right")
    legend_bottom = y_rows + half * row_h

    # --- materials ----------------------------------------------------------
    my = legend_bottom + 30
    S.text(LX, my + 12, "MATERIALS & TECH NOTES", 13, UI["mute"], font="mono", tracking=1.15)
    c1y = my + 24
    mcw, mch = 580.0, 158.0
    # protagonist material card
    S.rect(LX, c1y, mcw, mch, UI["card"], r=14, border=UI["card_bd"], bw=1.5)
    S.image(LX + 18, c1y + 16, 56, 56, os.path.join(TEX, "protagonist_skin_atlas_x8.png"), r=10, border=UI["img_bd"], bw=1.2)
    S.text(LX + 88, c1y + 38, "M_Protagonist_Skin_FlatPBR", 16, UI["text"], font="semi")
    for i, t in enumerate([
        "Base Color: protagonist_skin_atlas.png (Closest / clip)",
        f"Roughness 0.82 · Specular IOR Level 0.20 · Metallic 0 · {NPARTS} parts",
        "Principled BSDF · sRGB texture · no baked shading",
    ]):
        S.text(LX + 18, c1y + 98 + i * 21, t, 14, UI["text2"], font="sans")
    # npc material card
    mx2 = LX + 604.0
    S.rect(mx2, c1y, mcw, mch, UI["card"], r=14, border=UI["card_bd"], bw=1.5)
    S.rect(mx2 + 18, c1y + 16, 56, 56, PAL["npc_gray"], r=10, border="#4C465C", bw=1.2)
    S.text(mx2 + 88, c1y + 38, "M_NPC_NeutralGray_FlatPBR", 16, UI["text"], font="semi")
    for i, t in enumerate([
        "Base #9B9B9B flat · Roughness 0.90 · Specular 0.15 · Metallic 0",
        "No texture, no vertex colour, no baked lighting — neutral gray only",
        "UVs: clean non-overlapping 3 × 2 face grid per box (uvgrid)",
    ]):
        S.text(mx2 + 18, c1y + 98 + i * 21, t, 14, UI["text2"], font="sans")
    # tech notes
    notes = [
        "1 texel = 1 skin pixel = 0.05625 m · UVs axis-aligned per face (BL, BR, TR, TL) · one region per face",
        "2 px gutters + 1 px clamped edge padding prevent bleeding · unused cells filled with #2A2730",
        "Rigid 1.0 weights per box · scarf + hair segments + cuffs / jacket flaps / hem quadrants / hood / ribbon cloth bones + eyes + glint + mouth drive whole blocks · no baked lighting",
    ]
    # --- palette (placed dynamically below the tech notes; 10 swatches per row) --
    for i, t in enumerate(notes):
        ny = c1y + mch + 28 + i * 26
        S.circle(LX + 7, ny - 5.0, 3.6, UI["pink"])
        S.text(LX + 22, ny, t, 13.5, UI["text2"], font="sans")
    notes_bottom = c1y + mch + 28 + (len(notes) - 1) * 26
    py = notes_bottom + 40
    palette_rows = (NP + 9) // 10
    palette_bottom = py + 62 + (palette_rows - 1) * 66 + 48
    assert palette_bottom <= 1810 - 16, (palette_bottom,)
    S.rect(M, py + 1, 6, 35, UI["pink"], r=3)
    _, w_pal = S.text(M + 22, py + 31, f"PALETTE — {NP} FLAT COLORS", 27, UI["text"], font="sans", tracking=1.04, measure=True)
    S.text(M + 22 + w_pal + 22, py + 30, "调色板 · 全部为 sRGB 平涂色（无烘焙明暗）· 图集与材质共用", 21, UI["text2"], font="cjk")
    keys = list(PAL.keys())
    assert len(keys) == NP, len(keys)
    gy = py + 62
    colw_p = (W - 2 * M) / 10.0
    for i, k in enumerate(keys):
        col = i % 10
        row = i // 10
        cx = M + col * colw_p
        cy = gy + row * 66
        hx = PAL[k]
        S.rect(cx, cy + 6, 40, 40, hx, r=9, border="#4C465C" if lum(hx) < 0.20 else None, bw=1.2)
        S.text(cx + 52, cy + 24, k, 14.0, "#EDE7F2", font="semi")
        S.text(cx + 52, cy + 44, hx.upper(), 13.0, UI["mute"], font="mono")

    draw_footer(
        S, 1810,
        "FILES  textures/protagonist_skin_atlas.png · textures/skin_layout.json · textures/skin_usage.json  ·  atlas 64×64 px",
        "03 / 04  ·  SKIN & MATERIALS",
    )
    S.render(os.path.join(SHEETS, "03_skin_layout_sheet.png"))


# ----------------------------------------------------------------------------
# 04  SECONDARY MOTION & EXPRESSION SHEET
# ----------------------------------------------------------------------------
def build_motion():
    W, H = 2400, 1910
    S = Sheet(W, H, "Sheet_SecondaryMotion")
    MOT = os.path.join(RENDERS["protag"], "motion")
    draw_header(
        S, "SHEET 04 / 04",
        "SECONDARY MOTION & EXPRESSION",
        "思艺的灵动感 · 55 骨 · v12 头发重构：层叠发冠 / 呆毛 / 侧发翘梢随动 · 眨眼 · 高光微移 · 闭嘴",
        [],
    )
    # Header meta in the top-right corner: kept short + set 13.5 px so the 4 lines stay clear of
    # the 1096-px-wide title (which reaches x ~1160) and of the Chinese subtitle below.
    for _i, _line in enumerate([
        "HAIR    hair_back.01-.03 · hair_lock.L/.R · hair_side.L/.R · hair_bangs + .L/.R",
        "CLOTH   cuff · jacket_flap → hem ×4 · hood.L/.R · ribbon.L/.R + 8 scarf bones",
        "EYES    eye.L/.R scale Z 1.00 → 0.10 = blink  ·  never translate",
        "GLINT   glint.L/.R 1 px slide  ·  MOUTH static closed line (no keys)",
    ]):
        S.text(W - M, 70 + _i * 23, _line, 13.5, UI["mute"], font="mono", align="right")
    # ---- BLINK strip (5 cells of 330 px = 1650 x 330) ------------------------------
    draw_section(S, 224, "BLINK — IDLE f18 to f25",
                 "眨眼 · 2×3 眼块 Z 轴压到 0.10 成细睫线、露出肤色，白高光子块随眼压扁（f18 睁 · f20 半 · f22 闭 · f23 半睁 · f25 睁）", UI["pink"])
    y0 = 270
    S.image(M, y0, 1650, 330, os.path.join(MOT, "strip_blink.png"), r=12, border=UI["img_bd"], bw=1.2)
    px0, pw = M + 1650 + 24, W - M - (M + 1650 + 24)
    S.rect(px0, y0, pw, 330, UI["card"], r=16, border=UI["card_bd"], bw=1.5)
    S.text(px0 + 22, y0 + 34, "EYE RIG", 13, UI["mute"], font="mono", tracking=1.15)
    for i, (a, b) in enumerate([
        ("eye.L / eye.R", "黑色眼块 · 只眨眼、不平移（location 恒 0）"),
        ("scale Z 1.00 → 0.10", "睁 → 闭：压成一条细睫线"),
        ("glint.L / glint.R", "1×1 px 白高光块 · 子骨随眼压扁 · 在眼内滑动"),
        ("BLINK 6 F = 0.25 S", "Idle f22 / f42 · Walk f8"),
        ("", "Run f8 · Wave f15（均为对称眨眼）"),
    ]):
        ly = y0 + 78 + i * 56
        if a:
            S.text(px0 + 22, ly, a, 15, UI["pink"], font="monob")
        S.text(px0 + 22, ly + (22 if a else -12), b, 14, UI["text2"], font="cjk")

    # ---- GAZE strip (3 cells of 270 px = 810 x 270) ---------------------------------
    draw_section(S, 612, "GAZE — GLINT SLIDES 1 PX",
                 "视线微移 · 白色高光块在眼内滑动 1 px，黑色眼块不动：Idle f30 高光右移看她的左侧；Wave f24 高光下移看举起的右手", UI["pink"])
    y1 = 658
    S.image(M, y1, 810, 270, os.path.join(MOT, "strip_gaze.png"), r=12, border=UI["img_bd"], bw=1.2)
    gx, gw = M + 810 + 24, W - M - (M + 810 + 24)
    S.rect(gx, y1, gw, 270, UI["card"], r=16, border=UI["card_bd"], bw=1.5)
    S.text(gx + 24, y1 + 30, "GAZE KEYS", 13, UI["mute"], font="mono", tracking=1.15)
    gaze_notes = [
        ("①  IDLE f13 · REST", "高光在每只眼的左上格（基准）；黑色眼块全程不动"),
        ("②  IDLE f30 · GLINT +1.0 PX", "高光右移一格到右列（+X 她的左侧）；f26 起、f28–34 保持、f38 回位"),
        ("③  WAVE f24 · GLINT −1.0 PX", "高光下移一格到下排（看举起的右手）；f18 起、f21–28 保持、f32 回位"),
    ]
    for i, (a, b) in enumerate(gaze_notes):
        ly = y1 + 64 + i * 56
        S.text(gx + 24, ly, a, 15.5, UI["pink"], font="monob")
        S.text(gx + 24, ly + 23, b, 14.5, UI["text2"], font="cjk")
    S.text(gx + 24, y1 + 250, "eye_open 2×3（ll / kk / ee = 2 px 暖棕眉线 + 2×2 墨黑眼块，分色不再连成一块）· eye_glint 1×1（#55）叠左上格 · eye_dark 2×2 墨黑 · 嘴：mouth_line 2×1 + mouth_open 2×1", 13.5, UI["mute"], font="cjk")

    # ---- MOUTH strip (5 cells of 180 px = 900 x 180) ---------------------------------
    draw_section(S, 940, "MOUTH — STATIC · ALWAYS CLOSED",
                 "嘴巴不再张开 · 固定闭合的一条玫红唇线（5 格为原峰值帧：Idle f15 / f32 · Walk f15 · Run f6 · Wave f12，现在全部闭合）", UI["pink"])
    y2 = 986
    S.image(M, y2, 900, 180, os.path.join(MOT, "strip_mouth.png"), r=12, border=UI["img_bd"], bw=1.2)
    mx, mw = M + 900 + 24, W - M - (M + 900 + 24)
    S.rect(mx, y2, mw, 180, UI["card"], r=16, border=UI["card_bd"], bw=1.5)
    S.text(mx + 24, y2 + 28, "MOUTH RIG", 13, UI["mute"], font="mono", tracking=1.15)
    S.text(mx + 24, y2 + 56, "REST = CLOSED  ·  NO KEYS", 15, UI["pink"], font="monob")
    S.text(mx + 24, y2 + 82, "静止 = 闭嘴：2×1 玫红唇线（#53 mouth_line，绑 head）；内腔块（#54 mouth_open）只有 0.02 px 高、完全藏在唇线后面", 14.5, UI["text2"], font="cjk")
    S.text(mx + 24, y2 + 114, "ALL ACTIONS  ·  CLOSED 100%", 15, UI["pink"], font="monob")
    S.text(mx + 24, y2 + 140, "mouth 骨在 Idle / Walk / Run / Wave 四个动作里没有任何关键帧（fcurves 0 条），保持绑定姿态 = 始终闭嘴", 14.5, UI["text2"], font="cjk")
    S.text(mx + 24, y2 + 164, "原张嘴占比 82% / 72% / 76% / 78% → 现四个动作均为 100%：嘴巴全程是一条玫红唇线，不再露出深玫红内腔", 13.5, UI["mute"], font="cjk")

    # ---- HAIR strips (3 x 8 cells of 184 px = 1472 x 184) -----------------------------
    draw_section(S, 1178, "HAIR SWAY — 8-FRAME BACK / SIDE STRIPS",
                 "头发轻摆 · v12 层叠发冠与呆毛 · 后发三段逐节滞后（枢轴 z 25.4 / 21.4 / 17.6 px）· 侧发翘梢与刘海细缕跟随", UI["pink"])
    rows = [
        ("STRIP_HAIR_IDLE.PNG", "IDLE · BACK · f1 → f43",
         ["待机：48 帧一圈的缓慢轻摆，发梢左右漂移 ±0.5 px", "侧发 hair_side ±0.85°、hair_lock ±1.5°、刘海三束 ±0.6° 跟随"]),
        ("STRIP_HAIR_WALK.PNG", "WALK · BACK · f1 → f22",
         ["行走：每步左右摆 ±0.4 px（节拍 12 帧）、上下弹性 ~0.4 px", "后发骨 03 比骨 01 晚一个关键帧、幅度略大（逐节滞后）"]),
        ("STRIP_HAIR_RUN.PNG", "RUN · BACK 3/4 · f1 → f15",
         ["奔跑：后发向后飘起（相对身体 ~3.7 px，三节 17–20.5°）", "侧发后压 4.6°、刘海侧束 3.2°、蝴蝶结抖动 ~5.2°，衣摆 6.4° 随行"]),
    ]
    for i, (fn, title, lines2) in enumerate(rows):
        ry = 1224 + i * 197
        S.image(M, ry, 1472, 184, os.path.join(MOT, fn), r=10, border=UI["img_bd"], bw=1.2)
        tx = M + 1472 + 24
        tw = W - M - tx
        S.rect(tx, ry, tw, 184, UI["card"], r=16, border=UI["card_bd"], bw=1.5)
        S.text(tx + 22, ry + 40, title, 17, UI["text"], font="monob", tracking=1.04)
        S.text(tx + 22, ry + 84, lines2[0], 15.5, UI["text2"], font="cjk")
        S.text(tx + 22, ry + 116, lines2[1], 15.5, UI["text2"], font="cjk")
        S.text(tx + 22, ry + 158, "frames: strip of 8 × 184 px close-ups", 13, UI["mute"], font="mono")

    draw_footer(
        S, 1810,
        "SCRIPTS  scripts/build_characters.py · scripts/poses.py · scripts/render_motion.py  ·  looping previews: siyi/renders/motion/anim_*.gif",
        "04 / 04  ·  SECONDARY MOTION",
    )
    S.render(os.path.join(SHEETS, "04_secondary_motion_sheet.png"))


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="1,2,3,4")
    args = ap.parse_args(argv)
    todo = {s.strip() for s in args.only.split(",")}
    if "1" in todo:
        build_turnaround()
    if "2" in todo:
        build_poses()
    if "3" in todo:
        build_skin()
    if "4" in todo:
        build_motion()
    print("[sheet] done:", sorted(todo))
