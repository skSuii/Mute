"""Dress the 路人 base into named, individual classmate models -> 角色/<名字>/<名字>.blend  (v5)

Every file starts from 角色/路人/路人.blend (collection NPC_Base: RIG_NPC with the 20-bone core
skeleton + 10 skinned NPC parts with 3x2 UV boxes, 4 NPC_* actions, Studio).  For each person:
  * collection -> <名字>, rig -> RIG_<名字>, parts -> <名字>_Head / <名字>_Torso / ... (same
    10-part layout, same vertex groups / bones, same NPC_Idle/Walk/Run/Wave actions)
  * the 10 base parts are reshaped per gender (girls: tapered waist, slimmer arms & legs,
    slimmer shoulders; boys: broader shoulders / chest) and repainted per box: skin / outfit
    top / sleeve + hand skin / trousers (or bare thighs + knee socks for skirt girls) /
    shoe upper / sole
  * rich skinned detail meshes <名字>_Style_* are added on the SAME rig & bones:
      - hair v2 (volumetric): buzz with crop fringe, layered short hair with 6 fringe styles,
        chin-length bob, high ponytail with crown lift + long tail + ribbon bow, side twin
        tails with big bows, space buns with scrunchies, teacher low bun + hairpin + swept bangs
      - faces v2: girls get round eyes with lashes / outer flicks / double highlights, arched
        brows, rosy blush, smiling lips; boys get calm or sharp eyes, straight thicker brows,
        muted mouth, no blush  ->  gender is readable at a glance even in T-pose
      - uniforms v2: 3-piece polo collar + V notch + placket; girls' polo/cardigan add ribbon
        bows at the collar; hoodies get hood + rolled rim + drawstrings with aglets + kangaroo
        pocket + chest patch; cardigans get white blouse front + buttons + pockets + necktie
        (boys, striped) / ribbon (girls) / pearl brooch (teacher); gold school badge; sleeve
        hems, ribbed cuffs, shoulder seams, thumbs + finger grooves
      - girls' pleated skirt (rigid on hips, flared 3 tiers + pleat creases + accent stripe +
        white hem trim) with knee socks (coloured top band) and Mary-Jane / loafer shoes;
        trouser girls get track-pants stripes or pressed creases
      - sneakers v2: white midsole, outsole line, rubber toe cap, padded collar, tongue,
        laces, heel tab, accent side stripe
Outputs: 角色/<名字>/<名字>.blend + 角色/<名字>/renders/<名字>.png (studio front portrait)

Run:  blender --background --factory-startup --python scripts/build_classmates.py
      optional after `--`:  --no-render    --only 罗杰,林伊伊
"""
import os
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import classroom_kit as K  # noqa: E402
import classmates_roster as R  # noqa: E402
from classroom_kit import FACE_KEYS, _mx, U  # noqa: E402

ROOT = os.path.dirname(HERE)
ROLES_DIR = os.path.join(ROOT, "角色")
BASE_BLEND = os.path.join(ROLES_DIR, "路人", "路人.blend")


def char_dirs(name):
    cd = os.path.join(ROLES_DIR, name)
    return cd, os.path.join(cd, "renders")

BASE_PARTS = ["Head", "Torso", "UpperArm_L", "UpperArm_R", "Forearm_L", "Forearm_R",
              "Thigh_L", "Thigh_R", "LowerLeg_L", "LowerLeg_R"]

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DO_RENDER = "--no-render" not in argv
ONLY = None
if "--only" in argv:
    ONLY = set(argv[argv.index("--only") + 1].split(","))

_MATS = {}


def CM(hexcol, rough=0.82, spec=0.16, metallic=0.0):
    """Flat material for the classmate files (CM_<HEX>, cached per file)."""
    key = (hexcol.upper(), round(rough, 2), round(spec, 2), round(metallic, 2))
    if key in _MATS:
        return _MATS[key]
    col = K.hex2lin(hexcol)
    mat = bpy.data.materials.new("CM_" + hexcol.lstrip("#").upper())
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*col, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = spec
    bsdf.inputs["Metallic"].default_value = metallic
    mat.diffuse_color = (*col, 1.0)
    mat.roughness = rough
    mat.metallic = metallic
    _MATS[key] = mat
    return mat


