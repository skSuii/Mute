# -*- coding: utf-8 -*-
"""v10 物品库 · 50 件独立物品的「体素精修」重设计  → 物品/<物品名>/<物品名>.blend

v9 split the former 高一（3）班 classroom into 50 standalone items (one per kind).  v10 keeps
that contract (folder layout, anchors, textured planes, 720x720 ortho previews) and redesigns
every model with the finer voxel kit in scripts/item_kit.py:

  * 1 px = 0.05625 m, z up, front = -Y (camera side), floor items sit on z = 0
  * finer voxel grid (0.1–0.5 px) → pixel discs / domes / rounded pillows / lathe profiles
  * 3-tone shade ramps per colour (light / base / dark) + material contrast
    (wood, brass, cloth, paper, ceramic, emissive glass)
  * narrative details: heart / daisy / strawberry pixel embroidery, brass hardware (hinges,
    keyhole, zipper, bell clapper), book spines with labels, curtains with pleats & tie-back bows
  * 挂钟 is now a full 3-D voxel clock (faces, ticks, hands, brass cap) — no clock.png needed,
    so 7 textured wall pieces remain (was 8).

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
from classroom_kit import U, MeshBuilder, cmat, emat, tmat, textured_plane  # noqa: E402
import item_kit as IK  # noqa: E402
from item_kit import VoxBuilder, T, RX, RY, RZ  # noqa: E402

ROOT = os.path.dirname(HERE)
ITEMS_DIR = os.path.join(ROOT, "物品")
SCENES_DIR = os.path.join(ROOT, "场景")
# v10: every textured item already keeps its own copy under 物品/<名>/textures/.
# (The legacy 教室/textures folder is gone; prepare_textures() only ever copies if it still exists.)
LEGACY_TEX_DIR = os.path.join(ROOT, "教室", "textures")

# ----------------------------------------------------------------------------
# Geometry constants (px, same classroom frame as v9 so the shell pieces still tile)
# ----------------------------------------------------------------------------
X0, X1 = -87.0, 87.0
YF, YB = -52.0, 140.0
ZT = 62.0
WT = 3.0
WINS = [(-34.0, 10.0), (22.0, 66.0), (78.0, 122.0)]
WIN_Z0, WIN_Z1 = 19.0, 46.0
DOOR_Y0, DOOR_Y1, DOOR_Z1 = -49.0, -34.0, 38.0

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
BRASS = "#E8C36A"
BRASS_HI = "#F6DFA0"
BRASS_DK = "#C49A45"


# ============================================================================
# Small shared helpers (v10)
# ============================================================================
def cm(hexcol, rough=0.82, spec=0.14):
    return cmat(hexcol, rough, spec, 0.0)


def br(hexcol=BRASS, hi=False, dk=False):
    if hi:
        return cmat(BRASS_HI, 0.3, 0.5, 0.55)
    if dk:
        return cmat(BRASS_DK, 0.4, 0.4, 0.5)
    return cmat(hexcol, 0.34, 0.46, 0.55)


def pixel_art(b, rows, pal, x0, z_top, y_front, cell, thick=0.10, depth_sign=1.0):
    """2D pixel pattern on a plane facing -Y.  rows: top → bottom strings; ' ' / '.' = empty.
    pal: {char: material}.  x0 = left edge, z_top = top edge; the slab occupies
    y ∈ [y_front, y_front + depth_sign*thick] (so pass y_front a hair in front of the surface)."""
    ya, yb = y_front, y_front + depth_sign * thick
    y0, y1 = min(ya, yb), max(ya, yb)
    for ri, row in enumerate(rows):
        z1 = z_top - ri * cell
        z0 = z1 - cell
        col = 0
        while col < len(row):
            ch = row[col]
            if ch in " .":
                col += 1
                continue
            c2 = col
            while c2 < len(row) and row[c2] == ch:
                c2 += 1
            b.box((x0 + col * cell, y0, z0), (x0 + c2 * cell, y1, z1), pal[ch])
            col = c2


HEART5 = [".X.X.", "XXXXX", "XXXXX", ".XXX.", "..X.."]
HEART6 = [".XX.XX.", "XXXXXXX", "XXXXXXX", ".XXXXX.", "..XXX..", "...X..."]
HEART4 = [".X.X", "XXXX", "XXXX", ".XX."]
STAR5 = ["..X..", ".XXX.", "XXXXX", ".XXX.", ".X.X."]
DAISY7 = ["..WWW..", ".W.W.W.", "WWWYWWW", ".WYWYW.", "WWWYWWW", ".W.W.W.", "..WWW.."]


def add_polyline(b, pts, mat, half=0.08):
    """Chain of tiny boxes following a 2-D polyline [(x, z), ...] at y = 0 (in current frame)."""
    for (xa, za), (xb, zb) in zip(pts[:-1], pts[1:]):
        if abs(xb - xa) >= abs(zb - za):
            b.box((min(xa, xb) - half, -half, min(za, zb) - half), (max(xa, xb) + half, half, max(za, zb) + half), mat)
        else:
            b.box((min(xa, xb) - half, -half, min(za, zb) - half), (max(xa, xb) + half, half, max(za, zb) + half), mat)


def sway_line(b, y0, y1, x0, x1, zfun, mat, steps, w=0.22, h=0.22):
    """Stepped string: sample zfun(x) at `steps` segments from x0..x1, boxes along X."""
    for k in range(steps):
        xa = x0 + (x1 - x0) * k / steps
        xb = x0 + (x1 - x0) * (k + 1) / steps
        za = zfun((xa + xb) * 0.5)
        b.box((min(xa, xb) - 0.02, y0, za - h * 0.5), (max(xa, xb) + 0.02, y1, za + h * 0.5), mat)


def _ywall_strip(b, wall_y, sgn, x0, x1, z0, z1, d0, d1, mat):
    ya, yb = wall_y + sgn * d0, wall_y + sgn * d1
    b.box((x0, min(ya, yb), z0), (x1, max(ya, yb), z1), mat)


def _xwall_strip(b, wall_x, sgn, y0, y1, z0, z1, d0, d1, mat):
    xa, xb = wall_x + sgn * d0, wall_x + sgn * d1
    b.box((min(xa, xb), y0, z0), (max(xa, xb), y1, z1), mat)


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
# A. room shell pieces (classroom px coordinates kept, so they still tile)
# ----------------------------------------------------------------------------
@item("地板")
def _it_floor(c):
    b = c.boxes()
    rng = random.Random(20261219)
    planks = FLOORS + ["#E5C498", "#CDA271"]
    groove = cm("#BE9769", 0.82, 0.1)
    top = -0.015
    rows = 38
    h = 198.0 / rows
    y_top = YB + 3.0
    laid = []
    for r in range(38):
        y1 = y_top - r * h
        y0 = y1 - h
        x = X0 - 3.0
        first = True
        while x < X1 + 3.0 - 1e-6:
            if first:
                plen = rng.choice([9.0, 13.0, 17.0]) if r % 2 == 0 else rng.choice([22.0, 27.0, 33.0])
            else:
                plen = rng.choice([24.0, 30.0, 38.0, 44.0, 52.0])
            x1 = min(X1 + 3.0, x + plen)
            if X1 + 3.0 - x1 < 8.0:
                x1 = X1 + 3.0
            col = rng.choice(planks)
            b.box((x, y0, -0.8), (x1, y1, top), cmat(col, 0.7, 0.22))
            laid.append((x, x1, y0, y1, col))
            x = x1
            first = False
    # plank seams (slightly proud dark lines) ---------------------------------
    for k in range(1, rows):
        yb = y_top - k * h
        b.box((X0 - 3.0, yb - 0.05, top - 0.035), (X1 + 3.0, yb + 0.05, 0.0), groove)
    for (x0, x1, y0, y1, col) in laid:
        if x1 < X1 + 3.0 - 0.5:
            b.box((x1 - 0.05, y0 + 0.03, top - 0.035), (x1 + 0.05, y1 - 0.03, 0.0), groove)
    # wood-grain flecks + knots ----------------------------------------------
    for (x0, x1, y0, y1, col) in laid:
        L = x1 - x0
        if L < 12.0:
            continue
        for _ in range(rng.choice([1, 2, 2])):
            fl = rng.uniform(3.0, min(11.0, L * 0.45))
            fx = rng.uniform(x0 + 1.5, x1 - 1.5 - fl)
            fy = rng.uniform(y0 + 1.1, y1 - 1.6)
            fc = cmat(K.lighten(col, 0.09) if rng.random() < 0.55 else K.darken(col, 0.07), 0.7, 0.22)
            b.box((fx, fy, top - 0.004), (fx + fl, fy + 0.13, top + 0.012), fc)
            if rng.random() < 0.3:
                kx = fx + fl * 0.45
                b.box((kx, fy + 0.44, top - 0.004), (kx + 0.36, fy + 0.74, top + 0.012),
                      cmat(K.darken(col, 0.14), 0.7, 0.22))


@item("天花板", view="under")
def _it_ceiling(c):
    b = c.boxes()
    b.box((X0 - 3, YF - 3, ZT), (X1 + 3, YB + 3, ZT + 2.0), cm(CEIL, 0.9, 0.08),
          faces={"-z": cm("#F4ECDB", 0.9, 0.06)})
    # stepped cove moulding around the slab (two nested rings)
    def ring(inset, w, z0, z1, mat):
        a0, a1 = X0 - 3 + inset, X1 + 3 - inset
        b0, b1 = YF - 3 + inset, YB + 3 - inset
        b.box((a0, b0, z0), (a1, b0 + w, z1), mat)
        b.box((a0, b1 - w, z0), (a1, b1, z1), mat)
        b.box((a0, b0 + w, z0), (a0 + w, b1 - w, z1), mat)
        b.box((a1 - w, b0 + w, z0), (a1, b1 - w, z1), mat)
    ring(0.0, 2.6, ZT - 1.15, ZT, cm("#F2E6D1", 0.86, 0.1))
    ring(2.6, 1.5, ZT - 2.0, ZT - 1.15, cm("#E5D1AF", 0.86, 0.1))
    # beams with chamfer strips + end corbels
    for by in (-12.0, 28.0, 68.0, 108.0):
        b.box((X0, by - 1.5, ZT - 2.6), (X1, by + 1.5, ZT), cm(BEAM, 0.8, 0.14),
              faces={"-z": cm("#EFD5A8", 0.8, 0.14)})
        b.box((X0, by - 1.5, ZT - 2.6), (X1, by - 1.14, ZT - 2.3), cm("#C9A576", 0.8, 0.12))
        b.box((X0, by + 1.14, ZT - 2.6), (X1, by + 1.5, ZT - 2.3), cm("#C9A576", 0.8, 0.12))
        b.box((X0, by - 0.28, ZT - 2.6), (X1, by + 0.28, ZT - 2.55), cm("#D2AE7C", 0.8, 0.12))
        for (ex0, ex1) in ((X0, X0 + 2.4), (X1 - 2.4, X1)):
            b.box((ex0, by - 1.92, ZT - 2.6), (ex1, by + 1.92, ZT - 0.9), cm("#D7B282", 0.8, 0.14))
            b.box((ex0, by - 1.92, ZT - 2.6), (ex1, by - 1.56, ZT - 2.36), cm("#BE9868", 0.8, 0.12))
    # 10 panel lights: cream housing + warm diffuser + thin cross grille
    trim = cm("#F1E9D8", 0.8, 0.12)
    trim_hi = cm("#FBF5E8", 0.82, 0.1)
    glow = emat("#FFEFC6", 1.25)
    for lx in (-42.0, 42.0):
        for ly in (-32.0, 8.0, 48.0, 88.0, 124.0):
            b.box((lx - 8.4, ly - 3.2, ZT - 1.02), (lx - 7.6, ly + 3.2, ZT - 0.3), trim)
            b.box((lx + 7.6, ly - 3.2, ZT - 1.02), (lx + 8.4, ly + 3.2, ZT - 0.3), trim)
            b.box((lx - 7.6, ly - 3.2, ZT - 1.02), (lx + 7.6, ly - 2.5, ZT - 0.3), trim)
            b.box((lx - 7.6, ly + 2.5, ZT - 1.02), (lx + 7.6, ly + 3.2, ZT - 0.3), trim)
            b.box((lx - 7.7, ly - 2.95, ZT - 0.32), (lx + 7.7, ly - 2.72, ZT - 0.24), trim_hi)
            b.box((lx - 7.7, ly + 2.72, ZT - 0.32), (lx + 7.7, ly + 2.95, ZT - 0.24), trim_hi)
            b.box((lx - 7.6, ly - 2.5, ZT - 1.28), (lx + 7.6, ly + 2.5, ZT - 0.86), glow)
            b.box((lx - 7.6, ly - 0.13, ZT - 1.37), (lx + 7.6, ly + 0.13, ZT - 1.26), trim)
            for sx in (-4.4, 4.4):
                b.box((lx + sx - 0.13, ly - 2.5, ZT - 1.37), (lx + sx + 0.13, ly + 2.5, ZT - 1.26), trim)
            for sx in (-7.6, 7.2):
                b.box((lx + sx, ly - 2.5, ZT - 1.36), (lx + sx + 0.4, ly + 2.5, ZT - 1.2), trim)


def _dress_flat_wall(b, wall_y, sgn):
    """Wainscot beadboard + baseboard + plate rail + crown moulding on the room side of a wall."""
    def S(x0, x1, z0, z1, d0, d1, m):
        _ywall_strip(b, wall_y, sgn, x0, x1, z0, z1, d0, d1, m)
    S(X0 + 0.6, X1 - 0.6, 60.55, ZT, 0.0, 1.0, cm(RAIL, 0.85, 0.1))           # crown
    S(X0 + 0.6, X1 - 0.6, 59.95, 60.55, 0.0, 0.52, cm("#E4D2B2", 0.86, 0.1))
    S(X0, X1, 0.0, 0.32, 0.0, 0.9, cm("#A67C55", 0.8, 0.14))                  # kick shadow
    S(X0, X1, 0.32, 1.8, 0.0, 0.85, cm(BASEBOARD, 0.78, 0.16))                # baseboard
    S(X0, X1, 1.8, 2.06, 0.0, 0.95, cm("#CDA37A", 0.78, 0.16))                # baseboard cap
    S(X0, X1, 2.06, 15.4, 0.0, 0.6, cm(WAINSCOT, 0.82, 0.14))                 # wainscot
    x = X0 + 4.5
    while x < X1 - 2.0:
        S(x - 0.09, x + 0.09, 2.06, 15.4, 0.6, 0.66, cm("#C7A377", 0.84, 0.12))
        x += 9.0
    S(X0, X1, 15.02, 15.4, 0.0, 0.7, cm("#C7A377", 0.84, 0.12))               # rail shadow
    S(X0, X1, 15.4, 16.5, 0.0, 0.95, cm(RAIL, 0.85, 0.12))                    # plate rail
    S(X0, X1, 16.5, 16.72, 0.0, 1.03, cm("#FFF7E8", 0.85, 0.1))               # rail cap


@item("前墙", rot=180.0, view="flat")
def _it_wall_front(c):
    b = c.boxes()
    b.box((X0 - 3, YF - 3, 0), (X1 + 3, YF, ZT), cm(WALL, 0.92, 0.06))
    _dress_flat_wall(b, YF, 1)


@item("后墙", view="flat")
def _it_wall_back(c):
    b = c.boxes()
    b.box((X0 - 3, YB, 0), (X1 + 3, YB + 3, ZT), cm(WALL, 0.92, 0.06))
    _dress_flat_wall(b, YB, -1)


@item("门墙", rot=-90.0, view="flat")
def _it_wall_door(c):
    b = c.boxes()
    wall = cm(WALL, 0.92, 0.06)
    b.box((X0 - 3, YF - 3, 0), (X0, DOOR_Y0, ZT), wall)
    b.box((X0 - 3, DOOR_Y1, 0), (X0, YB + 3, ZT), wall)
    b.box((X0 - 3, DOOR_Y0, DOOR_Z1), (X0, DOOR_Y1, ZT), wall)

    def S(y0, y1, z0, z1, d0, d1, m):
        _xwall_strip(b, X0, 1, y0, y1, z0, z1, d0, d1, m)
    S(YF - 3 + 0.6, YB + 3 - 0.6, 60.55, ZT, 0.0, 1.0, cm(RAIL, 0.85, 0.1))
    S(YF - 3 + 0.6, YB + 3 - 0.6, 59.95, 60.55, 0.0, 0.52, cm("#E4D2B2", 0.86, 0.1))
    for ya, yb in [(YF, DOOR_Y0 - 1.5), (DOOR_Y1 + 1.5, YB)]:
        S(ya, yb, 0.0, 0.32, 0.0, 0.9, cm("#A67C55", 0.8, 0.14))
        S(ya, yb, 0.32, 1.8, 0.0, 0.85, cm(BASEBOARD, 0.78, 0.16))
        S(ya, yb, 1.8, 2.06, 0.0, 0.95, cm("#CDA37A", 0.78, 0.16))
        S(ya, yb, 2.06, 15.4, 0.0, 0.6, cm(WAINSCOT, 0.82, 0.14))
        y = ya + 4.0
        while y < yb - 2.5:
            S(y - 0.09, y + 0.09, 2.06, 15.4, 0.6, 0.66, cm("#C7A377", 0.84, 0.12))
            y += 9.0
        S(ya, yb, 15.02, 15.4, 0.0, 0.7, cm("#C7A377", 0.84, 0.12))
        S(ya, yb, 15.4, 16.5, 0.0, 0.95, cm(RAIL, 0.85, 0.12))
        S(ya, yb, 16.5, 16.72, 0.0, 1.03, cm("#FFF7E8", 0.85, 0.1))
    # white door casing: jambs + head + cap, stepped bead profile, plinth blocks
    cw = cm(FRAME_W, 0.82, 0.12)
    cw_sh = cm("#E7DDCB", 0.84, 0.1)
    cw_hi = cm("#FFFAF2", 0.8, 0.12)
    for (ya, yb) in [(DOOR_Y0 - 1.5, DOOR_Y0), (DOOR_Y1, DOOR_Y1 + 1.5)]:
        S(ya, yb, 0.0, DOOR_Z1 + 1.35, 0.0, 1.05, cw)
        S(ya + 0.12, yb - 0.12, 1.9, DOOR_Z1 + 1.0, 1.05, 1.16, cw_hi)
        S(ya - 0.12, yb + 0.12, 0.0, 1.55, 0.0, 1.22, cw_sh)
        S(ya - 0.12, yb + 0.12, 1.55, 1.72, 0.0, 1.16, cw_hi)
    S(DOOR_Y0 - 1.5, DOOR_Y1 + 1.5, DOOR_Z1, DOOR_Z1 + 1.35, 0.0, 1.1, cw)
    S(DOOR_Y0 - 1.25, DOOR_Y1 + 1.25, DOOR_Z1 + 0.1, DOOR_Z1 + 1.1, 1.1, 1.21, cw_hi)
    S(DOOR_Y0 - 1.85, DOOR_Y1 + 1.85, DOOR_Z1 + 1.35, DOOR_Z1 + 1.9, 0.0, 1.32, cw_hi)
    S(DOOR_Y0 - 1.6, DOOR_Y1 + 1.6, DOOR_Z1 + 0.72, DOOR_Z1 + 1.35, 0.0, 1.18, cw_sh)


@item("窗墙", rot=90.0, view="flat")
def _it_wall_window(c):
    b = c.boxes()
    wall = cm(WALL, 0.92, 0.06)
    b.box((X1, YF - 3, 0), (X1 + WT, YB + 3, WIN_Z0), wall)
    b.box((X1, YF - 3, WIN_Z1), (X1 + WT, YB + 3, ZT), wall)
    pillars = [(YF - 3, WINS[0][0])] + [(WINS[i][1], WINS[i + 1][0]) for i in range(len(WINS) - 1)] + [(WINS[-1][1], YB + 3)]
    for ya, yb in pillars:
        b.box((X1, ya, WIN_Z0), (X1 + WT, yb, WIN_Z1), wall)

    def S(y0, y1, z0, z1, d0, d1, m):
        _xwall_strip(b, X1, -1, y0, y1, z0, z1, d0, d1, m)
    S(YF - 3 + 0.6, YB + 3 - 0.6, 60.55, ZT, 0.0, 1.0, cm(RAIL, 0.85, 0.1))
    S(YF - 3 + 0.6, YB + 3 - 0.6, 59.95, 60.55, 0.0, 0.52, cm("#E4D2B2", 0.86, 0.1))
    S(YF, YB, 0.0, 0.32, 0.0, 0.9, cm("#A67C55", 0.8, 0.14))
    S(YF, YB, 0.32, 1.8, 0.0, 0.85, cm(BASEBOARD, 0.78, 0.16))
    S(YF, YB, 1.8, 2.06, 0.0, 0.95, cm("#CDA37A", 0.78, 0.16))
    S(YF, YB, 2.06, 15.4, 0.0, 0.6, cm(WAINSCOT, 0.82, 0.14))
    y = YF + 4.5
    while y < YB - 2.0:
        S(y - 0.09, y + 0.09, 2.06, 15.4, 0.6, 0.66, cm("#C7A377", 0.84, 0.12))
        y += 9.0
    S(YF, YB, 15.02, 15.4, 0.0, 0.7, cm("#C7A377", 0.84, 0.12))
    S(YF, YB, 15.4, 16.5, 0.0, 0.95, cm(RAIL, 0.85, 0.12))
    S(YF, YB, 16.5, 16.72, 0.0, 1.03, cm("#FFF7E8", 0.85, 0.1))
    # white casings around each of the 3 windows
    cw = cm(FRAME_W, 0.82, 0.12)
    cw_sh = cm("#E7DDCB", 0.84, 0.1)
    cw_hi = cm("#FFFAF2", 0.8, 0.12)
    for (ya, yb) in WINS:
        for (c0, c1) in [(ya - 1.15, ya), (yb, yb + 1.15)]:
            S(c0, c1, WIN_Z0 - 1.0, WIN_Z1 + 1.15, 0.0, 1.0, cw)
            S(c0 + 0.14, c1 - 0.14, WIN_Z0 - 0.9, WIN_Z1 + 1.0, 1.0, 1.11, cw_hi)
        S(ya - 1.45, yb + 1.45, WIN_Z1, WIN_Z1 + 1.15, 0.0, 1.04, cw)
        S(ya - 1.2, yb + 1.2, WIN_Z1 + 0.1, WIN_Z1 + 0.92, 1.04, 1.15, cw_hi)
        S(ya - 1.8, yb + 1.8, WIN_Z1 + 1.15, WIN_Z1 + 1.62, 0.0, 1.3, cw_hi)
        S(ya - 1.55, yb + 1.55, WIN_Z1 + 0.62, WIN_Z1 + 1.15, 0.0, 1.16, cw_sh)
        S(ya - 1.45, yb + 1.45, WIN_Z0 - 1.72, WIN_Z0 - 1.0, 0.0, 1.08, cw)
        S(ya - 1.7, yb + 1.7, WIN_Z0 - 1.0, WIN_Z0 - 0.74, 0.0, 1.24, cw_sh)


@item("窗", anchor="center", view="flat")
def _it_window(c):
    """Standalone 44 px classroom window built facing -Y: white cross frame, wood casing + sill,
    scalloped pleated curtains on a wooden rod with brass rings and rose tie-back bows."""
    b = c.boxes()
    fr = cm(FRAME_W, 0.82, 0.12)
    fr_sh = cm("#E5DBC8", 0.84, 0.1)
    fr_hi = cm("#FFFCF4", 0.8, 0.12)
    wood_l = cm(WOOD_L, 0.72, 0.2)
    wood_hi = cm("#F0D5AC", 0.7, 0.2)
    wood_m = cm(WOOD_M, 0.68, 0.22)
    wood_d = cm(WOOD_D, 0.75, 0.18)
    cur = cm(CURTAIN, 0.9, 0.06)
    cur_hi = cm(K.lighten(CURTAIN, 0.4), 0.9, 0.06)
    cur_sh = cm(K.darken(CURTAIN, 0.12), 0.9, 0.06)
    tie = cm(CURTAIN_TIE, 0.88, 0.08)
    tie_hi = cm(K.lighten(CURTAIN_TIE, 0.25), 0.88, 0.08)
    brass = br()
    brass_hi = br(hi=True)
    # ---- white window frame (x -22..22, z 0..27) -----------------------------
    b.box((-22.0, -0.05, 0.0), (-20.9, 1.35, 27.0), fr)
    b.box((20.9, -0.05, 0.0), (22.0, 1.35, 27.0), fr)
    b.box((-22.0, -0.05, 25.95), (22.0, 1.35, 27.0), fr)
    b.box((-22.0, -0.05, 0.0), (22.0, 1.35, 1.05), fr)
    for sx in (-1, 1):
        b.box((sx * 21.35 - 0.15, -0.13, 1.05), (sx * 21.35 + 0.15, 1.35, 25.95), fr_hi)
        b.box((sx * 20.9 - 0.12, -0.09, 1.05), (sx * 20.9 + 0.02, 1.25, 25.95), fr_sh)
    b.box((-20.9, -0.13, 26.4), (20.9, 1.35, 26.7), fr_hi)
    b.box((-20.9, -0.09, 25.95), (20.9, 1.25, 26.07), fr_sh)
    b.box((-20.9, -0.13, 0.45), (20.9, 1.35, 0.72), fr_hi)
    # mullions (shadowed on both sides for depth)
    b.box((-0.5, -0.15, 1.05), (0.5, 1.05, 25.95), fr_hi)
    b.box((-0.68, -0.08, 1.05), (-0.5, 1.05, 25.95), fr_sh)
    b.box((0.5, -0.08, 1.05), (0.68, 1.05, 25.95), fr_sh)
    b.box((-20.9, -0.13, 12.6), (20.9, 1.05, 13.5), fr_hi)
    b.box((-20.9, 0.1, 12.38), (20.9, 1.05, 12.6), fr_sh)
    # ---- wood architrave casing ---------------------------------------------
    b.box((-24.1, -0.45, -1.15), (-22.0, 1.35, 27.0), wood_l)
    b.box((22.0, -0.45, -1.15), (24.1, 1.35, 27.0), wood_l)
    b.box((-24.45, -0.45, 27.0), (24.45, 1.35, 28.5), wood_l)
    b.box((-24.85, -0.62, 28.5), (24.85, 1.35, 29.0), wood_m)
    b.box((-24.85, -0.7, 28.5), (24.85, -0.55, 28.62), wood_hi)
    for sx in (-1, 1):
        b.box((sx * 22.22 - 0.16, -0.56, -1.0), (sx * 22.22 + 0.16, 1.35, 26.8), wood_hi)
        b.box((sx * 24.12 - 0.03, -0.5, -1.15), (sx * 24.12 + 0.03, 1.35, 27.0), wood_d)
    b.box((-22.1, -0.56, 26.7), (22.1, 1.35, 26.9), wood_hi)
    # ---- sill + apron + corbels ---------------------------------------------
    b.box((-24.3, -1.85, -0.62), (24.3, 1.35, 0.02), wood_l, faces={"+z": wood_hi})
    b.box((-24.42, -1.95, -0.76), (24.42, -1.6, -0.5), wood_m)
    b.box((-24.2, -1.78, -0.9), (24.2, -1.5, -0.76), wood_d)
    b.box((-23.4, -0.95, -1.65), (23.4, 1.35, -0.76), wood_m)
    for sx in (-1, 1):
        b.box((sx * 21.75 - 0.4, -0.8, -1.65), (sx * 21.75 + 0.4, 1.3, -0.76), wood_m)
        b.box((sx * 21.75 - 0.22, -0.68, -2.05), (sx * 21.75 + 0.22, 1.3, -1.65), wood_d)
    # ---- rod, brass rings, finials ------------------------------------------
    b.box((-22.5, -2.24, 28.3), (22.5, -1.96, 29.06), wood_m)
    b.box((-22.5, -2.38, 28.52), (22.5, -1.82, 28.84), wood_m)
    b.box((-22.4, -2.2, 29.06), (22.4, -2.0, 29.1), wood_hi)
    for rx_ in (-12.0, 0.0, 12.0):
        b.box((rx_ - 0.13, -2.44, 28.46), (rx_ + 0.13, -1.76, 28.9), brass)
        b.box((rx_ - 0.13, -2.44, 28.82), (rx_ + 0.13, -1.76, 28.9), brass_hi)
    for sx in (-1, 1):
        b.box((sx * 22.5 - 0.12, -2.34, 28.42), (sx * 22.5 + 0.12, -1.86, 28.94), brass)
        b.vell(sx * 23.2, -2.1, 28.68, 0.58, 0.58, 0.58, wood_m, v=0.16)
    # ---- curtains ------------------------------------------------------------
    top_z, waist_z, bot_z = 27.7, 12.6, -0.9

    def half_w(z):
        if z >= waist_z:
            t = (z - waist_z) / (top_z - waist_z)
            return 2.3 + t * (3.9 - 2.3)
        t = (waist_z - z) / (waist_z - bot_z)
        return 2.3 + t * (4.8 - 2.3)

    for s in (-1, 1):
        xc = s * 16.8
        z = bot_z
        while z < top_z - 1e-6:
            z1 = min(top_z, z + 0.86)
            if z1 <= z + 1e-5:
                break
            hw = half_w((z + z1) * 0.5)
            n = max(3, int(round(2 * hw / 0.62)))
            sw = 2 * hw / n
            for i in range(n):
                x0 = xc - hw + i * sw
                x1 = x0 + sw
                colmat = (cur_hi, cur, cur, cur_sh)[i % 4]
                yf = -2.8 if i % 2 == 0 else -2.7
                b.box((x0, yf, z), (x1, -1.08, z1), colmat)
            z = z1
        # scalloped hem
        hw = half_w(bot_z)
        n = max(3, int(round(2 * hw / 0.62)))
        sw = 2 * hw / n
        for i in range(n):
            if i % 2 == 0:
                x0 = xc - hw + i * sw
                b.box((x0 + 0.06, -2.78, bot_z - 0.24), (x0 + sw - 0.06, -1.1, bot_z + 0.02),
                      cur_sh if (i // 2) % 2 else cur)
        # ruffled header band + rings
        b.box((xc - 4.15, -2.86, 27.35), (xc + 4.15, -1.05, 28.05), cur_hi)
        b.box((xc - 4.0, -2.9, 27.15), (xc + 4.0, -1.1, 27.35), cur_sh)
        for k in range(-3, 4, 2):
            px_ = xc + k * 1.12
            b.box((px_ - 0.15, -2.5, 28.28), (px_ + 0.15, -1.7, 29.1), brass)
            b.box((px_ - 0.2, -2.4, 27.98), (px_ + 0.2, -1.92, 28.42), cur)
        # tie-back band + bow + ribbon tails
        b.box((xc - 2.62, -2.94, 11.6), (xc + 2.62, -0.98, 12.86), tie)
        b.box((xc - 2.62, -2.98, 12.66), (xc + 2.62, -1.0, 12.86), tie_hi)
        bx = xc + s * 2.72
        b.vell(bx, -2.02, 12.58, 0.52, 0.34, 0.34, tie_hi, v=0.14)
        b.vell(bx, -2.02, 11.9, 0.52, 0.34, 0.34, tie, v=0.14)
        b.vell(bx, -2.16, 12.24, 0.24, 0.2, 0.28, tie_hi, v=0.12)
        b.box((bx - 0.3, -2.14, 9.95), (bx - 0.04, -1.98, 12.0), tie)
        b.box((bx + 0.04, -2.14, 10.35), (bx + 0.3, -1.98, 12.0), tie_hi)
    b = None  # noqa


@item("门", view="flat")
def _it_door(c):
    """Oak classroom door facing -Y: white stepped architrave, 3 moulded panels (top one glazed
    with warm frosted glass + sheen streaks), brass kick plate, lever handle, keyhole, hinges."""
    b = c.boxes()
    fr = cm(FRAME_W, 0.82, 0.12)
    fr_sh = cm("#E3D8C5", 0.84, 0.1)
    fr_hi = cm("#FFFAF2", 0.8, 0.12)
    oak = cm("#C99B6D", 0.76, 0.18)
    oak_l = cm("#DCB484", 0.76, 0.18)
    oak_d = cm("#B0844F", 0.78, 0.16)
    oak_dd = cm("#9A7042", 0.8, 0.14)
    brass = br()
    brass_hi = br(hi=True)
    brass_dk = br(dk=True)
    # ---- architrave ----------------------------------------------------------
    b.box((-8.3, -0.95, 0.0), (-7.05, 1.25, 38.9), fr)
    b.box((7.05, -0.95, 0.0), (8.3, 1.25, 38.9), fr)
    b.box((-8.3, -0.95, 37.45), (8.3, 1.25, 38.9), fr)
    b.box((-7.05, -0.55, 0.0), (-6.8, 1.25, 37.45), fr_sh)
    b.box((6.8, -0.55, 0.0), (7.05, 1.25, 37.45), fr_sh)
    b.box((-7.05, -0.55, 37.2), (7.05, 1.25, 37.45), fr_sh)
    b.box((-7.95, -1.03, 1.9), (-7.7, -0.93, 37.45), fr_hi)
    b.box((7.7, -1.03, 1.9), (7.95, -0.93, 37.45), fr_hi)
    b.box((-7.95, -1.03, 38.12), (7.95, -0.93, 38.37), fr_hi)
    b.box((-8.45, -1.05, 38.72), (8.45, 1.25, 38.9), fr_sh)
    b.box((-8.65, -1.15, 38.9), (8.65, 1.3, 39.4), fr_hi)
    for sx in (-1, 1):
        b.box((sx * 7.78 - 0.62, -1.1, 0.0), (sx * 7.78 + 0.62, 1.28, 1.7), fr)
        b.box((sx * 7.78 - 0.62, -1.16, 1.7), (sx * 7.78 + 0.62, 1.28, 1.86), fr_sh)
    # threshold
    b.box((-7.05, -0.9, 0.0), (7.05, 1.25, 0.45), oak_d)
    # ---- leaf ----------------------------------------------------------------
    b.box((-6.75, -0.72, 0.45), (6.75, 0.35, 37.2), oak)
    b.box((-6.75, -0.745, 0.45), (-6.5, 0.35, 37.2), oak_d)
    b.box((6.5, -0.745, 0.45), (6.75, 0.35, 37.2), oak_d)
    rng = random.Random(77)
    for _ in range(16):
        gx = rng.uniform(-6.2, 6.1)
        gz = rng.uniform(2.4, 36.6)
        gl = rng.uniform(2.5, 8.0)
        b.box((gx, -0.735, gz), (gx + 0.16, -0.72, min(37.1, gz + gl)),
              oak_l if rng.random() < 0.5 else oak_d)
    # ---- panel 1: glazed (x -5.3..5.3, z 23.6..34.6) --------------------------
    z0, z1 = 23.6, 34.6
    for (bx0, bx1, bz0, bz1) in [(-5.3, 5.3, z1 - 0.75, z1), (-5.3, 5.3, z0, z0 + 0.75),
                                 (-5.3, -4.55, z0 + 0.75, z1 - 0.75), (4.55, 5.3, z0 + 0.75, z1 - 0.75)]:
        b.box((bx0, -0.97, bz0), (bx1, -0.70, bz1), oak_l)
        b.box((bx0 + 0.12, -1.02, bz0 + 0.12), (bx1 - 0.12, -0.97, bz1 - 0.12), oak_l)
    b.box((-4.55, -0.8, z0 + 0.75), (4.55, -0.68, z1 - 0.75), emat("#FFF0D2", 0.8))
    for (bx0, bx1, bz0, bz1) in [(-4.55, -4.3, z0 + 0.75, z1 - 0.75), (4.3, 4.55, z0 + 0.75, z1 - 0.75),
                                 (-4.55, 4.55, z1 - 1.0, z1 - 0.75), (-4.55, 4.55, z0 + 0.75, z0 + 1.0)]:
        b.box((bx0, -0.9, bz0), (bx1, -0.72, bz1), oak_d)
    b.box((-0.22, -0.93, z0 + 1.0), (0.22, -0.72, z1 - 1.0), oak_l)
    b.box((-4.3, -0.93, 28.9), (4.3, -0.72, 29.34), oak_l)
    with b.frame(T(-0.2, -0.845, 29.1) @ RY(26)):
        b.box((-2.3, 0.0, -0.08), (2.3, 0.04, 0.08), cm("#FFF8E6", 0.3, 0.4))
    with b.frame(T(1.3, -0.845, 26.6) @ RY(26)):
        b.box((-0.8, 0.0, -0.06), (0.8, 0.04, 0.06), cm("#FFF8E6", 0.3, 0.4))
    # ---- panels 2 & 3: moulded wood ------------------------------------------
    for (z0, z1) in [(12.6, 21.4), (3.6, 10.6)]:
        for (bx0, bx1, bz0, bz1) in [(-5.3, 5.3, z1 - 0.7, z1), (-5.3, 5.3, z0, z0 + 0.7),
                                     (-5.3, -4.6, z0 + 0.7, z1 - 0.7), (4.6, 5.3, z0 + 0.7, z1 - 0.7)]:
            b.box((bx0, -0.96, bz0), (bx1, -0.70, bz1), oak_l)
            b.box((bx0 + 0.1, -1.01, bz0 + 0.1), (bx1 - 0.1, -0.96, bz1 - 0.1), oak_l)
        b.box((-4.6, -0.80, z0 + 0.7), (4.6, -0.68, z1 - 0.7), oak_d)
        b.box((-4.3, -0.85, z0 + 1.0), (4.3, -0.70, z1 - 1.0), oak_l)
        b.box((-3.2, -0.88, z0 + 2.0), (3.2, -0.70, z1 - 2.0), oak_dd if False else oak)
        b.box((-3.2, -0.92, z0 + 2.0), (-2.92, -0.86, z1 - 2.0), oak_d)
        b.box((2.92, -0.92, z0 + 2.0), (3.2, -0.86, z1 - 2.0), oak_d)
        b.box((-3.2, -0.92, z1 - 2.28), (3.2, -0.86, z1 - 2.0), oak_d)
        b.box((-3.2, -0.92, z0 + 2.0), (3.2, -0.86, z0 + 2.28), oak_d)
    # ---- brass kick plate -----------------------------------------------------
    b.box((-5.9, -0.79, 0.85), (5.9, -0.70, 2.15), brass)
    b.box((-5.9, -0.81, 1.98), (5.9, -0.70, 2.15), brass_hi)
    b.box((-5.9, -0.81, 0.85), (5.9, -0.70, 0.97), brass_dk)
    for sx in (-1, 1):
        b.box((sx * 5.35 - 0.1, -0.82, 1.4), (sx * 5.35 + 0.1, -0.78, 1.6), brass_dk)
    # ---- lever handle + keyhole + hinges --------------------------------------
    with b.frame(T(5.85, -0.72, 16.9) @ RX(90)):
        b.vdisc(0, 0, 0.0, 0.16, 0.55, mat=brass, v=0.12)
        b.vdisc(0, 0, 0.16, 0.22, 0.3, mat=brass_hi, v=0.1)
    b.box((5.66, -1.1, 16.68), (6.0, -0.72, 17.12), brass)
    b.box((5.1, -1.14, 16.76), (5.9, -0.9, 17.04), brass)
    b.box((5.1, -1.16, 17.04), (5.9, -0.9, 17.1), brass_hi)
    b.vell(5.12, -1.02, 16.9, 0.22, 0.2, 0.2, brass_hi, v=0.1)
    with b.frame(T(5.85, -0.72, 15.65) @ RX(90)):
        b.vdisc(0, 0, 0.0, 0.1, 0.34, mat=brass, v=0.1)
    b.box((5.8, -0.86, 15.62), (5.9, -0.8, 15.78), cm("#4A3A30", 0.8, 0.1))
    b.box((5.78, -0.86, 15.5), (5.92, -0.8, 15.62), cm("#4A3A30", 0.8, 0.1))
    for hz in (6.7, 18.7, 30.7):
        b.box((-7.02, -0.8, hz - 0.7), (-6.72, -0.58, hz + 0.7), brass)
        b.box((-7.04, -0.82, hz + 0.45), (-6.7, -0.58, hz + 0.7), brass_hi)
        b.box((-7.04, -0.82, hz - 0.7), (-6.7, -0.58, hz - 0.45), brass_dk)


@item("窗外景板", anchor="center", tex=("window_view.png",), view="flat")
def _it_window_view(c):
    """Campus vista board behind the windows: emissive texture plane on a framed backing board."""
    c.plane(None, "-Y", (0.0, -0.06, 0.0), 232.0, 112.0, tmat("window_view", "window_view.png", emit=1.3, rough=0.9))
    b = c.boxes()
    b.box((-117.0, 0.0, -57.0), (117.0, 0.5, 57.0), cm("#F3ECD9", 0.88, 0.08))
    w = cm(WOOD_L, 0.74, 0.18)
    wd = cm(WOOD_D, 0.78, 0.16)
    b.box((-117.6, -0.16, 56.0), (117.6, 0.5, 57.6), w)
    b.box((-117.6, -0.16, -57.6), (117.6, 0.5, -56.0), w)
    b.box((-117.6, -0.16, -56.0), (-116.0, 0.5, 56.0), w)
    b.box((116.0, -0.16, -56.0), (117.6, 0.5, 56.0), w)
    b.box((-117.6, -0.2, 57.0), (117.6, -0.1, 57.6), wd)
    b.box((-117.6, -0.2, -57.6), (117.6, -0.1, -57.0), wd)
    for sx in (-114.0, 114.0):
        for sz in (-54.0, 54.0):
            with b.frame(T(sx, -0.16, sz) @ RX(90)):
                b.vdisc(0, 0, 0.0, 0.06, 0.5, mat=br(), v=0.12)


# ----------------------------------------------------------------------------
# B. furniture & textiles  (built in local px: x right, y depth (+y = back), z up, front = -Y)
# ----------------------------------------------------------------------------
def fslab(b, x, y0, z, w, h, r, t, mat, v=0.3):
    """Rounded-rect slab in the XZ plane (front-facing), spanning y0 - t .. y0."""
    with b.frame(T(x, y0, z) @ RX(90)):
        b.vrrect(0, 0, 0.0, t, w, h, r, mat, v)


def _flat_book(b, cx, cy, z0, w, d, h, col, rot=0.0, pages=True):
    """A closed book lying flat (cover on top & bottom, cream page block, darker spine)."""
    base = cm(col, 0.86, 0.1)
    dark = cm(K.darken(col, 0.2), 0.86, 0.1)
    light = cm(K.lighten(col, 0.3), 0.86, 0.08)
    with b.frame(T(cx, cy, z0) @ RZ(rot)):
        b.vrrect(0, 0, 0.0, 0.13, w, d, 0.24, dark, v=0.3)
        if pages:
            b.vrrect(0.1, 0.0, 0.13, h - 0.13, w - 0.26, d - 0.16, 0.12, cm("#FFF8EA", 0.9, 0.06), v=0.3)
            b.box((-w / 2 + 0.16, -d / 2 + 0.06, h * 0.42), (w / 2 - 0.2, -d / 2 + 0.08, h * 0.46),
                  cm("#E4D7BE", 0.9, 0.06))
        b.vrrect(0, 0, h - 0.13, h, w, d, 0.24, base, v=0.3)
        b.box((-w / 2, -d / 2 + 0.02, 0.0), (-w / 2 + 0.16, d / 2 - 0.02, h), dark)     # spine
        b.box((-w / 2 - 0.02, -d / 2 + 0.05, h - 0.14), (w / 2 + 0.02, d / 2 - 0.05, h + 0.02), base)


def _book_spine(b, x0, x1, y_front, depth, z0, h, col, rng):
    """Standing book, spine facing -Y."""
    b.box((x0, y_front, z0), (x1, y_front + depth, z0 + h), cm(col, 0.86, 0.1))
    dark = cm(K.darken(col, 0.18), 0.86, 0.1)
    light = cm(K.lighten(col, 0.4), 0.88, 0.08)
    w = x1 - x0
    b.box((x0 - 0.02, y_front - 0.03, z0 + h - 0.36), (x1 + 0.02, y_front + 0.1, z0 + h - 0.2),
          light if rng.random() < 0.5 else dark)
    b.box((x0 - 0.02, y_front - 0.03, z0 + 0.26), (x1 + 0.02, y_front + 0.1, z0 + 0.42), dark)
    if w > 0.95 and rng.random() < 0.7:
        lw = min(w - 0.3, 1.0)
        lx = x0 + (w - lw) * 0.5
        lz = z0 + h * rng.uniform(0.44, 0.6)
        b.box((lx, y_front - 0.045, lz), (lx + lw, y_front + 0.1, lz + 1.15), cm("#FFF6E4", 0.88, 0.08))
        b.box((lx + 0.12, y_front - 0.062, lz + 0.7), (lx + lw - 0.12, y_front - 0.04, lz + 0.9), dark)
    elif w > 0.85:
        gz = z0 + h * 0.5
        b.box((x0 + 0.16, y_front - 0.04, gz), (x1 - 0.16, y_front + 0.1, gz + 0.14), cmat(BRASS, 0.4, 0.4, 0.3))


def _fill_books(b, rng, x0, x1, zf, zmax, y_front=-5.3, depth=3.1):
    x = x0
    pal = BOOKS + ["#E9D8C0", "#C7D8B8", "#F2B7C6", "#9FC7D8"]
    while x < x1 - 0.9:
        w = rng.choice([0.9, 1.05, 1.2, 1.35, 1.5, 1.7])
        if x + w > x1:
            w = x1 - x
        if w < 0.8:
            break
        hmax = zmax - zf
        h = min(hmax, rng.uniform(max(3.4, hmax * 0.6), hmax))
        _book_spine(b, x + 0.04, x + w - 0.04, y_front, depth, zf, h, rng.choice(pal), rng)
        x += w
    return x


def _book_lean(b, x_right, y_front, depth, zf, w, h, ang, col, rng):
    """Leaning book pivoting on its bottom-right corner at x_right (leans right by ang deg)."""
    dark = cm(K.darken(col, 0.18), 0.86, 0.1)
    with b.frame(T(x_right, y_front, zf) @ RY(ang)):
        b.box((-w, 0.0, 0.0), (0.0, depth, h), cm(col, 0.86, 0.1))
        b.box((-w, -0.03, 0.26), (0.0, 0.1, 0.42), dark)
        b.box((-w, -0.03, h - 0.36), (0.0, 0.1, h - 0.2), dark)


@item("双人课桌")
def _it_desk(c):
    b = c.boxes()
    top_hi = cm("#F3D9AE", 0.7, 0.2)
    top = cm("#EBCB9B", 0.72, 0.2)
    seam = cm("#C9A576", 0.72, 0.2)
    cub = cm(WOOD_D, 0.78, 0.16)
    cub_l = cm("#DDBB8C", 0.78, 0.16)
    cub_in = cm("#B98D60", 0.82, 0.12)
    cub_dk = cm("#9E744B", 0.84, 0.1)
    mt = cmat(METAL, 0.55, 0.3, 0.15)
    mt_hi = cmat("#E4DFD4", 0.5, 0.32, 0.15)
    mt_d = cmat(METAL_D, 0.6, 0.25, 0.15)
    foot = cm("#8E8578", 0.7, 0.2)
    foot_d = cm("#7C7568", 0.72, 0.18)
    brass = br()
    brass_hi = br(hi=True)
    # ---- desktop: rounded edge slab + lighter laminate sheet + seam + pencil grooves
    b.vrrect(0, 0, 12.58, 13.28, 33.1, 12.1, 0.7, top, v=0.35)
    b.vrrect(0, 0, 13.28, 13.42, 33.0, 12.0, 0.65, top_hi, v=0.35)
    b.box((-0.06, -5.9, 13.40), (0.06, 5.9, 13.45), seam)
    for sx in (-1, 1):
        b.box((sx * 8.25 - 2.0, -4.7, 13.415), (sx * 8.25 + 2.0, -4.44, 13.45), seam)
        b.box((sx * 8.25 - 2.0, -4.98, 13.415), (sx * 8.25 - 1.74, -4.44, 13.45), seam)
    # ---- aprons
    for sy in (-1, 1):
        b.box((-16.0, sy * 5.55 - 0.3, 11.85), (16.0, sy * 5.55 + 0.3, 12.6), cm(WOOD_M, 0.78, 0.16))
    # ---- front modesty panel with vent slots
    b.box((-15.9, -5.7, 10.3), (15.9, -5.3, 12.62), cub)
    b.box((-15.95, -5.74, 10.42), (15.95, -5.68, 10.72), cub_l)
    for sx in (-1, 1):
        for (a, b_) in [(3.3, 6.9), (8.1, 11.7)]:
            x0, x1 = sorted((sx * a, sx * b_))
            b.box((x0, -5.72, 11.3), (x1, -5.68, 11.62), cub_dk)
    # ---- cubbies (open toward +Y / the students' side) + contents
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 0.7, sx * 15.3))
        b.box((x0, -5.0, 10.28), (x1, 5.0, 12.58), cub_in)
        b.box((x0, 4.95, 10.28), (x1, 5.5, 10.75), cub_l)
        b.box((x0, 4.95, 12.1), (x1, 5.5, 12.6), cub_l)
        b.box((x0 - 0.0, 4.95, 10.75), (x0 + 0.4, 5.5, 12.1), cub_l)
        b.box((x1 - 0.4, 4.95, 10.75), (x1, 5.5, 12.1), cub_l)
    b.box((3.0, 3.5, 10.28), (4.2, 5.05, 12.1), cm(BOOKS[2], 0.86, 0.1))       # a book in the right cubby
    b.box((3.0, 3.47, 11.7), (4.2, 3.5, 11.9), cm("#FFF6E4", 0.88, 0.08))
    b.box((-12.6, 3.3, 10.28), (-9.0, 5.0, 10.86), cm(BOOKS[1], 0.86, 0.1))   # notebook stack left
    b.box((-12.4, 3.45, 10.86), (-9.2, 4.9, 11.12), cm(BOOKS[4], 0.86, 0.1))
    b.box((-0.7, -5.2, 10.28), (0.7, 5.3, 12.6), cub_l)                        # centre divider
    b.box((-15.9, 5.3, 10.3), (15.9, 5.7, 12.62), cub)                         # back panel
    # ---- steel legs: tube + highlight + height holes + rubber foot cap
    for lx in (-15.3, -1.0, 1.0, 15.3):
        for ly in (-5.0, 5.0):
            b.box((lx - 0.4, ly - 0.4, 1.05), (lx + 0.4, ly + 0.4, 12.6), mt)
            b.box((lx - 0.4, ly - 0.44, 1.05), (lx + 0.4, ly - 0.4, 12.6), mt_hi)
            b.box((lx + 0.4, ly - 0.4, 1.05), (lx + 0.44, ly + 0.4, 12.6), mt_d)
            b.box((lx - 0.47, ly - 0.47, 0.34), (lx + 0.47, ly + 0.47, 1.05), foot)
            b.box((lx - 0.38, ly - 0.38, 0.0), (lx + 0.38, ly + 0.38, 0.34), foot_d)
            for hz in (2.3, 2.85, 3.4):
                b.box((lx - 0.09, ly - 0.445, hz - 0.09), (lx + 0.09, ly - 0.4, hz + 0.09), foot_d)
    # ---- stretchers
    for sy, hi_face in ((-1, True), (1, False)):
        y0, y1 = sorted((sy * 4.64, sy * 5.36))
        b.box((-14.9, y0, 2.9), (14.9, y1, 3.62), mt)
        b.box((-14.9, y0, 3.5) if False else (-14.9, y0, 3.5), (14.9, y1, 3.62), mt_hi)
    for sx in (-1, 1):
        for (lx, half) in ((15.3, 0.32), (1.0, 0.26)):
            x0, x1 = sorted((sx * lx - half, sx * lx + half))
            b.box((x0, -4.6, 2.9), (x1, 4.6, 3.62), mt)
            b.box((x0, -4.6, 3.5), (x1, 4.6, 3.62), mt_hi)
    # ---- brass bag hooks on both outer ends
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 15.7, sx * 15.8))
        b.box((x0, -5.15, 10.55), (x1, -4.85, 11.15), brass)
        x0, x1 = sorted((sx * 15.78, sx * 16.22))
        b.box((x0, -5.08, 11.0), (x1, -4.92, 11.2), brass)
        x0, x1 = sorted((sx * 16.02, sx * 16.24))
        b.box((x0, -5.06, 11.2), (x1, -4.94, 11.62), brass_hi)


@item("椅子")
def _it_chair(c):
    b = c.boxes()
    base = "#F7C8DA"
    hi = K.lighten(base, 0.5)
    lo = K.darken(base, 0.14)
    deep = K.darken(base, 0.34)
    mt = cmat(METAL, 0.55, 0.3, 0.15)
    mt_hi = cmat("#E4DFD4", 0.5, 0.32, 0.15)
    mt_d = cmat(METAL_D, 0.6, 0.25, 0.15)
    foot = cm("#8E8578", 0.7, 0.2)
    foot_d = cm("#7C7568", 0.72, 0.18)
    # ---- seat: pan + cushion slab + plush top dome
    b.vrrect(0, 0.1, 6.45, 6.95, 6.9, 6.7, 1.2, cm(lo, 0.86, 0.1), v=0.25)
    b.vrrect(0, 0.1, 6.95, 7.38, 7.2, 7.0, 1.35, cm(base, 0.86, 0.12), v=0.25)
    b.vrrect(0, 0.05, 7.38, 7.56, 6.8, 6.6, 1.3, cm(hi, 0.9, 0.06), v=0.25)
    b.vrrect(0, 0.0, 7.56, 7.68, 5.4, 5.2, 1.1, cm(K.lighten(base, 0.62), 0.9, 0.06), v=0.25)
    # ---- backrest: rounded board + lighter front panel + top roll (XZ plane)
    with b.frame(T(0, 3.95, 12.7) @ RX(90)):
        b.vrrect(0, 0, 0.0, 0.62, 7.2, 4.7, 1.0, cm(base, 0.86, 0.12), v=0.25)
        b.vrrect(0, 0, 0.62, 0.78, 5.4, 3.4, 0.7, cm(hi, 0.9, 0.06), v=0.22)
    with b.frame(T(0, 3.95, 14.95) @ RX(90)):
        b.vrrect(0, 0, 0.0, 0.95, 7.5, 1.1, 0.55, cm(K.lighten(base, 0.6), 0.9, 0.06), v=0.22)
    # cream heart appliqué on the backrest
    pixel_art(b, HEART5, {"X": cm("#FFF1F5", 0.9, 0.06)}, -0.85, 13.55, 3.11, 0.34, thick=0.06)
    # ---- steel frame: rear posts (rounded caps) + front legs
    for sx in (-1, 1):
        b.box((sx * 3.62 - 0.22, 3.45, 0.95), (sx * 3.62 + 0.22, 3.9, 15.1), mt)
        b.box((sx * 3.62 - 0.22, 3.42, 3.5), (sx * 3.62 + 0.22, 3.45, 15.1), mt_hi)
        b.vell(sx * 3.62, 3.675, 15.12, 0.25, 0.25, 0.26, mt_hi, v=0.12)
        b.box((sx * 3.62 - 0.3, 3.38, 0.0), (sx * 3.62 + 0.3, 3.97, 0.95), foot)
        b.box((sx * 3.62 - 0.24, 3.44, 0.0), (sx * 3.62 + 0.24, 3.91, 0.2), foot_d)
        b.box((sx * 3.3 - 0.24, -3.52, 0.95), (sx * 3.3 + 0.24, -3.04, 6.55), mt)
        b.box((sx * 3.3 - 0.24, -3.55, 0.95), (sx * 3.3 + 0.24, -3.52, 6.55), mt_hi)
        b.box((sx * 3.3 - 0.3, -3.58, 0.0), (sx * 3.3 + 0.3, -2.98, 0.95), foot)
        b.box((sx * 3.3 - 0.24, -3.52, 0.0), (sx * 3.3 + 0.24, -3.04, 0.2), foot_d)
    # ---- seat rails + stretchers
    b.box((-3.3, -3.2, 6.08), (3.3, -2.7, 6.5), mt)
    b.box((-3.3, -3.24, 6.08), (3.3, -3.2, 6.5), mt_hi)
    b.box((-3.3, 2.55, 6.08), (3.3, 3.05, 6.5), mt)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 2.95, sx * 3.45))
        b.box((x0, -3.0, 6.08), (x1, 3.45, 6.5), mt)
        x0, x1 = sorted((sx * 3.08, sx * 3.52))
        b.box((x0, -3.3, 2.95), (x1, 3.5, 3.38), mt)
        b.box((x0, -3.3, 3.3), (x1, 3.5, 3.38), mt_hi)
        x0, x1 = sorted((sx * 3.3, sx * 3.52))
        b.box((x0, -3.0, 6.5), (x1, -2.7, 6.6), mt_d)
    b.box((-3.3, -3.46, 2.95), (3.3, -3.08, 3.38), mt)
    b.box((-3.3, -3.48, 3.3), (3.3, -3.08, 3.38), mt_hi)
    b.box((-3.3, 3.04, 2.95), (3.3, 3.42, 3.38), mt)


@item("讲台")
def _it_podium(c):
    """Teacher's dais: plank deck with anti-slip strips, bullnose lip, beadboard fascia, kick."""
    b = c.boxes()
    deck_cols = ["#DDBB8C", "#D5AE7E", "#E3C293", "#D0A879"]
    seams = cm("#B88E63", 0.8, 0.14)
    wl = cm(WOOD_L, 0.74, 0.18)
    wll = cm("#F0D5AC", 0.72, 0.2)
    wm = cm(WOOD_M, 0.76, 0.18)
    wd = cm(WOOD_D, 0.78, 0.16)
    wk = cm(WOOD_K, 0.8, 0.12)
    brass = br()
    brass_hi = br(hi=True)
    # core block
    b.box((-65.6, -6.25, 0.38), (65.6, 6.85, 2.42), wm)
    # deck planks
    edges = [-6.85, -3.55, -0.25, 3.05, 6.85]
    for i in range(4):
        y0, y1 = edges[i], edges[i + 1]
        col = deck_cols[i % 4]
        b.box((-65.6, y0 + 0.045, 2.40), (65.6, y1 - 0.045, 2.95), cm(col, 0.7, 0.22),
              faces={"+z": cm(K.lighten(col, 0.12), 0.7, 0.22)})
        if i > 0:
            b.box((-65.6, y0 - 0.05, 2.5), (65.6, y0 + 0.05, 2.955), seams)
    for gy in (-2.2, 0.6, 3.4):
        b.box((-58.0, gy - 0.14, 2.95), (58.0, gy + 0.14, 2.975), cm("#B88E63", 0.8, 0.12))
        b.box((-58.0, gy - 0.14, 2.975), (58.0, gy - 0.04, 2.985), cm("#D0A879", 0.8, 0.12))
    # bullnose front lip (3 stepped rolls)
    b.box((-65.9, -7.05, 2.28), (65.9, -6.4, 2.52), wm)
    b.box((-65.9, -7.0, 2.52), (65.9, -6.4, 2.88), wl)
    b.box((-65.9, -6.95, 2.88), (65.9, -6.4, 2.97), wll)
    # wood end caps
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 65.6, sx * 65.95))
        b.box((x0, -6.95, 0.38), (x1, 6.85, 2.97), wl)
        b.box((x0, -6.95, 2.85), (x1, 6.85, 2.97), wll)
    # fascia: beadboard + horizontal trims
    b.box((-65.6, -6.45, 0.38), (65.6, -6.25, 2.28), wm)
    x = -60.0
    while x < 60.5:
        b.box((x - 0.08, -6.475, 0.45), (x + 0.08, -6.45, 2.28), wd)
        x += 8.0
    b.box((-65.6, -6.50, 0.95), (65.6, -6.45, 1.12), wll)
    b.box((-65.6, -6.50, 2.02), (65.6, -6.45, 2.16), wll)
    # recessed kick
    b.box((-65.3, -6.24, 0.0), (65.3, -5.9, 0.4), wk)
    # woven anti-fatigue runner inlaid down the middle of the deck
    rug = cm("#A9C4A2", 0.92, 0.05)
    rug_hi = cm("#BCD3B4", 0.92, 0.05)
    rug_lo = cm("#8DAA88", 0.92, 0.05)
    b.vrrect(0.0, 0.7, 2.95, 3.005, 88.0, 7.6, 1.2, rug, 0.2)
    b.vrrect(0.0, 0.7, 3.005, 3.02, 84.0, 6.2, 1.0, rug_hi, 0.2)
    for k in range(20):
        sx = -38.0 + k * 4.0
        b.box((sx, -1.75, 3.02), (sx + 1.6, -1.45, 3.03), rug_lo)
    for sx in (-1, 1):
        for k in range(3):
            ya, yb = -2.2 + k * 2.1, -1.2 + k * 2.1
            gx0, gx1 = sorted((sx * 40.3, sx * 40.9))
            b.box((gx0, ya, 3.02), (gx1, yb, 3.03), rug_lo)
    # brass corner caps wrapped onto the deck top
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 64.5, sx * 66.0))
        b.box((x0, -7.08, 2.97), (x1, -5.75, 3.02), brass)
        b.box((x0 + (0.15 if sx > 0 else 0.0), -7.08, 3.02), (x1 - (0.15 if sx < 0 else 0.0), -6.55, 3.035), brass_hi)
    # brass corner guards
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 65.15, sx * 66.06))
        b.box((x0, -7.09, 0.38), (x1, -6.55, 2.97), brass)
        b.box((x0, -7.11, 2.8), (x1, -6.55, 2.97), brass_hi)
        b.box((x0, -7.11, 0.38), (x1, -6.55, 0.52), cmat(BRASS_DK, 0.4, 0.4, 0.5))


