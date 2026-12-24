"""Builds the 温馨高一（3）班 voxel classroom scene -> 教室/教室.blend

  * room shell 174 x 192 x 62 px (9.79 x 10.80 x 3.49 m), cream walls + wood wainscot + warm
    plank floor, 3 wide sunlit windows (44 px) on the +X wall, wooden door + hooks + photo wall
    on the -X wall
  * front wall: 75-inch 一体机 (welcome slide) flanked by two mint green boards, chalk trays,
    wall clock, speakers, raised podium + teacher desk
  * 8 big two-seat desks (33 x 12 px, 16 px per seat, 1 px 同桌 seam) + 16 pastel chairs in
    4 columns x 4 rows; 15 named classmates (from 角色/<名字>/<名字>.blend) + 思艺 seated
    (思艺 bottom-left = window side back row, her deskmate is 林伊伊), 1 teacher 沈知夏
    waving at the podium; 吴天宇 naps on his big desk with a nap pillow
  * cozy back wall: cork bulletin board「我们的高一（3）班」(96 x 38.4) + pennant garland +
    fairy lights, 108 px reading bench with 9 cubbies, cushions & plush bear, tall bookshelf
    「图书角」, living-room nook (beanbag, low table, floor lamp, floor cushions, big plants),
    window-sill plants, hanging bags, poster, desk books / mugs / bottles / plants
Run:  blender --background --factory-startup --python scripts/build_classroom.py
"""
import math
import os
import random
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import classroom_kit as K  # noqa: E402
import classmates_roster as ROSTER  # noqa: E402
import poses  # noqa: E402
from classroom_kit import U, cmat, emat, tmat, MeshBuilder, textured_plane  # noqa: E402

ROOT = os.path.dirname(HERE)
CLS_DIR = os.path.join(ROOT, "教室")
BLEND = os.path.join(CLS_DIR, "教室.blend")
for _d in ("renders", "exports", "textures"):
    os.makedirs(os.path.join(CLS_DIR, _d), exist_ok=True)

# ----------------------------------------------------------------------------
# Geometry constants (px)
# ----------------------------------------------------------------------------
X0, X1 = -87.0, 87.0          # interior width  (9.79 m)  -- v4：174 px 宽
YF, YB = -52.0, 140.0         # interior depth  (10.80 m) -- 192 px 深（4 排 + 更深的阅读区）
ZT = 62.0                     # ceiling height  (3.4875 m)
WT = 3.0                      # wall thickness

WINS = [(-34.0, 10.0), (22.0, 66.0), (78.0, 122.0)]    # +X wall openings (y ranges, 44 px wide each)
WIN_Z0, WIN_Z1 = 19.0, 46.0
DOOR_Y0, DOOR_Y1, DOOR_Z1 = -49.0, -34.0, 38.0
PLAT_Z = 2.95                  # podium platform top
PLAT_Y = -38.5                 # front edge of the podium platform

DESK_FRONT = [-24.0, 8.0, 40.0, 72.0]   # 4 rows, pitch 32 px (1.80 m)
CHAIR_DY = 16.5                # chair centre = desk front + 16.5  ->  cy = -7.5 / 24.5 / 56.5 / 88.5
COL_X = [-43.0, -26.0, 26.0, 43.0]      # 4 columns: door pair (-43,-26) + window pair (26,43)
                                        #   pair gap 1 px, centre aisle 36 px, wall margins 36 px
SEAT_TOP = 7.62                # top of chair cushion
DESK_TOP = 13.5
DESK_HW = 16.5                 # half width of one two-seat desk (16 px per seat + 1 px seam)
DESK_D = 12.0                  # desk depth (0.675 m -- roomy enough to fold arms and nap)

# ----------------------------------------------------------------------------
# Palette
# ----------------------------------------------------------------------------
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

rng = random.Random(20261219)

# ----------------------------------------------------------------------------
# Open the existing master scene: keep 思艺 + her material, drop the dark studio & NPC base
# ----------------------------------------------------------------------------
bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "主场景", "voxel_characters.blend"))
try:
    bpy.context.preferences.filepaths.save_version = 0
except Exception:
    pass
scene = bpy.context.scene
scene.name = "Classroom_Grade10_Class3"
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0
scene.frame_start = 1
scene.frame_end = 1

