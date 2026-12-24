"""Builds the 思艺 skin/texture atlas (pixel-art, 1 texel = 1 skin pixel).

Outputs (under 角色/思艺/textures/):
  protagonist_skin_atlas.png        (W x H, power of two)
  protagonist_skin_atlas_x8.png     (nearest-neighbour upscale for viewing)
  skin_layout.json                  (atlas size, region rects + UVs, palette)
Run with any Python that has numpy (e.g. Blender's bundled python).
"""
import json
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from png_util import write_png, hex_rgb, hex_arr, upscale
from paths import SIYI_TEXTURES

ROOT = os.path.dirname(HERE)
TEX_DIR = SIYI_TEXTURES
os.makedirs(TEX_DIR, exist_ok=True)

# ----------------------------------------------------------------------------
# Palette (sRGB hex)
# ----------------------------------------------------------------------------
PALETTE = {
    # hair / head (ink-black with cool highlight strands)
    "hair_base":   "#26232D",
    "hair_light":  "#484256",
    "hair_shade":  "#191720",
    "hair_deep":   "#100E16",
    # fair warm skin + soft black eyes (lash line, two dark tones, bright
    # pink-white highlight), blush and tiny mouth
    "skin_base":    "#FFE0CE",
    "skin_shade":   "#F5C6B0",
    # brow / lash line: soft dusty-rose brown, clearly lighter & warmer than the ink-black
    # pupil so the top row reads as a delicate brow line instead of part of the eyeball
    "eye_lash":     "#9C736C",
    "eye_black":    "#1F1929",
    "eye_deep":     "#352B42",
    "eye_light":    "#FFFFFF",
    "cheek_blush":  "#FAD3E0",
    "mouth_rose":   "#D96C98",
    "mouth_deep":   "#8F3F5E",
    # hair ribbon bow (magenta accent, decoupled from the eye colours)
    "ribbon_base":  "#C2427E",
    "ribbon_light": "#E0619F",
    # jacket / top
    "jacket_base":  "#F7C8DA",
    "jacket_light": "#FBD6E4",
    "jacket_shade": "#EEB1CA",
    "jacket_deep":  "#E097B6",
    "jacket_seam":  "#DA8CAC",
    "jacket_zip":   "#D17CA0",
    # pastel denim shorts
    "shorts_base":  "#82AAD6",
    "shorts_light": "#A0C1E3",
    "shorts_shade": "#6C90BA",
    "shorts_cuff":  "#C6DBF0",
    # scarf (dark dusty rose)
    "scarf_base":  "#9E4E68",
    "scarf_light": "#B2607C",
    "scarf_shade": "#873F59",
    "scarf_deep":  "#76364E",
    # cute tan band-aid on the left shin
    "bandage_base": "#EDB88C",
    "bandage_pad":  "#FFF0DC",
    "bandage_dot":  "#C98F63",
    # chunky sneakers (思艺): cool charcoal upper + collar, cream platform sole
    # with a warm-gray tread edge, cream rubber toe cap, pastel-pink tongue / tab
    "shoe_dark":   "#454550",
    "shoe_light":  "#63636F",
    "shoe_sole":   "#E9E5DD",
    "shoe_tread":  "#C7C0B5",
    "shoe_toe":    "#F5F0E6",
    "shoe_accent": "#F29BBE",
    # npc neutral gray
    "npc_gray":   "#9B9B9B",
    # render background
    "bg_dark":    "#1F1D25",
}

# char -> palette key
CHAR = {
    "h": "hair_base", "H": "hair_light", "g": "hair_shade", "G": "hair_deep",
    "W": "skin_base", "A": "skin_base", "a": "skin_shade",
    "l": "eye_lash", "k": "eye_black", "e": "eye_deep",
    "i": "eye_light", "b": "cheek_blush", "r": "mouth_rose", "m": "mouth_deep",
    "U": "ribbon_base", "V": "ribbon_light",
    "J": "jacket_base", "K": "jacket_light", "S": "jacket_shade", "D": "jacket_deep",
    "P": "jacket_seam", "Z": "jacket_zip",
    "1": "shorts_base", "2": "shorts_light", "3": "shorts_shade", "4": "shorts_cuff",
    "M": "scarf_base", "N": "scarf_light", "F": "scarf_shade", "Q": "scarf_deep",
    "B": "bandage_base", "C": "bandage_pad", "E": "bandage_dot",
    "X": "shoe_dark", "L": "shoe_light", "x": "shoe_sole", "t": "shoe_tread",
    "T": "shoe_toe", "p": "shoe_accent",
}

BG_FILL = "#2A2730"