def repaint(obj, box_mats):
    """Recolour an NPC base part box by box (each box = 8 verts / 6 polys in FACE_KEYS order)."""
    me = obj.data
    me.materials.clear()
    idx = {}
    order = []
    for entry in box_mats:
        ms = list(entry.values()) if isinstance(entry, dict) else [entry]
        for m in ms:
            if m.name not in idx:
                idx[m.name] = len(order)
                order.append(m)
    for m in order:
        me.materials.append(m)
    assert len(me.polygons) == 6 * len(box_mats), (obj.name, len(me.polygons), len(box_mats))
    for pi, poly in enumerate(me.polygons):
        entry = box_mats[pi // 6]
        fk = FACE_KEYS[pi % 6]
        m = entry.get(fk, entry.get("*")) if isinstance(entry, dict) else entry
        poly.material_index = idx[m.name]
        poly.use_smooth = False


# ============================================================================
# Body shapes (px).  Base 路人: torso 8 x 4 x 12, arms 4 px thick, legs 4 wide.
# ============================================================================
FIT_F = dict(torso_wb=3.45, torso_wt=3.95, torso_db=1.90, torso_dt=2.06,
             arm_x0=3.88, arm_hy=1.80, hand_x1=16.30, hand_hy=1.44,
             leg_x0=0.34, leg_x1=3.74, leg_hy=1.82, shoe_sx=0.95)
FIT_M = dict(torso_wb=3.95, torso_wt=4.35, torso_db=2.02, torso_dt=2.18,
             arm_x0=4.00, arm_hy=2.08, hand_x1=16.40, hand_hy=1.66,
             leg_x0=0.08, leg_x1=4.04, leg_hy=2.04, shoe_sx=1.03)


def reshape_parts(parts, fit):
    """Reshape the 10 base boxes in place (vertex positions only; topology & weights stay).

    girls: tapered waist / narrower shoulders, slimmer arms, slimmer hands, slimmer legs,
           slightly narrower shoes;  boys: broader shoulders & chest, a touch beefier arms/legs.
    """
    def vpx(ob):
        return [(v, v.co.x / U, v.co.y / U, v.co.z / U) for v in ob.data.vertices]

    # torso: z=12 (waist) & z~24 (shoulders) are the only two vertex rings
    for v, x, y, z in vpx(parts["Torso"]):
        if z < 18.0:
            v.co.x = x / 4.0 * fit["torso_wb"] * U
            v.co.y = y / 2.0 * fit["torso_db"] * U
        else:
            v.co.x = x / 4.0 * fit["torso_wt"] * U
            v.co.y = y / 2.0 * fit["torso_dt"] * U
    for sfx, s in (("L", 1), ("R", -1)):
        ah = fit["arm_hy"]
        for v, x, y, z in vpx(parts[f"UpperArm_{sfx}"]):
            ax = abs(x)
            nx = fit["arm_x0"] + (ax - 4.0) * (10.2 - fit["arm_x0"]) / 6.2
            v.co.x = s * nx * U
            v.co.y = y / 2.0 * ah * U
            v.co.z = (22.0 + (z - 22.0) * ah / 2.0) * U
        me = parts[f"Forearm_{sfx}"].data
        hh = fit["hand_hy"]
        for i, v in enumerate(me.vertices):
            x = v.co.x / U
            y = v.co.y / U
            z = v.co.z / U
            if i < 8:      # sleeve part
                v.co.y = y / 2.0 * ah * U
                v.co.z = (22.0 + (z - 22.0) * ah / 2.0) * U
            else:          # hand part
                nx = 15.0 + (abs(x) - 15.0) * (fit["hand_x1"] - 15.0) / 1.4
                v.co.x = s * nx * U
                v.co.y = y / 1.6 * hh * U
                v.co.z = (22.0 + (z - 22.0) * hh / 1.6) * U
        lh = fit["leg_hy"]
        for v, x, y, z in vpx(parts[f"Thigh_{sfx}"]):
            nx = fit["leg_x0"] + (abs(x) - 0.08) / (4.0 - 0.08) * (fit["leg_x1"] - fit["leg_x0"])
            v.co.x = s * nx * U
            v.co.y = y / 2.0 * lh * U
        me = parts[f"LowerLeg_{sfx}"].data
        for i, v in enumerate(me.vertices):
            x = v.co.x / U
            y = v.co.y / U
            if i < 8:      # shin box
                nx = fit["leg_x0"] + (abs(x) - 0.08) / (4.0 - 0.08) * (fit["leg_x1"] - fit["leg_x0"])
                v.co.x = s * nx * U
                v.co.y = y / 2.0 * lh * U
            else:          # shoe boxes: scale x around the shoe centre 2.04
                nx = 2.04 + (abs(x) - 2.04) * fit["shoe_sx"]
                v.co.x = s * nx * U


# ============================================================================
# HAIR v2 (all boxes on the "head" bone)
# ============================================================================
def add_hair_v2(A, cfg, sex, is_teacher=False):
    H = "head"
    style = "teacher" if is_teacher else cfg["style"]
    hair_hex = cfg["hair"]
    hair = CM(hair_hex, 0.78, 0.2)
    hi = CM(K.lighten(hair_hex, 0.14), 0.75, 0.22)
    hair_d = CM(K.darken(hair_hex, 0.18), 0.8, 0.16)
    accent_hex = cfg.get("accent", "#F7C8DA")
    accent = CM(accent_hex, 0.8, 0.15)
    accent_d = CM(K.darken(accent_hex, 0.16), 0.8, 0.15)
    accent_l = CM(K.lighten(accent_hex, 0.3), 0.8, 0.15)

    def hb(x0, x1, y0, y1, z0, z1, mat, rot=None):
        A.add("Head", (x0, y0, z0), (x1, y1, z1), mat, H, rot=rot)

    def hbm(s, a, b, y0, y1, z0, z1, mat, rot=None):
        x0, x1 = _mx(s, a, b)
        hb(x0, x1, y0, y1, z0, z1, mat, rot=rot)

    fy0, fy1 = -4.62, -4.12      # fringe plane (just in front of the face)

    # ------------------------------------------------------------------ boys
    if style == "buzz":
        hb(-4.20, 4.20, -4.18, 4.32, 32.0, 32.74, hair)                     # close crop top
        hb(-1.45, 1.45, -4.27, -4.14, 32.22, 32.54, hi)                      # sheen
        hb(-4.20, 4.20, -4.34, -4.05, 31.20, 32.10, hair)                    # hairline band
        for (a, b, z0) in [(-3.95, -3.05, 30.82), (-2.0, -1.15, 30.95), (0.15, 1.0, 30.9),
                           (2.2, 3.1, 30.8), (3.3, 3.9, 30.95)]:
            hb(a, b, -4.38, -4.22, z0, 31.45, hair)                          # tiny jagged crop fringe
        for s in (1, -1):
            hbm(s, 3.92, 4.26, -2.5, 1.9, 29.75, 32.15, hair)                # sideburn / close-cropped side
            hbm(s, 4.02, 4.30, -1.7, 3.9, 27.9, 30.0, hair_d)                # faded lower band
            hbm(s, 2.8, 4.24, 3.35, 4.40, 28.6, 32.15, hair_d)               # back sides
        hb(-2.8, 2.8, 3.35, 4.42, 28.2, 31.2, hair_d)                        # nape
        if cfg.get("tuft"):
            hb(-0.55, 0.75, -2.6, -1.0, 32.65, 33.55, hair, rot=("Y", 16))   # cowlick
            hb(0.35, 1.0, -2.1, -0.95, 33.3, 33.86, hi, rot=("Y", 28))

    elif style == "short":
        hb(-4.38, 4.38, -4.36, 4.46, 32.0, 33.14, hair)                      # fluffy top
        hb(-3.55, 3.55, -3.75, 4.05, 33.14, 33.44, hair)                     # crown layer
        hb(-1.5, 1.5, -4.47, -4.32, 32.42, 32.86, hi)
        hb(-0.7, 0.7, -3.92, -3.55, 33.44, 33.54, hi)
        hb(-4.38, 4.38, 3.30, 4.52, 27.6, 32.2, hair)                        # back
        hb(-2.7, 2.7, 3.45, 4.58, 26.7, 28.0, hair_d)                        # nape
        for s in (1, -1):
            hbm(s, 2.9, 4.36, 3.50, 4.56, 27.05, 28.3, hair_d)
            hbm(s, 3.98, 4.46, -2.3, 4.45, 27.0, 32.25, hair)                # side
            hbm(s, 4.02, 4.46, -4.05, -2.2, 28.55, 31.0, hair)               # sideburn
            hbm(s, 3.74, 4.46, -4.44, -3.45, 31.15, 32.32, hair)             # temple corner filler
        bangs = cfg.get("fringe", "side")
        if bangs == "side":
            for (a, b, z0, deg) in [(-4.3, -2.6, 29.4, 8), (-2.9, -1.0, 29.9, 6), (-1.25, 0.8, 30.0, -4),
                                    (0.45, 2.3, 29.8, -8), (1.95, 3.95, 29.45, -15)]:
                hb(a, b, fy0, fy1, z0, 32.58, hair, rot=("Y", deg))
        elif bangs == "straight":
            for (a, b, z0, z1) in [(-4.08, -2.85, 29.62, 32.56), (-2.8, -1.6, 29.95, 32.56),
                                   (-1.55, -0.3, 29.52, 32.56), (-0.25, 1.05, 29.92, 32.56),
                                   (1.1, 2.35, 29.58, 32.56), (2.4, 3.98, 29.7, 32.56)]:
                hb(a, b, fy0, fy1, z0, z1, hair)
        elif bangs == "messy":
            for (a, b, z0, deg) in [(-4.16, -2.95, 29.35, 12), (-2.85, -1.5, 30.1, -8), (-1.75, -0.1, 29.5, 14),
                                    (-0.45, 1.1, 30.15, -10), (0.8, 2.4, 29.45, 16), (2.15, 3.98, 29.85, -6)]:
                hb(a, b, fy0, fy1, z0, 32.6, hair, rot=("Y", deg))
            hb(-1.3, -0.25, -2.4, -0.9, 33.1, 34.0, hair, rot=("Y", -18))    # top tufts
            hb(0.95, 1.9, -2.1, -0.8, 33.1, 33.82, hair, rot=("Y", 22))
            if cfg.get("tuft"):
                hb(0.1, 0.95, -3.3, -2.0, 33.2, 34.05, hair, rot=("Y", 6))
        elif bangs == "soft":
            for (a, b, z0) in [(-4.1, -2.82, 29.32), (-2.95, -1.78, 29.58), (-1.92, -0.72, 29.22),
                               (-0.88, 0.32, 29.52), (0.18, 1.42, 29.26), (1.3, 2.55, 29.52), (2.42, 4.06, 29.36)]:
                hb(a, b, fy0, fy1, z0, 32.56, hair)
            hb(-4.02, -3.55, fy0, fy1, 28.3, 31.4, hair)                     # longer side strand
        elif bangs == "curtain":
            hb(-0.16, 0.16, -4.50, -4.22, 31.1, 32.5, hair_d)                # centre part line
            for (a, b, z0, deg) in [(-4.15, -2.92, 29.5, 16), (-3.05, -1.0, 29.9, 11), (-1.25, -0.18, 30.5, 5),
                                    (0.18, 1.25, 30.5, -5), (1.0, 3.05, 29.9, -11), (2.92, 4.15, 29.5, -16)]:
                hb(a, b, fy0, fy1, z0, 32.6, hair, rot=("Y", deg))

    # ------------------------------------------------------------------ girls & teacher
    else:
        # rounded two-step crown
        hb(-4.42, 4.42, -4.36, 4.52, 32.0, 33.08, hair)
        hb(-3.55, 3.55, -4.02, 4.12, 33.08, 33.48, hair)
        hb(-1.9, 1.9, -4.46, -4.34, 32.46, 32.88, hi)
        hb(-0.95, 0.95, -4.10, -3.94, 33.16, 33.34, hi)

        if style == "bob":
            hb(-4.55, 4.55, 3.10, 4.88, 21.9, 32.2, hair)                     # back curtain
            hb(-3.85, 3.85, 3.25, 5.00, 21.2, 22.55, hair)                    # rounded back bottom
            hb(-2.15, 2.15, 3.30, 4.95, 20.6, 21.9, hair)                     # centre back tip
            for s in (1, -1):
                hbm(s, 4.02, 4.92, -2.6, 4.8, 22.6, 32.2, hair)              # side bob
                hbm(s, 4.50, 5.12, -1.5, 4.3, 23.0, 30.6, hair)              # outer bulge
                hbm(s, 4.02, 4.95, -2.72, 4.86, 22.0, 23.3, hair)            # inward-curled lower edge
                hbm(s, 4.10, 4.62, -4.48, -2.45, 24.3, 31.3, hair)           # front side framing
                hbm(s, 3.55, 4.42, -4.60, -3.55, 24.1, 31.4, hair)           # face-framing lock
                hbm(s, 3.42, 3.78, -4.55, -3.9, 25.2, 30.2, hair_d)          # inner wisp
            for (xa, xb, zb, m) in [(-4.6, -3.6, 21.55, hair_d), (3.6, 4.6, 21.55, hair_d),
                                    (-1.4, -0.35, 20.15, hair), (0.35, 1.4, 20.15, hair)]:
                hb(xa, xb, 3.35, 4.9, zb, zb + 1.35, m)

        elif style == "ponytail":
            hb(-4.42, 4.42, 3.15, 4.60, 25.5, 32.2, hair)
            hb(-2.55, 2.55, 3.30, 4.64, 24.5, 26.2, hair_d)
            for s in (1, -1):
                hbm(s, 4.02, 4.55, -2.4, 4.5, 26.1, 32.2, hair)
                hbm(s, 4.04, 4.50, -4.30, -2.3, 26.5, 31.2, hair)
                hbm(s, 3.55, 4.42, -4.60, -3.55, 25.4, 31.4, hair)
                hbm(s, 3.42, 3.78, -4.55, -3.9, 26.4, 30.3, hair_d)
            # high ponytail: crown lift + long curved tail
            hb(-1.95, 1.95, 0.55, 4.30, 32.85, 35.30, hair)
            hb(-1.45, 1.45, 0.95, 4.15, 35.30, 35.92, hair)
            hb(-0.9, 0.9, 1.1, 3.8, 35.92, 36.10, hi)
            hb(-1.8, 1.8, 3.9, 6.1, 31.4, 35.3, hair)
            hb(-1.55, 1.55, 4.5, 6.62, 27.9, 32.0, hair)
            hb(-1.3, 1.3, 4.7, 6.55, 24.5, 28.4, hair)
            hb(-0.95, 0.95, 4.75, 5.95, 21.9, 24.9, hair)
            hb(-0.45, 0.45, 5.0, 5.9, 20.85, 22.2, hi)
            # big ribbon bow at the crown
            hb(-0.80, 0.80, 2.20, 4.40, 33.0, 34.75, accent_d)
            for s in (1, -1):
                hbm(s, 0.72, 3.98, 2.55, 4.85, 33.15, 35.05, accent)
                hbm(s, 1.10, 2.55, 2.37, 2.57, 33.50, 34.58, accent_l)
                hbm(s, 0.30, 1.05, 4.62, 5.05, 30.6, 33.2, accent)          # ribbon tails (behind lift)

        elif style == "twin_tails":
            hb(-4.42, 4.42, 3.15, 4.60, 25.4, 32.2, hair)
            hb(-2.5, 2.5, 3.30, 4.64, 24.4, 26.1, hair_d)
            for s in (1, -1):
                hbm(s, 4.02, 4.55, -2.4, 4.5, 26.0, 32.2, hair)
                hbm(s, 4.04, 4.50, -4.30, -2.3, 26.4, 31.2, hair)
                hbm(s, 3.55, 4.42, -4.60, -3.55, 25.2, 31.4, hair)
                hbm(s, 3.42, 3.78, -4.55, -3.9, 26.2, 30.2, hair_d)
                # side twin tail: anchor puff + 4 descending segments
                hbm(s, 4.35, 5.95, 0.8, 4.1, 29.4, 33.35, hair)
                hbm(s, 4.90, 6.72, 0.9, 4.45, 27.4, 32.3, hair)
                hbm(s, 5.05, 6.95, 1.5, 4.75, 24.25, 28.25, hair)
                hbm(s, 5.00, 6.65, 2.25, 4.95, 21.6, 25.05, hair)
                hbm(s, 4.82, 6.08, 2.45, 4.75, 19.75, 22.25, hair)
                                # big ribbon bow on each tail base
                hbm(s, 5.25, 7.10, 0.55, 2.90, 32.85, 34.55, accent)
                hbm(s, 5.60, 6.70, 0.38, 0.58, 33.15, 34.25, accent_l)
                hbm(s, 4.38, 5.30, 0.60, 2.75, 32.65, 34.35, accent_d)       # knot
                hbm(s, 4.62, 5.28, 0.45, 1.15, 30.35, 32.9, accent)          # ribbon tail 1
                hbm(s, 5.42, 5.98, 0.50, 1.20, 30.65, 33.0, accent)          # ribbon tail 2

        elif style == "buns":
            hb(-4.42, 4.42, 3.10, 4.62, 25.6, 32.2, hair)
            hb(-2.45, 2.45, 3.30, 4.66, 24.75, 26.25, hair_d)
            for s in (1, -1):
                hbm(s, 4.02, 4.55, -2.4, 4.5, 26.2, 32.2, hair)
                hbm(s, 4.04, 4.50, -4.30, -2.3, 26.5, 31.2, hair)
                hbm(s, 3.55, 4.42, -4.60, -3.55, 25.6, 31.4, hair)
                # big space buns
                hbm(s, 2.05, 4.95, -1.85, 1.65, 32.55, 35.35, hair)
                hbm(s, 2.60, 4.55, -1.25, 1.05, 35.35, 35.95, hair)
                hbm(s, 2.30, 4.72, -1.98, -1.84, 33.15, 34.65, hi)
                hbm(s, 2.15, 5.05, -2.02, 1.82, 32.28, 32.92, accent)        # scrunchie band
                hbm(s, 3.20, 4.30, -2.24, -2.0, 32.15, 32.95, accent_d)      # front bow knot
                hbm(s, 3.55, 3.95, -2.30, -2.2, 32.35, 32.8, accent_l)

        else:  # teacher
            hb(-4.45, 4.45, 3.15, 4.64, 24.8, 32.2, hair)
            hb(-3.2, 3.2, 3.30, 4.70, 23.9, 25.2, hair)
            hb(-2.3, 2.3, 3.40, 4.76, 23.3, 24.1, hair)
            for s in (1, -1):
                hbm(s, 4.02, 4.55, -2.4, 4.55, 25.1, 32.2, hair)
                hbm(s, 4.40, 4.86, -2.2, 4.3, 24.7, 30.6, hair)
                hbm(s, 4.02, 4.62, -2.3, 4.6, 24.2, 25.4, hair)
                hbm(s, 3.55, 4.42, -4.60, -3.55, 26.2, 31.4, hair)
                hbm(s, 3.40, 3.76, -4.55, -3.95, 27.2, 30.3, hair_d)
            for (a, b, z0, deg) in [(-4.12, -2.5, 29.3, 12), (-2.7, -0.95, 29.55, 8), (-1.2, 0.55, 29.25, 4),
                                    (0.35, 1.8, 29.55, -4), (1.6, 3.05, 29.85, -8), (2.85, 4.15, 29.4, -12)]:
                hb(a, b, fy0, fy1, z0, 32.56, hair, rot=("Y", deg))
            # low bun + hairpin + pearl pin-head
            hb(-2.35, 2.35, 3.70, 6.02, 29.6, 33.4, hair)
            hb(-1.9, 1.9, 4.1, 5.7, 33.4, 33.96, hair)
            hb(-0.18, 0.18, 6.02, 6.08, 30.0, 33.2, hair_d)
            hb(-1.0, 1.0, 6.0, 6.06, 32.3, 32.8, hi)
            gold = CM("#E8C36A", 0.5, 0.4, 0.3)
            pearl = CM("#FFF3E0", 0.5, 0.3)
            hb(-3.55, 3.55, 4.55, 5.18, 31.55, 32.05, gold, rot=("Y", 20))
            hb(2.9, 3.65, 4.5, 5.2, 31.9, 32.65, gold)
            hb(3.12, 3.42, 4.42, 4.5, 32.16, 32.44, pearl)

        # ---------------- shared girl bangs ----------------
        if not is_teacher:
            # thin under-layer so gaps between fringe strands read as hair, not scalp
            hb(-3.96, 3.96, -4.35, -4.16, 30.42, 32.50, hair)
            bangs = cfg.get("fringe", "see_through")
            if bangs == "side":
                for (a, b, z0, deg) in [(-4.05, -2.5, 29.35, 8), (-2.75, -0.9, 29.6, 6), (-1.1, 0.95, 29.82, -3),
                                        (0.8, 2.4, 29.62, -8), (2.25, 4.15, 29.45, -12)]:
                    hb(a, b, fy0, fy1, z0, 32.56, hair, rot=("Y", deg))
            elif bangs == "air":
                for (a, b, z0, deg) in [(-3.95, -2.6, 29.6, 4), (-2.7, -1.15, 29.5, 2), (-1.25, -0.25, 29.72, 6),
                                        (0.25, 1.25, 29.72, -6), (1.15, 2.7, 29.5, -2), (2.6, 3.95, 29.6, -4)]:
                    hb(a, b, fy0, fy1, z0, 32.56, hair, rot=("Y", deg))
            elif bangs == "straight":
                for (a, b, z0) in [(-4.05, -2.75, 29.66), (-2.75, -1.4, 29.5), (-1.4, 0.0, 29.62),
                                   (0.0, 1.4, 29.5), (1.4, 2.75, 29.62), (2.75, 4.05, 29.66)]:
                    hb(a, b, fy0, fy1, z0, 32.56, hair)
            else:  # see_through
                for (a, b, z0) in [(-3.85, -2.92, 29.56), (-2.82, -1.72, 29.42), (-1.58, -0.72, 29.68),
                                   (-0.58, 0.32, 29.46), (0.46, 1.58, 29.64), (1.72, 2.62, 29.46),
                                   (2.78, 3.85, 29.6)]:
                    hb(a, b, fy0, fy1, z0, 32.56, hair)

            # hair accessories
            clip = cfg.get("clip")
            if clip == "star":
                s = 1
                hbm(s, 4.18, 5.25, -4.56, -4.28, 29.95, 30.95, accent)
                hbm(s, 4.48, 4.92, -4.60, -4.28, 30.78, 31.35, accent)
                hbm(s, 4.48, 4.92, -4.60, -4.28, 29.55, 30.15, accent)
                hbm(s, 5.12, 5.62, -4.58, -4.28, 30.26, 30.64, accent)
                hbm(s, 4.72, 4.9, -4.64, -4.28, 30.35, 30.58, accent_l)
            elif clip == "bar":
                for z0, z1 in ((30.62, 30.86), (30.2, 30.44)):
                    hbm(1, 4.2, 5.05, -4.52, -4.12, z0, z1, accent)
                    hbm(1, 4.28, 4.52, -4.56, -4.12, z0, z1, accent_l)
            elif clip == "headband":
                hb(-4.52, 4.52, -4.42, -3.95, 31.38, 31.84, accent)
                hb(-4.6, -4.24, -3.95, 4.4, 30.6, 31.84, accent)
                hb(4.24, 4.6, -3.95, 4.4, 30.6, 31.84, accent)
                hb(-4.58, 4.58, 3.9, 4.58, 30.6, 31.62, accent)
                hb(3.55, 4.05, -4.5, -4.38, 31.2, 31.95, accent_l)          # little bow highlight


# ============================================================================
# FACE v2  (all boxes on the "head" bone, drawn on the y = -4 face plane)
# ============================================================================
def add_face_v2(A, cfg, sex, is_teacher=False):
    H = "head"
    skin = cfg.get("skin", "#FFE2D0" if is_teacher else "#FFE0CE")
    skin_s = CM(K.darken(skin, 0.13), 0.84, 0.16)
    eye_hex = cfg.get("eye", "#2C2533" if sex == "m" else "#3A2B2E")
    eye_m = CM(eye_hex, 0.5, 0.35)
    lash_m = CM("#2A2026", 0.55, 0.3)
    brow_m = CM(K.darken(cfg["hair"], 0.06), 0.72, 0.2)
    white = CM("#FFFFFF", 0.5, 0.3)
    style = cfg.get("eye_style", "round" if sex == "f" else "calm")

    def fb(x0, x1, y0, y1, z0, z1, mat):
        A.add("Head", (x0, y0, z0), (x1, y1, z1), mat, H)

    def fbm(s, a, b, y0, y1, z0, z1, mat):
        x0, x1 = _mx(s, a, b)
        fb(x0, x1, y0, y1, z0, z1, mat)

    for s in (1, -1):
        cx = 2.22 * s
        if style == "round":                      # girls
            fb(cx - 0.67, cx + 0.67, -4.18, -4.02, 27.12, 28.42, eye_m)
            fb(cx - 0.88, cx + 0.88, -4.24, -4.04, 28.42, 28.82, lash_m)     # upper lash line
            fbm(s, 2.70, 3.16, -4.22, -4.06, 28.60, 28.90, lash_m)           # outer flick
            fbm(s, 2.52, 2.98, -4.16, -4.05, 27.02, 27.18, lash_m)           # lower lash hint
            fbm(s, 1.78, 2.24, -4.26, -4.12, 27.84, 28.34, white)            # big highlight
            fbm(s, 2.30, 2.56, -4.26, -4.12, 27.38, 27.66, white)            # small highlight
        elif style == "sharp":                    # cool, narrow boy eyes
            fb(cx - 0.56, cx + 0.56, -4.17, -4.02, 27.42, 28.30, eye_m)
            fb(cx - 0.84, cx + 0.84, -4.22, -4.04, 28.36, 28.68, lash_m)
            fbm(s, 1.78, 2.08, -4.22, -4.10, 27.92, 28.22, white)
        else:                                      # calm boy eyes
            fb(cx - 0.58, cx + 0.58, -4.17, -4.02, 27.32, 28.36, eye_m)
            fb(cx - 0.79, cx + 0.79, -4.22, -4.04, 28.38, 28.76, lash_m)
            fbm(s, 1.75, 2.12, -4.22, -4.10, 27.94, 28.30, white)

        # eyebrows
        if sex == "f":
            fbm(s, 1.38, 2.72, -4.24, -4.10, 29.22, 29.43, brow_m)
            fbm(s, 2.70, 3.22, -4.24, -4.10, 29.14, 29.32, brow_m)
        else:
            fbm(s, 1.38, 2.78, -4.24, -4.08, 29.38, 29.80, brow_m)
            fbm(s, 2.74, 3.30, -4.24, -4.08, 29.32, 29.62, brow_m)

    # nose (tiny warm shade block)
    fb(-0.30, 0.30, -4.18, -3.98, 26.52, 26.92, skin_s)

    # blush
    blush_hex = cfg.get("blush", None if sex == "m" else "#FBC3D2")
    if blush_hex:
        blush_m = CM(blush_hex, 0.9, 0.1)
        blush_l = CM(K.lighten(blush_hex, 0.35), 0.9, 0.1)
        for s in (1, -1):
            fbm(s, 2.40, 3.62, -4.11, -3.98, 25.92, 26.72, blush_m)
            fbm(s, 2.62, 3.12, -4.13, -4.09, 26.44, 26.62, blush_l)

    # mouth
    lip_hex = cfg.get("lip", "#B86B5E" if sex == "m" else "#E07896")
    lip_m = CM(lip_hex, 0.6, 0.25)
    lip_l = CM(K.lighten(lip_hex, 0.28), 0.6, 0.25)
    if sex == "f":
        fb(-0.52, 0.52, -4.16, -4.02, 25.70, 25.98, lip_m)
        for s in (1, -1):
            fbm(s, 0.50, 0.90, -4.16, -4.02, 25.86, 26.12, lip_m)           # upturned corners
        fb(-0.34, 0.34, -4.12, -4.04, 25.48, 25.68, lip_l)                  # lower lip shine
    else:
        fb(-0.62, 0.62, -4.12, -4.00, 25.76, 25.98, lip_m)

    # glasses
    if cfg.get("glasses"):
        fr = CM("#5A4638", 0.5, 0.35)
        for s in (1, -1):
            fbm(s, 1.24, 1.46, -4.36, -4.16, 27.24, 28.70, fr)
            fbm(s, 2.98, 3.20, -4.36, -4.16, 27.24, 28.70, fr)
            fbm(s, 1.24, 3.20, -4.36, -4.16, 28.70, 28.94, fr)
            fbm(s, 1.24, 3.20, -4.36, -4.16, 27.00, 27.24, fr)
        fb(-0.32, 0.32, -4.34, -4.16, 28.02, 28.24, fr)                      # bridge


# ============================================================================
# UNIFORM v2
# ============================================================================
def add_torso_v2(A, cfg, sex, fit, is_teacher=False):
    T = "spine"
    top_hex = cfg["top"]
    outfit = "cardigan" if is_teacher else cfg.get("outfit", "polo")
    wb, wt = fit["torso_wb"], fit["torso_wt"]
    db, dt = fit["torso_db"], fit["torso_dt"]
    fy = -(dt + 0.12)          # front detail plane
    by = dt - 0.02             # back surface plane
    skin_hex = cfg.get("skin", "#FFE2D0" if is_teacher else "#FFE0CE")
    skin_m = CM(skin_hex, 0.82, 0.2)
    white = CM("#FFF7EA", 0.85, 0.12)
    gold = CM("#F2C25C", 0.5, 0.35, 0.2)
    red = CM("#E07A6A", 0.7, 0.2)
    accent_hex = cfg.get("accent", "#F7C8DA")
    accent = CM(accent_hex, 0.82, 0.14)
    accent_d = CM(K.darken(accent_hex, 0.16), 0.82, 0.14)
    accent_l = CM(K.lighten(accent_hex, 0.3), 0.82, 0.14)
    hem = CM(K.darken(top_hex, 0.14), 0.88, 0.1)
    lit = CM(K.lighten(top_hex, 0.13), 0.88, 0.1)
    shade = CM(K.darken(top_hex, 0.06), 0.88, 0.1)
    btn = CM("#C99B6D", 0.6, 0.25)

    def tb(x0, x1, y0, y1, z0, z1, mat, rot=None):
        A.add("Torso", (x0, y0, z0), (x1, y1, z1), mat, T, rot=rot)

    def tbm(s, a, b, y0, y1, z0, z1, mat, rot=None):
        x0, x1 = _mx(s, a, b)
        A.add("Torso", (x0, y0, z0), (x1, y1, z1), mat, T, rot=rot)

    # ribbed / plain hem band around the bottom of every outfit
    tb(-(wb + 0.14), wb + 0.14, -(db + 0.14), db + 0.14, 12.0, 12.95, hem)

    if outfit == "polo":
        # collar band (front / back / sides) + stepped lapels + V notch
        tb(-2.75, 2.75, fy - 0.02, fy + 0.20, 22.9, 23.82, white)
        tb(-2.6, 2.6, by - 0.10, by + 0.10, 22.9, 23.82, white)
        for s in (1, -1):
            tbm(s, 2.78, 3.72, by - 0.10, dt + 0.22, 22.9, 23.82, white)
            tbm(s, 0.46, 1.55, fy - 0.10, fy + 0.10, 22.42, 23.05, white)
            tbm(s, 1.35, 2.6, fy - 0.10, fy + 0.10, 22.78, 23.3, white)
        tb(-0.44, 0.44, fy - 0.14, fy - 0.02, 22.42, 23.92, skin_m)
        # placket + buttons
        tb(-0.36, 0.36, fy - 0.05, fy + 0.12, 12.95, 22.55, white)
        for bz in (20.7, 18.3, 15.9):
            tb(-0.24, 0.24, fy - 0.11, fy - 0.04, bz, bz + 0.5, btn)
        if sex == "f":   # big ribbon bow at the collar
            tb(-0.42, 0.42, fy - 0.24, fy - 0.06, 22.0, 23.0, accent_d)
            for s in (1, -1):
                tbm(s, 0.38, 1.95, fy - 0.22, fy - 0.04, 22.18, 23.05, accent)
                tbm(s, 0.70, 1.55, fy - 0.26, fy - 0.20, 22.42, 22.82, accent_l)
                tbm(s, 0.15, 0.9, fy - 0.14, fy - 0.02, 20.75, 22.15, accent)

    elif outfit == "hoodie":
        # hood behind the neck, rolled rim + inner shadow
        tb(-3.3, 3.3, by - 0.15, by + 1.62, 21.0, 24.3, shade)
        tb(-3.05, 3.05, by + 0.72, by + 1.72, 24.0, 24.72, lit)
        tb(-2.15, 2.15, by + 0.50, by + 1.20, 23.55, 24.25, CM(K.darken(top_hex, 0.3), 0.9, 0.08))
        # drawstrings with aglets
        for s in (1, -1):
            tbm(s, 0.62, 1.02, fy - 0.12, fy + 0.05, 18.65, 22.55, white)
            tbm(s, 0.58, 1.06, fy - 0.14, fy + 0.05, 18.35, 18.68, accent_d)
        # kangaroo pocket
        tb(-2.6, 2.6, fy - 0.06, fy + 0.08, 14.3, 17.25, lit)
        tb(-2.6, 2.6, fy - 0.08, fy + 0.06, 16.97, 17.28, shade)
        tb(-0.10, 0.10, fy - 0.09, fy + 0.06, 14.3, 17.05, shade)
        # chest patch (heart-ish 2-step print)
        patch_hex = cfg.get("patch")
        if patch_hex:
            pm = CM(patch_hex, 0.86, 0.1)
            tb(-2.45, -1.15, fy - 0.10, fy + 0.02, 19.15, 20.45, pm)
            tb(-2.05, -1.55, fy - 0.13, fy - 0.06, 19.62, 20.0, accent)
            tb(-2.3, -1.3, fy - 0.13, fy - 0.06, 19.32, 19.62, accent)

    elif outfit == "cardigan":
        # white blouse front + shirt collar wings
        tb(-1.35, 1.35, fy - 0.02, fy + 0.14, 12.95, 23.6, white)
        for s in (1, -1):
            tbm(s, 0.42, 1.75, fy - 0.10, fy + 0.10, 22.3, 23.2, white)
            tbm(s, 1.55, 2.55, fy - 0.10, fy + 0.10, 22.78, 23.25, white)
            tbm(s, 1.35, 1.55, fy - 0.07, fy + 0.10, 12.95, 23.3, shade)      # cardigan edge shadow
            tbm(s, wb - 1.72, wb - 0.38, fy - 0.05, fy + 0.12, 14.35, 16.3, lit)   # patch pockets
            tbm(s, wb - 1.72, wb - 0.38, fy - 0.08, fy + 0.10, 16.05, 16.3, shade)
        for bz in (14.55, 16.65, 18.75, 20.85):
            tb(-0.32, 0.32, fy - 0.14, fy - 0.04, bz, bz + 0.55, btn)
        tie_hex = cfg.get("tie")
        if tie_hex and not is_teacher:
            tm = CM(tie_hex, 0.82, 0.14)
            tm_l = CM(K.lighten(tie_hex, 0.34), 0.82, 0.14)
            tb(-0.52, 0.52, fy - 0.20, fy - 0.02, 22.3, 23.05, tm)            # tie knot
            tb(-0.50, 0.50, fy - 0.17, fy - 0.03, 18.55, 22.35, tm)           # tie body
            tb(-0.56, 0.56, fy - 0.20, fy - 0.05, 21.25, 21.60, tm_l)         # stripes
            tb(-0.56, 0.56, fy - 0.20, fy - 0.05, 19.55, 19.90, tm_l)
        elif sex == "f" and not is_teacher:
            tb(-0.42, 0.42, fy - 0.24, fy - 0.06, 22.15, 22.95, accent_d)     # ribbon bow
            for s in (1, -1):
                tbm(s, 0.36, 1.75, fy - 0.22, fy - 0.04, 22.25, 23.02, accent)
                tbm(s, 0.62, 1.4, fy - 0.26, fy - 0.20, 22.45, 22.8, accent_l)
                tbm(s, 0.14, 0.82, fy - 0.14, fy - 0.02, 20.8, 22.2, accent)
        elif is_teacher:
            # pearl brooch on the cardigan + tiny gold pendant
            tb(-2.2, -1.45, fy - 0.12, fy + 0.02, 20.55, 21.25, gold)
            tb(-2.02, -1.63, fy - 0.16, fy - 0.10, 20.73, 21.07, CM("#FFF3E0", 0.5, 0.3))
            tb(-0.28, 0.28, fy - 0.16, fy - 0.04, 22.25, 22.7, gold)
        # back yoke seam
        tb(-wt + 0.55, wt - 0.55, by + 0.05, by + 0.12, 21.3, 21.62, shade)

    # gold school badge on the left chest (viewer right)
    bx0 = wt - 2.55
    bx1 = bx0 + 1.0
    tb(bx0, bx1, fy - 0.10, fy + 0.04, 19.25, 20.25, gold)
    tb(bx0 + 0.22, bx1 - 0.22, fy - 0.13, fy - 0.06, 19.47, 20.03, red)
    tb(bx0 + 0.36, bx0 + 0.64, fy - 0.16, fy - 0.10, 19.68, 19.96, CM("#FFF7EA", 0.8, 0.1))


def add_sleeves_v2(A, cfg, fit, is_teacher=False):
    top_hex = cfg["top"]
    outfit = "cardigan" if is_teacher else cfg.get("outfit", "polo")
    ah = fit["arm_hy"]
    hand_h = fit["hand_hy"]
    hx1 = fit["hand_x1"]
    skin_hex = cfg.get("skin", "#FFE2D0" if is_teacher else "#FFE0CE")
    skin_m = CM(skin_hex, 0.82, 0.2)
    skin_s = CM(K.darken(skin_hex, 0.12), 0.84, 0.16)
    cuff_default = "#FFF7EA" if outfit in ("cardigan", "hoodie") else K.lighten(top_hex, 0.28)
    cuff_hex = cfg.get("cuff", cuff_default)
    cuff = CM(cuff_hex, 0.88, 0.1)
    cuff_d = CM(K.darken(cuff_hex, 0.10), 0.88, 0.1)
    shade = CM(K.darken(top_hex, 0.08), 0.88, 0.1)

    for s, sfx in ((1, "L"), (-1, "R")):
        ua, fa, hd = f"upper_arm.{sfx}", f"forearm.{sfx}", f"hand.{sfx}"
        if outfit == "polo":
            x0, x1 = _mx(s, 9.25, 10.26)
            A.add(f"UpperArm_{sfx}", (x0, -(ah + 0.10), 22.0 - ah - 0.10), (x1, ah + 0.10, 22.0 + ah + 0.10), cuff, ua)
            x0, x1 = _mx(s, 5.95, 6.25)
            A.add(f"UpperArm_{sfx}", (x0, -(ah + 0.04), 22.0 - ah - 0.04), (x1, ah + 0.04, 22.0 + ah + 0.04), shade, ua)
        else:
            x0, x1 = _mx(s, 13.72, 15.04)       # ribbed cuff over the forearm end
            A.add(f"Forearm_{sfx}", (x0, -(ah + 0.12), 22.0 - ah - 0.12), (x1, ah + 0.12, 22.0 + ah + 0.12), cuff, fa)
            x0, x1 = _mx(s, 13.72, 13.94)
            A.add(f"Forearm_{sfx}", (x0, -(ah + 0.14), 22.0 - ah - 0.14), (x1, ah + 0.14, 22.0 + ah + 0.14), cuff_d, fa)
            x0, x1 = _mx(s, 5.80, 6.10)         # dropped-shoulder seam
            A.add(f"UpperArm_{sfx}", (x0, -(ah + 0.05), 22.0 - ah - 0.05), (x1, ah + 0.05, 22.0 + ah + 0.05), shade, ua)
        # thumb + finger grooves on the hand
        tx0, tx1 = _mx(s, 14.55, 15.4)
        A.add(f"Forearm_{sfx}", (tx0, -hand_h - 0.42, 21.15), (tx1, -hand_h + 0.12, 22.6), skin_m, hd)
        for lz in (21.55, 22.05):
            fx0, fx1 = _mx(s, 15.25, hx1 - 0.05)
            A.add(f"Forearm_{sfx}", (fx0, -hand_h - 0.05, lz), (fx1, -hand_h + 0.06, lz + 0.1), skin_s, hd)


def add_legs_v2(A, cfg, fit, sex, is_teacher=False):
    if is_teacher:
        return
    lx0, lx1, lh = fit["leg_x0"], fit["leg_x1"], fit["leg_hy"]
    bottom_hex = cfg["bottom"]
    bottom_d = CM(K.darken(bottom_hex, 0.14), 0.86, 0.12)
    white = CM("#FFF7EA", 0.88, 0.1)
    skirt = (sex == "f") and (cfg.get("bottom_type") == "skirt")

    if skirt:
        socks_hex = cfg.get("socks", "#FFF7EA")
        socks_s = CM(K.darken(socks_hex, 0.08), 0.88, 0.1)
        sk_m = CM(cfg.get("skirt", bottom_hex), 0.88, 0.1)
        for s, sfx in ((1, "L"), (-1, "R")):
            x0, x1 = _mx(s, lx0 - 0.03, lx1 + 0.03)
            A.add(f"LowerLeg_{sfx}", (x0, -(lh + 0.05), 5.55), (x1, lh + 0.05, 5.95), sk_m, f"shin.{sfx}")
            x0, x1 = _mx(s, lx0 + 0.02, lx1 - 0.02)
            A.add(f"LowerLeg_{sfx}", (x0, -(lh + 0.06), 5.22), (x1, lh + 0.06, 5.42), socks_s, f"shin.{sfx}")
        return

    for s, sfx in ((1, "L"), (-1, "R")):
        if cfg.get("track_stripe"):
            # classic school track pants: front-outer + side stripes
            x0, x1 = _mx(s, lx1 - 0.42, lx1 - 0.06)
            A.add(f"Thigh_{sfx}", (x0, -(lh + 0.05), 6.0), (x1, -(lh - 0.66), 12.0), white, f"thigh.{sfx}")
            A.add(f"LowerLeg_{sfx}", (x0, -(lh + 0.05), 2.48), (x1, -(lh - 0.66), 6.0), white, f"shin.{sfx}")
            x0, x1 = _mx(s, lx1 - 0.04, lx1 + 0.05)
            A.add(f"Thigh_{sfx}", (x0, -1.55, 6.0), (x1, 0.10, 12.0), white, f"thigh.{sfx}")
            A.add(f"LowerLeg_{sfx}", (x0, -1.55, 2.48), (x1, 0.10, 6.0), white, f"shin.{sfx}")
        else:
            # pressed crease line down the front of each trouser leg
            xc = (lx0 + lx1) * 0.5
            x0, x1 = _mx(s, xc - 0.08, xc + 0.08)
            A.add(f"Thigh_{sfx}", (x0, -(lh + 0.04), 6.0), (x1, -(lh - 0.07), 12.0), bottom_d, f"thigh.{sfx}")
            A.add(f"LowerLeg_{sfx}", (x0, -(lh + 0.04), 2.45), (x1, -(lh - 0.07), 6.0), bottom_d, f"shin.{sfx}")


def add_shoes_v2(A, cfg, fit, sex, skirt=False):
    shoe_hex = cfg.get("shoe", "#F5F0E8")
    sole_hex = cfg.get("sole", "#EFE9DF")
    light = CM("#FFFFFF" if shoe_hex.upper() == "#F5F0E8" else K.lighten(shoe_hex, 0.45), 0.75, 0.2)
    dark = CM(K.darken(shoe_hex, 0.14), 0.82, 0.12)
    sole_d = CM(K.darken(sole_hex, 0.24), 0.85, 0.1)
    mid = CM("#FFFDF8", 0.8, 0.15)
    accent_hex = cfg.get("accent", "#F7C8DA")
    accent = CM(accent_hex, 0.82, 0.14)
    sx = fit["shoe_sx"]
    lx0, lx1 = 2.04 * (1 - sx), 2.04 * (1 + sx)
    for s, sfx in ((1, "L"), (-1, "R")):
        ft = f"foot.{sfx}"
        x0, x1 = _mx(s, lx0, lx1)
        A.add(f"LowerLeg_{sfx}", (x0 - 0.03, -3.30, 0.52), (x1 + 0.03, 2.42, 0.92), mid, ft)       # white midsole
        A.add(f"LowerLeg_{sfx}", (x0 - 0.02, -3.28, 0.00), (x1 + 0.02, 2.42, 0.26), sole_d, ft)    # outsole line
        A.add(f"LowerLeg_{sfx}", (x0 + 0.18, -3.40, 0.86), (x1 - 0.18, -2.55, 1.62), light, ft)    # toe cap
        A.add(f"LowerLeg_{sfx}", (x0 + 0.36, -3.12, 1.58), (x1 - 0.36, -2.45, 1.86), light, ft)    # toe top step
        A.add(f"LowerLeg_{sfx}", (x0 + 0.22, -1.85, 2.42), (x1 - 0.22, 2.18, 2.96), dark, ft)      # padded collar
        if skirt:
            A.add(f"LowerLeg_{sfx}", (x0 + 0.25, -2.72, 2.02), (x1 - 0.25, -2.05, 2.38), dark, ft)   # Mary-Jane strap
            bx0, bx1 = _mx(s, lx1 - 0.95, lx1 - 0.45)
            A.add(f"LowerLeg_{sfx}", (bx0, -2.78, 2.0), (bx1, -2.08, 2.42), accent, ft)               # buckle
        else:
            A.add(f"LowerLeg_{sfx}", (x0 + 0.88, -2.98, 1.86), (x1 - 0.88, -2.22, 2.42), accent, ft)  # tongue
            for lz in (1.96, 2.20):
                A.add(f"LowerLeg_{sfx}", (x0 + 0.66, -2.92, lz), (x1 - 0.66, -2.30, lz + 0.13), mid, ft)  # laces
            A.add(f"LowerLeg_{sfx}", (x0 + 0.75, 2.34, 1.68), (x1 - 0.75, 2.58, 2.46), accent, ft)     # heel tab
            sy0, sy1 = _mx(s, lx1 - 0.06, lx1 + 0.07)
            A.add(f"LowerLeg_{sfx}", (sy0, -2.45, 0.96), (sy1, 0.55, 1.58), accent, ft)                # side stripe


def add_skirt_v2(A, cfg, fit, is_teacher=False):
    sk_hex = cfg["skirt"]
    sk = CM(sk_hex, 0.88, 0.1)
    sk_l = CM(K.lighten(sk_hex, 0.20), 0.88, 0.1)
    sk_d = CM(K.darken(sk_hex, 0.16), 0.88, 0.1)
    white = CM("#FFF7EA", 0.88, 0.1)
    if is_teacher:
        # long A-line skirt (rigid on hips)
        A.add("Skirt", (-4.35, -2.95, 11.6), (4.35, 2.75, 13.0), sk, "hips")
        A.add("Skirt", (-4.95, -3.75, 4.2), (4.95, 3.55, 11.75), sk, "hips")
        A.add("Skirt", (-5.05, -3.85, 3.55), (5.05, 3.65, 4.45), sk_d, "hips")
        for s in (1, -1):
            x0, x1 = _mx(s, 4.25, 4.55)
            A.add("Skirt", (x0, -3.5, 4.6), (x1, 3.3, 11.5), sk_d, "hips")
        for px_ in (-2.4, -0.2, 2.0):
            A.add("Skirt", (px_ - 0.12, -3.78, 4.4), (px_ + 0.12, -3.6, 11.4), sk_d, "hips")
        return

    # short flared pleated school skirt (rigid on hips; hem sits above the knees so it is
    # safe both standing and in the seated pose — thighs emerge cleanly below the hem)
    A.add("Skirt", (-4.25, -2.25, 11.55), (4.25, 2.15, 12.6), sk, "hips")             # yoke
    A.add("Skirt", (-4.68, -2.78, 10.35), (4.68, 2.48, 11.68), sk, "hips")             # tier 2
    A.add("Skirt", (-5.05, -3.14, 9.40), (5.05, 2.74, 10.48), sk_l, "hips")            # tier 3 (flare)
    A.add("Skirt", (-5.14, -3.22, 9.24), (5.14, 2.82, 9.70), white, "hips")            # white hem trim
    for px_ in (-3.55, -1.8, 0.0, 1.8, 3.55):
        w = 0.20 if px_ == 0.0 else 0.18
        A.add("Skirt", (px_ - w, -3.21, 9.44), (px_ + w, -3.00, 10.46), sk_d, "hips")   # front pleat (tier 3)
        A.add("Skirt", (px_ - w, -2.85, 10.42), (px_ + w, -2.64, 11.62), sk_d, "hips")  # front pleat (tier 2)
        A.add("Skirt", (px_ - w, 2.58, 9.44), (px_ + w, 2.80, 10.46), sk_d, "hips")     # back pleat (tier 3)
        A.add("Skirt", (px_ - w, 2.32, 10.42), (px_ + w, 2.54, 11.62), sk_d, "hips")    # back pleat (tier 2)
    accent_hex = cfg.get("accent", "#F7A8B8")
    accent_l = CM(K.lighten(accent_hex, 0.25), 0.88, 0.1)
    A.add("Skirt", (-4.95, -3.20, 9.92), (4.95, -3.13, 10.10), accent_l, "hips")       # accent stripe above hem


# ============================================================================
# Dress one character
# ============================================================================
def dress(entry, parts, rig, coll):
    name = entry["name"]
    kind = entry.get("kind", "student")
    sex = entry.get("sex", "f")
    cfg = entry["cfg"]
    is_teacher = kind == "teacher"
    skin_hex = cfg.get("skin", "#FFE2D0" if is_teacher else "#FFE0CE")
    skin_m = CM(skin_hex, 0.82, 0.2)
    top_hex = cfg["top"]
    top_m = CM(top_hex, 0.86, 0.12)
    shoe_m = CM(cfg.get("shoe", "#F5F0E8"), 0.8, 0.15)
    sole_m = CM(cfg.get("sole", "#EFE9DF"), 0.8, 0.15)
    skirt = (sex == "f") and (not is_teacher) and (cfg.get("bottom_type") == "skirt")
    bottom_hex = cfg["skirt"] if is_teacher else cfg["bottom"]
    bottom_m = CM(bottom_hex, 0.86, 0.12)
    socks_m = CM(cfg.get("socks", "#FFF7EA"), 0.88, 0.1) if skirt else None

    fit = dict(FIT_F if sex == "f" else FIT_M)

    # ---- 1) reshape the 10 base parts for this body type, then repaint per box ----
    reshape_parts(parts, fit)
    repaint(parts["Head"], [skin_m])
    repaint(parts["Torso"], [top_m])
    for sfx in ("L", "R"):
        repaint(parts[f"UpperArm_{sfx}"], [top_m])
        repaint(parts[f"Forearm_{sfx}"], [top_m, skin_m])
        if is_teacher:      # bare legs under the long skirt
            repaint(parts[f"Thigh_{sfx}"], [skin_m])
            repaint(parts[f"LowerLeg_{sfx}"], [skin_m, shoe_m, sole_m])
        elif skirt:         # bare thighs + knee socks under the pleated skirt
            repaint(parts[f"Thigh_{sfx}"], [skin_m])
            repaint(parts[f"LowerLeg_{sfx}"], [socks_m, shoe_m, sole_m])
        else:
            repaint(parts[f"Thigh_{sfx}"], [bottom_m])
            repaint(parts[f"LowerLeg_{sfx}"], [bottom_m, shoe_m, sole_m])

    # ---- 2) add the styled detail meshes on the same rig / bones ----
    A = K.PersonAssembler(f"{name}_Style")
    add_hair_v2(A, cfg, sex, is_teacher)
    add_face_v2(A, cfg, sex, is_teacher)
    A.add("Torso", (-1.9, -1.7, 23.2), (1.9, 1.7, 24.4), skin_m, "neck")
    add_torso_v2(A, cfg, sex, fit, is_teacher)
    add_sleeves_v2(A, cfg, fit, is_teacher)
    add_legs_v2(A, cfg, fit, sex, is_teacher)
    add_shoes_v2(A, cfg, fit, sex, skirt=(skirt or is_teacher))
    if is_teacher or skirt:
        add_skirt_v2(A, cfg, fit, is_teacher)
    objs = A.build(coll, rig)
    return objs


def render_preview(name, prev_dir):
    scene = bpy.context.scene
    # frame the whole pose from the studio camera: straight-on square frame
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
    print(f"[mate]   preview {name}.png ({time.time() - t0:.1f}s)")


def build_one(entry):
    name = entry["name"]
    char_dir, prev_dir = char_dirs(name)
    os.makedirs(prev_dir, exist_ok=True)
    _MATS.clear()
    K._MATS.clear()          # drop stale bpy material references from the previous file
    K._TEXMATS.clear()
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
    parts = {}
    for p in BASE_PARTS:
        ob = bpy.data.objects["NPC_" + p]
        ob.name = f"{name}_{p}"
        ob.data.name = f"{name}_{p}_mesh"
        parts[p] = ob
    # kill the coplanar z-fight between the head underside (z=24) and the torso top (z=24)
    for v in parts["Torso"].data.vertices:
        if abs(v.co.z - 24.0 * U) < 1e-5:
            v.co.z = 23.96 * U
    style_objs = dress(entry, parts, rig, coll)
    rig["character_name"] = name
    rig["kind"] = entry.get("kind", "student")
    rig["sex"] = entry.get("sex", "f")
    rig["based_on"] = "角色/路人/路人.blend : NPC_Base / RIG_NPC (20 bones) / NPC_Idle,Walk,Run,Wave"
    out = os.path.join(char_dir, name + ".blend")
    bpy.ops.wm.save_as_mainfile(filepath=out)
    n_mesh = len([o for o in coll.objects if o.type == "MESH"])
    print(f"[mate] {name}: saved {out}  parts={n_mesh} mesh  style_objs={[o.name for o in style_objs]}")
    if DO_RENDER:
        render_preview(name, prev_dir)
    assert rig.pose.bones.get("forearm.L") and rig.pose.bones.get("head")
    return out


if __name__ == "__main__":
    entries = [dict(name=n, kind="student", sex=g, cfg=c) for n, g, _s, c in R.STUDENTS] + [
        dict(name=R.TEACHER["name"], kind="teacher", sex="f", cfg=R.TEACHER["cfg"])]
    if ONLY:
        entries = [e for e in entries if e["name"] in ONLY]
    for e in entries:
        build_one(e)
    print(f"[mate] done {len(entries)} characters -> {ROLES_DIR}/<名字>/")