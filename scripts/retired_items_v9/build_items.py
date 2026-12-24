# -*- coding: utf-8 -*-
"""Split the former 高一（3）班 classroom into a standalone item library -> 物品/<物品名>/<物品名>.blend

One item per kind of object ("每种物件独立一件"; repeated copies such as the 8 double desks or
16 chairs are built once).  Every item is normalised to its own origin: floor-standing items sit
on z = 0 centred in X/Y, wall-mounted items are centred on the origin facing -Y (seen from the
default front camera).  Geometry is the exact same voxel build code as the old
scripts/build_classroom.py, so colours / proportions / pixel textures are unchanged.

Outputs per item:
    物品/<物品名>/<物品名>.blend          collection <物品名> with 1 mesh (+1 texture plane for flat props)
    物品/<物品名>/renders/<物品名>.png    720 x 720 orthographic preview
    物品/<物品名>/textures/*.png         only for textured items (also packed into the .blend)

Run:
    blender --background --factory-startup --python scripts/build_items.py
    blender --background --factory-startup --python scripts/build_items.py -- --only 双人课桌,椅子
    blender --background --factory-startup --python scripts/build_items.py -- --no-render
"""
import math
import os
import random
import shutil
import sys
import time

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import classroom_kit as K  # noqa: E402
from classroom_kit import U, cmat, emat, tmat, MeshBuilder, textured_plane  # noqa: E402

ROOT = os.path.dirname(HERE)
ITEMS_DIR = os.path.join(ROOT, "物品")
SCENES_DIR = os.path.join(ROOT, "场景")
# Legacy texture source: only read while extracting (before 教室/ is removed); every textured item
# immediately keeps its own copy under 物品/<名>/textures/, which is what tmat() reads afterwards.
LEGACY_TEX_DIR = os.path.join(ROOT, "教室", "textures")

# ----------------------------------------------------------------------------
# Geometry constants (px, same as build_classroom.py)
# ----------------------------------------------------------------------------
X0, X1 = -87.0, 87.0
YF, YB = -52.0, 140.0
ZT = 62.0
WT = 3.0
WINS = [(-34.0, 10.0), (22.0, 66.0), (78.0, 122.0)]
WIN_Z0, WIN_Z1 = 19.0, 46.0
DOOR_Y0, DOOR_Y1, DOOR_Z1 = -49.0, -34.0, 38.0
PLAT_Z = 2.95
PLAT_Y = -38.5
SEAT_TOP = 7.62
DESK_TOP = 13.5
DESK_HW = 16.5
DESK_D = 12.0
PLAT_X1 = 46.0
TD_X0, TD_X1, TD_Y0, TD_Y1 = -21.0, -3.0, -47.4, -40.2
BS_X0, BS_X1, BS_Y0, BS_Y1, BS_Z = 52.0, 86.0, 128.0, 140.0, 52.0
SHELF_Z = [2.2, 10.8, 19.4, 28.0, 36.6, 45.2]
BN_X0, BN_X1, BN_Y0, BN_Y1, BN_Z = -62.0, 46.0, 128.0, 140.0, 15.5

# Palette
WALL = "#F6EDDD"
WAINSCOT = "#D9B98C"
RAIL = "#F4E8D4"
BASEBOARD = "#BE9265"
CEIL = "#FAF4E8"
BEAM = "#E2C497"
FLOORS = ["#D9B285", "#D0A778", "#E0BC90", "#D4AB7C", "#DCB78A"]
FRAME_W = "#FBF6EC"
WOOD_L = "#E3C193"
WOOD_M = "#D0A879"
WOOD_D = "#B88E63"
WOOD_K = "#8E6B4B"
METAL = "#CFC7B9"
METAL_D = "#A39A8C"
CHARCOAL = "#35303A"
CURTAIN = "#F8E3C9"
CURTAIN_TIE = "#E9B593"
BOOKS = ["#F2A6A0", "#F7C8DA", "#A3C9EC", "#A9DCC6", "#F9E2A2", "#D2C3EE",
         "#F6B98E", "#B8D8B0", "#FBF1DE", "#E78A7A", "#8FB8D8", "#F4C98B"]
CHAIR_COLORS = ["#F7C8DA", "#A9DCC6", "#A3C9EC", "#F9E2A2", "#D2C3EE", "#FBC7AE"]


# ============================================================================
# Item builders copied verbatim from build_classroom.py (same px coordinates)
# ============================================================================
def add_double_desk(b, cx, df):
    """One big two-seat desk for a pair of deskmates: 33 x 12 px top (z 13.5), 16 px per seat,
    a 1 px seam down the middle, two roomy book boxes, 6 metal legs."""
    xa, xb = cx - DESK_HW, cx + DESK_HW
    top = cmat(WOOD_L, 0.72, 0.2)
    edge = cmat(WOOD_M, 0.72, 0.2)
    b.box((xa, df, 12.7), (xb, df + DESK_D, DESK_TOP), top)
    b.box((xa - 0.06, df - 0.1, 12.86), (xb + 0.06, df + 0.1, DESK_TOP), edge)
    b.box((xa - 0.06, df + DESK_D - 0.1, 12.86), (xb + 0.06, df + DESK_D + 0.02, DESK_TOP), edge)
    b.box((xa - 0.06, df, 12.86), (xa + 0.02, df + DESK_D, DESK_TOP), edge)
    b.box((xb - 0.02, df, 12.86), (xb + 0.06, df + DESK_D, DESK_TOP), edge)
    b.box((cx - 0.16, df + 0.04, DESK_TOP), (cx + 0.16, df + DESK_D - 0.04, DESK_TOP + 0.03), edge)
    for sgn in (-1, 1):
        sx0, sx1 = (cx + 0.8, xb - 1.15) if sgn > 0 else (xa + 1.15, cx - 0.8)
        b.box((sx0, df + 0.9, 10.25), (sx1, df + DESK_D - 1.45, 12.7), cmat(WOOD_M, 0.78, 0.16))
        b.box((sx0 + 1.1, df + DESK_D - 1.47, 10.85), (sx1 - 1.1, df + DESK_D - 1.37, 12.2), cmat(WOOD_K, 0.82, 0.12))
    mt = cmat(METAL, 0.55, 0.3, 0.15)
    md = cmat(METAL_D, 0.6, 0.25, 0.15)
    for lx in (xa + 1.1, cx - 1.0, cx + 1.0, xb - 1.1):
        for ly in (df + 0.45, df + DESK_D - 1.25):
            b.box((lx - 0.4, ly, 0.7), (lx + 0.4, ly + 0.8, 12.7), mt)
            b.box((lx - 0.42, ly - 0.02, 0.0), (lx + 0.42, ly + 0.82, 0.7), md)
    b.box((xa + 1.1, df + 0.62, 3.1), (xb - 1.1, df + 1.08, 3.8), mt)
    b.box((xa + 1.1, df + DESK_D - 1.42, 3.1), (xb - 1.1, df + DESK_D - 0.96, 3.8), mt)


def add_chair(b, cx, cy, color):
    c = cmat(color, 0.86, 0.12)
    c_hi = cmat(K.lighten(color, 0.22), 0.9, 0.08)
    mt = cmat(METAL, 0.55, 0.3, 0.15)
    md = cmat(METAL_D, 0.6, 0.25, 0.15)
    b.box((cx - 3.6, cy - 3.6, 6.55), (cx + 3.6, cy + 3.6, 7.45), c)
    b.box((cx - 3.4, cy - 3.4, 7.45), (cx + 3.4, cy + 3.4, SEAT_TOP), c_hi)
    for sx in (-1, 1):
        b.box((cx + sx * 3.35 - 0.38, cy - 3.45, 0.7), (cx + sx * 3.35 + 0.38, cy - 2.69, 6.55), mt)
        b.box((cx + sx * 3.35 - 0.4, cy - 3.47, 0.0), (cx + sx * 3.35 + 0.4, cy - 2.67, 0.7), md)
        b.box((cx + sx * 3.35 - 0.38, cy + 2.69, 0.7), (cx + sx * 3.35 + 0.38, cy + 3.45, 15.3), mt)
        b.box((cx + sx * 3.35 - 0.4, cy + 2.67, 0.0), (cx + sx * 3.35 + 0.4, cy + 3.47, 0.7), md)
    b.box((cx - 3.6, cy + 3.05, 10.3), (cx + 3.6, cy + 3.78, 15.55), c)
    b.box((cx - 3.15, cy + 2.82, 10.9), (cx + 3.15, cy + 3.05, 15.0), c_hi)
    b.box((cx - 3.72, cy + 3.0, 15.3), (cx + 3.72, cy + 3.82, 15.75), c_hi)