def from_rows(rows, fill_char=None):
    """Build HxWx3 uint8 from list of equal-length strings."""
    w = len(rows[0])
    h = len(rows)
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    for y, row in enumerate(rows):
        assert len(row) == w, f"row {y} width {len(row)} != {w}: {row!r}"
        for x, ch in enumerate(row):
            if ch == ".":
                assert fill_char is not None, "unexpected '.' in pattern"
                ch = fill_char
            arr[y, x] = hex_arr(PALETTE[CHAR[ch]])
    return arr


def flat(w, h, ch):
    return from_rows([ch * w] * h)


# ----------------------------------------------------------------------------
# Region patterns (pixel-art, top row = top of face)
# ----------------------------------------------------------------------------
REGIONS = {}


def reg(name, rows, fill_char=None):
    REGIONS[name] = from_rows(rows, fill_char)


# --- head -------------------------------------------------------------------
# 8x8 cute pixel face: ink-black hair frame, warm peach skin, rosy cheeks.
# Neither the eyes NOR the mouth are painted here any more: the eyes are two separate
# 2x3-px block meshes (`Eyes` part on eye bones) and the mouth is a separate `Mouth`
# part of two stacked 2x1 blocks — the static rose lip line (`mouth_line`, on `head`)
# plus the deep-rose mouth interior (`mouth_open`, on the `mouth` bone) that is
# squashed to ~0 height when closed and grown to 1 px above the lip line to open.
# The plain skin left behind shows through whenever an eye closes.
# (The classic MC skin remap overlays `eye_open` + `mouth_line` back onto the face.)
reg("face_front", [
    "hHhhhHhh",
    "hHhhhhHh",
    "WWWWWWWW",
    "WWWWWWWW",
    "WWWWWWWW",
    "WWWWWWWW",
    "bbWWWWbb",
    "hWWWWWWh",
])

# mouth, 2x1 regions:
#   mouth_line  static lip line (rose) — the old painted smile, stays closed most of the time
#   mouth_open  open-mouth interior (deep rose) — only visible for a few frames when the
#               `mouth` bone scales the block above the lip line (reads as a 2x2 open mouth:
#               deep upper row + rose lower row)
reg("mouth_line", ["rr"])
reg("mouth_open", ["mm"])

# movable eye block, front face (2x3, reverted): the full-width 2-px brow / lash line `ll`
# (eye_lash, soft dusty-rose brown — NOT ink black any more, so the brow row never merges
# with the pupil into one huge dark block) on the TOP row, then the 2x2 ink-black pupil
# below (eye_black row + eye_deep lower row). The pure-white highlight is NOT painted here:
# it is a separate 1x1 `eye_glint` block sitting in front of the dark eye on its own
# `glint.L/.R` bone — at rest it fills the UPPER-LEFT texel of each 2x2 eye, so the
# dark eye only blinks while the highlight slides around inside it (gaze).
reg("eye_open", [
    "ll",
    "kk",
    "ee",
])
# 1x1 pure-white eye highlight (the moving glint block's front face).
reg("eye_glint", ["i"])
# flat ink-black fill for the eye block's thin side / top / bottom / back faces.
reg("eye_dark", ["kk", "kk"])

reg("head_side", [
    "hhHhhHhh",
    "hhHhhHhh",
    "hHhhhHhh",
    "hHhhhHhg",
    "hhhHhhhg",
    "hhhHhhgh",
    "hhghhhgh",
    "ggghgggg",
])

reg("head_back", [
    "hhHhhHhh",
    "hHhhhhHh",
    "hhhHhHhh",
    "hhhHhHhh",
    "hhHhhhHh",
    "hhHhhhHh",
    "hghhHhhg",
    "gghgghgg",
])

reg("head_top", [
    "hhhhhhhh",
    "hhhhhhhh",
    "hhhHHhhh",
    "hhHhhHhh",
    "hhHhhHhh",
    "hhhHHhhh",
    "hhhhhhhh",
    "hhhhhhhh",
])

reg("head_bottom", ["gggggggg"] * 8)

# small ears: pale hand-skin tone with one rosy inner pixel (outer face) + flat edges
reg("ear_side", [
    "Aa",
    "bA",
])
reg("ear_flat", [
    "AA",
    "AA",
])

