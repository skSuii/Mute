"""Builds 明德二中站 —— realistic old-style underground side platform (voxel) -> 车站/车站.blend

  * public side platform 720 x 95 px (40.5 x 5.3 m), ceiling 86 px (4.84 m)
  * track bed 26 px (1.46 m) below the platform, rail head 19.5 px (1.10 m) below platform top
    — real subway platform height clearance, two rails (gauge 25.5 px = 1.435 m) on concrete
    sleepers, third rail with yellow protection cover, ballast/concrete bed, cable trough
  * platform: granite floor tiles, yellow tactile warning strip + safety line, light edge strip,
    platform-edge fascia; row of square tiled columns; concrete beams + 24 linear light fixtures;
    old tunnel portals at both ends (dark tunnels, red glow)
  * back wall (Y=0): damp tiled wainscot + pale green upper wall, classroom door with warm frosted
    glass (the only warm light), 联锁控制台 CRT + wall phone, 4-split CCTV monitor, 站名牌「明德二中」,
    线路图, 乘客须知, 停摆挂钟, 褪色标语, sealed exit gate, benches, trash bin, vending machine,
    消火栓, 紧急停车按钮, speakers, CCTV domes, hanging PIDS, hanging 2-aspect signal (green/red lamps
    on separate objects so render script can switch)
  * characters: 14 classmates standing along the yellow line with 车次牌, 林伊伊 near the door,
    沈知夏 (red armband) at the console, 思艺 near the classroom door
Run:  blender --background --factory-startup --python scripts/build_station.py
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
from classroom_kit import U, MeshBuilder, textured_plane  # noqa: E402

ROOT = os.path.dirname(HERE)
ST_DIR = os.path.join(ROOT, "车站")
TEX_DIR = os.path.join(ST_DIR, "textures")
BLEND = os.path.join(ST_DIR, "车站.blend")
for _d in ("renders", "exports", "textures"):
    os.makedirs(os.path.join(ST_DIR, _d), exist_ok=True)

# ============================================================================
# Geometry constants (px; 1 px = 0.05625 m)
# ============================================================================
X_L, X_R = -360.0, 360.0      # 720 px = 40.5 m long platform
Y_W = 0.35                    # inner face of the back wall (upper wall); wainscot face = 0.90
Y_WSC = 0.90
Y_E = 95.0                    # platform edge
Y_F = 158.0                   # far wall inner face
Z_C = 86.0                    # ceiling height 4.84 m
Z_BED = -26.0                 # track bed slab top (1.46 m below platform)
TRACK_Y = 126.0               # track centre line
GAUGE = 25.5                  # 1.435 m -> 25.5 px
RAIL_Y0 = TRACK_Y - GAUGE / 2.0   # 113.25
RAIL_Y1 = TRACK_Y + GAUGE / 2.0   # 138.75
RAIL_TOP = -19.5              # 19.5 px (1.10 m) below platform floor
COL_XS = [-300.0, -220.0, -140.0, -60.0, 20.0, 100.0, 180.0, 260.0, 340.0]
COL_Y = 46.0

# ----------------------------------------------------------------------------
# Fresh scene
# ----------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
try:
    bpy.context.preferences.filepaths.save_version = 0
except Exception:
    pass
scene = bpy.context.scene
scene.name = "Mingde_Erzhong_Station"
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0
scene.frame_start = 1
scene.frame_end = 1
for blk in (bpy.data.meshes, bpy.data.lights, bpy.data.cameras, bpy.data.materials):
    for d in list(blk):
        blk.remove(d)

rng = random.Random(20261219)

# ----------------------------------------------------------------------------
# Materials
# ----------------------------------------------------------------------------
_FLAT = {}
_EMIT = {}
_TEX = {}


def st_flat(hexcol, rough=0.85, spec=0.12, metallic=0.0, name=None):
    key = (hexcol.upper(), round(rough, 2), round(spec, 2), round(metallic, 2), name)
    if key in _FLAT:
        return _FLAT[key]
    col = K.hex2lin(hexcol)
    mat = bpy.data.materials.new(name or ("ST_" + hexcol.lstrip("#").upper()))
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*col, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = spec
    bsdf.inputs["Metallic"].default_value = metallic
    mat.diffuse_color = (*col, 1.0)
    mat.use_fake_user = True
    _FLAT[key] = mat
    return mat


def st_emit(hexcol, strength=3.0, name=None):
    key = (hexcol.upper(), round(strength, 2), name)
    if key in _EMIT:
        return _EMIT[key]
    col = K.hex2lin(hexcol)
    mat = bpy.data.materials.new(name or ("ST_EM_" + hexcol.lstrip("#").upper() + "_" + str(strength)))
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*col, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.6
    bsdf.inputs["Specular IOR Level"].default_value = 0.1
    bsdf.inputs["Emission Color"].default_value = (*col, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    mat.diffuse_color = (*col, 1.0)
    mat.use_fake_user = True
    _EMIT[key] = mat
    return mat


def st_tex(key, png, emit=0.0, rough=0.75, spec=0.1):
    if key in _TEX:
        return _TEX[key]
    mat = bpy.data.materials.new("ST_TEX_" + key)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    img = bpy.data.images.load(os.path.join(TEX_DIR, png))
    img.name = "ST_" + png
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Closest"
    tex.extension = "EXTEND"
    tex.location = (-360, 220)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = spec
    if emit > 0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit
    mat["image"] = png
    mat.use_fake_user = True
    _TEX[key] = mat
    return mat


# ----------------------------------------------------------------------------
# Collections
# ----------------------------------------------------------------------------
def make_coll(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


COL_ARCH = make_coll("Station_Arch")
COL_CEIL = make_coll("Station_Ceiling")
COL_PROPS = make_coll("Station_Props")
COL_SIGNS = make_coll("Station_Signs")
COL_CHAR = make_coll("Station_Characters")
COL_LIGHT = make_coll("Station_Lights")
COL_CAM = make_coll("Station_Camera")
COL_TRAIN = make_coll("Station_Train")

# ----------------------------------------------------------------------------
# Palette
# ----------------------------------------------------------------------------
TILE_COLS = ["#6E7674", "#747C79", "#69716F", "#727A77", "#6C7572"]
WALL_UP = "#7F8B85"
WSC = "#A3AEA8"
GROUT = "#76817C"
BASE = "#49554F"
CEIL_COL = "#3A4644"
BEAM_COL = "#4F5C59"
FARWALL = "#3D4746"
CONC = "#4B5754"
SLEEPER = "#626764"
RAIL_HEAD = "#C3CBC8"
RAIL_RUST = "#5B3A2C"
RAIL_WEB = "#4C3A31"
YEL = "#C9A63E"
YEL_HI = "#DDB54A"
EDGE_STRIP = "#A9B1AD"
DOOR_WOOD = "#B98E5C"
DOOR_PANEL = "#C49A67"
DOOR_DARK = "#7A5836"
DARK_METAL = "#3A4543"
MID_METAL = "#5F6E6A"

# ============================================================================
# 1. FLOOR  (ST_Floor, ST_PlatformEdge)
# ============================================================================
floor = MeshBuilder("ST_Floor")
# dark grout slab underneath
floor.box((X_L - 4, -4, -2.2), (X_R + 4, Y_E + 0.5, -0.55), st_flat("#4A5451", 0.9, 0.08))
# granite tiles: 7 rows of 12 px (Y 0..84) + edge zone
rows_y = [0.0 + i * 12.0 for i in range(7)]  # 0..72, each 12
for ri, y0 in enumerate(rows_y):
    x = X_L
    while x < X_R - 0.01:
        x1 = min(X_R, x + 12.0)
        col = rng.choice(TILE_COLS)
        floor.box((x + 0.12, y0 + 0.12, -0.55), (x1 - 0.12, y0 + 12.0 - 0.12, 0.0), st_flat(col, 0.62, 0.35))
        x = x1
# yellow tactile strip Y 84..90 (base + raised bars)
floor.box((X_L, 84.0, -0.1), (X_R, 90.0, 0.32), st_flat("#B8953A", 0.8, 0.12))
x = X_L + 2.0
while x < X_R - 2.0:
    floor.box((x - 1.5, 85.0, 0.32), (x + 1.5, 89.0, 0.72), st_flat(YEL_HI, 0.75, 0.15))
    x += 5.0
# painted yellow safety line Y 90..92.4
floor.box((X_L, 90.0, -0.1), (X_R, 92.4, 0.08), st_flat(YEL, 0.78, 0.15))
# light stone edge strip Y 92.4..95
floor.box((X_L, 92.4, -0.1), (X_R, 95.0, 0.06), st_flat(EDGE_STRIP, 0.6, 0.3))
floor.build(COL_ARCH)

edge = MeshBuilder("ST_PlatformEdge")
# vertical fascia from track bed to platform top
edge.box((X_L - 4, Y_E, Z_BED - 2), (X_R + 4, Y_E + 1.6, -0.05), st_flat("#58615E", 0.88, 0.1))
# steel nosing lip at the very edge
edge.box((X_L, Y_E - 0.4, -1.2), (X_R, Y_E + 0.8, -0.05), st_flat("#8D9793", 0.45, 0.4, 0.4))
# cable trough bolted on the fascia
edge.box((X_L, Y_E + 1.6, -14.0), (X_R, Y_E + 3.0, -10.0), st_flat("#3E4745", 0.85, 0.12))
edge.box((X_L, Y_E + 3.0, -11.2), (X_R, Y_E + 3.05, -10.6), st_flat("#56615E", 0.7, 0.15))
edge.build(COL_ARCH)

# a few damp stains / puddles on tiles (thin darker patches)
stain = MeshBuilder("ST_FloorStains")
for _ in range(26):
    cx = rng.uniform(X_L + 20, X_R - 20)
    cy = rng.uniform(10, 80)
    rx = rng.uniform(3, 9)
    ry = rng.uniform(1.5, 4)
    stain.box((cx - rx, cy - ry, -0.02), (cx + rx, cy + ry, 0.015), st_flat("#58615E", 0.35, 0.5))
stain.build(COL_ARCH)

# ============================================================================
# 2. TRACK  (ST_Track) — real-style track bed, sleepers, rails, third rail
# ============================================================================
track = MeshBuilder("ST_Track")
track.box((X_L - 4, Y_E, Z_BED - 2.0), (X_R + 4, Y_F + 4, Z_BED), st_flat("#3F4644", 0.92, 0.08))
# dirt patches on track bed
for _ in range(40):
    cx = rng.uniform(X_L + 10, X_R - 10)
    cy = rng.uniform(Y_E + 4, Y_F - 4)
    rx = rng.uniform(2, 8)
    ry = rng.uniform(1, 4)
    track.box((cx - rx, cy - ry, Z_BED - 0.01), (cx + rx, cy + ry, Z_BED + 0.03), st_flat("#353C3A", 0.95, 0.05))

# concrete sleepers
x = X_L + 4.0
si = 0
while x < X_R - 2.0:
    col = SLEEPER if si % 2 == 0 else "#5C615E"
    track.box((x - 2.3, 102.0, Z_BED), (x + 2.3, 150.0, Z_BED + 2.6), st_flat(col, 0.9, 0.08))
    # rail fastening pads
    for ry in (RAIL_Y0, RAIL_Y1):
        track.box((x - 1.4, ry - 2.4, Z_BED + 2.6), (x + 1.4, ry + 2.4, Z_BED + 2.95), st_flat("#2E3230", 0.7, 0.2))
    x += 11.0
    si += 1

# rails: foot + web + shiny head
for ry in (RAIL_Y0, RAIL_Y1):
    track.box((X_L - 4, ry - 1.8, Z_BED + 2.6), (X_R + 4, ry + 1.8, Z_BED + 3.7), st_flat(RAIL_RUST, 0.85, 0.15))
    track.box((X_L - 4, ry - 0.55, Z_BED + 3.7), (X_R + 4, ry + 0.55, Z_BED + 5.2), st_flat(RAIL_WEB, 0.8, 0.2))
    track.box((X_L - 4, ry - 1.15, Z_BED + 5.2), (X_R + 4, ry + 1.15, RAIL_TOP), st_flat(RAIL_HEAD, 0.28, 0.55, 0.85))

# third rail on the far side + yellow protection cover
track.box((X_L - 4, 150.4, -16.0), (X_R + 4, 153.2, -13.0), st_flat("#4B4F4C", 0.6, 0.35, 0.5))
track.box((X_L - 4, 149.6, -10.5), (X_R + 4, 154.2, -3.2), st_flat("#B2913A", 0.8, 0.12))
track.box((X_L - 4, 149.3, -3.2), (X_R + 4, 154.5, -2.4), st_flat("#8E7229", 0.85, 0.1))
x = X_L + 20.0
while x < X_R:
    track.box((x - 1.2, 154.2, Z_BED), (x + 1.2, 157.2, -15.0), st_flat("#5A605D", 0.85, 0.1))
    x += 44.0
track.build(COL_ARCH)

# ============================================================================
# 3. WALLS + COLUMNS + CEILING
# ============================================================================
walls = MeshBuilder("ST_Walls")
# back wall body
walls.box((X_L - 4, -4.0, 0.0), (X_R + 4, Y_W, Z_C), st_flat(WALL_UP, 0.92, 0.06))
# damp streaks on upper wall
for _ in range(30):
    sx = rng.uniform(X_L + 6, X_R - 6)
    sw = rng.uniform(1.2, 4.5)
    z0 = rng.uniform(42, 58)
    z1 = rng.uniform(z0 + 6, 84)
    walls.box((sx, Y_W, z0), (sx + sw, Y_W + 0.08, z1), st_flat(rng.choice(["#74807A", "#88948E", "#6B7772"]), 0.92, 0.06))
# wainscot band
walls.box((X_L - 4, Y_W, 0.0), (X_R + 4, Y_WSC, 42.0), st_flat(WSC, 0.7, 0.25))
# tile seams (vertical every 8 px, horizontal every 10 px)
x = X_L
while x <= X_R:
    walls.box((x - 0.16, Y_WSC, 4.2), (x + 0.16, Y_WSC + 0.1, 42.0), st_flat(GROUT, 0.8, 0.1))
    x += 8.0
for zz in (12.0, 22.0, 32.0, 42.0):
    walls.box((X_L - 4, Y_WSC, zz - 0.16), (X_R + 4, Y_WSC + 0.1, zz + 0.16), st_flat(GROUT, 0.8, 0.1))
# baseboard + top cap
walls.box((X_L - 4, Y_WSC, 0.0), (X_R + 4, Y_WSC + 0.28, 4.2), st_flat(BASE, 0.8, 0.12))
walls.box((X_L - 4, Y_WSC, 42.0), (X_R + 4, Y_WSC + 0.32, 43.4), st_flat("#6E7A74", 0.85, 0.1))

# far wall (across the track)
walls.box((X_L - 4, Y_F, Z_BED - 2), (X_R + 4, Y_F + 4.0, Z_C), st_flat(FARWALL, 0.94, 0.05))
for zz in (-8.0, 18.0, 46.0):
    walls.box((X_L - 4, Y_F - 0.25, zz), (X_R + 4, Y_F, zz + 1.6), st_flat("#4B5654", 0.9, 0.08))
# cable brackets on far wall
x = X_L + 12.0
while x < X_R:
    walls.box((x, Y_F - 1.3, -12.0), (x + 1.4, Y_F, -5.0), st_flat("#2F3836", 0.85, 0.1))
    x += 36.0

# end walls with tunnel portals (opening Y 100..156, Z -26..52 with stepped arch)
for sx in (1, -1):
    xa, xb = (X_R, X_R + 4.0) if sx > 0 else (X_L - 4.0, X_L)
    m = st_flat(CONC, 0.92, 0.06)
    walls.box((xa, -4.0, Z_BED - 2), (xb, 100.0, Z_C), m)
    walls.box((xa, 156.0, Z_BED - 2), (xb, Y_F + 4.0, Z_C), m)
    walls.box((xa, 100.0, 52.0), (xb, 156.0, Z_C), m)
    walls.box((xa, 100.0, 45.0), (xb, 108.0, 52.0), m)
    walls.box((xa, 148.0, 45.0), (xb, 156.0, 52.0), m)
    # hazard stripe blocks at the portal foot
    walls.box((xa - (0.15 if sx > 0 else 0.0), 96.0, 0.0), (xb + (0.15 if sx < 0 else 0.0), 100.0, 6.0), st_flat("#B2913A", 0.82, 0.12))
walls.build(COL_ARCH)

# tunnel interiors (very dark tubes behind the portals)
tunnel = MeshBuilder("ST_Tunnel")
BLACK = st_flat("#060909", 1.0, 0.02)
for sx in (1, -1):
    x0, x1 = (X_R + 4.0, X_R + 76.0) if sx > 0 else (X_L - 76.0, X_L - 4.0)
    tunnel.box((x0, 96.0, Z_BED - 4.0), (x1, 100.0, 58.0), BLACK)     # near side wall
    tunnel.box((x0, 156.0, Z_BED - 4.0), (x1, 160.0, 58.0), BLACK)    # far side wall
    tunnel.box((x0, 96.0, 54.0), (x1, 160.0, 60.0), BLACK)            # roof
    tunnel.box((x1 - 1.0, 96.0, Z_BED - 4.0), (x1 + 1.0, 160.0, 58.0), BLACK)  # end cap
tunnel.build(COL_ARCH)

# columns
colb = MeshBuilder("ST_Columns")
for cx in COL_XS:
    colb.box((cx - 7.2, COL_Y - 7.2, 0.0), (cx + 7.2, COL_Y + 7.2, 4.2), st_flat("#3E4A48", 0.82, 0.14))
    colb.box((cx - 5.0, COL_Y - 5.0, 4.2), (cx + 5.0, COL_Y + 5.0, 84.0), st_flat("#AAB6B0", 0.68, 0.25))
    # yellow / black anti-collision band just above base
    for k in range(4):
        z0 = 4.2 + k * 1.15
        colb.box((cx - 5.12, COL_Y - 5.08, z0), (cx + 5.12, COL_Y - 4.98, z0 + 1.15),
                 st_flat("#C7A63F" if k % 2 == 0 else "#262B2A", 0.8, 0.12))
        colb.box((cx - 5.12, COL_Y + 4.98, z0), (cx + 5.12, COL_Y + 5.08, z0 + 1.15),
                 st_flat("#C7A63F" if k % 2 == 0 else "#262B2A", 0.8, 0.12))
    # tiled horizontal seams
    for zz in (14.0, 24.0, 34.0, 44.0, 54.0, 64.0, 74.0):
        colb.box((cx - 5.1, COL_Y - 5.1, zz - 0.15), (cx + 5.1, COL_Y + 5.1, zz + 0.15), st_flat(GROUT, 0.8, 0.1))
    # teal line band
    colb.box((cx - 5.15, COL_Y - 5.15, 36.0), (cx + 5.15, COL_Y + 5.15, 38.4), st_flat("#2F6B66", 0.7, 0.2))
    # capital collar
    colb.box((cx - 6.2, COL_Y - 6.2, 84.0), (cx + 6.2, COL_Y + 6.2, Z_C), st_flat("#3E4A48", 0.82, 0.14))
colb.build(COL_ARCH)

# ceiling + beams (hidden in cutaway) — Station_Ceiling collection
ceil = MeshBuilder("ST_Ceiling")
ceil.box((X_L - 4, -4.0, Z_C), (X_R + 4, Y_F + 4.0, Z_C + 4.0), st_flat(CEIL_COL, 0.9, 0.08))
for bx in (-315, -225, -135, -45, 45, 135, 225, 315):
    ceil.box((bx - 3.2, -4.0, 79.5), (bx + 3.2, Y_F + 4.0, Z_C), st_flat(BEAM_COL, 0.9, 0.08))
ceil.build(COL_CEIL)

# linear light fixtures: 2 rows × 12 segments of 44 px
fixt = MeshBuilder("ST_LightFixtures")
strip_mat = st_emit("#D8EEE2", 5.0, name="ST_EM_STRIP")
for yrow in (26.0, 76.0):
    for k in range(12):
        cxs = -330.0 + k * 60.0
        fixt.box((cxs - 22.6, yrow - 2.4, 78.2), (cxs + 22.6, yrow + 2.4, 79.6), st_flat("#2C3735", 0.85, 0.1))
        fixt.box((cxs - 21.5, yrow - 1.5, 77.6), (cxs + 21.5, yrow + 1.5, 78.3), strip_mat)
fixt.build(COL_CEIL)

# ============================================================================
# 4. PROPS  (ST_Props + a few emissive / separate pieces)
# ============================================================================
P = MeshBuilder("ST_Props")

# ---- classroom door (X -8..8, Z 0..38) with warm frosted glass -------------------
dframe = st_flat(DOOR_DARK, 0.82, 0.12)
P.box((-9.8, 0.9, 0.0), (-8.0, 2.6, 40.6), dframe)
P.box((8.0, 0.9, 0.0), (9.8, 2.6, 40.6), dframe)
P.box((-9.8, 0.9, 38.0), (9.8, 2.6, 40.6), dframe)
P.box((-9.8, 0.9, 0.0), (9.8, 2.7, 0.6), st_flat("#4A3A2A", 0.85, 0.1))  # threshold
P.box((-8.0, 1.15, 0.6), (8.0, 2.05, 37.95), st_flat(DOOR_WOOD, 0.8, 0.14))  # leaf
P.box((-6.4, 2.05, 4.0), (6.4, 2.22, 18.5), st_flat(DOOR_PANEL, 0.8, 0.14))  # lower panel
P.box((-6.0, 2.05, 20.0), (6.0, 2.22, 36.0), st_flat(DOOR_PANEL, 0.8, 0.14))  # upper panel frame
# frosted window (emissive warm) + mullions
P.box((-4.8, 2.1, 22.0), (4.8, 2.3, 34.0), st_emit("#FFD9A0", 6.0, name="ST_EM_DOORGLS"))
P.box((-5.2, 2.1, 27.6), (5.2, 2.34, 28.3), dframe)
P.box((-0.45, 2.1, 21.4), (0.45, 2.34, 34.6), dframe)
P.box((-5.2, 2.1, 21.4), (5.2, 2.34, 22.0), dframe)
P.box((-5.2, 2.1, 34.0), (5.2, 2.34, 34.6), dframe)
# brass handle + small plate
P.box((-7.2, 2.05, 15.0), (-6.4, 2.55, 17.5), st_flat("#D8B25E", 0.4, 0.4, 0.6))
# warm light leak around door gaps
leak = st_emit("#FFC47E", 8.0, name="ST_EM_DOORLEAK")
P.box((-8.12, 2.0, 0.6), (-7.98, 2.12, 37.95), leak)
P.box((7.98, 2.0, 0.6), (8.12, 2.12, 37.95), leak)
P.box((-8.0, 2.0, 37.95), (8.0, 2.12, 38.1), leak)
# door plate next to the door
P.box((9.8, 0.9, 32.0), (21.4, 1.05, 36.4), st_flat("#5A4634", 0.8, 0.1))

# ---- 联锁控制台 (console cabinet) x -62..-42, against wall --------------------
P.box((-62.0, 1.0, 0.0), (-42.0, 9.4, 25.5), st_flat(MID_METAL, 0.72, 0.25))
P.box((-62.8, 1.0, 25.5), (-41.2, 10.4, 26.7), st_flat("#4E5C58", 0.72, 0.25))
# bezel + screen backing
P.box((-61.2, 9.4, 12.8), (-42.8, 10.2, 25.4), st_flat("#2A3331", 0.7, 0.2))
# keyboard shelf + keyboard
P.box((-60.5, 10.2, 10.4), (-43.5, 14.2, 11.3), st_flat("#4A5854", 0.75, 0.2))
P.box((-57.0, 11.0, 11.3), (-47.0, 13.4, 12.1), st_flat("#303A38", 0.7, 0.2))
# small vent slots + red indicator dots
P.box((-60.0, 9.4, 4.0), (-44.0, 9.5, 9.2), st_flat("#4C5A56", 0.8, 0.15))
for i in range(4):
    P.box((-59.5 + i * 3.4, 9.5, 22.4), (-58.9 + i * 3.4, 9.55, 23.0),
          st_emit("#FF5C4A" if i == 0 else "#8CFFC0", 3.0))
# wall phone
P.box((-39.5, 0.9, 25.0), (-35.5, 2.4, 33.4), st_flat("#37423F", 0.75, 0.2))
P.box((-39.0, 2.4, 26.0), (-36.0, 3.4, 32.4), st_flat("#232B29", 0.6, 0.3))

# ---- wall-mounted 4-split CCTV monitor backing (-34, z 50) ---------------------
P.box((-44.8, 0.9, 42.2), (-23.2, 1.15, 57.8), st_flat("#242C2A", 0.8, 0.15))
P.box((-43.6, 1.15, 43.4), (-24.4, 1.28, 56.6), st_flat("#0D1211", 0.6, 0.2))

# ---- 站名牌 backing (x 100, z 48, 60 x 16.9) ----------------------------------
P.box((68.4, 0.9, 38.2), (131.6, 1.05, 57.8), st_flat("#3C4745", 0.8, 0.15))
# route map & notice backings
P.box((36.6, 0.9, 31.2), (65.4, 1.0, 50.8), st_flat("#D9DFD9", 0.85, 0.1))
P.box((23.0, 0.9, 28.2), (36.0, 1.0, 45.8), st_flat("#D9DFD9", 0.85, 0.1))

# ---- wall clock backing (x 138, z 59) -----------------------------------------
P.box((134.0, 0.9, 55.0), (142.0, 1.08, 63.0), st_flat("#343E3C", 0.8, 0.12))

# ---- sealed exit gate (-172..-142) ---------------------------------------------
P.box((-172.0, 0.9, 0.0), (-142.0, 1.06, 42.0), st_flat("#0C1211", 0.9, 0.05))
for i in range(7):
    bx = -169.0 + i * 4.0
    P.box((bx - 0.55, 1.06, 0.0), (bx + 0.55, 1.75, 42.0), st_flat("#59635F", 0.65, 0.3, 0.4))
for zz in (6.0, 17.0, 28.0, 39.0):
    P.box((-171.4, 1.06, zz - 0.65), (-142.6, 1.85, zz + 0.65), st_flat("#4D5754", 0.65, 0.3, 0.4))
P.box((-172.0, 1.75, 20.2), (-142.0, 1.95, 21.6), st_flat("#C7A63F", 0.8, 0.12))
P.box((-172.0, 1.75, 30.4), (-142.0, 1.95, 31.6), st_flat("#C7A63F", 0.8, 0.12))
# exit sign backing above gate
P.box((-170.4, 0.9, 44.0), (-143.6, 1.0, 53.6), st_flat("#143D2B", 0.8, 0.12))

# ---- benches, bins, vending machine, hydrant -----------------------------------
seat_m = st_flat("#8B9691", 0.55, 0.35, 0.3)
leg_m = st_flat("#4C5654", 0.7, 0.25, 0.3)


def add_bench(mb, cx, w):
    x0, x1 = cx - w / 2.0, cx + w / 2.0
    for dy in (3.0, 5.7, 8.4):
        mb.box((x0, dy, 7.0), (x1, dy + 2.2, 8.2), seat_m)
    for lx in (x0 + 3.2, x1 - 3.2):
        mb.box((lx - 0.9, 3.2, 0.0), (lx + 0.9, 4.1, 7.0), leg_m)
        mb.box((lx - 0.9, 8.0, 0.0), (lx + 0.9, 8.9, 7.0), leg_m)
        mb.box((lx - 0.9, 3.2, 3.0), (lx + 0.9, 8.9, 3.7), leg_m)


add_bench(P, -90.0, 44.0)
add_bench(P, 258.0, 46.0)

# trash bin (x 178..192)
P.box((178.0, 1.5, 0.0), (192.0, 9.0, 17.5), st_flat("#4E5A57", 0.8, 0.15))
P.box((177.4, 1.2, 17.5), (192.6, 9.4, 19.2), st_flat("#333D3B", 0.8, 0.15))
P.box((179.0, 8.95, 11.4), (184.2, 9.12, 16.2), st_flat("#4C8C6A", 0.8, 0.15))
P.box((185.8, 8.95, 11.4), (191.0, 9.12, 16.2), st_flat("#4C7FA0", 0.8, 0.15))
P.box((180.2, 8.95, 5.0), (189.8, 9.1, 8.2), st_flat("#28312F", 0.8, 0.1))

# vending machine (x 148..164, z 0..35)
P.box((147.4, 1.0, 0.0), (164.6, 10.0, 35.0), st_flat("#C4D4D3", 0.7, 0.2))
P.box((147.0, 1.0, 35.0), (165.0, 10.4, 36.4), st_flat("#5A6E6C", 0.7, 0.2))
P.box((147.4, 10.0, 0.0), (164.6, 10.12, 2.2), st_flat("#313B39", 0.8, 0.1))

# fire hydrant cabinet (x 214..226, z 10..26)
P.box((214.0, 0.9, 10.0), (226.0, 3.6, 26.0), st_flat("#A63D34", 0.72, 0.2))
P.box((215.2, 3.6, 11.2), (224.8, 3.72, 24.8), st_flat("#BC4A40", 0.72, 0.2))
P.box((219.0, 3.72, 16.6), (221.0, 3.8, 22.2), st_flat("#EFE9DC", 0.8, 0.1))
P.box((217.2, 3.72, 18.6), (222.8, 3.8, 20.2), st_flat("#EFE9DC", 0.8, 0.1))
P.box((225.0, 3.72, 16.2), (225.8, 4.3, 19.8), st_flat("#DCD6C8", 0.6, 0.3, 0.3))

# ---- speakers on wall (x -102 / +112, z 67) ------------------------------------
for sx in (-102.0, 112.0):
    P.box((sx - 1.6, Y_W, 66.0), (sx + 1.6, 2.4, 70.2), st_flat("#7A8581", 0.8, 0.15))
    P.box((sx - 3.4, 2.0, 65.2), (sx + 3.4, 4.6, 71.2), st_flat("#A9B3AE", 0.75, 0.15))
    P.box((sx - 2.2, 4.6, 66.4), (sx + 2.2, 4.9, 70.0), st_flat("#394341", 0.8, 0.1))

# ---- CCTV domes (2) ------------------------------------------------------------
for cx, cy in ((-32.0, 22.0), (128.0, 22.0)):
    P.box((cx - 0.7, cy - 0.7, 80.0), (cx + 0.7, cy + 0.7, Z_C), st_flat("#2B3533", 0.7, 0.2))
    P.box((cx - 3.0, cy - 3.0, 77.4), (cx + 3.0, cy + 3.0, 80.0), st_flat("#222B29", 0.5, 0.3))
    P.box((cx - 2.1, cy - 2.1, 75.6), (cx + 2.1, cy + 2.1, 77.4), st_flat("#111615", 0.25, 0.5))
    P.box((cx - 0.4, cy - 3.1, 78.4), (cx + 0.4, cy - 2.9, 79.0), st_emit("#FF4030", 3.0))

# ---- 紧急停车按钮 on column at X=20 (front face, y 41) ------------------------
P.box((16.8, 40.15, 21.6), (23.2, 41.0, 25.6), st_flat("#C7A63F", 0.78, 0.15))
P.box((18.3, 39.7, 22.5), (21.7, 40.2, 24.7), st_flat("#C0392F", 0.55, 0.35))
P.box((19.4, 39.35, 23.1), (20.6, 39.75, 24.1), st_flat("#E4554A", 0.45, 0.4))

# ---- hanging PIDS (x 42..74, Y 42..46, Z 66..75) -------------------------------
P.box((45.0, 43.5, 75.0), (46.2, 44.5, Z_C), st_flat(DARK_METAL, 0.7, 0.2))
P.box((69.8, 43.5, 75.0), (71.0, 44.5, Z_C), st_flat(DARK_METAL, 0.7, 0.2))
P.box((41.4, 41.6, 65.8), (74.6, 46.4, 75.2), st_flat("#1D2523", 0.7, 0.2))
P.box((41.0, 41.2, 65.2), (75.0, 46.8, 66.0), st_flat("#1D2523", 0.7, 0.2))
P.box((41.0, 41.2, 75.0), (75.0, 46.8, 75.8), st_flat("#1D2523", 0.7, 0.2))

# ---- hanging 2-aspect signal (housing/backboard/visor); lamps are separate ----
P.box((97.4, 100.4, 72.0), (98.6, 101.6, Z_C), st_flat(DARK_METAL, 0.7, 0.2))
P.box((102.0, 94.0, 43.0), (102.9, 108.0, 79.0), st_flat("#121816", 0.8, 0.1))
P.box((94.0, 97.6, 49.6), (102.0, 104.4, 72.4), st_flat("#1E2624", 0.7, 0.2))
P.box((92.0, 97.2, 49.2), (94.4, 104.8, 50.2), st_flat("#121816", 0.8, 0.1))
P.box((91.6, 98.6, 57.6), (94.6, 103.4, 58.7), st_flat("#101514", 0.8, 0.1))
P.box((91.6, 98.6, 65.6), (94.6, 103.4, 66.7), st_flat("#101514", 0.8, 0.1))
# little signal number plate
P.box((93.6, 99.0, 46.0), (94.0, 103.0, 49.0), st_flat("#E6E0CC", 0.7, 0.1))

P.build(COL_PROPS)

# signal lamps (separate objects so render script can toggle green/red)
mat_g_on = st_emit("#5CFFB0", 9.0, name="ST_SIG_G_ON")
mat_g_off = st_flat("#123A2A", 0.6, 0.2, name="ST_SIG_G_OFF")
mat_r_on = st_emit("#FF3B30", 9.0, name="ST_SIG_R_ON")
mat_r_off = st_flat("#3E1512", 0.6, 0.2, name="ST_SIG_R_OFF")

lamp_g = MeshBuilder("ST_Signal_GreenLamp")
lamp_g.box((92.9, 99.3, 54.3), (94.3, 102.7, 57.3), mat_g_on)
lamp_g.build(COL_PROPS)

lamp_r = MeshBuilder("ST_Signal_RedLamp")
lamp_r.box((92.9, 99.3, 62.3), (94.3, 102.7, 65.3), mat_r_off)
lamp_r.build(COL_PROPS)

# ============================================================================
# 4b. AXLE COUNTER (计轴器) — 站台尽头 X≈272：轨旁计轴复位箱 + 轨边磁头 + 计数小屏
# ============================================================================
AXLE_X = 272.0
ax = MeshBuilder("ST_AxleCounter")
haz_y = st_flat("#C7A63F", 0.78, 0.15)
haz_k = st_flat("#262B2A", 0.80, 0.12)
ax_metal = st_flat("#4A5653", 0.75, 0.22, 0.2)
ax.box((AXLE_X - 4.2, 85.2, 0.0), (AXLE_X + 4.2, 90.4, 10.0), ax_metal)                 # pedestal
ax.box((AXLE_X - 5.4, 83.8, 10.0), (AXLE_X + 5.4, 92.0, 24.0), haz_y)                  # cabinet
for _z0, _z1 in ((11.0, 12.8), (15.0, 16.8)):                                            # hazard bands
    ax.box((AXLE_X - 5.46, 83.72, _z0), (AXLE_X + 5.46, 83.86, _z1), haz_k)
    ax.box((AXLE_X - 5.46, 91.94, _z0), (AXLE_X + 5.46, 92.08, _z1), haz_k)
ax.box((AXLE_X - 6.0, 83.2, 24.0), (AXLE_X + 6.0, 92.6, 25.4), haz_k)                   # cap
ax.box((AXLE_X - 4.8, 83.35, 17.2), (AXLE_X + 4.8, 83.82, 23.4), st_flat("#161D1C", 0.7, 0.2))  # display bezel
ax.box((AXLE_X + 3.5, 83.28, 13.1), (AXLE_X + 4.9, 83.84, 14.5), st_flat("#C0392F", 0.5, 0.35))  # reset button
# conduit from cabinet → platform edge → down the fascia → track bed → sensor heads
ax.box((AXLE_X - 0.8, 90.4, 0.0), (AXLE_X + 0.8, 96.2, 1.2), ax_metal)
ax.box((AXLE_X - 0.8, 95.9, -19.0), (AXLE_X + 0.8, 97.5, 1.2), ax_metal)
ax.box((AXLE_X - 0.6, 96.6, Z_BED), (AXLE_X + 0.6, 112.0, Z_BED + 1.0), ax_metal)
ax.box((AXLE_X - 0.6, 112.0, Z_BED), (AXLE_X + 0.6, 140.5, Z_BED + 0.5), st_flat("#2E3432", 0.8, 0.1))
# wheel sensor heads straddling both rails (two per rail)
for _sx in (AXLE_X - 3.2, AXLE_X + 3.2):
    for _ry in (RAIL_Y0, RAIL_Y1):
        ax.box((_sx - 1.15, _ry - 3.0, RAIL_TOP - 0.3), (_sx + 1.15, _ry + 3.0, RAIL_TOP + 1.5), haz_y)
        ax.box((_sx - 1.25, _ry - 3.1, RAIL_TOP + 1.5), (_sx + 1.25, _ry + 3.1, RAIL_TOP + 2.0), haz_k)
ax.build(COL_PROPS)

# ============================================================================
# 5. TEXTURED SIGNS  (Station_Signs)
# ============================================================================
SIGNS = []


def tp(name, facing, center, w, h, mat):
    """Create a textured sign plane in Station_Signs and remember it."""
    ob = textured_plane(name, facing, center, w, h, mat, COL_SIGNS)
    SIGNS.append(ob)
    return ob


# wall signs on the back wall (face +Y)
# console CRT (its material is created here so the name is ST_TEX_console_idle)
SIGNS.append(textured_plane("ST_Sign_Console", "+Y", (-52.0, 10.24, 19.1), 15.6, 10.14,
                            st_tex("console_idle", "console_idle.png", emit=1.25, rough=0.35), COL_SIGNS))
st_tex("console_occupied", "console_occupied.png", emit=1.25, rough=0.35)  # pre-create for render swapping
SIGNS.append(textured_plane("ST_Sign_Monitor", "+Y", (-34.0, 1.32, 50.0), 19.2, 14.4,
                            st_tex("monitor_without_siyi", "monitor_without_siyi.png", emit=1.1, rough=0.35), COL_SIGNS))
st_tex("monitor_with_siyi", "monitor_with_siyi.png", emit=1.1, rough=0.35)  # pre-create

tp("ST_Sign_DoorPlate", "+Y", (15.6, 1.06, 34.2), 10.4, 3.04, st_tex("door_plate", "door_plate.png", rough=0.8))
tp("ST_Sign_Notice", "+Y", (29.5, 1.02, 37.0), 11.4, 15.96, st_tex("notice_board", "notice_board.png", rough=0.8))
tp("ST_Sign_RouteMap", "+Y", (51.0, 1.02, 41.0), 28.0, 17.5, st_tex("route_map", "route_map.png", rough=0.8))
tp("ST_Sign_StationName", "+Y", (100.0, 1.07, 48.0), 60.0, 16.875, st_tex("station_name", "station_name.png", emit=0.35, rough=0.75))
tp("ST_Sign_Clock", "+Y", (138.0, 1.10, 59.0), 7.6, 7.6, st_tex("clock_stopped", "clock_stopped.png", rough=0.6))
tp("ST_Sign_Exit", "+Y", (-157.0, 1.02, 48.8), 24.0, 8.25, st_tex("exit_sign", "exit_sign.png", emit=0.6, rough=0.7))
tp("ST_Sign_Danger", "+Y", (-157.0, 1.98, 30.0), 14.0, 5.92, st_tex("notice_danger", "notice_danger.png", rough=0.8))
tp("ST_Sign_Slogan", "+Y", (210.0, Y_W + 0.1, 64.0), 100.0, 12.5, st_tex("slogan", "slogan.png", rough=0.9, spec=0.04))
tp("ST_Sign_Vending", "+Y", (156.0, 10.14, 17.6), 15.0, 27.69, st_tex("vending", "vending.png", emit=1.05, rough=0.4))
# hanging PIDS screen faces -X (seen from the west end of the platform)
tp("ST_Sign_PIDS", "-X", (41.25, 44.0, 70.5), 29.0, 8.29, st_tex("pids_idle", "pids_idle.png", emit=1.35, rough=0.35))
# 计轴计数器小屏（默认 0000；渲染脚本可换 axle_one）
SIGNS.append(textured_plane("ST_Sign_AxleCounter", "-Y", (AXLE_X, 83.28, 20.25), 8.4, 5.35,
                            st_tex("axle_zero", "axle_zero.png", emit=1.25, rough=0.35), COL_SIGNS))
st_tex("axle_one", "axle_one.png", emit=1.25, rough=0.35)  # pre-create for render swapping
# 路票：默认立在键盘台边（ST_Sign_TicketShelf）；塞进思艺手里那张（ST_Sign_TicketHand）默认隐藏
_ticket_mat = st_tex("ticket", "ticket.png", rough=0.85)
SIGNS.append(textured_plane("ST_Sign_TicketShelf", "+Y", (-49.5, 12.7, 15.57), 5.8, 7.73, _ticket_mat, COL_SIGNS))
ticket_hand = textured_plane("ST_Sign_TicketHand", "-Y", (10.0, 40.7, 18.6), 5.8, 7.73, _ticket_mat, COL_SIGNS)
ticket_hand["base_hidden"] = 1
# 沈知夏's handheld terminal is added after characters (as a sign plane)
# train cards (one texture reused for 15 planes) — created after characters

# ============================================================================
# 6. CHARACTERS
# ============================================================================
def append_named(name, coll):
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


def append_siyi(coll):
    path = os.path.join(ROOT, "角色", "思艺", "思艺.blend")
    with bpy.data.libraries.load(path, link=False) as (data_from, data_to):
        assert "Protagonist" in data_from.collections, list(data_from.collections)
        data_to.collections = ["Protagonist"]
    src = data_to.collections[0]
    coll.children.link(src)
    rig = bpy.data.objects["RIG_Protagonist"]
    rig.location = (0.0, 0.0, 0.0)
    rig.rotation_euler = (0.0, 0.0, 0.0)
    if rig.animation_data:
        rig.animation_data.action = None
    poses.reset_pose(rig)
    return rig


def place(rig, px, py, pz=0.0, rot_z_deg=0.0):
    rig.location = (px * U, py * U, pz * U)
    rig.rotation_euler = (0.0, 0.0, math.radians(rot_z_deg))


def idle_pose():
    return poses.idle_def()["keys"][0][1]


def hold_pose():
    """Idle stand, but both arms bent forward as if pinching a card at chest height."""
    base = poses.idle_def()["keys"][0][1]
    bones = dict(base["bones"])
    bones.update(poses.arm_rots("L", 66.0, -42.0, 88.0, 16.0))
    bones.update(poses.arm_rots("R", -66.0, -42.0, 88.0, 16.0))
    return {"hips_loc": base.get("hips_loc", (0.0, 0.0, 0.0)), "bones": bones}


card_mat = st_tex("train_card", "train_card.png", rough=0.8)
LINE_Y = 78.0
left_xs = [-128.0, -115.0, -102.0, -89.0, -76.0, -63.0, -50.0]
right_xs = [40.0, 53.0, 66.0, 79.0, 92.0, 105.0, 118.0]
LINE_XS = left_xs + right_xs

lineup_names = [s[0] for s in ROSTER.STUDENTS if s[0] != ROSTER.DESKMATE_NAME]
assert len(lineup_names) == 14, lineup_names

for i, name in enumerate(lineup_names):
    rig = append_named(name, COL_CHAR)
    px = LINE_XS[i]
    place(rig, px, LINE_Y, 0.0, rot_z_deg=180.0)
    poses.apply_pose(rig, hold_pose())
    # 车次牌 pinched in front of the chest (character faces +Y after 180° rotation)
    card = textured_plane("ST_Card_%02d" % i, "+Y", (px, LINE_Y + 4.9, 18.2), 2.9, 4.35, card_mat, COL_CHAR)
    print(f"[station] {name} in line at ({px}, {LINE_Y})")

# 林伊伊 — near the door, turned back toward the classroom door
lin = append_named(ROSTER.DESKMATE_NAME, COL_CHAR)
place(lin, 16.0, 63.0, 0.0, rot_z_deg=0.0)
poses.apply_pose(lin, hold_pose())
lin_card = textured_plane("ST_Card_Lin", "-Y", (16.0, 63.0 - 4.9, 18.2), 2.9, 4.35, card_mat, COL_CHAR)

# 沈知夏 — duty officer at the console, red armband + handheld terminal
shen = append_named(ROSTER.TEACHER_NAME, COL_CHAR)
place(shen, -65.0, 15.0, 0.0, rot_z_deg=180.0)
poses.apply_pose(shen, hold_pose())
armband = MeshBuilder("ST_Armband_" + ROSTER.TEACHER_NAME)
armband.box((5.2, -2.1, 19.6), (7.8, 2.1, 24.4), st_flat("#C0392F", 0.78, 0.15))
armband.box((5.9, -2.22, 21.2), (7.1, -2.08, 22.7), st_flat("#E8C36A", 0.7, 0.15))
armband.build(COL_CHAR, shen)
term_plane = textured_plane("ST_Sign_Terminal", "+Y", (-65.0, 15.0 + 5.1, 18.0), 5.4, 3.78,
                            st_tex("terminal_idle", "terminal_idle.png", emit=1.3, rough=0.35), COL_CHAR)

# 思艺 — default: standing just outside the classroom door, looking around
siyi = append_siyi(COL_CHAR)
SIYI_HOME = (2.0, 60.0, 0.0, 162.0)
place(siyi, *SIYI_HOME)
poses.apply_pose(siyi, idle_pose())
print("[station] 思艺 default at", SIYI_HOME)

# ============================================================================
# 6b. TRAIN (特快列车) — 鼻尖在 X=TRAIN_PARK，车身向 +X 延伸；车头朝 -X 进站
#     整列车放在 Station_Train 集合里，渲染脚本整组沿 X 平移（默认停在隧道外）
# ============================================================================
TRAIN_PARK = 620.0
TY0, TY1 = 101.5, 150.5        # 49 px = 2.76 m wide
TZ0, TZ1 = -16.5, 43.0         # floor skirt .. roof (fits the tunnel arch, top opening z=52)
t_white = st_flat("#C2C9C4", 0.62, 0.28)
t_white2 = st_flat("#B6BEB9", 0.66, 0.24)
t_dark = st_flat("#3A4442", 0.78, 0.18)
t_teal = st_flat("#2F6B66", 0.65, 0.25)
t_roof = st_flat("#6E7874", 0.8, 0.14)
t_glass = st_flat("#0D1514", 0.22, 0.55)
t_black = st_flat("#141B1A", 0.75, 0.15)
t_rust = st_flat("#8A6A52", 0.85, 0.1)
t_bumper = st_flat("#48524F", 0.7, 0.22, 0.2)
t_coupler = st_flat("#2A322F", 0.75, 0.18)

train_b = MeshBuilder("ST_Train_Body")


def add_train_car(mb, x0, L=238.0, with_rust=True):
    x1 = x0 + L
    mb.box((x0 + 0.6, TY0, TZ0), (x1 - 0.6, TY1, TZ1), t_white)
    mb.box((x0, TY0 - 0.35, TZ0), (x1, TY1 + 0.35, TZ0 + 7.5), t_dark)            # skirt
    mb.box((x0 - 0.1, TY0 - 0.15, 5.0), (x1 + 0.1, TY1 + 0.15, 8.0), t_teal)       # belt line
    mb.box((x0 + 1.0, 107.0, TZ1), (x1 - 1.0, 145.0, TZ1 + 1.4), t_roof)         # roof strip
    for ax0 in (x0 + 36.0, x0 + 150.0):                                           # AC units
        mb.box((ax0, 114.0, TZ1 + 1.4), (ax0 + 44.0, 138.0, TZ1 + 4.8), t_roof)
        mb.box((ax0 + 4.0, 117.0, TZ1 + 4.8), (ax0 + 40.0, 135.0, TZ1 + 5.0), t_dark)
    for dx in (52.0, 168.0):                                                      # doors
        cx = x0 + dx
        mb.box((cx - 10.0, TY0 - 0.5, -9.0), (cx + 10.0, TY1 + 0.5, 41.4), t_white2)
        mb.box((cx - 0.35, TY0 - 0.62, -9.0), (cx + 0.35, TY1 + 0.62, 41.4), t_black)
        for leaf in (-6.4, 2.2):
            mb.box((cx + leaf, TY0 - 0.62, 19.0), (cx + leaf + 4.2, TY0 - 0.5, 31.0), t_glass)
            mb.box((cx + leaf, TY1 + 0.5, 19.0), (cx + leaf + 4.2, TY1 + 0.62, 31.0), t_glass)
        mb.box((cx - 11.2, TY0 - 0.5, 41.4), (cx + 11.2, TY1 + 0.5, 42.6), t_dark)
    if with_rust:
        for _ in range(10):
            rx = x0 + rng.uniform(6, L - 16)
            rz = rng.uniform(-9.0, 2.0)
            mb.box((rx, TY0 - 0.08, rz), (rx + rng.uniform(2, 6), TY0 - 0.02, rz + rng.uniform(1.0, 2.6)), t_rust)


add_train_car(train_b, TRAIN_PARK)
gb0 = TRAIN_PARK + 238.0
train_b.box((gb0, 104.0, -15.0), (gb0 + 8.0, 148.0, 42.0), t_black)               # gangway
add_train_car(train_b, gb0 + 8.0)

# nose (faces -X)
nx = TRAIN_PARK
train_b.box((nx - 0.35, 106.5, 16.0), (nx + 0.4, 145.5, 37.4), t_black)            # windshield frame
train_b.box((nx - 0.62, 108.8, 18.0), (nx + 0.2, 143.2, 35.2), t_glass)            # windshield
train_b.box((nx - 0.72, 124.8, 18.0), (nx - 0.4, 127.2, 35.2), t_white2)           # centre pillar
train_b.box((nx - 0.62, 113.0, 36.0), (nx + 0.3, 139.0, 42.6), t_black)            # destination box
train_b.box((nx - 1.2, 101.0, -11.6), (nx + 0.4, 151.0, -8.0), t_bumper)           # anti-climber
train_b.box((nx - 3.4, 121.5, -16.5), (nx + 0.4, 130.5, -11.6), t_coupler)         # coupler
for (ya, yb) in ((103.6, 114.0), (138.0, 148.4)):
    train_b.box((nx - 0.5, ya, -9.4), (nx + 0.4, yb, 1.2), t_black)                # headlight bezels
head_m = st_emit("#FFF2CC", 16.0, name="ST_EM_HEADLIGHT")
for (ya, yb) in ((105.0, 112.6), (139.4, 147.0)):
    train_b.box((nx - 1.0, ya, -7.8), (nx + 0.3, yb, -0.2), head_m)                # headlights
for yc in (104.5, 147.5):
    train_b.box((nx - 0.55, yc - 1.2, 4.0), (nx + 0.2, yc + 1.2, 6.2), st_emit("#FF4030", 4.0))  # marker lights
train_b.build(COL_TRAIN)

# under-floor equipment boxes
eq = MeshBuilder("ST_Train_Under")
for _x0 in (TRAIN_PARK, gb0 + 8.0):
    for ex in (_x0 + 70.0, _x0 + 140.0):
        eq.box((ex, 108.0, -19.0), (ex + 28.0, 144.0, TZ0 + 0.2), st_flat("#333D3B", 0.82, 0.12))
eq.build(COL_TRAIN)

# side windows — every one has the white paper 「快跑」
win_mat = st_tex("train_window", "train_window_run.png", emit=1.05, rough=0.45)
_wi = 0
for _x0 in (TRAIN_PARK, gb0 + 8.0):
    for cxd in (80.0, 104.0, 128.0, 192.0, 216.0):
        cx = _x0 + cxd
        textured_plane("ST_TrainWinN_%02d" % _wi, "-Y", (cx, TY0 - 0.16, 24.5), 20.0, 15.0, win_mat, COL_TRAIN)
        textured_plane("ST_TrainWinF_%02d" % _wi, "+Y", (cx, TY1 + 0.16, 24.5), 20.0, 15.0, win_mat, COL_TRAIN)
        _wi += 1
# destination LED (faces -X)
textured_plane("ST_Train_Dest", "-X", (nx - 0.68, 126.0, 39.3), 22.0, 5.2,
               st_tex("train_dest", "train_dest.png", emit=2.0, rough=0.4), COL_TRAIN)

# headlight lamps — translated together with the train
for _nm, _ly in (("ST_TrainLamp_L", 108.8), ("ST_TrainLamp_R", 143.2)):
    _ld = bpy.data.lights.new(_nm, type="POINT")
    _ld.energy = 260.0
    _ld.color = (1.0, 0.92, 0.78)
    _ld.shadow_soft_size = 0.25
    _lo = bpy.data.objects.new(_nm, _ld)
    COL_TRAIN.objects.link(_lo)
    _lo.location = Vector((nx - 4.0, _ly, -3.0)) * U

# ============================================================================
# 7. LIGHTS / WORLD / CAMERA / RENDER SETTINGS
# ============================================================================
world = bpy.data.worlds.new("ST_World")
scene.world = world
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (*K.hex2lin("#0B1114"), 1.0)
bg.inputs["Strength"].default_value = 0.32


def add_area(name, loc, target, energy, size, size_y, color):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape = "RECTANGLE"
    ld.size = size
    ld.size_y = size_y
    ld.energy = energy
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    COL_LIGHT.objects.link(ob)
    ob.location = Vector(loc) * U
    d = Vector(target) * U - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


def add_point(name, loc_px, energy, color, radius=0.25):
    ld = bpy.data.lights.new(name, type="POINT")
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    COL_LIGHT.objects.link(ob)
    ob.location = Vector(loc_px) * U
    return ob


# 10 cool ceiling area lights along the platform (one per 72 px bay)
for i in range(10):
    lx = -324.0 + i * 72.0
    add_area(f"ST_Ceil_{i}", (lx, 52.0, 74.0), (lx, 52.0, 0.0), 210.0, 4.0, 2.4, (0.82, 0.95, 0.89))

# long dim cool fill over the track so rails catch a highlight
add_area("ST_TrackFill", (0.0, 126.0, 70.0), (0.0, 126.0, -20.0), 150.0, 30.0, 2.2, (0.78, 0.92, 0.90))

# warm door spill — the only warm light in the station
add_point("ST_DoorLight", (0.0, 18.0, 22.0), 120.0, (1.0, 0.65, 0.35), 0.3)
add_area("ST_DoorSpill", (0.0, 3.2, 20.0), (0.0, 42.0, 6.0), 60.0, 0.9, 2.0, (1.0, 0.72, 0.42))

# vending machine glow + console screen glow
add_point("ST_VendingGlow", (156.0, 21.0, 18.0), 25.0, (0.72, 0.90, 1.0), 0.12)
add_point("ST_ConsoleGlow", (-52.0, 14.0, 20.0), 8.0, (0.55, 1.0, 0.78), 0.1)

# deep tunnel red glow (far +X tunnel)
add_point("ST_TunnelRed", (396.0, 126.0, 8.0), 90.0, (1.0, 0.16, 0.10), 0.3)

# camera
cam_d = bpy.data.cameras.new("Cam_Station")
cam_d.lens = 20.0
cam_d.sensor_width = 36.0
cam_d.clip_start = 0.03
cam_d.clip_end = 400.0
cam = bpy.data.objects.new("Cam_Station", cam_d)
COL_CAM.objects.link(cam)
scene.camera = cam


def look_at(ob, loc_px, target_px):
    ob.location = Vector(loc_px) * U
    d = Vector(target_px) * U - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


look_at(cam, (-205.0, 90.0, 44.0), (95.0, 84.0, 6.0))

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
    print("[station] eevee shadow opts skipped:", e)

# store handy defaults for the render script
scene["siyi_home"] = list(SIYI_HOME)
scene["siyi_door"] = [-13.0, 20.0, 0.0, 39.0]      # left of the classroom door, turned toward it
scene["siyi_track"] = [42.0, TRACK_Y, Z_BED, 0.0]   # in the track bed, facing the platform (-Y)
scene["siyi_axle"] = [259.0, 80.0, 0.0, 117.0]      # at the axle counter cabinet, turned toward it
scene["siyi_ticket"] = [10.0, 46.0, 0.0, 0.0]       # facing the camera, holding the ticket (ticket shot)
scene["line_y"] = LINE_Y
scene["train_park_x"] = TRAIN_PARK

try:
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
except Exception as e:
    print("[station] orphan purge skipped:", e)

for ob in bpy.data.objects:
    ob.select_set(False)
    ob.hide_viewport = False
    ob.hide_render = False
# the hand-held ticket is hidden in the default scene (render script shows it in the ticket shot)
_th = bpy.data.objects.get("ST_Sign_TicketHand")
if _th is not None:
    _th.hide_render = True
    _th.hide_viewport = True
bpy.context.view_layer.update()

bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print("[station] saved", BLEND)
print("[station] objects:", len(bpy.data.objects), "meshes:", len(bpy.data.meshes), "materials:", len(bpy.data.materials))