@item("讲桌")
def _it_teacher_desk(c):
    """Teacher's lectern-desk: rounded two-tone top, moulded front panels, brass heart emblem."""
    b = c.boxes()
    wl = cm(WOOD_L, 0.74, 0.18)
    wll = cm("#F2D8AF", 0.7, 0.2)
    wm = cm(WOOD_M, 0.76, 0.18)
    wd = cm(WOOD_D, 0.78, 0.16)
    wdk = cm(WOOD_K, 0.8, 0.12)
    brass = br()
    brass_hi = br(hi=True)
    # ---- top: stepped rounded slabs + grain lines
    b.vrrect(0, 0, 14.46, 15.04, 18.1, 7.5, 0.65, wm, v=0.3)
    b.vrrect(0, 0, 15.04, 15.30, 18.0, 7.4, 0.6, wl, v=0.3)
    b.vrrect(0, 0, 15.30, 15.42, 17.6, 7.0, 0.5, wll, v=0.3)
    for gy in (-1.7, 0.3, 2.1):
        b.box((-7.0, gy, 15.42), (7.0, gy + 0.09, 15.432), wm)
    # ---- apron under the top
    b.box((-8.3, -3.15, 13.62), (8.3, 3.15, 14.48), wm)
    b.box((-8.3, -3.21, 13.62), (8.3, -3.15, 14.48), wl)
    b.box((-8.34, -3.23, 14.3), (8.34, -3.15, 14.48), wll)
    # ---- pedestal body + front frame
    b.box((-8.2, -2.9, 1.3), (8.2, 2.9, 13.62), wm)
    for (bx0, bx1, bz0, bz1) in [(-8.2, -7.0, 1.3, 13.62), (7.0, 8.2, 1.3, 13.62),
                                 (-7.0, 7.0, 12.45, 13.62), (-7.0, 7.0, 1.3, 2.45)]:
        b.box((bx0, -3.06, bz0), (bx1, -2.9, bz1), wl)
        b.box((bx0 + 0.1, -3.11, bz0 + 0.1), (bx1 - 0.1, -3.06, bz1 - 0.1), wl)
    b.box((-7.0, -2.98, 2.45), (7.0, -2.9, 12.45), wd)
    # two tall layered moulded panels + centre brass emblem plate with a pink heart
    for sx in (-1, 1):
        cx = sx * 4.05
        fslab(b, cx, -2.98, 7.45, 5.55, 9.6, 0.55, 0.10, wl, v=0.28)
        fslab(b, cx, -3.05, 7.45, 4.85, 8.9, 0.45, 0.12, wd, v=0.28)
        fslab(b, cx, -3.13, 7.45, 4.15, 8.2, 0.36, 0.12, wl, v=0.28)
        fslab(b, cx, -3.24, 7.45, 2.6, 6.4, 0.25, 0.05, cm("#EBD3AC", 0.72, 0.2), v=0.24)
    fslab(b, 0, -2.98, 7.45, 1.75, 2.2, 0.36, 0.14, brass, v=0.14)
    fslab(b, 0, -3.1, 7.45, 1.2, 1.55, 0.26, 0.07, cm("#FFF4E2", 0.7, 0.2), v=0.12)
    pixel_art(b, HEART4, {"X": cm("#F29BBE", 0.82, 0.1)}, -0.4, 7.86, -3.22, 0.2, thick=0.05)
    # ---- side panels (layered)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 8.2, sx * 8.3))
        b.box((x0, -2.4, 1.95), (x1, 2.4, 13.0), wl)
        x0, x1 = sorted((sx * 8.3, sx * 8.36))
        b.box((x0, -1.9, 2.4), (x1, 1.9, 12.5), wd)
        x0, x1 = sorted((sx * 8.36, sx * 8.44))
        b.box((x0, -1.45, 2.9), (x1, 1.45, 12.0), wl)
    # ---- back drawer (rarely seen, still modelled)
    b.box((-3.0, 2.9, 12.65), (3.0, 3.02, 13.5), wl)
    b.vell(0, 3.1, 13.07, 0.24, 0.2, 0.24, brass, 0.12)
    # ---- plinth with kick recess + lip
    b.box((-8.6, -3.3, 0.32), (8.6, 3.3, 1.3), wd)
    b.box((-8.68, -3.38, 1.02), (8.68, 3.38, 1.3), wl)
    b.box((-8.35, -3.05, 0.0), (8.35, 3.05, 0.34), wdk)