# --- 3D block hair layers (thick top cap, wispy fringe strands, long locks, full back hair) ---
reg("bangs", [
    "hHhhHhhH",
    "hhHhhHhg",
])
reg("fringe_tip", [
    "hH",
    "hH",
    "hh",
    "gG",
])
reg("hair_cap", [
    "hHHhhHHh",
    "hhghhhgh",
])
reg("hair_back", [
    "hHhhhHhh",
    "hHhhhHhh",
    "hhHhhHhh",
    "hhHhhHhh",
    "hhhHhHhh",
    "hhhHhHhh",
    "hhghhhgg",
    "gggghggg",
])
reg("hair_long", [
    "hHhhHh",
    "hHhhHh",
    "hhHhhh",
    "hhHhhh",
    "hHhhHh",
    "hHhhHh",
    "hHhhHh",
    "hhHhhh",
    "hhHhhh",
    "hhhHhh",
    "ghhghg",
    "gghggg",
])
reg("hair_lock", [
    "hHh",
    "hHh",
    "hhh",
    "hhH",
    "hHh",
    "hhh",
    "hhg",
    "hgh",
    "ghg",
    "gGg",
])
reg("hair_slab", [
    "hHhh",
    "hHhh",
    "hhHh",
    "hhHh",
    "hhhg",
    "ghhg",
])
reg("hair_flat", ["hh", "hg"])
reg("hair_dark_flat", ["gg", "GG"])

# --- cropped jacket (10 rows; ribbed hem uses jacket_hem) -------------------
reg("jacket_front", [
    "KKKKKKKKK",
    "SJJJWJJJS",
    "SDDJZJDDS",
    "SDDJZJDDS",
    "SDDJZJDDS",
    "SDDJZJDDS",
    "SDDJZJDDS",
    "SDDDZJDDS",
    "SDDJZJDDS",
    "DDDDZDDDD",
])

reg("jacket_back", [
    "KKKKKKKKK",
    "JJJJJJJJJ",
    "SDDJJJDDS",
] + ["SJJJSJJJS"] * 6 + [
    "SSSSSSSSS",
])

reg("jacket_side", [
    "KKKKK",
] + ["SDDDS"] * 8 + [
    "SSSSS",
])

reg("jacket_top", ["KKKKKKKKK"] * 5)
reg("jacket_flat", ["JJ", "JJ"])
reg("jacket_hem", ["DSDSDSDSD", "DSDSDSDSD"])
reg("hood", [
    "KKKKKKK",
    "JJJPJJJ",
    "JJJPJJJ",
    "SSSPSSS",
])
reg("sleeve_upper", ["SJJJD"] * 4)
reg("sleeve_fore", ["DJJS"] * 4)
reg("cuff", ["DSDS", "SDSD", "DSDS", "SDSD"])
reg("hand", ["AAA", "AAA", "aaa"])

# --- scarf (dark dusty rose) ------------------------------------------------
reg("scarf_wrap_front", [
    "NNNNNNNNNN",
    "MNMMNMMNMM",
    "FFFFFFFFFF",
])
reg("scarf_wrap_back", [
    "NNNNNNNNNN",
    "MMNMMNMMNM",
    "FFFFFFFFFF",
])
reg("scarf_wrap_side", [
    "NNNNNN",
    "MNMMNM",
    "FFFFFF",
])
reg("scarf_top", [
    "NMMN",
    "MMMM",
    "MMMM",
    "FFFF",
])
reg("scarf_tail", [
    "FMMN",
    "FMMN",
    "FMMN",
    "QFFM",
])
reg("scarf_tip", [
    "FMMN",
    "FMMN",
    "FMMN",
    "MQMQ",
])
reg("scarf_side", [
    "NM",
    "MF",
    "MF",
    "FQ",
])
reg("scarf_dark", ["FF", "FF"])

# --- pastel denim shorts (static two-leg shorts: yoke + legs + cuffs + gusset) --
# shorts_leg: front/back panel, 9x3 texels (fly seam + symmetric denim mottling),
# used on the hip yoke front.
reg("shorts_leg", [
    "311111113",
    "112131211",
    "211131112",
])
# shorts_side: 6x3 side/top/bottom panels (mottled denim), also the leg boxes.
reg("shorts_side", [
    "311113",
    "121121",
    "211112",
])
# shorts_cuff: pale rolled cuff lip (top row pale, bottom row pale with shaded ends).
reg("shorts_cuff", [
    "44444",
    "34443",
])
# shorts_flat: 2x2 flat darker denim (crotch gusset backing the leg split + inner
# leg walls), so the split between the two legs reads as a dark inseam, never a hole.
reg("shorts_flat", ["33", "33"])