def add_plush_bear(b, cx, cy, z0):
    tan = cmat("#D9A878", 0.95, 0.04)
    tan_d = cmat("#C08F62", 0.95, 0.04)
    cream = cmat("#FFF0DC", 0.95, 0.04)
    dark = cmat("#3B2C28", 0.6, 0.2)
    b.box((cx - 2.3, cy - 1.9, z0), (cx + 2.3, cy + 1.7, z0 + 4.2), tan)
    b.box((cx - 1.4, cy - 1.98, z0 + 0.5), (cx + 1.4, cy - 1.85, z0 + 3.2), cream)
    b.box((cx - 1.9, cy - 1.7, z0 + 4.2), (cx + 1.9, cy + 1.5, z0 + 7.6), tan)
    for sx in (-1, 1):
        b.box((cx + sx * 1.55 - 0.6, cy - 1.2, z0 + 7.3), (cx + sx * 1.55 + 0.6, cy + 0.0, z0 + 8.5), tan_d)
    b.box((cx - 0.95, cy - 1.86, z0 + 4.9), (cx + 0.95, cy - 1.66, z0 + 6.0), cream)
    b.box((cx - 0.35, cy - 1.95, z0 + 5.5), (cx + 0.35, cy - 1.84, z0 + 5.95), dark)
    for sx in (-1, 1):
        b.box((cx + sx * 0.95 - 0.22, cy - 1.8, z0 + 6.3), (cx + sx * 0.95 + 0.22, cy - 1.68, z0 + 6.78), dark)
    for sx in (-1, 1):
        b.box((cx + sx * 1.9 - 0.75, cy - 1.5, z0 + 1.4), (cx + sx * 1.9 + 0.75, cy + 0.9, z0 + 3.8), tan_d)
        b.box((cx + sx * 1.05 - 0.8, cy - 3.3, z0 + 0.0), (cx + sx * 1.05 + 0.8, cy - 1.7, z0 + 1.5), tan_d)


def add_big_plant(b, cx, cy, z0=0.0, s=1.0, pot="#D08E6E"):
    pm = cmat(pot, 0.85, 0.1)
    pd = cmat(K.darken(pot, 0.12), 0.85, 0.1)
    soil = cmat("#6B4E3D", 0.95, 0.04)
    trunk = cmat("#9A7350", 0.85, 0.1)
    g1 = cmat("#7FB78A", 0.86, 0.1)
    g2 = cmat("#96C99E", 0.86, 0.1)
    g3 = cmat("#6BA57B", 0.86, 0.1)
    b.box((cx - 2.0 * s, cy - 2.0 * s, z0), (cx + 2.0 * s, cy + 2.0 * s, z0 + 3.4 * s), pm)
    b.box((cx - 2.35 * s, cy - 2.35 * s, z0 + 3.1 * s), (cx + 2.35 * s, cy + 2.35 * s, z0 + 4.1 * s), pd)
    b.box((cx - 1.9 * s, cy - 1.9 * s, z0 + 4.1 * s), (cx + 1.9 * s, cy + 1.9 * s, z0 + 4.35 * s), soil)
    b.box((cx - 0.5 * s, cy - 0.5 * s, z0 + 4.3 * s), (cx + 0.5 * s, cy + 0.5 * s, z0 + 13.5 * s), trunk)
    leaves = [
        ((-8.2, -1.4, 12.6), (-0.4, 0.9, 14.2), g1, ("Y", 24)),
        ((0.4, -1.2, 14.6), (8.0, 1.2, 16.2), g2, ("Y", -22)),
        ((-7.0, -1.2, 16.2), (-0.3, 1.1, 17.6), g3, ("Y", 18)),
        ((0.3, -1.3, 18.0), (7.4, 1.1, 19.6), g1, ("Y", -16)),
        ((-5.6, -0.9, 19.4), (0.2, 1.0, 21.0), g2, ("Y", -14)),
        ((-0.2, -1.0, 20.6), (5.4, 1.0, 22.2), g3, ("Y", 12)),
        ((-1.0, -1.0, 13.6), (1.2, 1.2, 21.6), g3, ("Y", 0)),
    ]
    for (xa, ya, za), (xb, yb, zb), m, rot in leaves:
        b.box((cx + xa * s, cy + ya * s, z0 + za * s), (cx + xb * s, cy + yb * s, z0 + zb * s), m, rot=("Y", rot[1]))


def add_small_plant(b, cx, cy, z0, pot="#E0A184", leaf="#7FB78A", leaf2="#9BCBA0", kind="leaf", s=1.0):
    pm = cmat(pot, 0.85, 0.1)
    lm = cmat(leaf, 0.86, 0.1)
    lm2 = cmat(leaf2, 0.86, 0.1)
    soil = cmat("#6B4E3D", 0.95, 0.04)
    b.box((cx - 1.1 * s, cy - 1.1 * s, z0), (cx + 1.1 * s, cy + 1.1 * s, z0 + 1.6 * s), pm)
    b.box((cx - 1.25 * s, cy - 1.25 * s, z0 + 1.4 * s), (cx + 1.25 * s, cy + 1.25 * s, z0 + 2.0 * s), cmat(K.darken(pot, 0.1), 0.85, 0.1))
    b.box((cx - 0.95 * s, cy - 0.95 * s, z0 + 2.0 * s), (cx + 0.95 * s, cy + 0.95 * s, z0 + 2.15 * s), soil)
    if kind == "leaf":
        b.box((cx - 1.5 * s, cy - 1.3 * s, z0 + 2.15 * s), (cx + 1.5 * s, cy + 1.3 * s, z0 + 3.5 * s), lm)
        b.box((cx - 1.0 * s, cy - 1.5 * s, z0 + 3.5 * s), (cx + 1.0 * s, cy + 1.1 * s, z0 + 4.6 * s), lm2)
        b.box((cx - 1.9 * s, cy - 1.0 * s, z0 + 2.8 * s), (cx - 0.6 * s, cy + 1.0 * s, z0 + 3.9 * s), lm2, rot=("Y", 18))
        b.box((cx + 0.6 * s, cy - 1.0 * s, z0 + 3.0 * s), (cx + 1.9 * s, cy + 1.0 * s, z0 + 4.1 * s), lm, rot=("Y", -16))
    elif kind == "cactus":
        b.box((cx - 0.8 * s, cy - 0.8 * s, z0 + 2.15 * s), (cx + 0.8 * s, cy + 0.8 * s, z0 + 4.4 * s), lm)
        b.box((cx + 0.8 * s, cy - 0.55 * s, z0 + 2.7 * s), (cx + 1.7 * s, cy + 0.55 * s, z0 + 3.8 * s), lm2)
        b.box((cx - 0.2 * s, cy - 0.2 * s, z0 + 4.4 * s), (cx + 0.2 * s, cy + 0.2 * s, z0 + 4.8 * s), cmat("#F7A8B8", 0.9, 0.05))
    elif kind == "flower":
        b.box((cx - 0.35 * s, cy - 0.35 * s, z0 + 2.15 * s), (cx + 0.35 * s, cy + 0.35 * s, z0 + 4.0 * s), cmat("#7FB78A", 0.86, 0.1))
        b.box((cx - 1.3 * s, cy - 0.5 * s, z0 + 3.2 * s), (cx + 1.3 * s, cy + 0.5 * s, z0 + 4.0 * s), lm)
        b.box((cx - 0.9 * s, cy - 0.9 * s, z0 + 3.9 * s), (cx + 0.9 * s, cy + 0.9 * s, z0 + 5.3 * s), cmat("#F7A8B8", 0.9, 0.06))
        b.box((cx - 0.35 * s, cy - 0.35 * s, z0 + 5.3 * s), (cx + 0.35 * s, cy + 0.35 * s, z0 + 5.8 * s), cmat("#FFD37E", 0.85, 0.08))


def add_photo_frame(b, cy, cz, w, h, frame="#C99B6D", mat="#FBF6EC", photo="#A3C9EC", accent="#F9E2A2", motif="sun"):
    fr = cmat(frame, 0.72, 0.2)
    b.box((X0 + 0.02, cy - w / 2, cz - h / 2), (X0 + 0.55, cy + w / 2, cz + h / 2), fr)
    b.box((X0 + 0.55, cy - w / 2 + 0.85, cz - h / 2 + 0.85), (X0 + 0.63, cy + w / 2 - 0.85, cz + h / 2 - 0.85), cmat(mat, 0.9, 0.06))
    px1 = X0 + 0.7
    b.box((X0 + 0.63, cy - w / 2 + 1.7, cz - h / 2 + 1.7), (px1, cy + w / 2 - 1.7, cz + h / 2 - 1.7), cmat(photo, 0.88, 0.08))
    if motif == "sun":
        b.box((px1, cy + w / 2 - 4.0, cz + h / 2 - 4.4), (px1 + 0.06, cy + w / 2 - 2.2, cz + h / 2 - 2.6), cmat(accent, 0.86, 0.08))
        b.box((px1, cy - w / 2 + 1.7, cz - h / 2 + 1.7), (px1 + 0.06, cy + w / 2 - 1.7, cz - h / 2 + 1.7 + (h - 3.4) * 0.4), cmat("#A9DCC6", 0.88, 0.08))
    elif motif == "heart":
        hw = min(w, h) * 0.16
        b.box((px1, cy - hw * 2.4, cz - hw * 0.6), (px1 + 0.06, cy - hw * 0.4, cz + hw * 1.6), cmat(accent, 0.86, 0.08))
        b.box((px1, cy + hw * 0.4, cz - hw * 0.6), (px1 + 0.06, cy + hw * 2.4, cz + hw * 1.6), cmat(accent, 0.86, 0.08))
        b.box((px1, cy - hw * 1.4, cz - hw * 1.8), (px1 + 0.06, cy + hw * 1.4, cz + hw * 0.8), cmat(accent, 0.86, 0.08))
    elif motif == "photo":
        b.box((px1, cy - w / 2 + 2.6, cz - 1.2), (px1 + 0.06, cy + 0.4, cz + h / 2 - 2.6), cmat(accent, 0.86, 0.08))
        b.box((px1, cy - w / 2 + 2.6, cz - 1.4), (px1 + 0.06, cy + w / 2 - 2.6, cz - 0.3), cmat("#A9DCC6", 0.88, 0.08))
    else:  # hills
        b.box((px1, cy - w / 2 + 2.2, cz - h / 2 + 2.6), (px1 + 0.06, cy + 1.2, cz - h / 2 + 6.0), cmat(accent, 0.86, 0.08), rot=("X", 18))
        b.box((px1, cy - 1.0, cz - h / 2 + 2.6), (px1 + 0.06, cy + w / 2 - 2.2, cz - h / 2 + 5.4), cmat("#F7C8DA", 0.86, 0.08), rot=("X", -14))