@item("书架")
def _it_bookshelf(c):
    """Bookcase: crown + plinth, 6 bays of detail books / baskets / boxes, decor on top."""
    b = c.boxes()
    rng = random.Random(11)
    wl = cm(WOOD_L, 0.74, 0.18)
    wll = cm("#F0D5AC", 0.72, 0.2)
    wm = cm(WOOD_M, 0.76, 0.18)
    wd = cm(WOOD_D, 0.78, 0.16)
    back = cm("#C79E70", 0.84, 0.1)
    wdk = cm(WOOD_K, 0.8, 0.12)
    basket_c = "#D9B98C"
    # ---- plinth
    b.box((-17.2, -6.2, 0.0), (17.2, 6.1, 2.4), wd)
    b.box((-17.26, -6.26, 2.05), (17.26, 6.16, 2.4), wl)
    b.box((-16.9, -6.22, 0.0), (16.9, -6.15, 1.05), wdk)
    # ---- sides (with layered outer panels) + back
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 15.6, sx * 17.0))
        b.box((x0, -5.9, 2.4), (x1, 5.9, 50.6), wm)
        x0, x1 = sorted((sx * 17.0, sx * 17.07))
        b.box((x0, -4.4, 5.5), (x1, 4.4, 47.8), wl)
        x0, x1 = sorted((sx * 17.07, sx * 17.12))
        b.box((x0, -3.6, 6.5), (x1, 3.6, 46.8), wm)
    b.box((-15.6, 5.1, 2.4), (15.6, 5.9, 50.6), back)
    # ---- shelves (5 boards) + front lips
    for sz in (10.6, 19.0, 27.4, 35.8, 44.2):
        b.box((-15.6, -5.6, sz), (15.6, 5.1, sz + 0.85), wl)
        b.box((-15.6, -5.9, sz), (15.6, -5.6, sz + 0.85), wll)
    # ---- top board + crown
    b.box((-17.4, -6.3, 50.6), (17.4, 6.2, 52.0), wl, faces={"+z": wll})
    b.box((-17.1, -6.05, 49.95), (17.1, -5.75, 50.6), wm)
    b.box((-17.4, -6.32, 51.8), (17.4, 6.2, 52.06), wll)
    # ---- bay 0: books + woven basket
    _fill_books(b, rng, -15.0, 2.0, 2.4, 9.85)
    bcx = 7.1
    b.vrrect(bcx, -2.6, 2.4, 8.6, 8.2, 4.6, 0.9, cm(basket_c, 0.88, 0.08), v=0.35)
    b.vrrect(bcx, -2.6, 8.3, 8.95, 8.6, 5.0, 0.95, cm(K.lighten(basket_c, 0.25), 0.88, 0.08), v=0.35)
    for wz in (3.9, 5.4, 6.9):
        b.box((bcx - 3.9, -4.94, wz), (bcx + 3.9, -4.86, wz + 0.32), cm(K.darken(basket_c, 0.16), 0.88, 0.08))
    for hx in (bcx - 2.1, bcx + 1.85):
        b.box((hx, -2.86, 8.4), (hx + 0.26, -2.34, 9.9), cm(K.darken(basket_c, 0.1), 0.88, 0.08))
    b.box((bcx - 2.1, -2.86, 9.65), (bcx + 2.11, -2.34, 9.95), cm(basket_c, 0.88, 0.08))
    # ---- bay 1: books + horizontal pile at right
    _fill_books(b, rng, -15.0, 6.0, 11.45, 18.35)
    _flat_book(b, 10.9, -3.4, 11.45, 4.0, 3.0, 0.62, "#F2A6A0", rot=3)
    _flat_book(b, 10.8, -3.3, 12.07, 3.6, 2.8, 0.54, "#A3C9EC", rot=-5)
    _flat_book(b, 11.0, -3.4, 12.61, 3.1, 2.5, 0.46, "#F9E2A2", rot=6)
    # ---- bay 2: books + leaning book + wooden bookend
    _fill_books(b, rng, -15.0, 11.9, 19.85, 26.8)
    _book_lean(b, 13.2, -5.3, 3.1, 19.85, 1.3, 5.6, 15.0, "#C7D8B8", rng)
    b.box((13.55, -5.6, 19.85), (14.55, -2.0, 20.5), wl)
    b.box((13.55, -5.6, 19.85), (13.8, -2.0, 25.0), wl)
    # ---- bay 3: books + lidded storage box with label
    _fill_books(b, rng, -15.0, 2.5, 28.25, 35.2)
    boxc = "#F7C8DA"
    b.vrrect(7.5, -2.7, 28.25, 34.25, 7.6, 4.8, 0.75, cm(boxc, 0.86, 0.1), v=0.35)
    b.vrrect(7.5, -2.75, 33.95, 34.75, 8.0, 5.2, 0.8, cm(K.lighten(boxc, 0.35), 0.86, 0.1), v=0.35)
    b.box((6.0, -5.14, 33.2), (9.0, -5.02, 33.58), cm(K.darken(boxc, 0.3), 0.86, 0.1))
    b.box((6.55, -5.12, 30.4), (8.45, -5.04, 31.7), cm("#FFF6E4", 0.88, 0.08))
    pixel_art(b, HEART4, {"X": cm(K.darken(boxc, 0.22), 0.86, 0.1)}, 7.02, 31.44, -5.16, 0.12, thick=0.04)
    # ---- bay 4: short books + flat pile + standing books
    _fill_books(b, rng, -15.0, -3.9, 36.65, 43.55)
    _flat_book(b, 0.9, -3.6, 36.65, 3.6, 2.8, 0.55, "#D2C3EE", rot=-4)
    _flat_book(b, 1.0, -3.5, 37.2, 3.3, 2.6, 0.48, "#FBE7C0", rot=5)
    _fill_books(b, rng, 4.6, 11.4, 36.65, 43.5)
    _book_lean(b, 13.0, -5.3, 3.1, 36.65, 1.25, 5.4, 13.0, "#A9DCC6", rng)
    # ---- bay 5 (top bay): pile, potted plant with trailing vine, books, basket
    _flat_book(b, -10.6, -3.4, 45.05, 4.2, 3.0, 0.62, "#A3C9EC", rot=-3)
    _flat_book(b, -10.8, -3.3, 45.67, 3.8, 2.8, 0.55, "#F7C8DA", rot=6)
    _flat_book(b, -10.5, -3.4, 46.22, 3.3, 2.5, 0.46, "#F9E2A2", rot=-6)
    # plant pot + foliage ball + trailing vines over the front edge
    ter = "#D08E6E"
    b.vlathe(-2.6, -3.3, [(45.05, 1.1), (45.12, 1.28), (46.45, 1.42), (46.8, 1.56), (47.25, 1.56), (47.38, 1.36)],
             cm(ter, 0.78, 0.18), v=0.2)
    b.vring(-2.6, -3.3, 47.2, 47.4, 1.66, rx_in=1.3, mat=cm(K.lighten(ter, 0.22), 0.78, 0.18), v=0.18)
    lv = ["#5E9E78", "#7FB78A", "#97C99E", "#6BA57B"]
    for (lx, ly, lz, rr) in [(-2.6, -3.3, 48.2, 1.6), (-3.5, -3.0, 48.9, 1.15), (-1.7, -3.5, 48.85, 1.2),
                              (-2.9, -4.2, 48.0, 1.0), (-1.9, -2.8, 49.4, 0.95)]:
        b.vell(lx, ly, lz, rr, rr * 0.95, rr * 0.8, cm(lv[(int(lx * 7) + int(lz * 3)) % 4], 0.86, 0.1), 0.28)
    vine = cm("#6BA57B", 0.86, 0.1)
    vleaf = cm("#8FC498", 0.86, 0.1)
    for (vx, vz0, vz1, sway) in [(-3.4, 47.4, 42.0, -0.5), (-1.9, 47.2, 43.8, 0.4)]:
        z = vz0
        k = 0
        while z > vz1:
            xx = vx + sway * math.sin(k * 1.1) * 0.5
            b.box((xx - 0.11, -6.08, z - 0.62), (xx + 0.11, -5.96, z), vine)
            if k % 2 == 1:
                b.vell(xx + (0.34 if (k // 2) % 2 == 0 else -0.34), -6.12, z - 0.3, 0.42, 0.16, 0.34, vleaf, 0.18)
            z -= 0.62
            k += 1
    _fill_books(b, rng, 1.3, 6.2, 45.05, 49.85)
    # small basket
    b.vrrect(10.9, -2.7, 45.05, 49.1, 6.2, 4.8, 0.85, cm(basket_c, 0.88, 0.08), v=0.35)
    b.vrrect(10.9, -2.7, 48.8, 49.45, 6.6, 5.2, 0.9, cm(K.lighten(basket_c, 0.25), 0.88, 0.08), v=0.35)
    for wz in (46.3, 47.5):
        b.box((8.0, -5.14, wz), (13.8, -5.06, wz + 0.28), cm(K.darken(basket_c, 0.16), 0.88, 0.08))
    for hx in (9.2, 12.35):
        b.box((hx, -2.96, 49.0), (hx + 0.25, -2.44, 50.3), cm(K.darken(basket_c, 0.1), 0.88, 0.08))
    b.box((9.2, -2.96, 50.05), (12.6, -2.44, 50.35), cm(basket_c, 0.88, 0.08))
    # ---- decor on top of the bookcase (z >= 52.0)
    _flat_book(b, -11.5, -0.2, 52.0, 5.0, 3.8, 0.7, "#F2A6A0", rot=-6)
    _flat_book(b, -11.3, -0.3, 52.7, 4.5, 3.4, 0.62, "#A9DCC6", rot=5)
    _flat_book(b, -11.6, -0.1, 53.32, 3.9, 3.0, 0.52, "#F9E2A2", rot=-2)
    # top basket with handle
    tx = 1.6
    b.vrrect(tx, 0.0, 52.0, 56.6, 6.2, 5.0, 0.95, cm(basket_c, 0.88, 0.08), v=0.32)
    b.vrrect(tx, 0.0, 56.3, 57.0, 6.6, 5.4, 1.0, cm(K.lighten(basket_c, 0.25), 0.88, 0.08), v=0.32)
    for wz in (53.5, 54.8, 56.0):
        b.box((tx - 2.9, -2.62, wz), (tx + 2.9, -2.54, wz + 0.3), cm(K.darken(basket_c, 0.16), 0.88, 0.08))
    for hx in (tx - 2.0, tx + 1.75):
        b.box((hx, -0.42, 56.9), (hx + 0.25, 0.12, 58.35), cm(K.darken(basket_c, 0.1), 0.88, 0.08))
    b.box((tx - 2.0, -0.42, 58.1), (tx + 2.0, 0.12, 58.42), cm(basket_c, 0.88, 0.08))
    # rolled cream throw peeking out of the basket
    b.vell(tx - 1.2, -2.3, 57.25, 1.5, 0.55, 0.5, cm("#FFF4E2", 0.92, 0.04), 0.24)
    # trailing pothos pot at the right end
    px_, py_ = 11.0, 0.2
    b.vlathe(px_, py_, [(52.0, 1.45), (52.08, 1.62), (54.0, 1.85), (54.35, 2.0), (54.8, 2.0), (54.95, 1.78)],
             cm(ter, 0.78, 0.18), v=0.2)
    b.vring(px_, py_, 54.75, 54.98, 2.1, rx_in=1.72, mat=cm(K.lighten(ter, 0.22), 0.78, 0.18), v=0.18)
    for (lx, ly, lz, rr) in [(px_, py_, 55.7, 1.9), (px_ - 1.1, py_ - 0.3, 56.6, 1.25), (px_ + 1.0, py_ + 0.2, 56.5, 1.3),
                              (px_ - 0.2, py_ - 1.2, 56.1, 1.15), (px_ + 0.3, py_ + 1.0, 56.0, 1.1), (px_, py_ - 0.4, 57.4, 0.95)]:
        b.vell(lx, ly, lz, rr, rr, rr * 0.8, cm(lv[(int(lx * 5) + int(lz * 3)) % 4], 0.86, 0.1), 0.28)
    # two vines spilling over the front, hanging down in front of the shelves
    for (vx, vz0, vz1, sway) in [(px_ - 1.4, 54.6, 48.6, 0.9), (px_ + 1.6, 54.3, 50.4, -0.7)]:
        z = vz0
        k = 0
        while z > vz1:
            xx = vx + sway * math.sin(k * 0.95) * 0.55
            yy = -6.2 if z < 52.0 else -3.0
            b.box((xx - 0.12, yy - 0.12, z - 0.62), (xx + 0.12, yy + 0.02, z), vine)
            if k % 2 == 1:
                b.vell(xx + (0.36 if (k // 2) % 2 == 0 else -0.36), yy - 0.12, z - 0.3, 0.46, 0.16, 0.36, vleaf, 0.18)
            z -= 0.62
            k += 1


@item("阅读长凳")
def _it_bench(c):
    """Reading bench: 9 cubbies with books/baskets/boxes, 4 tufted seat cushions, 2 throw pillows."""
    b = c.boxes()
    rng = random.Random(23)
    wl = cm(WOOD_L, 0.74, 0.18)
    wll = cm("#F0D5AC", 0.72, 0.2)
    wm = cm(WOOD_M, 0.76, 0.18)
    wd = cm(WOOD_D, 0.78, 0.16)
    back = cm("#C79E70", 0.84, 0.1)
    wdk = cm(WOOD_K, 0.8, 0.12)
    # ---- plinth (kick + top) & carcass
    b.box((-53.2, -5.2, 0.0), (53.2, 5.6, 1.1), wdk)
    b.box((-54.2, -6.05, 1.1), (54.2, 6.1, 2.2), wd)
    b.box((-54.2, -6.08, 2.0), (54.2, 6.1, 2.2), wl)
    b.box((-54.2, 5.5, 2.2), (54.2, 6.05, 13.0), back)
    bw = (108.4 - 2.6 - 8 * 0.75) / 9.0
    xs = []
    x = -54.2 + 1.3
    for k in range(9):
        xs.append((x, x + bw))
        x += bw + 0.75
    for k in range(8):
        dx0 = xs[k][1]
        b.box((dx0, -5.75, 2.2), (dx0 + 0.75, 5.5, 13.0), wm)
        b.box((dx0, -5.88, 2.2), (dx0 + 0.75, -5.75, 13.0), wl)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 52.9, sx * 54.2))
        b.box((x0, -6.05, 2.2), (x1, 5.5, 13.0), wm)
        b.box((x0, -6.15, 2.2), (x1, -6.05, 13.0), wl)
    # seat board
    b.box((-54.4, -6.15, 13.0), (54.4, 6.1, 13.9), wl, faces={"+z": wll})
    b.box((-54.4, -6.2, 13.0), (54.4, -6.15, 13.9), wll)
    # ---- bay contents
    kinds = ["books", "books", "stack", "books", "basket", "books", "stack", "box", "books"]
    basket_c = "#D9B98C"
    for k, kind in enumerate(kinds):
        x0, x1 = xs[k]
        cx = (x0 + x1) * 0.5
        if kind == "books":
            _fill_books(b, rng, x0 + 0.2, x1 - 0.2, 2.2, 11.55, y_front=-5.45, depth=3.2)
        elif kind == "stack":
            cols = ["#F2A6A0", "#A3C9EC", "#F9E2A2", "#A9DCC6", "#D2C3EE", "#F7C8DA"]
            z = 2.2
            rr = random.Random(100 + k)
            for j in range(5):
                w_ = rr.uniform(7.6, 9.4)
                _flat_book(b, cx + rr.uniform(-0.3, 0.3), -2.9 + rr.uniform(-0.2, 0.2), z, w_, rr.uniform(4.4, 5.2),
                           rr.uniform(0.55, 0.72), cols[(j + k) % 6], rot=rr.uniform(-9, 9))
                z += rr.uniform(0.56, 0.68)
        elif kind == "basket":
            b.vrrect(cx, -2.7, 2.2, 10.3, bw - 1.5, 5.2, 0.95, cm(basket_c, 0.88, 0.08), v=0.35)
            b.vrrect(cx, -2.7, 10.0, 10.65, bw - 1.1, 5.6, 1.0, cm(K.lighten(basket_c, 0.25), 0.88, 0.08), v=0.35)
            for wz in (4.0, 6.1, 8.2):
                b.box((cx - bw / 2 + 0.9, -5.34, wz), (cx + bw / 2 - 0.9, -5.26, wz + 0.3),
                      cm(K.darken(basket_c, 0.16), 0.88, 0.08))
            for hx in (cx - 2.6, cx + 2.35):
                b.box((hx, -2.98, 10.1), (hx + 0.26, -2.44, 12.1), cm(K.darken(basket_c, 0.1), 0.88, 0.08))
            b.box((cx - 2.6, -2.98, 11.85), (cx + 2.61, -2.44, 12.15), cm(basket_c, 0.88, 0.08))
            b.vell(cx - 1.6, -3.4, 10.8, 2.2, 0.7, 0.55, cm("#FFF4E2", 0.92, 0.04), 0.26)   # rolled throw
            b.vell(cx + 1.2, -3.2, 10.75, 1.8, 0.6, 0.5, cm("#F7C8DA", 0.92, 0.05), 0.26)
        elif kind == "box":
            boxc = "#BFE0D0"
            b.vrrect(cx, -2.7, 2.2, 9.9, bw - 1.7, 4.8, 0.8, cm(boxc, 0.86, 0.1), v=0.35)
            b.vrrect(cx, -2.75, 9.6, 10.4, bw - 1.3, 5.2, 0.85, cm(K.lighten(boxc, 0.35), 0.86, 0.1), v=0.35)
            b.box((cx - 1.6, -5.14, 8.85), (cx + 1.6, -5.02, 9.2), cm(K.darken(boxc, 0.3), 0.86, 0.1))
            b.box((cx - 1.1, -5.12, 5.6), (cx + 1.1, -5.04, 7.1), cm("#FFF6E4", 0.88, 0.08))
            pixel_art(b, HEART4, {"X": cm("#F7A8B8", 0.86, 0.1)}, cx - 0.48, 6.86, -5.16, 0.24, thick=0.04)
    # ---- 4 tufted seat cushions (plump body + lighter top + buttons)
    cush_cols = ["#A9DCC6", "#FBC7AE", "#D2C3EE", "#F9E2A2"]
    inner_w = 104.4
    cw = (inner_w - 3 * 1.4) / 4.0
    for i, col in enumerate(cush_cols):
        cx = -inner_w / 2 + cw * 0.5 + i * (cw + 1.4)
        b.vpillow(cx, -0.05, 13.9, 15.3, cw - 0.5, 11.3, 2.8, cm(col, 0.9, 0.06), v=0.45, p=3.0)
        b.vpillow(cx, -0.05, 15.0, 15.55, cw - 3.2, 9.2, 2.4, cm(K.lighten(col, 0.4), 0.92, 0.05), v=0.45, p=2.6)
        deep = cm(K.darken(col, 0.28), 0.88, 0.08)
        for bx in (-7.5, 0.0, 7.5):
            b.vell(cx + bx, -0.05, 15.56, 0.45, 0.45, 0.16, deep, 0.16)
    # ---- two throw pillows leaning against the wall side
    for (cx, base, hi, heart) in [(-39.7, "#F7C8DA", "#FBDDE8", "#FFF4E2"), (39.7, "#A9DCC6", "#C9EDDD", "#F9E2A2")]:
        with b.frame(T(cx, 1.45, 18.25) @ RX(74)):
            b.vpillow(0, 0, -0.8, 0.8, 5.8, 5.6, 1.35, cm(base, 0.9, 0.06), v=0.3, p=3.0)
            b.vpillow(0, 0, 0.55, 1.0, 3.9, 3.7, 0.95, cm(hi, 0.92, 0.05), v=0.3, p=2.4)
            hm = cm(heart, 0.9, 0.06)
            b.vell(-0.52, 0.3, 1.0, 0.52, 0.52, 0.2, hm, 0.16)
            b.vell(0.52, 0.3, 1.0, 0.52, 0.52, 0.2, hm, 0.16)
            with b.frame(T(0, -0.26, 1.0) @ RZ(45)):
                b.box((-0.5, -0.5, -0.2), (0.5, 0.5, 0.2), hm)
    # ---- end arms
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 53.55, sx * 54.35))
        b.box((x0, -6.0, 13.9), (x1, 5.8, 17.0), wl)
        x0, x1 = sorted((sx * 53.65, sx * 54.25))
        b.box((x0, -5.5, 17.0), (x1, 5.3, 17.45), wll)
        x0, x1 = sorted((sx * 53.55, sx * 54.35))
        b.box((x0, -6.06, 13.9), (x1, -6.0, 17.0), wll)


@item("抱枕")
def _it_throw_pillow(c):
    """Plump square throw pillow facing -Y with front sheen panel, cream heart & corner ears."""
    b = c.boxes()
    base = "#F7C8DA"
    hi = K.lighten(base, 0.5)
    ear = K.lighten(base, 0.25)
    cream = "#FFF4E2"
    with b.frame(T(0, 0, 4.45) @ RX(90)):
        b.vpillow(0, 0, -0.95, 0.95, 8.8, 8.8, 2.4, cm(base, 0.9, 0.06), v=0.22, p=3.4)
        b.vpillow(0, 0, 0.55, 0.99, 6.6, 6.6, 1.9, cm(hi, 0.92, 0.05), v=0.22, p=2.6)
        hm = cm(cream, 0.9, 0.06)
        b.vell(-0.55, 0.36, 1.0, 0.56, 0.56, 0.2, hm, 0.16)
        b.vell(0.55, 0.36, 1.0, 0.56, 0.56, 0.2, hm, 0.16)
        with b.frame(T(0, -0.24, 1.0) @ RZ(45)):
            b.box((-0.55, -0.55, -0.2), (0.55, 0.55, 0.2), hm)
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.vell(sx * 3.55, sy * 3.55, 0.0, 0.68, 0.68, 0.5, cm(ear, 0.9, 0.06), 0.2)
        # stitched accent dashes on the front panel corners
        stitch = cm(K.darken(base, 0.22), 0.88, 0.08)
        for sx in (-1, 1):
            for sy in (-1, 1):
                b.box((sx * 2.15 - 0.35, sy * 2.15 - 0.1, 0.93), (sx * 2.15 + 0.35, sy * 2.15 + 0.1, 0.99), stitch)


@item("豆袋沙发")
def _it_beanbag(c):
    """Big lilac bean-bag sofa: blob base, tall backrest roll, arm rolls, tufted seat + star."""
    b = c.boxes()
    base = cm("#CDBFEA", 0.94, 0.04)
    hi = cm("#E3DAF6", 0.94, 0.04)
    lo = cm("#B2A0DA", 0.94, 0.04)
    deep = cm("#9583C2", 0.92, 0.06)
    cream = cm("#FFF4E2", 0.92, 0.05)
    V = 0.5
    b.vell(0, -0.1, 5.6, 8.05, 7.25, 5.6, lo, V)
    b.vell(0, -0.2, 6.15, 7.7, 6.95, 5.45, base, V)
    b.vell(0, 3.3, 13.2, 7.0, 3.9, 7.6, base, V)
    b.vell(0, 3.0, 16.4, 6.3, 3.55, 4.1, hi, V)
    b.vell(0, 3.1, 19.35, 5.6, 3.3, 1.9, hi, V)
    for sx in (-1, 1):
        b.vell(sx * 6.2, -0.4, 8.8, 1.95, 4.9, 4.0, base, V)
        b.vell(sx * 6.2, -0.4, 11.15, 1.62, 3.9, 1.62, hi, V)
    b.vell(0, -1.7, 9.3, 5.1, 4.6, 2.25, hi, V)
    # tuft buttons on the backrest
    b.vell(0, -0.5, 15.4, 0.42, 0.26, 0.42, deep, 0.26)
    for sx in (-1, 1):
        b.vell(sx * 2.8, -0.18, 15.4, 0.4, 0.26, 0.4, deep, 0.26)
    # butter star appliqué on the front of the backrest roll
    pixel_art(b, STAR5, {"X": cm("#F9E2A2", 0.9, 0.06)}, -1.05, 17.95, -0.52, 0.42, thick=0.26)
    # little woven label on the right arm
    b.box((8.02, -2.5, 7.35), (8.22, -1.6, 8.55), cream)
    b.box((8.22, -2.28, 7.75), (8.26, -1.82, 8.15), cm("#F7C8DA", 0.88, 0.08))


@item("茶几")
def _it_coffee_table(c):
    """Coffee table: rounded two-tone top, apron with drawer + brass knob, brass-socked legs,
    slatted lower shelf with a woven basket and a magazine pile."""
    b = c.boxes()
    rng = random.Random(5)
    wl = cm(WOOD_L, 0.74, 0.18)
    wll = cm("#F0D5AC", 0.72, 0.2)
    wm = cm(WOOD_M, 0.76, 0.18)
    wd = cm(WOOD_D, 0.78, 0.16)
    brass = br()
    brass_hi = br(hi=True)
    brass_dk = br(dk=True)
    # ---- top: two rounded layers + grain
    b.vrrect(0, 0, 6.05, 6.32, 16.4, 9.8, 0.9, wm, v=0.3)
    b.vrrect(0, 0, 6.32, 6.62, 16.2, 9.6, 0.85, wl, v=0.3)
    for gy, gx0, gx1 in [(-2.2, -5.2, 4.6), (-1.9, 3.4, 5.4), (1.4, -5.8, 1.8), (1.7, -1.2, 5.0)]:
        b.box((gx0, gy, 6.62), (gx1, gy + 0.09, 6.632), wm)
    # ---- apron + drawer
    b.box((-7.4, -4.3, 5.35), (7.4, 4.3, 6.05), wm)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 7.0, sx * 7.4))
        b.box((x0, -4.3, 5.35), (x1, 4.3, 6.05), wm)
    b.box((-3.0, -4.5, 5.42), (3.0, -4.3, 5.98), wl)
    b.box((-3.06, -4.48, 5.36), (3.06, -4.3, 5.44), wd)
    b.box((-3.0, -4.52, 5.88), (3.0, -4.5, 5.98), wll)
    b.box((-0.35, -4.52, 5.62), (0.35, -4.5, 5.8), wll)
    b.vell(0, -4.68, 5.7, 0.34, 0.28, 0.34, brass, 0.14)
    b.vell(-0.06, -4.86, 5.78, 0.12, 0.08, 0.12, brass_hi, 0.08)
    # ---- legs with brass ferrule + foot pad
    for lx in (-6.9, 6.9):
        for ly in (-3.6, 3.6):
            b.box((lx - 0.46, ly - 0.46, 1.45), (lx + 0.46, ly + 0.46, 5.35), wm)
            if ly < 0:
                b.box((lx - 0.46, ly - 0.49, 1.45), (lx + 0.46, ly - 0.46, 5.35), wl)
            b.box((lx - 0.44, ly - 0.44, 0.55), (lx + 0.44, ly + 0.44, 1.45), brass)
            b.box((lx - 0.44, ly - 0.46, 1.3), (lx + 0.44, ly + 0.44, 1.45), brass_hi)
            b.box((lx - 0.44, ly - 0.46, 0.55), (lx + 0.44, ly + 0.44, 0.68), brass_dk)
            b.box((lx - 0.36, ly - 0.36, 0.0), (lx + 0.36, ly + 0.36, 0.58), brass_dk)
    # ---- slatted lower shelf
    for k in range(5):
        y0 = -3.9 + k * 1.56
        b.box((-6.45, y0, 1.6), (6.45, y0 + 1.36, 2.0), wl, faces={"+z": wll})
        b.box((-6.45, y0, 1.6), (6.45, y0 + 0.1, 2.0), wm)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 6.1, sx * 6.45))
        b.box((x0, -4.0, 1.38), (x1, 4.0, 1.6), wm)
    # ---- basket + magazines on the shelf
    bx, by = -2.9, -0.2
    b.vrrect(bx, by, 2.0, 2.95, 3.8, 2.7, 0.6, cm("#D9B98C", 0.88, 0.08), v=0.25)
    b.vrrect(bx, by, 2.8, 3.2, 4.1, 3.0, 0.62, cm("#E5C79C", 0.88, 0.08), v=0.25)
    b.box((bx - 1.75, by - 1.37, 2.3), (bx + 1.75, by - 1.3, 2.5), cm("#C9A576", 0.88, 0.08))
    for hx in (bx - 0.95, bx + 0.72):
        b.box((hx, by - 0.16, 3.15), (hx + 0.23, by + 0.16, 3.95), cm("#C9A576", 0.88, 0.08))
    b.box((bx - 0.95, by - 0.16, 3.75), (bx + 0.95, by + 0.16, 4.0), cm("#D9B98C", 0.88, 0.08))
    _flat_book(b, 3.3, 0.1, 2.0, 3.5, 2.5, 0.42, "#F7C8DA", rot=8)
    _flat_book(b, 3.4, 0.0, 2.42, 3.1, 2.3, 0.36, "#A3C9EC", rot=-5)