for cname in ("Studio", "NPC_Base"):
    c = bpy.data.collections.get(cname)
    if c is not None:
        for ob in list(c.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        bpy.data.collections.remove(c)
for act in list(bpy.data.actions):
    bpy.data.actions.remove(act)
for w in list(bpy.data.worlds):
    bpy.data.worlds.remove(w)


def make_coll(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


COL_ARCH = make_coll("Classroom_Arch")
COL_FURN = make_coll("Classroom_Furniture")
COL_DECOR = make_coll("Classroom_Decor")
COL_STU = make_coll("Students")
COL_TEA = make_coll("Teacher")
COL_LIGHT = make_coll("Classroom_Lights")
COL_CAM = make_coll("Classroom_Camera")

# ============================================================================
# 1. ARCHITECTURE
# ============================================================================
arch = MeshBuilder("CL_Architecture")

# ---- floor planks (run along X, varied tones) ----
y = YF - 3.0
row = 0
while y < YB + 3.0:
    y1 = min(YB + 3.0, y + 5.2)
    x = X0 - 3.0 + (row % 2) * 14.0
    while x < X1 + 3.0:
        plen = rng.choice([24.0, 30.0, 38.0, 44.0, 52.0])
        x1 = min(X1 + 3.0, x + plen)
        arch.box((x, y, -0.8), (x1, y1, 0.0), cmat(rng.choice(FLOORS), 0.72, 0.22))
        x = x1
    y = y1
    row += 1

# ---- ceiling + beams (separate object so cutaway renders can hide the roof) ----
ceilb = MeshBuilder("CL_Ceiling")
ceilb.box((X0 - 3, YF - 3, ZT), (X1 + 3, YB + 3, ZT + 2.0), cmat(CEIL, 0.9, 0.08))
for by in (-12.0, 28.0, 68.0, 108.0):
    ceilb.box((X0, by - 1.5, ZT - 2.6), (X1, by + 1.5, ZT), cmat(BEAM, 0.8, 0.14))
# ceiling light panels (visual) -- 10 panels in 2 columns x 5 bays
LIGHT_XS = (-42.0, 42.0)
LIGHT_YS = (-32.0, 8.0, 48.0, 88.0, 124.0)
for lx in LIGHT_XS:
    for ly in LIGHT_YS:
        ceilb.box((lx - 8.2, ly - 3.0, ZT - 0.7), (lx + 8.2, ly + 3.0, ZT - 0.05), cmat("#EFE7D6", 0.8, 0.12))
        ceilb.box((lx - 7.2, ly - 2.1, ZT - 1.32), (lx + 7.2, ly + 2.1, ZT - 0.68), emat("#FFF3D8", 3.2))

# ---- front wall (y -53..-50) ----
arch.box((X0 - 3, YF - 3, 0), (X1 + 3, YF, ZT), cmat(WALL, 0.92, 0.06))
arch.box((X0, YF, 0), (X1, YF + 0.6, 16.0), cmat(WAINSCOT, 0.82, 0.14))
arch.box((X0, YF, 0), (X1, YF + 0.85, 1.8), cmat(BASEBOARD, 0.78, 0.16))
arch.box((X0, YF, 15.4), (X1, YF + 0.95, 16.5), cmat(RAIL, 0.85, 0.12))

# ---- back wall (y 52..55) ----
arch.box((X0 - 3, YB, 0), (X1 + 3, YB + 3, ZT), cmat(WALL, 0.92, 0.06))
arch.box((X0, YB - 0.6, 0), (X1, YB, 16.0), cmat(WAINSCOT, 0.82, 0.14))
arch.box((X0, YB - 0.85, 0), (X1, YB, 1.8), cmat(BASEBOARD, 0.78, 0.16))
arch.box((X0, YB - 0.95, 15.4), (X1, YB, 16.5), cmat(RAIL, 0.85, 0.12))

# ---- -X wall (door wall) with door opening ----
arch.box((X0 - 3, YF - 3, 0), (X0, DOOR_Y0, ZT), cmat(WALL, 0.92, 0.06))
arch.box((X0 - 3, DOOR_Y1, 0), (X0, YB + 3, ZT), cmat(WALL, 0.92, 0.06))
arch.box((X0 - 3, DOOR_Y0, DOOR_Z1), (X0, DOOR_Y1, ZT), cmat(WALL, 0.92, 0.06))
for ya, yb in [(YF, DOOR_Y0), (DOOR_Y1, YB)]:
    arch.box((X0, ya, 0), (X0 + 0.6, yb, 16.0), cmat(WAINSCOT, 0.82, 0.14))
    arch.box((X0, ya, 0), (X0 + 0.85, yb, 1.8), cmat(BASEBOARD, 0.78, 0.16))
    arch.box((X0, ya, 15.4), (X0 + 0.95, yb, 16.5), cmat(RAIL, 0.85, 0.12))

# ---- +X wall (window wall) ----
arch.box((X1, YF - 3, 0), (X1 + WT, YB + 3, WIN_Z0), cmat(WALL, 0.92, 0.06))
arch.box((X1, YF - 3, WIN_Z1), (X1 + WT, YB + 3, ZT), cmat(WALL, 0.92, 0.06))
pillars = [(YF - 3, WINS[0][0])] + [(WINS[i][1], WINS[i + 1][0]) for i in range(len(WINS) - 1)] + [(WINS[-1][1], YB + 3)]
for ya, yb in pillars:
    arch.box((X1, ya, WIN_Z0), (X1 + WT, yb, WIN_Z1), cmat(WALL, 0.92, 0.06))
arch.box((X1 - 0.6, YF, 0), (X1, YB, 16.0), cmat(WAINSCOT, 0.82, 0.14))
arch.box((X1 - 0.85, YF, 0), (X1, YB, 1.8), cmat(BASEBOARD, 0.78, 0.16))
arch.box((X1 - 0.95, YF, 15.4), (X1, YB, 16.5), cmat(RAIL, 0.85, 0.12))

# ---- windows: sill, frame, mullions, curtain rod + tied curtains ----
fr = cmat(FRAME_W, 0.82, 0.14)
cur = cmat(CURTAIN, 0.9, 0.06)
cur2 = cmat(K.lighten(CURTAIN, 0.35), 0.9, 0.06)
tie = cmat(CURTAIN_TIE, 0.88, 0.08)
for (wy0, wy1) in WINS:
    # sill
    arch.box((X1 - 1.6, wy0 - 1.4, WIN_Z0 - 0.55), (X1 + 1.6, wy1 + 1.4, WIN_Z0 + 0.05), cmat(WOOD_L, 0.75, 0.18))
    # frame
    arch.box((X1 - 0.3, wy0, WIN_Z0), (X1 + 1.2, wy0 + 1.0, WIN_Z1), fr)
    arch.box((X1 - 0.3, wy1 - 1.0, WIN_Z0), (X1 + 1.2, wy1, WIN_Z1), fr)
    arch.box((X1 - 0.3, wy0 + 1.0, WIN_Z1 - 1.0), (X1 + 1.2, wy1 - 1.0, WIN_Z1), fr)
    arch.box((X1 - 0.3, wy0 + 1.0, WIN_Z0), (X1 + 1.2, wy1 - 1.0, WIN_Z0 + 0.85), fr)
    mid = (wy0 + wy1) * 0.5
    arch.box((X1 - 0.2, mid - 0.45, WIN_Z0 + 0.85), (X1 + 1.0, mid + 0.45, WIN_Z1 - 1.0), fr)
    arch.box((X1 - 0.2, wy0 + 1.0, 31.8), (X1 + 1.0, wy1 - 1.0, 32.6), fr)
    # curtain rod
    arch.box((X1 - 2.3, wy0 - 2.6, 47.5), (X1 - 1.5, wy1 + 2.6, 48.3), cmat(WOOD_M, 0.6, 0.25))
    # side curtains (top drape, tie band, skirt)
    for side in (0, 1):
        if side == 0:
            ya, yb = wy0 - 1.6, wy0 + 4.6
            yt0, yt1 = wy0 - 1.3, wy0 + 2.8
            ys0, ys1 = wy0 - 1.6, wy0 + 4.2
        else:
            ya, yb = wy1 - 4.6, wy1 + 1.6
            yt0, yt1 = wy1 - 2.8, wy1 + 1.3
            ys0, ys1 = wy1 - 4.2, wy1 + 1.6
        arch.box((X1 - 2.6, ya, 32.0), (X1 - 1.65, yb, 47.6), cur)
        arch.box((X1 - 2.66, ya + 0.5, 32.0), (X1 - 1.7, ya + 1.5, 47.6), cur2)  # fold highlight
        arch.box((X1 - 2.75, yt0, 29.3), (X1 - 1.6, yt1, 32.0), tie)
        arch.box((X1 - 2.6, ys0, 19.2), (X1 - 1.65, ys1, 29.3), cur)
        arch.box((X1 - 2.66, ys0 + 0.5, 19.2), (X1 - 1.7, ys0 + 1.5, 29.3), cur2)

# ---- door (on -X wall) ----
arch.box((X0 - 0.1, DOOR_Y0 - 0.7, 0), (X0 + 0.85, DOOR_Y0, DOOR_Z1 + 0.7), cmat(FRAME_W, 0.8, 0.15))
arch.box((X0 - 0.1, DOOR_Y1, 0), (X0 + 0.85, DOOR_Y1 + 0.7, DOOR_Z1 + 0.7), cmat(FRAME_W, 0.8, 0.15))
arch.box((X0 - 0.1, DOOR_Y0, DOOR_Z1), (X0 + 0.85, DOOR_Y1, DOOR_Z1 + 0.7), cmat(FRAME_W, 0.8, 0.15))
arch.box((X0 - 2.0, DOOR_Y0 + 0.1, 0.0), (X0 - 0.45, DOOR_Y1 - 0.1, DOOR_Z1 - 0.2), cmat("#C99B6D", 0.78, 0.16))
# frosted window pane in door
arch.box((X0 - 0.47, DOOR_Y0 + 3.2, 22.0), (X0 - 0.34, DOOR_Y1 - 3.2, 33.8), emat("#FFF0D2", 1.1))
arch.box((X0 - 0.5, DOOR_Y0 + 2.5, 33.8), (X0 - 0.38, DOOR_Y1 - 2.5, 34.6), cmat(WOOD_D, 0.78, 0.16))
arch.box((X0 - 0.5, DOOR_Y0 + 2.5, 21.2), (X0 - 0.38, DOOR_Y1 - 2.5, 22.0), cmat(WOOD_D, 0.78, 0.16))
arch.box((X0 - 0.5, DOOR_Y0 + 2.5, 22.0), (X0 - 0.38, DOOR_Y0 + 3.2, 33.8), cmat(WOOD_D, 0.78, 0.16))
arch.box((X0 - 0.5, DOOR_Y1 - 3.2, 22.0), (X0 - 0.38, DOOR_Y1 - 2.5, 33.8), cmat(WOOD_D, 0.78, 0.16))
# lower inset panel
arch.box((X0 - 0.47, DOOR_Y0 + 3.2, 5.0), (X0 - 0.34, DOOR_Y1 - 3.2, 17.8), cmat("#D9B184", 0.78, 0.16))
# handle
arch.box((X0 - 0.35, DOOR_Y1 - 2.9, 16.0), (X0 - 0.05, DOOR_Y1 - 1.7, 18.2), cmat("#E8C36A", 0.4, 0.4, 0.4))
arch.box((X0 - 0.05, DOOR_Y1 - 2.55, 16.6), (X0 + 0.75, DOOR_Y1 - 2.05, 17.6), cmat("#E8C36A", 0.4, 0.4, 0.4))

arch_obj = arch.build(COL_ARCH)
ceil_obj = ceilb.build(COL_ARCH)

# ---- outside window backdrop (emissive sky / hills / school building) ----
textured_plane("CL_WindowView", "-X", (X1 + 18.0, 44.0, 33.0), 232.0, 112.0,
               tmat("window_view", "window_view.png", emit=1.55, rough=0.9), COL_ARCH)

# ============================================================================
# 2. FURNITURE
# ============================================================================
furn = MeshBuilder("CL_Furniture")


def add_double_desk(b, cx, df):
    """One big two-seat desk for a pair of deskmates: 33 x 12 px top (z 13.5), 16 px per seat,
    a 1 px seam down the middle, two roomy book boxes, 6 metal legs.  Deep enough to nap on."""
    xa, xb = cx - DESK_HW, cx + DESK_HW
    top = cmat(WOOD_L, 0.72, 0.2)
    edge = cmat(WOOD_M, 0.72, 0.2)
    b.box((xa, df, 12.7), (xb, df + DESK_D, DESK_TOP), top)
    b.box((xa - 0.06, df - 0.1, 12.86), (xb + 0.06, df + 0.1, DESK_TOP), edge)                      # front band
    b.box((xa - 0.06, df + DESK_D - 0.1, 12.86), (xb + 0.06, df + DESK_D + 0.02, DESK_TOP), edge)   # back band
    b.box((xa - 0.06, df, 12.86), (xa + 0.02, df + DESK_D, DESK_TOP), edge)                         # left band
    b.box((xb - 0.02, df, 12.86), (xb + 0.06, df + DESK_D, DESK_TOP), edge)                         # right band
    b.box((cx - 0.16, df + 0.04, DESK_TOP), (cx + 0.16, df + DESK_D - 0.04, DESK_TOP + 0.03), edge)  # 同桌中缝
    # under-desk book boxes (one per seat) with recessed handles
    for sgn in (-1, 1):
        sx0, sx1 = (cx + 0.8, xb - 1.15) if sgn > 0 else (xa + 1.15, cx - 0.8)
        b.box((sx0, df + 0.9, 10.25), (sx1, df + DESK_D - 1.45, 12.7), cmat(WOOD_M, 0.78, 0.16))
        b.box((sx0 + 1.1, df + DESK_D - 1.47, 10.85), (sx1 - 1.1, df + DESK_D - 1.37, 12.2), cmat(WOOD_K, 0.82, 0.12))
    # legs (metal) with darker feet: 4 outer + 2 middle; long cross bars front/back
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
    # seat + cushion
    b.box((cx - 3.6, cy - 3.6, 6.55), (cx + 3.6, cy + 3.6, 7.45), c)
    b.box((cx - 3.4, cy - 3.4, 7.45), (cx + 3.4, cy + 3.4, SEAT_TOP), c_hi)
    # legs: front pair short, back pair run up to the backrest
    for sx in (-1, 1):
        b.box((cx + sx * 3.35 - 0.38, cy - 3.45, 0.7), (cx + sx * 3.35 + 0.38, cy - 2.69, 6.55), mt)
        b.box((cx + sx * 3.35 - 0.4, cy - 3.47, 0.0), (cx + sx * 3.35 + 0.4, cy - 2.67, 0.7), md)
        b.box((cx + sx * 3.35 - 0.38, cy + 2.69, 0.7), (cx + sx * 3.35 + 0.38, cy + 3.45, 15.3), mt)
        b.box((cx + sx * 3.35 - 0.4, cy + 2.67, 0.0), (cx + sx * 3.35 + 0.4, cy + 3.47, 0.7), md)
    # backrest + soft pad
    b.box((cx - 3.6, cy + 3.05, 10.3), (cx + 3.6, cy + 3.78, 15.55), c)
    b.box((cx - 3.15, cy + 2.82, 10.9), (cx + 3.15, cy + 3.05, 15.0), c_hi)
    b.box((cx - 3.72, cy + 3.0, 15.3), (cx + 3.72, cy + 3.82, 15.75), c_hi)


# ---- podium platform + teacher desk ----
PLAT_X1 = 46.0
furn.box((X0 + 1, YF, 0), (PLAT_X1 - 0.25, PLAT_Y + 0.25, PLAT_Z - 0.45), cmat(WOOD_M, 0.78, 0.16))
furn.box((X0 + 0.6, YF, PLAT_Z - 0.45), (PLAT_X1, PLAT_Y, PLAT_Z), cmat(WOOD_L, 0.72, 0.18))
furn.box((X0 + 1, PLAT_Y - 0.02, PLAT_Z - 0.45), (PLAT_X1 - 0.25, PLAT_Y + 0.25, PLAT_Z + 0.02), cmat(WOOD_D, 0.76, 0.16))
# teacher desk (讲桌), centred x = -12, top z 18.2
TD_X0, TD_X1, TD_Y0, TD_Y1 = -21.0, -3.0, -47.4, -40.2
furn.box((TD_X0 + 2.2, TD_Y0 + 0.3, PLAT_Z), (TD_X1 - 1.2, TD_Y1 - 0.5, 5.4), cmat(WOOD_D, 0.8, 0.14))
furn.box((TD_X0 + 1.0, TD_Y0 + 0.1, 5.4), (TD_X1 - 1.0, TD_Y1 - 0.2, 16.6), cmat(WOOD_M, 0.78, 0.16))
furn.box((TD_X0, TD_Y0, 16.6), (TD_X1, TD_Y1, 18.2), cmat(WOOD_L, 0.7, 0.2))
furn.box((TD_X0 + 0.05, TD_Y0 + 0.05, 16.2), (TD_X1 - 0.05, TD_Y1 - 0.05, 16.62), cmat(WOOD_D, 0.76, 0.16))
furn.box((TD_X0 + 3.2, TD_Y1 - 0.22, 7.2), (TD_X1 - 3.2, TD_Y1 + 0.18, 15.2), cmat(WOOD_L, 0.74, 0.18))

# ---- 8 big two-seat desks + 16 chairs (4 columns x 4 rows) ----
seat_colors = []
for r, df in enumerate(DESK_FRONT):
    cy = df + CHAIR_DY
    for c, dx in enumerate(COL_X):
        if c in (0, 2):     # one double desk per pair: (-43,-26) and (26,43)
            add_double_desk(furn, (COL_X[c] + COL_X[c + 1]) * 0.5, df)
        ci = (c + r * 2 + (c // 2)) % 6
        col = CHAIR_COLORS[ci]
        if seat_colors and col == seat_colors[-1]:
            col = CHAIR_COLORS[(ci + 1) % 6]
        seat_colors.append(col)
        add_chair(furn, dx, cy, col)

# ---- tall bookshelf (back-right corner, 34 px wide) ----
BS_X0, BS_X1, BS_Y0, BS_Y1, BS_Z = 52.0, 86.0, 128.0, 140.0, 52.0
furn.box((BS_X0, BS_Y0, 0), (BS_X0 + 1.6, BS_Y1, BS_Z), cmat(WOOD_M, 0.78, 0.16))
furn.box((BS_X1 - 1.6, BS_Y0, 0), (BS_X1, BS_Y1, BS_Z), cmat(WOOD_M, 0.78, 0.16))
furn.box((BS_X0 + 1.6, BS_Y1 - 0.8, 0), (BS_X1 - 1.6, BS_Y1, BS_Z), cmat(WOOD_D, 0.82, 0.14))
furn.box((BS_X0 - 0.4, BS_Y0 - 0.4, BS_Z - 1.4), (BS_X1 + 0.4, BS_Y1, BS_Z + 0.3), cmat(WOOD_L, 0.72, 0.18))
furn.box((BS_X0, BS_Y0, 0), (BS_X1, BS_Y1, 2.2), cmat(WOOD_D, 0.8, 0.14))
SHELF_Z = [2.2, 10.8, 19.4, 28.0, 36.6, 45.2]
for sz in SHELF_Z[1:]:
    furn.box((BS_X0 + 1.6, BS_Y0 + 0.3, sz), (BS_X1 - 1.6, BS_Y1 - 0.8, sz + 0.9), cmat(WOOD_L, 0.74, 0.18))

# ---- reading bench / low cabinet under bulletin board (108 px wide) ----
BN_X0, BN_X1, BN_Y0, BN_Y1, BN_Z = -62.0, 46.0, 128.0, 140.0, 15.5
furn.box((BN_X0, BN_Y0, 0), (BN_X1, BN_Y1, BN_Z), cmat(WOOD_M, 0.78, 0.16))
furn.box((BN_X0 - 0.4, BN_Y0 - 0.35, BN_Z - 0.2), (BN_X1 + 0.4, BN_Y1, BN_Z + 0.12), cmat(WOOD_L, 0.72, 0.18))

furn_obj = furn.build(COL_FURN)

# ============================================================================
# 3. DECOR  (front wall boards, bulletin board, books, plants, textiles...)
# ============================================================================
decor = MeshBuilder("CL_Decor")
TEX_PLANES = []


def tp(name, facing, center, w, h, mat, repeat=(1.0, 1.0)):
    TEX_PLANES.append(textured_plane(name, facing, center, w, h, mat, COL_DECOR, repeat))


# ---------------- front wall: screen + green boards + trays + clock + speakers ----------------
decor.box((-16.9, YF, 26.7), (16.9, YF + 0.95, 47.9), cmat(CHARCOAL, 0.5, 0.35))
decor.box((-17.15, YF + 0.95, 26.35), (17.15, YF + 1.22, 26.72), cmat(WOOD_M, 0.6, 0.25))
tp("CL_Screen", "+Y", (0.0, YF + 0.97, 37.3), 32.0, 19.0, tmat("screen", "screen_welcome.png", emit=1.05, rough=0.45))
for mx, mc in [(-9.5, "#E57373"), (-5.0, "#64B5F6"), (-0.5, "#FFD54F")]:
    decor.box((mx, YF + 0.95, 26.72), (mx + 2.2, YF + 1.45, 27.16), cmat(mc, 0.6, 0.3))

for sgn in (1, -1):
    xa, xb = (20.1, 49.9) if sgn > 0 else (-49.9, -20.1)
    ia, ib = (21.0, 49.0) if sgn > 0 else (-49.0, -21.0)
    fr_m = cmat("#C99B6D", 0.72, 0.2)
    decor.box((xa, YF, 46.8), (xb, YF + 0.85, 47.7), fr_m)
    decor.box((xa, YF, 26.9), (xb, YF + 0.85, 27.8), fr_m)
    decor.box((xa, YF, 27.8), (ia, YF + 0.85, 46.8), fr_m)
    decor.box((ib, YF, 27.8), (xb, YF + 0.85, 46.8), fr_m)
    tp("CL_Board_%s" % ("L" if sgn > 0 else "R"), "+Y", ((ia + ib) / 2, YF + 0.06, 37.3), 28.0, 19.0,
       tmat("board_%s" % ("left" if sgn > 0 else "right"), "board_%s.png" % ("left" if sgn > 0 else "right"), rough=0.9, spec=0.06))
    # chalk tray
    decor.box((ia - 0.5, YF, 26.15), (ib + 0.5, YF + 1.35, 26.92), cmat(WOOD_L, 0.7, 0.2))
    # chalks + eraser
    xs = (25.5, 30.0) if sgn > 0 else (-32.0, -25.5)
    decor.box((xs[0], YF + 0.5, 26.92), (xs[0] + 2.2, YF + 1.1, 27.36), cmat("#F7F3EA", 0.9, 0.08))
    decor.box((xs[1], YF + 0.5, 26.92), (xs[1] + 2.0, YF + 1.1, 27.36), cmat("#F7C8DA" if sgn > 0 else "#A3C9EC", 0.9, 0.08))
    ex = 38.6 if sgn > 0 else -41.8
    decor.box((ex, YF + 0.35, 26.92), (ex + 3.2, YF + 1.45, 27.55), cmat(WOOD_D, 0.8, 0.14))
    decor.box((ex + 0.8, YF + 0.6, 27.55), (ex + 2.4, YF + 1.2, 27.95), cmat("#5C4A3E", 0.85, 0.1))

# wall clock (wooden plaque + dial texture)
decor.box((-3.0, YF, 49.0), (3.0, YF + 0.68, 55.0), cmat("#C99B6D", 0.7, 0.2))
tp("CL_Clock", "+Y", (0.0, YF + 0.7, 52.0), 5.5, 5.5, tmat("clock", "clock.png", rough=0.6))

# speakers
for sgn in (1, -1):
    xa, xb = (72.0, 76.0) if sgn > 0 else (-76.0, -72.0)
    decor.box((xa, YF, 48.8), (xb, YF + 0.9, 52.6), cmat("#EFE6D6", 0.85, 0.1))
    decor.box((xa + 1.0, YF + 0.9, 50.0), (xb - 1.0, YF + 1.05, 51.6), cmat("#B9AE9B", 0.85, 0.1))

# ---------------- back wall: bulletin board + frame + pennants + fairy lights + sign ----------------
# board plane 96 x 38.4 centred (0, 38.0) -> x -48..48, z 18.8..57.2
decor.box((-49.3, YB - 0.9, 57.2), (49.3, YB, 58.6), cmat("#C99B6D", 0.72, 0.2))
decor.box((-49.3, YB - 0.9, 17.5), (49.3, YB, 18.8), cmat("#C99B6D", 0.72, 0.2))
decor.box((-49.3, YB - 0.9, 18.8), (-48.0, YB, 57.2), cmat("#C99B6D", 0.72, 0.2))
decor.box((48.0, YB - 0.9, 18.8), (49.3, YB, 57.2), cmat("#C99B6D", 0.72, 0.2))
tp("CL_Bulletin", "-Y", (0.0, YB - 0.07, 38.0), 96.0, 38.4, tmat("bulletin", "bulletin_board.png", rough=0.85, spec=0.08))

# pennant garland above the board (29 flags)
flag_cols = ["#F7C8DA", "#A9DCC6", "#F9E2A2", "#A3C9EC", "#D2C3EE", "#FBC7AE"]
decor.box((-49.4, YB - 0.45, 60.6), (49.4, YB - 0.25, 60.95), cmat("#8A6A50", 0.8, 0.1))
for i in range(29):
    fx = -46.9 + i * 3.35
    fb = 58.1 + (0.6 if i % 2 == 0 else 0.0) + 0.45 * abs((i % 6) - 2.5) * 0.5
    decor.box((fx - 1.3, YB - 0.42, fb), (fx + 1.3, YB - 0.22, 60.65), cmat(flag_cols[i % 6], 0.88, 0.08))

# warm fairy-light bulbs along the board frame top (27 bulbs)
for i in range(27):
    bx = -46.8 + i * 3.6
    bz = 57.85 + (0.35 if i % 2 == 0 else 0.0)
    decor.box((bx - 0.42, YB - 1.12, bz), (bx + 0.42, YB - 0.86, bz + 0.55), emat("#FFD37E", 5.0))

# bookshelf sign above the shelf (right side of the back wall)
tp("CL_BookshelfSign", "-Y", (74.5, YB - 0.14, 57.8), 15.0, 4.2, tmat("bookshelf_sign", "bookshelf_sign.png", rough=0.8))

# ---------------- bookshelf contents: colourful book spines ----------------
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
        decor.box((x, BS_Y0 + 0.9, z0), (x + w, BS_Y0 + 4.2, z0 + h), cmat(col, 0.86, 0.1))
        if sb_rng.random() < 0.35:   # spine band / label
            decor.box((x + 0.05, BS_Y0 + 0.85, z0 + h * 0.62), (x + w - 0.05, BS_Y0 + 0.92, z0 + h * 0.82),
                      cmat("#FFF7E8", 0.85, 0.1))
        x += w + 0.12
# top row (short compartment above 45.2+0.9=46.1): a few horizontal stacks + basket
for (hx, n) in [(54.6, 3), (60.4, 2), (73.2, 3)]:
    zz = 46.1
    for k in range(n):
        bw = sb_rng.uniform(4.0, 4.8)
        decor.box((hx + k * 0.15, BS_Y0 + 0.8, zz), (hx + bw + k * 0.15, BS_Y0 + 3.9, zz + 0.62), cmat(sb_rng.choice(BOOKS), 0.86, 0.1))
        zz += 0.62
decor.box((66.6, BS_Y0 + 0.8, 46.1), (72.0, BS_Y0 + 4.3, 48.6), cmat("#D9B98C", 0.9, 0.08))
decor.box((66.8, BS_Y0 + 0.8, 48.0), (71.8, BS_Y0 + 4.3, 48.55), cmat("#C79E70", 0.9, 0.08))

# ---------------- reading bench: cubbies, cushions, pillows, plush bear ----------------
# 9 cubbies: x0 = -58.2 + k*11.4 (9.2 wide, 2.2 gap, 3.8 margins on a 108 px bench)
for k in range(9):
    x0 = -58.2 + k * 11.4
    decor.box((x0, BN_Y0 - 0.1, 4.3), (x0 + 9.2, BN_Y0 + 0.05, 12.6), cmat("#8D6B4E", 0.85, 0.1))
    # a couple of little things peeking out of some cubbies
    if k in (1, 3, 5, 7):
        bc = ["#F7C8DA", "#A3C9EC", "#F9E2A2", "#A9DCC6"][k % 4]
        decor.box((x0 + 1.5, BN_Y0 - 0.28, 4.6), (x0 + 3.2, BN_Y0 - 0.05, 9.7), cmat(bc, 0.86, 0.1))
        decor.box((x0 + 3.5, BN_Y0 - 0.26, 4.6), (x0 + 5.0, BN_Y0 - 0.05, 8.9), cmat(BOOKS[(k + 5) % len(BOOKS)], 0.86, 0.1))
    if k == 4:
        decor.box((x0 + 1.9, BN_Y0 - 0.3, 4.6), (x0 + 7.3, BN_Y0 - 0.05, 9.9), cmat("#D9B98C", 0.9, 0.08))
        decor.box((x0 + 2.1, BN_Y0 - 0.34, 9.4), (x0 + 7.1, BN_Y0 - 0.05, 9.95), cmat("#C79E70", 0.9, 0.08))
    if k == 8:
        decor.box((x0 + 2.0, BN_Y0 - 0.28, 4.6), (x0 + 7.2, BN_Y0 - 0.05, 8.8), cmat("#E9D9C0", 0.9, 0.06))
        decor.box((x0 + 2.0, BN_Y0 - 0.36, 8.3), (x0 + 7.2, BN_Y0 - 0.05, 8.85), cmat("#C79E70", 0.9, 0.08))
# seat cushions (4 on the wider bench, 24.5 wide each)
cush = [("#A9DCC6", -60.8, -36.2), ("#FBC7AE", -33.8, -9.2), ("#D2C3EE", -6.8, 17.8), ("#F9E2A2", 20.2, 44.8)]
for col, xa, xb in cush:
    decor.box((xa, BN_Y0 + 0.1, BN_Z + 0.12), (xb, BN_Y1 - 0.8, BN_Z + 1.05), cmat(col, 0.92, 0.05))
    decor.box((xa + 0.3, BN_Y0 + 0.4, BN_Z + 1.05), (xb - 0.3, BN_Y1 - 1.1, BN_Z + 1.12), cmat(K.lighten(col, 0.25), 0.92, 0.05))
# throw pillows leaning on the back wall (pink / mint / cream-yellow / lilac)
decor.box((-55.4, YB - 3.0, 16.6), (-46.6, YB - 1.05, 24.4), cmat("#F7C8DA", 0.9, 0.06), rot=("Y", 7))
decor.box((-54.4, YB - 3.05, 17.5), (-47.6, YB - 2.95, 23.4), cmat("#FBD6E4", 0.9, 0.06), rot=("Y", 7))
decor.box((-25.9, YB - 2.95, 16.6), (-17.1, YB - 1.0, 23.6), cmat("#A9DCC6", 0.9, 0.06), rot=("Y", -6))
decor.box((2.1, YB - 3.0, 16.6), (11.1, YB - 1.05, 23.4), cmat("#F9E2A2", 0.9, 0.06), rot=("Y", 5))
decor.box((34.1, YB - 3.0, 16.6), (42.9, YB - 1.05, 24.4), cmat("#D2C3EE", 0.9, 0.06), rot=("Y", -7))
decor.box((35.1, YB - 3.05, 17.5), (41.9, YB - 2.95, 23.4), cmat("#E4DAF6", 0.9, 0.06), rot=("Y", -7))


def add_plush_bear(b, cx, cy, z0):
    tan = cmat("#D9A878", 0.95, 0.04)
    tan_d = cmat("#C08F62", 0.95, 0.04)
    cream = cmat("#FFF0DC", 0.95, 0.04)
    dark = cmat("#3B2C28", 0.6, 0.2)
    # body + tummy
    b.box((cx - 2.3, cy - 1.9, z0), (cx + 2.3, cy + 1.7, z0 + 4.2), tan)
    b.box((cx - 1.4, cy - 1.98, z0 + 0.5), (cx + 1.4, cy - 1.85, z0 + 3.2), cream)
    # head
    b.box((cx - 1.9, cy - 1.7, z0 + 4.2), (cx + 1.9, cy + 1.5, z0 + 7.6), tan)
    # ears
    for sx in (-1, 1):
        b.box((cx + sx * 1.55 - 0.6, cy - 1.2, z0 + 7.3), (cx + sx * 1.55 + 0.6, cy + 0.0, z0 + 8.5), tan_d)
    # muzzle + eyes + nose
    b.box((cx - 0.95, cy - 1.86, z0 + 4.9), (cx + 0.95, cy - 1.66, z0 + 6.0), cream)
    b.box((cx - 0.35, cy - 1.95, z0 + 5.5), (cx + 0.35, cy - 1.84, z0 + 5.95), dark)
    for sx in (-1, 1):
        b.box((cx + sx * 0.95 - 0.22, cy - 1.8, z0 + 6.3), (cx + sx * 0.95 + 0.22, cy - 1.68, z0 + 6.78), dark)
    # arms & legs
    for sx in (-1, 1):
        b.box((cx + sx * 1.9 - 0.75, cy - 1.5, z0 + 1.4), (cx + sx * 1.9 + 0.75, cy + 0.9, z0 + 3.8), tan_d)
        b.box((cx + sx * 1.05 - 0.8, cy - 3.3, z0 + 0.0), (cx + sx * 1.05 + 0.8, cy - 1.7, z0 + 1.5), tan_d)


add_plush_bear(decor, 27.0, YB - 4.6, BN_Z + 1.12)

# ---------------- reading nook (back-left): rug, beanbag, low table, floor lamp, big plants ----------------
decor.box((X0 + 0.8, 50.0, 0.0), (-64.5, 135.0, 0.22), cmat("#EBD9BF", 0.95, 0.04))
decor.box((X0 + 2.6, 53.0, 0.22), (-66.5, 132.0, 0.32), cmat("#CFE0D0", 0.95, 0.04))
decor.box((X0 + 5.5, 57.0, 0.32), (-69.5, 128.0, 0.38), cmat("#F6E9D2", 0.95, 0.04))
# beanbag armchair (lilac) -- centred (-75.5, 72.0)
lil = "#CDBFEA"
decor.box((-83.3, 65.5, 0.3), (-67.7, 78.9, 5.2), cmat(lil, 0.95, 0.04))
decor.box((-81.9, 66.9, 5.2), (-69.1, 77.5, 10.2), cmat(K.lighten(lil, 0.15), 0.95, 0.04))
decor.box((-83.3, 75.5, 10.2), (-67.7, 80.1, 19.2), cmat(lil, 0.95, 0.04))
decor.box((-81.9, 76.5, 19.2), (-69.1, 79.7, 21.0), cmat(K.lighten(lil, 0.2), 0.95, 0.04))
for (xa, xb) in [(-83.7, -80.9), (-70.1, -67.3)]:
    decor.box((xa, 70.5, 10.2), (xb, 79.3, 15.4), cmat(K.darken(lil, 0.08), 0.95, 0.04))
decor.box((-80.5, 68.3, 10.2), (-70.5, 74.3, 10.9), cmat(K.lighten(lil, 0.25), 0.95, 0.04))

# low wooden coffee table (15 x 9, top z 7.0) -- the nook's new living-room centre
TX, TY = -75.0, 101.0
decor.box((TX - 8.2, TY - 4.9, 5.45), (TX + 8.2, TY + 4.9, 6.2), cmat(WOOD_M, 0.76, 0.18))
decor.box((TX - 7.5, TY - 4.5, 6.2), (TX + 7.5, TY + 4.5, 7.0), cmat(WOOD_L, 0.72, 0.2))
for sx in (-1, 1):
    for sy in (-1, 1):
        decor.box((TX + sx * 6.6 - 0.55, TY + sy * 3.6 - 0.55, 0.35), (TX + sx * 6.6 + 0.55, TY + sy * 3.6 + 0.55, 5.45), cmat(WOOD_M, 0.78, 0.16))
decor.box((TX - 6.6, TY - 3.4, 1.7), (TX + 6.6, TY + 3.4, 2.35), cmat(WOOD_M, 0.78, 0.16))
# .. picture books, a mug and a mini plant on the low table
decor.box((TX - 4.6, TY - 2.6, 7.0), (TX - 0.2, TY + 0.6, 7.5), cmat("#A3C9EC", 0.86, 0.1), rot=("Z", 8))
decor.box((TX - 4.3, TY - 2.3, 7.5), (TX - 0.5, TY + 0.3, 7.62), cmat("#FFF8EA", 0.9, 0.06), rot=("Z", 8))
decor.box((TX - 4.4, TY - 2.4, 7.6), (TX - 0.4, TY + 0.4, 7.82), cmat("#F7C8DA", 0.86, 0.1), rot=("Z", -6))
decor.box((TX + 3.2, TY - 2.6, 7.0), (TX + 4.7, TY - 1.1, 8.9), cmat("#FFF4E2", 0.7, 0.2))
decor.box((TX + 3.4, TY - 2.4, 8.8), (TX + 4.5, TY - 1.3, 8.95), cmat("#8B5E3C", 0.7, 0.2))
decor.box((TX + 4.7, TY - 2.2, 7.45), (TX + 5.2, TY - 1.6, 8.3), cmat("#FFF4E2", 0.7, 0.2))
# floor cushions around the low table
for (fx, fy, fc, frot) in [(-67.8, 90.0, "#F7C8DA", 12), (-69.2, 110.0, "#F9E2A2", -9), (-81.2, 112.5, "#A9DCC6", 6)]:
    decor.box((fx - 3.0, fy - 3.0, 0.38), (fx + 3.0, fy + 3.0, 1.55), cmat(fc, 0.94, 0.04), rot=("Z", frot))
    decor.box((fx - 2.3, fy - 2.3, 1.55), (fx + 2.3, fy + 2.3, 1.75), cmat(K.lighten(fc, 0.22), 0.94, 0.04), rot=("Z", frot))
# floor lamp (between beanbag and low table, warm glow)
LX, LY = -82.8, 86.0
decor.box((LX - 2.5, LY - 2.5, 0.38), (LX + 2.5, LY + 2.5, 1.0), cmat(WOOD_K, 0.7, 0.2))
decor.box((LX - 0.5, LY - 0.5, 1.0), (LX + 0.5, LY + 0.5, 36.2), cmat(WOOD_M, 0.65, 0.24))
lamp_mat = emat("#FFE2AE", 2.6)
decor.box((LX - 4.0, LY - 4.0, 35.4), (LX + 4.0, LY + 4.0, 37.4), lamp_mat)
decor.box((LX - 3.3, LY - 3.3, 37.4), (LX + 3.3, LY + 3.3, 39.8), lamp_mat)
decor.box((LX - 2.5, LY - 2.5, 39.8), (LX + 2.5, LY + 2.5, 40.9), lamp_mat)
decor.box((LX - 1.1, LY - 1.1, 40.9), (LX + 1.1, LY + 1.1, 41.6), cmat("#E8C36A", 0.5, 0.3, 0.2))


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


add_big_plant(decor, -68.2, 122.5, 0.0, 1.05)
add_big_plant(decor, 49.0, 132.5, 0.0, 0.85, pot="#F3D2A8")   # between bench and bookshelf

# ---------------- door-side wall (-X): hooks + hanging bags + poster with frame ----------------
decor.box((X0 + 0.1, -16.0, 30.0), (X0 + 0.8, 6.0, 31.7), cmat(WOOD_L, 0.72, 0.18))
gold = cmat("#E8C36A", 0.45, 0.4, 0.35)
for hy in (-12.0, -5.0, 2.0):
    decor.box((X0 + 0.8, hy - 0.45, 29.1), (X0 + 1.5, hy + 0.45, 30.1), gold)
# tote bag (cream + pink pocket) on hook -12.0
decor.box((X0 + 0.5, -14.6, 20.6), (X0 + 2.3, -9.5, 29.2), cmat("#F6E6CC", 0.92, 0.06))
decor.box((X0 + 2.3, -13.6, 21.4), (X0 + 2.6, -10.4, 24.4), cmat("#F7A8B8", 0.9, 0.08))
decor.box((X0 + 1.7, -14.0, 29.2), (X0 + 2.25, -13.4, 30.3), cmat("#E9D4B4", 0.85, 0.1))
decor.box((X0 + 1.7, -10.7, 29.2), (X0 + 2.25, -10.1, 30.3), cmat("#E9D4B4", 0.85, 0.1))
# backpack (mint) on hook -5.0
decor.box((X0 + 0.2, -7.3, 21.2), (X0 + 2.9, -2.6, 29.0), cmat("#A9DCC6", 0.9, 0.08))
decor.box((X0 + 0.15, -7.35, 26.4), (X0 + 3.0, -2.55, 29.4), cmat("#8CCBB0", 0.9, 0.08))
decor.box((X0 + 2.9, -6.4, 22.2), (X0 + 3.2, -3.5, 25.5), cmat("#C4EADB", 0.9, 0.08))
decor.box((X0 + 2.9, -5.3, 26.9), (X0 + 3.12, -4.5, 27.7), gold)
decor.box((X0 + 1.7, -5.4, 29.3), (X0 + 2.3, -4.8, 30.3), cmat("#8CCBB0", 0.9, 0.08))
decor.box((X0 + 1.7, -3.6, 29.3), (X0 + 2.3, -3.0, 30.3), cmat("#8CCBB0", 0.9, 0.08))
# poster (daily progress) with wooden frame on -X wall
px = X0 + 0.095
tp("CL_PosterDaily", "+X", (px, 30.0, 36.5), 10.0, 13.2, tmat("poster_daily", "poster_daily.png", rough=0.85, spec=0.06))
fm = cmat("#C99B6D", 0.72, 0.2)
decor.box((X0, 23.9, 42.7), (X0 + 0.5, 36.1, 43.4), fm)
decor.box((X0, 23.9, 29.6), (X0 + 0.5, 36.1, 30.3), fm)
decor.box((X0, 23.9, 30.3), (X0 + 0.5, 24.6, 42.7), fm)
decor.box((X0, 35.4, 30.3), (X0 + 0.5, 36.1, 42.7), fm)
# door plate on wall right of the door
tp("CL_DoorPlate", "+X", (X0 + 0.06, -26.0, 33.2), 15.0, 4.4, tmat("door_plate", "door_plate.png", rough=0.8))

# small pastel photo wall further down the -X wall (fills the longer wall, class memories)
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


add_photo_frame(decor, 60.0, 35.5, 12.0, 14.0, photo="#BFD9E8", accent="#F9E2A2", motif="sun")
add_photo_frame(decor, 82.0, 37.5, 14.0, 10.5, frame="#D9B184", photo="#FBD6E4", accent="#F7A8B8", motif="heart")
add_photo_frame(decor, 103.0, 34.5, 11.5, 13.5, photo="#F6E6CC", accent="#A3C9EC", motif="photo")
add_photo_frame(decor, 121.0, 36.0, 10.0, 10.0, frame="#D9B184", photo="#DCEBD8", accent="#7FB78A", motif="hills")
add_photo_frame(decor, 72.0, 22.0, 8.0, 8.0, photo="#FFF1DA", accent="#F7A8B8", motif="heart")

# ---------------- potted plants on window sills & shelves & teacher desk ----------------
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


# window sills (sill top z = 19.05) -- two plants + one centre plant per 44 px window, books in between
for wi, (wy0, wy1) in enumerate(WINS):
    sx_ = X1 - 1.0
    mid = (wy0 + wy1) * 0.5
    add_small_plant(decor, sx_, wy0 + 4.6, 19.05, pot="#E0A184", kind=["leaf", "flower", "cactus"][wi], s=0.95)
    add_small_plant(decor, sx_, wy1 - 4.8, 19.05, pot="#E8C4A0", kind=["cactus", "leaf", "leaf"][wi], s=0.85)
    add_small_plant(decor, sx_, mid, 19.05, pot="#F3D2A8", kind=["flower", "cactus", "leaf"][wi], s=0.8)
    for (by0, by1, bi) in [(wy0 + 9.5, mid - 3.6, wi * 3 + 2), (mid + 3.6, wy1 - 9.5, wi * 3 + 7)]:
        decor.box((sx_ - 1.4, by0, 19.05), (sx_ + 0.9, by1, 19.75), cmat(BOOKS[bi % len(BOOKS)], 0.86, 0.1))
        decor.box((sx_ - 1.3, by0 + 0.2, 19.75), (sx_ + 0.8, by1 - 0.2, 19.86), cmat("#FFF8EA", 0.88, 0.08))

# shelf top & bookshelf top plants
add_small_plant(decor, BS_X0 + 2.2, BS_Y0 + 2.6, BS_Z + 0.3, pot="#E0A184", leaf="#7FB78A", kind="leaf", s=1.15)
add_small_plant(decor, BS_X1 - 2.2, BS_Y0 + 2.6, BS_Z + 0.3, pot="#F3D2A8", leaf="#6BA57B", kind="flower", s=1.1)
decor.box((61.0, BS_Y0 + 2.0, BS_Z + 0.3), (66.8, BS_Y0 + 6.2, BS_Z + 3.2), cmat("#D9B98C", 0.9, 0.08))
decor.box((61.2, BS_Y0 + 2.0, BS_Z + 2.8), (66.6, BS_Y0 + 6.2, BS_Z + 3.35), cmat("#C79E70", 0.9, 0.08))

# teacher desk plants (teacher desk top z = 18.2)
add_small_plant(decor, -19.0, -45.9, 18.2, pot="#E0A184", kind="flower", s=1.05)
add_small_plant(decor, -4.8, -45.4, 18.2, pot="#F3D2A8", leaf="#7FB78A", kind="cactus", s=0.8)

# ---------------- desk items helpers ----------------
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
    # ruler lines hint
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


def add_desk_items(b, dx, df, r2, style="normal", pillow=None):
    """Desk-top clutter laid out for the big 16 x 12 px seat area (dx = seat centre)."""
    z = DESK_TOP
    if style == "siyi":
        # left: a neat little book stack; centre: open notebook + pen; right: strawberry milk + plant
        add_book_stack(b, dx - 4.7, df + 3.1, z, 3, r2)
        add_notebook_open(b, dx - 0.3, df + 5.6, z, cover="#F7C8DA", rot=-4)
        add_pen(b, dx + 1.6, df + 7.4, z, color="#E0619F", rot=28)
        # strawberry milk carton
        b.box((dx + 5.1, df + 2.2, z), (dx + 6.4, df + 3.5, z + 2.0), cmat("#FFF4E8", 0.75, 0.15))
        b.box((dx + 5.13, df + 2.15, z + 0.35), (dx + 6.37, df + 2.22, z + 1.65), cmat("#F7A8B8", 0.8, 0.1))
        b.box((dx + 5.35, df + 2.45, z + 2.0), (dx + 6.15, df + 3.25, z + 2.8), cmat("#F7A8B8", 0.8, 0.1))
        add_small_plant(b, dx + 5.3, df + 8.7, z, pot="#F3D2A8", leaf="#7FB78A", kind="cactus", s=0.72)
        return
    if style == "sleeper":
        # 午睡中：桌面留给枕头，书堆和保温杯靠两边放
        add_book_stack(b, dx - 4.8, df + 3.0, z, 2, r2)
        add_thermos(b, dx + 5.5, df + 2.7, z, color="#A9DCC6")
        if pillow:
            add_nap_pillow(b, dx + 0.0, df + 4.6, z, color=pillow, rot=0, face=False)
        return
    # every desk: a book stack on the left-front area (high school "书山" lite)
    n = r2.choice([2, 2, 3, 3, 4])
    add_book_stack(b, dx - 4.6 + r2.uniform(-0.3, 0.3), df + r2.uniform(2.8, 3.5), z, n, r2)
    if r2.random() < 0.45:
        add_book_stack(b, dx + 4.5, df + 6.2, z, r2.choice([1, 2]), r2, scale=0.9)
    p = r2.randrange(4)
    if p == 0:
        add_notebook_open(b, dx - 0.4, df + 6.4, z, cover=r2.choice(BOOKS), rot=r2.uniform(-8, 6))
        add_pen(b, dx + 2.0, df + 7.8, z, color=r2.choice(["#E57373", "#64B5F6", "#FFD54F", "#7FB78A"]), rot=r2.uniform(15, 60))
    elif p == 1:
        add_pencilcase(b, dx + 0.2, df + 7.9, z, color=r2.choice(BOOKS))
        add_mug(b, dx + 5.4, df + 2.8, z, color=r2.choice(["#FFF4E2", "#F7C8DA", "#A3C9EC", "#F9E2A2"]))
    elif p == 2:
        add_thermos(b, dx + 5.4, df + 2.8, z, color=r2.choice(["#A9DCC6", "#F7C8DA", "#A3C9EC", "#F9E2A2", "#D2C3EE"]))
        add_pencilcase(b, dx + 0.1, df + 7.9, z, color=r2.choice(BOOKS))
    else:
        add_notebook_open(b, dx - 0.4, df + 6.4, z, cover=r2.choice(BOOKS), rot=r2.uniform(-6, 6))
        add_thermos(b, dx + 5.4, df + 2.9, z, color=r2.choice(["#A9DCC6", "#F7C8DA", "#A3C9EC"]))
    if pillow:
        add_nap_pillow(b, dx + 5.0, df + 9.9, z, color=pillow, rot=r2.uniform(-7, 7))
    elif r2.random() < 0.3:
        add_small_plant(b, dx + 5.3, df + 9.5, z, pot=r2.choice(["#E0A184", "#F3D2A8", "#E8C4A0"]),
                        leaf=r2.choice(["#7FB78A", "#96C99E", "#6BA57B"]), kind=r2.choice(["leaf", "cactus"]), s=0.72)


# ---------------- teacher desk items (top z = 18.2, desk x -21..-3, y -47.4..-40.2) ----------------
add_book_stack(decor, -15.4, -42.4, 18.2, 3, random.Random(5), scale=1.05)
add_mug(decor, -11.6, -41.4, 18.2, color="#F7C8DA")
# brass bell
decor.box((-8.6, -42.3, 18.2), (-7.2, -40.9, 19.3), cmat("#E8C36A", 0.35, 0.45, 0.5))
decor.box((-8.25, -41.95, 19.3), (-7.55, -41.25, 19.9), cmat("#8E6B4B", 0.7, 0.2))
# attendance folder + pen
decor.box((-17.0, -47.0, 18.2), (-12.2, -44.2, 18.72), cmat("#A7BFD9", 0.82, 0.12))
decor.box((-16.85, -46.85, 18.72), (-12.35, -44.35, 18.82), cmat("#FFFDF6", 0.88, 0.08))
decor.box((-14.0, -45.6, 18.82), (-12.7, -45.0, 19.0), cmat("#E57373", 0.6, 0.25), rot=("Z", 20))
# pen cup with pencils
decor.box((-5.7, -42.3, 18.2), (-4.3, -40.9, 19.7), cmat("#F9E2A2", 0.8, 0.12))
for k, (px_, py_, col) in enumerate([(-5.4, -41.9, "#E57373"), (-5.0, -41.5, "#64B5F6"), (-4.6, -41.9, "#7FB78A")]):
    decor.box((px_ - 0.15, py_ - 0.15, 19.4), (px_ + 0.15, py_ + 0.15, 21.3 + 0.2 * (k % 2)), cmat(col, 0.7, 0.2))

decor_obj = decor.build(COL_DECOR)

# ---------------- desk items for all 16 seats (built in a separate "CL_DeskItems" mesh) ----------------
items = MeshBuilder("CL_DeskItems")
SIYI_SEAT = ROSTER.SIYI_SEAT                     # (3, 3) bottom-left: window-most column, back row
SEAT_AT = {(c, r): n for n, _g, (c, r), _cfg in ROSTER.STUDENTS}
FOLDED_PILLOW = {ROSTER.DESKMATE_NAME: "#F7C8DA", "张浩然": "#A9DCC6", "何雨桐": "#D2C3EE"}
irng = random.Random(2026)
for r, df in enumerate(DESK_FRONT):
    for c, dx in enumerate(COL_X):
        if (c, r) == SIYI_SEAT:
            add_desk_items(items, dx, df, random.Random(77), style="siyi")
            continue
        who = SEAT_AT.get((c, r))
        if who == ROSTER.SLEEPER_NAME:
            add_desk_items(items, dx, df, random.Random(88), style="sleeper", pillow="#F7C8DA")
        elif who in FOLDED_PILLOW:
            add_desk_items(items, dx, df, irng, pillow=FOLDED_PILLOW[who])
        else:
            add_desk_items(items, dx, df, irng, style="normal")
items_obj = items.build(COL_DECOR)

# ============================================================================
# 4. CHARACTERS  (15 named classmates from 角色/<名字>/<名字>.blend + 沈知夏 + 思艺)
# ============================================================================
def append_character(name, coll):
    """Append the standalone collection <名字> from 角色/<名字>/<名字>.blend (dressed from the 路人 base:
    NPC_Base 10 parts + RIG_NPC 20-bone skeleton)."""
    path = os.path.join(ROOT, "角色", name, name + ".blend")
    with bpy.data.libraries.load(path, link=False) as (data_from, data_to):
        assert name in data_from.collections, (path, list(data_from.collections))
        data_to.collections = [name]
    src = data_to.collections[0]
    coll.children.link(src)
    rig = bpy.data.objects["RIG_" + name]
    rig.location = (0.0, 0.0, 0.0)
    rig.rotation_euler = (0.0, 0.0, 0.0)
    if rig.animation_data:
        rig.animation_data.action = None
    poses.reset_pose(rig)
    return rig


def place(rig, px, py, pz=0.0, rot_z_deg=0.0):
    rig.location = (px * U, py * U, pz * U)
    rig.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))


def nap_pose():
    """Face-down nap on the big double desk: torso folded forward (spine 34 + chest 22), head
    resting on the 午睡枕 (top z ≈ 14.9), arms stretched forward on the desk hugging the pillow."""
    def mirror(rots):
        return [(ax, deg if ax == "X" else -deg) for ax, deg in rots]
    ua_l = [("Z", -80.0), ("X", -28.0)]
    fa_l = [("Z", -32.0), ("Y", -38.0)]
    arm_l = {"upper_arm.L": ua_l, "forearm.L": fa_l, "hand.L": []}
    arm_r = {"upper_arm.R": mirror(ua_l), "forearm.R": mirror(fa_l), "hand.R": []}
    pose, _theta, _dz = K.seated_pose(seat_top=SEAT_TOP, spine=34.0, chest=22.0, head=(20.0, 0.0, 6.0),
                                      arm_l_raw=arm_l, arm_r_raw=arm_r)
    return pose


prng = random.Random(31415)
for i, (name, gender, (c, r), cfg) in enumerate(ROSTER.STUDENTS):
    rig = append_character(name, COL_STU)
    sx, sy = COL_X[c], DESK_FRONT[r] + CHAIR_DY
    place(rig, sx, sy, 0.0, rot_z_deg=prng.uniform(-2.5, 2.5))
    if name == ROSTER.SLEEPER_NAME:
        poses.apply_pose(rig, nap_pose())
        print(f"[class] {name} seat ({sx},{sy}) NAPPING on the big double desk")
        continue
    writing = (i in (2, 7, 12)) or (prng.random() < 0.32)
    if writing:
        pose, theta, dz = K.seated_pose(seat_top=SEAT_TOP, spine=prng.uniform(9.5, 11.5), chest=prng.uniform(4.0, 5.5),
                                        head=(prng.uniform(13, 17), 0.0, prng.uniform(-6, 4)),
                                        arm_l=(84.0, prng.uniform(-28, -25), prng.uniform(98, 104), 4.0),
                                        arm_r=(-84.0, prng.uniform(-28, -25), prng.uniform(98, 104), 4.0))
    else:
        pose, theta, dz = K.seated_pose(seat_top=SEAT_TOP, spine=prng.uniform(5.0, 8.0), chest=prng.uniform(2.0, 4.0),
                                        spine_z=prng.uniform(-3, 3),
                                        head=(prng.uniform(-3.0, 2.5), prng.uniform(-1.5, 0.0), prng.choice([-10.0, -4.0, 0.0, 5.0, 12.0])),
                                        arm_l=(84.0, prng.uniform(-25, -21), prng.uniform(90, 98), 3.0),
                                        arm_r=(-84.0, prng.uniform(-25, -21), prng.uniform(90, 98), 3.0))
    if name == ROSTER.RAISER_NAME:
        # 唐可欣 raises her left hand high to answer (front row, window side)
        raise_l = poses.arm_rots("L", -70.0, -8.0, 10.0, 0.0)
        pose, theta, dz = K.seated_pose(seat_top=SEAT_TOP, spine=6.0, chest=3.0, spine_z=-4.0,
                                        head=(-3.0, -2.0, -6.0), arm_l_raw=raise_l,
                                        arm_r=(-84.0, -24.0, 94.0, 3.0))
    if name == ROSTER.DESKMATE_NAME:
        # 林伊伊 (思艺's deskmate) sits on her right-hand side: head tilted toward 思艺, relaxed arms
        pose, theta, dz = K.seated_pose(seat_top=SEAT_TOP, spine=7.0, chest=3.2, spine_z=4.0,
                                        head=(1.0, 4.0, 11.0),
                                        arm_l=(84.0, -22.0, 92.0, 3.0), arm_r=(-84.0, -22.0, 92.0, 3.0))
    poses.apply_pose(rig, pose)
    bh = (12.0 + dz) * U
    print(f"[class] {name} seat ({sx},{sy}) seated: theta={theta:.1f} dz={dz:.2f} hip_z={bh / U:.2f}px")

# ---- teacher 沈知夏 standing on the podium, waving ----
tea = append_character(ROSTER.TEACHER_NAME, COL_TEA)
TEACHER_POS = (15.0, -45.2, PLAT_Z)
place(tea, *TEACHER_POS, rot_z_deg=180.0)
poses.apply_pose(tea, K.teacher_wave_pose())

# ---- 思艺: seated at the bottom-left seat (window-most column, back row; x=43, y=88.5) ----
siyi_rig = bpy.data.objects["RIG_Protagonist"]
sx, sy = COL_X[SIYI_SEAT[0]], DESK_FRONT[SIYI_SEAT[1]] + CHAIR_DY
place(siyi_rig, sx, sy + 0.35, 0.0, rot_z_deg=0.0)
siyi_pose, theta, dz = K.seated_pose(hipz=13.4, thigh_len=7.4, half_depth=3.35, seat_top=SEAT_TOP,
                                     spine=5.5, chest=2.5, head=(-2.0, -3.0, -8.0),
                                     arm_l=(84.0, -22.0, 93.0, 3.0), arm_r=(-84.0, -22.0, 93.0, 3.0))
poses.apply_pose(siyi_rig, siyi_pose)
if siyi_rig.animation_data:
    siyi_rig.animation_data.action = None
print(f"[class] 思艺 seated at ({sx}, {sy + 0.35}) theta={theta:.1f} dz={dz:.2f} hip_z={(13.4 + dz):.2f}px")

# ============================================================================
# 5. LIGHTS / WORLD / CAMERA
# ============================================================================
world = bpy.data.worlds.new("CL_World")
scene.world = world
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (*K.hex2lin("#FFE6C8"), 1.0)
bg.inputs["Strength"].default_value = 0.36


def add_area(name, loc, target, energy, size, size_y, color, shape="RECTANGLE"):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape = shape
    ld.size = size
    ld.size_y = size_y
    ld.energy = energy
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    COL_LIGHT.objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


# warm sun through the +X windows
sun_d = bpy.data.lights.new("Sun_Afternoon", type="SUN")
sun_d.energy = 2.6
sun_d.color = (1.0, 0.82, 0.62)
sun_d.angle = math.radians(1.6)
sun_d.shadow_maximum_resolution = 0.004
sun_d.use_shadow = True
sun = bpy.data.objects.new("Sun_Afternoon", sun_d)
COL_LIGHT.objects.link(sun)
sun.location = (82.0, 60.0, 66.0)
sun.rotation_euler = Vector((-0.80, -0.30, -0.52)).normalized().to_track_quat("-Z", "Y").to_euler()

# ceiling panel lights (10) matching the 10 emissive panels
for lx in LIGHT_XS:
    for ly in LIGHT_YS:
        add_area(f"Ceil_{int(lx)}_{int(ly)}", (lx * U, ly * U, (ZT - 1.7) * U), (lx * U, ly * U, 0.0),
                 40.0, 0.80, 0.24, (1.0, 0.93, 0.82))

# soft sky bounce from the window side + gentle camera-side fill
add_area("Fill_WindowBounce", (82.0 * U, 26.0 * U, 38.0 * U), (-24.0 * U, 34.0 * U, 14.0 * U), 205.0, 5.0, 3.2, (1.0, 0.86, 0.68))
add_area("Fill_Back", (0.0, 100.0 * U, 52.0 * U), (0.0, -44.0 * U, 16.0 * U), 108.0, 6.0, 3.2, (1.0, 0.95, 0.88))
# floor-lamp warm glow (nook) + tiny screen glow
pl = bpy.data.lights.new("Lamp_Nook", type="POINT")
pl.energy = 30.0
pl.color = (1.0, 0.70, 0.42)
pl.shadow_soft_size = 0.12
plo = bpy.data.objects.new("Lamp_Nook", pl)
COL_LIGHT.objects.link(plo)
plo.location = (-82.8 * U, 86.0 * U, 37.6 * U)

# camera (perspective; shots are configured in render_classroom.py)
cam_d = bpy.data.cameras.new("Cam_Classroom")
cam_d.lens = 20.0
cam_d.sensor_width = 36.0
cam_d.clip_start = 0.03
cam_d.clip_end = 300.0
cam = bpy.data.objects.new("Cam_Classroom", cam_d)
COL_CAM.objects.link(cam)
scene.camera = cam


def look_at(ob, loc_px, target_px):
    ob.location = Vector(loc_px) * U
    d = Vector(target_px) * U - Vector(loc_px) * U
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


look_at(cam, (0.0, 122.0, 48.0), (0.0, -44.0, 24.0))

# render defaults
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1600
scene.render.resolution_y = 1000
scene.render.fps = 24
scene.view_settings.view_transform = "Standard"
try:
    scene.view_settings.look = "None"
except Exception:
    pass
scene.view_settings.exposure = 0.0
scene.view_settings.gamma = 1.0
try:
    scene.eevee.use_shadows = True
    scene.eevee.shadow_resolution_scale = 1.0
except Exception as e:
    print("[class] eevee shadow opts skipped:", e)

# tidy up unused datablocks from the removed NPC base
try:
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
except Exception as e:
    print("[class] orphan purge skipped:", e)

# put the 思艺 collection and new collections in view; deselect everything
for ob in bpy.data.objects:
    ob.select_set(False)
    ob.hide_viewport = False
    ob.hide_render = False
bpy.context.view_layer.update()

bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print("[class] saved", BLEND)
print("[class] objects:", len(bpy.data.objects), "meshes:", len(bpy.data.meshes), "materials:", len(bpy.data.materials))