def add_book(b, cx, cy, z0, w, d, h, color, rot=0.0):
    m = cmat(color, 0.86, 0.1)
    b.box((cx - w / 2, cy - d / 2, z0), (cx + w / 2, cy + d / 2, z0 + h), m, rot=("Z", rot))
    b.box((cx - w / 2 + 0.12, cy - d / 2 - 0.04, z0 + 0.07), (cx + w / 2 - 0.12, cy + d / 2 - 0.35, z0 + h - 0.07),
          cmat("#FFF8EA", 0.9, 0.06), rot=("Z", rot))


def add_book_stack(b, cx, cy, z0, n, r2, scale=1.0):
    z = z0
    for i in range(n):
        w = r2.uniform(3.7, 4.5) * scale
        d = r2.uniform(2.8, 3.4) * scale
        h = r2.uniform(0.52, 0.72) * scale
        ox = r2.uniform(-0.35, 0.35)
        oy = r2.uniform(-0.3, 0.3)
        add_book(b, cx + ox, cy + oy, z, w, d, h, r2.choice(BOOKS), rot=r2.uniform(-10, 10))
        z += h
    return z


def add_notebook_open(b, cx, cy, z0, cover="#F2A6A0", rot=0.0):
    b.box((cx - 2.5, cy - 1.75, z0), (cx + 2.5, cy + 1.75, z0 + 0.16), cmat(cover, 0.86, 0.1), rot=("Z", rot))
    b.box((cx - 2.3, cy - 1.55, z0 + 0.16), (cx - 0.06, cy + 1.55, z0 + 0.32), cmat("#FFFDF6", 0.9, 0.06), rot=("Z", rot))
    b.box((cx + 0.06, cy - 1.55, z0 + 0.16), (cx + 2.3, cy + 1.55, z0 + 0.32), cmat("#FFFDF6", 0.9, 0.06), rot=("Z", rot))
    for k in (-0.6, 0.2):
        b.box((cx - 1.9 + k, cy - 0.9 + k, z0 + 0.33), (cx - 0.5 + k, cy - 0.45 + k, z0 + 0.36), cmat("#D9D2C4", 0.9, 0.05), rot=("Z", rot))


def add_mug(b, cx, cy, z0, color="#FFF4E2"):
    b.box((cx - 0.75, cy - 0.75, z0), (cx + 0.75, cy + 0.75, z0 + 1.9), cmat(color, 0.7, 0.2))
    b.box((cx - 0.55, cy - 0.55, z0 + 1.85), (cx + 0.55, cy + 0.55, z0 + 1.95), cmat("#8B5E3C", 0.7, 0.2))
    b.box((cx + 0.75, cy - 0.3, z0 + 0.45), (cx + 1.25, cy + 0.3, z0 + 1.4), cmat(color, 0.7, 0.2))


def add_thermos(b, cx, cy, z0, color="#A9DCC6"):
    b.box((cx - 0.7, cy - 0.7, z0), (cx + 0.7, cy + 0.7, z0 + 2.65), cmat(color, 0.55, 0.3))
    b.box((cx - 0.56, cy - 0.56, z0 + 2.65), (cx + 0.56, cy + 0.56, z0 + 3.25), cmat("#FFF4E2", 0.7, 0.2))
    b.box((cx - 0.74, cy - 0.74, z0 + 1.3), (cx + 0.74, cy + 0.74, z0 + 1.62), cmat(K.lighten(color, 0.3), 0.6, 0.25))


def add_pencilcase(b, cx, cy, z0, color="#F7C8DA"):
    b.box((cx - 1.65, cy - 0.8, z0), (cx + 1.65, cy + 0.8, z0 + 0.85), cmat(color, 0.86, 0.1))
    b.box((cx - 1.5, cy - 0.22, z0 + 0.85), (cx + 1.5, cy + 0.22, z0 + 0.98), cmat("#FFF4E2", 0.85, 0.1))


def add_pen(b, cx, cy, z0, color="#E57373", rot=0.0):
    b.box((cx - 1.0, cy - 0.14, z0), (cx + 1.0, cy + 0.14, z0 + 0.2), cmat(color, 0.6, 0.25), rot=("Z", rot))


def add_nap_pillow(b, cx, cy, z0, color="#F9E2A2", rot=0.0, face=True):
    """Small 午睡枕 (5.8 x 3.8 x 1.45 px) with a soft highlight and a sleepy face on the front."""
    b.box((cx - 2.9, cy - 1.9, z0), (cx + 2.9, cy + 1.9, z0 + 1.2), cmat(color, 0.92, 0.06), rot=("Z", rot))
    b.box((cx - 2.5, cy - 1.6, z0 + 1.2), (cx + 2.5, cy + 1.6, z0 + 1.42), cmat(K.lighten(color, 0.32), 0.92, 0.06), rot=("Z", rot))
    if face:
        dark = cmat("#5A4A55", 0.8, 0.1)
        for sx in (-1, 1):
            b.box((cx + sx * 1.25 - 0.28, cy - 1.96, z0 + 0.42), (cx + sx * 1.25 + 0.28, cy - 1.88, z0 + 0.92), dark, rot=("Z", rot))
        b.box((cx - 0.45, cy - 1.96, z0 + 0.26), (cx + 0.45, cy - 1.88, z0 + 0.56), dark, rot=("Z", rot))


# ============================================================================
# Item registry
# ============================================================================
ITEMS = []


def item(name, rot=0.0, anchor="floor", tex=(), view="iso"):
    """anchor: 'floor' -> bbox bottom-centre at origin; 'center' -> bbox centre at origin.
    rot: degrees about Z to bring the item's visible face toward -Y (front camera).
    view: preview camera direction preset ('iso' | 'flat' | 'under')."""
    def deco(fn):
        ITEMS.append(dict(name=name, fn=fn, rot=rot, anchor=anchor, tex=tuple(tex), view=view))
        return fn
    return deco


# ----------------------------------------------------------------------------
# A. room shell pieces
# ----------------------------------------------------------------------------
@item("地板")
def _it_floor(c):
    b = c.boxes()
    rng = random.Random(20261219)
    y = YF - 3.0
    row = 0
    while y < YB + 3.0:
        y1 = min(YB + 3.0, y + 5.2)
        x = X0 - 3.0 + (row % 2) * 14.0
        while x < X1 + 3.0:
            plen = rng.choice([24.0, 30.0, 38.0, 44.0, 52.0])
            x1 = min(X1 + 3.0, x + plen)
            b.box((x, y, -0.8), (x1, y1, 0.0), cmat(rng.choice(FLOORS), 0.72, 0.22))
            x = x1
        y = y1
        row += 1


@item("天花板", view="under")
def _it_ceiling(c):
    b = c.boxes()
    b.box((X0 - 3, YF - 3, ZT), (X1 + 3, YB + 3, ZT + 2.0), cmat(CEIL, 0.9, 0.08))
    for by in (-12.0, 28.0, 68.0, 108.0):
        b.box((X0, by - 1.5, ZT - 2.6), (X1, by + 1.5, ZT), cmat(BEAM, 0.8, 0.14))
    for lx in (-42.0, 42.0):
        for ly in (-32.0, 8.0, 48.0, 88.0, 124.0):
            b.box((lx - 8.2, ly - 3.0, ZT - 0.7), (lx + 8.2, ly + 3.0, ZT - 0.05), cmat("#EFE7D6", 0.8, 0.12))
            b.box((lx - 7.2, ly - 2.1, ZT - 1.32), (lx + 7.2, ly + 2.1, ZT - 0.68), emat("#FFF3D8", 3.2))