@item("落地灯")
def _it_floor_lamp(c):
    """Floor lamp: turned wood base, brass collars, tapered pleated cream shade (softly lit),
    brass finial, rose ribbon bow + beaded pull chain."""
    b = c.boxes()
    wood = cm("#A9805C", 0.72, 0.2)
    wood_hi = cm("#C1976F", 0.7, 0.22)
    wood_dk = cm("#8A6547", 0.76, 0.16)
    brass = br()
    brass_hi = br(hi=True)
    brass_dk = br(dk=True)
    tie = cm(CURTAIN_TIE, 0.88, 0.08)
    tie_hi = cm(K.lighten(CURTAIN_TIE, 0.28), 0.88, 0.08)
    # ---- base
    b.vlathe(0, 0, [(0.0, 2.32), (0.12, 2.56), (0.42, 2.56), (0.56, 2.34), (0.7, 2.1)], wood, v=0.18)
    b.vring(0, 0, 0.6, 0.78, 2.36, rx_in=1.9, mat=wood_hi, v=0.18)
    b.vdisc(0, 0, 0.78, 0.86, 1.9, mat=wood, v=0.18)
    b.vring(0, 0, 0.02, 0.14, 2.36, rx_in=2.1, mat=wood_dk, v=0.18)
    # ---- pole with collars + inline switch
    b.vdisc(0, 0, 0.86, 30.9, 0.34, mat=wood, v=0.14)
    b.vdisc(0, 0, 0.86, 1.06, 0.52, mat=brass, v=0.14)
    b.vdisc(0, 0, 1.0, 1.12, 0.5, mat=brass_hi, v=0.14)
    b.vdisc(0, 0, 1.12, 1.44, 0.47, mat=wood_hi, v=0.14)
    b.vdisc(0, 0, 1.36, 1.52, 0.5, mat=wood_dk, v=0.14)
    b.vdisc(0, 0, 30.35, 30.62, 0.46, mat=brass, v=0.14)
    b.vdisc(0, 0, 30.5, 30.72, 0.52, mat=brass_hi, v=0.14)
    b.vdisc(0, 0, 29.95, 30.22, 0.44, mat=wood_dk, v=0.14)
    b.vell(0, -0.36, 12.2, 0.26, 0.22, 0.26, brass_hi, 0.1)
    b.box((-0.16, -0.4, 11.86), (0.16, -0.3, 12.54), brass)

    # ---- tapered shade (radius function) ------------------------------------
    def rsh(z):
        return 2.55 + (4.10 - 2.55) * (39.2 - z) / (39.2 - 31.05)
    V = 0.24
    b.vlathe(0, 0, [(31.05, rsh(31.05)), (31.5, rsh(31.5))], emat("#FFEFD2", 0.06), V)
    b.vlathe(0, 0, [(31.5, rsh(31.5)), (32.6, rsh(32.6))], emat("#FFF4DC", 0.09), V)
    b.vlathe(0, 0, [(32.6, rsh(32.6)), (36.9, rsh(36.9))], emat("#FFF9E8", 0.15), V)
    b.vlathe(0, 0, [(36.9, rsh(36.9)), (39.2, rsh(39.2))], emat("#FFF4DC", 0.09), V)
    # rose ribbon band + brass top rim + glowing inner disc
    r32 = rsh(32.15)
    b.vring(0, 0, 31.72, 32.42, r32 + 0.12, rx_in=r32 + 0.02, mat=tie, v=0.2)
    b.vring(0, 0, 32.26, 32.42, rsh(32.34) + 0.14, rx_in=rsh(32.34) + 0.04, mat=tie_hi, v=0.2)
    b.vring(0, 0, 39.1, 39.36, rsh(39.23) + 0.14, rx_in=rsh(39.23) - 0.06, mat=brass, v=0.16)
    b.vring(0, 0, 39.26, 39.38, rsh(39.3) + 0.16, rx_in=rsh(39.3) - 0.06, mat=brass_hi, v=0.16)
    b.vdisc(0, 0, 31.22, 31.34, 2.3, mat=emat("#FFE2A2", 0.5), v=0.24)
    b.vell(0, 0, 32.7, 0.95, 0.95, 1.05, emat("#FFF0C6", 0.6), 0.2)
    # ---- finial
    b.vlathe(0, 0, [(39.36, 0.5), (39.62, 0.42), (39.95, 0.62), (40.3, 0.5), (40.56, 0.24), (40.68, 0.1)], brass, 0.12)
    b.vdisc(0, 0, 39.86, 40.04, 0.66, mat=brass_hi, v=0.12)
    # ---- beaded pull chain + tassel
    cx_, cy_ = 1.72, -0.35
    for k in range(5):
        z = 31.0 - k * 0.36
        b.box((cx_ - 0.08, cy_ - 0.08, z - 0.2), (cx_ + 0.08, cy_ + 0.08, z), brass if k % 2 else brass_hi)
    b.box((cx_ - 0.14, cy_ - 0.14, 28.92), (cx_ + 0.14, cy_ + 0.14, 29.14), brass_dk)
    b.vell(cx_, cy_, 28.66, 0.3, 0.3, 0.4, tie, 0.12)
    b.vell(cx_, cy_, 28.42, 0.24, 0.24, 0.22, tie_hi, 0.12)
    # ---- ribbon bow on the pole below the shade
    b.vell(-0.46, -0.52, 30.05, 0.44, 0.26, 0.36, tie_hi, 0.14)
    b.vell(0.46, -0.52, 30.05, 0.44, 0.26, 0.36, tie, 0.14)
    b.vell(0, -0.6, 30.05, 0.24, 0.22, 0.26, tie_hi, 0.12)
    b.box((-0.34, -0.64, 28.35), (-0.06, -0.46, 29.85), tie)
    b.box((0.06, -0.64, 28.65), (0.34, -0.46, 29.85), tie_hi)


@item("大盆栽")
def _it_big_plant(c):
    """Big floor plant: terracotta pot with saucer + painted band, bent ringed trunk, 24 leaves."""
    b = c.boxes()
    ter = "#D08E6E"
    ter_d = K.darken(ter, 0.14)
    ter_hi = K.lighten(ter, 0.22)
    trunk = cm("#9A7350", 0.86, 0.08)
    trunk_d = cm("#7C5B3F", 0.86, 0.08)
    trunk_h = cm("#B48A62", 0.84, 0.1)
    # ---- saucer + pot
    b.vlathe(0, 0, [(0.0, 2.75), (0.1, 2.95), (0.4, 2.95), (0.5, 2.6)], cm(ter_d, 0.8, 0.16), v=0.22)
    b.vlathe(0, 0, [(0.38, 2.15), (0.6, 2.5), (3.3, 2.95), (3.55, 3.15), (4.3, 3.15), (4.52, 2.9)],
             cm(ter, 0.78, 0.18), v=0.22)
    b.vring(0, 0, 1.75, 2.35, 2.88, rx_in=2.5, mat=cm("#FFF4E2", 0.8, 0.14), v=0.2)     # painted band
    b.vring(0, 0, 4.26, 4.5, 3.2, rx_in=2.86, mat=cm(ter_hi, 0.78, 0.18), v=0.2)       # rim highlight
    b.vdisc(0, 0, 4.28, 4.4, 2.74, mat=cm("#6B4E3D", 0.9, 0.06), v=0.2)                # soil
    b.vdisc(0.7, -0.9, 4.4, 4.48, 0.32, mat=cm("#D9C7AE", 0.9, 0.06), v=0.14)          # pebbles
    b.vdisc(-0.8, -0.6, 4.4, 4.46, 0.24, mat=cm("#C9B59C", 0.9, 0.06), v=0.14)
    # ---- trunk (slightly bending) + branch stubs + ring bands
    b.vdisc(0.0, 0.0, 4.4, 8.2, 0.58, mat=trunk, v=0.2)
    b.vdisc(0.12, 0.0, 8.2, 11.6, 0.5, mat=trunk_d, v=0.2)
    b.vdisc(0.3, 0.05, 11.6, 14.6, 0.44, mat=trunk, v=0.2)
    b.vdisc(0.48, 0.1, 14.6, 17.0, 0.36, mat=trunk_d, v=0.2)
    b.vdisc(0.6, 0.1, 17.0, 20.0, 0.28, mat=trunk, v=0.2)
    for (rx_, rz_, rr) in [(0.0, 6.2, 0.63), (0.06, 9.8, 0.56), (0.22, 13.0, 0.48), (0.42, 16.0, 0.4), (0.55, 18.6, 0.32)]:
        b.vdisc(rx_, 0.0, rz_, rz_ + 0.3, rr, mat=trunk_h, v=0.2)
    with b.frame(T(0.25, 0.0, 10.2) @ RY(-42)):
        b.vdisc(0, 0, 0.0, 4.6, 0.34, mat=trunk, v=0.2)
    with b.frame(T(0.42, 0.0, 12.6) @ RY(40)):
        b.vdisc(0, 0, 0.0, 4.2, 0.3, mat=trunk_d, v=0.2)
    with b.frame(T(0.5, 0.05, 15.2) @ RX(-32)):
        b.vdisc(0, 0, 0.0, 4.0, 0.26, mat=trunk, v=0.2)
    # ---- leaves
    leaf_cols = [("#5E9E78", "#8AC298"), ("#7FB78A", "#A9D3AC"), ("#97C99E", "#C2E2C2"),
                 ("#6BA57B", "#98C8A0"), ("#86BE95", "#B2D8B4")]
    V = 0.28
    leaves = [
        (9.9, -120, 22, 6.4, 3.3, 0), (10.2, 60, 24, 6.2, 3.2, 3), (10.8, -55, 18, 6.8, 3.4, 1),
        (11.3, 170, 20, 6.4, 3.3, 4), (11.8, -90, 15, 6.9, 3.5, 1), (12.3, 115, 21, 6.0, 3.1, 0),
        (12.8, -160, 16, 6.5, 3.3, 2), (13.3, -25, 14, 6.8, 3.4, 1), (13.8, 25, 18, 6.2, 3.2, 3),
        (14.3, 180, 12, 6.9, 3.4, 4), (14.8, -130, 10, 6.6, 3.3, 0), (15.3, -70, 8, 6.8, 3.4, 1),
        (15.8, 80, 12, 6.2, 3.2, 2), (16.3, -10, 2, 6.6, 3.2, 1), (16.8, 140, 6, 6.2, 3.1, 3),
        (17.2, -150, -4, 6.0, 3.0, 2), (17.6, -95, -8, 6.2, 3.1, 4), (18.1, 40, -10, 5.8, 3.0, 1),
        (18.8, -135, -16, 5.4, 2.8, 2), (19.4, -45, -18, 5.2, 2.8, 1), (20.2, 175, -20, 4.8, 2.6, 2),
        (20.8, 95, -22, 4.6, 2.5, 3), (21.6, -120, -30, 4.0, 2.3, 2), (22.2, 10, -34, 3.8, 2.2, 1),
        (23.6, -80, -48, 3.0, 1.8, 2),
    ]
    for (z, yaw, tilt, L, W, ci) in leaves:
        m, mh = leaf_cols[ci]
        tx = 0.02 * (z - 4.0) if z < 17 else 0.3
        with b.frame(T(tx, 0.05, z) @ RZ(yaw) @ RY(tilt) @ T(L * 0.45, 0, 0)):
            b.vell(0, 0, 0, L * 0.55, W * 0.52, 0.24, cm(m, 0.86, 0.1), V)
            b.vell(0.04 * L, 0, 0.12, L * 0.3, W * 0.26, 0.14, cm(mh, 0.86, 0.1), V)
            b.box((-L * 0.42, -0.1, 0.16), (L * 0.36, 0.1, 0.3), cm(mh, 0.84, 0.1))


@item("小盆栽")
def _it_small_plant(c):
    """Small desk plant: butter-cream pot with pink band, two leaves, 6-petal pink flower + bud."""
    b = c.boxes()
    pot = "#F3D2A8"
    pot_hi = K.lighten(pot, 0.35)
    stem = cm("#7FA37A", 0.86, 0.1)
    green = cm("#7FB78A", 0.86, 0.1)
    green_h = cm("#A2D0A6", 0.86, 0.1)
    V = 0.12
    b.vlathe(0, 0, [(0.0, 1.02), (0.1, 1.16), (0.28, 1.16), (0.42, 0.98), (1.38, 1.2), (1.55, 1.42),
                    (2.0, 1.42), (2.12, 1.24)], cm(pot, 0.8, 0.16), V)
    b.vring(0, 0, 0.78, 1.12, 1.2, rx_in=1.0, mat=cm("#F7C8DA", 0.82, 0.12), v=V)
    b.vring(0, 0, 1.98, 2.14, 1.47, rx_in=1.24, mat=cm(pot_hi, 0.8, 0.16), v=V)
    b.vdisc(0, 0, 2.04, 2.14, 1.14, mat=cm("#6B4E3D", 0.9, 0.06), v=V)
    # stem + leaves
    b.vdisc(0, 0, 2.14, 2.78, 0.17, mat=stem, v=0.08)
    b.vdisc(0.06, 0, 2.78, 3.6, 0.15, mat=stem, v=0.08)
    for (z, yaw, tilt, L, W, m, mh) in [(2.72, 168, 26, 1.9, 0.95, green, green_h), (2.86, 12, 24, 1.7, 0.85, green_h, green)]:
        with b.frame(T(0.02, 0, z) @ RZ(yaw) @ RY(tilt) @ T(L * 0.45, 0, 0)):
            b.vell(0, 0, 0, L * 0.55, W * 0.52, 0.13, m, 0.1)
            b.box((-L * 0.42, -0.06, 0.09), (L * 0.36, 0.06, 0.17), mh)
    # 6-petal flower facing the viewer, tilted up
    pink = cm("#F7A8B8", 0.86, 0.1)
    pink_hi = cm("#FBC4D0", 0.86, 0.1)
    with b.frame(T(0.1, -0.02, 4.5) @ RX(28)):
        for i in range(6):
            with b.frame(RZ(i * 60) @ T(0.62, 0, 0.1) @ RY(-16)):
                b.vell(0, 0, 0, 0.55, 0.38, 0.14, pink if i % 2 == 0 else pink_hi, 0.1)
        b.vell(0, 0, 0.17, 0.42, 0.42, 0.3, cm("#FFD37E", 0.7, 0.2), 0.08)
        b.vell(0, 0, 0.4, 0.2, 0.2, 0.12, cm("#FFE9AE", 0.7, 0.2), 0.08)
    # side bud
    b.vdisc(-0.52, 0.12, 2.14, 3.55, 0.11, mat=stem, v=0.08)
    b.vell(-0.52, 0.12, 3.42, 0.22, 0.22, 0.18, green, 0.1)
    b.vell(-0.52, 0.12, 3.74, 0.32, 0.32, 0.44, pink, 0.1)
    b.vell(-0.58, 0.02, 3.86, 0.12, 0.1, 0.18, pink_hi, 0.08)


