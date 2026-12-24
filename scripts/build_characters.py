"""Builds the voxel character project:
  - 思艺 (the protagonist: thick voluminous ink-black hair with wispy fringe, small ears,
    lashed black eyes with highlight, ribbon bow, cropped pastel jacket, denim shorts,
    band-aid, fair warm skin, higher waist / longer legs, rig, skin atlas)
    v11 "亲女儿" rig: 55 bones = 20 core + 20 cloth/accessory (8 scarf + 2 cuff +
    2 jacket_flap + 4 hem + 2 hood + 2 ribbon) + 10 hair (hair_back chain 3, hair_lock 2,
    hair_side 2, hair_bangs + hair_bangs.L/.R) + 5 face (eye.L/R, glint.L/R, mouth).
  - 路人 (the blank neutral-gray base: rig + parts + flat neutral gray material)
  - Studio (lights, camera rig, dark world, soft contact-shadow floor)
  - Actions: Idle / Walk / Run / Wave for both rigs (思艺's four actions also key every
    cloth/accessory bone: 390 fcurves each)
Writes per-character standalone files into 角色/思艺/ and 角色/路人/ (no master scene is
kept — the old 主场景/ folder was deleted; a throw-away temp file is used internally).
Saves: 角色/思艺/思艺.blend, 角色/路人/路人.blend, 角色/思艺/textures/skin_usage.json
Run:  blender --background --factory-startup --python scripts/build_characters.py
"""
import json
import math
import os
import sys
import tempfile

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from studio import setup_studio, srgb_hex_to_linear, setup_render  # noqa: E402
from paths import (  # noqa: E402
    SIYI_BLEND, LUREN_BLEND, SIYI_DIR, LUREN_DIR, SIYI_TEXTURES,
)

MASTER_TMP = os.path.join(tempfile.gettempdir(), "mute_voxel_characters_build_tmp.blend")

U = 0.05625  # metres per skin pixel  (1.80 m body height = 32 px)

# ----------------------------------------------------------------------------
# Layout / atlas metadata
# ----------------------------------------------------------------------------
with open(os.path.join(SIYI_TEXTURES, "skin_layout.json"), "r", encoding="utf-8") as f:
    LAYOUT = json.load(f)
ATLAS_W, ATLAS_H = LAYOUT["width"], LAYOUT["height"]
REGIONS = LAYOUT["regions"]
PALETTE = LAYOUT["palette"]

FACE_KEYS = ["-y", "+y", "-x", "+x", "+z", "-z"]
FACE_VERTS = {
    "-y": [0, 1, 5, 4],   # front  (character faces -Y)
    "+y": [3, 2, 6, 7],   # back
    "-x": [2, 0, 4, 6],   # character's right side
    "+x": [1, 3, 7, 5],   # character's left side
    "+z": [4, 5, 7, 6],   # top
    "-z": [0, 2, 3, 1],   # bottom (lower 4 verts, normal -Z)
}
UVCORN = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]  # BL, BR, TR, TL

# ----------------------------------------------------------------------------
# Scene reset
# ----------------------------------------------------------------------------
bpy.ops.wm.read_factory_settings(use_empty=True)
try:
    bpy.context.preferences.filepaths.save_version = 0  # no stray .blend1 backups in the workspace
except Exception as e:
    print("[build] save_version pref skipped:", e)
scene = bpy.context.scene
scene.name = "VoxelCharacters"
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0
scene.render.fps = 24
scene.frame_start = 1
scene.frame_end = 48