@item("前墙", rot=180.0, view="flat")
def _it_wall_front(c):
    b = c.boxes()
    b.box((X0 - 3, YF - 3, 0), (X1 + 3, YF, ZT), cmat(WALL, 0.92, 0.06))
    b.box((X0, YF, 0), (X1, YF + 0.6, 16.0), cmat(WAINSCOT, 0.82, 0.14))
    b.box((X0, YF, 0), (X1, YF + 0.85, 1.8), cmat(BASEBOARD, 0.78, 0.16))
    b.box((X0, YF, 15.4), (X1, YF + 0.95, 16.5), cmat(RAIL, 0.85, 0.12))


@item("后墙", view="flat")
def _it_wall_back(c):
    b = c.boxes()
    b.box((X0 - 3, YB, 0), (X1 + 3, YB + 3, ZT), cmat(WALL, 0.92, 0.06))
    b.box((X0, YB - 0.6, 0), (X1, YB, 16.0), cmat(WAINSCOT, 0.82, 0.14))
    b.box((X0, YB - 0.85, 0), (X1, YB, 1.8), cmat(BASEBOARD, 0.78, 0.16))
    b.box((X0, YB - 0.95, 15.4), (X1, YB, 16.5), cmat(RAIL, 0.85, 0.12))


@item("门墙", rot=-90.0, view="flat")
def _it_wall_door(c):
    b = c.boxes()
    b.box((X0 - 3, YF - 3, 0), (X0, DOOR_Y0, ZT), cmat(WALL, 0.92, 0.06))
    b.box((X0 - 3, DOOR_Y1, 0), (X0, YB + 3, ZT), cmat(WALL, 0.92, 0.06))
    b.box((X0 - 3, DOOR_Y0, DOOR_Z1), (X0, DOOR_Y1, ZT), cmat(WALL, 0.92, 0.06))
    for ya, yb in [(YF, DOOR_Y0), (DOOR_Y1, YB)]:
        b.box((X0, ya, 0), (X0 + 0.6, yb, 16.0), cmat(WAINSCOT, 0.82, 0.14))
        b.box((X0, ya, 0), (X0 + 0.85, yb, 1.8), cmat(BASEBOARD, 0.78, 0.16))
        b.box((X0, ya, 15.4), (X0 + 0.95, yb, 16.5), cmat(RAIL, 0.85, 0.12))


@item("窗墙", rot=90.0, view="flat")
def _it_wall_window(c):
    b = c.boxes()
    b.box((X1, YF - 3, 0), (X1 + WT, YB + 3, WIN_Z0), cmat(WALL, 0.92, 0.06))
    b.box((X1, YF - 3, WIN_Z1), (X1 + WT, YB + 3, ZT), cmat(WALL, 0.92, 0.06))
    pillars = [(YF - 3, WINS[0][0])] + [(WINS[i][1], WINS[i + 1][0]) for i in range(len(WINS) - 1)] + [(WINS[-1][1], YB + 3)]
    for ya, yb in pillars:
        b.box((X1, ya, WIN_Z0), (X1 + WT, yb, WIN_Z1), cmat(WALL, 0.92, 0.06))
    b.box((X1 - 0.6, YF, 0), (X1, YB, 16.0), cmat(WAINSCOT, 0.82, 0.14))
    b.box((X1 - 0.85, YF, 0), (X1, YB, 1.8), cmat(BASEBOARD, 0.78, 0.16))
    b.box((X1 - 0.95, YF, 15.4), (X1, YB, 16.5), cmat(RAIL, 0.85, 0.12))


@item("窗", rot=90.0, anchor="center", view="flat")
def _it_window(c):
    # one of the three identical 44 px windows (the middle one, y 22..66)
    b = c.boxes()
    wy0, wy1 = WINS[1]
    fr_m = cmat(FRAME_W, 0.82, 0.14)
    cur = cmat(CURTAIN, 0.9, 0.06)
    cur2 = cmat(K.lighten(CURTAIN, 0.35), 0.9, 0.06)
    tie = cmat(CURTAIN_TIE, 0.88, 0.08)
    b.box((X1 - 1.6, wy0 - 1.4, WIN_Z0 - 0.55), (X1 + 1.6, wy1 + 1.4, WIN_Z0 + 0.05), cmat(WOOD_L, 0.75, 0.18))
    b.box((X1 - 0.3, wy0, WIN_Z0), (X1 + 1.2, wy0 + 1.0, WIN_Z1), fr_m)
    b.box((X1 - 0.3, wy1 - 1.0, WIN_Z0), (X1 + 1.2, wy1, WIN_Z1), fr_m)
    b.box((X1 - 0.3, wy0 + 1.0, WIN_Z1 - 1.0), (X1 + 1.2, wy1 - 1.0, WIN_Z1), fr_m)
    b.box((X1 - 0.3, wy0 + 1.0, WIN_Z0), (X1 + 1.2, wy1 - 1.0, WIN_Z0 + 0.85), fr_m)
    mid = (wy0 + wy1) * 0.5
    b.box((X1 - 0.2, mid - 0.45, WIN_Z0 + 0.85), (X1 + 1.0, mid + 0.45, WIN_Z1 - 1.0), fr_m)
    b.box((X1 - 0.2, wy0 + 1.0, 31.8), (X1 + 1.0, wy1 - 1.0, 32.6), fr_m)
    b.box((X1 - 2.3, wy0 - 2.6, 47.5), (X1 - 1.5, wy1 + 2.6, 48.3), cmat(WOOD_M, 0.6, 0.25))
    for side in (0, 1):
        if side == 0:
            ya, yb = wy0 - 1.6, wy0 + 4.6
            yt0, yt1 = wy0 - 1.3, wy0 + 2.8
            ys0, ys1 = wy0 - 1.6, wy0 + 4.2
        else:
            ya, yb = wy1 - 4.6, wy1 + 1.6
            yt0, yt1 = wy1 - 2.8, wy1 + 1.3
            ys0, ys1 = wy1 - 4.2, wy1 + 1.6
        b.box((X1 - 2.6, ya, 32.0), (X1 - 1.65, yb, 47.6), cur)
        b.box((X1 - 2.66, ya + 0.5, 32.0), (X1 - 1.7, ya + 1.5, 47.6), cur2)
        b.box((X1 - 2.75, yt0, 29.3), (X1 - 1.6, yt1, 32.0), tie)
        b.box((X1 - 2.6, ys0, 19.2), (X1 - 1.65, ys1, 29.3), cur)
        b.box((X1 - 2.66, ys0 + 0.5, 19.2), (X1 - 1.7, ys0 + 1.5, 29.3), cur2)


@item("门", rot=-90.0, view="flat")
def _it_door(c):
    b = c.boxes()
    b.box((X0 - 0.1, DOOR_Y0 - 0.7, 0), (X0 + 0.85, DOOR_Y0, DOOR_Z1 + 0.7), cmat(FRAME_W, 0.8, 0.15))
    b.box((X0 - 0.1, DOOR_Y1, 0), (X0 + 0.85, DOOR_Y1 + 0.7, DOOR_Z1 + 0.7), cmat(FRAME_W, 0.8, 0.15))
    b.box((X0 - 0.1, DOOR_Y0, DOOR_Z1), (X0 + 0.85, DOOR_Y1, DOOR_Z1 + 0.7), cmat(FRAME_W, 0.8, 0.15))
    b.box((X0 - 2.0, DOOR_Y0 + 0.1, 0.0), (X0 - 0.45, DOOR_Y1 - 0.1, DOOR_Z1 - 0.2), cmat("#C99B6D", 0.78, 0.16))
    b.box((X0 - 0.47, DOOR_Y0 + 3.2, 22.0), (X0 - 0.34, DOOR_Y1 - 3.2, 33.8), emat("#FFF0D2", 1.1))
    b.box((X0 - 0.5, DOOR_Y0 + 2.5, 33.8), (X0 - 0.38, DOOR_Y1 - 2.5, 34.6), cmat(WOOD_D, 0.78, 0.16))
    b.box((X0 - 0.5, DOOR_Y0 + 2.5, 21.2), (X0 - 0.38, DOOR_Y1 - 2.5, 22.0), cmat(WOOD_D, 0.78, 0.16))
    b.box((X0 - 0.5, DOOR_Y0 + 2.5, 22.0), (X0 - 0.38, DOOR_Y0 + 3.2, 33.8), cmat(WOOD_D, 0.78, 0.16))
    b.box((X0 - 0.5, DOOR_Y1 - 3.2, 22.0), (X0 - 0.38, DOOR_Y1 - 2.5, 33.8), cmat(WOOD_D, 0.78, 0.16))
    b.box((X0 - 0.47, DOOR_Y0 + 3.2, 5.0), (X0 - 0.34, DOOR_Y1 - 3.2, 17.8), cmat("#D9B184", 0.78, 0.16))
    b.box((X0 - 0.35, DOOR_Y1 - 2.9, 16.0), (X0 - 0.05, DOOR_Y1 - 1.7, 18.2), cmat("#E8C36A", 0.4, 0.4, 0.4))
    b.box((X0 - 0.05, DOOR_Y1 - 2.55, 16.6), (X0 + 0.75, DOOR_Y1 - 2.05, 17.6), cmat("#E8C36A", 0.4, 0.4, 0.4))