@item("地毯")
def _it_rug(c):
    """Runner rug 21.7 x ~85: cream ground, sage border + inner line, diamond & flower motifs,
    fringe tassels at both ends."""
    b = c.boxes()
    rng = random.Random(31)
    base = cm("#F3E3C8", 0.95, 0.04)
    sage = cm("#BFD8C6", 0.94, 0.05)
    sage_d = cm("#9FBFAB", 0.94, 0.05)
    line = cm("#E7D0AE", 0.94, 0.05)
    pink = cm("#F5B4C6", 0.94, 0.05)
    pink_d = cm("#EE9FB5", 0.94, 0.05)
    blue = cm("#A9CDEC", 0.94, 0.05)
    butter = cm("#F7DC9A", 0.94, 0.05)
    mint = cm("#A9DCC6", 0.94, 0.05)
    lilac = cm("#CDBFEA", 0.94, 0.05)
    HALF_L = 42.1
    b.vrrect(0, 0, 0.0, 0.34, 21.7, HALF_L * 2, 1.3, base, v=0.5)
    # border bands (z 0.30..0.42)
    for sy in (-1, 1):
        y0, y1 = sorted((sy * 40.55, sy * 41.85))
        b.box((-9.85, y0, 0.3), (9.85, y1, 0.42), sage)
        y0, y1 = sorted((sy * 40.25, sy * 40.55))
        b.box((-9.1, y0, 0.3), (9.1, y1, 0.43), sage_d)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 9.1, sx * 10.4))
        b.box((x0, -40.55, 0.3), (x1, 40.55, 0.42), sage)
        x0, x1 = sorted((sx * 8.8, sx * 9.1))
        b.box((x0, -40.25, 0.3), (x1, 40.25, 0.43), sage_d)
    # thin inner accent line
    for sy in (-1, 1):
        y0, y1 = sorted((sy * 39.72, sy * 39.98))
        b.box((-8.8, y0, 0.3), (8.8, y1, 0.43), line)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 8.52, sx * 8.8))
        b.box((x0, -39.72, 0.3), (x1, 39.72, 0.43), line)

    def diamond(yc, cell, col, core=None):
        widths = [1, 3, 5, 7, 5, 3, 1]
        for ri, wd_ in enumerate(widths):
            y0 = yc + (3 - ri) * cell
            b.box((-wd_ * cell * 0.5, y0, 0.36), (wd_ * cell * 0.5, y0 + cell, 0.46), col)
        if core is not None:
            for ri, wd_ in enumerate([1, 3, 1]):
                y0 = yc + (1 - ri) * cell
                b.box((-wd_ * cell * 0.5, y0, 0.46), (wd_ * cell * 0.5, y0 + cell, 0.475), core)

    def flower(yc, cell, petal, centre):
        pat = [".X.X.", "XXXXX", ".XYX.", "XXXXX", ".X.X."]
        for ri, row in enumerate(pat):
            y0 = yc + (2 - ri) * cell
            for ci, ch in enumerate(row):
                if ch == ".":
                    continue
                x0 = -2.5 * cell + ci * cell
                b.box((x0, y0, 0.38), (x0 + cell, y0 + cell, 0.46 if ch == "Y" else 0.45),
                      centre if ch == "Y" else petal)

    def dot(yc, r_, col):
        b.vdisc(0, yc, 0.38, 0.46, r_, mat=col, v=0.35)

    ys = [-33.0, -23.5, -14.0, -4.5, 4.5, 14.0, 23.5, 33.0]
    for i, yc in enumerate(ys):
        if i % 2 == 0:
            diamond(yc, 0.62, pink, pink_d if False else butter)
        else:
            flower(yc, 0.86, blue, butter)
    for yc in [-28.25, -18.75, -9.25, 0.0, 9.25, 18.75, 28.25]:
        dot(yc, 0.62, mint)
    for yc in [-37.7, 37.7]:
        diamond(yc, 0.36, lilac)
    for sx in (-1, 1):
        for yc in (-30.0, -10.0, 10.0, 30.0):
            b.box((sx * 6.1 - 0.45, yc - 0.45, 0.36), (sx * 6.1 + 0.45, yc + 0.45, 0.45), pink_d if sx > 0 else lilac)
    # fringe tassels
    fr = cm("#EAD6B4", 0.92, 0.05)
    for sy in (-1, 1):
        for k in range(12):
            x0 = -10.0 + k * 1.82
            y0, y1 = sorted((sy * (HALF_L + 0.02), sy * (HALF_L + 0.95)))
            b.box((x0, y0, 0.02), (x0 + 0.5, y1, 0.2), fr)


@item("坐垫")
def _it_floor_cushion(c):
    """Plump tufted floor cushion (pink) with lighter dome, centre button, corner tassels."""
    b = c.boxes()
    base = "#F7B8CC"
    hi = K.lighten(base, 0.42)
    deep = K.darken(base, 0.36)
    tie = cm(CURTAIN_TIE, 0.88, 0.08)
    tie_hi = cm(K.lighten(CURTAIN_TIE, 0.3), 0.88, 0.08)
    b.vpillow(0, 0, 0.0, 1.42, 7.1, 7.1, 2.3, cm(base, 0.88, 0.08), v=0.22, p=3.4)
    b.vpillow(0, 0, 0.9, 1.52, 5.7, 5.7, 1.75, cm(hi, 0.9, 0.06), v=0.22, p=2.6)
    b.vell(0, 0, 1.5, 0.44, 0.44, 0.18, cm(deep, 0.86, 0.1), 0.14)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.vell(sx * 1.55, sy * 1.55, 1.44, 0.17, 0.17, 0.09, cm(deep, 0.86, 0.1), 0.1)
            with b.frame(T(sx * 2.72, sy * 2.72, 0.66) @ RZ(45 if sx * sy > 0 else -45)):
                b.box((0.0, -0.11, -0.11), (0.64, 0.11, 0.11), tie)
                b.box((0.56, -0.2, -0.2), (0.72, 0.2, 0.2), tie_hi)
                b.vell(0.94, 0, 0, 0.34, 0.34, 0.36, tie, 0.14)
                b.vell(1.02, 0, 0, 0.22, 0.26, 0.26, tie_hi, 0.12)


@item("毛绒熊")
def _it_plush_bear(c):
    """Sitting plush teddy: voxel ellipsoid body/head/limbs, cream muzzle & belly, bead eyes
    with glints, inner ears, foot pads with toe beans, pink neck bow."""
    b = c.boxes()
    tan = cm("#D9A878", 0.94, 0.03)
    tan_hi = cm("#E7BE93", 0.94, 0.03)
    cream = cm("#FFF0DC", 0.94, 0.03)
    dark = cm("#3B2C28", 0.55, 0.22)
    white = cm("#FFFFFF", 0.4, 0.3)
    pink = cm("#F29BBE", 0.88, 0.06)
    pink_hi = cm("#F8BDD4", 0.88, 0.06)
    blush = cm("#EE9C90", 0.92, 0.04)
    inner = cm("#F7D9B8", 0.92, 0.04)
    V = 0.2
    # torso + belly patch + heart
    b.vell(0, 0.15, 2.55, 2.25, 1.95, 2.55, tan, V)
    b.vell(0, -1.22, 2.5, 1.38, 0.8, 1.78, cream, V)
    pixel_art(b, HEART4, {"X": pink}, -0.44, 2.94, -2.07, 0.22, thick=0.1)
    # tail
    b.vell(0, 2.05, 1.15, 0.5, 0.5, 0.5, tan_hi, 0.18)
    # head + lighter crown
    b.vell(0, -0.2, 6.55, 2.08, 1.88, 1.85, tan, V)
    b.vell(0, -0.05, 7.55, 1.55, 1.4, 0.95, tan_hi, V)
    # ears
    for sx in (-1, 1):
        b.vell(sx * 1.48, -0.15, 8.1, 0.8, 0.56, 0.78, tan, V)
        b.vell(sx * 1.48, -0.58, 8.08, 0.44, 0.22, 0.46, inner, 0.14)
    # muzzle + nose + mouth + blush + eyes
    b.vell(0, -1.72, 6.05, 0.98, 0.62, 0.72, cream, V)
    b.vell(0, -2.2, 6.3, 0.32, 0.22, 0.24, dark, 0.12)
    b.box((-0.05, -2.34, 5.84), (0.05, -2.24, 6.02), dark)
    b.box((-0.3, -2.32, 5.74), (-0.07, -2.24, 5.84), dark)
    b.box((0.07, -2.32, 5.74), (0.3, -2.24, 5.84), dark)
    for sx in (-1, 1):
        b.vell(sx * 1.32, -1.62, 6.1, 0.36, 0.14, 0.24, blush, 0.12)
        b.vell(sx * 0.84, -1.8, 6.95, 0.25, 0.22, 0.28, dark, 0.12)
        b.vell(sx * 0.9, -1.99, 7.05, 0.085, 0.06, 0.085, white, 0.08)
    # arms (tilted slightly outward) with paw pads
    for sx in (-1, 1):
        with b.frame(T(sx * 1.98, -0.3, 4.25) @ RY(sx * -13)):
            b.vell(0, 0, -0.72, 0.74, 0.82, 1.4, tan, V)
            b.vell(0, -0.6, -1.5, 0.44, 0.22, 0.44, cream, 0.14)
            for tx in (-0.22, 0.0, 0.22):
                b.vell(tx, -0.66, -1.05, 0.13, 0.1, 0.14, pink, 0.1)
    # legs / feet + pads + toe beans
    for sx in (-1, 1):
        b.vell(sx * 1.28, -1.25, 0.8, 1.0, 1.58, 0.84, tan, V)
        b.vell(sx * 1.28, -2.62, 0.78, 0.64, 0.26, 0.5, cream, 0.14)
        for dx in (-0.32, 0.0, 0.32):
            b.vell(sx * 1.28 + dx, -2.82, 1.1, 0.14, 0.1, 0.15, pink, 0.1)
    # neck bow on the chest (under the chin) with ribbon tails
    for sx in (-1, 1):
        b.vell(sx * 0.56, -1.5, 4.16, 0.52, 0.26, 0.36, pink, 0.14)
        b.vell(sx * 0.68, -1.72, 4.24, 0.18, 0.1, 0.15, pink_hi, 0.1)
        x0, x1 = sorted((sx * 0.3, sx * 0.56))
        b.box((x0, -1.76, 3.25), (x1, -1.6, 3.95), pink if sx > 0 else pink_hi)
    b.vell(0, -1.66, 4.16, 0.25, 0.2, 0.27, pink_hi, 0.12)


# ----------------------------------------------------------------------------
# C. wall decor  (built facing -Y, bbox centred on the origin by finish())
# ----------------------------------------------------------------------------
@item("一体机", anchor="center", tex=("screen_welcome.png",), view="flat")
def _it_screen(c):
    """Wall-mounted smart screen: charcoal bezel, welcome texture, camera dot, 3 colour magnets,
    wooden stylus tray with stylus & eraser, sticky note on the bezel."""
    b = c.boxes()
    charcoal = cm(CHARCOAL, 0.62, 0.24)
    bezel = cm("#46414F", 0.6, 0.26)
    bezel_hi = cm("#5E586C", 0.55, 0.3)
    shadow = cm("#1F1C24", 0.7, 0.14)
    wood_m = cm(WOOD_M, 0.72, 0.2)
    wood_hi = cm("#E8C89A", 0.7, 0.2)
    wood_d = cm(WOOD_D, 0.76, 0.16)
    # ---- body + bezel
    b.box((-16.9, -0.30, -10.3), (16.9, 0.95, 10.3), charcoal)
    b.box((-16.9, -0.66, -10.3), (-16.15, -0.30, 10.3), bezel)
    b.box((16.15, -0.66, -10.3), (16.9, -0.30, 10.3), bezel)
    b.box((-16.15, -0.66, 9.65), (16.15, -0.30, 10.3), bezel)
    b.box((-16.15, -0.66, -10.3), (16.15, -0.30, -9.65), bezel)
    # rim highlights
    b.box((-16.9, -0.70, 10.1), (16.9, -0.66, 10.3), bezel_hi)
    b.box((-16.9, -0.70, -10.3), (-16.6, -0.66, 10.1), bezel_hi)
    b.box((16.6, -0.70, -10.3), (16.9, -0.66, 10.1), bezel_hi)
    # inner shadow lip around the screen
    b.box((-16.16, -0.64, -9.66), (-16.0, -0.30, 9.66), shadow)
    b.box((16.0, -0.64, -9.66), (16.16, -0.30, 9.66), shadow)
    b.box((-16.0, -0.64, 9.5), (16.0, -0.30, 9.66), shadow)
    b.box((-16.0, -0.64, -9.66), (16.0, -0.30, -9.5), shadow)
    # screen
    c.plane("屏幕", "-Y", (0.0, -0.70, 0.0), 32.0, 19.0, tmat("screen_welcome", "screen_welcome.png", emit=1.0, rough=0.6))
    # camera dot + glint
    with b.frame(T(0, -0.66, 9.98) @ RX(90)):
        b.vdisc(0, 0, 0.0, 0.05, 0.18, mat=cm("#232029", 0.4, 0.3), v=0.08)
        b.vdisc(0.06, 0.05, 0.05, 0.08, 0.07, mat=cm("#6E8FBF", 0.4, 0.3), v=0.06)
    # 3 colour magnets on the bottom bezel
    for (mx, col, col2) in [(-13.8, "#E57373", "#F4A6A0"), (-12.3, "#64B5F6", "#A8D3FA"), (-10.8, "#FFD54F", "#FFE9A6")]:
        with b.frame(T(mx, -0.66, -9.98) @ RX(90)):
            b.vdisc(0, 0, 0.0, 0.12, 0.36, mat=cm(col, 0.6, 0.24), v=0.1)
            b.vdisc(-0.08 if mx < -11 else 0.08, 0.08, 0.12, 0.16, 0.16, mat=cm(col2, 0.55, 0.28), v=0.08)
    # brand dashes (bottom-right bezel)
    for (dx0, dx1) in [(12.4, 13.3), (13.55, 14.15), (14.4, 14.85)]:
        b.box((dx0, -0.68, -10.05), (dx1, -0.66, -9.92), cm("#B8B2C2", 0.6, 0.2))
    # sticky note on the right bezel
    b.box((15.15, -0.70, 3.1), (15.88, -0.66, 3.95), cm("#F9E2A2", 0.9, 0.06))
    b.box((15.15, -0.705, 3.7), (15.88, -0.70, 3.95), cm("#F3D488", 0.9, 0.06))
    b.box((15.3, -0.71, 3.38), (15.75, -0.70, 3.44), cm("#C9A25E", 0.9, 0.06))
    b.box((15.3, -0.71, 3.24), (15.65, -0.70, 3.3), cm("#C9A25E", 0.9, 0.06))
    # ---- wooden tool ledge
    b.box((-16.2, -1.15, -11.0), (16.2, 0.4, -10.3), wood_m, faces={"+z": wood_hi})
    b.box((-16.2, -1.18, -11.0), (16.2, -1.12, -10.62), wood_d)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 16.2, sx * 16.45))
        b.box((x0, -1.05, -11.0), (x1, 0.2, -10.3), wood_hi)
    # stylus
    b.box((6.2, -0.95, -10.78), (11.2, -0.72, -10.52), cm("#FFF8F0", 0.6, 0.24))
    b.box((5.8, -0.92, -10.75), (6.2, -0.75, -10.55), cm("#F2A0A8", 0.7, 0.18))
    b.box((11.2, -0.92, -10.75), (11.6, -0.75, -10.55), cm("#B8B2C2", 0.5, 0.3))
    for gx in (6.95, 7.25):
        b.box((gx, -0.965, -10.79), (gx + 0.12, -0.95, -10.51), cm("#E5DCD0", 0.6, 0.2))
    # eraser (white body + mint band + grey felt)
    b.box((-6.95, -1.08, -11.0), (-4.85, -0.32, -10.68), cm("#8E8A84", 0.9, 0.06))
    b.box((-6.9, -1.04, -10.68), (-4.9, -0.36, -10.42), cm("#FFF8F0", 0.8, 0.12))
    b.box((-6.55, -1.045, -10.68), (-5.25, -1.035, -10.42), cm("#A9DCC6", 0.8, 0.12))
    b.box((-6.9, -1.045, -10.5), (-4.9, -1.035, -10.42), cm("#E5DCD0", 0.8, 0.12))


@item("黑板", anchor="center", tex=("board_left.png",), view="flat")
def _it_blackboard(c):
    """Blackboard: layered wooden frame with corner blocks & brass rivets, board texture
    (recessed behind a dark inner lip), chalk tray with chalk, eraser and a chalk box."""
    b = c.boxes()
    wm = cm(WOOD_M, 0.76, 0.18)
    wl = cm(WOOD_L, 0.74, 0.18)
    whi = cm("#DDB586", 0.72, 0.2)
    wd = cm(WOOD_D, 0.78, 0.16)
    wdd = cm("#A97C52", 0.8, 0.14)
    brass_hi = br(hi=True)
    # back plate + frame
    b.box((-14.2, 0.1, 1.6), (14.2, 0.45, 20.75), wd)
    b.box((-14.9, -0.45, 0.72), (14.9, 0.45, 1.68), wm)          # bottom rail
    b.box((-14.9, -0.45, 20.65), (14.9, 0.45, 21.55), wm)        # top rail
    b.box((-14.9, -0.45, 1.68), (-14.06, 0.45, 20.65), wm)       # left rail
    b.box((14.06, -0.45, 1.68), (14.9, 0.45, 20.65), wm)         # right rail
    # outer beads
    b.box((-14.9, -0.52, 21.32), (14.9, -0.45, 21.55), wl)
    b.box((-14.9, -0.52, 0.72), (14.9, -0.45, 0.95), wl)
    b.box((-14.9, -0.52, 0.95), (-14.67, -0.45, 21.32), wl)
    b.box((14.67, -0.52, 0.95), (14.9, -0.45, 21.32), wl)
    # front face highlight strips (top of bottom rail / outer)
    b.box((-14.06, -0.50, 1.52), (14.06, -0.45, 1.68), whi)
    b.box((-14.06, -0.50, 20.65), (14.06, -0.45, 20.81), whi)
    # inner dark lip (recessed board look)
    b.box((-14.06, -0.58, 20.45), (14.06, 0.05, 20.65), wdd)
    b.box((-14.06, -0.58, 1.68), (14.06, 0.05, 1.88), wdd)
    b.box((-14.06, -0.58, 1.88), (-13.86, 0.05, 20.45), wdd)
    b.box((13.86, -0.58, 1.88), (14.06, 0.05, 20.45), wdd)
    # board texture plane
    c.plane("板面", "-Y", (0.0, -0.40, 11.15), 28.0, 19.0, tmat("board_left", "board_left.png", emit=0.0, rough=0.86))
    # corner blocks + brass rivets
    for sx in (-1, 1):
        for (z0, z1) in [(0.72, 2.22), (20.05, 21.55)]:
            x0, x1 = sorted((sx * 13.4, sx * 14.9))
            b.box((x0, -0.60, z0), (x1, 0.05, z1), wd)
            b.box((x0 + 0.0, -0.64, z0 + 0.0), (x1, -0.60, z0 + 0.2) if z0 < 10 else (x1, -0.60, z1), whi)
            with b.frame(T(sx * 14.15, -0.60, (z0 + z1) * 0.5) @ RX(90)):
                b.vdisc(0, 0, 0.0, 0.1, 0.28, mat=brass_hi, v=0.1)
    # chalk tray
    b.box((-14.5, -1.15, 0.0), (14.5, 0.45, 0.28), wl)
    b.box((-14.5, -1.15, 0.28), (14.5, -0.98, 0.7), wl)
    b.box((-14.5, -1.18, 0.62), (14.5, -0.98, 0.74), whi)
    b.box((-14.5, -0.98, 0.28), (14.5, -0.3, 0.36), wd)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 14.5, sx * 14.66))
        b.box((x0, -1.15, 0.0), (x1, 0.45, 0.8), wm)
    # chalk sticks
    for (cx0, cx1, col) in [(-6.6, -4.6, "#F7F3EA"), (-3.8, -2.0, "#F7C8DA"), (-1.3, 0.5, "#F9E2A2")]:
        b.box((cx0, -0.86, 0.5), (cx1, -0.5, 0.82), cm(col, 0.92, 0.04))
        b.box((cx1 - 0.18, -0.86, 0.5), (cx1, -0.5, 0.82), cm(K.darken(col, 0.1), 0.92, 0.04))
    # eraser
    b.box((8.2, -1.04, 0.54), (10.6, -0.42, 0.88), cm("#8A8580", 0.94, 0.04))
    b.box((8.2, -1.04, 0.86), (10.6, -0.42, 1.32), cm("#C99B6D", 0.78, 0.16))
    b.box((8.85, -0.9, 1.32), (9.95, -0.56, 1.5), cm("#DCB484", 0.76, 0.18))
    b.box((8.2, -1.08, 0.62), (10.6, -0.42, 0.74), cm("#6E6A66", 0.94, 0.04))
    # chalk box
    b.box((-10.7, -1.04, 0.4), (-8.7, -0.36, 0.98), cm("#A9CDEC", 0.82, 0.12))
    b.box((-10.76, -1.07, 0.9), (-8.64, -0.33, 1.06), cm("#C4DDF2", 0.82, 0.12))
    b.box((-10.2, -1.07, 0.56), (-9.2, -1.04, 0.84), cm("#FFF8EA", 0.88, 0.06))
    b.box((-10.05, -1.085, 0.7), (-9.35, -1.07, 0.78), cm("#6E8FBF", 0.8, 0.1))


@item("挂钟", anchor="center", view="flat")
def _it_clock(c):
    """Full 3-D voxel wall clock (no texture): wooden bezel + brass inner ring, cream dial,
    60 minute ticks, 12 hour bars, hands at 10:10 + pink second hand, brass cap."""
    b = c.boxes()
    wood = cm("#C99B6D", 0.74, 0.18)
    wood_hi = cm("#DDB586", 0.7, 0.2)
    wood_hi2 = cm("#EBCB9B", 0.68, 0.2)
    wood_dark = cm("#A97C52", 0.78, 0.16)
    cream = cm("#FFF8EA", 0.72, 0.18)
    ink = cm("#5A4436", 0.6, 0.22)
    tick = cm("#C9B79E", 0.7, 0.18)
    brass = br()
    brass_hi = br(hi=True)
    V = 0.14
    with b.frame(T(0, 0, 0) @ RX(90)):
        # backing + bezel rings
        b.vdisc(0, 0, 0.0, 0.32, 2.95, mat=wood_dark, v=V)
        b.vring(0, 0, 0.30, 0.58, 3.16, rx_in=2.54, mat=wood, v=V)
        b.vring(0, 0, 0.58, 0.86, 3.08, rx_in=2.54, mat=wood_hi, v=V)
        b.vring(0, 0, 0.86, 1.04, 2.82, rx_in=2.54, mat=wood_hi2, v=V)
        b.vring(0, 0, 0.30, 0.54, 2.64, rx_in=2.52, mat=brass, v=0.12)
        b.vring(0, 0, 0.44, 0.52, 2.64, rx_in=2.56, mat=brass_hi, v=0.1)
        # dial + chapter ring line
        b.vdisc(0, 0, 0.32, 0.44, 2.52, mat=cream, v=0.12)
        b.vring(0, 0, 0.44, 0.47, 2.38, rx_in=2.3, mat=cm("#E6DAC2", 0.76, 0.14), v=0.1)
        # 60 minute ticks
        for m in range(60):
            if m % 5 == 0:
                continue
            with b.frame(RZ(-m * 6.0) @ T(0, 2.14, 0)):
                b.box((-0.065, -0.09, 0.44), (0.065, 0.09, 0.49), tick)
        # 12 hour markers
        for m in range(12):
            with b.frame(RZ(-m * 30.0) @ T(0, 2.02, 0)):
                if m % 3 == 0:
                    b.box((-0.19, -0.42, 0.44), (0.19, 0.42, 0.52), ink)
                    b.box((-0.08, -0.34, 0.52), (0.08, 0.34, 0.55), brass)
                else:
                    b.box((-0.14, -0.32, 0.44), (0.14, 0.32, 0.51), ink)
        # hands: hour at 10 (305°), minute at 2 (60°), second at 190°
        with b.frame(RZ(-305.0)):
            b.box((-0.16, -0.25, 0.46), (0.16, 1.15, 0.58), ink)
            b.vell(0, 1.2, 0.52, 0.2, 0.2, 0.06, ink, 0.1)
            b.box((-0.06, 0.1, 0.58), (0.06, 1.0, 0.6), cm("#7A6350", 0.6, 0.2))
        with b.frame(RZ(-60.0)):
            b.box((-0.115, -0.35, 0.58), (0.115, 1.85, 0.69), ink)
            b.vell(0, 1.9, 0.635, 0.16, 0.16, 0.055, ink, 0.1)
            b.box((-0.045, -0.1, 0.69), (0.045, 1.65, 0.71), cm("#7A6350", 0.6, 0.2))
        with b.frame(RZ(-190.0)):
            b.box((-0.05, -0.55, 0.70), (0.05, 2.1, 0.76), cm("#E57373", 0.5, 0.24))
            b.vell(0, -0.6, 0.73, 0.16, 0.16, 0.04, cm("#E57373", 0.5, 0.24), 0.1)
        # centre cap
        b.vdisc(0, 0, 0.44, 0.84, 0.34, mat=brass, v=0.1)
        b.vdisc(0, 0, 0.84, 0.92, 0.17, mat=brass_hi, v=0.08)