# --- warm skin legs + band-aid + hair ribbon --------------------------------
reg("leg_skin", ["WWWW"] * 6)
reg("bandage_strip", [
    "BEBBBEB",
    "EBBBBBE",
])
reg("bandage_pad", [
    "CCC",
    "CCC",
    "CCC",
])
# --- chunky block sneakers (dark upper, pale platform sole, pink accent) ---
reg("shoe", ["XX", "XX"])                 # charcoal upper (sides / top / flat faces)
reg("shoe_toe", ["TT", "TT"])             # cream rubber toe cap
reg("shoe_collar", ["LL", "LL"])          # padded collar rim (lighter charcoal)
reg("shoe_tongue", ["XppX", "XppX"])      # pink tongue between the dark eyestays
reg("shoe_heel", ["XppX", "XXXX"])        # pink pull tab on the charcoal heel
reg("shoe_sole", ["xx", "xt"])            # cream midsole over a warm-gray tread edge
reg("ribbon_loop", ["UV", "VU"])
reg("ribbon_knot", ["VU", "UU"])

# ----------------------------------------------------------------------------
# Shelf packing with 2px gutters, 1px edge padding per region
# ----------------------------------------------------------------------------
ATLAS_W = 64
GAP = 2

order = sorted(REGIONS.keys(), key=lambda n: (-REGIONS[n].shape[0], -REGIONS[n].shape[1], n))
# Regions added after the original 50 are packed AFTER the regular shelf order so
# that the historical regions #1-50 keep their exact rects and legend numbers.
LATE_REGIONS = ["eye_open", "eye_dark", "mouth_line", "mouth_open", "eye_glint"]
order = [n for n in order if n not in LATE_REGIONS] + [n for n in LATE_REGIONS if n in REGIONS]
rects = {}
x = GAP
y = GAP
row_h = 0
for name in order:
    h, w, _ = REGIONS[name].shape
    if x + w + GAP > ATLAS_W:
        x = GAP
        y += row_h + GAP
        row_h = 0
    rects[name] = (x, y, w, h)
    x += w + GAP
    row_h = max(row_h, h)
used_h = y + row_h + GAP


def next_pow2(v):
    p = 1
    while p < v:
        p *= 2
    return p


ATLAS_H = max(64, next_pow2(used_h))

canvas = np.zeros((ATLAS_H, ATLAS_W, 3), dtype=np.uint8)
canvas[:, :] = hex_arr(BG_FILL)

for name, (rx, ry, w, h) in rects.items():
    pat = REGIONS[name]
    canvas[ry:ry + h, rx:rx + w] = pat
    # 1px edge padding (clamped) into the gutter
    if ry - 1 >= 0:
        canvas[ry - 1, rx:rx + w] = pat[0]
    if ry + h < ATLAS_H:
        canvas[ry + h, rx:rx + w] = pat[-1]
    if rx - 1 >= 0:
        canvas[ry:ry + h, rx - 1] = pat[:, 0]
        if ry - 1 >= 0:
            canvas[ry - 1, rx - 1] = pat[0, 0]
        if ry + h < ATLAS_H:
            canvas[ry + h, rx - 1] = pat[-1, 0]
    if rx + w < ATLAS_W:
        canvas[ry:ry + h, rx + w] = pat[:, -1]
        if ry - 1 >= 0:
            canvas[ry - 1, rx + w] = pat[0, -1]
        if ry + h < ATLAS_H:
            canvas[ry + h, rx + w] = pat[-1, -1]

atlas_path = os.path.join(TEX_DIR, "protagonist_skin_atlas.png")
write_png(atlas_path, canvas)
write_png(os.path.join(TEX_DIR, "protagonist_skin_atlas_x8.png"), upscale(canvas, 8))

layout = {
    "atlas": "protagonist_skin_atlas.png",
    "width": ATLAS_W,
    "height": ATLAS_H,
    "note": "Pixel-art skin atlas. 1 texel = 1 Minecraft-style skin pixel. UV origin bottom-left.",
    "palette": PALETTE,
    "regions": {},
}
for name, (rx, ry, w, h) in sorted(rects.items(), key=lambda kv: (kv[1][1], kv[1][0])):
    layout["regions"][name] = {
        "x": rx, "y": ry, "w": w, "h": h,
        "uv": [round(rx / ATLAS_W, 6), round(1 - (ry + h) / ATLAS_H, 6),
               round((rx + w) / ATLAS_W, 6), round(1 - ry / ATLAS_H, 6)],
    }

with open(os.path.join(TEX_DIR, "skin_layout.json"), "w", encoding="utf-8") as f:
    json.dump(layout, f, indent=2)

print(f"ATLAS {ATLAS_W}x{ATLAS_H}, regions={len(rects)}, used_h={used_h}")
for n, r in sorted(rects.items(), key=lambda kv: (kv[1][1], kv[1][0])):
    print(f"  {n:18s} {r}")


