"""Shared building blocks for the 高一（3）班 voxel classroom (粉彩体素教室).

Everything is measured in "skin pixels" (1 px = 0.05625 m = U), matching the 思艺 / 路人
character standard (32 px = 1.80 m).  The kit provides:
  * flat / textured material registries (Principled BSDF, sRGB->linear)
  * MeshBuilder: many axis-aligned (optionally rotated) boxes per object, multi-material,
    optional rigid vertex-group weights for armature-bound person parts
  * textured_plane(): single-quad pixel-art planes for screen / boards / posters
  * voxel person builder: 20-bone core rig + Head / Torso / Arms / Legs parts
    (students: polo / hoodie / cardigan + 7 hairstyles; teacher: bun + glasses + long skirt)
  * pose helpers: seated_pose() / teacher_wave_pose()
"""
import math
import os

import bpy
from mathutils import Matrix, Vector

import poses

U = 0.05625
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
# NOTE (v9): the old 教室/ folder was split into the 物品/ library and removed.  tmat() reads its
# PNGs from TEX_DIR, so build_items.py sets K.TEX_DIR = 物品/<物品名>/textures per item before
# calling tmat(); the default below is only a harmless placeholder for other users of the kit.
TEX_DIR = os.path.join(ROOT, "物品")

FACE_KEYS = ["-y", "+y", "-x", "+x", "+z", "-z"]
FACE_VERTS = {
    "-y": [0, 1, 5, 4],   # front  (characters face -Y)
    "+y": [3, 2, 6, 7],   # back
    "-x": [2, 0, 4, 6],   # character's right side
    "+x": [1, 3, 7, 5],   # character's left side
    "+z": [4, 5, 7, 6],   # top
    "-z": [0, 2, 3, 1],   # bottom
}