@item("窗外景板", rot=90.0, anchor="center", tex=("window_view.png",), view="flat")
def _it_window_view(c):
    c.plane(None, "-X", (X1 + 18.0, 44.0, 33.0), 232.0, 112.0, tmat("window_view", "window_view.png", emit=1.55, rough=0.9))


# ----------------------------------------------------------------------------
# B. furniture & textiles
# ----------------------------------------------------------------------------
@item("双人课桌")
def _it_desk(c):
    add_double_desk(c.boxes(), 0.0, 0.0)


@item("椅子")
def _it_chair(c):
    add_chair(c.boxes(), 0.0, 0.0, CHAIR_COLORS[0])


@item("讲台")
def _it_podium(c):
    b = c.boxes()
    b.box((X0 + 1, YF, 0), (PLAT_X1 - 0.25, PLAT_Y + 0.25, PLAT_Z - 0.45), cmat(WOOD_M, 0.78, 0.16))
    b.box((X0 + 0.6, YF, PLAT_Z - 0.45), (PLAT_X1, PLAT_Y, PLAT_Z), cmat(WOOD_L, 0.72, 0.18))
    b.box((X0 + 1, PLAT_Y - 0.02, PLAT_Z - 0.45), (PLAT_X1 - 0.25, PLAT_Y + 0.25, PLAT_Z + 0.02), cmat(WOOD_D, 0.76, 0.16))


@item("讲桌")
def _it_teacher_desk(c):
    b = c.boxes()
    b.box((TD_X0 + 2.2, TD_Y0 + 0.3, PLAT_Z), (TD_X1 - 1.2, TD_Y1 - 0.5, 5.4), cmat(WOOD_D, 0.8, 0.14))
    b.box((TD_X0 + 1.0, TD_Y0 + 0.1, 5.4), (TD_X1 - 1.0, TD_Y1 - 0.2, 16.6), cmat(WOOD_M, 0.78, 0.16))
    b.box((TD_X0, TD_Y0, 16.6), (TD_X1, TD_Y1, 18.2), cmat(WOOD_L, 0.7, 0.2))
    b.box((TD_X0 + 0.05, TD_Y0 + 0.05, 16.2), (TD_X1 - 0.05, TD_Y1 - 0.05, 16.62), cmat(WOOD_D, 0.76, 0.16))
    b.box((TD_X0 + 3.2, TD_Y1 - 0.22, 7.2), (TD_X1 - 3.2, TD_Y1 + 0.18, 15.2), cmat(WOOD_L, 0.74, 0.18))


@item("书架")
def _it_bookshelf(c):
    b = c.boxes()
    # carcass
    b.box((BS_X0, BS_Y0, 0), (BS_X0 + 1.6, BS_Y1, BS_Z), cmat(WOOD_M, 0.78, 0.16))
    b.box((BS_X1 - 1.6, BS_Y0, 0), (BS_X1, BS_Y1, BS_Z), cmat(WOOD_M, 0.78, 0.16))
    b.box((BS_X0 + 1.6, BS_Y1 - 0.8, 0), (BS_X1 - 1.6, BS_Y1, BS_Z), cmat(WOOD_D, 0.82, 0.14))
    b.box((BS_X0 - 0.4, BS_Y0 - 0.4, BS_Z - 1.4), (BS_X1 + 0.4, BS_Y1, BS_Z + 0.3), cmat(WOOD_L, 0.72, 0.18))
    b.box((BS_X0, BS_Y0, 0), (BS_X1, BS_Y1, 2.2), cmat(WOOD_D, 0.8, 0.14))
    for sz in SHELF_Z[1:]:
        b.box((BS_X0 + 1.6, BS_Y0 + 0.3, sz), (BS_X1 - 1.6, BS_Y1 - 0.8, sz + 0.9), cmat(WOOD_L, 0.74, 0.18))
    # book spines (same seeded layout as the classroom shelf)
    sb_rng = random.Random(99)
    for row_i, sz in enumerate(SHELF_Z[:5]):
        z0 = sz + 0.9 if row_i > 0 else 2.2
        if row_i == 0:
            z0 = 2.2
        x = BS_X0 + 2.1
        while x < BS_X1 - 2.4:
            w = sb_rng.choice([0.95, 1.1, 1.25, 1.45, 1.6, 1.9])
            if sb_rng.random() < 0.1:
                x += sb_rng.uniform(1.2, 2.4)
                continue
            h = sb_rng.uniform(5.3, 7.4)
            col = sb_rng.choice(BOOKS)
            b.box((x, BS_Y0 + 0.9, z0), (x + w, BS_Y0 + 4.2, z0 + h), cmat(col, 0.86, 0.1))
            if sb_rng.random() < 0.35:
                b.box((x + 0.05, BS_Y0 + 0.85, z0 + h * 0.62), (x + w - 0.05, BS_Y0 + 0.92, z0 + h * 0.82), cmat("#FFF7E8", 0.85, 0.1))
            x += w + 0.12
    for (hx, n) in [(54.6, 3), (60.4, 2), (73.2, 3)]:
        zz = 46.1
        for k in range(n):
            bw = sb_rng.uniform(4.0, 4.8)
            b.box((hx + k * 0.15, BS_Y0 + 0.8, zz), (hx + bw + k * 0.15, BS_Y0 + 3.9, zz + 0.62), cmat(sb_rng.choice(BOOKS), 0.86, 0.1))
            zz += 0.62
    b.box((66.6, BS_Y0 + 0.8, 46.1), (72.0, BS_Y0 + 4.3, 48.6), cmat("#D9B98C", 0.9, 0.08))
    b.box((66.8, BS_Y0 + 0.8, 48.0), (71.8, BS_Y0 + 4.3, 48.55), cmat("#C79E70", 0.9, 0.08))
    # basket on the shelf top
    b.box((61.0, BS_Y0 + 2.0, BS_Z + 0.3), (66.8, BS_Y0 + 6.2, BS_Z + 3.2), cmat("#D9B98C", 0.9, 0.08))
    b.box((61.2, BS_Y0 + 2.0, BS_Z + 2.8), (66.6, BS_Y0 + 6.2, BS_Z + 3.35), cmat("#C79E70", 0.9, 0.08))


@item("阅读长凳")
def _it_bench(c):
    b = c.boxes()
    b.box((BN_X0, BN_Y0, 0), (BN_X1, BN_Y1, BN_Z), cmat(WOOD_M, 0.78, 0.16))
    b.box((BN_X0 - 0.4, BN_Y0 - 0.35, BN_Z - 0.2), (BN_X1 + 0.4, BN_Y1, BN_Z + 0.12), cmat(WOOD_L, 0.72, 0.18))
    for k in range(9):
        x0 = -58.2 + k * 11.4
        b.box((x0, BN_Y0 - 0.1, 4.3), (x0 + 9.2, BN_Y0 + 0.05, 12.6), cmat("#8D6B4E", 0.85, 0.1))
        if k in (1, 3, 5, 7):
            bc = ["#F7C8DA", "#A3C9EC", "#F9E2A2", "#A9DCC6"][k % 4]
            b.box((x0 + 1.5, BN_Y0 - 0.28, 4.6), (x0 + 3.2, BN_Y0 - 0.05, 9.7), cmat(bc, 0.86, 0.1))
            b.box((x0 + 3.5, BN_Y0 - 0.26, 4.6), (x0 + 5.0, BN_Y0 - 0.05, 8.9), cmat(BOOKS[(k + 5) % len(BOOKS)], 0.86, 0.1))
        if k == 4:
            b.box((x0 + 1.9, BN_Y0 - 0.3, 4.6), (x0 + 7.3, BN_Y0 - 0.05, 9.9), cmat("#D9B98C", 0.9, 0.08))
            b.box((x0 + 2.1, BN_Y0 - 0.34, 9.4), (x0 + 7.1, BN_Y0 - 0.05, 9.95), cmat("#C79E70", 0.9, 0.08))
        if k == 8:
            b.box((x0 + 2.0, BN_Y0 - 0.28, 4.6), (x0 + 7.2, BN_Y0 - 0.05, 8.8), cmat("#E9D9C0", 0.9, 0.06))
            b.box((x0 + 2.0, BN_Y0 - 0.36, 8.3), (x0 + 7.2, BN_Y0 - 0.05, 8.85), cmat("#C79E70", 0.9, 0.08))
    cush = [("#A9DCC6", -60.8, -36.2), ("#FBC7AE", -33.8, -9.2), ("#D2C3EE", -6.8, 17.8), ("#F9E2A2", 20.2, 44.8)]
    for col, xa, xb in cush:
        b.box((xa, BN_Y0 + 0.1, BN_Z + 0.12), (xb, BN_Y1 - 0.8, BN_Z + 1.05), cmat(col, 0.92, 0.05))
        b.box((xa + 0.3, BN_Y0 + 0.4, BN_Z + 1.05), (xb - 0.3, BN_Y1 - 1.1, BN_Z + 1.12), cmat(K.lighten(col, 0.25), 0.92, 0.05))


