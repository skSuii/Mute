"""Build the 16 named classmates in 思艺's pixel-atlas voxel style -> 角色/<名字>/<名字>.blend  (v6)

Same technique / look as 思艺 (voxel_characters.blend):
  * every character has ONE 64 x H pixel-art skin atlas (1 texel = 1 skin px, 8x8 face with
    rose lip + blush; the eyes are separate movable blocks, see below), packed into a Closest-filtered
    FlatPBR material (Roughness 0.82 / Specular 0.20, exactly like M_Protagonist_Skin_FlatPBR)
  * chunky 1-px-grid voxel boxes: 8x8x8 head cube, 9x5x12 torso + ribbed hem band, thick
    sleeves with ribbed cuffs, chunky 5-box sneakers (white midsole / toe cap / tongue / heel
    tab), 思艺-style layered block hair (top cap, wispy fringe strands, side slabs, long back
    planks, big 3D ribbon bows), small skin ears
  * gender is still readable at a glance: girls get lash-lined round eyes, blush, rose smile,
    bow / clip / ponytail / twin tails / buns, pleated skirt + knee socks + Mary-Jane strap;
    boys get straight brows, calmer eyes, no blush, muted mouth, short/buzz hair, trousers
  * rig = the 路人 RIG_NPC core (20 bones) + 思艺's 4 face bones (eye.L / eye.R / glint.L / glint.R)
    + 思艺's 6 hair bones (hair_bangs / hair_lock.L / hair_lock.R / hair_back.01-.03)
    = 30 bones, with 思艺's blink + gaze tracks and hair-sway keys appended to the four NPC_* actions
    (222 fcurves each: 140 core + 20 eye + 20 glint + 42 hair):
      - `Eyes` part: two 2x3 eye blocks (white sclera, pale lower line) bound to eye.L / eye.R
        (blink = scale Z 0.10 around the bottom edge z 26.0, same as 思艺)
      - two 1x1 black pupil blocks bound to glint.L / glint.R (children of the eye bones):
        at rest they sit in the middle-left texel of each eye; Idle slides them +1 px right,
        Wave slides them -1 px down (the same gaze tracks as 思艺; Walk/Run stay at rest)
      - v8 hair sway: fringe strands -> hair_bangs; temple locks split at the pivot -> hair_lock.L/.R;
        back hair / ponytail / twin tails / low bun split along hair_back.01->.02->.03 (style-specific
        pivots, see HAIR_RIG_SPECS); the same hair_pose keys as 思艺 (Idle/Wave drift, Walk sway,
        Run streaming back) -> T-pose rest look unchanged
Outputs (one self-contained folder per character):
  角色/<名字>/<名字>.blend
  角色/<名字>/textures/<名字>_atlas.png
  角色/<名字>/renders/<名字>.png

Run:  blender --background --factory-startup --python scripts/build_classmates_v6.py
      optional after `--`:  --no-render    --only 罗杰,林伊伊
"""
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import classmates_roster as R  # noqa: E402
from png_util import hex_rgb, write_png  # noqa: E402

ROOT = os.path.dirname(HERE)
ROLES_DIR = os.path.join(ROOT, "角色")
BASE_BLEND = os.path.join(ROLES_DIR, "路人", "路人.blend")


def char_dirs(name):
    """Per-character output folders: 角色/<名字>/{,textures,renders}."""
    cd = os.path.join(ROLES_DIR, name)
    return cd, os.path.join(cd, "textures"), os.path.join(cd, "renders")

U = 0.05625
FACE_KEYS = ["-y", "+y", "-x", "+x", "+z", "-z"]
FACE_VERTS = {
    "-y": [0, 1, 5, 4],   # front  (character faces -Y)
    "+y": [3, 2, 6, 7],   # back
    "-x": [2, 0, 4, 6],   # character's right side
    "+x": [1, 3, 7, 5],   # character's left side
    "+z": [4, 5, 7, 6],   # top
    "-z": [0, 2, 3, 1],   # bottom (lower 4 verts, normal -Z)
}

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DO_RENDER = "--no-render" not in argv
ONLY = None
if "--only" in argv:
    ONLY = set(argv[argv.index("--only") + 1].split(","))