# ----------------------------------------------------------------------------
# Colour helpers
# ----------------------------------------------------------------------------
def hex2lin(hexstr):
    h = hexstr.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def mix_hex(a, b, t):
    a = a.lstrip("#"); b = b.lstrip("#")
    ca = [int(a[i:i + 2], 16) for i in (0, 2, 4)]
    cb = [int(b[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{int(round(ca[i] + (cb[i] - ca[i]) * t)):02X}" for i in range(3))


def lighten(h, t=0.15):
    return mix_hex(h, "#FFFFFF", t)


def darken(h, t=0.15):
    return mix_hex(h, "#000000", t)


# ----------------------------------------------------------------------------
# Materials (flat colours cached by hex; textured mats cached by key)
# ----------------------------------------------------------------------------
_MATS = {}
_TEXMATS = {}


def cmat(hexcol, rough=0.82, spec=0.16, metallic=0.0, name=None):
    """Flat-colour Principled material, cached per (hex, rough, spec, metallic)."""
    key = (hexcol.upper(), round(rough, 2), round(spec, 2), round(metallic, 2))
    if key in _MATS:
        return _MATS[key]
    col = hex2lin(hexcol)
    mat = bpy.data.materials.new(name or ("CL_" + hexcol.lstrip("#").upper()))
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


def emat(hexcol, strength=3.0, name=None):
    """Emissive flat material (lamp panels, fairy lights, frosted door pane)."""
    key = ("EM", hexcol.upper(), round(strength, 2))
    if key in _MATS:
        return _MATS[key]
    col = hex2lin(hexcol)
    mat = bpy.data.materials.new(name or ("CL_EM_" + hexcol.lstrip("#").upper()))
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*col, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.6
    bsdf.inputs["Specular IOR Level"].default_value = 0.1
    bsdf.inputs["Emission Color"].default_value = (*col, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    mat.diffuse_color = (*col, 1.0)
    _MATS[key] = mat
    return mat


def tmat(key, png, emit=0.0, rough=0.7, spec=0.15, repeat=False):
    """Textured Principled material (nearest-neighbour crisp pixels, packed PNG)."""
    if key in _TEXMATS:
        return _TEXMATS[key]
    mat = bpy.data.materials.new("CL_TEX_" + key)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    path = os.path.join(TEX_DIR, png)
    img = bpy.data.images.load(path)
    img.name = "CL_" + png
    img.colorspace_settings.name = "sRGB"
    img.pack()
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = "Closest"
    tex.extension = "REPEAT" if repeat else "EXTEND"
    tex.location = (-360, 220)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Specular IOR Level"].default_value = spec
    bsdf.inputs["Metallic"].default_value = 0.0
    if emit > 0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit
    mat["image"] = png
    _TEXMATS[key] = mat
    return mat


# ----------------------------------------------------------------------------
# MeshBuilder
# ----------------------------------------------------------------------------
class MeshBuilder:
    """Accumulates boxes into a single mesh with multiple flat materials."""

    def __init__(self, name):
        self.name = name
        self.verts = []
        self.faces = []
        self.fmats = []
        self.vweights = []
        self.mats = []

    def _mi(self, mat):
        if mat is None:
            return 0
        for i, m in enumerate(self.mats):
            if m == mat:
                return i
        self.mats.append(mat)
        return len(self.mats) - 1

    def box(self, mn, mx, mat, weight=None, faces=None, rot=None):
        mn = Vector(mn); mx = Vector(mx)
        for i in range(3):
            assert mx[i] > mn[i], (self.name, mn[:], mx[:])
        ctr = (mn + mx) * 0.5
        rmat = Matrix.Rotation(math.radians(rot[1]), 3, rot[0].upper()) if rot else None
        base = len(self.verts)
        for i in range(8):
            v = Vector((mx.x if i & 1 else mn.x, mx.y if i & 2 else mn.y, mx.z if i & 4 else mn.z))
            if rmat is not None:
                v = rmat @ (v - ctr) + ctr
            self.verts.append(tuple(v * U))
            self.vweights.append(weight)
        for fk in FACE_KEYS:
            m = (faces or {}).get(fk, mat)
            self.faces.append(tuple(base + i for i in FACE_VERTS[fk]))
            self.fmats.append(self._mi(m))

    def build(self, coll, rig=None):
        mesh = bpy.data.meshes.new(self.name + "_mesh")
        mesh.from_pydata(self.verts, [], self.faces)
        mesh.update()
        for mat in self.mats:
            mesh.materials.append(mat)
        for p, mi in zip(mesh.polygons, self.fmats):
            p.material_index = mi
            p.use_smooth = False
        obj = bpy.data.objects.new(self.name, mesh)
        coll.objects.link(obj)
        if rig is not None:
            groups = {}
            for vi, w in enumerate(self.vweights):
                if w:
                    assert w in rig.pose.bones, f"{self.name}: weight bone {w!r} not in {rig.name}"
                    groups.setdefault(w, []).append(vi)
            for bone, idxs in groups.items():
                vg = obj.vertex_groups.new(name=bone)
                vg.add(idxs, 1.0, "REPLACE")
            obj.parent = rig
            mod = obj.modifiers.new("Armature", "ARMATURE")
            mod.object = rig
            mod.use_vertex_groups = True
            mod.use_bone_envelopes = False
        return obj


def textured_plane(name, facing, center, w, h, mat, coll, uv_repeat=(1.0, 1.0)):
    """Single-quad textured plane in px coords. center/w/h are in px; facing = normal direction."""
    cx, cy, cz = center
    if facing == "+Y":
        pts = [(cx + w / 2, cy, cz - h / 2), (cx - w / 2, cy, cz - h / 2), (cx - w / 2, cy, cz + h / 2), (cx + w / 2, cy, cz + h / 2)]
    elif facing == "-Y":
        pts = [(cx - w / 2, cy, cz - h / 2), (cx + w / 2, cy, cz - h / 2), (cx + w / 2, cy, cz + h / 2), (cx - w / 2, cy, cz + h / 2)]
    elif facing == "+X":
        pts = [(cx, cy - w / 2, cz - h / 2), (cx, cy + w / 2, cz - h / 2), (cx, cy + w / 2, cz + h / 2), (cx, cy - w / 2, cz + h / 2)]
    elif facing == "-X":
        pts = [(cx, cy + w / 2, cz - h / 2), (cx, cy - w / 2, cz - h / 2), (cx, cy - w / 2, cz + h / 2), (cx, cy + w / 2, cz + h / 2)]
    elif facing == "+Z":
        pts = [(cx - w / 2, cy - h / 2, cz), (cx + w / 2, cy - h / 2, cz), (cx + w / 2, cy + h / 2, cz), (cx - w / 2, cy + h / 2, cz)]
    else:
        raise ValueError(facing)
    verts = [tuple(Vector(p) * U) for p in pts]
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    mesh.update()
    uv = mesh.uv_layers.new(name="UVMap")
    ru, rv = uv_repeat
    for li, (u, v) in enumerate([(0, 0), (ru, 0), (ru, rv), (0, rv)]):
        uv.data[li].uv = (u, v)
    mesh.materials.append(mat)
    mesh.polygons[0].use_smooth = False
    obj = bpy.data.objects.new(name, mesh)
    coll.objects.link(obj)
    return obj


# ----------------------------------------------------------------------------
# Rig (same 20-bone core skeleton as 路人 / 思艺)
# ----------------------------------------------------------------------------
CORE_BONES = [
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


def make_rig(name, coll, with_scarf=False):
    arm = bpy.data.armatures.new("RIGDATA_" + name)
    rig = bpy.data.objects.new(name, arm)
    coll.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    ebs = arm.edit_bones
    created = {}
    for bn, head, tail, parent, connect in CORE_BONES:
        eb = ebs.new(bn)
        eb.head = Vector(head) * U
        eb.tail = Vector(tail) * U
        eb.roll = 0.0
        if parent:
            eb.parent = created[parent]
            eb.use_connect = connect
        created[bn] = eb
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.select_set(False)
    return rig


# ----------------------------------------------------------------------------
# Voxel person (students / teacher)
# ----------------------------------------------------------------------------
def _mx(s, a, b):
    """Return (min_x, max_x) for a mirrored x-range [a,b] on side s (+1 left, -1 right)."""
    if s > 0:
        return a, b
    return -b, -a


def add_hair(B, style, hair, hi, accent):
    H = "head"
    # common top cap + shine
    B.add("Head", (-4.4, -4.35, 32.0), (4.4, 4.45, 33.05), hair, H)
    B.add("Head", (-2.1, -4.47, 32.42), (2.1, -4.33, 32.9), hi, H)
    if style == "short":
        B.add("Head", (-4.35, 3.35, 24.8), (4.35, 4.45, 32.2), hair, H)
        for s in (1, -1):
            x0, x1 = _mx(s, 4.0, 4.45)
            B.add("Head", (x0, -2.3, 26.6), (x1, 3.6, 32.2), hair, H)
            x0, x1 = _mx(s, 3.55, 4.4)
            B.add("Head", (x0, -4.45, 28.6), (x1, -3.8, 30.4), hair, H)
        B.add("Head", (-4.35, -4.5, 30.2), (4.35, -3.95, 32.3), hair, H)
        for x0, x1, z0 in [(-3.3, -2.3, 29.35), (-0.9, 0.1, 29.55), (1.6, 2.7, 29.25)]:
            B.add("Head", (x0, -4.58, z0), (x1, -4.4, 30.4), hair, H)
    elif style == "buzz":
        B.add("Head", (-4.25, -4.2, 32.0), (4.25, 4.3, 32.55), hair, H)
        B.add("Head", (-4.25, 3.9, 29.2), (4.25, 4.38, 32.2), hair, H)
        for s in (1, -1):
            x0, x1 = _mx(s, 4.02, 4.32)
            B.add("Head", (x0, -1.6, 29.6), (x1, 3.95, 32.2), hair, H)
    elif style in ("bob", "ponytail", "twin_tails", "buns", "teacher"):
        B.add("Head", (-4.45, 3.2, 24.4), (4.45, 4.55, 32.2), hair, H)
        for s in (1, -1):
            x0, x1 = _mx(s, 4.0, 4.55)
            zlo = 25.0 if style in ("ponytail", "twin_tails", "buns") else 24.0
            B.add("Head", (x0, -2.4, zlo), (x1, 4.4, 32.2), hair, H)
            x0, x1 = _mx(s, 3.2, 4.5)
            B.add("Head", (x0, -4.45, 26.6 if style == "bob" else 27.4), (x1, -3.75, 30.0), hair, H)
        B.add("Head", (-4.4, -4.55, 29.7), (4.4, -3.95, 32.3), hair, H)
        for x0, x1, z0 in [(-3.2, -2.2, 29.0), (0.2, 1.2, 29.1), (2.4, 3.4, 28.9)]:
            B.add("Head", (x0, -4.62, z0), (x1, -4.42, 29.9), hair, H)
        if style == "ponytail":
            B.add("Head", (-1.35, 4.35, 22.6), (1.35, 6.05, 30.3), hair, H)
            B.add("Head", (-0.9, 4.7, 21.2), (0.9, 5.8, 23.2), hair, H)
            B.add("Head", (-1.6, 4.3, 29.3), (1.6, 5.1, 30.4), accent, H)
        elif style == "twin_tails":
            for s in (1, -1):
                x0, x1 = _mx(s, 2.5, 3.9)
                B.add("Head", (x0, 4.0, 21.0), (x1, 5.4, 29.9), hair, H)
                x0, x1 = _mx(s, 2.7, 3.6)
                B.add("Head", (x0, 4.3, 19.6), (x1, 5.2, 21.4), hair, H)
                x0, x1 = _mx(s, 2.2, 4.05)
                B.add("Head", (x0, 4.0, 28.9), (x1, 4.8, 29.9), accent, H)
        elif style == "buns":
            for s in (1, -1):
                x0, x1 = _mx(s, 2.0, 4.2)
                B.add("Head", (x0, 0.8, 33.0), (x1, 3.0, 35.2), hair, H)
                x0, x1 = _mx(s, 2.3, 3.9)
                B.add("Head", (x0, 1.0, 32.55), (x1, 2.8, 33.1), accent, H)
        elif style == "teacher":
            B.add("Head", (-4.4, -4.55, 30.2), (4.4, -3.95, 32.3), hair, H)
            B.add("Head", (-2.1, 3.6, 31.0), (2.1, 5.5, 34.0), hair, H)
            B.add("Head", (-1.4, 4.0, 34.0), (1.4, 5.2, 34.7), hi, H)
            B.add("Head", (-2.9, 4.15, 32.75), (2.9, 4.75, 33.2), cmat("#E8C36A", 0.5, 0.4, 0.3), H, rot=("Y", 16))
            for s in (1, -1):
                x0, x1 = _mx(s, 3.4, 4.5)
                B.add("Head", (x0, -4.45, 27.6), (x1, -3.75, 30.4), hair, H)


def add_face(B, skin, blush, glasses=False, mouth="#D96C98", eye="#2C2533"):
    H = "head"
    for s in (1, -1):
        cx = 2.25 * s
        B.add("Head", (cx - 0.62, -4.14, 27.25), (cx + 0.62, -4.0, 28.45), cmat(eye, 0.55, 0.3), H)
        B.add("Head", (cx - 0.75, -4.13, 28.45), (cx + 0.75, -4.0, 28.75), cmat(eye, 0.55, 0.3), H)
        B.add("Head", (cx - 0.45, -4.22, 27.92), (cx - 0.05, -4.1, 28.4), cmat("#FFFFFF", 0.5, 0.3), H)
        B.add("Head", (s * 3.1 - 0.7, -4.1, 26.0), (s * 3.1 + 0.7, -4.0, 26.8), cmat(blush, 0.9, 0.1), H)
        if glasses:
            fr = cmat("#5A4638", 0.5, 0.35)
            B.add("Head", (cx - 0.95, -4.3, 28.68), (cx + 0.95, -4.12, 28.96), fr, H)
            B.add("Head", (cx - 0.95, -4.3, 27.04), (cx + 0.95, -4.12, 27.3), fr, H)
            B.add("Head", (cx - 0.95, -4.3, 27.3), (cx - 0.7, -4.12, 28.68), fr, H)
            B.add("Head", (cx + 0.7, -4.3, 27.3), (cx + 0.95, -4.12, 28.68), fr, H)
    if glasses:
        fr = cmat("#5A4638", 0.5, 0.35)
        B.add("Head", (-1.3, -4.3, 28.0), (1.3, -4.12, 28.26), fr, H)
    B.add("Head", (-0.55, -4.1, 25.65), (0.55, -4.0, 26.15), cmat(mouth, 0.7, 0.2), H)


def add_torso(B, top_hex, outfit, badge=True):
    T = "spine"
    top = cmat(top_hex, 0.86, 0.12)
    B.add("Torso", (-4.15, -2.15, 12.4), (4.15, 2.15, 23.3), top, T)
    hem = darken(top_hex, 0.12)
    white = cmat("#FFF7EA", 0.85, 0.12)
    gold = cmat("#F2C25C", 0.5, 0.35, 0.2)
    red = cmat("#E07A6A", 0.7, 0.2)
    if outfit == "polo":
        # collar ring + front placket + badge + hem band
        B.add("Torso", (-2.7, -2.34, 22.6), (2.7, -2.05, 23.5), white, T)
        B.add("Torso", (-2.7, 2.05, 22.6), (2.7, 2.34, 23.5), white, T)
        for s in (1, -1):
            x0, x1 = _mx(s, 2.4, 2.7)
            B.add("Torso", (x0, -2.3, 22.6), (x1, 2.3, 23.5), white, T)
        B.add("Torso", (-0.4, -2.24, 13.3), (0.4, -2.14, 22.8), white, T)
        B.add("Torso", (-4.2, -2.2, 12.4), (4.2, 2.2, 13.15), cmat(hem, 0.85, 0.12), T)
    elif outfit == "hoodie":
        shade = cmat(darken(top_hex, 0.1), 0.88, 0.1)
        lit = cmat(lighten(top_hex, 0.1), 0.88, 0.1)
        B.add("Torso", (-3.3, 1.5, 21.0), (3.3, 3.5, 24.1), shade, T)
        B.add("Torso", (-1.15, -2.28, 18.8), (-0.65, -2.14, 22.3), white, T)
        B.add("Torso", (0.65, -2.28, 18.8), (1.15, -2.14, 22.3), white, T)
        B.add("Torso", (-2.5, -2.26, 14.2), (2.5, -2.14, 17.0), lit, T)
        B.add("Torso", (-4.2, -2.2, 12.4), (4.2, 2.2, 13.3), shade, T)
    elif outfit == "cardigan":
        shade = cmat(darken(top_hex, 0.12), 0.88, 0.1)
        B.add("Torso", (-1.3, -2.26, 13.0), (1.3, -2.14, 23.3), white, T)
        B.add("Torso", (-2.7, -2.34, 22.6), (2.7, -2.05, 23.5), white, T)
        B.add("Torso", (-2.7, 2.05, 22.6), (2.7, 2.34, 23.5), white, T)
        for s in (1, -1):
            x0, x1 = _mx(s, 2.4, 2.7)
            B.add("Torso", (x0, -2.3, 22.6), (x1, 2.3, 23.5), white, T)
        btn = cmat("#C99B6D", 0.6, 0.25)
        for bz in (15.4, 17.4, 19.4, 21.2):
            B.add("Torso", (-0.3, -2.32, bz), (0.3, -2.24, bz + 0.6), btn, T)
        B.add("Torso", (-4.2, -2.2, 12.4), (4.2, 2.2, 13.15), shade, T)
    if badge:
        B.add("Torso", (1.35, -2.27, 19.4), (2.35, -2.15, 20.5), gold, T)
        B.add("Torso", (1.6, -2.3, 19.7), (2.1, -2.26, 20.2), red, T)


def add_arms(B, top, cuff_hex, skin):
    for s, sfx in ((1, "L"), (-1, "R")):
        x0, x1 = _mx(s, 4.25, 9.4)
        B.add(f"UpperArm_{sfx}", (x0, -1.95, 20.05), (x1, 1.95, 23.95), top, f"upper_arm.{sfx}")
        x0, x1 = _mx(s, 9.3, 13.9)
        B.add(f"Forearm_{sfx}", (x0, -1.95, 20.05), (x1, 1.95, 23.95), top, f"forearm.{sfx}")
        x0, x1 = _mx(s, 13.85, 14.8)
        B.add(f"Forearm_{sfx}", (x0, -2.2, 19.8), (x1, 2.2, 24.2), cmat(cuff_hex, 0.88, 0.1), f"forearm.{sfx}")
        x0, x1 = _mx(s, 14.7, 16.4)
        B.add(f"Forearm_{sfx}", (x0, -1.45, 20.5), (x1, 1.45, 23.5), cmat(skin, 0.82, 0.2), f"hand.{sfx}")


def add_legs(B, bottom, shoe, sole, skin, skirt=False):
    bottom_m = cmat(bottom, 0.86, 0.12)
    shoe_m = cmat(shoe, 0.8, 0.15)
    sole_m = cmat(sole, 0.8, 0.15)
    skin_m = cmat(skin, 0.84, 0.14)
    toe_hex = lighten(shoe, 0.35) if shoe.upper() != "#F5F0E8" else "#FFFFFF"
    toe_m = cmat(toe_hex, 0.75, 0.2)
    collar_m = cmat(darken(shoe, 0.08), 0.85, 0.1)
    for s, sfx in ((1, "L"), (-1, "R")):
        if not skirt:
            x0, x1 = _mx(s, 0.15, 4.0)
            B.add(f"Thigh_{sfx}", (x0, -2.15, 6.0), (x1, 2.15, 13.0), bottom_m, f"thigh.{sfx}")
            x0, x1 = _mx(s, 0.25, 3.95)
            B.add(f"LowerLeg_{sfx}", (x0, -2.0, 2.4), (x1, 2.0, 6.0), bottom_m, f"shin.{sfx}")
        else:
            x0, x1 = _mx(s, 0.9, 3.2)
            B.add(f"Thigh_{sfx}", (x0, -1.8, 6.0), (x1, 1.8, 13.0), skin_m, f"thigh.{sfx}")
            B.add(f"LowerLeg_{sfx}", (x0, -1.8, 2.4), (x1, 1.8, 6.0), skin_m, f"shin.{sfx}")
        # chunky block sneaker: sole + upper + toe cap + collar
        x0, x1 = _mx(s, -0.05, 4.15)
        B.add(f"LowerLeg_{sfx}", (x0, -3.45, 0.0), (x1, 2.55, 0.62), sole_m, f"foot.{sfx}")
        x0, x1 = _mx(s, 0.08, 4.02)
        B.add(f"LowerLeg_{sfx}", (x0, -3.35, 0.56), (x1, 2.45, 2.3), shoe_m, f"foot.{sfx}")
        B.add(f"LowerLeg_{sfx}", (x0, -3.42, 0.56), (x1, -2.35, 1.5), toe_m, f"foot.{sfx}")
        B.add(f"LowerLeg_{sfx}", (x0 + 0.02, -2.2, 2.2), (x1 - 0.04, 2.42, 2.85), collar_m, f"foot.{sfx}")


class PersonAssembler:
    def __init__(self, prefix):
        self.prefix = prefix
        self.parts = {}

    def add(self, part, mn, mx, mat, weight, faces=None, rot=None):
        if part not in self.parts:
            self.parts[part] = MeshBuilder(f"{self.prefix}_{part}")
        self.parts[part].box(mn, mx, mat, weight, faces=faces, rot=rot)

    def build(self, coll, rig):
        objs = []
        for part in ["Head", "Torso", "UpperArm_L", "UpperArm_R", "Forearm_L", "Forearm_R",
                     "Thigh_L", "Thigh_R", "LowerLeg_L", "LowerLeg_R", "Skirt"]:
            if part in self.parts:
                objs.append(self.parts[part].build(coll, rig))
        return objs


def build_student(prefix, cfg, coll):
    """cfg keys: hair, style, top, bottom, outfit, skin, blush, shoe, sole, accent, glasses, tie"""
    rig = make_rig("RIG_" + prefix, coll)
    A = PersonAssembler(prefix)
    hair = cmat(cfg["hair"], 0.78, 0.2)
    hi = cmat(lighten(cfg["hair"], 0.22), 0.75, 0.22)
    accent = cmat(cfg.get("accent", "#F7C8DA"), 0.8, 0.15)
    skin = cfg.get("skin", "#FFE0CE")
    add_hair(A, cfg["style"], hair, hi, accent)
    add_face(A, skin, cfg.get("blush", "#FAD3E0"), glasses=cfg.get("glasses", False), eye=cfg.get("eye", "#2C2533"))
    # neck
    A.add("Torso", (-1.9, -1.7, 23.2), (1.9, 1.7, 24.4), cmat(skin, 0.82, 0.2), "neck")
    top = cmat(cfg["top"], 0.86, 0.12)
    add_torso(A, cfg["top"], cfg.get("outfit", "polo"))
    cuff = cfg.get("cuff", "#FFF7EA" if cfg.get("outfit") in ("cardigan", "hoodie") else lighten(cfg["top"], 0.25))
    add_arms(A, top, cuff, skin)
    add_legs(A, cfg["bottom"], cfg.get("shoe", "#F5F0E8"), cfg.get("sole", "#EFE9DF"), skin)
    A.build(coll, rig)
    return rig


def build_teacher(prefix, cfg, coll):
    rig = make_rig("RIG_" + prefix, coll)
    A = PersonAssembler(prefix)
    hair = cmat(cfg["hair"], 0.78, 0.2)
    hi = cmat(lighten(cfg["hair"], 0.25), 0.75, 0.22)
    accent = cmat("#E8C36A", 0.55, 0.3, 0.2)
    skin = cfg.get("skin", "#FFE2D0")
    add_hair(A, "teacher", hair, hi, accent)
    add_face(A, skin, cfg.get("blush", "#F9CBD6"), glasses=True, eye="#3B2A2A")
    # silver-ish thin glasses override feel: draw extra soft glasses using warmer frame colour (already drawn)
    A.add("Torso", (-1.9, -1.7, 23.2), (1.9, 1.7, 24.4), cmat(skin, 0.82, 0.2), "neck")
    top = cmat(cfg["top"], 0.88, 0.1)
    add_torso(A, cfg["top"], "cardigan")
    add_arms(A, top, "#FFF7EA", skin)
    add_legs(A, cfg["skirt"], cfg.get("shoe", "#7A5A4A"), cfg.get("sole", "#E9DCCB"), skin, skirt=True)
    # long A-line skirt (rigid on hips)
    sk = cmat(cfg["skirt"], 0.88, 0.1)
    sk_d = cmat(darken(cfg["skirt"], 0.12), 0.88, 0.1)
    A.add("Skirt", (-4.5, -3.1, 11.6), (4.5, 3.1, 15.3), sk, "hips")
    A.add("Skirt", (-5.15, -3.9, 3.5), (5.15, 3.9, 11.7), sk, "hips")
    A.add("Skirt", (-5.25, -4.0, 3.5), (5.25, 4.0, 4.5), sk_d, "hips")
    # side seam hint
    for s in (1, -1):
        x0, x1 = _mx(s, 4.6, 4.85)
        A.add("Skirt", (x0, -3.5, 4.6), (x1, 3.5, 11.5), sk_d, "hips")
    A.build(coll, rig)
    return rig


# ----------------------------------------------------------------------------
# Poses
# ----------------------------------------------------------------------------
def seated_pose(hipz=12.0, thigh_len=6.0, half_depth=2.15, seat_top=7.5,
                spine=7.0, chest=3.0, spine_z=0.0, chest_z=0.0, head=(2.0, 0.0, 0.0),
                arm_l=(84.0, -24.0, 94.0, 3.0), arm_r=(-84.0, -24.0, 94.0, 3.0),
                arm_l_raw=None, arm_r_raw=None):
    """Sit on a chair: thighs slope forward-down so the shins stay vertical and the
    feet rest flat on z = 0; hands rest on the desk top (z 13.5)."""
    dz = seat_top + half_depth - hipz
    cos_t = max(-1.0, min(1.0, (hipz + dz - 6.0) / thigh_len))
    theta = math.degrees(math.acos(cos_t))
    bones = {
        "spine": [("X", spine), ("Z", spine_z)],
        "chest": [("X", chest), ("Z", chest_z)],
        "neck": [("X", -1.5)],
        "head": [("X", head[0]), ("Y", head[1]), ("Z", head[2])],
        "thigh.L": [("X", -theta)],
        "thigh.R": [("X", -theta)],
        "shin.L": [("X", theta)],
        "shin.R": [("X", theta)],
    }
    if arm_l_raw is not None:
        bones.update(arm_l_raw)
    else:
        bones.update(poses.arm_rots("L", arm_l[0], arm_l[1], arm_l[2], arm_l[3]))
    if arm_r_raw is not None:
        bones.update(arm_r_raw)
    else:
        bones.update(poses.arm_rots("R", arm_r[0], arm_r[1], arm_r[2], arm_r[3]))
    return {"hips_loc": (0.0, 0.0, dz), "bones": bones}, theta, dz


def teacher_wave_pose():
    """Reuse the project's Wave peak pose (right arm raised, waving) for the teacher."""
    return poses.wave_def()["keys"][0][1]