def make_collection(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c


COL_PROTAG = make_collection("Protagonist")
COL_NPC = make_collection("NPC_Base")

# ----------------------------------------------------------------------------
# Materials
# ----------------------------------------------------------------------------
def make_protagonist_material():
    mat = bpy.data.materials.new("M_Protagonist_Skin_FlatPBR")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    atlas_path = os.path.join(SIYI_TEXTURES, "protagonist_skin_atlas.png")
    img = bpy.data.images.load(atlas_path)
    img.name = "protagonist_skin_atlas"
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
    mat.diffuse_color = (*srgb_hex_to_linear(PALETTE["jacket_base"]), 1.0)
    mat.roughness = 0.82
    mat.metallic = 0.0
    return mat


def make_npc_material():
    mat = bpy.data.materials.new("M_NPC_NeutralGray_FlatPBR")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    col = srgb_hex_to_linear(PALETTE["npc_gray"])
    bsdf.inputs["Base Color"].default_value = (*col, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.90
    bsdf.inputs["Specular IOR Level"].default_value = 0.15
    mat.diffuse_color = (*col, 1.0)
    mat.roughness = 0.90
    mat.metallic = 0.0
    return mat


MAT_PROTAG = make_protagonist_material()
MAT_NPC = make_npc_material()

# ----------------------------------------------------------------------------
# Geometry helpers
# ----------------------------------------------------------------------------
USAGE = {}  # object -> [ {box, face, region} ]


def resolve_uv(spec, face_key=None):
    """Return ((u0, v0, u1, v1), region_name)."""
    if isinstance(spec, str):
        r = REGIONS[spec]
        return (r["uv"][0], r["uv"][1], r["uv"][2], r["uv"][3]), spec
    if isinstance(spec, tuple) and spec[0] == "uvgrid":
        fk = spec[1] if len(spec) > 1 and spec[1] else face_key
        cx, cy = {"-y": (0, 0), "+y": (1, 0), "-x": (2, 0), "+x": (0, 1), "+z": (1, 1), "-z": (2, 1)}[fk]
        u0, u1 = cx / 3.0, (cx + 1) / 3.0
        v1, v0 = 1.0 - cy / 2.0, 1.0 - (cy + 1) / 2.0
        return (u0, v0, u1, v1), f"uvgrid_{fk}"
    if isinstance(spec, dict):
        r = REGIONS[spec["r"]]
        cx, cy, cw, ch = spec.get("sub", (0, 0, r["w"], r["h"]))
        x0, y0 = r["x"] + cx, r["y"] + cy
        u0, u1 = x0 / ATLAS_W, (x0 + cw) / ATLAS_W
        v0, v1 = 1.0 - (y0 + ch) / ATLAS_H, 1.0 - y0 / ATLAS_H
        if spec.get("flip_u"):
            u0, u1 = u1, u0
        if spec.get("flip_v"):
            v0, v1 = v1, v0
        return (u0, v0, u1, v1), spec["r"]
    raise ValueError(f"bad region spec: {spec!r}")


def box(mn, mx, weight, region=None, faces=None, rot=None):
    """Axis-aligned skin-pixel box; optional rot=(axis, degrees) spins it around its own centre."""
    return {"min": tuple(mn), "max": tuple(mx), "weight": weight, "region": region, "faces": faces or {}, "rot": rot}


def uvsub(region, cx, cy, cw, ch, flip_u=False, flip_v=False):
    """Sub-rectangle (in atlas pixels, top-down) of `region` for split boxes whose pixel
    pattern must stay continuous across a seam. Same shape as a dict region spec."""
    return {"r": region, "sub": (cx, cy, cw, ch), "flip_u": flip_u, "flip_v": flip_v}


def mirror_box(b, weight=None):
    mn, mx = b["min"], b["max"]
    faces = dict(b.get("faces", {}))
    if "-x" in faces or "+x" in faces:
        l, r = faces.get("+x"), faces.get("-x")
        faces.pop("+x", None)
        faces.pop("-x", None)
        if l is not None:
            faces["-x"] = l
        if r is not None:
            faces["+x"] = r
    return {
        "min": (-mx[0], mn[1], mn[2]),
        "max": (-mn[0], mx[1], mx[2]),
        "weight": weight or b.get("weight"),
        "region": b.get("region"),
        "faces": faces,
        "rot": b.get("rot"),
    }


def mirror_boxes(boxes):
    """Mirror a list of boxes across X and swap .L bone weights to .R."""
    out = []
    for b in boxes:
        mb = mirror_box(b)
        w = mb.get("weight") or ""
        if w.endswith(".L"):
            mb["weight"] = w[:-2] + ".R"
        out.append(mb)
    return out


def make_part(name, boxes, collection, material, rig):
    verts, faces, face_uvs, vert_bone, usage = [], [], [], [], []
    for bi, b in enumerate(boxes):
        mn = Vector(b["min"]) * U
        mx = Vector(b["max"]) * U
        assert all(mx[i] > mn[i] for i in range(3)), (name, bi, b)
        rot = b.get("rot")
        ctr = (mn + mx) * 0.5
        rmat = Matrix.Rotation(math.radians(rot[1]), 3, rot[0].upper()) if rot else None
        base = len(verts)
        for i in range(8):
            v = Vector((mx.x if i & 1 else mn.x, mx.y if i & 2 else mn.y, mx.z if i & 4 else mn.z))
            if rmat is not None:
                v = rmat @ (v - ctr) + ctr
            verts.append(tuple(v))
            vert_bone.append(b.get("weight"))
        for fk in FACE_KEYS:
            spec = b["faces"].get(fk, b.get("region"))
            if spec is None:
                raise ValueError(f"{name} box {bi}: no region for face {fk}")
            rect, rname = resolve_uv(spec, fk)
            u0, v0, u1, v1 = rect
            faces.append(tuple(base + i for i in FACE_VERTS[fk]))
            face_uvs.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
            usage.append({"box": bi, "face": fk, "region": rname})
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    uv = mesh.uv_layers.new(name="UVMap")
    for pi, poly in enumerate(mesh.polygons):
        poly.use_smooth = False
        for k, li in enumerate(poly.loop_indices):
            uv.data[li].uv = face_uvs[pi][k]
    mesh.materials.append(material)
    # drop empty default UV layer if any, keep "UVMap"
    for layer in list(mesh.uv_layers):
        if layer.name != "UVMap":
            mesh.uv_layers.remove(layer)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)

    groups = {}
    for vi, bone in enumerate(vert_bone):
        if bone:
            assert bone in rig.pose.bones, f"{name}: weight bone '{bone}' not in rig {rig.name}"
            groups.setdefault(bone, []).append(vi)
    for bone, idxs in groups.items():
        vg = obj.vertex_groups.new(name=bone)
        vg.add(idxs, 1.0, "REPLACE")
    obj.parent = rig
    mod = obj.modifiers.new("Armature", "ARMATURE")
    mod.object = rig
    mod.use_vertex_groups = True
    mod.use_bone_envelopes = False
    USAGE[name] = usage
    return obj


# ----------------------------------------------------------------------------
# Rigs
# ----------------------------------------------------------------------------
CORE_BONES = [
    # name, head (px), tail (px), parent, connected
    ("root", (0, 0, 0), (0, 6, 0), None, False),
    ("hips", (0, 0, 12.0), (0, 0, 14.8), "root", False),
    ("spine", (0, 0, 14.8), (0, 0, 18.6), "hips", True),
    ("chest", (0, 0, 18.6), (0, 0, 22.8), "spine", True),
    ("neck", (0, 0, 22.8), (0, 0, 24.0), "chest", True),
    ("head", (0, 0, 24.0), (0, 0, 32.0), "neck", True),
    ("shoulder.L", (0.9, 0, 22.5), (4.0, 0, 22.0), "chest", False),
    ("upper_arm.L", (4.0, 0, 22.0), (10.2, 0, 22.0), "shoulder.L", True),
    ("forearm.L", (10.2, 0, 22.0), (15.0, 0, 22.0), "upper_arm.L", True),
    ("hand.L", (15.0, 0, 22.0), (16.4, 0, 22.0), "forearm.L", True),
    ("shoulder.R", (-0.9, 0, 22.5), (-4.0, 0, 22.0), "chest", False),
    ("upper_arm.R", (-4.0, 0, 22.0), (-10.2, 0, 22.0), "shoulder.R", True),
    ("forearm.R", (-10.2, 0, 22.0), (-15.0, 0, 22.0), "upper_arm.R", True),
    ("hand.R", (-15.0, 0, 22.0), (-16.4, 0, 22.0), "forearm.R", True),
    ("thigh.L", (2.04, 0, 12.0), (2.04, 0, 6.0), "hips", False),
    ("shin.L", (2.04, 0, 6.0), (2.04, 0, 2.4), "thigh.L", True),
    ("foot.L", (2.04, 0, 2.4), (2.04, -3.0, 0.7), "shin.L", True),
    ("thigh.R", (-2.04, 0, 12.0), (-2.04, 0, 6.0), "hips", False),
    ("shin.R", (-2.04, 0, 6.0), (-2.04, 0, 2.4), "thigh.R", True),
    ("foot.R", (-2.04, 0, 2.4), (-2.04, -3.0, 0.7), "shin.R", True),
]

# Protagonist core skeleton: same bone names and hierarchy as the shared NPC base,
# but with a higher waist / hip joint (z 13.4) to match her cropped jacket and
# high-waisted shorts. The NPC base keeps the original CORE_BONES layout untouched.
PROTAG_CORE_BONES = [
    # name, head (px), tail (px), parent, connected
    ("root", (0, 0, 0), (0, 6, 0), None, False),
    ("hips", (0, 0, 13.4), (0, 0, 15.6), "root", False),
    ("spine", (0, 0, 15.6), (0, 0, 19.0), "hips", True),
    ("chest", (0, 0, 19.0), (0, 0, 22.8), "spine", True),
    ("neck", (0, 0, 22.8), (0, 0, 24.0), "chest", True),
    ("head", (0, 0, 24.0), (0, 0, 32.0), "neck", True),
    ("shoulder.L", (0.9, 0, 22.5), (4.0, 0, 22.0), "chest", False),
    ("upper_arm.L", (4.0, 0, 22.0), (10.2, 0, 22.0), "shoulder.L", True),
    ("forearm.L", (10.2, 0, 22.0), (15.0, 0, 22.0), "upper_arm.L", True),
    ("hand.L", (15.0, 0, 22.0), (16.4, 0, 22.0), "forearm.L", True),
    ("shoulder.R", (-0.9, 0, 22.5), (-4.0, 0, 22.0), "chest", False),
    ("upper_arm.R", (-4.0, 0, 22.0), (-10.2, 0, 22.0), "shoulder.R", True),
    ("forearm.R", (-10.2, 0, 22.0), (-15.0, 0, 22.0), "upper_arm.R", True),
    ("hand.R", (-15.0, 0, 22.0), (-16.4, 0, 22.0), "forearm.R", True),
    ("thigh.L", (2.04, 0, 13.4), (2.04, 0, 6.0), "hips", False),
    ("shin.L", (2.04, 0, 6.0), (2.04, 0, 2.4), "thigh.L", True),
    ("foot.L", (2.04, 0, 2.4), (2.04, -3.0, 0.7), "shin.L", True),
    ("thigh.R", (-2.04, 0, 13.4), (-2.04, 0, 6.0), "hips", False),
    ("shin.R", (-2.04, 0, 6.0), (-2.04, 0, 2.4), "thigh.R", True),
    ("foot.R", (-2.04, 0, 2.4), (-2.04, -3.0, 0.7), "shin.R", True),
]

PROTAG_EXTRA_BONES = [
    ("scarf_front.01", (-2.25, -3.15, 22.8), (-2.15, -3.25, 21.6), "chest", False),
    ("scarf_front.02", (-2.15, -3.25, 21.6), (-2.20, -3.40, 19.8), "scarf_front.01", True),
    ("scarf_front.03", (-2.20, -3.40, 19.8), (-2.30, -3.55, 17.9), "scarf_front.02", True),
    ("scarf_front.04", (-2.30, -3.55, 17.9), (-2.25, -3.70, 16.0), "scarf_front.03", True),
    ("scarf_front.05", (-2.25, -3.70, 16.0), (-2.35, -3.80, 13.7), "scarf_front.04", True),
    ("scarf_back.01", (1.85, 3.72, 23.0), (1.80, 3.62, 19.9), "chest", False),
    ("scarf_back.02", (1.80, 3.62, 19.9), (1.75, 3.50, 17.0), "scarf_back.01", True),
    ("scarf_back.03", (1.75, 3.50, 17.0), (1.85, 3.36, 13.2), "scarf_back.02", True),
]

# Secondary-motion bones (思艺 only; all children of `head`, so they ride the head):
#   hair_back.01 -> .02 -> .03 : 3-link chain that swings the segmented back hair
#                                (pivots z 25.4 / 21.4 / 17.6, right at the seams of the
#                                rigid hair segments; rotations are tiny: ±2-20° total)
#   hair_lock.L / .R           : the long face-framing side locks (pivot z 25.8, inside the
#                                lock cross-section x 4.57 / −4.57, y −4.20)
#   hair_bangs                 : all wispy fringe strands + tapered tips (pivot z 31.6)
#   eye.L / .R                 : one bone per eye block (the dark 2x3-px eye: 2-px lash
#                                line + ink-black eye_black + eye_deep). The bone points
#                                +Y with roll 0 so its rest matrix is the identity;
#                                pose-bone scale (1, 1, sz) squashes the eye block about
#                                its bottom edge z 26.0 (BLINK only — the eye never
#                                slides). The bone head sits at the bottom-centre of each
#                                eye: (±2.0, −4.05, 26.0).
#   glint.L / .R               : child of eye.L / .R (so a blink squashes the highlight with
#                                the eye), one per 1x1-px pure-white highlight block that
#                                sits 0.01 px proud of the dark eye. Same +Y / roll-0 trick:
#                                pose-bone location = armature-space offset in px → the
#                                highlight slides INSIDE the fixed dark eye (GAZE): at rest
#                                it fills the UPPER-LEFT texel of the 2x2 pupil
#                                (x −3..−2 / 1..2, z 27..28); +1.0 px in X moves it to the
#                                other column (her left), −1.0 px in Z to the lower row
#                                (both stay inside the 2x2-px eye).
#                                Bone heads: (−2.0, −4.05, 27.0) / (2.0, −4.05, 27.0).
#   mouth                      : bone of the open-mouth interior block; same +Y / roll-0
#                                trick, pivot at its bottom edge z 25.98. The block's REST
#                                height is only 0.02 px (z 25.98 .. 26.00, tucked inside the
#                                static lip line: front recessed 0.005 px behind it) so the
#                                bind / T-pose is the CLOSED mouth. Scale (1, 1, sz) grows
#                                it about the pivot by sz = 1 + 49·open: sz 1.0 = closed
#                                (rest), sz 50.0 = fully open (1-px-tall deep-rose row
#                                above the lip line → 2x2 open mouth).
#                                Bone head at (0, −4.05, 25.98).
PROTAG_HAIR_BONES = [
    ("hair_bangs", (0.0, -4.30, 31.60), (0.0, -4.30, 28.20), "head", False),
    ("hair_lock.L", (4.57, -4.20, 25.80), (4.57, -4.20, 20.50), "head", False),
    ("hair_lock.R", (-4.57, -4.20, 25.80), (-4.57, -4.20, 20.50), "head", False),
    ("hair_back.01", (0.0, 4.70, 25.40), (0.0, 4.74, 21.40), "head", False),
    ("hair_back.02", (0.0, 4.74, 21.40), (0.0, 4.80, 17.60), "hair_back.01", True),
    ("hair_back.03", (0.0, 4.80, 17.60), (0.0, 4.84, 14.00), "hair_back.02", True),
    ("eye.L", (2.0, -4.05, 26.0), (2.0, -3.45, 26.0), "head", False),
    ("eye.R", (-2.0, -4.05, 26.0), (-2.0, -3.45, 26.0), "head", False),
    ("glint.L", (2.0, -4.05, 27.0), (2.0, -3.45, 27.0), "eye.L", False),
    ("glint.R", (-2.0, -4.05, 27.0), (-2.0, -3.45, 27.0), "eye.R", False),
    ("mouth", (0.0, -4.05, 25.98), (0.0, -3.45, 25.98), "head", False),
]

# v11 "亲女儿" secondary-motion bones (16 new): 4 hair + 12 cloth/accessory → 55 bones total.
#   hair_bangs.L/.R : outer side fringe strands of each eye side (pivot z 31.6, parent head)
#   hair_side.L/.R  : lower halves of the 4 stepped side-hair layers per side (pivot z 25.6)
#   jacket_flap.L/.R: left / right lower jacket body (z 14.0-19.6, pivot at waist z 19.0)
#   hem.fl/.fr/.bl/.br: ribbed hem band quadrants, children of the matching jacket_flap
#   hood.L/.R       : split hood flaps over a static inset hood backing (pivot at top z 23.4)
#   cuff.L/.R       : ribbed sleeve cuffs (pivot at the cuff ring x ±14.28, parent forearm)
#   ribbon.L/.R     : hair-bow loop + tail per side (knot stays on head; pivot at the knot)
PROTAG_CLOTH_BONES = [
    ("hair_bangs.L", (3.05, -4.60, 31.60), (3.05, -4.60, 27.60), "head", False),
    ("hair_bangs.R", (-3.05, -4.60, 31.60), (-3.05, -4.60, 27.60), "head", False),
    ("hair_side.L", (4.45, 0.80, 25.60), (4.45, 0.80, 20.80), "head", False),
    ("hair_side.R", (-4.45, 0.80, 25.60), (-4.45, 0.80, 20.80), "head", False),
    ("jacket_flap.L", (2.48, 0.0, 19.0), (2.48, 0.0, 14.0), "spine", False),
    ("jacket_flap.R", (-2.48, 0.0, 19.0), (-2.48, 0.0, 14.0), "spine", False),
    ("hem.fl", (2.61, -1.36, 15.26), (2.61, -1.36, 13.20), "jacket_flap.L", False),
    ("hem.fr", (-2.11, -1.36, 15.26), (-2.11, -1.36, 13.20), "jacket_flap.R", False),
    ("hem.bl", (2.61, 1.36, 15.26), (2.61, 1.36, 13.20), "jacket_flap.L", False),
    ("hem.br", (-2.11, 1.36, 15.26), (-2.11, 1.36, 13.20), "jacket_flap.R", False),
    ("hood.L", (1.70, 2.95, 23.40), (1.70, 2.95, 19.40), "spine", False),
    ("hood.R", (-1.70, 2.95, 23.40), (-1.70, 2.95, 19.40), "spine", False),
    ("cuff.L", (14.28, 0.0, 22.0), (14.28, -3.0, 22.0), "forearm.L", False),
    ("cuff.R", (-14.28, 0.0, 22.0), (-14.28, -3.0, 22.0), "forearm.R", False),
    ("ribbon.L", (0.35, 5.70, 29.80), (0.35, 5.70, 26.80), "head", False),
    ("ribbon.R", (-0.35, 5.70, 29.80), (-0.35, 5.70, 26.80), "head", False),
]
PROTAG_MOTION_BONES = [b[0] for b in PROTAG_CLOTH_BONES]


def make_rig(name, bones, collection):
    arm = bpy.data.armatures.new("RIGDATA_" + name)
    rig = bpy.data.objects.new(name, arm)
    collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    ebs = arm.edit_bones
    created = {}
    for bn, head, tail, parent, connect in bones:
        eb = ebs.new(bn)
        eb.head = Vector(head) * U
        eb.tail = Vector(tail) * U
        eb.roll = 0.0
        if parent:
            eb.parent = created[parent]
            eb.use_connect = connect
        created[bn] = eb
    bpy.ops.object.mode_set(mode="OBJECT")
    arm.display_type = "OCTAHEDRAL"
    rig.show_in_front = True
    rig.select_set(False)
    # tidy bone collections (display)
    try:
        core = arm.collections.new("Core")
        cloth = arm.collections.new("Cloth")
        hair = arm.collections.new("Hair")
        face = arm.collections.new("Face")
        for b in arm.bones:
            if b.name.startswith(("scarf_", "cuff.", "hem.", "hood.", "jacket_flap.", "ribbon.")):
                cloth.assign(b)
            elif b.name.startswith("hair_"):
                hair.assign(b)
            elif b.name.startswith("eye.") or b.name.startswith("glint.") or b.name == "mouth":
                face.assign(b)
            else:
                core.assign(b)
    except Exception as e:
        print("[rig] bone collections skipped:", e)
    return rig


RIG_PROTAG = make_rig("RIG_Protagonist", PROTAG_CORE_BONES + PROTAG_EXTRA_BONES + PROTAG_HAIR_BONES + PROTAG_CLOTH_BONES, COL_PROTAG)
RIG_NPC = make_rig("RIG_NPC", CORE_BONES, COL_NPC)

# ----------------------------------------------------------------------------
# Protagonist geometry
# ----------------------------------------------------------------------------
# head ------------------------------------------------------------------------
# 8x8x8 face cube wearing a thick, voluminous ink-black block hairstyle:
#   + thick top hair cap (z 32.0-33.0, overhanging the whole head)
#   + soft wispy fringe: full-width upper fringe base (z 30.45-32.0) + eight
#     hanging strands of varied width/length (long temple pieces down to z ~27.5,
#     thinner see-through wisps above the brows / between the eyes)
#   + long thick face-framing side locks falling to the chest (z 19.7-32)
#   + 4 stepped side-hair layers per side wrapping a deep back hair volume
#   + 2 small warm skin-toned ears peeking out from the side hair
#   + long, deep, stepped back hair in layered planks (down to z 14.8) + bow
head_bxs = [
    box((-4, -4, 24), (4, 4, 32), "head", faces={
        "-y": "face_front", "+y": "head_back", "-x": "head_side", "+x": "head_side",
        "+z": "head_top", "-z": "head_bottom"}),
    # v12: layered asymmetric crown (swept crest + side lobe + ridge + rotated flyaways).
    # Replaces the old full-width flat slab + centred tiers so the top reads as combed hair
    # instead of a helmet lid; the highest ridge keeps the `head_top` swirl.
    box((-4.26, -4.55, 32.0), (4.26, 4.95, 32.52), "head", region="hair_flat", faces={
        "-y": "hair_cap", "+y": "hair_cap", "-x": "hair_cap", "+x": "hair_cap",
        "+z": "hair_dark_flat", "-z": "hair_dark_flat"}),
    # tall swept crest (offset toward her right / back)
    box((-4.05, -4.65, 32.52), (0.25, 4.38, 33.45), "head", region="hair_flat", faces={
        "-y": "hair_cap", "+y": "hair_cap", "-x": "hair_cap", "+x": "hair_cap",
        "+z": "hair_cap", "-z": "hair_dark_flat"}),
    # right-front side lobe, lower and shifted forward
    box((-0.45, -4.38, 32.52), (4.05, 4.92, 33.05), "head", region="hair_flat", faces={
        "-y": "hair_cap", "+y": "hair_cap", "-x": "hair_cap", "+x": "hair_cap",
        "+z": "hair_cap", "-z": "hair_dark_flat"}),
    # top ridge with the `head_top` swirl
    box((-3.00, -4.10, 33.41), (0.65, 3.25, 33.82), "head", region="hair_flat", faces={
        "-y": "hair_cap", "+y": "hair_cap", "-x": "hair_cap", "+x": "hair_cap",
        "+z": "head_top", "-z": "hair_dark_flat"}),
    # rotated flyaway tufts — break the horizontal top line
    box((0.95, -4.15, 32.80), (2.95, -1.55, 33.62), "head", region="hair_flat", faces={
        "-y": "hair_cap", "+y": "hair_cap", "-x": "hair_cap", "+x": "hair_cap",
        "+z": "hair_cap", "-z": "hair_dark_flat"}, rot=("Y", -16)),
    box((-3.48, -3.40, 33.25), (-1.95, -1.10, 33.98), "head", region="hair_flat", faces={
        "-y": "hair_cap", "+y": "hair_cap", "-x": "hair_cap", "+x": "hair_cap",
        "+z": "hair_cap", "-z": "hair_dark_flat"}, rot=("Y", 13)),
    # cute two-step ahoge (呆毛), bound to hair_bangs so it bounces with the fringe
    box((0.72, -2.35, 33.55), (1.42, -1.55, 34.32), "hair_bangs", region="hair_flat", faces={
        "-y": "hair_cap", "+y": "hair_cap", "-x": "hair_cap", "+x": "hair_cap",
        "+z": "hair_cap", "-z": "hair_dark_flat"}, rot=("Y", -16)),
    box((1.30, -2.25, 34.05), (2.25, -1.65, 34.62), "hair_bangs", region="hair_flat", faces={
        "-y": "hair_cap", "+y": "hair_cap", "-x": "hair_cap", "+x": "hair_cap",
        "+z": "hair_cap", "-z": "hair_dark_flat"}, rot=("Y", -36)),
]
# soft wispy fringe: shorter recessed upper fringe base (stays on `head`) + individual
# hanging strands (every strand runs from the top cap down to its own length; gaps
# show the recessed base). The strands and the tapered tips below hang on the
# `hair_bangs` / hair_bangs.L/.R bones (pivot z 31.6) so the fringe can sway.
head_bxs.append(box((-4.24, -4.56, 30.80), (4.24, -3.98, 32.02), "head", region="hair_flat", faces={
    "-y": "bangs", "+z": "hair_dark_flat", "-z": "hair_dark_flat"}))
for x0, x1, z0, reg in [
    (-4.55, -3.55, 28.05, "hair_lock"),   # long temple piece
    (-3.30, -2.60, 29.25, "fringe_tip"),
    (-2.35, -1.55, 29.10, "fringe_tip"),
    (-1.15, -0.40, 28.85, "fringe_tip"),  # centre wisp between the eyes (tapered tip below)
    (-0.10, 0.60, 28.95, "fringe_tip"),
    (1.10, 1.85, 29.35, "fringe_tip"),
    (2.50, 3.30, 29.25, "fringe_tip"),
    (3.55, 4.55, 27.85, "hair_lock"),     # long temple piece
]:
    # v11: the two outer strands per side get their own bone (hair_bangs.L/.R); the four
    # centre strands stay on `hair_bangs` — 3 fringe bones in total, all pivoting at z 31.6
    mid = 0.5 * (x0 + x1)
    wt = "hair_bangs.L" if mid > 2.0 else ("hair_bangs.R" if mid < -2.0 else "hair_bangs")
    head_bxs.append(box((x0, -4.94, z0), (x1, -4.60, 32.03), wt, region="hair_flat", faces={
        "-y": reg, "+z": "hair_dark_flat", "-z": "hair_dark_flat"}))
# narrower tapered tips in front of four strands for a soft, pointed wispy finish
for x0, x1, z0, z1 in [
    (-4.25, -3.82, 27.50, 28.35),
    (-0.92, -0.58, 28.35, 29.15),
    (1.32, 1.64, 28.95, 29.65),
    (3.82, 4.26, 27.30, 28.15),
]:
    mid = 0.5 * (x0 + x1)
    wt = "hair_bangs.L" if mid > 2.0 else ("hair_bangs.R" if mid < -2.0 else "hair_bangs")
    head_bxs.append(box((x0, -4.98, z0), (x1, -4.64, z1), wt, region="hair_flat", faces={
        "-y": "fringe_tip", "+z": "hair_dark_flat", "-z": "hair_dark_flat"}))
# v12: thin diagonal stray strands lying in front of the fringe plane + two loose
# cheek wisps beside the temple locks (all ride the fringe bones, so they sway)
for x0, x1, z0, z1, ang, wt, reg in [
    (-3.55, -2.70, 29.15, 32.02, 13, "hair_bangs.R", "fringe_tip"),
    (-2.25, -1.50, 29.90, 32.00, 9, "hair_bangs", "fringe_tip"),
    (0.55, 1.55, 29.75, 32.00, -11, "hair_bangs", "fringe_tip"),
    (2.50, 3.45, 28.85, 32.02, -15, "hair_bangs.L", "fringe_tip"),
    (-4.10, -3.62, 27.75, 30.05, 10, "hair_bangs.R", "hair_lock"),
    (3.62, 4.10, 27.55, 29.95, -10, "hair_bangs.L", "hair_lock"),
]:
    head_bxs.append(box((x0, -5.00, z0), (x1, -4.66, z1), wt, region="hair_flat", faces={
        "-y": reg, "+z": "hair_dark_flat", "-z": "hair_dark_flat"}, rot=("Y", ang)))
# long thick face-framing side locks (hang in front of the shoulders down to the chest).
# Each lock is split at z 25.8 into a fixed upper part (on `head`) and a swinging lower
# part + its stepped tip (both on hair_lock.L / .R, pivot z 25.8 inside the lock section);
# the swinging part is inset 0.04 px and tucked 0.6 px up inside the fixed part so the
# rotation can never open a gap or z-fight.
for s, lock_bone in ((1, "hair_lock.L"), (-1, "hair_lock.R")):
    outer = "+x" if s > 0 else "-x"
    x0a, x1a = (4.02, 5.12) if s > 0 else (-5.12, -4.02)
    x0b, x1b = (4.12, 4.98) if s > 0 else (-4.98, -4.12)
    # v12: two-step upper lock — narrow near the crown, flaring out beside the cheek
    x0u, x1u = (4.02, 4.82) if s > 0 else (-4.82, -4.02)
    x0m, x1m = (4.02, 5.10) if s > 0 else (-5.10, -4.02)
    head_bxs.append(box((x0u, -4.88, 28.90), (x1u, -3.55, 32.03), "head", region="hair_flat", faces={
        "-y": "hair_lock", outer: "hair_lock", "+y": "hair_slab", "+z": "hair_dark_flat", "-z": "hair_dark_flat"}))
    head_bxs.append(box((x0m, -4.88, 25.8), (x1m, -3.55, 29.25), "head", region="hair_flat", faces={
        "-y": "hair_lock", outer: "hair_lock", "+y": "hair_slab", "+z": "hair_dark_flat", "-z": "hair_dark_flat"}))
    head_bxs.append(box((x0a + 0.04, -4.84, 21.8), (x1a - 0.04, -3.59, 26.4), lock_bone, region="hair_flat", faces={
        "-y": "hair_lock", outer: "hair_lock", "+y": "hair_slab", "+z": "hair_dark_flat", "-z": "hair_dark_flat"}))
    head_bxs.append(box((x0b, -4.78, 19.7), (x1b, -3.68, 22.4), lock_bone, region="hair_flat", faces={
        "-y": "hair_lock", outer: "hair_lock", "+z": "hair_dark_flat", "-z": "hair_dark_flat"}))
# thick stepped side hair wrapping the head (4 layers per side, longer toward the back).
# v11: every layer is split at z 25.6 — the upper part stays rigid on `head`, while the lower
# part (z_layer .. 26.2, tucked 0.6 px up inside the upper part, inset 0.04 px so it nests
# without z-fighting) is bound to hair_side.L / .R (pivot z 25.6, y 0.8) and can sway.
SIDE_PIVOT_Z = 25.6
SIDE_OVERLAP = 0.6
for s in (1, -1):
    outer = "+x" if s > 0 else "-x"
    x0, x1 = (4.00, 4.90) if s > 0 else (-4.90, -4.00)
    side_bone = "hair_side.L" if s > 0 else "hair_side.R"
    for y0, y1, z0 in [(-3.55, -0.85, 24.3), (-0.85, 1.55, 23.4), (1.55, 3.55, 22.2), (3.55, 5.10, 20.8)]:
        # v12 stepped layered profile: narrow top band, flared cheek band, straight lower band
        tx0, tx1 = (4.00, 4.56) if s > 0 else (-4.56, -4.00)
        head_bxs.append(box((tx0, y0, 29.40), (tx1, y1, 32.03), "head", region="hair_flat", faces={
            outer: "hair_slab", "+z": "hair_dark_flat", "-z": "hair_dark_flat"}))
        mx0, mx1 = (4.00, 4.90) if s > 0 else (-4.90, -4.00)
        head_bxs.append(box((mx0, y0, 26.55), (mx1, y1, 29.80), "head", region="hair_flat", faces={
            outer: "hair_slab", "+z": "hair_dark_flat", "-z": "hair_dark_flat"}))
        # lower fixed band (same footprint as before so the swinging layer nests inside)
        head_bxs.append(box((x0, y0, SIDE_PIVOT_Z), (x1, y1, 26.55), "head", region="hair_flat", faces={
            outer: "hair_slab", "+z": "hair_dark_flat", "-z": "hair_dark_flat"}))
        # static inner filler: backs the 0.04 px y-inset of the swinging layer so the seam
        # between adjacent hair layers can never show the background
        fx0, fx1 = (x0 + 0.02, 4.80) if s > 0 else (-4.80, x1 - 0.02)
        head_bxs.append(box((fx0, y0, z0), (fx1, y1, SIDE_PIVOT_Z), "head", region="hair_flat", faces={
            outer: "hair_slab", "+z": "hair_dark_flat", "-z": "hair_dark_flat"}))
        # swinging lower layer (inset 0.04 px in x and y, tucked 0.6 px up inside the upper layer)
        head_bxs.append(box((x0 + 0.04, y0 + 0.04, z0), (x1 - 0.04, y1 - 0.04, SIDE_PIVOT_Z + SIDE_OVERLAP),
                            side_bone, region="hair_flat", faces={
                                outer: "hair_slab", "+z": "hair_dark_flat", "-z": "hair_dark_flat"}))
# v12: curled-out lock tips at the ends of the two trailing side layers (ride hair_side)
for s in (1, -1):
    outer = "+x" if s > 0 else "-x"
    side_bone = "hair_side.L" if s > 0 else "hair_side.R"
    ang = -10 if s > 0 else 10
    for y0, y1, z0, z1, xf0, xf1 in [(1.55, 3.55, 21.95, 23.25, 4.62, 5.02),
                                     (3.55, 5.10, 20.55, 21.95, 4.66, 5.06)]:
        a0, a1 = (xf0, xf1) if s > 0 else (-xf1, -xf0)
        head_bxs.append(box((a0, y0, z0), (a1, y1, z1), side_bone, region="hair_flat", faces={
            outer: "hair_slab", "+z": "hair_dark_flat", "-z": "hair_dark_flat"}, rot=("Y", ang)))
# small ears: warm skin blocks peeking out from the side hair (rosy inner pixel on the outer face)
for s in (1, -1):
    outer = "+x" if s > 0 else "-x"
    ear_side = "ear_side" if s > 0 else {"r": "ear_side", "flip_u": True}
    x0, x1 = (4.58, 5.42) if s > 0 else (-5.42, -4.58)
    head_bxs.append(box((x0, -1.20, 26.60), (x1, 0.80, 28.80), "head", region="ear_flat", faces={
        outer: ear_side, "-y": "ear_flat", "+y": "ear_flat",
        "+z": "ear_flat", "-z": "ear_flat"}))
# long, deep, stepped back hair that can SWAY: every plank is split into rigid segments
# along the hair_back.01 -> .02 -> .03 bone chain (pivots at z 25.4 / 21.4 / 17.6):
#   fixed top   z H1 .. zt          on `head`  (unchanged outer silhouette above z 25.4)
#   segment 01  z H2 .. H1+0.6      on hair_back.01  (tucked 0.6 px up inside the top)
#   segment 02  z zb .. H2+0.6      on hair_back.02  (tucked 0.6 px up inside segment 01)
#   segment 03  z zb .. H3+0.6      on hair_back.03  only for planks reaching below z 17.6
# every lower segment is inset 0.04 px per level (x and y) so it nests inside the piece
# above it: no coplanar faces (no z-fighting) and tiny relative rotations never open a gap.
H1, H2, H3 = 25.4, 21.4, 17.6   # hair_back.01 / .02 / .03 pivot heights (skin px)
H_OV = 0.6                      # overlap tucked into the piece above
H_IN = 0.04                     # extra inset per chain level
BACK_LOCKS = [
    # x0, x1, y0, y1, bottom, top, back-face region, outer side (None = inner plank)
    (-5.32, -3.60, 3.62, 4.95, 19.6, 32.0, "hair_slab", "-x"),
    (3.60, 5.32, 3.62, 4.95, 19.6, 32.0, "hair_slab", "+x"),
    (-3.60, -1.85, 3.86, 5.18, 17.6, 32.0, "hair_long", None),
    (1.85, 3.60, 3.86, 5.18, 17.6, 32.0, "hair_long", None),
    (-1.85, 1.85, 4.04, 5.34, 16.2, 32.0, "hair_back", None),
    (-1.20, 1.20, 4.18, 5.44, 14.8, 32.0, "hair_lock", None),
    (-3.25, -2.10, 4.52, 5.24, 16.9, 24.5, "hair_lock", None),
    (2.10, 3.25, 4.52, 5.24, 16.9, 24.5, "hair_lock", None),
]


def _back_faces(reg_back, outer):
    bf = {"+y": reg_back, "+z": "hair_flat", "-z": "hair_dark_flat"}
    if outer:
        bf[outer] = "hair_slab"
    return bf


for x0, x1, y0, y1, zb, zt, reg_back, outer in BACK_LOCKS:
    # fixed upper part (only when the plank reaches above the first pivot)
    if zt > H1 + 1e-6:
        bf = _back_faces(reg_back, outer)
        if zt < 31.9:      # a plank that ends below the top: its top face is visible
            bf["+z"] = "hair_flat"
        head_bxs.append(box((x0, y0, H1), (x1, y1, zt), "head", region="hair_flat", faces=bf))
    # segment 01 — hair_back.01 (pivot H1)
    z1a = min(zt, H1 + H_OV)
    if z1a > H2 + 1e-6:
        d = H_IN * 1
        head_bxs.append(box((x0 + d, y0 + d, H2), (x1 - d, y1 - d, z1a), "hair_back.01",
                            region="hair_flat", faces=_back_faces(reg_back, outer)))
    # segment 02 — hair_back.02 (pivot H2)
    d = H_IN * 2
    head_bxs.append(box((x0 + d, y0 + d, zb), (x1 - d, y1 - d, H2 + H_OV), "hair_back.02",
                        region="hair_flat", faces=_back_faces(reg_back, outer)))
    # segment 03 — hair_back.03 (pivot H3): only planks whose bottom is below the 3rd pivot
    if zb < H3 - 1e-6:
        d = H_IN * 3
        head_bxs.append(box((x0 + d, y0 + d, zb), (x1 - d, y1 - d, H3 + H_OV), "hair_back.03",
                            region="hair_flat", faces=_back_faces(reg_back, outer)))
make_part("Head", head_bxs, COL_PROTAG, MAT_PROTAG, RIG_PROTAG)

# eyes ------------------------------------------------------------------------
# two separate 2 x 3-px block eyes sitting 0.01-0.08 px proud of the face plane
# (face front y -4.0; the eye boxes span y -4.08 .. -4.01 so they never share a
# plane with the face). `face_front` is plain skin where the eyes used to be
# painted; each block's front face uses the `eye_open` region (2x3, lash reverted:
# full-width 2-px lash line `ll` / ink-black `eye_black` row / `eye_deep` row —
# no highlight baked in); the other faces are flat `eye_dark`.
# Weighted 1.0 to eye.R (x -3..-1) and eye.L (x 1..3). Because each eye bone points
# +Y with roll 0 (identity rest frame) pose-bone scale (1, 1, sz) squashes the block
# down to a thin closed-lid line about z 26.0 (blink sz 0.10) — BLINK ONLY.
# The pure-white highlight is TWO separate 1 x 1-px glint blocks (y -4.09 .. -4.03,
# 0.01 px proud of the dark eyes), front face `eye_glint` (flat eye_light), other
# faces flat `eye_dark`, rigid on `glint.R` / `glint.L` (children of eye.R / eye.L).
# At rest each glint fills the UPPER-LEFT texel of its 2x2 pupil (viewer's left):
#   glint.R  x -3.0 .. -2.0, z 27.0 .. 28.0   (upper-left texel of the right eye)
#   glint.L  x  1.0 ..  2.0, z 27.0 .. 28.0   (upper-left texel of the left eye)
# Sliding the glint bones (location in px, rest frame identity) moves the highlight
# inside the fixed dark eye: +1.0 px in X → the right column (her left), -1.0 px in
# Z → the lower row.
make_part("Eyes", [
    box((-3.0, -4.08, 26.0), (-1.0, -4.01, 29.0), "eye.R", region="eye_dark", faces={"-y": "eye_open"}),
    box((1.0, -4.08, 26.0), (3.0, -4.01, 29.0), "eye.L", region="eye_dark", faces={"-y": "eye_open"}),
    box((-3.0, -4.09, 27.0), (-2.0, -4.03, 28.0), "glint.R", region="eye_dark", faces={"-y": "eye_glint"}),
    box((1.0, -4.09, 27.0), (2.0, -4.03, 28.0), "glint.L", region="eye_dark", faces={"-y": "eye_glint"}),
], COL_PROTAG, MAT_PROTAG, RIG_PROTAG)

# mouth -----------------------------------------------------------------------
# the painted 2-px rose smile (face row 6, columns 3-4 -> x -1..1, z 25..26) is now
# a 3D `Mouth` part of two stacked 2x1-px blocks sitting proud of the face like the
# eyes (`face_front` is plain skin there):
#   1. lip line  box  z 25.00 .. 26.00, front + all faces `mouth_line` (rose), y
#      -4.08 .. -4.01, weighted 1.0 to `head` → the closed smile visible most of the
#      time (pixel-identical to the old painted mouth);
#   2. interior  box  z 25.98 .. 26.00 at REST (just 0.02 px tall, tucked inside the
#      lip line and recessed 0.005 px behind its front face so the bind / T-pose is
#      the closed mouth), front + all faces `mouth_open` (deep rose), weighted 1.0 to
#      the `mouth` bone whose pivot is its bottom edge z 25.98. Opening scales the
#      bone on Z: sz 50.0 stretches the block to ~1 px tall, showing a 1-px deep-rose
#      row right above the lip line → a 2x2 open mouth (deep upper row + rose lower
#      row). Its UVs stretch with it so the deep-rose texel row stays a flat fill.
make_part("Mouth", [
    box((-1.0, -4.08, 25.0), (1.0, -4.01, 26.0), "head", region="mouth_line", faces={"-y": "mouth_line"}),
    box((-1.0, -4.075, 25.98), (1.0, -4.01, 26.0), "mouth", region="mouth_open", faces={"-y": "mouth_open"}),
], COL_PROTAG, MAT_PROTAG, RIG_PROTAG)

# ribbon hair bow at the back of the head (two loops + knot + two short tails)
# placed on the back hair surface so it can never read as ears from the front.
# v11: each loop + its tail is bound to ribbon.L / ribbon.R (pivot at the knot side x ±0.35,
# z 29.8); the centre knot stays rigid on `head`.
make_part("HairBow", [
    box((-2.05, 5.30, 29.00), (-0.35, 6.16, 30.35), "ribbon.R", region="ribbon_loop"),
    box((0.35, 5.30, 29.00), (2.05, 6.16, 30.35), "ribbon.L", region="ribbon_loop"),
    box((-0.35, 5.32, 29.00), (0.35, 6.30, 30.25), "head", region="ribbon_knot"),
    box((-0.65, 5.28, 27.10), (-0.20, 5.76, 29.00), "ribbon.R", region="ribbon_loop"),
    box((0.20, 5.28, 27.10), (0.65, 5.76, 29.00), "ribbon.L", region="ribbon_loop"),
], COL_PROTAG, MAT_PROTAG, RIG_PROTAG)

# torso / cropped loose pale-pink jacket ---------------------------------------
# (cropped at z 14.0 + ribbed hem 13.86-15.26 so the high-waisted shorts and long legs show)
# v11: the jacket body is split into an upper chest box (z 19.0-24.0, rigid on `spine`) and
# left/right lower flaps (z 14.0-19.6, overlapping 0.6 px up inside the upper box and inset
# 0.04 px so nothing is coplanar) bound to jacket_flap.L/.R (pivot z 19.0). The front seam
# runs along the zip-placket edge x = 0.5: right flap keeps pattern cols 0-4 (incl. the zip
# column), left flap cols 5-8, so the zip stays whole and the UVs slice pixel-exactly.
upper_torso = box((-4.5, -2.5, 19.0), (4.5, 2.5, 24.0), "spine", region="jacket_flat", faces={
    "-y": uvsub("jacket_front", 0, 0, 9, 5),
    "+y": uvsub("jacket_back", 0, 0, 9, 5),
    "-x": uvsub("jacket_side", 0, 0, 5, 5),
    "+x": uvsub("jacket_side", 0, 0, 5, 5),
    "+z": "jacket_top", "-z": "jacket_flat"})
jacket_flap_L = box((0.5, -2.46, 14.0), (4.46, 2.46, 19.6), "jacket_flap.L", region="jacket_flat", faces={
    "-y": uvsub("jacket_front", 5, 4, 4, 6),
    "+y": uvsub("jacket_back", 0, 4, 4, 6),
    "+x": uvsub("jacket_side", 0, 4, 5, 6),
    "+z": "jacket_flat", "-z": "jacket_flat"})
jacket_flap_R = box((-4.46, -2.46, 14.0), (0.5, 2.46, 19.6), "jacket_flap.R", region="jacket_flat", faces={
    "-y": uvsub("jacket_front", 0, 4, 5, 6),
    "+y": uvsub("jacket_back", 4, 4, 5, 6),
    "-x": uvsub("jacket_side", 0, 4, 5, 6),
    "+z": "jacket_flat", "-z": "jacket_flat"})
# ribbed hem band: 4 quadrants split along the same x = 0.5 seam and along y = 0; each rides
# its parent jacket_flap (hem.fl/bl under jacket_flap.L, hem.fr/br under jacket_flap.R) and
# adds a small local ripple around its own pivot (z 15.26).
hem_fl = box((0.5, -2.72, 13.86), (4.72, 0.0, 15.26), "hem.fl", region="jacket_flat", faces={
    "-y": uvsub("jacket_hem", 5, 0, 4, 2), "+x": uvsub("jacket_hem", 0, 0, 4, 2),
    "-x": "jacket_flat", "+y": "jacket_flat", "+z": "jacket_flat", "-z": "jacket_flat"})
hem_fr = box((-4.72, -2.72, 13.86), (0.5, 0.0, 15.26), "hem.fr", region="jacket_flat", faces={
    "-y": uvsub("jacket_hem", 0, 0, 5, 2), "-x": uvsub("jacket_hem", 0, 0, 4, 2),
    "+x": "jacket_flat", "+y": "jacket_flat", "+z": "jacket_flat", "-z": "jacket_flat"})
hem_bl = box((0.5, 0.0, 13.86), (4.72, 2.72, 15.26), "hem.bl", region="jacket_flat", faces={
    "+y": uvsub("jacket_hem", 0, 0, 4, 2), "+x": uvsub("jacket_hem", 0, 0, 4, 2),
    "-x": "jacket_flat", "-y": "jacket_flat", "+z": "jacket_flat", "-z": "jacket_flat"})
hem_br = box((-4.72, 0.0, 13.86), (0.5, 2.72, 15.26), "hem.br", region="jacket_flat", faces={
    "+y": uvsub("jacket_hem", 4, 0, 5, 2), "-x": uvsub("jacket_hem", 0, 0, 4, 2),
    "+x": "jacket_flat", "-y": "jacket_flat", "+z": "jacket_flat", "-z": "jacket_flat"})
# hood: a static inset backing (rigid on `spine`) keeps the hood closed, while two outer
# shells bound to hood.L / hood.R (pivot at the top edge z 23.4, x ±1.7) can flap softly.
hood_backing = box((-3.36, 2.24, 19.42), (3.36, 3.66, 23.38), "spine", region="hood", faces={
    "-y": "jacket_flat", "+z": "jacket_flat", "-z": "jacket_flat"})
hood_L = box((0.0, 2.20, 19.40), (3.40, 3.70, 23.40), "hood.L", region="jacket_flat", faces={
    "+y": uvsub("hood", 0, 0, 4, 4), "+x": uvsub("hood", 0, 0, 3, 4),
    "-x": "jacket_flat", "-y": "jacket_flat", "+z": "jacket_flat", "-z": "jacket_flat"})
hood_R = box((-3.40, 2.20, 19.40), (0.0, 3.70, 23.40), "hood.R", region="jacket_flat", faces={
    "+y": uvsub("hood", 4, 0, 3, 4), "-x": uvsub("hood", 4, 0, 3, 4),
    "+x": "jacket_flat", "-y": "jacket_flat", "+z": "jacket_flat", "-z": "jacket_flat"})
make_part("Torso", [
    upper_torso, jacket_flap_L, jacket_flap_R,
    hem_fl, hem_fr, hem_bl, hem_br,
    hood_backing, hood_L, hood_R,
], COL_PROTAG, MAT_PROTAG, RIG_PROTAG)

# pastel denim shorts: static boxy TWO-LEG shorts, every box rigidly weighted to
# `hips` (no thigh weights, so shorts and pelvis move as one rigid piece and the
# thigh boxes simply pivot inside the static leg boxes, coming out of the closed
# bottom faces — nothing can swing through the jacket).
# History: (1) thigh-weighted leg tubes clipped through the jacket and showed bare
# skin through the 0.84-px crotch slot; (2) one continuous hips-bound block fixed
# that but read as a SKIRT from front/back (no leg split). This version keeps the
# static `hips` binding and restores two separate legs + a centre split:
#   yoke      x +-4.55, y +-3.25, z 12.70-14.70  (front `shorts_leg` w/ fly seam,
#             back/sides/top/bottom `shorts_side`)
#   leg L/R   x +-[0.25, 4.50], y +-3.20, z 11.35-12.70  (abuts the yoke bottom,
#             0.05 px inset from the yoke so the yoke reads as a layer above;
#             outer faces `shorts_side`, inner faces `shorts_flat`)
#   cuff L/R  x +-[0.22, 4.67], y +-3.35, z 11.10-11.80  (pale rolled hem per leg,
#             0.70 px tall, protrudes past the leg; inner face `shorts_flat`)
#   gusset    x +-0.26, y +-2.30, z 10.95-12.70  (`shorts_flat`, recessed 0.90 px
#             behind the leg fronts; backs the 0.44-0.50 px centre split from hem
#             to yoke so the crotch can never be seen through or looked up into)
# Fit proof for the swing extremes (Walk/Run max thigh rotation -23 deg forward /
# +24 deg back about the hip pivot z 13.4; thigh box x 0.30-3.80, y +-2, z 6.0-13.4):
#   at the cuff bottom z 11.10 the thigh reaches y -3.15 / +3.21  (cuff +-3.35)
#   at the cuff top    z 11.80                 -2.85 / +2.90  (leg +-3.20)
#   at the yoke bottom z 12.70                 -2.50 / +2.50  (yoke +-3.25)
#   top corners stay below z 14.21 with |y| <= 1.83 (inside the yoke); x stays in
#   0.30-3.80, clear of the leg inner wall 0.25 and outer wall 4.50.
# -> the thighs only ever exit through the closed cuff/leg bottom faces and never
#    cross a shorts face. Silhouette 9.1 wide x 6.5 deep (cuff 9.34 x 6.7): narrower
#    than the jacket hem (9.44) and only 0.53 px deeper front/back, so the ribbed
#    hem wraps over the waist.
shorts_yoke = box((-4.55, -3.25, 12.70), (4.55, 3.25, 14.70), "hips", region="shorts_side", faces={
    "-y": "shorts_leg"})
shorts_leg_L = box((0.25, -3.20, 11.35), (4.50, 3.20, 12.70), "hips", region="shorts_side", faces={
    "-x": "shorts_flat"})
shorts_leg_R = box((-4.50, -3.20, 11.35), (-0.25, 3.20, 12.70), "hips", region="shorts_side", faces={
    "+x": "shorts_flat"})
shorts_cuff_L = box((0.22, -3.35, 11.10), (4.67, 3.35, 11.80), "hips", region="shorts_cuff", faces={
    "-x": "shorts_flat"})
shorts_cuff_R = box((-4.67, -3.35, 11.10), (-0.22, 3.35, 11.80), "hips", region="shorts_cuff", faces={
    "+x": "shorts_flat"})
shorts_gusset = box((-0.26, -2.30, 10.95), (0.26, 2.30, 12.70), "hips", region="shorts_flat")
make_part("Shorts", [shorts_yoke, shorts_leg_L, shorts_leg_R, shorts_cuff_L, shorts_cuff_R, shorts_gusset],
          COL_PROTAG, MAT_PROTAG, RIG_PROTAG)

# scarf ------------------------------------------------------------------------
scarf_bxs = []
# neck wrap (puffy square loop)
scarf_bxs.append(box((-4.62, -3.45, 22.45), (4.62, -2.15, 24.62), "chest", region="scarf_wrap_front", faces={
    "+y": "scarf_wrap_front", "-x": "scarf_wrap_side", "+x": "scarf_wrap_side", "+z": "scarf_top", "-z": "scarf_dark"}))
scarf_bxs.append(box((-4.62, 2.15, 22.55), (4.62, 3.55, 24.85), "chest", region="scarf_wrap_back", faces={
    "-y": "scarf_wrap_back", "-x": "scarf_wrap_side", "+x": "scarf_wrap_side", "+z": "scarf_top", "-z": "scarf_dark"}))
scarf_bxs.append(box((3.45, -2.15, 22.5), (4.62, 2.15, 24.70), "chest", region="scarf_wrap_side", faces={
    "+z": "scarf_top", "-z": "scarf_dark"}))
scarf_bxs.append(box((-4.62, -2.15, 22.5), (-3.45, 2.15, 24.70), "chest", region="scarf_wrap_side", faces={
    "+z": "scarf_top", "-z": "scarf_dark"}))
# front hanging end: 5 shorter stepped block folds ending just below the cropped hem
front_tail = [
    ("scarf_front.01", (-3.75, -3.68, 21.9), (-0.75, -2.55, 23.2), "scarf_tail"),
    ("scarf_front.02", (-3.55, -3.88, 19.9), (-0.55, -2.65, 22.3), "scarf_tail"),
    ("scarf_front.03", (-3.85, -4.08, 17.9), (-0.85, -2.80, 20.3), "scarf_tail"),
    ("scarf_front.04", (-3.75, -4.26, 15.9), (-0.75, -2.95, 18.3), "scarf_tail"),
    ("scarf_front.05", (-3.90, -4.42, 13.7), (-0.90, -3.10, 16.3), "scarf_tip"),
]
for wt, mn, mx, reg in front_tail:
    scarf_bxs.append(box(mn, mx, wt, region="scarf_side", faces={
        "-y": reg, "+y": reg, "+z": "scarf_top", "-z": "scarf_dark"}))
# back hanging end: shorter than front, 4 stepped folds tucked UNDER the thick back hair
# (the old 3 blocks sat on top of the hair at y 4.20-5.95, outside the hair's outer face
#  y 5.18-5.44, which read as the scarf lying over the hair). Now every fold sits in
#  front of the hair's inner faces (3.62-4.18) and far inside its outer face, so the
#  hair hangs over the scarf; the folds lean in against the jacket back (y 2.5) / shorts
#  back (y 3.25) as they descend, and only the lower folds peek out below the stepped
#  hair tips (hair ends at z 17.6 over x 1.85-3.60, z 16.2 over x +-1.85, z 14.8 over
#  x +-1.20). Top fold tucks under the back neck wrap (wrap back y 2.15-3.55).
back_tail = [
    ("scarf_back.01", (0.55, 3.48, 19.7), (3.25, 3.96, 23.4), "scarf_tail"),
    ("scarf_back.02", (0.40, 3.30, 16.6), (3.10, 3.82, 20.1), "scarf_tail"),
    ("scarf_back.03", (0.55, 3.14, 14.7), (3.20, 3.68, 17.0), "scarf_tail"),
    ("scarf_back.03", (0.75, 3.02, 13.2), (2.85, 3.56, 15.0), "scarf_tip"),
]
for wt, mn, mx, reg in back_tail:
    scarf_bxs.append(box(mn, mx, wt, region="scarf_side", faces={
        "-y": reg, "+y": reg, "+z": "scarf_top", "-z": "scarf_dark"}))
make_part("Scarf", scarf_bxs, COL_PROTAG, MAT_PROTAG, RIG_PROTAG)

# arms (slimmer sleeves + smaller blush block hands) -------------------------------
upper_L = [box((4.3, -1.90, 20.10), (9.4, 1.90, 23.90), "upper_arm.L", region="sleeve_upper", faces={
    "+x": "jacket_flat", "-x": "jacket_flat"})]
fore_L = [
    box((9.3, -1.90, 20.10), (13.9, 1.90, 23.90), "forearm.L", region="sleeve_fore", faces={
        "+x": "jacket_flat", "-x": "jacket_flat"}),
    box((13.9, -2.15, 19.85), (14.65, 2.15, 24.15), "cuff.L", region="cuff"),
    box((14.6, -1.45, 20.55), (16.4, 1.45, 23.45), "hand.L", region="hand"),
]
make_part("UpperArm_L", upper_L, COL_PROTAG, MAT_PROTAG, RIG_PROTAG)
make_part("UpperArm_R", mirror_boxes(upper_L), COL_PROTAG, MAT_PROTAG, RIG_PROTAG)
make_part("Forearm_L", fore_L, COL_PROTAG, MAT_PROTAG, RIG_PROTAG)
make_part("Forearm_R", mirror_boxes(fore_L), COL_PROTAG, MAT_PROTAG, RIG_PROTAG)

# legs (fair warm skin tone, clear gap; the thigh boxes rotate about the hip joint
# inside the static boxy shorts, which cover them down to z 11.10; shin extends into
# the foot collar to hide ankle gaps)
thigh_L = [box((0.30, -2, 6.0), (3.80, 2, 13.4), "thigh.L", region="leg_skin")]
lower_L = [
    box((0.50, -2, 1.6), (3.60, 2, 6.0), "shin.L", region="leg_skin"),
    # chunky block sneaker: the shoe itself is the whole foot volume (no bare skin foot
    # block). Platform sole (cream midsole + tread edge) -> low toe box with a cream
    # rubber toe cap -> tall quarter/heel body (pink tongue in front, pink heel tab at
    # the back) -> lighter padded collar rim around the ankle, with the shin running
    # 1.2 px down inside it so ankle rotations never open a gap.
    box((0.20, -3.64, 0.0), (3.92, 2.54, 0.62), "foot.L", region="shoe_sole"),
    box((0.32, -3.46, 0.56), (3.80, -1.50, 1.54), "foot.L", region="shoe"),
    box((0.28, -3.58, 0.56), (3.84, -2.52, 1.62), "foot.L", region="shoe_toe"),
    box((0.32, -2.08, 0.56), (3.80, 2.42, 2.58), "foot.L", region="shoe", faces={
        "-y": "shoe_tongue", "+y": "shoe_heel"}),
    box((0.26, -2.16, 2.44), (3.86, 2.50, 2.80), "foot.L", region="shoe_collar"),
]
make_part("Thigh_L", thigh_L, COL_PROTAG, MAT_PROTAG, RIG_PROTAG)
make_part("Thigh_R", mirror_boxes(thigh_L), COL_PROTAG, MAT_PROTAG, RIG_PROTAG)
make_part("LowerLeg_L", lower_L, COL_PROTAG, MAT_PROTAG, RIG_PROTAG)
make_part("LowerLeg_R", mirror_boxes(lower_L), COL_PROTAG, MAT_PROTAG, RIG_PROTAG)

# cute tan band-aid stuck diagonally on the front of the left lower leg (below the knee)
make_part("Bandage_L", [
    box((0.75, -2.16, 3.90), (3.45, -1.99, 4.86), "shin.L", region="bandage_strip",
        rot=("Y", -24.0)),
    box((1.57, -2.24, 3.86), (2.63, -2.08, 4.90), "shin.L", region="bandage_pad",
        rot=("Y", -24.0)),
], COL_PROTAG, MAT_PROTAG, RIG_PROTAG)

# ----------------------------------------------------------------------------
# NPC base geometry (untextured gray, all faces UV-mapped to a clean 3x2 grid)
# ----------------------------------------------------------------------------
def all_faces_uvgrid():
    return {fk: ("uvgrid", fk) for fk in FACE_KEYS}


npc_parts = {}
npc_parts["NPC_Head"] = [box((-4, -4, 24), (4, 4, 32), "head", faces=all_faces_uvgrid())]
npc_parts["NPC_Torso"] = [box((-4, -2, 12), (4, 2, 24), "spine", faces=all_faces_uvgrid())]
for sfx, s in (("L", 1), ("R", -1)):
    def m(b):
        return mirror_box(b) if s < 0 else b

    npc_parts[f"NPC_UpperArm_{sfx}"] = [m(box((4.0, -2.0, 20.0), (10.2, 2.0, 24.0), f"upper_arm.{sfx}", faces=all_faces_uvgrid()))]
    npc_parts[f"NPC_Forearm_{sfx}"] = [
        m(box((10.2, -2.0, 20.0), (15.0, 2.0, 24.0), f"forearm.{sfx}", faces=all_faces_uvgrid())),
        m(box((15.0, -1.6, 20.4), (16.4, 1.6, 23.6), f"hand.{sfx}", faces=all_faces_uvgrid())),
    ]
    npc_parts[f"NPC_Thigh_{sfx}"] = [m(box((0.08, -2.0, 6.0), (4.0, 2.0, 12.0), f"thigh.{sfx}", faces=all_faces_uvgrid()))]
    npc_parts[f"NPC_LowerLeg_{sfx}"] = [
        m(box((0.08, -2.0, 2.4), (4.0, 2.0, 6.0), f"shin.{sfx}", faces=all_faces_uvgrid())),
        m(box((0.08, -3.1, 0.0), (4.0, 2.3, 2.5), f"foot.{sfx}", faces=all_faces_uvgrid())),
        m(box((0.00, -3.25, 0.0), (4.08, 2.40, 1.10), f"foot.{sfx}", faces=all_faces_uvgrid())),
    ]
for pname, pbxs in npc_parts.items():
    make_part(pname, pbxs, COL_NPC, MAT_NPC, RIG_NPC)

# ----------------------------------------------------------------------------
# Usage manifest (which mesh face uses which atlas region)
# ----------------------------------------------------------------------------
with open(os.path.join(SIYI_TEXTURES, "skin_usage.json"), "w", encoding="utf-8") as f:
    json.dump({
        "note": "思艺 (protagonist) mesh face -> skin atlas region. 路人 (NPC base) has no texture (uvgrid only).",
        "unit_m_per_px": U,
        "objects": USAGE,
    }, f, indent=2)

# ----------------------------------------------------------------------------
# Actions (poses)
# ----------------------------------------------------------------------------
def _protag_cloth_rots(bone, action, p):
    """v11: small armature-axis rotations (degrees) for 思艺's 16 cloth/accessory bones
    at phase p (0..2π over the loop). Idle/Wave drift < Walk swing < Run flutter/trail."""
    s, c = math.sin(p), math.cos(p)
    side = 1.0 if bone.endswith((".L", ".l")) else -1.0
    s2 = math.sin(p + 0.9 * side)   # slight left/right lag
    if bone.startswith("hair_bangs."):
        if action == "Run":
            return [("X", 3.2 + 1.2 * s2), ("Y", 0.8 * side * s)]
        if action == "Walk":
            return [("X", 0.8 + 1.1 * s2), ("Y", 0.8 * side * s)]
        amp = 0.6 if action == "Idle" else 0.65
        return [("X", amp * s2), ("Y", 0.5 * amp * side * s)]
    if bone.startswith("hair_side."):
        if action == "Run":
            return [("X", 4.6 + 1.3 * s2), ("Y", 1.6 * side * c)]
        if action == "Walk":
            return [("X", 1.1 + 1.7 * s2), ("Y", 1.8 * side * s)]
        amp = 0.85 if action == "Idle" else 0.9
        return [("X", amp * s2), ("Y", 0.65 * amp * side * s)]
    if bone.startswith("ribbon."):
        if action == "Run":
            return [("X", 3.0 + 5.2 * s2), ("Y", 2.0 * side * c)]
        if action == "Walk":
            return [("X", 2.8 * s2), ("Y", 1.5 * side * s)]
        amp = 0.9 if action == "Idle" else 1.1
        return [("X", amp * s2), ("Y", amp * 0.6 * side * s)]
    if bone.startswith("cuff."):
        k = {"Idle": 0.6, "Walk": 2.4, "Run": 3.6, "Wave": 1.0}[action]
        return [("X", k * s2), ("Y", 0.3 * k * c * side)]
    if bone.startswith("jacket_flap."):
        # both flaps share the exact same X/Y key so the x = 0.5 placket seam stays closed
        sf = math.sin(p + 0.35)
        if action == "Run":
            return [("X", 6.4 + 2.4 * sf), ("Y", 1.2 * s)]
        if action == "Walk":
            return [("X", 2.6 * sf), ("Y", 0.9 * s)]
        amp = 0.9 if action == "Idle" else 1.0
        return [("X", amp * sf), ("Y", 0.6 * amp * s)]
    if bone.startswith("hem."):
        front = 1.0 if bone[4] == "f" else -1.0
        if action == "Run":
            kx, ky = 4.0, 3.0
        elif action == "Walk":
            kx, ky = 2.6, 1.8
        elif action == "Idle":
            kx, ky = 0.9, 0.8
        else:
            kx, ky = 1.0, 0.9
        return [("X", front * kx * math.sin(p + (0.35 if side > 0 else 0.0))),
                ("Y", side * ky * s)]
    if bone.startswith("hood."):
        if action == "Run":
            return [("X", 4.0 + 2.2 * s2), ("Y", 0.8 * side * s)]
        if action == "Walk":
            return [("X", 1.6 * s2), ("Y", 0.6 * side * s)]
        amp = 0.5 if action == "Idle" else 0.55
        return [("X", amp * s2), ("Y", 0.35 * side * s)]
    return []


def build_protag_actions_v11(rig):
    """Delete and rebuild 思艺's four actions: same pose/track definitions as poses.py
    (protagonist RIG_FIT, scarf/hair keys, blink + glint tracks), but every v11
    cloth/accessory bone in PROTAG_MOTION_BONES is skipped by the main key pass and then
    keyed on every main keyframe with _protag_cloth_rots (rotation_quaternion + location)."""
    import poses

    for nm in ("Idle", "Walk", "Run", "Wave"):
        act = bpy.data.actions.get(nm)
        if act is not None:
            bpy.data.actions.remove(act)
    if rig.animation_data is not None:
        rig.animation_data_clear()
    rig.animation_data_create()
    fit = poses.RIG_FIT[""]
    defs = {
        "Idle": ("Idle", poses.idle_def()),
        "Walk": ("Walk", poses.walk_def(fit["walk_contact"])),
        "Run": ("Run", poses.run_def(fit["run_contact"], fit["run_flight"])),
        "Wave": ("Wave", poses.wave_def()),
    }
    skip = tuple(poses.FACE_BONES) + tuple(PROTAG_MOTION_BONES)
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
            print("[build] action slot:", aname, e)
        p0, p1 = frames[0], frames[-1]
        last_q = {}
        for bn in PROTAG_MOTION_BONES:
            pb = rig.pose.bones[bn]
            pb.rotation_mode = "QUATERNION"
            for f in frames:
                p = 2.0 * math.pi * (f - p0) / max(1, (p1 - p0))
                poses.set_bone_rot(pb, _protag_cloth_rots(bn, key, p))
                q = pb.rotation_quaternion.copy()
                if bn in last_q and q.dot(last_q[bn]) < 0:
                    q.negate()
                    pb.rotation_quaternion = q
                last_q[bn] = q
                pb.location = (0.0, 0.0, 0.0)
                pb.keyframe_insert("rotation_quaternion", frame=f)
                pb.keyframe_insert("location", frame=f)
        for bn in PROTAG_MOTION_BONES:
            pb = rig.pose.bones[bn]
            pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
            pb.location = (0.0, 0.0, 0.0)
        ad.action = None
        poses.reset_pose(rig)
    return built


def action_fcurve_count(act):
    return sum(len(cb.fcurves) for layer in act.layers for strip in layer.strips for cb in strip.channelbags)


try:
    import poses
    poses.build_all_actions(RIG_PROTAG, RIG_NPC)
    build_protag_actions_v11(RIG_PROTAG)
    print("[build] actions:", [(a.name, action_fcurve_count(a)) for a in bpy.data.actions])
except Exception as e:
    print("[build] ACTION BUILD FAILED:", repr(e))
    raise

# reset both rigs to rest T-pose
for rig in (RIG_PROTAG, RIG_NPC):
    if rig.animation_data:
        rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)