@item("喇叭", anchor="center", view="flat")
def _it_speaker(c):
    """Retro pastel wall speaker: rounded cream cabinet, walnut baffle, woofer + tweeter
    (ring / cone / cream dust cap), bass port, brass plaque, green power LED, wall bracket."""
    b = c.boxes()
    cream = cm("#F3EAD9", 0.78, 0.16)
    cream_d = cm("#E4D5BC", 0.8, 0.14)
    cream_hi = cm("#FBF3E4", 0.76, 0.18)
    baffle = cm("#C99B6D", 0.74, 0.18)
    foam = cm("#E9D8BE", 0.86, 0.08)
    cone = cm("#8E6B4B", 0.82, 0.12)
    cone2 = cm("#A9805C", 0.8, 0.14)
    cap = cm("#F3E3C8", 0.7, 0.2)
    cap_hi = cm("#FFF9EC", 0.6, 0.24)
    dark = cm("#3B2E28", 0.8, 0.1)
    brass = br()
    brass_hi = br(hi=True)
    V = 0.22
    with b.frame(T(0, 0, 0) @ RX(90)):
        # cabinet layers (local z = depth toward viewer = world -y)
        b.vrrect(0, 0, 0.0, 0.30, 4.0, 3.8, 0.85, cream_d, v=0.24)
        b.vrrect(0, 0, 0.30, 0.78, 4.16, 3.96, 0.85, cream, v=0.24)
        b.vrrect(0, 0, 0.78, 0.98, 4.08, 3.88, 0.85, cream_hi, v=0.24)
        b.vrrect(0, 0, 0.98, 1.06, 3.86, 3.66, 0.72, cream_d, v=0.24)
        b.vrrect(0, 0, 1.04, 1.12, 3.52, 3.32, 0.62, baffle, v=0.24)
        # woofer
        wx, wy = -0.42, -0.3
        b.vring(wx, wy, 1.10, 1.22, 1.17, rx_in=0.93, mat=foam, v=0.12)
        b.vdisc(wx, wy, 1.10, 1.24, 0.95, mat=cone, v=0.12)
        b.vring(wx, wy, 1.24, 1.28, 0.63, rx_in=0.43, mat=cone2, v=0.12)
        b.vell(wx, wy, 1.24, 0.43, 0.43, 0.22, cap, v=0.14)
        b.vell(wx - 0.1, wy + 0.1, 1.44, 0.12, 0.1, 0.08, cap_hi, 0.08)
        # tweeter
        tx, ty = 0.92, 0.8
        b.vring(tx, ty, 1.10, 1.2, 0.62, rx_in=0.46, mat=foam, v=0.1)
        b.vell(tx, ty, 1.12, 0.46, 0.46, 0.2, cap, v=0.12)
        b.vell(tx - 0.1, ty + 0.1, 1.3, 0.1, 0.09, 0.06, cap_hi, 0.08)
        # bass port
        b.vring(0.92, -0.95, 1.10, 1.16, 0.36, rx_in=0.24, mat=cone2, v=0.1)
        b.vdisc(0.92, -0.95, 1.10, 1.14, 0.24, mat=dark, v=0.1)
        # power LED
        b.vdisc(-1.58, 1.56, 1.12, 1.18, 0.12, mat=emat("#7FD3A0", 1.6), v=0.08)
    # brass name plaque + volume knob (world coords: front of baffle at y = -1.12)
    b.box((-1.62, -1.15, -1.52), (-0.72, -1.11, -1.28), brass)
    b.box((-1.58, -1.165, -1.36), (-1.05, -1.15, -1.34), brass_hi)
    b.box((-1.58, -1.165, -1.44), (-1.2, -1.15, -1.42), cmat(BRASS_DK, 0.4, 0.4, 0.5))
    with b.frame(T(1.5, -1.14, -1.52) @ RX(90)):
        b.vdisc(0, 0, 0.0, 0.2, 0.3, mat=brass, v=0.1)
        b.vdisc(0, 0, 0.2, 0.26, 0.1, mat=brass_hi, v=0.08)
    # wall bracket behind
    b.box((-0.9, 0.0, -0.35), (0.9, 0.55, 0.95), cm("#C9B9A2", 0.82, 0.12))
    b.box((-0.9, 0.5, -0.35), (0.9, 0.6, 0.95), cm("#B3A48D", 0.82, 0.12))


@item("板报", anchor="center", tex=("bulletin_board.png",), view="flat")
def _it_bulletin(c):
    """Class bulletin board: walnut frame with corner blocks & brass tacks, cork board texture,
    3-D pinned notes overlapping the frame."""
    b = c.boxes()
    wm = cm(WOOD_M, 0.76, 0.18)
    wl = cm(WOOD_L, 0.74, 0.18)
    whi = cm("#DDB586", 0.72, 0.2)
    wd = cm(WOOD_D, 0.78, 0.16)
    cork = cm("#C79E70", 0.9, 0.06)
    brass_hi = br(hi=True)
    red = cm("#E57373", 0.55, 0.24)
    # back board + frame
    b.box((-48.9, 0.06, -19.95), (48.9, 0.8, 19.95), cork)
    b.box((-49.3, -0.45, 19.2), (49.3, 0.5, 20.55), wm)
    b.box((-49.3, -0.45, -20.55), (49.3, 0.5, -19.2), wm)
    b.box((-49.3, -0.45, -19.2), (-47.9, 0.5, 19.2), wm)
    b.box((47.9, -0.45, -19.2), (49.3, 0.5, 19.2), wm)
    # outer highlight beads
    b.box((-49.3, -0.52, 20.3), (49.3, -0.45, 20.55), wl)
    b.box((-49.3, -0.52, -20.55), (49.3, -0.45, -20.3), wl)
    b.box((-49.3, -0.52, -20.3), (-49.05, -0.45, 20.3), wl)
    b.box((49.05, -0.52, -20.3), (49.3, -0.45, 20.3), wl)
    # inner dark lip
    b.box((-48.0, -0.5, 19.02), (48.0, 0.1, 19.2), wd)
    b.box((-48.0, -0.5, -19.2), (48.0, 0.1, -19.02), wd)
    b.box((-48.0, -0.5, -19.02), (-47.82, 0.1, 19.02), wd)
    b.box((47.82, -0.5, -19.02), (48.0, 0.1, 19.02), wd)
    # texture plane
    c.plane("版面", "-Y", (0.0, -0.06, 0.0), 96.0, 38.4, tmat("bulletin_board", "bulletin_board.png", emit=0.0, rough=0.84))
    # corner blocks + brass tacks
    for sx in (-1, 1):
        for sz in (-1, 1):
            x0, x1 = sorted((sx * 47.3, sx * 49.3))
            z0, z1 = sorted((sz * 18.55, sz * 20.55))
            b.box((x0, -0.6, z0), (x1, 0.05, z1), wd)
            b.box((x0 + 0.1, -0.64, z0 + 0.1), (x1 - 0.1, -0.6, z0 + 0.28) if sz > 0 else (x1 - 0.1, -0.6, z1), wl)
            with b.frame(T(sx * 48.3, -0.6, sz * 19.55) @ RX(90)):
                b.vdisc(0, 0, 0.0, 0.12, 0.3, mat=brass_hi, v=0.1)

    def note(cx, cz, w, h, col, tilt, lines, pin_col):
        cm_a = cm(col, 0.9, 0.06)
        with b.frame(T(cx, -0.14, cz) @ RY(tilt)):
            b.box((-w / 2, -0.08, -h / 2), (w / 2, 0.0, h / 2), cm_a)
            b.box((-w / 2, -0.095, h / 2 - 0.5), (w / 2, -0.08, h / 2), cm(K.darken(col, 0.12), 0.9, 0.06))
            for i in range(lines):
                lw = w * (0.72 if i % 2 == 0 else 0.5)
                zz = h / 2 - 0.95 - i * 0.55
                b.box((-w / 2 + 0.45, -0.105, zz - 0.17), (-w / 2 + 0.45 + lw, -0.08, zz), cm(K.darken(col, 0.32), 0.9, 0.06))
            with b.frame(T(0, -0.095, h / 2 - 0.42) @ RX(90)):
                b.vdisc(0, 0, 0.0, 0.14, 0.3, mat=pin_col, v=0.1)
                b.vdisc(0.08, 0.08, 0.14, 0.17, 0.09, mat=cm("#FFD9D6", 0.5, 0.24), v=0.08)
    note(-42.6, -17.5, 5.6, 4.4, "#FBD6E4", -6.0, 4, red)
    note(44.4, 18.0, 4.8, 4.0, "#FBE7B8", 5.0, 3, brass_hi)
    note(-22.0, 19.4, 4.2, 3.4, "#CFE6DA", 3.0, 2, red)


@item("彩旗", anchor="center", view="flat")
def _it_pennants(c):
    """Pastel bunting: 3 sagging swags of rope, 24 triangular pennants with dots/stripes."""
    b = c.boxes()
    rng = random.Random(41)
    rope = cm("#8A6E52", 0.9, 0.05)
    brass = br()
    cols = ["#F7B8CC", "#A9DCC6", "#F9E2A2", "#A9CDEC", "#D2C3EE", "#FBC7AE"]
    cream = cm("#FFF6E4", 0.9, 0.05)
    anchors = [-49.4, -16.4667, 16.4667, 49.4]
    ztop, sag = 1.9, 2.5
    for s in range(3):
        xa, xb = anchors[s], anchors[s + 1]
        L = xb - xa
        zf = lambda x, xa=xa, xb=xb: ztop - sag * math.sin(math.pi * (x - xa) / (xb - xa))
        sway_line(b, -0.08, 0.08, xa, xb, zf, rope, 44, h=0.22)
        for k in range(8):
            gi = s * 8 + k
            t = (k + 0.5) / 8.0
            fx = xa + t * L
            fz = zf(fx)
            dzdx = -sag * math.pi / L * math.cos(math.pi * t)
            ang = math.degrees(math.atan2(dzdx, 1.0))
            col = cols[gi % 6]
            wtop = 2.9 + (gi * 7) % 3 * 0.1
            rh = 0.56
            nrows = 8
            with b.frame(T(fx, 0, fz) @ RY(ang)):
                b.box((-wtop / 2, -0.24, -0.06), (wtop / 2, -0.1, 0.16), rope)
                for r in range(nrows):
                    w = max(0.32, wtop * (1.0 - r / float(nrows)))
                    colmat = cm(col, 0.9, 0.06)
                    if r == nrows - 1:
                        colmat = cm(K.darken(col, 0.08), 0.9, 0.06)
                    b.box((-w / 2, -0.30, -(r + 1) * rh), (w / 2, -0.12, -r * rh), colmat)
                if gi % 4 == 0:
                    b.box((-0.3, -0.33, -2 * rh), (0.3, -0.30, -rh), cream)
                elif gi % 4 == 1:
                    w1 = wtop * 0.75
                    b.box((-w1 / 2, -0.33, -2 * rh), (w1 / 2, -0.30, -rh), cream)
    # anchor pins + end tassels
    for ax in anchors:
        b.box((ax - 0.3, 0.0, ztop - 0.3), (ax + 0.3, 0.08, ztop + 0.3), cm("#EAD6B4", 0.86, 0.08))
        b.vell(ax, -0.06, ztop, 0.3, 0.26, 0.3, brass, 0.12)
    tie = cm(CURTAIN_TIE, 0.88, 0.08)
    tie_hi = cm(K.lighten(CURTAIN_TIE, 0.28), 0.88, 0.08)
    for sx in (-1, 1):
        ex = sx * 49.4
        b.box((ex - 0.16, -0.16, ztop - 1.1), (ex + 0.16, 0.16, ztop - 0.1), tie)
        b.box((ex - 0.26, -0.26, ztop - 1.3), (ex + 0.26, 0.26, ztop - 1.05), tie_hi)
        b.vell(ex, 0, ztop - 1.65, 0.32, 0.32, 0.46, tie, 0.14)
        b.vell(ex, 0, ztop - 2.02, 0.24, 0.24, 0.24, tie_hi, 0.12)


@item("灯串", anchor="center", view="flat")
def _it_fairy_lights(c):
    """Warm fairy-light string: 3 sagging brown wires, brass sockets, 24 glowing bulbs."""
    b = c.boxes()
    wire = cm("#6B5A4E", 0.86, 0.08)
    socket = cmat("#C49A55", 0.5, 0.3, 0.35)
    socket_hi = cmat("#E0B86C", 0.45, 0.32, 0.35)
    glow = emat("#FFCE6C", 1.55)
    hi = cm("#FFF6DC", 0.4, 0.3)
    brass = br()
    anchors = [-47.2, -15.7333, 15.7333, 47.2]
    ztop, sag = 1.9, 2.3
    for s in range(3):
        xa, xb = anchors[s], anchors[s + 1]
        L = xb - xa
        zf = lambda x, xa=xa, xb=xb: ztop - sag * math.sin(math.pi * (x - xa) / (xb - xa))
        sway_line(b, -0.055, 0.055, xa, xb, zf, wire, 40, h=0.2)
        for k in range(8):
            gi = s * 8 + k
            t = (k + 0.5) / 8.0
            fx = xa + t * L
            fz = zf(fx)
            r = 0.46 if gi % 2 == 0 else 0.52
            b.box((fx - 0.16, -0.16, fz - 0.44), (fx + 0.16, 0.16, fz - 0.14), wire)
            b.box((fx - 0.22, -0.22, fz - 0.6), (fx + 0.22, 0.22, fz - 0.4), socket)
            b.box((fx - 0.22, -0.23, fz - 0.44), (fx + 0.22, 0.22, fz - 0.38), socket_hi)
            b.vell(fx, 0.0, fz - 1.02, r, r, 0.54, glow, 0.14)
            b.vell(fx - 0.16, -0.36, fz - 0.86, 0.1, 0.08, 0.13, hi, 0.08)
    for ax in anchors:
        b.vell(ax, -0.04, ztop, 0.26, 0.24, 0.26, brass, 0.12)
        b.box((ax - 0.24, 0.0, ztop - 0.24), (ax + 0.24, 0.06, ztop + 0.24), cm("#EAD6B4", 0.86, 0.08))


@item("书架招牌", anchor="center", tex=("bookshelf_sign.png",), view="flat")
def _it_shelf_sign(c):
    """Wooden hanging plaque for the reading corner: layered rounded board + sign texture,
    rope V-hanger, brass nail, rose bow."""
    b = c.boxes()
    wm = cm(WOOD_M, 0.76, 0.18)
    wl = cm(WOOD_L, 0.74, 0.18)
    wd = cm(WOOD_D, 0.78, 0.16)
    rope = cm("#C9A87C", 0.9, 0.06)
    brass = br()
    brass_hi = br(hi=True)
    tie = cm(CURTAIN_TIE, 0.88, 0.08)
    tie_hi = cm(K.lighten(CURTAIN_TIE, 0.28), 0.88, 0.08)
    with b.frame(T(0, 0.10, 0) @ RX(90)):
        b.vrrect(0, 0, 0.0, 0.34, 16.2, 5.5, 1.15, wm, v=0.24)
        b.vrrect(0, 0, 0.34, 0.50, 15.7, 5.0, 0.95, wl, v=0.24)
        for sx in (-1, 1):
            b.vdisc(sx * 6.2, 2.1, 0.50, 0.58, 0.24, mat=brass_hi, v=0.1)
    c.plane(None, "-Y", (0.0, -0.43, 0.0), 15.0, 4.2, tmat("bookshelf_sign", "bookshelf_sign.png", emit=0.0, rough=0.82))
    # rope V-hanger
    for sx in (-1, 1):
        for k in range(10):
            t = k / 9.0
            px = sx * 6.2 * (1.0 - t)
            pz = 2.3 + t * (4.95 - 2.3)
            b.box((px - 0.13, -0.26, pz - 0.17), (px + 0.13, -0.06, pz + 0.17), rope)
    b.vell(0, -0.16, 5.02, 0.34, 0.34, 0.34, brass, 0.12)
    b.vell(-0.5, -0.2, 4.78, 0.46, 0.24, 0.34, tie_hi, 0.14)
    b.vell(0.5, -0.2, 4.78, 0.46, 0.24, 0.34, tie, 0.14)
    b.vell(0, -0.28, 4.78, 0.21, 0.18, 0.24, tie_hi, 0.12)
    b.box((-0.34, -0.24, 3.55), (-0.07, -0.1, 4.6), tie)
    b.box((0.07, -0.24, 3.85), (0.34, -0.1, 4.6), tie_hi)


@item("挂钩", anchor="center", view="flat")
def _it_hooks(c):
    """Wooden coat rail with rounded ends: 3 brass hooks with rosettes & ball tips, colour dots."""
    b = c.boxes()
    wm = cm(WOOD_M, 0.76, 0.18)
    wl = cm(WOOD_L, 0.74, 0.18)
    brass = br()
    brass_hi = br(hi=True)
    with b.frame(T(0, 0.10, 0) @ RX(90)):
        b.vrrect(0, 0, 0.0, 0.42, 22.0, 2.3, 1.05, wm, v=0.24)
        b.vrrect(0, 0, 0.42, 0.56, 21.4, 1.85, 0.85, wl, v=0.22)
        for sx in (-1, 1):
            b.vdisc(sx * 9.9, 0.0, 0.56, 0.62, 0.16, mat=cm("#B08A5E", 0.6, 0.2), v=0.08)
    # hooks
    for hx, dot in [(-7.0, "#F7B8CC"), (0.0, "#A9DCC6"), (7.0, "#F9E2A2")]:
        with b.frame(T(hx, -0.46, 0.0) @ RX(90)):
            b.vdisc(0, 0, 0.0, 0.16, 0.58, mat=brass, v=0.14)
            b.vdisc(0, 0, 0.16, 0.22, 0.34, mat=brass_hi, v=0.12)
            b.vdisc(0, 0.72, 0.0, 0.07, 0.3, mat=cm(dot, 0.86, 0.1), v=0.1)
        b.box((hx - 0.22, -1.05, -0.22), (hx + 0.22, -0.6, 0.22), brass)
        b.box((hx - 0.22, -1.05, 0.14), (hx + 0.22, -0.6, 0.24), brass_hi)
        b.box((hx - 0.22, -1.05, 0.22), (hx + 0.22, -0.61, 0.94), brass)
        b.box((hx - 0.22, -1.05, 0.22), (hx - 0.1, -0.61, 0.94), brass_hi)
        b.vell(hx, -0.83, 1.0, 0.3, 0.3, 0.27, brass_hi, 0.12)


@item("帆布包", anchor="center", view="flat")
def _it_tote_bag(c):
    """Canvas tote bag hung from a brass wall hook: plump body, hem, dark opening with a book
    & pencil peeking out, patch pocket, daisy embroidery, heart, twin straps, side tag."""
    b = c.boxes()
    canvas = cm("#F6E6CC", 0.92, 0.05)
    canvas_l = cm("#F9EDD8", 0.92, 0.05)
    canvas_d = cm("#E9D4B4", 0.92, 0.05)
    hem = cm("#FFF3E0", 0.92, 0.05)
    strap = cm("#E3CBA8", 0.92, 0.05)
    brass = br()
    brass_hi = br(hi=True)
    # ---- bag body
    b.vrrect(0, 0, -3.3, -3.12, 5.4, 1.8, 0.6, canvas_d, v=0.25)
    b.vrrect(0, 0, -3.15, 2.55, 5.6, 1.9, 0.6, canvas, v=0.25)
    for sy in (-1, 1):
        y0, y1 = sorted((sy * 0.9, sy * 1.0))
        b.box((-2.78, y0, 2.28), (2.78, y1, 2.55), hem)
    b.box((-2.3, -0.52, 2.55), (2.3, 0.52, 2.63), cm("#B09A7E", 0.9, 0.06))
    b.box((-2.1, -0.4, 2.63), (2.1, 0.4, 2.66), cm("#8E7A62", 0.9, 0.06))
    # book & pencil peeking out
    b.box((-1.35, -0.3, 2.5), (-0.3, 0.3, 3.22), cm("#A3C9EC", 0.82, 0.12))
    b.box((-1.35, -0.3, 3.22), (-0.3, 0.3, 3.3), cm("#FFF8EA", 0.9, 0.06))
    b.box((-1.1, -0.32, 3.3), (-0.55, -0.28, 3.52), cm("#F7C8DA", 0.86, 0.1))
    b.box((0.95, -0.13, 2.5), (1.1, 0.02, 3.4), cm("#F9E2A2", 0.86, 0.1))
    b.box((0.95, -0.13, 3.4), (1.1, 0.02, 3.56), cm("#F29BBE", 0.86, 0.1))
    # ---- front pocket + stitches + heart
    b.box((-1.45, -1.02, -2.35), (1.45, -0.94, -0.45), canvas_l)
    b.box((-1.45, -1.05, -0.7), (1.45, -0.94, -0.45), hem)
    for k in range(10):
        sx = -1.3 + k * 0.28
        b.box((sx, -1.06, -0.82), (sx + 0.16, -1.05, -0.76), canvas_d)
    pixel_art(b, HEART4, {"X": cm("#E98FA8", 0.86, 0.1)}, -0.32, -1.25, -1.03, 0.16, thick=0.04)
    # ---- daisy embroidery on the upper front (with stem & leaves)
    pal = {"W": cm("#FFFDF4", 0.9, 0.06), "Y": cm("#F7C64B", 0.78, 0.16)}
    pixel_art(b, DAISY7, pal, -0.91, 2.02, -1.02, 0.26, thick=0.05)
    b.box((-0.07, -1.005, -0.3), (0.07, -0.96, 0.25), cm("#7FB78A", 0.86, 0.1))
    b.box((-0.58, -1.005, 0.0), (-0.07, -0.96, 0.16), cm("#7FB78A", 0.86, 0.1))
    b.box((0.07, -1.005, -0.2), (0.48, -0.96, -0.04), cm("#97C99E", 0.86, 0.1))
    # bottom shading strip + side piping seams
    b.box((-2.8, -1.005, -3.12), (2.8, -0.96, -2.72), canvas_d)
    for sx in (-1, 1):
        x0, x1 = sorted((sx * 2.8, sx * 2.83))
        b.box((x0, -1.0, -3.1), (x1, 1.0, 2.52), canvas_d)
    # side tag
    b.box((2.8, -0.3, -1.8), (2.96, 0.3, -1.1), hem)
    b.box((2.96, -0.2, -1.6), (2.98, 0.2, -1.3), cm("#E98FA8", 0.86, 0.1))
    # ---- straps (front pair) meeting at the ring — 20 thin steps for a smoother stair
    for sx in (-1, 1):
        for k in range(20):
            t = k / 19.0
            px = sx * (1.9 * (1.0 - t) + 0.22 * t)
            pz = 2.42 + t * 3.02 + 0.3 * math.sin(math.pi * t)
            b.box((px - 0.17, -0.36, pz - 0.19), (px + 0.17, -0.02, pz + 0.19), strap)
            b.box((px - 0.17, -0.385, pz - 0.19), (px - 0.07, -0.36, pz + 0.19), canvas_d)
    b.vell(0, -0.18, 5.58, 0.38, 0.32, 0.38, brass, 0.12)
    # ---- brass wall hook
    b.box((-0.46, 0.72, 5.45), (0.46, 0.86, 6.35), brass)              # wall plate
    b.box((-0.46, 0.68, 6.15), (0.46, 0.86, 6.35), brass_hi)
    b.box((-0.14, -0.02, 5.82), (0.14, 0.78, 6.04), brass)             # arm
    b.box((-0.14, -0.1, 5.32), (0.14, 0.1, 5.86), brass_hi)            # hook tip holding the ring
    b.box((-0.14, -0.1, 5.56), (0.14, 0.06, 5.66), brass)


@item("双肩包", anchor="center", view="flat")
def _it_backpack(c):
    """Mint backpack hung by a brass hook: rounded layered body, arched brass zipper + pulls,
    front pocket with zip & heart patch, star badge, handle loop, side bottle pocket + bottle."""
    b = c.boxes()
    mint = "#A9DCC6"
    hi = K.lighten(mint, 0.42)
    lo = K.darken(mint, 0.14)
    deep = K.darken(mint, 0.3)
    cm_m = cm(mint, 0.88, 0.08)
    cm_lo = cm(lo, 0.88, 0.08)
    cm_hi = cm(hi, 0.88, 0.08)
    cm_deep = cm(deep, 0.88, 0.1)
    strap = cm("#7FC2A8", 0.88, 0.08)
    brass = br()
    brass_hi = br(hi=True)
    pink = cm("#F7C8DA", 0.86, 0.1)
    V = 0.25
    # ---- body layers (rounded rect columns)
    b.vrrect(0, 0, -4.4, -3.9, 4.3, 2.9, 1.15, cm_deep, v=V)
    b.vrrect(0, 0, -3.9, 1.5, 4.8, 3.2, 1.35, cm_m, v=V)
    b.vrrect(0, 0, 1.5, 2.4, 4.65, 3.05, 1.4, cm_m, v=V)
    b.vrrect(0, 0, 2.4, 3.1, 4.1, 2.75, 1.3, cm_hi, v=V)
    b.vrrect(0, 0, 3.1, 3.6, 3.1, 2.25, 1.05, cm_hi, v=V)
    b.vrrect(0, 0, 3.6, 3.95, 1.9, 1.5, 0.7, cm_hi, v=V)
    # ---- shoulder straps behind (+Y)
    for sx in (-1, 1):
        b.box((sx * 1.35 - 0.36, 1.55, -3.7), (sx * 1.35 + 0.36, 1.95, 2.6), strap)
        b.box((sx * 1.35 - 0.32, 1.5, 2.2), (sx * 1.35 + 0.32, 1.95, 3.2), strap)
        b.box((sx * 1.35 - 0.36, 1.2, -4.05), (sx * 1.35 + 0.36, 1.95, -3.2), strap)
    # ---- front pocket with zip teeth, slider, pull & heart
    b.vrrect(0, -1.78, -3.15, -0.25, 3.5, 1.05, 0.78, cm_lo, v=V)
    for k in range(15):
        tx = -1.3 + k * 0.175
        b.box((tx, -2.33, -0.52), (tx + 0.075, -2.26, -0.34), brass_hi if k % 2 == 0 else brass)
    b.box((-1.52, -2.36, -0.62), (-1.28, -2.22, -0.3), brass)
    b.box((-1.62, -2.42, -1.02), (-1.42, -2.34, -0.62), pink)
    b.vell(-1.52, -2.42, -1.12, 0.18, 0.1, 0.18, pink, 0.1)
    pixel_art(b, HEART4, {"X": pink}, 0.55, -1.3, -2.34, 0.15, thick=0.04)
    # ---- main arched zipper
    zip_pts = [(-2.2, 1.3), (-1.85, 2.0), (-1.2, 2.55), (-0.4, 2.86), (0.4, 2.86), (1.2, 2.55),
               (1.85, 2.0), (2.2, 1.3)]
    for (xa, za), (xb, zb) in zip(zip_pts[:-1], zip_pts[1:]):
        n = max(2, int(max(abs(xb - xa), abs(zb - za)) / 0.28))
        for k in range(n):
            t = (k + 0.5) / n
            px = xa + (xb - xa) * t
            pz = za + (zb - za) * t
            b.box((px - 0.12, -1.70, pz - 0.12), (px + 0.12, -1.52, pz + 0.12), brass if k % 2 else brass_hi)
    b.box((2.12, -1.76, 1.12), (2.36, -1.6, 1.42), brass)
    b.box((2.2, -1.8, 0.72), (2.34, -1.68, 1.12), pink)
    b.vell(2.27, -1.8, 0.62, 0.2, 0.1, 0.2, pink, 0.1)
    # ---- star badge on the upper front
    pixel_art(b, STAR5, {"X": cm("#F9E2A2", 0.86, 0.1)}, -1.85, 1.25, -1.64, 0.3, thick=0.07)
    # ---- top handle loop + hanging hook
    for sx in (-1, 1):
        b.box((sx * 0.65 - 0.17, -0.12, 3.85), (sx * 0.65 + 0.17, 0.22, 4.35), cm_deep)
    b.box((-0.82, -0.12, 4.15), (0.82, 0.22, 4.42), cm_deep)
    b.box((-0.82, -0.15, 4.15), (0.82, -0.12, 4.3), cm_m)
    b.vell(0, 0.05, 4.6, 0.3, 0.3, 0.26, brass, 0.12)
    b.box((-0.13, 0.05, 4.56), (0.13, 1.2, 4.76), brass)
    b.box((-0.42, 1.15, 4.4), (0.42, 1.3, 5.15), brass)
    b.box((-0.42, 1.12, 5.0), (0.42, 1.3, 5.15), brass_hi)
    # ---- side bottle pocket (right) + bottle
    b.box((2.28, -0.75, -3.05), (2.72, 0.75, -0.85), cm_lo)
    b.box((2.24, -0.77, -0.98), (2.74, 0.77, -0.8), cm_hi)
    b.vlathe(2.42, 0.0, [(-2.75, 0.4), (-2.62, 0.45), (-0.3, 0.45), (0.05, 0.43), (0.4, 0.39)],
             cm("#DCEEF5", 0.6, 0.24), 0.1)
    b.vdisc(2.42, 0.0, -1.25, -0.85, 0.47, mat=pink, v=0.1)
    b.vdisc(2.42, 0.0, 0.4, 0.78, 0.31, mat=cm("#F29BBE", 0.7, 0.16), v=0.1)
    b.vdisc(2.42, 0.0, 0.78, 0.86, 0.2, mat=cm("#F8BDD4", 0.7, 0.16), v=0.08)
    # tiny woven side tag (left)
    b.box((-2.78, -0.25, -2.4), (-2.62, 0.25, -1.8), cm("#FFF4E2", 0.9, 0.06))