@item("抱枕")
def _it_throw_pillow(c):
    b = c.boxes()
    b.box((-55.4, YB - 3.0, 16.6), (-46.6, YB - 1.05, 24.4), cmat("#F7C8DA", 0.9, 0.06), rot=("Y", 7))
    b.box((-54.4, YB - 3.05, 17.5), (-47.6, YB - 2.95, 23.4), cmat("#FBD6E4", 0.9, 0.06), rot=("Y", 7))


@item("豆袋沙发")
def _it_beanbag(c):
    b = c.boxes()
    lil = "#CDBFEA"
    b.box((-83.3, 65.5, 0.3), (-67.7, 78.9, 5.2), cmat(lil, 0.95, 0.04))
    b.box((-81.9, 66.9, 5.2), (-69.1, 77.5, 10.2), cmat(K.lighten(lil, 0.15), 0.95, 0.04))
    b.box((-83.3, 75.5, 10.2), (-67.7, 80.1, 19.2), cmat(lil, 0.95, 0.04))
    b.box((-81.9, 76.5, 19.2), (-69.1, 79.7, 21.0), cmat(K.lighten(lil, 0.2), 0.95, 0.04))
    for (xa, xb) in [(-83.7, -80.9), (-70.1, -67.3)]:
        b.box((xa, 70.5, 10.2), (xb, 79.3, 15.4), cmat(K.darken(lil, 0.08), 0.95, 0.04))
    b.box((-80.5, 68.3, 10.2), (-70.5, 74.3, 10.9), cmat(K.lighten(lil, 0.25), 0.95, 0.04))


@item("茶几")
def _it_coffee_table(c):
    b = c.boxes()
    TX, TY = -75.0, 101.0
    b.box((TX - 8.2, TY - 4.9, 5.45), (TX + 8.2, TY + 4.9, 6.2), cmat(WOOD_M, 0.76, 0.18))
    b.box((TX - 7.5, TY - 4.5, 6.2), (TX + 7.5, TY + 4.5, 7.0), cmat(WOOD_L, 0.72, 0.2))
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box((TX + sx * 6.6 - 0.55, TY + sy * 3.6 - 0.55, 0.35), (TX + sx * 6.6 + 0.55, TY + sy * 3.6 + 0.55, 5.45), cmat(WOOD_M, 0.78, 0.16))
    b.box((TX - 6.6, TY - 3.4, 1.7), (TX + 6.6, TY + 3.4, 2.35), cmat(WOOD_M, 0.78, 0.16))


@item("落地灯")
def _it_floor_lamp(c):
    b = c.boxes()
    LX, LY = -82.8, 86.0
    b.box((LX - 2.5, LY - 2.5, 0.38), (LX + 2.5, LY + 2.5, 1.0), cmat(WOOD_K, 0.7, 0.2))
    b.box((LX - 0.5, LY - 0.5, 1.0), (LX + 0.5, LY + 0.5, 36.2), cmat(WOOD_M, 0.65, 0.24))
    lamp_mat = emat("#FFE2AE", 2.6)
    b.box((LX - 4.0, LY - 4.0, 35.4), (LX + 4.0, LY + 4.0, 37.4), lamp_mat)
    b.box((LX - 3.3, LY - 3.3, 37.4), (LX + 3.3, LY + 3.3, 39.8), lamp_mat)
    b.box((LX - 2.5, LY - 2.5, 39.8), (LX + 2.5, LY + 2.5, 40.9), lamp_mat)
    b.box((LX - 1.1, LY - 1.1, 40.9), (LX + 1.1, LY + 1.1, 41.6), cmat("#E8C36A", 0.5, 0.3, 0.2))


@item("大盆栽")
def _it_big_plant(c):
    add_big_plant(c.boxes(), 0.0, 0.0, 0.0, 1.0)


@item("小盆栽")
def _it_small_plant(c):
    add_small_plant(c.boxes(), 0.0, 0.0, 0.0, pot="#F3D2A8", kind="flower", s=1.0)


@item("地毯")
def _it_rug(c):
    b = c.boxes()
    b.box((X0 + 0.8, 50.0, 0.0), (-64.5, 135.0, 0.22), cmat("#EBD9BF", 0.95, 0.04))
    b.box((X0 + 2.6, 53.0, 0.22), (-66.5, 132.0, 0.32), cmat("#CFE0D0", 0.95, 0.04))
    b.box((X0 + 5.5, 57.0, 0.32), (-69.5, 128.0, 0.38), cmat("#F6E9D2", 0.95, 0.04))


@item("坐垫")
def _it_floor_cushion(c):
    b = c.boxes()
    fx, fy, fc, frot = -67.8, 90.0, "#F7C8DA", 12
    b.box((fx - 3.0, fy - 3.0, 0.38), (fx + 3.0, fy + 3.0, 1.55), cmat(fc, 0.94, 0.04), rot=("Z", frot))
    b.box((fx - 2.3, fy - 2.3, 1.55), (fx + 2.3, fy + 2.3, 1.75), cmat(K.lighten(fc, 0.22), 0.94, 0.04), rot=("Z", frot))


@item("毛绒熊")
def _it_plush_bear(c):
    add_plush_bear(c.boxes(), 0.0, 0.0, 0.0)


# ----------------------------------------------------------------------------
# C. wall decor
# ----------------------------------------------------------------------------
@item("一体机", rot=180.0, anchor="center", tex=("screen_welcome.png",), view="flat")
def _it_screen(c):
    b = c.boxes()
    b.box((-16.9, YF, 26.7), (16.9, YF + 0.95, 47.9), cmat(CHARCOAL, 0.5, 0.35))
    b.box((-17.15, YF + 0.95, 26.35), (17.15, YF + 1.22, 26.72), cmat(WOOD_M, 0.6, 0.25))
    c.plane("屏幕", "+Y", (0.0, YF + 0.97, 37.3), 32.0, 19.0, tmat("screen", "screen_welcome.png", emit=1.05, rough=0.45))
    for mx, mc in [(-9.5, "#E57373"), (-5.0, "#64B5F6"), (-0.5, "#FFD54F")]:
        b.box((mx, YF + 0.95, 26.72), (mx + 2.2, YF + 1.45, 27.16), cmat(mc, 0.6, 0.3))


@item("黑板", rot=180.0, anchor="center", tex=("board_left.png",), view="flat")
def _it_blackboard(c):
    b = c.boxes()
    xa, xb = 20.1, 49.9
    ia, ib = 21.0, 49.0
    fr_m = cmat("#C99B6D", 0.72, 0.2)
    b.box((xa, YF, 46.8), (xb, YF + 0.85, 47.7), fr_m)
    b.box((xa, YF, 26.9), (xb, YF + 0.85, 27.8), fr_m)
    b.box((xa, YF, 27.8), (ia, YF + 0.85, 46.8), fr_m)
    b.box((ib, YF, 27.8), (xb, YF + 0.85, 46.8), fr_m)
    c.plane("板面", "+Y", ((ia + ib) / 2, YF + 0.06, 37.3), 28.0, 19.0, tmat("board_left", "board_left.png", rough=0.9, spec=0.06))
    b.box((ia - 0.5, YF, 26.15), (ib + 0.5, YF + 1.35, 26.92), cmat(WOOD_L, 0.7, 0.2))
    xs = (25.5, 30.0)
    b.box((xs[0], YF + 0.5, 26.92), (xs[0] + 2.2, YF + 1.1, 27.36), cmat("#F7F3EA", 0.9, 0.08))
    b.box((xs[1], YF + 0.5, 26.92), (xs[1] + 2.0, YF + 1.1, 27.36), cmat("#F7C8DA", 0.9, 0.08))
    ex = 38.6
    b.box((ex, YF + 0.35, 26.92), (ex + 3.2, YF + 1.45, 27.55), cmat(WOOD_D, 0.8, 0.14))
    b.box((ex + 0.8, YF + 0.6, 27.55), (ex + 2.4, YF + 1.2, 27.95), cmat("#5C4A3E", 0.85, 0.1))


@item("挂钟", rot=180.0, anchor="center", tex=("clock.png",), view="flat")
def _it_clock(c):
    b = c.boxes()
    b.box((-3.0, YF, 49.0), (3.0, YF + 0.68, 55.0), cmat("#C99B6D", 0.7, 0.2))
    c.plane("表盘", "+Y", (0.0, YF + 0.7, 52.0), 5.5, 5.5, tmat("clock", "clock.png", rough=0.6))


@item("喇叭", rot=180.0, anchor="center", view="flat")
def _it_speaker(c):
    b = c.boxes()
    xa, xb = 72.0, 76.0
    b.box((xa, YF, 48.8), (xb, YF + 0.9, 52.6), cmat("#EFE6D6", 0.85, 0.1))
    b.box((xa + 1.0, YF + 0.9, 50.0), (xb - 1.0, YF + 1.05, 51.6), cmat("#B9AE9B", 0.85, 0.1))