# ----------------------------------------------------------------------------
# Studio + save
# ----------------------------------------------------------------------------
setup_render(scene, 960, 1200, 96)
studio = setup_studio(scene)
print("[build] engine:", scene.render.engine, "TAA samples:", scene.eevee.taa_render_samples)

# Viewport-friendly defaults for the saved file: both characters share the same origin
# and overlap exactly, so the NPC base is disabled in the viewport (it still renders and
# exports normally; click the eye icon on "NPC_Base" in the outliner to show it).
# The soft contact-shadow floor plane is likewise hidden in viewports only.
COL_NPC.hide_viewport = True
studio["floor"].hide_viewport = True

bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=MASTER_TMP)
print("[build] temp build file:", MASTER_TMP)
print("[build] objects:", len(bpy.data.objects), "meshes:", len(bpy.data.meshes), "bones protag:", len(RIG_PROTAG.data.bones), "npc:", len(RIG_NPC.data.bones))


# ----------------------------------------------------------------------------
# Standalone per-character scenes: 角色/思艺/思艺.blend and 角色/路人/路人.blend
# (the throw-away temp file is removed afterwards; no master scene is kept)
# ----------------------------------------------------------------------------
def save_standalone(path, keep_coll, drop_coll, keep_action):
    """Open the temp scene, strip the other character, save a self-contained copy."""
    bpy.ops.wm.open_mainfile(filepath=MASTER_TMP)
    for c in bpy.data.collections:
        c.hide_viewport = False
    for o in bpy.data.objects:
        o.hide_viewport = False
    keep = bpy.data.collections[keep_coll]
    drop = bpy.data.collections[drop_coll]
    for ob in list(drop.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.collections.remove(drop)
    for act in list(bpy.data.actions):
        if not keep_action(act.name):
            bpy.data.actions.remove(act)
    keep.hide_viewport = False
    bpy.data.objects["Floor_SoftShadow"].hide_viewport = True  # viewport-only, same as the master
    try:
        bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    except Exception as e:
        print("[build] orphan purge skipped:", e)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    n_obj = len(keep.objects)
    n_act = len(bpy.data.actions)
    n_mat = sorted(m.name for m in bpy.data.materials if m.users)
    n_img = [i.name for i in bpy.data.images if i.users]
    print(f"[build] saved {path}  objects={n_obj} actions={n_act} materials={n_mat} images={n_img}")


save_standalone(SIYI_BLEND, "Protagonist", "NPC_Base", lambda n: not n.startswith("NPC_"))
save_standalone(LUREN_BLEND, "NPC_Base", "Protagonist", lambda n: n.startswith("NPC_"))
try:
    os.remove(MASTER_TMP)
except OSError as e:
    print("[build] temp cleanup skipped:", e)
print("[build] done")