@item("海报", anchor="center", tex=("poster_daily.png",), view="flat")
def _it_poster(c):
    """Hanging poster: daily quote texture clipped between two wooden magnetic bars, cord
    hanger to a brass nail, bead + tassel under the bottom bar."""
    b = c.boxes()
    wl = cm(WOOD_L, 0.74, 0.18)
    whi = cm("#E0BC90", 0.72, 0.2)
    wm = cm(WOOD_M, 0.76, 0.18)
    wd = cm(WOOD_D, 0.78, 0.16)
    cord = cm("#D9B98C", 0.9, 0.06)
    brass = br()
    brass_hi = br(hi=True)
    tie = cm(CURTAIN_TIE, 0.88, 0.08)
    tie_hi = cm(K.lighten(CURTAIN_TIE, 0.28), 0.88, 0.08)
    c.plane("版面", "-Y", (0.0, -0.05, 0.6), 10.0, 13.2, tmat("poster_daily", "poster_daily.png", emit=0.0, rough=0.86))
    # top & bottom magnetic bars
    for (z0, z1, hi_top) in [(7.15, 8.15, True), (-6.95, -6.15, False)]:
        b.box((-5.9, -0.42, z0), (5.9, 0.36, z1), wl)
        if hi_top:
            b.box((-5.9, -0.46, z1 - 0.22), (5.9, -0.42, z1), whi)
            b.box((-5.9, 0.36, z0 + 0.1), (5.9, 0.4, z1), whi)
        else:
            b.box((-5.9, -0.46, z0), (5.9, -0.42, z0 + 0.2), whi)
            b.box((-5.9, 0.36, z0), (5.9, 0.4, z1 - 0.1), whi)
        for sx in (-1, 1):
            x0, x1 = sorted((sx * 5.9, sx * 6.08))
            b.box((x0, -0.36, z0 + 0.14), (x1, 0.3, z1 - 0.14), wm)
            with b.frame(T(sx * 5.25, -0.42, (z0 + z1) * 0.5) @ RX(90)):
                b.vdisc(0, 0, 0.0, 0.08, 0.24, mat=brass_hi, v=0.1)
    # hanging loop + bead + tassel under the bottom bar
    b.box((-0.36, -0.44, -7.45), (0.36, -0.3, -6.95), wd)
    b.box((-0.12, -0.52, -7.95), (0.12, -0.36, -7.45), tie)
    b.vell(0, -0.44, -7.45, 0.34, 0.3, 0.34, tie, 0.14)
    b.vell(0, -0.44, -7.98, 0.26, 0.26, 0.3, tie_hi, 0.12)
    b.vell(0, -0.44, -8.3, 0.3, 0.3, 0.4, tie, 0.14)
    # cord hanger
    for sx in (-1, 1):
        for k in range(10):
            t = k / 9.0
            px = sx * 5.2 * (1.0 - t)
            pz = 8.12 + t * (9.95 - 8.12)
            b.box((px - 0.08, -0.18, pz - 0.14), (px + 0.08, -0.03, pz + 0.14), cord)
    b.vell(0, -0.1, 10.02, 0.34, 0.34, 0.34, brass, 0.12)


@item("门牌", anchor="center", tex=("door_plate.png",), view="flat")
def _it_door_plate(c):
    """Class door plate: layered rounded wooden plaque with cream enamel field + plate texture,
    two brass screws, little rose bow on top."""
    b = c.boxes()
    wm = cm(WOOD_M, 0.76, 0.18)
    wl = cm(WOOD_L, 0.74, 0.18)
    brass_hi = br(hi=True)
    tie = cm(CURTAIN_TIE, 0.88, 0.08)
    tie_hi = cm(K.lighten(CURTAIN_TIE, 0.28), 0.88, 0.08)
    with b.frame(T(0, 0.10, 0) @ RX(90)):
        b.vrrect(0, 0, 0.0, 0.36, 16.2, 5.7, 1.25, wm, v=0.24)
        b.vrrect(0, 0, 0.36, 0.52, 15.7, 5.2, 1.05, wl, v=0.24)
        b.vrrect(0, 0, 0.52, 0.60, 15.3, 4.8, 0.9, cm("#FFF8EA", 0.8, 0.14), v=0.22)
        for sx in (-1, 1):
            b.vdisc(sx * 7.55, 0.0, 0.52, 0.6, 0.2, mat=brass_hi, v=0.08)
    c.plane(None, "-Y", (0.0, -0.53, 0.0), 15.0, 4.4, tmat("door_plate", "door_plate.png", emit=0.0, rough=0.8))
    # little bow at top centre
    b.vell(-0.52, -0.5, 2.6, 0.5, 0.24, 0.34, tie_hi, 0.14)
    b.vell(0.52, -0.5, 2.6, 0.5, 0.24, 0.34, tie, 0.14)
    b.vell(0, -0.58, 2.6, 0.22, 0.2, 0.24, tie_hi, 0.12)
    b.box((-0.34, -0.54, 1.65), (-0.07, -0.42, 2.44), tie)
    b.box((0.07, -0.54, 1.88), (0.34, -0.42, 2.44), tie_hi)


@item("相框", anchor="center", view="flat")
def _it_photo_frame(c):
    """Wooden photo frame (mitred corners): cream mat + 3-D voxel picture (sky, sun, clouds,
    birds, hills, little school house, tree, flowers, path), beveled inner lip."""
    b = c.boxes()
    wm = cm(WOOD_M, 0.76, 0.18)
    whi = cm("#DDB586", 0.72, 0.2)
    wd = cm(WOOD_D, 0.78, 0.16)
    wdd = cm("#A97C52", 0.8, 0.14)
    mat_c = cm("#FBF6EC", 0.88, 0.08)
    mat_sh = cm("#E3D8C2", 0.88, 0.08)
    # ---- frame bars + corner blocks + mitre seams
    b.box((-5.3, -0.55, 5.7), (5.3, 0.45, 7.0), wm)
    b.box((-5.3, -0.55, -7.0), (5.3, 0.45, -5.7), wm)
    b.box((-6.0, -0.55, -5.7), (-4.7, 0.45, 5.7), wm)
    b.box((4.7, -0.55, -5.7), (6.0, 0.45, 5.7), wm)
    for sx in (-1, 1):
        for sz in (-1, 1):
            x0, x1 = sorted((sx * 4.7, sx * 6.0))
            z0, z1 = sorted((sz * 5.7, sz * 7.0))
            b.box((x0, -0.57, z0), (x1, 0.47, z1), wm)
            with b.frame(T(sx * 5.35, -0.60, sz * 6.35) @ RY(45 if sx * sz > 0 else -45)):
                b.box((-0.92, -0.02, -0.07), (0.92, 0.02, 0.07), wd)
    # highlight beads along the outer edge
    b.box((-5.45, -0.60, 6.8), (5.45, -0.55, 7.03), whi)
    b.box((-5.45, -0.60, -7.03), (5.45, -0.55, -6.8), whi)
    b.box((-6.03, -0.60, -5.45), (-5.8, -0.55, 5.45), whi)
    b.box((5.8, -0.60, -5.45), (6.03, -0.55, 5.45), whi)
    # inner bevel lip
    b.box((-4.7, -0.64, 5.45), (4.7, -0.3, 5.7), wdd)
    b.box((-4.7, -0.64, -5.7), (4.7, -0.3, -5.45), wdd)
    b.box((-4.7, -0.64, -5.45), (-4.45, -0.3, 5.45), wdd)
    b.box((4.45, -0.64, -5.45), (4.7, -0.3, 5.45), wdd)
    # ---- mat board
    b.box((-4.7, -0.3, -5.7), (4.7, -0.05, 5.7), mat_c)
    b.box((-3.7, -0.335, 4.05), (3.7, -0.3, 4.3), mat_sh)
    b.box((-3.7, -0.335, -4.3), (3.7, -0.3, -4.05), mat_sh)
    b.box((-3.7, -0.335, -4.05), (-3.45, -0.3, 4.05), mat_sh)
    b.box((3.45, -0.335, -4.05), (3.7, -0.3, 4.05), mat_sh)
    # ---- photo window: sky
    sky_a = cm("#BFD9E8", 0.86, 0.08)
    sky_b = cm("#DCEAF2", 0.86, 0.08)
    b.box((-3.55, -0.35, 0.4), (3.55, -0.3, 4.15), sky_a)
    b.box((-3.55, -0.35, -4.15), (3.55, -0.3, 0.4), sky_b)
    # sun
    fslab(b, 2.2, -0.355, 2.9, 1.3, 1.3, 0.65, 0.05, cm("#F9E2A2", 0.8, 0.14), v=0.16)
    fslab(b, 2.2, -0.365, 2.9, 0.74, 0.74, 0.37, 0.045, cm("#FFEFA6", 0.76, 0.16), v=0.14)
    # clouds
    for (cx, cz, w, h, r) in [(-1.9, 3.25, 2.3, 0.72, 0.36), (-2.35, 3.42, 1.15, 0.95, 0.5),
                               (-1.4, 3.5, 1.05, 0.82, 0.4), (-0.2, 2.05, 1.25, 0.5, 0.25), (-0.5, 2.16, 0.62, 0.62, 0.3)]:
        fslab(b, cx, -0.355, cz, w, h, r, 0.045, cm("#FFFFFF", 0.86, 0.06), v=0.16)
    # birds
    for (bx, bz, s) in [(0.35, 3.55, 1.0), (0.95, 3.85, 0.7)]:
        with b.frame(T(bx, -0.36, bz) @ RY(22)):
            b.box((-0.22 * s, -0.02, -0.04 * s), (0.22 * s, 0.02, 0.04 * s), cm("#5A6B7C", 0.8, 0.1))
        with b.frame(T(bx + 0.36 * s, -0.36, bz) @ RY(-22)):
            b.box((-0.22 * s, -0.02, -0.04 * s), (0.22 * s, 0.02, 0.04 * s), cm("#5A6B7C", 0.8, 0.1))
    # hills + grass
    fslab(b, -0.7, -0.36, -2.5, 6.8, 3.6, 1.8, 0.05, cm("#A8D0A8", 0.88, 0.06), v=0.2)
    fslab(b, 2.0, -0.37, -2.9, 4.6, 3.0, 1.5, 0.05, cm("#86BE95", 0.88, 0.06), v=0.2)
    b.box((-3.55, -0.38, -4.15), (3.55, -0.31, -3.1), cm("#7FB78A", 0.88, 0.06))
    # school house (left)
    b.box((-2.6, -0.39, -1.9), (-0.9, -0.36, -0.5), cm("#FFF4E2", 0.86, 0.08))
    b.box((-2.85, -0.40, -0.55), (-0.65, -0.36, -0.25), cm("#E57373", 0.8, 0.12))
    b.box((-2.5, -0.40, -0.25), (-1.0, -0.36, 0.0), cm("#E57373", 0.8, 0.12))
    b.box((-2.15, -0.40, 0.0), (-1.35, -0.36, 0.22), cm("#C65A5C", 0.8, 0.12))
    b.box((-1.6, -0.405, -1.9), (-1.15, -0.39, -1.32), cm("#C99B6D", 0.8, 0.14))
    b.box((-2.4, -0.405, -1.58), (-1.92, -0.39, -1.1), cm("#A9CDEC", 0.7, 0.18))
    b.box((-2.2, -0.41, -1.6), (-2.12, -0.405, -1.08), cm("#FFF4E2", 0.8, 0.1))
    b.box((-2.36, -0.41, -1.4), (-1.96, -0.405, -1.32), cm("#FFF4E2", 0.8, 0.1))
    # tree (right)
    b.box((1.95, -0.395, -1.9), (2.25, -0.36, -0.45), cm("#A97C52", 0.82, 0.12))
    fslab(b, 2.1, -0.40, 0.05, 2.15, 2.15, 1.07, 0.05, cm("#7FB78A", 0.88, 0.06), v=0.2)
    fslab(b, 2.1, -0.41, 0.1, 1.35, 1.35, 0.67, 0.045, cm("#97C99E", 0.88, 0.06), v=0.18)
    fslab(b, 1.85, -0.42, 0.42, 0.55, 0.55, 0.27, 0.04, cm("#B4D9B2", 0.88, 0.06), v=0.14)
    # path stones + flowers
    for (px, pz, r) in [(-1.2, -3.25, 0.36), (-0.95, -3.78, 0.4), (-1.25, -4.0, 0.2)]:
        fslab(b, px, -0.395, pz, r * 2, r * 1.3, r * 0.6, 0.045, cm("#E3D8C2", 0.86, 0.08), v=0.14)
    for (fx, col, top) in [(-3.0, "#F7A8B8", -3.45), (-2.45, "#F9E2A2", -3.6), (0.2, "#F7A8B8", -3.5),
                           (0.85, "#FFFFFF", -3.65), (1.25, "#F9E2A2", -3.4), (-0.55, "#FFFFFF", -3.55),
                           (1.75, "#F7A8B8", -3.7)]:
        b.box((fx - 0.12, -0.40, top - 0.12), (fx + 0.12, -0.37, top + 0.12 + 0.0), cm(col, 0.86, 0.08))
        b.box((fx - 0.05, -0.405, top - 0.05), (fx + 0.05, -0.40, top + 0.05), cm("#F7C64B", 0.8, 0.12))


# ----------------------------------------------------------------------------
# D. desk accessories  (floor items, local px, z = 0 rests on the desk)
# ----------------------------------------------------------------------------
def top_art(b, rows, pal, cx, cy, z_surface, cell, thick=0.03):
    """Pixel art lying flat on a +Z facing surface, centred at (cx, cy)."""
    nr = len(rows)
    nc = max(len(r) for r in rows)
    with b.frame(T(cx, cy, z_surface) @ RX(-90)):
        pixel_art(b, rows, pal, -nc * cell * 0.5, nr * cell * 0.5, -thick, cell, thick=thick)


@item("书本")
def _it_book(c):
    """Hardcover book lying flat: rounded blue cover boards, cream page block with page lines,
    rounded spine with gold bands & label, title plate, heart, bookmark ribbon."""
    b = c.boxes()
    blue = "#9DC3E8"
    cm_cov = cm(blue, 0.78, 0.16)
    cm_cov_hi = cm(K.lighten(blue, 0.36), 0.76, 0.18)
    cm_cov_dk = cm(K.darken(blue, 0.18), 0.8, 0.14)
    pages = cm("#FFF8EA", 0.9, 0.06)
    V = 0.25
    # cover boards + page block
    b.vrrect(0.04, 0, 0.0, 0.10, 3.94, 3.0, 0.28, cm_cov_dk, v=V)
    b.vrrect(0.05, 0, 0.10, 0.54, 3.66, 2.78, 0.2, pages, v=V)
    b.vrrect(0.04, 0, 0.54, 0.66, 3.94, 3.0, 0.28, cm_cov, v=V)
    # page lines (front edge)
    for pz in (0.22, 0.34, 0.44):
        b.box((-1.74, -1.405, pz), (1.86, -1.39, pz + 0.035), cm("#E4D7BE", 0.9, 0.06))
    # rounded spine (protrudes past the boards)
    b.vrrect(-1.94, 0, 0.02, 0.68, 0.46, 2.98, 0.2, cm_cov, v=0.2)
    for gz in (0.1, 0.52):
        b.box((-2.175, -1.46, gz), (-1.8, 1.46, gz + 0.06), cmat("#E6C67A", 0.4, 0.4, 0.4))
    b.box((-2.185, -0.85, 0.22), (-2.08, 0.85, 0.46), cm("#FFF6E4", 0.86, 0.1))
    b.box((-2.195, -0.6, 0.31), (-2.18, 0.6, 0.37), cm_cov_dk)
    # cover decoration (top face z = 0.66)
    b.box((0.3, -1.06, 0.66), (1.72, 0.12, 0.70), cm("#FFF6E4", 0.88, 0.08))
    b.box((0.45, -0.9, 0.70), (1.58, -0.68, 0.725), cm_cov_dk)
    b.box((0.45, -0.5, 0.70), (1.28, -0.3, 0.725), cm_cov_dk)
    b.box((1.38, -0.52, 0.70), (1.58, -0.32, 0.735), cm("#F29BBE", 0.8, 0.12))
    b.box((1.5, -0.6, 0.66), (1.86, 0.1, 0.685), cm_cov_hi)
    # bookmark ribbon hanging out of the pages
    b.box((0.95, -1.62, 0.0), (1.2, -1.36, 0.035), cm("#F29BBE", 0.86, 0.1))
    b.box((1.0, -1.8, 0.0), (1.15, -1.6, 0.035), cm("#E87FA4", 0.86, 0.1))


@item("书堆")
def _it_book_stack(c):
    """Stack of 4 books (mint / lilac / butter + pink notebook on top with elastic band),
    index tabs and a ribbon hanging over the front."""
    b = c.boxes()
    _flat_book(b, 0.0, 0.0, 0.0, 4.5, 3.4, 0.58, "#A9DCC6", rot=-4)
    _flat_book(b, 0.12, 0.06, 0.58, 4.05, 3.1, 0.47, "#CDBFEA", rot=8)
    _flat_book(b, -0.06, 0.0, 1.05, 3.8, 2.9, 0.38, "#F9E2A2", rot=-9)
    # top: small pink notebook with elastic band + label
    with b.frame(T(0.1, 0.0, 1.43) @ RZ(14)):
        b.vrrect(0, 0, 0.0, 0.045, 3.15, 2.35, 0.2, cm("#E88FAE", 0.8, 0.14), v=0.25)
        b.vrrect(0, 0, 0.045, 0.16, 3.05, 2.26, 0.15, cm("#FFF8EA", 0.88, 0.08), v=0.25)
        b.vrrect(0, 0, 0.16, 0.235, 3.15, 2.35, 0.2, cm("#F7A8C0", 0.84, 0.12), v=0.25)
        b.box((0.95, -1.19, 0.0), (1.2, 1.19, 0.27), cm("#D96A8E", 0.8, 0.14))
        b.box((-1.05, -0.7, 0.235), (0.25, 0.05, 0.262), cm("#FFF4E2", 0.88, 0.08))
        b.box((-0.9, -0.5, 0.262), (0.1, -0.32, 0.278), cm("#C76B8B", 0.84, 0.1))
        b.box((-0.9, -0.15, 0.262), (-0.15, 0.0, 0.278), cm("#C76B8B", 0.84, 0.1))
    # index tabs sticking out of the fore-edges
    b.box((2.1, -0.3, 0.72), (2.62, 0.3, 0.86), cm("#F7C8DA", 0.86, 0.1))
    b.box((2.2, 0.3, 0.2), (2.7, 0.9, 0.34), cm("#BFE0F2", 0.86, 0.1))
    b.box((1.82, -0.2, 1.16), (2.32, 0.35, 1.29), cm("#F9E2A2", 0.86, 0.1))
    # ribbon over the front of the stack
    b.box((0.85, -1.74, 0.14), (1.05, -1.42, 1.12), cm("#F29BBE", 0.86, 0.1))
    b.box((0.9, -1.8, 0.14), (1.0, -1.7, 0.2), cm("#E87FA4", 0.86, 0.1))
    # tiny heart on the lilac book's spine side
    b.box((-0.55, -1.56, 0.86), (-0.15, -1.5, 0.92), cm("#FFF6E4", 0.86, 0.1))


@item("笔记本")
def _it_notebook(c):
    """Open notebook (spread): pink cover, two cream page blocks, ruled lines, margin, handwriting
    squiggles, page doodles (heart / star), sticky note, ribbon bookmark."""
    b = c.boxes()
    pink = "#F7A8C0"
    cov_d = cm(K.darken(pink, 0.18), 0.84, 0.12)
    cov = cm(pink, 0.84, 0.12)
    page = cm("#FFF8EA", 0.9, 0.06)
    line = cm("#C9D8EA", 0.92, 0.04)
    margin = cm("#F7B8C8", 0.9, 0.05)
    ink = cm("#7C8FA6", 0.86, 0.06)
    ink2 = cm("#9A8FB0", 0.86, 0.06)
    with b.frame(T(0, 0, 0) @ RZ(-4)):
        b.vrrect(0, 0, 0.0, 0.10, 5.5, 3.9, 0.3, cov_d, v=0.25)
        b.vrrect(-1.32, 0, 0.10, 0.34, 2.42, 3.62, 0.16, page, v=0.25)
        b.vrrect(1.32, 0, 0.10, 0.34, 2.42, 3.62, 0.16, page, v=0.25)
        # spine / gutter
        b.box((-0.13, -1.82, 0.02), (0.13, 1.82, 0.345), cm("#E0D2B8", 0.9, 0.05))
        b.box((-2.7, -1.95, 0.02), (-2.5, 1.95, 0.12), cov)
        b.box((2.5, -1.95, 0.02), (2.7, 1.95, 0.12), cov)
        # ruled lines
        for k in range(8):
            yy = -1.42 + k * 0.38
            b.box((-2.42, yy, 0.34), (-0.24, yy + 0.045, 0.348), line)
            b.box((0.24, yy, 0.34), (2.42, yy + 0.045, 0.348), line)
        # margin line (left page only)
        b.box((-1.88, -1.6, 0.34), (-1.84, 1.6, 0.35), margin)
        # handwriting (left): 4 rows + a checkbox
        for (yy, xe) in [(-1.0, -0.55), (-0.62, -1.25), (-0.24, -0.7), (0.14, -1.1), (0.52, -0.45)]:
            b.box((-1.66, yy, 0.348), (xe, yy + 0.13, 0.356), ink)
        b.box((-1.66, 0.9, 0.348), (-1.48, 1.08, 0.356), margin)
        b.box((-1.66, 1.32, 0.348), (-1.2, 1.42, 0.356), ink2)
        # handwriting (right)
        for (yy, x0, x1) in [(-1.0, 0.55, 1.9), (-0.62, 0.55, 1.35), (-0.24, 0.55, 2.0), (0.14, 0.75, 1.6)]:
            b.box((x0, yy, 0.348), (x1, yy + 0.13, 0.356), ink2)
        top_art(b, HEART5, {"X": cm("#E87FA4", 0.84, 0.12)}, 1.85, -0.72, 0.345, 0.12)
        top_art(b, STAR5, {"X": cm("#F2C14E", 0.8, 0.14)}, 1.05, 0.98, 0.345, 0.12)
        # sticky note (top right, slightly rotated)
        with b.frame(T(1.6, 1.05, 0.343) @ RZ(7)):
            b.box((-0.6, -0.52, 0.0), (0.6, 0.52, 0.03), cm("#F9E2A2", 0.9, 0.06))
            b.box((-0.42, 0.12, 0.03), (0.36, 0.24, 0.045), cm("#B08A4E", 0.88, 0.06))
            b.box((-0.42, -0.14, 0.03), (0.12, -0.02, 0.045), cm("#B08A4E", 0.88, 0.06))
        # ribbon bookmark out of the bottom of the gutter
        b.box((-0.09, -2.2, 0.0), (0.09, -1.78, 0.03), cov)
        b.box((-0.09, -2.34, 0.0), (0.02, -2.16, 0.03), cov_d)


@item("笔")
def _it_pen(c):
    """Gel pen lying along X: coral barrel with highlight/shade, ribbed grip, cream label band
    with a tiny heart, brass cone tip, push button, cream clip."""
    b = c.boxes()
    coral = "#E57373"
    cm_m = cm(coral, 0.62, 0.24)
    cm_hi = cm(K.lighten(coral, 0.36), 0.6, 0.26)
    cm_dk = cm(K.darken(coral, 0.16), 0.68, 0.2)
    cream = cm("#FFF4E2", 0.6, 0.24)
    y0, y1 = -0.16, 0.16
    # push button
    b.box((-1.12, -0.1, 0.06), (-0.92, 0.1, 0.26), cm_hi)
    b.box((-1.26, -0.07, 0.09), (-1.12, 0.07, 0.23), cm_dk)
    # clip
    b.box((-0.95, -0.21, 0.25), (-0.32, -0.16, 0.31), cream)
    b.box((-0.95, -0.21, 0.21), (-0.8, -0.16, 0.31), cream)
    # barrel
    b.box((-0.92, y0, 0.0), (0.55, y1, 0.32), cm_m)
    b.box((-0.92, y0, 0.245), (0.55, y1, 0.32), cm_hi)
    b.box((-0.92, y0, 0.0), (0.55, y1, 0.055), cm_dk)
    # grip ribs
    for gx in (-0.06, 0.14, 0.34):
        b.box((gx, y0 - 0.015, 0.0), (gx + 0.1, y1 + 0.015, 0.32), cm_dk)
    # label band + heart
    b.box((-0.62, y0 - 0.012, 0.0), (-0.1, y1 + 0.012, 0.32), cream)
    pixel_art(b, HEART4, {"X": cm("#E57373", 0.6, 0.24)}, -0.48, 0.25, -0.185, 0.06, thick=0.02, depth_sign=-1.0)
    # front taper + brass cone + ink point
    b.box((0.55, y0 + 0.02, 0.02), (0.72, y1 - 0.02, 0.3), cm_dk)
    b.box((0.72, -0.13, 0.03), (0.88, 0.13, 0.29), cmat("#E3BE72", 0.34, 0.46, 0.5))
    b.box((0.88, -0.09, 0.07), (1.0, 0.09, 0.25), cmat("#C49A45", 0.38, 0.44, 0.5))
    b.box((1.0, -0.05, 0.11), (1.14, 0.05, 0.21), cm("#3A3340", 0.4, 0.3))