@item("板报", anchor="center", tex=("bulletin_board.png",), view="flat")
def _it_bulletin(c):
    b = c.boxes()
    b.box((-49.3, YB - 0.9, 57.2), (49.3, YB, 58.6), cmat("#C99B6D", 0.72, 0.2))
    b.box((-49.3, YB - 0.9, 17.5), (49.3, YB, 18.8), cmat("#C99B6D", 0.72, 0.2))
    b.box((-49.3, YB - 0.9, 18.8), (-48.0, YB, 57.2), cmat("#C99B6D", 0.72, 0.2))
    b.box((48.0, YB - 0.9, 18.8), (49.3, YB, 57.2), cmat("#C99B6D", 0.72, 0.2))
    c.plane("版面", "-Y", (0.0, YB - 0.07, 38.0), 96.0, 38.4, tmat("bulletin", "bulletin_board.png", rough=0.85, spec=0.08))


@item("彩旗", anchor="center", view="flat")
def _it_pennants(c):
    b = c.boxes()
    flag_cols = ["#F7C8DA", "#A9DCC6", "#F9E2A2", "#A3C9EC", "#D2C3EE", "#FBC7AE"]
    b.box((-49.4, YB - 0.45, 60.6), (49.4, YB - 0.25, 60.95), cmat("#8A6A50", 0.8, 0.1))
    for i in range(29):
        fx = -46.9 + i * 3.35
        fb = 58.1 + (0.6 if i % 2 == 0 else 0.0) + 0.45 * abs((i % 6) - 2.5) * 0.5
        b.box((fx - 1.3, YB - 0.42, fb), (fx + 1.3, YB - 0.22, 60.65), cmat(flag_cols[i % 6], 0.88, 0.08))


@item("灯串", anchor="center", view="flat")
def _it_fairy_lights(c):
    b = c.boxes()
    for i in range(27):
        bx = -46.8 + i * 3.6
        bz = 57.85 + (0.35 if i % 2 == 0 else 0.0)
        b.box((bx - 0.42, YB - 1.12, bz), (bx + 0.42, YB - 0.86, bz + 0.55), emat("#FFD37E", 5.0))


@item("书架招牌", anchor="center", tex=("bookshelf_sign.png",), view="flat")
def _it_shelf_sign(c):
    c.plane(None, "-Y", (74.5, YB - 0.14, 57.8), 15.0, 4.2, tmat("bookshelf_sign", "bookshelf_sign.png", rough=0.8))


@item("挂钩", rot=-90.0, anchor="center", view="flat")
def _it_hooks(c):
    b = c.boxes()
    b.box((X0 + 0.1, -16.0, 30.0), (X0 + 0.8, 6.0, 31.7), cmat(WOOD_L, 0.72, 0.18))
    gold = cmat("#E8C36A", 0.45, 0.4, 0.35)
    for hy in (-12.0, -5.0, 2.0):
        b.box((X0 + 0.8, hy - 0.45, 29.1), (X0 + 1.5, hy + 0.45, 30.1), gold)


@item("帆布包", rot=-90.0, anchor="center", view="flat")
def _it_tote_bag(c):
    b = c.boxes()
    b.box((X0 + 0.5, -14.6, 20.6), (X0 + 2.3, -9.5, 29.2), cmat("#F6E6CC", 0.92, 0.06))
    b.box((X0 + 2.3, -13.6, 21.4), (X0 + 2.6, -10.4, 24.4), cmat("#F7A8B8", 0.9, 0.08))
    b.box((X0 + 1.7, -14.0, 29.2), (X0 + 2.25, -13.4, 30.3), cmat("#E9D4B4", 0.85, 0.1))
    b.box((X0 + 1.7, -10.7, 29.2), (X0 + 2.25, -10.1, 30.3), cmat("#E9D4B4", 0.85, 0.1))


@item("双肩包", rot=-90.0, anchor="center", view="flat")
def _it_backpack(c):
    b = c.boxes()
    gold = cmat("#E8C36A", 0.45, 0.4, 0.35)
    b.box((X0 + 0.2, -7.3, 21.2), (X0 + 2.9, -2.6, 29.0), cmat("#A9DCC6", 0.9, 0.08))
    b.box((X0 + 0.15, -7.35, 26.4), (X0 + 3.0, -2.55, 29.4), cmat("#8CCBB0", 0.9, 0.08))
    b.box((X0 + 2.9, -6.4, 22.2), (X0 + 3.2, -3.5, 25.5), cmat("#C4EADB", 0.9, 0.08))
    b.box((X0 + 2.9, -5.3, 26.9), (X0 + 3.12, -4.5, 27.7), gold)
    b.box((X0 + 1.7, -5.4, 29.3), (X0 + 2.3, -4.8, 30.3), cmat("#8CCBB0", 0.9, 0.08))
    b.box((X0 + 1.7, -3.6, 29.3), (X0 + 2.3, -3.0, 30.3), cmat("#8CCBB0", 0.9, 0.08))


@item("海报", rot=-90.0, anchor="center", tex=("poster_daily.png",), view="flat")
def _it_poster(c):
    b = c.boxes()
    px = X0 + 0.095
    c.plane("版面", "+X", (px, 30.0, 36.5), 10.0, 13.2, tmat("poster_daily", "poster_daily.png", rough=0.85, spec=0.06))
    fm = cmat("#C99B6D", 0.72, 0.2)
    b.box((X0, 23.9, 42.7), (X0 + 0.5, 36.1, 43.4), fm)
    b.box((X0, 23.9, 29.6), (X0 + 0.5, 36.1, 30.3), fm)
    b.box((X0, 23.9, 30.3), (X0 + 0.5, 24.6, 42.7), fm)
    b.box((X0, 35.4, 30.3), (X0 + 0.5, 36.1, 42.7), fm)


@item("门牌", rot=-90.0, anchor="center", tex=("door_plate.png",), view="flat")
def _it_door_plate(c):
    c.plane(None, "+X", (X0 + 0.06, -26.0, 33.2), 15.0, 4.4, tmat("door_plate", "door_plate.png", rough=0.8))


@item("相框", rot=-90.0, anchor="center", view="flat")
def _it_photo_frame(c):
    add_photo_frame(c.boxes(), 0.0, 0.0, 12.0, 14.0, photo="#BFD9E8", accent="#F9E2A2", motif="sun")


# ----------------------------------------------------------------------------
# D. desk / table-top props
# ----------------------------------------------------------------------------
@item("书本")
def _it_book(c):
    add_book(c.boxes(), 0.0, 0.0, 0.0, 4.0, 3.0, 0.62, "#A3C9EC")


@item("书堆")
def _it_book_stack(c):
    add_book_stack(c.boxes(), 0.0, 0.0, 0.0, 3, random.Random(5))


@item("笔记本")
def _it_notebook(c):
    add_notebook_open(c.boxes(), 0.0, 0.0, 0.0, cover="#F7C8DA", rot=-4)


@item("笔")
def _it_pen(c):
    add_pen(c.boxes(), 0.0, 0.0, 0.0, color="#E57373", rot=0)


@item("马克杯")
def _it_mug(c):
    add_mug(c.boxes(), 0.0, 0.0, 0.0, color="#FFF4E2")


@item("保温杯")
def _it_thermos(c):
    add_thermos(c.boxes(), 0.0, 0.0, 0.0, color="#A9DCC6")


@item("笔袋")
def _it_pencilcase(c):
    add_pencilcase(c.boxes(), 0.0, 0.0, 0.0, color="#F7C8DA")


@item("午睡枕")
def _it_nap_pillow(c):
    add_nap_pillow(c.boxes(), 0.0, 0.0, 0.0, color="#F9E2A2", rot=0, face=True)


@item("草莓牛奶")
def _it_strawberry_milk(c):
    b = c.boxes()
    dx, df, z = 0.0, 0.0, 0.0
    b.box((dx + 5.1, df + 2.2, z), (dx + 6.4, df + 3.5, z + 2.0), cmat("#FFF4E8", 0.75, 0.15))
    b.box((dx + 5.13, df + 2.15, z + 0.35), (dx + 6.37, df + 2.22, z + 1.65), cmat("#F7A8B8", 0.8, 0.1))
    b.box((dx + 5.35, df + 2.45, z + 2.0), (dx + 6.15, df + 3.25, z + 2.8), cmat("#F7A8B8", 0.8, 0.1))


@item("铜铃")
def _it_brass_bell(c):
    b = c.boxes()
    b.box((-8.6, -42.3, 18.2), (-7.2, -40.9, 19.3), cmat("#E8C36A", 0.35, 0.45, 0.5))
    b.box((-8.25, -41.95, 19.3), (-7.55, -41.25, 19.9), cmat("#8E6B4B", 0.7, 0.2))


@item("点名册")
def _it_attendance_folder(c):
    b = c.boxes()
    b.box((-17.0, -47.0, 18.2), (-12.2, -44.2, 18.72), cmat("#A7BFD9", 0.82, 0.12))
    b.box((-16.85, -46.85, 18.72), (-12.35, -44.35, 18.82), cmat("#FFFDF6", 0.88, 0.08))
    b.box((-14.0, -45.6, 18.82), (-12.7, -45.0, 19.0), cmat("#E57373", 0.6, 0.25), rot=("Z", 20))