# ----------------------------------------------------------------------------
# Colour helpers
# ----------------------------------------------------------------------------
def hex_to_lin(h):
    def f(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = hex_rgb(h)
    return (f(r), f(g), f(b))


def mixc(a, b, t):
    ca, cb = hex_rgb(a), hex_rgb(b)
    c = [round(ca[i] + (cb[i] - ca[i]) * t) for i in range(3)]
    return "#%02X%02X%02X" % tuple(max(0, min(255, v)) for v in c)


def lighten(c, t):
    return mixc(c, "#FFFFFF", t)


def darken(c, t):
    return mixc(c, "#17131C", t)


def lum(c):
    r, g, b = hex_rgb(c)
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255.0


def MX(s, a, b):
    return (a, b) if s > 0 else (-b, -a)


# ----------------------------------------------------------------------------
# Per-character palette (universal pattern letters -> hex)
# ----------------------------------------------------------------------------
def make_palette(sex, cfg, is_teacher):
    skin = cfg.get("skin", "#FFE2D0" if is_teacher else "#FFE0CE")
    hair = cfg["hair"]
    if lum(hair) > 0.30:
        hair = darken(hair, 0.18)          # pull browns down to 思艺's deep ink-ish tones
    top = cfg["top"]
    skirt = (sex == "f") and (is_teacher or cfg.get("bottom_type") == "skirt")
    bottom = cfg.get("skirt", "#6F8FB8") if skirt else cfg["bottom"]
    accent = cfg.get("accent", "#F7A8B8")
    tie = cfg.get("tie") or accent
    socks = cfg.get("socks", "#FFF7EA")
    shoe = cfg.get("shoe", "#F5F0E8")
    sole = cfg.get("sole", "#EFE9DF")
    lip = cfg.get("lip", "#E07896" if sex == "f" else "#B86B5E")
    return {
        "h": hair, "H": lighten(hair, 0.22), "g": darken(hair, 0.26), "G": darken(hair, 0.46),
        "W": skin, "a": darken(skin, 0.10), "A": skin,
        # eye colours (v10): 思艺's exact ink-black eye + pure-white glint (same block rig
        # and same 2x3-px eye: lash row `l` / ink-black `k` / deep `e`, glint `i` white)
        "l": "#9C736C", "k": "#1F1929", "e": "#352B42", "i": "#FFFFFF",
        "b": cfg.get("blush") or (("#FAD3E0") if sex == "f" else skin),
        "r": lip, "m": darken(lip, 0.16),
        "J": top, "K": lighten(top, 0.22), "S": darken(top, 0.13), "D": darken(top, 0.30),
        "1": bottom, "2": lighten(bottom, 0.24), "3": darken(bottom, 0.17), "4": darken(bottom, 0.34),
        "w": "#FFF7EA", "v": "#EFE2CE",
        "o": "#F2C25C", "O": "#FFE7A6", "q": "#E07A6A",
        "p": accent, "P": lighten(accent, 0.34), "u": darken(accent, 0.20), "U": darken(accent, 0.38),
        "y": tie, "Y": lighten(tie, 0.28), "n": lighten(tie, 0.58),
        "c": socks, "C": darken(socks, 0.14), "x": accent,
        "X": shoe, "L": lighten(shoe, 0.16), "Z": sole, "z": darken(sole, 0.22), "T": lighten(sole, 0.42),
        "F": cfg.get("glasses_frame", "#D9A45F"),
    }


def arr(rows, pal):
    w = len(rows[0])
    h = len(rows)
    out = np.zeros((h, w, 3), dtype=np.uint8)
    for y, row in enumerate(rows):
        assert len(row) == w, f"row {y}: {len(row)} != {w}: {row!r}"
        for x, ch in enumerate(row):
            out[y, x] = hex_rgb(pal[ch])
    return out


# ----------------------------------------------------------------------------
# Pixel-art regions shared by every classmate (思艺's exact hair/head patterns)
# ----------------------------------------------------------------------------
GIRL_FACE = [
    "hHhhhHhh",
    "hHhhhhHh",
    "WggWWggW",
    "WWWWWWWW",
    "WWWWWWWW",
    "WWWWWWWW",
    "bbWrrWbb",
    "hWWWWWWh",
]
BOY_FACE = [
    "hHhhhHhh",
    "hHhhhhHh",
    "WggWWggW",
    "WWWWWWWW",
    "WWWWWWWW",
    "WWWWWWWW",
    "WWWmmWWW",
    "WWWWWWWW",
]


def face_rows(sex, glasses, is_teacher):
    rows = list(GIRL_FACE if (sex == "f" or is_teacher) else BOY_FACE)
    if glasses:
        for r in (3, 4, 5):
            s = rows[r]
            # lens frame: F at cols 0,3,4,7 ; keep the eye pixels inside cols 1-2 / 5-6
            rows[r] = "F" + s[1:3] + "FF" + s[5:7] + "F"
    return rows


COMMON_REGIONS = {
    "head_side": [
        "hhHhhHhh", "hhHhhHhh", "hHhhhHhh", "hHhhhHhg",
        "hhhHhhhg", "hhhHhhgh", "hhghhhgh", "ggghgggg",
    ],
    "head_back": [
        "hhHhhHhh", "hHhhhhHh", "hhhHhHhh", "hhhHhHhh",
        "hhHhhhHh", "hhHhhhHh", "hghhHhhg", "gghgghgg",
    ],
    "head_top": [
        "hhhhhhhh", "hhhhhhhh", "hhhHHhhh", "hhHhhHhh",
        "hhHhhHhh", "hhhHHhhh", "hhhhhhhh", "hhhhhhhh",
    ],
    "ear_side": ["Aa", "bA"],
    "ear_flat": ["AA", "AA"],
    "bangs": ["hHhhHhhH", "hhHhhHhg"],
    "fringe_tip": ["hH", "hH", "hh", "gG"],
    "hair_cap": ["hHHhhHHh", "hhghhhgh"],
    "hair_back": [
        "hHhhhHhh", "hHhhhHhh", "hhHhhHhh", "hhHhhHhh",
        "hhhHhHhh", "hhhHhHhh", "hhghhhgg", "gggghggg",
    ],
    "hair_long": [
        "hHhhHh", "hHhhHh", "hhHhhh", "hhHhhh", "hHhhHh", "hHhhHh",
        "hHhhHh", "hhHhhh", "hhHhhh", "hhhHhh", "ghhghg", "gghggg",
    ],
    "hair_lock": [
        "hHh", "hHh", "hhh", "hhH", "hHh", "hhh", "hhg", "hgh", "ghg", "gGg",
    ],
    "hair_slab": ["hHhh", "hHhh", "hhHh", "hhHh", "hhhg", "ghhg"],
    "hair_flat": ["hH", "hg"],
    "hair_dark_flat": ["gg", "GG"],
    "bow_loop": ["pP", "Pp"],
    "bow_knot": ["Pu", "uu"],
    "accent_flat": ["pp", "pp"],
    "gold_flat": ["oO", "oo"],
    "pearl": ["wv", "vw"],
    "hand": ["WWW", "WWW", "aaa"],
    "jacket_flat": ["JJ", "JJ"],
    "cuff": ["DSDS", "SDSD", "DSDS", "SDSD"],
    "top_hem": ["DSDSDSDSD", "SDSDSDSDS"],
    "top_top": ["KKKKKKKKK"] * 5,
    "top_flat": ["JJ", "JJ"],
    "top_side": ["SJJJS"] * 11 + ["DSDSD"],
    "hood": ["KKKKKKK", "JJJPJJJ", "JJJPJJJ", "SSSPSSS"],
    "sleeve_upper": ["SJJJD"] * 4,
    "sleeve_fore": ["DJJS"] * 4,
    "leg_skin": ["WWWW"] * 6,
    "pants_leg": ["3121", "3121", "3111", "3121", "3121", "3111", "3121", "3121"],
    "track_leg": ["12w1", "12w1", "12w1", "12w1", "12w1", "12w1", "12w1", "12w1"],
    "sock_leg": ["xxxx", "cccc", "cCcc", "ccCc", "cCcc", "CCCC"],
    "skirt_pleat": ["213121312"] * 4,
    "skirt_hem": ["wwwwwwwww"] * 2,
    "shoe": ["XX", "XX"],
    "shoe_toe": ["TT", "TT"],
    "shoe_collar": ["LL", "LL"],
    "shoe_tongue": ["XppX", "XppX"],
    "shoe_heel": ["XppX", "XXXX"],
    "shoe_sole": ["ZZ", "Zz"],
}


def grid(h=12, w=9, row="SJJKJJKJS"):
    return [list(row) for _ in range(h)]


def sets(g, r, c, s):
    for i, ch in enumerate(s):
        if ch != ".":
            assert 0 <= r < len(g), (r, len(g))
            assert 0 <= c + i < len(g[0]), (r, c + i, len(g[0]))
            g[r][c + i] = ch


def torso_patterns(sex, cfg, is_teacher):
    """Return dict: top_front, top_back, top_side, top_top, top_flat, top_hem, hood, sleeve_*, cuff, jacket_flat."""
    outfit = "cardigan" if is_teacher else cfg.get("outfit", "polo")
    girl = (sex == "f") or is_teacher

    # ---------------- front ----------------
    if outfit == "polo":
        g = grid()
        sets(g, 0, 0, "wwwKaKwww")
        sets(g, 1, 1, "wwJaJww")
        sets(g, 2, 3, "wKw")
        for r in range(3, 11):
            g[r][4] = "K"
        for r in (4, 6, 8):
            g[r][4] = "o"
        sets(g, 3, 6, "oo")
        sets(g, 4, 6, "qo")
        if girl:
            sets(g, 1, 2, "pPuPp")
            sets(g, 2, 4, "u")
        g[11] = list("DSDSDSDSD")
    elif outfit == "hoodie":
        g = grid(row="SJJJJJJJS")
        sets(g, 0, 3, "DDD")
        for r in range(1, 6):
            g[r][3] = "w"
            g[r][5] = "w"
        sets(g, 2, 1, "pP")
        sets(g, 3, 1, "Pu")
        sets(g, 7, 2, "SSSSS")
        for r in (8, 9):
            sets(g, r, 2, "S")
            sets(g, r, 3, "KKK")
            sets(g, r, 6, "S")
        sets(g, 10, 2, "SSSSS")
        g[11] = list("DSDSDSDSD")
    else:  # cardigan
        g = grid()
        for r in range(0, 11):
            sets(g, r, 3, "vwv")
        sets(g, 0, 2, "wwwww")
        sets(g, 1, 2, "wvwvw")                        # cols 2..6 = collar wing + vwv + wing
        for r in range(2, 11):
            g[r][2] = "D"
            g[r][6] = "D"
        for r in (2, 4, 6, 8, 10):
            g[r][4] = "o"
        if not girl:
            if cfg.get("tie"):
                g[1][4] = "Y"
                for r in range(2, 7):
                    g[r][4] = "y"
                g[4][4] = "n"
                g[6][4] = "n"
        else:
            sets(g, 1, 2, "pPuPp")
            g[2][4] = "u"
        for r in (7, 8):
            sets(g, r, 0, "KK")
            sets(g, r, 7, "KK")
        if is_teacher:
            sets(g, 3, 6, "Ow")
            sets(g, 4, 6, "wo")
            g[2][4] = "O"
            g[5][6] = "o"
            g[6][6] = "q"
            g[5][7] = "o"
        else:
            sets(g, 3, 6, "oo")
            sets(g, 4, 6, "qo")
        g[11] = list("DSDSDSDSD")
    front = ["".join(r) for r in g]

    # ---------------- back ----------------
    if outfit == "polo":
        b = grid()
        sets(b, 0, 3, "SDDDS")
        for r in range(1, 11):
            b[r][4] = "S"
        b[11] = list("DSDSDSDSD")
    elif outfit == "hoodie":
        b = grid(row="SJJJJJJJS")
        sets(b, 0, 2, "KKKKK")
        sets(b, 1, 1, "KKKKKKK")
        sets(b, 2, 1, "KKKKKKK")
        sets(b, 3, 2, "SSSSS")
        sets(b, 4, 3, "SJS")
        b[11] = list("DSDSDSDSD")
    else:
        b = grid()
        for r in range(1, 11):
            b[r][4] = "S"
        b[11] = list("DSDSDSDSD")
    back = ["".join(r) for r in b]

    out = {k: list(v) for k, v in COMMON_REGIONS.items()}
    out["top_front"] = front
    out["top_back"] = back
    return out


# ----------------------------------------------------------------------------
# Hair geometry (思艺's chunky slab language) -- returns list of boxes for the Head part
# ----------------------------------------------------------------------------
def hair_boxes(sex, cfg, is_teacher):
    style = "teacher" if is_teacher else cfg["style"]
    boxes = []

    def side_bone(s):
        """v10: sway bone for the trailing side hair slabs (character's left = +X)."""
        return "hair_side.L" if s > 0 else "hair_side.R"

    def hb(x0, x1, y0, y1, z0, z1, reg="hair_flat", f=None, b=None, l=None, r=None,
           t="hair_dark_flat", d="hair_dark_flat", rot=None, w="head"):
        boxes.append(dict(mn=(x0, y0, z0), mx=(x1, y1, z1), w=w, reg=reg, faces={
            "-y": f or reg, "+y": b or reg, "-x": l or reg, "+x": r or reg, "+z": t, "-z": d}, rot=rot))

    def cap(ov, ztop, yfront, yback, zbot=32.0):
        hb(-4 - ov, 4 + ov, yfront, yback, zbot, ztop, "hair_flat",
           f="hair_cap", b="hair_cap", l="hair_cap", r="hair_cap", t="head_top")

    def sbox(s, xa, xb, y0, y1, z0, z1, reg="hair_flat", **kw):
        x0, x1 = MX(s, xa, xb)
        if "outer" in kw:
            outer = kw.pop("outer")
            if outer:
                if s > 0:
                    kw["r"] = outer
                else:
                    kw["l"] = outer
        hb(x0, x1, y0, y1, z0, z1, reg, **kw)

    def strands(items, y0=-4.88, y1=-4.52, top=32.03, side="hair_dark_flat", w="hair_bangs"):
        for x0, x1, z0, reg in items:
            hb(x0, x1, y0, y1, z0, top, "hair_flat", f=reg, l=side, r=side, t=side, w=w)

    def fringe_base(z0, y0=-4.56, y1=-3.98, x0=-4.22, x1=4.22):
        # v12: shorter, recessed upper fringe band -> no longer a full-width visor
        hb(x0, x1, y0, y1, z0, 32.02, "hair_flat", f="bangs", t="hair_dark_flat")

    # --- v8 hair-sway helpers (思艺's 6 hair bones, same parenting / splitting rules) ---
    def _vcut(spec, t0, t1):
        """Sub-rect UV spec: slice the region's V range to (t0, t1) (0 = bottom, 1 = top).
        Used by the split hair boxes so the pixel pattern continues seamlessly across pieces
        (same mapping as the original single box -> unchanged T-pose look)."""
        d = dict(spec) if isinstance(spec, dict) else {"r": spec}
        d["v"] = (t0, t1)
        return d

    def split_lock(s, x0, x1, y0, y1, zb, zp, zt=32.0, b="hair_slab"):
        """Face-framing temple lock split like 思艺's: fixed upper part on `head`
        (zp..zt), swinging lower part on hair_lock.L/.R (zb..zp, same silhouette + a V-sliced
        UV continuation so the T-pose pixel look is unchanged) + a 0.6-px hinge band
        (zp..zp+0.6) inset 0.04 px and tucked inside the fixed upper part."""
        outer = "r" if s > 0 else "l"
        kw = dict(f="hair_lock", b=b)
        kw[outer] = "hair_lock"
        xa, xb = MX(s, x0, x1)
        t_split = max(0.0, min(1.0, (zp - zb) / (zt - zb)))
        up = {k: _vcut(v, t_split, 1.0) for k, v in kw.items()}
        lo = {k: _vcut(v, 0.0, t_split) for k, v in kw.items()}
        hb(xa, xb, y0, y1, zp, zt, "hair_flat", w="head", **up)
        bone = "hair_lock.L" if s > 0 else "hair_lock.R"
        hb(xa, xb, y0, y1, zb, zp, "hair_flat", w=bone, **lo)
        xi0, xi1 = MX(s, x0 + 0.04, x1 - 0.04)
        hb(xi0, xi1, y0 + 0.04, y1 - 0.04, zp, min(zp + 0.6, zt), "hair_flat", w=bone, **kw)
        # hidden tongue rigid with the fixed upper part: hangs down inside the swinging lower
        # part (0.05 px inside it -> invisible in T-pose) and seals the thin wedge that would
        # otherwise open at the back of the joint when the lower part swings
        xt0, xt1 = MX(s, x0 + 0.05, x1 - 0.05)
        hb(xt0, xt1, y0 + 0.05, y1 - 0.05, max(zb, zp - 0.8), zp + 0.05, "hair_flat", w="head", **kw)

    def split_back_plate(x0, x1, y0, y1, zb, zt, h, f="hair_flat", b="hair_back",
                         l="hair_slab", r="hair_slab"):
        """Back-hair plank split along hair_back.01 -> .02 -> .03 like 思艺's, but built
        silhouette-preserving: every link has a full-size main body (H2..H1, H3..H2, zb..H3)
        with the V-sliced UVs of the original plank (same pixel pattern as before), plus a
        0.6-px hinge band at its top, inset 0.04 px and tucked inside the piece above.
        h = (H1, H2, H3) pivots; fixed top H1..zt stays on `head`."""
        H1, H2, H3 = h
        ov, ins = 0.6, 0.04

        def t_of(z):
            return max(0.0, min(1.0, (z - zb) / (zt - zb)))

        def main(z0, z1, bone):
            if z1 <= z0 + 1e-6:
                return
            t0, t1 = t_of(z0), t_of(z1)
            hb(x0, x1, y0, y1, z0, z1, "hair_flat",
               f=_vcut(f, t0, t1), b=_vcut(b, t0, t1), l=_vcut(l, t0, t1), r=_vcut(r, t0, t1),
               t="hair_dark_flat", d="hair_dark_flat", w=bone)

        def band(z0, z1, bone):
            if z1 <= z0 + 1e-6:
                return
            hb(x0 + ins, x1 - ins, y0 + ins, y1 - ins, z0, z1, "hair_flat",
               f=f, b=b, l=l, r=r, t="hair_dark_flat", d="hair_dark_flat", w=bone)

        def tongue(z_top, depth, bone):
            """Hidden filler rigid with the piece ABOVE a joint: hangs `depth` px down inside
            the piece below (0.05 px inside it -> invisible in T-pose) and seals the thin wedge
            that opens at the back of the joint when the lower piece swings."""
            if depth <= 0.02:
                return
            d = 0.05
            hb(x0 + d, x1 - d, y0 + d, y1 - d, z_top - depth, z_top + 0.05, "hair_flat",
               f=f, b=b, l=l, r=r, t="hair_dark_flat", d="hair_dark_flat", w=bone)

        if zt > H1 + 1e-6:
            main(H1, zt, "head")
            tongue(H1, min(1.0, H1 - H2 - 0.05), "head")
        main(H2, H1, "hair_back.01")
        band(H1, min(zt, H1 + ov), "hair_back.01")
        tongue(H2, min(1.0, H2 - (H3 if zb < H3 - 1e-6 else zb) - 0.05), "hair_back.01")
        if zb < H3 - 1e-6:
            main(H3, H2, "hair_back.02")
            band(H2, H2 + ov, "hair_back.02")
            main(zb, H3, "hair_back.03")
            band(H3, H3 + ov, "hair_back.03")
            tongue(H3, min(1.0, H3 - zb - 0.02), "hair_back.02")
        else:
            main(zb, H2, "hair_back.02")
            band(H2, H2 + ov, "hair_back.02")

# --- v12 de-helmet helpers (layered crown, airy fringe, loose wisps) --------
    def crown(tall=0.85, yf=-4.45, yb=4.80, bow=False):
        """Layered asymmetric crown: overlapping swept crest + side lobe + top ridge +
        two rotated flyaway tufts on a slightly narrower base band. Replaces the old
        full-width flat `cap()` slab so the top reads as combed hair, not a helmet lid."""
        z = 32.0
        hb(-4.26, 4.26, yf + 0.10, yb - 0.06, z, z + 0.52, "hair_flat",
           f="hair_cap", b="hair_cap", l="hair_cap", r="hair_cap", t="hair_dark_flat")
        c1 = z + 0.52 + tall * 0.80
        c2 = z + 0.52 + tall * 0.50
        # tall swept crest (offset to the character's right / back)
        hb(-4.02, 0.28, yf, yb - (1.15 if bow else 0.55), z + 0.52, c1, "hair_flat",
           f="hair_cap", b="hair_cap", l="hair_cap", r="hair_cap", t="hair_cap")
        # right-front side lobe, lower and shifted forward
        hb(-0.42, 4.06, yf + (0.45 if bow else 0.18), yb - (0.85 if bow else 0.02), z + 0.52, c2, "hair_flat",
           f="hair_cap", b="hair_cap", l="hair_cap", r="hair_cap", t="hair_cap")
        # top ridge (left of centre; carries the `head_top` swirl)
        rz = c1 + tall * 0.24
        hb(-3.00, 0.62, yf + 0.42, yb - (1.85 if bow else 1.10), c1 - 0.04, rz, "hair_flat",
           f="hair_cap", b="hair_cap", l="hair_cap", r="hair_cap", t="head_top")
        # rotated flyaway tufts — break the horizontal top line
        hb(0.98, 2.98, yf + 0.32, 0.62, c2 - 0.18, c2 + tall * 0.60, "hair_flat",
           f="hair_cap", b="hair_cap", l="hair_cap", r="hair_cap", t="hair_cap", rot=("Y", -16))
        hb(-3.42, -1.92, yf + 0.78, 0.18, rz - 0.24, rz + tall * 0.30 + 0.24, "hair_flat",
           f="hair_cap", b="hair_cap", l="hair_cap", r="hair_cap", t="hair_cap", rot=("Y", 13))

    def wisp(a, b, zb, zt, reg="fringe_tip", ang=12, y0=-4.97, y1=-4.59, w="hair_bangs"):
        """Thin slanted stray strand lying in front of the fringe plane."""
        hb(a, b, y0, y1, zb, zt, "hair_flat", f=reg, l="hair_dark_flat", r="hair_dark_flat",
           t="hair_dark_flat", w=w, rot=("Y", ang))

    # --- shared fringe recipes (front wisps) ---
    def fr_side():
        fringe_base(31.05)
        strands([(-4.28, -2.95, 29.55, "hair_lock"), (-2.80, -1.55, 30.10, "fringe_tip"),
                 (-1.20, 0.10, 30.45, "fringe_tip"), (0.30, 1.65, 30.05, "fringe_tip"),
                 (1.85, 3.20, 29.65, "fringe_tip"), (3.42, 4.28, 29.20, "hair_lock")])
        wisp(0.55, 2.80, 30.00, 32.02, "fringe_tip", -17)
        wisp(-3.25, -2.45, 29.35, 31.80, "fringe_tip", 8)

    def fr_straight():
        fringe_base(30.75)
        for a, b, zb in [(-4.26, -3.16, 29.90), (-3.05, -2.02, 29.62), (-1.90, -0.86, 29.80),
                         (-0.72, 0.28, 29.56), (0.42, 1.42, 29.78), (1.55, 2.58, 29.60),
                         (2.72, 3.72, 29.84), (3.84, 4.28, 29.45)]:
            strands([(a, b, zb, "fringe_tip")])
        wisp(-1.55, 0.35, 30.55, 32.02, "fringe_tip", 6)
        wisp(2.25, 3.60, 29.55, 31.95, "hair_lock", -14)

    def fr_messy():
        fringe_base(31.00)
        strands([(-4.28, -3.10, 29.30, "fringe_tip"), (-2.98, -1.85, 30.15, "fringe_tip"),
                 (-1.70, -0.55, 29.42, "fringe_tip"), (-0.40, 0.75, 30.30, "fringe_tip"),
                 (0.90, 2.05, 29.48, "fringe_tip"), (2.20, 3.25, 30.05, "fringe_tip"),
                 (3.40, 3.85, 29.25, "fringe_tip"), (3.95, 4.28, 30.40, "hair_lock")])
        wisp(-2.65, -0.65, 30.35, 32.02, "fringe_tip", 15)
        wisp(1.10, 3.10, 30.15, 31.95, "fringe_tip", -19)

    def fr_soft():
        fringe_base(31.05)
        strands([(-4.26, -2.95, 30.05, "fringe_tip"), (-2.82, -1.55, 30.38, "fringe_tip"),
                 (-1.42, -0.25, 30.12, "fringe_tip"), (-0.10, 1.10, 30.42, "fringe_tip"),
                 (1.25, 2.55, 30.18, "fringe_tip"), (2.70, 3.85, 30.36, "fringe_tip"),
                 (3.92, 4.28, 29.80, "hair_lock")])
        wisp(1.00, 2.90, 29.85, 32.02, "fringe_tip", -13)

    def fr_curtain():
        fringe_base(30.95)
        strands([(-4.28, -3.15, 29.95, "fringe_tip"), (-3.02, -1.95, 29.42, "fringe_tip"),
                 (-1.80, -0.62, 28.95, "fringe_tip")])
        strands([(0.78, 1.95, 28.95, "fringe_tip"), (2.08, 3.12, 29.45, "fringe_tip"),
                 (3.25, 4.26, 30.00, "fringe_tip")])
        wisp(-3.05, -1.55, 29.00, 31.90, "hair_lock", 11)
        wisp(1.55, 3.15, 29.05, 31.90, "hair_lock", -11)

    def fr_see_through(base=True):
        # 思艺's wispy see-through fringe: short recessed base + varied thin strands with gaps
        if base:
            hb(-4.24, 4.24, -4.56, -3.98, 30.90, 32.02, "hair_flat", f="bangs", t="hair_dark_flat")
        items = [(-3.30, -2.60, 29.25, "fringe_tip"), (-2.35, -1.55, 29.10, "fringe_tip"),
                 (-1.15, -0.40, 28.85, "fringe_tip"), (-0.10, 0.55, 28.95, "fringe_tip"),
                 (1.05, 1.80, 29.35, "fringe_tip"), (2.45, 3.30, 29.25, "fringe_tip")]
        strands(items, y0=-4.92, y1=-4.56, top=32.02)
        strands([(-4.30, -3.52, 28.65, "hair_lock"), (3.52, 4.30, 28.65, "hair_lock")],
                y0=-4.90, y1=-4.56, top=31.8)
        wisp(-2.75, -1.45, 29.65, 32.02, "fringe_tip", 12)
        wisp(1.35, 2.75, 29.55, 32.02, "fringe_tip", -12)

    def fr_air():
        fringe_base(31.10)
        strands([(-4.12, -3.48, 29.75, "fringe_tip"), (-3.25, -2.62, 30.08, "fringe_tip"),
                 (-2.25, -1.52, 30.35, "fringe_tip"), (-1.05, -0.30, 29.98, "fringe_tip"),
                 (-0.10, 0.55, 30.28, "fringe_tip"), (0.78, 1.48, 30.05, "fringe_tip"),
                 (1.85, 2.60, 29.88, "fringe_tip"), (2.80, 3.55, 30.20, "fringe_tip"),
                 (3.68, 4.12, 29.70, "fringe_tip")])
        wisp(0.30, 2.15, 29.90, 32.02, "fringe_tip", -10)

    # ====================================================================== boys
    if style == "buzz":
        # v12: cropped fade — low spiky crown, tapered side bands with exposed ears, jagged nape
        crown(tall=0.52, yf=-4.34, yb=4.34)
        for a, b, c, d, z0, z1, ang in [
            (-2.9, -1.9, -3.6, -1.7, 32.95, 33.38, 10), (-0.6, 0.5, -3.8, -1.9, 33.00, 33.50, -8),
            (1.3, 2.4, -3.2, -1.1, 32.92, 33.34, -15), (2.6, 3.5, 0.4, 1.9, 32.85, 33.22, 14),
        ]:
            hb(a, b, c, d, z0, z1, "hair_flat", f="hair_cap", b="hair_cap", l="hair_cap", r="hair_cap",
               t="hair_cap", rot=("Y", ang))
        for s in (1, -1):
            sbox(s, 4.02, 4.34, -2.40, 4.30, 30.45, 32.03, "hair_flat", f="hair_cap",
                 outer="hair_slab", t="hair_dark_flat")
            sbox(s, 4.02, 4.28, -1.55, 4.30, 28.55, 30.60, "hair_flat", outer="hair_slab",
                 t="hair_dark_flat", w=side_bone(s))
            sbox(s, 4.02, 4.22, 1.10, 4.25, 27.35, 28.70, "hair_dark_flat", outer="hair_slab", w=side_bone(s))
        # jagged nape: three short chunks with staggered bottoms
        hb(-4.20, 4.20, 3.38, 4.30, 29.65, 32.03, "hair_flat", b="hair_cap", l="hair_slab", r="hair_slab")
        for a, b, z0 in [(-3.6, -1.75, 28.05), (-1.55, 1.45, 27.35), (1.65, 3.55, 28.25)]:
            hb(a, b, 3.48, 4.36, z0, 29.80, "hair_flat", b="hair_back", l="hair_slab", r="hair_slab",
               w="hair_back.03")
        for s in (1, -1):
            sbox(s, 3.95, 4.38, -4.28, -2.35, 30.30, 32.03, "hair_flat", f="hair_lock", outer="hair_slab")
        # micro fringe: irregular short wisps on a low hairline band
        hb(-4.18, 4.18, -4.38, -4.02, 31.52, 32.03, "hair_flat", f="bangs", t="hair_dark_flat")
        for a, b, z0, ang in [(-3.95, -3.05, 30.82, -6), (-2.35, -1.55, 30.96, 8),
                              (-0.78, 0.28, 30.88, -4), (0.92, 1.72, 30.80, 10),
                              (2.28, 3.12, 30.94, -7), (3.30, 3.92, 30.84, -10)]:
            hb(a, b, -4.46, -4.10, z0, 31.58, "hair_flat", f="fringe_tip", w="hair_bangs", rot=("Y", ang))
        if cfg.get("tuft"):
            hb(-0.55, 0.65, -2.4, -1.0, 33.42, 34.28, "hair_flat", f="hair_cap", rot=("Y", 14))
            hb(0.30, 0.95, -1.8, -0.9, 34.05, 34.68, "hair_flat", f="hair_cap", rot=("Y", 26))

    elif style == "short":
        crown(tall=0.86, yf=-4.42, yb=4.62)
        # short layered back: narrow base + 3 staggered outer nape locks along the hair_back chain
        h = (30.4, 28.6, 27.05)
        split_back_plate(-4.15, 4.15, 3.42, 4.50, 29.20, 32.03, h, b="hair_back", l="hair_slab", r="hair_slab")
        for x0, x1, z0 in [(-4.05, -1.55, 27.35), (-1.35, 1.25, 26.55), (1.45, 4.05, 27.55)]:
            split_back_plate(x0, x1, 4.42, 4.68, z0, 31.55, h, b="hair_back", l="hair_slab", r="hair_slab")
        # stepped side hair: narrow top band, flared mid band, tapered lower band on hair_side
        for s in (1, -1):
            sbox(s, 4.02, 4.46, -2.00, 4.40, 30.35, 32.03, "hair_flat", outer="hair_slab", t="hair_dark_flat")
            sbox(s, 4.02, 4.56, -1.30, 4.45, 28.70, 30.55, "hair_flat", outer="hair_slab",
                 t="hair_dark_flat", w=side_bone(s))
            sbox(s, 4.02, 4.42, -0.60, 4.30, 27.00, 28.95, "hair_flat", outer="hair_slab",
                 t="hair_dark_flat", w=side_bone(s))
            # tapered sideburn in front of the ear + lower piece swaying on hair_side
            sbox(s, 3.96, 4.40, -4.40, -3.45, 30.75, 32.03, "hair_flat", f="hair_lock")
            sbox(s, 3.98, 4.44, -4.30, -3.55, 29.15, 30.95, "hair_flat", f="hair_lock",
                 outer="hair_slab", w=side_bone(s))
        fr = cfg.get("fringe", "side")
        {"side": fr_side, "straight": fr_straight, "messy": fr_messy,
         "soft": fr_soft, "curtain": fr_curtain}.get(fr, fr_side)()

    # ====================================================================== girls
    elif style == "bob":
        crown(tall=0.98, yf=-4.62, yb=4.98)
        # base bob mass + 5 overlapping outer lock planks with staggered hems (layered bob)
        split_back_plate(-4.52, 4.52, 3.45, 4.82, 25.35, 32.03, (29.7, 27.5, 25.9),
                         b="hair_back", l="hair_slab", r="hair_slab")
        for x0, x1, z0, reg in [(-4.36, -2.70, 24.72, "hair_long"), (-2.55, -0.80, 25.12, "hair_long"),
                                (-0.65, 1.00, 24.55, "hair_back"), (1.15, 2.85, 25.02, "hair_long"),
                                (3.00, 4.36, 24.62, "hair_long")]:
            split_back_plate(x0, x1, 4.78, 5.12, z0, 31.60, (29.7, 27.5, 25.9),
                             b=reg, l="hair_slab", r="hair_slab")
        for s in (1, -1):
            # stepped side layers: sleek top (head), flared cheek layer + lower layer on hair_side
            sbox(s, 4.02, 4.56, -2.30, 4.70, 29.75, 32.03, "hair_flat", outer="hair_slab", t="hair_dark_flat")
            sbox(s, 4.02, 4.84, -1.55, 4.80, 26.95, 30.35, "hair_flat", outer="hair_slab",
                 t="hair_dark_flat", w=side_bone(s))
            sbox(s, 4.02, 4.74, -0.95, 4.70, 24.75, 27.35, "hair_flat", outer="hair_slab",
                 t="hair_dark_flat", w=side_bone(s))
            split_lock(s, 3.90, 4.58, -4.90, -3.52, 25.15, 26.65)
            # curled-out flick at the lower back corner (on hair_side) — a clear non-helmet cue
            sbox(s, 4.50, 5.00, 2.75, 4.72, 24.30, 25.25, "hair_flat", outer="hair_slab", t="hair_dark_flat",
                 w=side_bone(s), rot=("Y", -15 if s > 0 else 15))
        fr = cfg.get("fringe", "side")
        {"side": fr_side, "straight": fr_straight, "see_through": fr_see_through,
         "air": fr_air}.get(fr, fr_side)()

    elif style == "ponytail":
        crown(tall=0.82, yf=-4.50, yb=4.80, bow=True)
        # sleek swept-back side hair, ears exposed, converging into the high tie
        for s in (1, -1):
            sbox(s, 4.02, 4.44, -2.05, 4.50, 29.85, 32.03, "hair_flat", outer="hair_slab", t="hair_dark_flat")
            sbox(s, 4.02, 4.48, -1.35, 4.60, 27.65, 30.20, "hair_flat", outer="hair_slab",
                 t="hair_dark_flat", w=side_bone(s))
            sbox(s, 3.96, 4.40, -4.42, -3.42, 30.65, 32.03, "hair_flat", f="hair_lock")
            sbox(s, 3.94, 4.46, -4.75, -3.55, 28.95, 30.85, "hair_flat", f="hair_lock", outer="hair_slab",
                 w="hair_lock.L" if s > 0 else "hair_lock.R")
        # back wrap converging into the tie + two nape locks framing the exposed neck
        hb(-4.22, 4.22, 3.45, 4.66, 30.45, 32.03, "hair_flat", b="hair_back", l="hair_slab", r="hair_slab")
        for s in (1, -1):
            sbox(s, 2.75, 4.15, 3.55, 4.64, 28.70, 30.65, "hair_flat", outer="hair_slab", w="hair_back.01")
        # visible scrunchie tie
        hb(-1.55, 1.55, 4.45, 5.05, 31.15, 32.25, "bow_knot", f="bow_knot", b="bow_knot",
           l="bow_knot", r="bow_knot", t="bow_knot")
        fr = cfg.get("fringe", "air")
        {"side": fr_side, "straight": fr_straight, "air": fr_air,
         "see_through": fr_see_through}.get(fr, fr_air)()
        # S-curved ponytail tail behind the head, 5 chunks (top -> tip);
        # chunk 1 anchors on head, chunks 2-5 ride hair_back.01 / .02 / .03
        for i, (cx, hx, y0, y1, z0, z1, reg) in enumerate([
            (0.00, 1.75, 4.55, 5.85, 30.55, 33.35, "hair_long"),
            (0.28, 1.62, 4.85, 6.15, 27.55, 31.20, "hair_long"),
            (-0.12, 1.42, 4.95, 6.05, 24.75, 27.95, "hair_lock"),
            (0.22, 1.10, 4.88, 5.86, 22.45, 25.25, "hair_lock"),
            (0.42, 0.72, 4.72, 5.55, 21.15, 22.95, "fringe_tip"),
        ]):
            w = ("head", "hair_back.01", "hair_back.02", "hair_back.03", "hair_back.03")[i]
            hb(cx - hx, cx + hx, y0, y1, z0, z1, "hair_flat", b=reg, l="hair_slab", r="hair_slab", w=w)
        # airy nape wisps flicking out under the tail
        for s in (1, -1):
            sbox(s, 1.35, 2.05, 4.30, 4.72, 26.20, 28.35, "hair_flat", b="hair_lock", outer="hair_slab",
                 w="hair_back.03", rot=("Y", 10 if s > 0 else -10))
        # big ribbon bow sitting on the crown — v10: loops + tails ride ribbon.L / .R (knot on head)
        for s in (1, -1):
            x0, x1 = MX(s, 0.44, 2.72)
            rb = "ribbon.L" if s > 0 else "ribbon.R"
            # v12: loops tilted upward at the outer ends so the bow reads as a bow, not a cap
            hb(x0, x1, 2.35, 3.95, 33.02, 34.56, "bow_loop", f="bow_loop", b="bow_loop", t="bow_loop",
               d="bow_knot", w=rb, rot=("Y", -17 if s > 0 else 17))
        hb(-0.46, 0.46, 2.30, 4.05, 32.82, 34.50, "bow_knot", f="bow_knot", b="bow_knot", t="bow_knot")
        for s in (1, -1):
            x0, x1 = MX(s, 0.55, 1.30)
            rb = "ribbon.L" if s > 0 else "ribbon.R"
            hb(x0, x1, 2.72, 3.50, 31.20, 33.05, "bow_loop", b="bow_loop", t="bow_knot", w=rb)

    elif style == "twin_tails":
        # centre-parted crown: two swept lobes + low connecting wedge + flyaway tufts
        hb(-4.26, 4.26, -4.48, 4.74, 32.00, 32.52, "hair_flat", f="hair_cap", b="hair_cap",
           l="hair_cap", r="hair_cap", t="hair_dark_flat")
        hb(-4.02, -0.14, -4.56, 4.42, 32.52, 33.28, "hair_flat", f="hair_cap", b="hair_cap",
           l="hair_cap", r="hair_cap", t="hair_cap")
        hb(0.14, 4.02, -4.36, 4.72, 32.52, 33.10, "hair_flat", f="hair_cap", b="hair_cap",
           l="hair_cap", r="hair_cap", t="hair_cap")
        hb(-1.55, 1.55, -3.95, 3.15, 32.78, 33.14, "hair_flat", f="hair_cap", b="hair_cap",
           l="hair_cap", r="hair_cap", t="head_top")
        hb(-2.95, -1.50, -2.40, 0.60, 33.05, 33.62, "hair_flat", f="hair_cap", b="hair_cap",
           l="hair_cap", r="hair_cap", t="hair_cap", rot=("Y", 14))
        hb(1.15, 2.95, -3.90, -1.10, 32.95, 33.58, "hair_flat", f="hair_cap", b="hair_cap",
           l="hair_cap", r="hair_cap", t="hair_cap", rot=("Y", -15))
        hb(-4.28, 4.28, 3.45, 4.76, 29.40, 32.03, "hair_flat", b="hair_back", l="hair_slab", r="hair_slab")
        for s in (1, -1):
            sbox(s, 4.02, 4.54, -1.95, 4.58, 29.90, 32.03, "hair_flat", outer="hair_slab", t="hair_dark_flat")
            sbox(s, 4.02, 4.60, -0.85, 4.62, 27.90, 30.30, "hair_flat", outer="hair_slab",
                 t="hair_dark_flat", w=side_bone(s))
            split_lock(s, 3.90, 4.55, -4.92, -3.5, 27.6, 29.2)
        fr = cfg.get("fringe", "see_through")
        {"side": fr_side, "straight": fr_straight, "see_through": fr_see_through,
         "air": fr_air}.get(fr, fr_see_through)()
        for s in (1, -1):
            # hair bunched at the side anchor (fixed on head) — slimmer, less boxy
            sbox(s, 4.40, 5.72, 1.36, 3.68, 27.90, 31.35, "hair_flat", outer="hair_slab", b="hair_long")
            # wavy shoulder-length twin tail, 4 stepped chunks: anchor + hair_back.01-.03
            for i, (cx, a, b, y0, y1, z0, z1, reg) in enumerate([
                (0.00, 5.00, 6.45, 1.60, 3.90, 27.60, 31.75, "hair_long"),
                (0.22, 5.28, 6.68, 1.82, 4.10, 25.30, 28.00, "hair_long"),
                (-0.10, 5.42, 6.58, 2.05, 4.20, 23.90, 25.70, "hair_lock"),
                (0.16, 5.52, 6.48, 2.16, 4.12, 23.05, 24.30, "fringe_tip"),
            ]):
                w = ("head", "hair_back.01", "hair_back.02", "hair_back.03")[i]
                sbox(s, cx + a, cx + b, y0, y1, z0, z1, "hair_flat", b=reg, outer="hair_slab", w=w)
            # big bow at the anchor (two loops + knot + ribbon tail) — outer loop + tail ride ribbon.L/.R
            rb = "ribbon.L" if s > 0 else "ribbon.R"
            sbox(s, 4.75, 6.80, 0.55, 2.00, 30.50, 32.40, "bow_loop", f="bow_loop", b="bow_loop",
                 outer="bow_loop", t="bow_loop", d="bow_knot", w=rb)
            sbox(s, 4.20, 4.95, 0.65, 1.95, 30.45, 32.20, "bow_knot", f="bow_knot", b="bow_knot",
                 outer="bow_knot", t="bow_knot", d="bow_knot")
            sbox(s, 4.90, 5.45, 0.80, 1.65, 28.50, 30.60, "bow_loop", outer="bow_loop", t="bow_knot",
                 d="bow_knot", w=rb)

    elif style == "buns":
        # centre-parted crown + flyaway tufts
        hb(-4.26, 4.26, -4.50, 4.76, 32.00, 32.52, "hair_flat", f="hair_cap", b="hair_cap",
           l="hair_cap", r="hair_cap", t="hair_dark_flat")
        hb(-4.02, -0.12, -4.56, 4.44, 32.52, 33.22, "hair_flat", f="hair_cap", b="hair_cap",
           l="hair_cap", r="hair_cap", t="hair_cap")
        hb(0.12, 4.02, -4.36, 4.70, 32.52, 33.06, "hair_flat", f="hair_cap", b="hair_cap",
           l="hair_cap", r="hair_cap", t="hair_cap")
        hb(-1.55, 1.55, -3.95, 3.30, 32.74, 33.10, "hair_flat", f="hair_cap", b="hair_cap",
           l="hair_cap", r="hair_cap", t="head_top")
        hb(-2.95, -1.60, -3.75, -1.15, 32.90, 33.48, "hair_flat", f="hair_cap", b="hair_cap",
           l="hair_cap", r="hair_cap", t="hair_cap", rot=("Y", 12))
        hb(1.25, 2.90, -1.90, 0.50, 33.00, 33.54, "hair_flat", f="hair_cap", b="hair_cap",
           l="hair_cap", r="hair_cap", t="hair_cap", rot=("Y", -12))
        hb(-4.28, 4.28, 3.45, 4.76, 29.50, 32.03, "hair_flat", b="hair_back", l="hair_slab", r="hair_slab")
        for s in (1, -1):
            sbox(s, 4.02, 4.52, -1.95, 4.58, 29.95, 32.03, "hair_flat", outer="hair_slab", t="hair_dark_flat")
            sbox(s, 4.02, 4.60, -0.90, 4.62, 28.05, 30.35, "hair_flat", outer="hair_slab",
                 t="hair_dark_flat", w=side_bone(s))
            split_lock(s, 3.90, 4.54, -4.90, -3.5, 27.6, 29.2)
        # loose baby hairs at the nape
        for s in (1, -1):
            sbox(s, 1.25, 2.05, 4.28, 4.72, 26.45, 28.75, "hair_flat", b="hair_lock", outer="hair_slab",
                 w="hair_back.03", rot=("Y", 9 if s > 0 else -9))
        fr = cfg.get("fringe", "see_through")
        {"side": fr_side, "straight": fr_straight, "see_through": fr_see_through,
         "air": fr_air}.get(fr, fr_see_through)()
        for s in (1, -1):
            # v12: rounder two-tier space bun + scrunchie band clearly visible under the bun
            bn = "bun.L" if s > 0 else "bun.R"
            sbox(s, 2.45, 4.85, -1.55, 1.85, 32.92, 33.46, "bow_loop", outer="bow_loop", f="bow_loop",
                 b="bow_loop", t="bow_loop", d="bow_knot", w=bn)
            sbox(s, 2.15, 5.00, -1.90, 2.10, 33.28, 34.42, "hair_flat", f="hair_cap", b="hair_back",
                 outer="hair_cap", l="hair_cap", t="hair_cap", w=bn)
            sbox(s, 2.55, 4.85, -1.50, 1.75, 34.42, 34.98, "hair_flat", f="hair_cap", b="hair_cap",
                 outer="hair_cap", l="hair_cap", t="hair_cap", w=bn)
            sbox(s, 3.00, 4.35, -0.95, 1.15, 34.98, 35.20, "hair_flat", f="hair_cap", b="hair_cap",
                 outer="hair_cap", l="hair_cap", t="hair_cap", w=bn)

    elif style == "teacher":
        crown(tall=0.92, yf=-4.58, yb=4.90)
        # base nape mass + 3 overlapping outer locks with staggered hems
        split_back_plate(-4.42, 4.42, 3.50, 4.76, 27.60, 32.03, (29.7, 27.9, 26.7),
                         b="hair_back", l="hair_slab", r="hair_slab")
        for x0, x1, z0, reg in [(-4.25, -2.35, 26.95, "hair_long"), (-2.20, 2.05, 26.35, "hair_back"),
                                (2.20, 4.25, 27.12, "hair_long")]:
            split_back_plate(x0, x1, 4.72, 5.02, z0, 31.55, (29.7, 27.9, 26.7),
                             b=reg, l="hair_slab", r="hair_slab")
        for s in (1, -1):
            sbox(s, 4.02, 4.50, -2.15, 4.65, 29.95, 32.03, "hair_flat", outer="hair_slab", t="hair_dark_flat")
            sbox(s, 4.02, 4.58, -1.25, 4.66, 27.75, 30.30, "hair_flat", outer="hair_slab",
                 t="hair_dark_flat", w=side_bone(s))
            sbox(s, 4.02, 4.54, -0.60, 4.55, 26.15, 27.95, "hair_flat", outer="hair_slab",
                 t="hair_dark_flat", w=side_bone(s))
            split_lock(s, 3.92, 4.58, -4.95, -3.45, 24.6, 26.2)
        # elegant side-swept bangs: deep side part with crossing stray strands
        fringe_base(30.95)
        strands([(-4.32, -3.20, 30.05, "hair_lock"), (-3.05, -1.95, 30.42, "fringe_tip"),
                 (-1.80, -0.62, 30.20, "fringe_tip"), (-0.48, 0.62, 29.72, "fringe_tip"),
                 (0.78, 1.98, 29.42, "fringe_tip"), (2.15, 3.35, 29.75, "fringe_tip"),
                 (3.50, 4.30, 29.35, "hair_lock")])
        wisp(-0.55, 1.95, 29.55, 32.02, "fringe_tip", -18)
        wisp(1.35, 3.55, 29.35, 31.95, "hair_lock", -15)
        # low bun at the nape (rides hair_back.03; gold hairpin stays on head) — rounder 3 tiers
        hb(-2.10, 2.10, 4.25, 5.95, 26.35, 28.95, "hair_flat", b="hair_back", l="hair_slab", r="hair_slab",
           w="hair_back.03")
        hb(-1.50, 1.50, 4.95, 6.50, 26.72, 28.58, "hair_flat", b="hair_long", l="hair_slab", r="hair_slab",
           w="hair_back.03")
        hb(-0.68, 0.68, 5.35, 6.78, 27.02, 28.30, "hair_flat", b="hair_lock", l="hair_slab", r="hair_slab",
           w="hair_back.03")
        # loose wavy strands escaping beside the bun (on hair_back.03)
        hb(1.65, 2.30, 4.82, 5.22, 24.95, 27.15, "hair_flat", b="hair_lock", l="hair_slab", r="hair_slab",
           w="hair_back.03", rot=("Y", -9))
        hb(-2.35, -1.72, 4.82, 5.22, 25.35, 27.35, "hair_flat", b="hair_lock", l="hair_slab", r="hair_slab",
           w="hair_back.03", rot=("Y", 8))
        # gold hairpin with pearl head
        boxes.append(dict(mn=(-3.1, 4.75, 27.55), mx=(3.1, 6.35, 27.90), w="head", reg="gold_flat",
                          faces={"_all": "gold_flat"}, rot=("Y", 16)))
        boxes.append(dict(mn=(2.85, 5.15, 26.95), mx=(3.55, 6.05, 27.95), w="head", reg="pearl",
                          faces={"_all": "pearl"}))

    # v12: loose face-framing baby hairs in front of both ears (bound to hair_bangs)
    for s in (1, -1):
        a, b = MX(s, 3.96, 4.40)
        hb(a, b, -5.00, -4.62, 28.35, 30.10, "hair_flat", f="hair_lock", l="hair_dark_flat",
           r="hair_dark_flat", t="hair_dark_flat", w="hair_bangs", rot=("Y", -9 if s > 0 else 9))

    # hair accessories (voxel clips / headband in the character's accent colour)
    clip = cfg.get("clip")
    if clip == "star":
        hb(3.05, 3.95, -5.06, -4.88, 30.50, 31.50, "bow_loop", f="bow_loop", t="bow_loop", d="bow_knot")
        hb(2.65, 4.35, -5.10, -4.90, 30.80, 31.20, "bow_loop", f="bow_loop", t="bow_loop", d="bow_knot")
    elif clip == "bar":
        for x0 in (2.40, 3.40):
            hb(x0, x0 + 0.90, -5.06, -4.88, 30.30, 30.78, "bow_loop", f="bow_loop", t="bow_knot", d="bow_knot")
    elif clip == "headband":
        # v12: band laid across the fringe and wrapped around both temples (no floating halo)
        hb(-4.12, 4.12, -5.05, -4.84, 31.25, 31.62, "bow_loop", f="bow_loop", b="bow_loop",
           t="bow_loop", d="bow_knot")
        for s in (1, -1):
            sbox(s, 4.12, 4.62, -5.02, -3.45, 31.20, 31.60, "bow_loop", outer="bow_loop", t="bow_loop", d="bow_knot")
            sbox(s, 4.56, 4.88, -4.55, -2.30, 30.15, 31.55, "bow_loop", outer="bow_loop", t="bow_loop", d="bow_knot")

    # small ears peeking out of the side hair (all styles)
    for s in (1, -1):
        outer = "ear_side" if s > 0 else "ear_side"
        x0, x1 = MX(s, 4.58, 5.42)
        spec = "ear_side" if s > 0 else {"r": "ear_side", "flip_u": True}
        boxes.append(dict(mn=(x0, -1.20, 26.60), mx=(x1, 0.80, 28.80), w="head", reg="ear_flat",
                          faces={"-y": spec, "+y": "ear_flat", "-x": "ear_flat", "+x": "ear_flat",
                                 "+z": "ear_flat", "-z": "ear_flat"}))
    return boxes


# ----------------------------------------------------------------------------
# Full character geometry
# ----------------------------------------------------------------------------
# ----------------------------------------------------------------------------
# v10 cloth geometry helpers: split boxes with U-sliced UVs so the pixel pattern
# continues seamlessly across the left/right (and front/back) seams
# ----------------------------------------------------------------------------
def hem_boxes():
    """Ribbed hem band split into 4 quadrant boxes -> hem.fl / hem.fr / hem.bl / hem.br."""
    X0, X1, Y0, Y1, Z0, Z1 = -4.72, 4.72, -2.72, 2.72, 11.86, 12.95
    out = []
    for sx in (1, -1):
        for sy in (1, -1):
            x0, x1 = (0.0, X1) if sx > 0 else (X0, 0.0)
            y0, y1 = (0.0, Y1) if sy > 0 else (Y0, 0.0)
            uf = ((x0 - X0) / (X1 - X0), (x1 - X0) / (X1 - X0))          # front: u runs +x
            ub = ((X1 - x1) / (X1 - X0), (X1 - x0) / (X1 - X0))          # back: u runs -x
            faces = {"+z": "top_flat", "-z": "top_flat"}
            if sy < 0:
                faces["-y"] = {"r": "top_hem", "u": uf}
                faces["+y"] = "top_flat"                                  # internal cut (hidden)
            else:
                faces["+y"] = {"r": "top_hem", "u": ub}
                faces["-y"] = "top_flat"
            if sx > 0:
                faces["+x"] = {"r": "top_hem", "u": ((y0 - Y0) / (Y1 - Y0), (y1 - Y0) / (Y1 - Y0))}
                faces["-x"] = "top_flat"
            else:
                faces["-x"] = {"r": "top_hem", "u": ((Y1 - y1) / (Y1 - Y0), (Y1 - y0) / (Y1 - Y0))}
                faces["+x"] = "top_flat"
            bone = "hem.%s%s" % ("f" if sy < 0 else "b", "l" if sx > 0 else "r")
            out.append(dict(mn=(x0, y0, Z0), mx=(x1, y1, Z1), w=bone, reg="top_hem", faces=faces, rot=None))
    return out


def skirt_boxes(is_teacher):
    """Skirt layers split at x = 0 into left/right boxes -> skirt.L / skirt.R."""
    if is_teacher:
        layers = [((-4.35, -2.95, 11.6), (4.35, 2.75, 13.0), "skirt_pleat"),
                  ((-4.95, -3.75, 4.2), (4.95, 3.55, 11.75), "skirt_pleat"),
                  ((-5.05, -3.85, 3.55), (5.05, 3.65, 4.45), "skirt_hem")]
    else:
        layers = [((-4.40, -2.30, 11.55), (4.40, 2.20, 12.62), "skirt_pleat"),
                  ((-4.75, -2.75, 10.35), (4.75, 2.58, 11.68), "skirt_pleat"),
                  ((-5.10, -3.15, 9.42), (5.10, 2.88, 10.48), "skirt_pleat"),
                  ((-5.16, -3.21, 9.24), (5.16, 2.94, 9.74), "skirt_hem")]
    out = []
    for (mn, mx, reg) in layers:
        X0, X1 = mn[0], mx[0]
        y0, y1, z0, z1 = mn[1], mx[1], mn[2], mx[2]
        for sx in (1, -1):
            x0, x1 = (0.0, X1) if sx > 0 else (X0, 0.0)
            uf = ((x0 - X0) / (X1 - X0), (x1 - X0) / (X1 - X0))
            ub = ((X1 - x1) / (X1 - X0), (X1 - x0) / (X1 - X0))
            faces = {"-y": {"r": reg, "u": uf}, "+y": {"r": reg, "u": ub},
                     "+z": reg, "-z": reg}
            if sx > 0:
                faces["+x"] = reg
                faces["-x"] = reg
            else:
                faces["-x"] = reg
                faces["+x"] = reg
            out.append(dict(mn=(x0, y0, z0), mx=(x1, y1, z1),
                            w="skirt.L" if sx > 0 else "skirt.R", reg=reg, faces=faces, rot=None))
    return out


def hood_boxes():
    """Hoodie hood split at x = 0 into left/right boxes -> hood.L / hood.R."""
    X0, X1, Y0, Y1, Z0, Z1 = -3.4, 3.4, 2.2, 3.75, 19.5, 23.5
    out = []
    for sx in (1, -1):
        x0, x1 = (0.0, X1) if sx > 0 else (X0, 0.0)
        ub = ((X1 - x1) / (X1 - X0), (X1 - x0) / (X1 - X0))      # +y back face: u runs -x
        faces = {"-y": "jacket_flat", "+y": {"r": "hood", "u": ub},
                 "+z": "jacket_flat", "-z": "jacket_flat"}
        if sx > 0:
            faces["+x"] = "hood"
            faces["-x"] = "jacket_flat"                            # hidden cut
        else:
            faces["-x"] = "hood"
            faces["+x"] = "jacket_flat"
        out.append(dict(mn=(x0, Y0, Z0), mx=(x1, Y1, Z1),
                        w="hood.L" if sx > 0 else "hood.R", reg="hood", faces=faces, rot=None))
    return out


def char_boxes(sex, cfg, is_teacher):
    outfit = "cardigan" if is_teacher else cfg.get("outfit", "polo")
    girl = (sex == "f") or is_teacher
    skirt = girl and (is_teacher or cfg.get("bottom_type") == "skirt")
    parts = {k: [] for k in ["Head", "Torso", "UpperArm_L", "UpperArm_R", "Forearm_L", "Forearm_R",
                             "Thigh_L", "Thigh_R", "LowerLeg_L", "LowerLeg_R"]}
    if skirt:
        parts["Skirt"] = []

    def add(part, mn, mx, w, reg=None, faces=None, rot=None):
        parts[part].append(dict(mn=mn, mx=mx, w=w, reg=reg, faces=faces or {}, rot=rot))

    # ---------------- head ----------------
    add("Head", (-4, -4, 24), (4, 4, 32), "head", faces={
        "-y": "face_front", "+y": "head_back", "-x": "head_side", "+x": "head_side",
        "+z": "head_top", "-z": "hair_dark_flat"})
    parts["Head"].extend(hair_boxes(sex, cfg, is_teacher))

    # ---------------- torso + ribbed hem band + hood ----------------
    add("Torso", (-4.5, -2.5, 12.0), (4.5, 2.5, 24.0), "spine", faces={
        "-y": "top_front", "+y": "top_back", "-x": "top_side", "+x": "top_side",
        "+z": "top_top", "-z": "top_flat"})
    # v10: ribbed hem band split into 4 quadrant boxes -> hem.fl / hem.fr / hem.bl / hem.br
    parts["Hem"] = hem_boxes()
    if outfit == "hoodie":
        # v10: hood split into left/right halves -> hood.L / hood.R (flap bones)
        parts["Hood"] = hood_boxes()

    # ---------------- arms ----------------
    hy = 1.80 if sex == "f" and not is_teacher else 2.02
    if is_teacher:
        hy = 1.80
    hz = hy
    hh = 1.44 if girl else 1.58
    for s, sfx in ((1, "L"), (-1, "R")):
        ua, fa, hd = f"upper_arm.{sfx}", f"forearm.{sfx}", f"hand.{sfx}"
        # upper sleeve (4.3..9.4) -> forearm sleeve (9.3..13.9) -> ribbed cuff -> hand
        x0, x1 = MX(s, 4.3, 9.4)
        add(f"UpperArm_{sfx}", (x0, -hy, 22.0 - hz), (x1, hy, 22.0 + hz), ua, "sleeve_upper",
            faces={"+x": "jacket_flat", "-x": "jacket_flat"})
        x0, x1 = MX(s, 9.3, 13.9)
        add(f"Forearm_{sfx}", (x0, -hy, 22.0 - hz), (x1, hy, 22.0 + hz), fa, "sleeve_fore",
            faces={"+x": "jacket_flat", "-x": "jacket_flat"})
        x0, x1 = MX(s, 13.9, 14.65)
        add(f"Forearm_{sfx}", (x0, -(hy + 0.22), 22.0 - hz - 0.25), (x1, hy + 0.22, 22.0 + hz + 0.25),
            f"cuff.{sfx}", "cuff")
        x0, x1 = MX(s, 14.6, 16.4)
        add(f"Forearm_{sfx}", (x0, -hh, 22.0 - hh), (x1, hh, 22.0 + hh), hd, "hand")

    # ---------------- legs + shoes ----------------
    p_reg = "leg_skin" if (skirt or is_teacher) else ("track_leg" if cfg.get("track_stripe") else "pants_leg")
    shin_reg = "leg_skin" if is_teacher else ("sock_leg" if skirt else p_reg)
    for s, sfx in ((1, "L"), (-1, "R")):
        th, sn, ft = f"thigh.{sfx}", f"shin.{sfx}", f"foot.{sfx}"
        x0, x1 = MX(s, 0.30, 3.80)
        add(f"Thigh_{sfx}", (x0, -2.0, 6.0), (x1, 2.0, 13.4), th, p_reg)
        x0, x1 = MX(s, 0.50, 3.60)
        add(f"LowerLeg_{sfx}", (x0, -2.0, 1.6), (x1, 2.0, 6.0), sn, shin_reg)
        if is_teacher:
            # low block loafer
            for (mn, mx, reg) in [
                ((0.20, -3.40, 0.0), (3.92, 2.45, 0.55), "shoe_sole"),
                ((0.34, -3.15, 0.55), (3.78, 2.30, 1.95), "shoe"),
                ((0.28, -2.10, 1.80), (3.84, 2.35, 2.15), "shoe_collar"),
            ]:
                x0, x1 = MX(s, mn[0], mx[0])
                add(f"LowerLeg_{sfx}", (x0, mn[1], mn[2]), (x1, mx[1], mx[2]), ft, reg)
        else:
            # chunky 5-box sneaker (思艺's shoe)
            shoe_parts = [
                ((0.20, -3.64, 0.0), (3.92, 2.54, 0.62), "shoe_sole", {}),
                ((0.32, -3.46, 0.56), (3.80, -1.50, 1.54), "shoe", {}),
                ((0.28, -3.58, 0.56), (3.84, -2.52, 1.62), "shoe_toe", {}),
                ((0.32, -2.08, 0.56), (3.80, 2.42, 2.58), "shoe", {"-y": "shoe_tongue", "+y": "shoe_heel"}),
                ((0.26, -2.16, 2.44), (3.86, 2.50, 2.80), "shoe_collar", {}),
            ]
            if skirt:
                shoe_parts.append(((0.40, -2.65, 1.92), (3.70, -1.86, 2.36), "accent_flat", {}))
            for (mn, mx, reg, fc) in shoe_parts:
                x0, x1 = MX(s, mn[0], mx[0])
                add(f"LowerLeg_{sfx}", (x0, mn[1], mn[2]), (x1, mx[1], mx[2]), ft, reg, faces=fc)

    # ---------------- skirt ----------------
    # v10: every skirt layer is split at x = 0 into left/right halves bound to skirt.L / skirt.R
    # (pivot at the waist, half-piece sway like 思艺's scarf cloth chain)
    if skirt:
        parts["Skirt"] = skirt_boxes(is_teacher)

    # ---------------- eyes: 思艺's movable blocks (v10: ink-black eye + white glint) ----------------
    # Same geometry as 思艺: 2x3 eye blocks z 26..29 (eyes), 1x1 glint blocks at the
    # upper-LEFT texel of each 2x2 pupil (z 27..28); front face `eye_glint` (pure white).
    parts["Eyes"] = [
        dict(mn=(-3.0, -4.08, 26.0), mx=(-1.0, -4.01, 29.0), w="eye.R", reg="eye_dark",
             faces={"-y": "eye_open"}, rot=None),
        dict(mn=(1.0, -4.08, 26.0), mx=(3.0, -4.01, 29.0), w="eye.L", reg="eye_dark",
             faces={"-y": "eye_open"}, rot=None),
        dict(mn=(-3.0, -4.09, 27.0), mx=(-2.0, -4.03, 28.0), w="glint.R", reg="eye_dark",
             faces={"-y": "eye_glint"}, rot=None),
        dict(mn=(1.0, -4.09, 27.0), mx=(2.0, -4.03, 28.0), w="glint.L", reg="eye_dark",
             faces={"-y": "eye_glint"}, rot=None),
    ]
    # ---------------- mouth: 思艺's two-block 3D mouth part ----------------
    # static rose lip line on `head` + deep-rose cavity on `mouth` (rest = closed; never animated)
    parts["Mouth"] = [
        dict(mn=(-1.0, -4.08, 25.0), mx=(1.0, -4.01, 26.0), w="head", reg="mouth_line",
             faces={"_all": "mouth_line"}, rot=None),
        dict(mn=(-1.0, -4.075, 25.98), mx=(1.0, -4.01, 26.0), w="mouth", reg="mouth_open",
             faces={"_all": "mouth_open"}, rot=None),
    ]
    return parts


# ----------------------------------------------------------------------------
# 思艺-style face rig for the named characters (v7): 4 extra bones + tracks
# ----------------------------------------------------------------------------
# Same head / coordinates as 思艺 (all v6 characters share her 8x8x8 head cube at z 24..32,
# face at y -4.0): eye.L/.R = bottom-centre of each 2x3 eye block (pivot for the blink
# squash about z 26.0); glint.L/.R = children of the eye bones at the bottom-centre of
# each 1x1 pupil block (z 27.0). +Y / roll 0 -> pose-bone scale (1,1,sz) squashes in Z and
# pose-bone location is an armature-space offset in px, exactly like 思艺's rig.
FACE_BONE_SPECS = [
    ("eye.L", (2.0, -4.05, 26.0), (2.0, -3.45, 26.0), "head"),
    ("eye.R", (-2.0, -4.05, 26.0), (-2.0, -3.45, 26.0), "head"),
    ("glint.L", (2.0, -4.05, 27.0), (2.0, -3.45, 27.0), "eye.L"),
    ("glint.R", (-2.0, -4.05, 27.0), (-2.0, -3.45, 27.0), "eye.R"),
    # v10: 思艺同款 `mouth` 骨（张嘴内腔块；所有动作保持闭合静止，与思艺一致）
    ("mouth", (0.0, -4.05, 25.98), (0.0, -3.45, 25.98), "head"),
]


def add_face_bones(rig):
    """Add the 5 face bones (eye.L/.R + glint.L/.R + mouth) to the renamed 路人 rig -> 24 + mouth."""
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    ebs = rig.data.edit_bones
    for bn, head, tail, parent in FACE_BONE_SPECS:
        eb = ebs.new(bn)
        eb.head = Vector(head) * U
        eb.tail = Vector(tail) * U
        eb.roll = 0.0
        eb.parent = ebs[parent]
        eb.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.select_set(False)
    try:
        try:
            face = rig.data.collections["Face"]
        except Exception:
            face = rig.data.collections.new("Face")
        for bn, *_ in FACE_BONE_SPECS:
            face.assign(rig.data.bones[bn])
    except Exception as e:
        print("[mate6] face bone collection skipped:", e)


# ----------------------------------------------------------------------------
# v10 protagonist core + cloth/accessory bones
# ----------------------------------------------------------------------------
# 思艺's 20-bone core skeleton (PROTAG_CORE_BONES in build_characters.py): same bone names
# and hierarchy as the NPC base, but with the higher waist / hip joint (hips z 13.4,
# spine 15.6..19.0, chest 19.0..22.8, thigh heads z 13.4). Applied to all 16 named characters.
PROTAG_CORE_LAYOUT = {
    "hips": ((0.0, 0.0, 13.4), (0.0, 0.0, 15.6)),
    "spine": ((0.0, 0.0, 15.6), (0.0, 0.0, 19.0)),
    "chest": ((0.0, 0.0, 19.0), (0.0, 0.0, 22.8)),
    "thigh.L": ((2.04, 0.0, 13.4), (2.04, 0.0, 6.0)),
    "thigh.R": ((-2.04, 0.0, 13.4), (-2.04, 0.0, 6.0)),
}


def apply_protagonist_core(rig):
    """Move the rig's 20-bone core to 思艺's PROTAG_CORE layout (high waist / hip z 13.4)."""
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    ebs = rig.data.edit_bones
    for bn, (head, tail) in PROTAG_CORE_LAYOUT.items():
        eb = ebs[bn]
        eb.head = Vector(head) * U
        eb.tail = Vector(tail) * U
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.select_set(False)


def cloth_bone_specs(extras, is_teacher=False):
    """v10 Cloth / accessory bones (children of the existing core/hair bones):
      universal (8 = 思艺's 8 scarf bones parity):
        cuff.L/.R     ribbed sleeve cuffs wobble at the wrists (child of forearm.L/.R)
        hem.fl/.fr/.bl/.br  4-quadrant ribbed hem band sway
      contextual (2 bones each, added when the character has that piece):
        skirt.L/.R    split pleated skirt halves (6 skirt-wearing characters)
        hood.L/.R     split hoodie hood flaps (5 hoodie wearers)
        ribbon.L/.R   ponytail crown bow loops/tails or twin-tail side bows (3 bow wearers)
      hair_side.L/.R are added by add_hair_bones(); bun.L/.R by this function for buns.
    """
    specs = [
        ("cuff.L", (14.28, 0.0, 22.0), (14.28, -3.0, 22.0), "forearm.L"),
        ("cuff.R", (-14.28, 0.0, 22.0), (-14.28, -3.0, 22.0), "forearm.R"),
        ("hem.fl", (2.36, -1.36, 12.95), (2.36, -1.36, 10.95), "hips"),
        ("hem.fr", (-2.36, -1.36, 12.95), (-2.36, -1.36, 10.95), "hips"),
        ("hem.bl", (2.36, 1.36, 12.95), (2.36, 1.36, 10.95), "hips"),
        ("hem.br", (-2.36, 1.36, 12.95), (-2.36, 1.36, 10.95), "hips"),
    ]
    if "skirt" in extras:
        top = 13.0 if is_teacher else 12.62
        specs += [
            ("skirt.L", (2.30, 0.0, top), (2.30, 0.0, top - 6.0), "hips"),
            ("skirt.R", (-2.30, 0.0, top), (-2.30, 0.0, top - 6.0), "hips"),
        ]
    if "hood" in extras:
        specs += [
            ("hood.L", (1.70, 2.95, 23.5), (1.70, 2.95, 19.5), "chest"),
            ("hood.R", (-1.70, 2.95, 23.5), (-1.70, 2.95, 19.5), "chest"),
        ]
    if "ribbon" in extras:
        if "ponytail" in extras:      # crown bow, knot at centre
            specs += [
                ("ribbon.L", (0.42, 3.05, 33.10), (0.42, 3.05, 30.10), "head"),
                ("ribbon.R", (-0.42, 3.05, 33.10), (-0.42, 3.05, 30.10), "head"),
            ]
        else:                          # twin-tail side bows at the anchors
            specs += [
                ("ribbon.L", (4.55, 1.25, 31.35), (4.55, 1.25, 27.35), "head"),
                ("ribbon.R", (-4.55, 1.25, 31.35), (-4.55, 1.25, 27.35), "head"),
            ]
    if "bun" in extras:
        specs += [
            ("bun.L", (3.55, 0.15, 32.25), (3.55, 0.15, 35.80), "head"),
            ("bun.R", (-3.55, 0.15, 32.25), (-3.55, 0.15, 35.80), "head"),
        ]
    return specs


def add_cloth_bones(rig, extras, is_teacher=False):
    """Add the v10 cloth/accessory secondary-motion bones; returns (cloth_names, hair_names)."""
    specs = cloth_bone_specs(extras, is_teacher)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    ebs = rig.data.edit_bones
    for bn, head, tail, parent in specs:
        eb = ebs.new(bn)
        eb.head = Vector(head) * U
        eb.tail = Vector(tail) * U
        eb.roll = 0.0
        eb.parent = ebs[parent]
        eb.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.select_set(False)
    hair_names, cloth_names = [], []
    try:
        cloth = rig.data.collections.get("Cloth") or rig.data.collections.new("Cloth")
        hair = rig.data.collections.get("Hair") or rig.data.collections.new("Hair")
        for bn, *_ in specs:
            if bn.startswith("bun."):
                hair.assign(rig.data.bones[bn]); hair_names.append(bn)
            else:
                cloth.assign(rig.data.bones[bn]); cloth_names.append(bn)
    except Exception as e:
        print("[mate6] cloth bone collection skipped:", e)
        cloth_names = [b[0] for b in specs if not b[0].startswith("bun.")]
        hair_names = [b[0] for b in specs if b[0].startswith("bun.")]
    return cloth_names, hair_names


# ----------------------------------------------------------------------------
# 思艺-style hair sway for the named characters (v8): 6 extra bones + keys
# ----------------------------------------------------------------------------
# Same bone names / parenting / split rules as 思艺's PROTAG_HAIR_BONES:
#   hair_bangs          fringe strands (pivot z 31.6, y -4.30)
#   hair_lock.L/.R      face-framing temple locks (pivot inside the lock: style-specific)
#   hair_back.01->.02->.03  back-hair / ponytail / twin-tail / low-bun chain (style-specific pivots)
# All six point straight down (-Z) with roll 0, parented to `head` (the chain links to the
# previous back bone) and live in the `Hair` bone collection. Pivots follow the hairstyle:
# buzz / short -> nape rim on hair_back.03; bob -> hem chain (29.7/27.5/25.9) + lock (26.5);
# ponytail -> tail chunks 2-5 (30.9/27.75/24.95); twin_tails -> tail chunks 2-4 (27.8/25.5/24.1)
# + lock (29.2); buns -> lock (29.2) only; teacher -> nape chain (29.7/27.9/26.7) + low bun on
# hair_back.03 + lock (26.2).
HAIR_BONE_NAMES = ("hair_bangs", "hair_lock.L", "hair_lock.R", "hair_back.01", "hair_back.02", "hair_back.03")

HAIR_RIG_SPECS = {
    # lock: ((x0, x1), (y0, y1), zb, zp) of the split temple lock; None -> 思艺's pivot (no geometry bound)
    # back: ((H1, H2, H3), (y1, y2, y3)) pivots of hair_back.01 / .02 / .03
    "buzz":       dict(lock=None,                                   back=((30.7, 29.3, 28.1), (3.9, 3.9, 3.9))),
    "short":      dict(lock=None,                                   back=((30.4, 28.6, 27.05), (4.0, 4.0, 4.0))),
    "bob":        dict(lock=((3.90, 4.60), (-4.92, -3.5), 24.9, 26.5),  back=((29.7, 27.5, 25.9), (4.25, 4.25, 4.25))),
    "ponytail":   dict(lock=None,                                   back=((30.9, 27.75, 24.95), (5.20, 5.45, 5.35))),
    "twin_tails": dict(lock=((3.90, 4.55), (-4.92, -3.5), 27.6, 29.2),  back=((27.8, 25.5, 24.1), (2.90, 2.80, 2.80))),
    "buns":       dict(lock=((3.90, 4.54), (-4.90, -3.5), 27.6, 29.2),  back=((30.4, 29.0, 27.95), (4.2, 4.2, 4.2))),
    "teacher":    dict(lock=((3.92, 4.58), (-4.95, -3.45), 24.6, 26.2), back=((29.7, 27.9, 26.7), (4.175, 4.175, 4.175))),
}


# v10: extra side-hair sway bones (hair_side.L/R) — pivot at the centre of each style's
# trailing side-hair slabs (x, y, z), mirrored for R; all parented to `head`.
HAIR_SIDE_SPECS = {
    "buzz":       (4.205, 1.20, 29.90),
    "short":      (4.230, 1.10, 29.80),
    "bob":        (4.490, 1.80, 29.80),
    "ponytail":   (4.260, 1.20, 29.80),
    "twin_tails": (4.310, 1.20, 30.00),
    "buns":       (4.300, 1.20, 30.00),
    "teacher":    (4.285, 1.26, 30.00),
}


def add_hair_bones(rig, style):
    """Add the 8 hair bones (hair_bangs / hair_lock.L,R / hair_back.01-.03 / hair_side.L,R)."""
    spec = HAIR_RIG_SPECS[style]
    lock = spec["lock"]
    if lock:
        xr, yr, _zb, zp = lock
        lx, ly = (xr[0] + xr[1]) * 0.5, (yr[0] + yr[1]) * 0.5
    else:
        lx, ly, zp = 4.57, -4.20, 25.8
    (H1, H2, H3), (y1, y2, y3) = spec["back"]
    sx, sy, sz = HAIR_SIDE_SPECS[style]
    specs = [
        ("hair_bangs", (0.0, -4.30, 31.60), (0.0, -4.30, 28.20), "head"),
        ("hair_lock.L", (lx, ly, zp), (lx, ly, zp - 5.0), "head"),
        ("hair_lock.R", (-lx, ly, zp), (-lx, ly, zp - 5.0), "head"),
        ("hair_back.01", (0.0, y1, H1), (0.0, y2, H2), "head"),
        ("hair_back.02", (0.0, y2, H2), (0.0, y3, H3), "hair_back.01"),
        ("hair_back.03", (0.0, y3, H3), (0.0, y3, H3 - 4.0), "hair_back.02"),
        ("hair_side.L", (sx, sy, sz), (sx, sy, sz - 4.0), "head"),
        ("hair_side.R", (-sx, sy, sz), (-sx, sy, sz - 4.0), "head"),
    ]
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    ebs = rig.data.edit_bones
    for bn, head, tail, parent in specs:
        eb = ebs.new(bn)
        eb.head = Vector(head) * U
        eb.tail = Vector(tail) * U
        eb.roll = 0.0
        eb.parent = ebs[parent]
        eb.use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.select_set(False)
    try:
        try:
            hair = rig.data.collections["Hair"]
        except Exception:
            hair = rig.data.collections.new("Hair")
        for bn, *_ in specs:
            hair.assign(rig.data.bones[bn])
    except Exception as e:
        print("[mate6] hair bone collection skipped:", e)


# ----------------------------------------------------------------------------
# v10 actions: rebuild all four NPC_* actions from poses.py with 思艺's fit + hair,
# then append the secondary-motion keys for every cloth/accessory bone.
# ----------------------------------------------------------------------------
def _cloth_rots(bone, action, p):
    """Small armature-axis rotations (degrees) for one cloth/accessory bone at phase p
    (0..2π over the loop). action in {'Idle','Walk','Run','Wave'}; amplitudes scale with
    the energy of the motion: Idle/Wave drift < Walk swing < Run flutter/trail."""
    s, c = math.sin(p), math.cos(p)
    s2 = math.sin(p + 0.9 * (1 if bone.endswith(".L") else -1))   # slight left/right lag
    side = 1.0 if bone.endswith(".L") else -1.0
    if bone.startswith("hair_side."):
        if action == "Run":
            return [("X", 3.2 + 0.9 * s2), ("Y", 1.2 * c * side)]
        if action == "Walk":
            return [("X", 0.6 + 1.0 * s2), ("Y", 1.3 * s * side)]
        amp = 0.55 if action == "Idle" else 0.6
        return [("X", amp * s2), ("Y", 0.55 * amp * s * side)]
    if bone.startswith("cuff."):
        k = {"Idle": 0.5, "Walk": 2.0, "Run": 3.0, "Wave": 0.8}[action]
        return [("X", k * s2), ("Y", 0.25 * k * c * side)]
    if bone.startswith("hem."):
        front = 1.0 if bone[4] == "f" else -1.0
        k = {"Idle": 0.45, "Walk": 1.7, "Run": 3.0, "Wave": 0.5}[action]
        kx = {"Idle": 0.45, "Walk": 1.8, "Run": 3.2, "Wave": 0.5}[action]
        return [("X", front * kx * math.sin(p + (0.35 if side > 0 else 0.0))),
                ("Y", side * k * s)]
    if bone.startswith("skirt."):
        if action == "Run":
            return [("X", 1.2 + 3.0 * s2), ("Y", 3.0 * side * s)]
        if action == "Walk":
            return [("X", 1.6 * s2 + 0.5), ("Y", 2.2 * side * s)]
        amp = 0.45 if action == "Idle" else 0.55
        return [("X", amp * s2), ("Y", amp * 0.8 * side * s)]
    if bone.startswith("hood."):
        if action == "Run":
            return [("X", 4.0 + 2.2 * s2), ("Y", 0.8 * side * s)]
        if action == "Walk":
            return [("X", 1.6 * s2), ("Y", 0.6 * side * s)]
        amp = 0.45 if action == "Idle" else 0.5
        return [("X", amp * s2), ("Y", 0.3 * side * s)]
    if bone.startswith("ribbon."):
        if action == "Run":
            return [("X", 2.5 + 4.8 * s2), ("Y", 1.8 * side * c)]
        if action == "Walk":
            return [("X", 2.6 * s2), ("Y", 1.4 * side * s)]
        amp = 0.8 if action == "Idle" else 1.0
        return [("X", amp * s2), ("Y", amp * 0.6 * side * s)]
    if bone.startswith("bun."):
        if action == "Run":
            return [("X", 1.0 + 2.8 * s2), ("Y", 0.9 * side * s)]
        if action == "Walk":
            return [("X", 1.7 * s2), ("Y", 0.7 * side * s)]
        amp = 0.5 if action == "Idle" else 0.6
        return [("X", amp * s2), ("Y", 0.35 * side * s)]
    return []


def build_v10_actions(rig, motion_bones):
    """Delete the old NPC_* actions and rebuild Idle/Walk/Run/Wave from poses.py with the
    protagonist fit (RIG_FIT['']), hair sway in the main keys and eye/glint tracks; then append
    rotation+location keys for every v10 cloth/accessory bone in `motion_bones`."""
    import poses

    for act in list(bpy.data.actions):
        bpy.data.actions.remove(act)
    if rig.animation_data is not None:
        rig.animation_data_clear()
    rig.animation_data_create()
    fit = poses.RIG_FIT[""]
    defs = {
        "Idle": ("NPC_Idle", poses.idle_def()),
        "Walk": ("NPC_Walk", poses.walk_def(fit["walk_contact"])),
        "Run": ("NPC_Run", poses.run_def(fit["run_contact"], fit["run_flight"])),
        "Wave": ("NPC_Wave", poses.wave_def()),
    }
    skip = tuple(poses.FACE_BONES) + tuple(motion_bones)
    built = {}
    for key, (aname, d) in defs.items():
        poses.build_action(rig, aname, d["keys"], d.get("extras", ()), skip, d["end"], d.get("tracks"))
        built[key] = (aname, sorted(f for f, _ in d["keys"]))
    ad = rig.animation_data
    for key, (aname, frames) in built.items():
        act = bpy.data.actions[aname]
        ad.action = act
        try:
            ad.action_slot = act.slots[0]
        except Exception as e:
            print("[mate6] action slot:", aname, e)
        p0, p1 = frames[0], frames[-1]
        last_q = {}
        for bn in motion_bones:
            pb = rig.pose.bones[bn]
            pb.rotation_mode = "QUATERNION"
            for f in frames:
                p = 2.0 * math.pi * (f - p0) / max(1, (p1 - p0))
                poses.set_bone_rot(pb, _cloth_rots(bn, key, p))
                q = pb.rotation_quaternion.copy()
                if bn in last_q and q.dot(last_q[bn]) < 0:
                    q.negate()
                    pb.rotation_quaternion = q
                last_q[bn] = q
                pb.location = (0.0, 0.0, 0.0)
                pb.keyframe_insert("rotation_quaternion", frame=f)
                pb.keyframe_insert("location", frame=f)
        for bn in motion_bones:
            pb = rig.pose.bones[bn]
            pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
            pb.location = (0.0, 0.0, 0.0)
        ad.action = None
        poses.reset_pose(rig)
    return built


# ----------------------------------------------------------------------------
# Atlas packing + Blender material / mesh assembly
# ----------------------------------------------------------------------------
def pack_atlas(regions, width=64):
    names = sorted(regions, key=lambda n: (-regions[n].shape[0], -regions[n].shape[1], n))
    gap = 2
    rects = {}
    x, y, rowh = gap, gap, 0
    for n in names:
        h, w, _ = regions[n].shape
        if x + w + gap > width:
            x = gap
            y += rowh + gap
            rowh = 0
        rects[n] = (x, y, w, h)
        x += w + gap
        rowh = max(rowh, h)
    used = y + rowh + gap
    H = 64
    while H < used:
        H *= 2
    canvas = np.zeros((H, width, 3), dtype=np.uint8)
    canvas[:, :] = np.array(hex_rgb("#2A2730"), dtype=np.uint8)
    for n, (rx, ry, w, h) in rects.items():
        pat = regions[n]
        canvas[ry:ry + h, rx:rx + w] = pat
        if ry - 1 >= 0:
            canvas[ry - 1, rx:rx + w] = pat[0]
        if ry + h < H:
            canvas[ry + h, rx:rx + w] = pat[-1]
        if rx - 1 >= 0:
            canvas[ry:ry + h, rx - 1] = pat[:, 0]
        if rx + w < width:
            canvas[ry:ry + h, rx + w] = pat[:, -1]
    uvs = {}
    for n, (rx, ry, w, h) in rects.items():
        uvs[n] = (rx / width, 1.0 - (ry + h) / H, (rx + w) / width, 1.0 - ry / H)
    return canvas, uvs, H


def make_material(name, png_path):
    mat = bpy.data.materials.new(f"M_{name}_FlatPBR")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    img = bpy.data.images.load(png_path)
    img.name = f"{name}_atlas"
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.name = "SkinAtlas"
    tex.label = "Skin Atlas (nearest, crisp pixels)"
    tex.image = img
    tex.interpolation = "Closest"
    tex.extension = "CLIP"
    tex.location = (-360, 240)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.82
    bsdf.inputs["Specular IOR Level"].default_value = 0.20
    mat.diffuse_color = (0.8, 0.6, 0.7, 1.0)
    mat.roughness = 0.82
    mat.metallic = 0.0
    return mat


def resolve_uv(spec, uvs, face_key=None):
    if isinstance(spec, dict):
        r = uvs[spec["r"]]
        rx0, ry0, rx1, ry1 = r
        # regions in uv-space; sub rect not needed here besides flip_u
        if spec.get("flip_u"):
            rx0, rx1 = rx1, rx0
        # optional V slice (t0, t1): 0 = region bottom, 1 = region top — used by split hair
        # boxes so the pixel pattern continues across the pieces; only for the 4 side faces
        # (their corner order is bottom-bottom-top-top in Z, see FACE_VERTS)
        if "v" in spec and (face_key is None or face_key in ("-y", "+y", "-x", "+x")):
            t0, t1 = spec["v"]
            ry0, ry1 = ry0 + t0 * (ry1 - ry0), ry0 + t1 * (ry1 - ry0)
        # optional U slice (t0, t1): 0 = region left, 1 = region right — used by the split
        # hem / skirt / hood boxes (v10) so the pattern continues seamlessly across the seam
        if "u" in spec and (face_key is None or face_key in ("-y", "+y", "-x", "+x")):
            t0, t1 = spec["u"]
            rx0, rx1 = rx0 + t0 * (rx1 - rx0), rx0 + t1 * (rx1 - rx0)
        return rx0, ry0, rx1, ry1, spec["r"]
    u = uvs[spec]
    return u[0], u[1], u[2], u[3], spec


def make_part(part_name, boxes, coll, material, rig, uvs):
    verts, faces, face_uvs, vert_bone, usage = [], [], [], [], []
    for bi, b in enumerate(boxes):
        mn = Vector(b["mn"]) * U
        mx = Vector(b["mx"]) * U
        assert all(mx[i] > mn[i] for i in range(3)), (part_name, bi, b)
        rot = b.get("rot")
        ctr = (mn + mx) * 0.5
        rmat = Matrix.Rotation(math.radians(rot[1]), 3, rot[0].upper()) if rot else None
        base = len(verts)
        for i in range(8):
            v = Vector((mx.x if i & 1 else mn.x, mx.y if i & 2 else mn.y, mx.z if i & 4 else mn.z))
            if rmat is not None:
                v = rmat @ (v - ctr) + ctr
            verts.append(tuple(v))
            vert_bone.append(b["w"])
        for fk in FACE_KEYS:
            fc = b.get("faces") or {}
            spec = fc.get(fk, fc.get("_all", b.get("reg")))
            if spec is None:
                raise ValueError(f"{part_name} box {bi}: no region for face {fk}")
            u0, v0, u1, v1, rname = resolve_uv(spec, uvs, fk)
            faces.append(tuple(base + i for i in FACE_VERTS[fk]))
            face_uvs.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
            usage.append((bi, fk, rname))
    mesh = bpy.data.meshes.new(part_name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    uv = mesh.uv_layers.new(name="UVMap")
    for pi, poly in enumerate(mesh.polygons):
        poly.use_smooth = False
        for k, li in enumerate(poly.loop_indices):
            uv.data[li].uv = face_uvs[pi][k]
    mesh.materials.append(material)
    obj = bpy.data.objects.new(part_name, mesh)
    coll.objects.link(obj)
    groups = {}
    for vi, bone in enumerate(vert_bone):
        groups.setdefault(bone, []).append(vi)
    for bone, idxs in groups.items():
        assert bone in rig.pose.bones, (part_name, bone)
        vg = obj.vertex_groups.new(name=bone)
        vg.add(idxs, 1.0, "REPLACE")
    obj.parent = rig
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = rig
    mod.use_vertex_groups = True
    mod.use_bone_envelopes = False
    return obj


def build_regions(name, sex, cfg, is_teacher):
    pal = make_palette(sex, cfg, is_teacher)
    girl = (sex == "f") or is_teacher
    regions = {}
    # common
    for k, rows in COMMON_REGIONS.items():
        regions[k] = arr(rows, pal)
    # torso/outfit specific
    for k, rows in torso_patterns(sex, cfg, is_teacher).items():
        regions[k] = arr(rows, pal)
    # face (eye pixels are left blank skin: the eyes are separate movable blocks)
    regions["face_front"] = arr(face_rows("f" if girl else "m", bool(cfg.get("glasses")), is_teacher), pal)
    # v10 主角同款面部：2x3 墨黑眼块 (思艺 exact colours: lash `ll` / eye_black `kk` / eye_deep `ee`)
    # bound to eye.L/.R; 1x1 pure-white highlight bound to glint.L/.R (`eye_glint`, colour `i`);
    # plus a separate two-block `Mouth` part (`mouth_line` static lip line on head, `mouth_open`
    # deep-rose cavity on the `mouth` bone, rest = closed) — exactly 思艺's face configuration.
    regions["eye_open"] = arr(["ll", "kk", "ee"], pal)
    regions["eye_dark"] = arr(["kk", "kk"], pal)     # side/back faces of the eye + glint blocks
    regions["eye_glint"] = arr(["i"], pal)           # 1x1 pure-white highlight block
    regions["mouth_line"] = arr(["rr"], pal)         # static rose lip line (2x1 px)
    regions["mouth_open"] = arr(["mm"], pal)         # deep-rose mouth interior, hidden when closed
    return regions, pal


# ----------------------------------------------------------------------------
# Preview render (same framing / settings as v5 portraits)
# ----------------------------------------------------------------------------
def render_preview(name, prev_dir):
    scene = bpy.context.scene
    cam = bpy.data.objects.get("Cam_Studio")
    if cam is not None:
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = 2.28
        cam.location = (0.0, -8.0, 0.97)
        cam.rotation_euler = (1.5707963, 0.0, 0.0)
        scene.camera = cam
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 560
    scene.render.resolution_y = 560
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "Standard"
    ee = scene.eevee
    for attr, val in (("taa_render_samples", 96), ("shadow_ray_count", 4), ("shadow_step_count", 12),
                      ("fast_gi_ray_count", 4), ("fast_gi_step_count", 16)):
        try:
            setattr(ee, attr, val)
        except Exception:
            pass
    scene.render.filepath = os.path.join(prev_dir, name + ".png")
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[mate6]  preview {name}.png ({time.time() - t0:.1f}s)")


def build_one(entry):
    name = entry["name"]
    kind = entry.get("kind", "student")
    sex = entry.get("sex", "f")
    cfg = entry["cfg"]
    is_teacher = kind == "teacher"
    girl = (sex == "f") or is_teacher

    # 0) per-character output folders 角色/<名字>/...
    char_dir, tex_dir, prev_dir = char_dirs(name)
    os.makedirs(tex_dir, exist_ok=True)
    os.makedirs(prev_dir, exist_ok=True)

    # 1) atlas
    regions, pal = build_regions(name, sex, cfg, is_teacher)
    canvas, uvs, atlas_h = pack_atlas(regions)
    png_path = os.path.join(tex_dir, f"{name}_atlas.png")
    write_png(png_path, canvas)
    print(f"[mate6] atlas {name}: 64x{atlas_h}, {len(regions)} regions -> {png_path}")

    # 2) open base, rename, drop the gray NPC meshes
    bpy.ops.wm.open_mainfile(filepath=BASE_BLEND)
    try:
        bpy.context.preferences.filepaths.save_version = 0
    except Exception:
        pass
    coll = bpy.data.collections["NPC_Base"]
    coll.name = name
    rig = bpy.data.objects["RIG_NPC"]
    rig.name = "RIG_" + name
    rig.data.name = "RIGDATA_" + name
    for ob in list(coll.objects):
        if ob.type == "MESH":
            me = ob.data
            bpy.data.objects.remove(ob, do_unlink=True)
            if me.users == 0:
                bpy.data.meshes.remove(me)
    for m in list(bpy.data.materials):
        if m.users == 0:
            bpy.data.materials.remove(m)
    for im in list(bpy.data.images):
        if im.users == 0:
            bpy.data.images.remove(im)

    # 3) material + parts (eye/glint/mouth + hair + cloth bones must exist before make_part)
    apply_protagonist_core(rig)          # v10: 20 core bones move to 思艺's high-waist layout
    style = "teacher" if is_teacher else cfg["style"]
    outfit = "cardigan" if is_teacher else cfg.get("outfit", "polo")
    has_skirt = girl and (is_teacher or cfg.get("bottom_type") == "skirt")
    extras = set()
    if has_skirt:
        extras.add("skirt")
    if outfit == "hoodie":
        extras.add("hood")
    if style == "ponytail":
        extras.add("ribbon"); extras.add("ponytail")
    elif style == "twin_tails":
        extras.add("ribbon")
    elif style == "buns":
        extras.add("bun")
    mat = make_material(name, png_path)
    add_face_bones(rig)                  # 5 face bones: eye.L/R, glint.L/R, mouth
    add_hair_bones(rig, style)           # 8 hair bones incl. hair_side.L/R
    cloth_names, hair_names = add_cloth_bones(rig, extras, is_teacher)   # 8+ cloth bones
    parts = char_boxes(sex, cfg, is_teacher)
    objs = []
    for part in ["Head", "Eyes", "Mouth", "Torso", "Hem", "Hood", "UpperArm_L", "UpperArm_R",
                 "Forearm_L", "Forearm_R", "Thigh_L", "Thigh_R", "LowerLeg_L", "LowerLeg_R", "Skirt"]:
        if part in parts and parts[part]:
            ob = make_part(f"{name}_{part}", parts[part], coll, mat, rig, uvs)
            objs.append(ob)

    # 3b) v10: rebuild NPC_Idle/Walk/Run/Wave from poses.py with 思艺's fit + hair tracks,
    #     then append cloth/accessory secondary-motion keys for every new bone
    motion_bones = ["hair_side.L", "hair_side.R"] + cloth_names + hair_names
    build_v10_actions(rig, motion_bones)

    n_bones = len(rig.data.bones)
    rig["character_name"] = name
    rig["kind"] = kind
    rig["sex"] = sex
    rig["based_on"] = (f"主角级配置 v10：思艺同款 20 骨高腰核心（PROTAG_CORE_BONES）+ 思艺同款 5 面骨 "
                       f"(eye.L/R · glint.L/R · mouth) + 8 发骨 (含 hair_side.L/R) + Cloth/配饰骨 "
                       f"({', '.join(cloth_names + hair_names)}) = {n_bones} bones / "
                       f"NPC_Idle,Walk,Run,Wave（主角 fit + 发摆 + 布料二级动态）")
    rig["eye_rig"] = ("思艺同款：墨黑眼块 eye.L/R 眨眼（scale Z 0.10，支点 z 26.0）+ 1×1 纯白高光滑块 "
                      "glint.L/R（Idle 右移 +1 px、Wave 下移 −1 px，Walk/Run 静止）+ mouth 骨静止闭合")
    rig["hair_rig"] = ("8 骨（Hair 集合，父级 head）：hair_bangs 刘海发丝、hair_lock.L/R 鬓角发绺、"
                       "hair_back.01–03 后发/马尾/双马尾/低发髻三段链、hair_side.L/R 侧发片；"
                       "动作内轨道与思艺一致，另含发梢/侧发随步与奔跑后飘")
    rig["cloth_rig"] = ("v10 Cloth/配饰二级动态骨：" + ", ".join(cloth_names + hair_names) +
                        "（袖口 cuff.L/R、下摆四象限 hem.fl/fr/bl/br；按服装追加 skirt.L/R、hood.L/R、"
                        "ribbon.L/R、bun.L/R；Idle 轻呼吸、Walk 随步摆动、Run 后飘/弹跳、Wave 慢晃）")
    out = os.path.join(char_dir, name + ".blend")
    bpy.ops.wm.save_as_mainfile(filepath=out)
    n_box = sum(len(v) for v in parts.values())
    print(f"[mate6] {name}: saved {out}  bones={n_bones}  parts={len(objs)}  boxes={n_box}")
    if DO_RENDER:
        render_preview(name, prev_dir)
    return out


if __name__ == "__main__":
    entries = [dict(name=n, kind="student", sex=g, cfg=c) for n, g, _s, c in R.STUDENTS] + [
        dict(name=R.TEACHER["name"], kind="teacher", sex="f", cfg=R.TEACHER["cfg"])]
    if ONLY:
        entries = [e for e in entries if e["name"] in ONLY]
    for e in entries:
        build_one(e)
    print(f"[mate6] done {len(entries)} characters -> {ROLES_DIR}/<名字>/")