@item("马克杯")
def _it_mug(c):
    """Ceramic mug on a saucer: pink saucer with lip, cream cup (hollow lathe) with pink rim,
    coffee + cream foam ring + heart latte art, C-handle, pink heart decal (V=0.08 for a rounder pixel cylinder)."""
    b = c.boxes()
    V = 0.08
    cream = cm("#FFF4E2", 0.42, 0.3)
    cream_hi = cm("#FFFBF2", 0.4, 0.32)
    pink = cm("#F7A8C0", 0.45, 0.3)
    pink_hi = cm("#FBC4D6", 0.45, 0.3)
    pink_d = cm("#E88FAB", 0.5, 0.28)
    # saucer (pink, lighter inner dish)
    b.vlathe(0, 0, [(0.0, 0.66), (0.06, 0.82), (0.14, 0.98), (0.2, 1.02)], pink_d, V)
    b.vdisc(0, 0, 0.2, 0.25, 0.74, mat=pink_hi, v=V)
    # cup body (hollow, straight wall + small foot)
    b.vlathe(0, 0, [(0.25, 0.76), (0.5, 0.76), (0.62, 0.84), (1.5, 0.84), (1.62, 0.86)],
             cream, V, hole_at=(0.52, 0.62))
    # pink rolled rim (protrudes past the wall)
    b.vring(0, 0, 1.62, 1.86, 0.96, rx_in=0.6, mat=pink, v=V)
    # coffee + foam ring + heart latte art
    b.vdisc(0, 0, 1.46, 1.58, 0.66, mat=cm("#8B5E3C", 0.36, 0.3), v=V)
    b.vring(0, 0, 1.58, 1.64, 0.64, rx_in=0.44, mat=cream_hi, v=V)
    top_art(b, HEART5, {"X": cream_hi}, 0.0, 0.0, 1.62, 0.115, thick=0.035)
    # chunky pink C-handle on +X
    for (hx0, hx1, hz0, hz1) in [(0.70, 1.02, 1.40, 1.64), (0.94, 1.30, 1.28, 1.62), (1.02, 1.30, 0.78, 1.42),
                                   (0.94, 1.30, 0.48, 0.88), (0.70, 1.02, 0.44, 0.68)]:
        b.box((hx0, -0.2, hz0), (hx1, 0.2, hz1), pink)
    b.box((1.02, -0.215, 0.78), (1.30, -0.2, 1.42), pink_hi)
    b.box((0.94, -0.215, 1.28), (1.30, -0.2, 1.58), pink_hi)
    b.box((0.72, -0.215, 1.42), (1.02, -0.2, 1.62), pink_hi)
    # pink heart decal on the front
    pixel_art(b, HEART5, {"X": pink}, -0.33, 1.06, -0.86, 0.13, thick=0.03)


@item("保温杯")
def _it_thermos(c):
    """Insulated bottle: mint body, silicone boot, cream sleeve with mint lines & pink dots,
    brass collar, cream dome lid with pink knob + highlight ring, rose strap with brass bead."""
    b = c.boxes()
    V = 0.12
    mint = "#A9DCC6"
    mint_d = cm(K.darken(mint, 0.24), 0.78, 0.14)
    cm_mint = cm(mint, 0.5, 0.26)
    cream = cm("#FFF4E2", 0.55, 0.24)
    pink = cm("#F7A8C0", 0.55, 0.24)
    rose = cm("#E98FAB", 0.82, 0.1)
    brass = br()
    # boot
    b.vlathe(0, 0, [(0.0, 0.56), (0.06, 0.62), (0.34, 0.62), (0.44, 0.58)], mint_d, V)
    # lower body
    b.vlathe(0, 0, [(0.44, 0.59), (1.05, 0.59)], cm_mint, V)
    # cream sleeve
    b.vlathe(0, 0, [(1.05, 0.615), (1.14, 0.635), (1.56, 0.635), (1.66, 0.615)], cream, V)
    b.vring(0, 0, 1.16, 1.22, 0.65, rx_in=0.48, mat=cm_mint, v=V)
    b.vring(0, 0, 1.48, 1.54, 0.65, rx_in=0.48, mat=cm_mint, v=V)
    for k in range(10):
        with b.frame(RZ(k * 36.0)):
            b.vdisc(0, -0.55, 1.27, 1.39, 0.115, mat=pink, v=0.06)
    # shoulder + upper body
    b.vlathe(0, 0, [(1.66, 0.6), (2.26, 0.6), (2.42, 0.55), (2.56, 0.47)], cm_mint, V)
    # brass collar
    b.vlathe(0, 0, [(2.56, 0.48), (2.6, 0.52), (2.74, 0.52), (2.8, 0.47)], brass, V)
    # lid dome
    b.vlathe(0, 0, [(2.8, 0.44), (2.88, 0.48), (3.18, 0.48), (3.3, 0.42), (3.4, 0.3)], cream, V)
    b.vring(0, 0, 3.0, 3.12, 0.5, rx_in=0.38, mat=cm("#FFFBF2", 0.5, 0.28), v=V)
    # knob
    b.vlathe(0, 0, [(3.4, 0.16), (3.46, 0.2), (3.58, 0.2), (3.64, 0.12)], pink, V)
    # side strap + brass bead
    b.box((0.5, -0.1, 2.68), (0.9, 0.1, 2.84), rose)
    b.box((0.8, -0.1, 2.2), (0.94, 0.1, 2.82), rose)
    b.vell(0.94, 0.0, 2.24, 0.2, 0.2, 0.2, brass, 0.1)


@item("笔袋")
def _it_pencil_case(c):
    """Plump pink pencil case: two-layer pillow body, brass zip teeth + slider + heart charm,
    lighter front panel with strawberry embroidery, woven label, stitch dashes, side tab."""
    b = c.boxes()
    V = 0.11
    pink = "#F7A8C0"
    cm_m = cm(pink, 0.86, 0.08)
    cm_hi = cm(K.lighten(pink, 0.34), 0.86, 0.08)
    cm_lo = cm(K.darken(pink, 0.16), 0.86, 0.08)
    cream = cm("#FFF4E2", 0.86, 0.08)
    brass = br()
    brass_hi = br(hi=True)
    # body: two plump layers
    b.vpillow(0, 0, 0.0, 0.86, 3.55, 1.66, 0.62, cm_m, v=V, p=3.0, fmin=0.42)
    b.vpillow(0, 0, 0.8, 1.0, 3.1, 1.28, 0.42, cm_hi, v=V, p=3.0, fmin=0.42)
    # zip tape + teeth along the top
    b.box((-1.55, -0.17, 0.965), (1.55, -0.075, 0.995), cm_lo)
    b.box((-1.55, 0.075, 0.965), (1.55, 0.17, 0.995), cm_lo)
    for k in range(20):
        zx = -1.45 + k * 0.145
        b.box((zx, -0.075, 0.98), (zx + 0.075, 0.075, 1.055), brass if k % 2 else brass_hi)
    # slider + pull + heart charm
    b.box((1.44, -0.15, 1.0), (1.64, 0.15, 1.12), brass)
    b.box((1.64, -0.07, 0.98), (1.9, 0.07, 1.07), brass_hi)
    b.vell(1.93, 0.0, 0.9, 0.17, 0.1, 0.17, cm("#E57373", 0.7, 0.18), 0.08)
    # lighter front panel (sits proud of the plump pillow bulge)
    b.box((-1.1, -0.90, 0.12), (1.1, -0.85, 0.7), cm("#FBD0DD", 0.86, 0.08))
    # strawberry embroidery (9 x 9)
    straw = ["....G....", "..GGGGG..", ".RRRRRRR.", "RRwRRRwRR", "RRRRwRRRR", "RwRRRRRwR",
             ".RRRwRRR.", "..RRRRR..", "...RRR..."]
    pixel_art(b, straw, {"G": cm("#7FB78A", 0.86, 0.1), "R": cm("#F26D7E", 0.82, 0.12), "w": cream},
              -0.25, 0.655, -0.914, 0.055, thick=0.025)
    # woven label
    b.box((0.55, -0.905, 0.22), (1.0, -0.885, 0.36), cream)
    b.box((0.62, -0.916, 0.275), (0.93, -0.905, 0.31), cm("#E87FA4", 0.86, 0.1))
    # stitch dashes along the front seam
    for k in range(9):
        sx = -1.22 + k * 0.3
        b.box((sx, -0.912, 0.7), (sx + 0.18, -0.898, 0.725), cm_lo)
    # side tab
    b.box((-1.9, -0.14, 0.48), (-1.62, 0.14, 0.66), cm_lo)


@item("午睡枕")
def _it_nap_pillow(c):
    """Sleepy nap pillow: butter pillow with lighter top pad, two round ears with pink inner,
    sleepy face (closed eyes, blush, little mouth), 'Z z' pixel marks, side tag."""
    b = c.boxes()
    V = 0.14
    butter = "#F9E2A2"
    cm_m = cm(butter, 0.88, 0.06)
    cm_top = cm("#FDEDBC", 0.88, 0.06)
    pink = cm("#F7A8B0", 0.88, 0.06)
    b.vpillow(0, 0, 0.0, 1.3, 5.8, 3.9, 1.15, cm_m, v=V, p=3.2, fmin=0.5)
    b.vpillow(0, 0.0, 1.18, 1.48, 4.9, 3.1, 0.95, cm_top, v=V, p=3.0, fmin=0.55)
    # ears
    for sx in (-1, 1):
        b.vell(sx * 2.15, 1.05, 1.22, 0.72, 0.44, 0.72, cm_m, 0.16)
        b.vell(sx * 2.15, 0.72, 1.26, 0.38, 0.15, 0.42, pink, 0.14)
    # sleepy face
    face = ["..e.e...m.m...e.e..", "...e.....m.....e...", ".bb............bb.."]
    pal = {"e": cm("#6B5648", 0.72, 0.16), "m": cm("#8A5F52", 0.76, 0.14), "b": pink}
    pixel_art(b, face, pal, -1.52, 0.86, -1.975, 0.16, thick=0.13)
    # Z z marks on the top pad
    Zb = ["ZZZZZ", "...Z.", "..Z..", ".Z...", "ZZZZZ"]
    zs = ["zzz", ".z.", "zzz"]
    top_art(b, Zb, {"Z": cm("#FFFBF2", 0.88, 0.08)}, 1.3, 0.55, 1.48, 0.14, thick=0.035)
    top_art(b, zs, {"z": cm("#9DB9D6", 0.86, 0.1)}, 1.98, 0.95, 1.465, 0.115, thick=0.035)
    # side tag
    b.box((2.82, -0.2, 0.5), (2.98, 0.25, 0.72), cm("#FFF4E2", 0.88, 0.08))
    b.box((2.98, -0.1, 0.57), (3.0, 0.15, 0.65), cm("#E87FA4", 0.86, 0.1))


@item("草莓牛奶")
def _it_strawberry_milk(c):
    """Strawberry milk carton: pink box, cream label with strawberry pixel art + heart, stepped
    gable roof, pink ridge fin, striped bendy straw."""
    b = c.boxes()
    pink = "#F7A8B8"
    cm_p = cm(pink, 0.68, 0.18)
    cm_p_d = cm(K.darken(pink, 0.14), 0.7, 0.16)
    cream = cm("#FFF8EA", 0.78, 0.12)
    white = cm("#FFF8EA", 0.8, 0.1)
    white_s = cm("#F3EAD8", 0.8, 0.1)
    # body
    b.vrrect(0, 0, 0.0, 0.1, 1.4, 1.4, 0.14, cm_p_d, v=0.12)
    b.vrrect(0, 0, 0.1, 1.92, 1.38, 1.38, 0.14, cm_p, v=0.12)
    # label
    b.box((-0.6, -0.702, 0.2), (0.6, -0.68, 1.56), cream)
    straw = ["....G....", "..GGGGG..", ".RRRRRRR.", "RRwRRRwRR", "RRRRwRRRR", "RwRRRRRwR", ".RRRwRRR.", "..RRRRR..", "...RRR..."]
    pixel_art(b, straw, {"G": cm("#7FB78A", 0.84, 0.1), "R": cm("#F26D7E", 0.78, 0.14), "w": white},
              -0.52, 1.5, -0.725, 0.115, thick=0.02)
    pixel_art(b, HEART4, {"X": cm("#E57373", 0.78, 0.14)}, -0.12, 0.44, -0.725, 0.06, thick=0.02)
    # side print
    b.box((0.692, -0.25, 0.45), (0.708, 0.25, 1.45), cream)
    b.box((0.705, -0.16, 1.0), (0.72, 0.16, 1.3), cm("#E57373", 0.78, 0.14))
    b.box((0.705, -0.16, 0.72), (0.72, 0.08, 0.92), cm("#E57373", 0.78, 0.14))
    # stepped gable roof
    b.box((-0.66, -0.64, 1.92), (0.66, 0.64, 2.14), white)
    b.box((-0.66, -0.48, 2.14), (0.66, 0.48, 2.36), white_s)
    b.box((-0.66, -0.3, 2.36), (0.66, 0.3, 2.58), white)
    b.box((-0.66, -0.14, 2.58), (0.66, 0.14, 2.72), white_s)
    # ridge fin
    b.box((-0.69, -0.07, 2.72), (0.69, 0.07, 3.0), cm_p)
    b.box((-0.69, -0.07, 2.96), (0.69, 0.07, 3.02), cm("#FBC4D0", 0.66, 0.18))
    # striped bendy straw
    for (z0, z1, c) in [(2.2, 2.42, white), (2.42, 2.62, cm_p), (2.62, 2.82, white), (2.82, 3.02, cm_p)]:
        b.box((0.22, 0.26, z0), (0.42, 0.46, z1), c if not isinstance(c, str) else cm(c, 0.7, 0.18))
    b.box((0.42, 0.26, 2.94), (0.62, 0.46, 3.14), cm_p)
    b.box((0.62, 0.26, 2.94), (0.78, 0.46, 3.14), white)
    b.box((0.78, 0.26, 2.94), (0.94, 0.46, 3.14), cm_p)


@item("铜铃")
def _it_bell(c):
    """Brass hand bell: lathed bell body with bright bands, dark mouth interior, brass top collar,
    turned wooden handle with highlight rings, pink bow at the handle base."""
    b = c.boxes()
    V = 0.1
    brass = br()
    brass_hi = br(hi=True)
    wood = cm("#C99B6D", 0.72, 0.2)
    wood_hi = cm("#E8C89A", 0.68, 0.22)
    tie = cm(CURTAIN_TIE, 0.88, 0.08)
    tie_hi = cm(K.lighten(CURTAIN_TIE, 0.28), 0.88, 0.08)
    # dark mouth interior
    b.vdisc(0, 0, 0.0, 0.065, 0.74, mat=cm("#8A6A3A", 0.5, 0.3), v=V)
    # bell body (taller, slimmer lathe profile)
    b.vlathe(0, 0, [(0.06, 0.88), (0.18, 0.92), (0.34, 0.84), (0.78, 0.72), (1.24, 0.62), (1.56, 0.54),
                    (1.78, 0.4), (1.9, 0.24), (1.96, 0.16)], brass, V)
    # bright bands
    b.vring(0, 0, 0.34, 0.46, 0.9, rx_in=0.45, mat=brass_hi, v=V)
    b.vring(0, 0, 1.26, 1.36, 0.7, rx_in=0.38, mat=brass_hi, v=V)
    # collar
    b.vlathe(0, 0, [(1.96, 0.2), (2.0, 0.3), (2.14, 0.3), (2.18, 0.22)], brass_hi, V)
    # turned wooden handle
    b.vlathe(0, 0, [(2.18, 0.18), (2.24, 0.23), (2.46, 0.27), (2.62, 0.23), (2.68, 0.2),
                    (2.84, 0.23), (3.0, 0.21), (3.1, 0.15), (3.2, 0.08)], wood, V)
    b.vring(0, 0, 2.42, 2.52, 0.31, rx_in=0.1, mat=wood_hi, v=V)
    b.vring(0, 0, 2.84, 2.94, 0.27, rx_in=0.08, mat=wood_hi, v=V)
    # small pink bow tied at the handle base
    b.vell(-0.36, -0.2, 2.08, 0.34, 0.16, 0.24, tie_hi, 0.1)
    b.vell(0.36, -0.2, 2.08, 0.34, 0.16, 0.24, tie, 0.1)
    b.vell(0, -0.28, 2.08, 0.17, 0.15, 0.19, tie_hi, 0.1)
    b.box((-0.3, -0.3, 1.44), (-0.07, -0.16, 1.95), tie)
    b.box((0.07, -0.3, 1.56), (0.3, -0.16, 1.95), tie_hi)


@item("点名册")
def _it_roll_book(c):
    """Blue roll book (slightly rotated): cover board over cream page block, spine strip, title
    plate + text lines, tick-box grid with red checks, red stamp ring, index tabs, loose leave
    note with heart, red pencil on top."""
    b = c.boxes()
    V = 0.14
    blue = "#8FB3DC"
    cm_bl = cm(K.lighten(blue, 0.3), 0.8, 0.14)
    cm_bd = cm(K.darken(blue, 0.16), 0.8, 0.14)
    cm_sp = cm("#6E8FC2", 0.78, 0.16)
    cream = cm("#FFF8EA", 0.88, 0.08)
    red = cm("#E57373", 0.7, 0.18)
    with b.frame(T(0, 0, 0) @ RZ(-5)):
        b.vrrect(0.05, 0, 0.0, 0.12, 5.5, 3.1, 0.28, cm_bd, v=V)
        b.vrrect(0.12, 0, 0.12, 0.46, 5.24, 2.84, 0.18, cream, v=V)
        for pz in (0.2, 0.3, 0.38):
            b.box((-2.46, -1.425, pz), (2.6, -1.41, pz + 0.03), cm("#E4D7BE", 0.9, 0.06))
        b.vrrect(0.05, 0, 0.46, 0.6, 5.5, 3.1, 0.28, cm_bl, v=V)
        # spine strip
        b.box((-2.78, -1.54, 0.0), (-2.28, 1.54, 0.615), cm_sp)
        b.box((-2.8, -1.54, 0.0), (-2.76, 1.54, 0.615), cm_bl)
        # title plate + text lines
        b.box((-1.45, -0.2, 0.6), (0.55, 0.95, 0.628), cream)
        b.box((-1.25, 0.6, 0.628), (0.35, 0.8, 0.648), cm_sp)
        b.box((-1.25, 0.25, 0.628), (0.05, 0.42, 0.648), cm_sp)
        b.box((-1.25, -0.05, 0.628), (-0.35, 0.1, 0.648), cm_sp)
        # tick-box grid
        for r_i, ry in enumerate((-0.78, -0.18)):
            for c_i in range(4):
                cx = 0.95 + c_i * 0.42
                b.box((cx, ry, 0.6), (cx + 0.28, ry + 0.34, 0.62), cream)
                if (r_i + c_i) % 3 == 0:
                    b.box((cx + 0.04, ry + 0.04, 0.62), (cx + 0.24, ry + 0.3, 0.64), red)
        # red stamp ring
        b.vring(-1.95, 0.92, 0.6, 0.65, 0.42, rx_in=0.3, mat=red, v=0.1)
        b.vring(-1.95, 0.92, 0.6, 0.65, 0.16, rx_in=0.07, mat=red, v=0.08)
        # index tabs on the right edge
        b.box((2.78, -0.9, 0.16), (3.12, -0.4, 0.3), cm("#F7C8DA", 0.86, 0.1))
        b.box((2.78, -0.35, 0.3), (3.12, 0.15, 0.44), cm("#F9E2A2", 0.86, 0.1))
        b.box((2.78, 0.2, 0.44), (3.12, 0.7, 0.58), cm("#A9DCC6", 0.86, 0.1))
        # loose leave note
        with b.frame(T(0.55, -1.05, 0.6) @ RZ(9)):
            b.box((-1.0, -0.62, 0.0), (1.0, 0.62, 0.035), cm("#FFF6E0", 0.9, 0.06))
            b.box((-0.78, 0.28, 0.035), (0.4, 0.44, 0.052), cm("#9B86A8", 0.86, 0.08))
            b.box((-0.78, -0.02, 0.035), (0.15, 0.12, 0.052), cm("#9B86A8", 0.86, 0.08))
            with b.frame(T(0.55, -0.3, 0.035) @ RX(-90)):
                pixel_art(b, HEART4, {"X": red}, -0.18, 0.18, -0.018, 0.09, thick=0.018)
        # red pencil lying on the cover
        with b.frame(T(-1.5, -0.98, 0.6) @ RZ(24)):
            b.box((-1.1, -0.11, 0.0), (0.9, 0.11, 0.22), red)
            b.box((-1.1, -0.11, 0.16), (0.9, 0.11, 0.22), cm("#F4A09A", 0.68, 0.2))
            b.box((0.9, -0.09, 0.02), (1.12, 0.09, 0.2), cm("#F3D9A8", 0.8, 0.1))
            b.box((1.12, -0.05, 0.06), (1.26, 0.05, 0.16), cm("#4A3F46", 0.6, 0.2))
            b.box((-1.26, -0.1, 0.02), (-1.1, 0.1, 0.2), cmat(BRASS, 0.4, 0.4, 0.45))
            b.box((-1.48, -0.09, 0.04), (-1.26, 0.09, 0.18), cm("#F7A8C0", 0.86, 0.1))


@item("笔筒")
def _it_pen_cup(c):
    """Butter ceramic pen cup (hollow lathe): rolled rim, pink lip ring, white band, pink heart;
    five pieces of stationery inside (coral pencil, mint ballpoint, blue ruler, brush, marker)."""
    b = c.boxes()
    V = 0.1
    yel = "#F9E2A2"
    b.vlathe(0, 0, [(0.0, 0.6), (0.06, 0.7), (0.16, 0.76), (1.42, 0.76), (1.56, 0.8), (1.72, 0.8), (1.8, 0.74)],
             cm(yel, 0.42, 0.3), V, hole_at=(0.3, 0.58))
    b.vring(0, 0, 1.0, 1.26, 0.82, rx_in=0.6, mat=cm("#FFF8EA", 0.42, 0.3), v=V)
    b.vring(0, 0, 1.62, 1.76, 0.88, rx_in=0.62, mat=cm("#F7A8C0", 0.45, 0.3), v=V)
    pixel_art(b, HEART5, {"X": cm("#F29BBE", 0.5, 0.28)}, -0.35, 1.24, -0.83, 0.14, thick=0.025)
    # 1. coral pencil
    with b.frame(T(-0.25, 0.08, 0.3) @ RY(13) @ RX(-7)):
        b.box((-0.13, -0.13, 0.0), (0.13, 0.13, 2.5), cm("#E57373", 0.66, 0.2))
        b.box((-0.13, -0.13, 2.1), (-0.02, 0.13, 2.5), cm("#F4A09A", 0.64, 0.22))
        b.box((-0.1, -0.1, 2.5), (0.1, 0.1, 2.72), cm("#F3D9A8", 0.8, 0.1))
        b.box((-0.05, -0.05, 2.72), (0.05, 0.05, 2.86), cm("#4A3F46", 0.6, 0.2))
    # 2. mint ballpoint with cream cap & clip
    with b.frame(T(0.22, -0.06, 0.3) @ RY(-9) @ RX(7)):
        b.box((-0.11, -0.11, -0.2), (0.11, 0.11, 1.78), cm("#A9DCC6", 0.58, 0.24))
        b.box((-0.04, -0.04, -0.36), (0.04, 0.04, -0.2), br())
        b.box((-0.13, -0.13, 1.78), (0.13, 0.13, 2.46), cm("#FFF4E2", 0.6, 0.24))
        b.box((0.13, -0.045, 1.92), (0.175, 0.045, 2.4), cm("#FFF4E2", 0.6, 0.24))
    # 3. blue ruler
    with b.frame(T(0.0, 0.36, 0.3) @ RY(4) @ RX(13)):
        b.box((-0.42, -0.06, 0.0), (0.42, 0.06, 2.75), cm("#A9CDEC", 0.6, 0.22))
        for k in range(6):
            xe = -0.2 if k % 2 == 0 else -0.28
            b.box((-0.42, -0.075, 0.32 + k * 0.4), (xe, -0.06, 0.38 + k * 0.4), cm("#6E8FBF", 0.6, 0.2))
    # 4. brush
    with b.frame(T(-0.02, -0.3, 0.3) @ RY(3) @ RX(5)):
        b.box((-0.09, -0.09, 0.0), (0.09, 0.09, 2.9), cm("#C99B6D", 0.74, 0.18))
        b.box((-0.105, -0.105, 2.9), (0.105, 0.105, 3.14), br())
        b.box((-0.125, -0.125, 3.14), (0.125, 0.125, 3.38), cm("#6B5648", 0.8, 0.12))
        b.box((-0.09, -0.09, 3.38), (0.09, 0.09, 3.56), cm("#5A4638", 0.8, 0.12))
    # 5. pink marker
    with b.frame(T(0.36, 0.26, 0.3) @ RY(11) @ RX(-9)):
        b.box((-0.16, -0.16, 0.0), (0.16, 0.16, 1.78), cm("#F7A8C0", 0.6, 0.22))
        b.box((-0.16, -0.16, 0.66), (0.16, 0.16, 0.92), cm("#FFF4E2", 0.6, 0.24))
        b.box((-0.18, -0.18, 1.78), (0.18, 0.18, 2.52), cm("#E98FAB", 0.58, 0.24))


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
        b = IK.VoxBuilder(nm)
        self.builders.append(b)
        return b

    def plane(self, suffix, facing, center, w, h, mat, repeat=(1.0, 1.0)):
        nm = (self.name + "_tex") if suffix is None else f"{self.name}_{suffix}"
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
        assert xs and ys and zs, f"{self.name}: empty item"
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
                src = os.path.join(LEGACY_TEX_DIR, fn)
                if os.path.exists(src):
                    shutil.copyfile(src, dst)
            assert os.path.exists(dst), f"missing texture for {name}: {dst}"
        K.TEX_DIR = dst_dir
    else:
        K.TEX_DIR = ITEMS_DIR  # placeholder only; untextured items never call tmat()


def _paper_backdrop(studio, ctr, maxd):
    """Warm paper wall behind flat/under previews so the 720x720 frame reads as a sheet."""
    ext = maxd * 8.0 + 1.5
    ybg = ctr.y + maxd * 0.9 + 0.3
    b = MeshBuilder("Studio_Backdrop")
    b.box(((ctr.x - ext) / U, (ybg) / U, (ctr.z - ext) / U),
          ((ctr.x + ext) / U, (ybg + 0.05) / U, (ctr.z + ext) / U),
          cmat("#E8D9C3", 0.95, 0.02))
    ob = b.build(studio)
    for o in (ob if isinstance(ob, (list, tuple)) else [ob]):
        try:
            o.visible_shadow = False   # clean paper wall: no soft blob shadow from the item
        except Exception:
            pass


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
        # floor-standing items: a soft ground square catches the contact shadow
        ext = maxd * 8.0 + 1.5
        b = MeshBuilder("Studio_Ground")
        b.box(((ctr.x - ext) / U, (ctr.y - ext) / U, (bmin.z - 0.004) / U),
              ((ctr.x + ext) / U, (ctr.y + ext) / U, (bmin.z - 0.0005) / U),
              cmat("#DCD2BF", 0.95, 0.04))
        b.build(studio)
    else:
        _paper_backdrop(studio, ctr, maxd)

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

    suns = [("Sun_Key", (0.36, 0.66, -0.62), 2.4, (1.0, 0.95, 0.86), 22.0),
            ("Sun_Fill", (-0.58, 0.44, -0.30), 0.70, (0.88, 0.92, 1.0), 40.0),
            ("Sun_Rim", (-0.10, -0.70, -0.42), 0.80, (1.0, 0.97, 0.92), 30.0)]
    if view == "under":
        # ceiling piece: the camera looks up, so bring the key/fill lights from below too
        suns = [(nm, (dx, dy, -dz), e, col, ang) for (nm, (dx, dy, dz), e, col, ang) in suns]
    for s in suns:
        add_sun(*s)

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
    scene["version"] = "v10"
    scene["source"] = "独立物品 · v10 体素精修重设计 · scripts/build_items.py"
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
    names = [s["name"] for s in ITEMS]
    assert len(names) == len(set(names)), "duplicate item names in ITEMS"
    print(f"[items] building {len(specs)} / {len(ITEMS)} items (render={do_render})")
    for spec in specs:
        build_item(spec, do_render=do_render)
    print("[items] done:", ", ".join(s["name"] for s in specs))


if __name__ == "__main__":
    main()