@item("笔筒")
def _it_pen_cup(c):
    b = c.boxes()
    b.box((-5.7, -42.3, 18.2), (-4.3, -40.9, 19.7), cmat("#F9E2A2", 0.8, 0.12))
    for k, (px_, py_, col) in enumerate([(-5.4, -41.9, "#E57373"), (-5.0, -41.5, "#64B5F6"), (-4.6, -41.9, "#7FB78A")]):
        b.box((px_ - 0.15, py_ - 0.15, 19.4), (px_ + 0.15, py_ + 0.15, 21.3 + 0.2 * (k % 2)), cmat(col, 0.7, 0.2))


# ============================================================================
# Build / save / preview
# ============================================================================
class Ctx:
    def __init__(self, name, coll):
        self.name = name
        self.coll = coll
        self.builders = []
        self.objs = []

    def boxes(self, suffix=None):
        nm = self.name if suffix is None else f"{self.name}_{suffix}"
        b = MeshBuilder(nm)
        self.builders.append(b)
        return b

    def plane(self, suffix, facing, center, w, h, mat, repeat=(1.0, 1.0)):
        nm = self.name if suffix is None else f"{self.name}_{suffix}"
        ob = textured_plane(nm, facing, center, w, h, mat, self.coll, repeat)
        self.objs.append(ob)
        return ob

    def finish(self, rot_deg, anchor):
        for bld in self.builders:
            self.objs.append(bld.build(self.coll))
        R = Matrix.Rotation(math.radians(rot_deg), 4, "Z")
        pts = []
        for o in self.objs:
            pts.extend(R @ v.co for v in o.data.vertices)
        xs = [p.x for p in pts]
        ys = [p.y for p in pts]
        zs = [p.z for p in pts]
        cx = (min(xs) + max(xs)) * 0.5
        cy = (min(ys) + max(ys)) * 0.5
        cz = min(zs) if anchor == "floor" else (min(zs) + max(zs)) * 0.5
        M = Matrix.Translation((-cx, -cy, -cz)) @ R
        for o in self.objs:
            o.data.transform(M)
            o.data.update()
            o["item"] = self.name
        return self.objs


def prepare_textures(name, tex_files):
    dst_dir = os.path.join(ITEMS_DIR, name, "textures")
    if tex_files:
        os.makedirs(dst_dir, exist_ok=True)
        for fn in tex_files:
            dst = os.path.join(dst_dir, fn)
            if not os.path.exists(dst):
                shutil.copyfile(os.path.join(LEGACY_TEX_DIR, fn), dst)
        K.TEX_DIR = dst_dir
    else:
        K.TEX_DIR = LEGACY_TEX_DIR


def render_preview(scene, objs, view, out_png):
    xs, ys, zs = [], [], []
    for o in objs:
        for v in o.data.vertices:
            xs.append(v.co.x); ys.append(v.co.y); zs.append(v.co.z)
    bmin = Vector((min(xs), min(ys), min(zs)))
    bmax = Vector((max(xs), max(ys), max(zs)))
    ctr = (bmin + bmax) * 0.5
    size = bmax - bmin
    maxd = max(size.x, size.y, size.z)

    world = bpy.data.worlds.new("Studio_World")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (*K.hex2lin("#F3ECE1"), 1.0)
    bg.inputs["Strength"].default_value = 0.55
    scene.world = world

    studio = bpy.data.collections.new("Studio_Temp")
    scene.collection.children.link(studio)

    if view == "iso":
        # floor-standing items only: a big soft ground square to catch the contact shadow
        # (wall-mounted "flat" items float on the backdrop - a ground plane would cut across them)
        ext = maxd * 8.0 + 1.5
        b = MeshBuilder("Studio_Ground")
        # MeshBuilder takes px units and scales by U -> convert the metre-space ground extents
        b.box(((ctr.x - ext) / U, (ctr.y - ext) / U, (bmin.z - 0.004) / U),
              ((ctr.x + ext) / U, (ctr.y + ext) / U, (bmin.z - 0.0005) / U),
              cmat("#DCD2BF", 0.95, 0.04))
        b.build(studio)

    def add_sun(nm, direction, energy, color, angle_deg):
        ld = bpy.data.lights.new(nm, type="SUN")
        ld.energy = energy
        ld.color = color
        ld.angle = math.radians(angle_deg)
        ob = bpy.data.objects.new(nm, ld)
        studio.objects.link(ob)
        ob.location = ctr
        ob.rotation_euler = Vector(direction).normalized().to_track_quat("-Z", "Y").to_euler()
        return ob

    add_sun("Sun_Key", (0.36, 0.66, -0.62), 2.4, (1.0, 0.95, 0.86), 22.0)
    add_sun("Sun_Fill", (-0.58, 0.44, -0.30), 0.70, (0.88, 0.92, 1.0), 40.0)
    add_sun("Sun_Rim", (-0.10, -0.70, -0.42), 0.80, (1.0, 0.97, 0.92), 30.0)

    dirs = {"iso": Vector((-0.55, -1.0, 0.50)), "flat": Vector((-0.30, -1.0, 0.20)), "under": Vector((-0.45, -1.0, -0.55))}
    d = dirs[view].normalized()
    cam_d = bpy.data.cameras.new("Cam_Item")
    cam_d.type = "ORTHO"
    cam_d.clip_start = 0.01
    cam_d.clip_end = 500.0
    cam = bpy.data.objects.new("Cam_Item", cam_d)
    studio.objects.link(cam)
    dist = maxd * 4.0 + 2.0
    cam.location = ctr + d * dist
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    qi = cam.rotation_euler.to_quaternion().inverted()
    corners = [Vector((x, y, z)) for x in (bmin.x, bmax.x) for y in (bmin.y, bmax.y) for z in (bmin.z, bmax.z)]
    pc = [qi @ (corner - cam.location) for corner in corners]
    exv = max(p.x for p in pc) - min(p.x for p in pc)
    eyv = max(p.y for p in pc) - min(p.y for p in pc)
    cam_d.ortho_scale = max(exv, eyv) * 1.14

    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 720
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.view_settings.view_transform = "Standard"
    try:
        scene.view_settings.look = "None"
    except Exception:
        pass
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    ee = scene.eevee
    for attr, val in (("taa_render_samples", 64), ("shadow_ray_count", 4), ("shadow_step_count", 12),
                      ("fast_gi_ray_count", 4), ("fast_gi_step_count", 16)):
        try:
            setattr(ee, attr, val)
        except Exception:
            pass
    scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)


def build_item(spec, do_render=True):
    name = spec["name"]
    item_dir = os.path.join(ITEMS_DIR, name)
    prev_dir = os.path.join(item_dir, "renders")
    os.makedirs(prev_dir, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    try:
        bpy.context.preferences.filepaths.save_version = 0
    except Exception:
        pass
    K._MATS.clear()
    K._TEXMATS.clear()
    prepare_textures(name, spec["tex"])

    scene = bpy.context.scene
    scene.name = name
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.frame_start = 1
    scene.frame_end = 1
    coll = bpy.data.collections.new(name)
    scene.collection.children.link(coll)

    ctx = Ctx(name, coll)
    spec["fn"](ctx)
    objs = ctx.finish(spec["rot"], spec["anchor"])

    nboxes = sum(len(b.verts) // 8 for b in ctx.builders)
    nplanes = len(objs) - len(ctx.builders)
    xs = [v.co.x for o in objs for v in o.data.vertices]
    ys = [v.co.y for o in objs for v in o.data.vertices]
    zs = [v.co.z for o in objs for v in o.data.vertices]
    dims = f"{(max(xs) - min(xs)) * 100:.1f} x {(max(ys) - min(ys)) * 100:.1f} x {(max(zs) - min(zs)) * 100:.1f} cm"
    scene["item"] = name
    scene["source"] = "拆自 教室/教室.blend（高一（3）班像素图集教室）· scripts/build_items.py"
    scene["boxes"] = nboxes
    try:
        bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    except Exception as e:
        print("[items] orphan purge skipped:", e)

    out_blend = os.path.join(item_dir, name + ".blend")
    bpy.ops.wm.save_as_mainfile(filepath=out_blend)
    print(f"[items] {name}: boxes={nboxes} planes={nplanes} dims={dims} objects={len(objs)} -> {out_blend}")

    if do_render:
        t0 = time.time()
        render_preview(scene, objs, spec["view"], os.path.join(prev_dir, name + ".png"))
        print(f"[items]   preview {name}.png ({time.time() - t0:.1f}s)")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = None
    do_render = True
    i = 0
    while i < len(argv):
        if argv[i] == "--only":
            only = set(argv[i + 1].split(","))
            i += 2
        elif argv[i] == "--no-render":
            do_render = False
            i += 1
        else:
            i += 1
    os.makedirs(ITEMS_DIR, exist_ok=True)
    os.makedirs(SCENES_DIR, exist_ok=True)
    specs = [s for s in ITEMS if only is None or s["name"] in only]
    if only is not None:
        missing = only - {s["name"] for s in ITEMS}
        assert not missing, f"unknown item(s): {missing}"
    print(f"[items] building {len(specs)} / {len(ITEMS)} items (render={do_render})")
    for spec in specs:
        build_item(spec, do_render=do_render)
    print("[items] done:", ", ".join(s["name"] for s in specs))


if __name__ == "__main__":
    main()