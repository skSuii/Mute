"""Exports the finished assets into each character's own exports folder:

  角色/思艺/exports/protagonist.glb / .fbx      思艺 meshes + RIG_Protagonist + Idle/Walk/Run/Wave
  角色/思艺/exports/protagonist_mc_skin_64x64.png (+ x12 preview)   bonus classic Minecraft skin remap
  角色/路人/exports/npc_base.glb / .fbx         路人 base meshes + RIG_NPC + NPC_Idle/NPC_Walk/NPC_Run/NPC_Wave
  角色/<名字>/exports/<名字>.glb / .fbx         16 named characters (meshes + RIG_<名字> + NPC_* actions)

Run:  blender --background --factory-startup --python scripts/export_assets.py
"""
import json
import os
import struct
import sys
import zlib

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from png_util import write_png, hex_arr, upscale  # noqa: E402
import classmates_roster as ROSTER  # noqa: E402
from paths import (  # noqa: E402
    SIYI_BLEND, LUREN_BLEND, SIYI_TEXTURES, SIYI_EXPORTS, LUREN_EXPORTS,
    character_blend, character_exports,
)

BLEND = SIYI_BLEND
TEX = SIYI_TEXTURES

NAMED = [n for n, _g, _seat, _cfg in ROSTER.STUDENTS] + [ROSTER.TEACHER_NAME]

# Each target exports from its own standalone .blend (the old dual-character master
# 主场景/voxel_characters.blend was deleted — nothing depends on a master scene any more).
_ALL_TARGETS = [
    dict(tag="protagonist", coll="Protagonist", rig="RIG_Protagonist", prefix="", out=SIYI_EXPORTS, blend=SIYI_BLEND),
    dict(tag="npc_base", coll="NPC_Base", rig="RIG_NPC", prefix="NPC_", out=LUREN_EXPORTS, blend=LUREN_BLEND),
] + [
    dict(tag=name, coll=name, rig="RIG_" + name, prefix="NPC_",
         out=character_exports(name), blend=character_blend(name))
    for name in NAMED
]

TARGETS = [t for t in _ALL_TARGETS if os.path.exists(t["blend"])]
SKIPPED = [t["tag"] for t in _ALL_TARGETS if t not in TARGETS]
# optional subset:  blender --background --factory-startup --python scripts/export_assets.py -- --only protagonist
_argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
_ONLY = set()
for _i, _tok in enumerate(_argv):
    if _tok == "--only" and _i + 1 < len(_argv):
        _ONLY = {s.strip() for s in _argv[_i + 1].split(",") if s.strip()}
if _ONLY:
    TARGETS = [t for t in TARGETS if t["tag"] in _ONLY]


def supported_kwargs(op, kwargs):
    try:
        props = set(op.get_rna_type().properties.keys())
        return {k: v for k, v in kwargs.items() if k in props}
    except Exception:
        return kwargs


def prune_to(blend_path, coll_name, rig_name, prefix):
    """Reopen the blend, delete the other character + its actions, select what remains."""
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    for coll in bpy.data.collections:
        coll.hide_viewport = False
    for ob in bpy.data.objects:
        ob.hide_viewport = False
    keep = {rig_name} | {o.name for o in bpy.data.collections[coll_name].objects}
    for ob in list(bpy.data.objects):
        if ob.name not in keep:
            bpy.data.objects.remove(ob, do_unlink=True)
    for c in list(bpy.data.collections):
        if len(c.objects) == 0:
            bpy.data.collections.remove(c)
    for act in list(bpy.data.actions):
        mine = act.name.startswith("NPC_") == (prefix == "NPC_")
        if not mine:
            bpy.data.actions.remove(act)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in bpy.data.objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = bpy.data.objects[rig_name]
    return [a.name for a in bpy.data.actions]


def export_glb(path):
    kw = dict(
        filepath=path, export_format="GLB", use_selection=True, export_apply=False,
        export_yup=True, export_texcoords=True, export_normals=True, export_materials="EXPORT",
        export_image_format="AUTO", export_animations=True, export_animation_mode="ACTIONS",
        export_frame_range=False, export_force_sampling=True, export_optimize_animation_size=False,
        export_anim_single_armature=True, export_reset_pose_bones=True, export_def_bones=False,
        export_skins=True, export_all_influences=False, export_morph=False, export_cameras=False,
        export_lights=False, export_extras=False, export_tangents=False, export_attributes=False,
        export_nla_strips=False, export_current_frame=False, export_rest_position_armature=True,
    )
    op = bpy.ops.export_scene.gltf
    try:
        res = op(**supported_kwargs(op, kw))
    except TypeError as e:
        print("[export] gltf kwargs fallback:", e)
        res = op(filepath=path, export_format="GLB", use_selection=True, export_animations=True,
                 export_animation_mode="ACTIONS", export_force_sampling=True)
    print("[export] GLB", os.path.basename(path), res, os.path.getsize(path), "bytes")


def export_fbx(path):
    kw = dict(
        filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"},
        apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
        add_leaf_bones=False, use_armature_deform_only=False, mesh_smooth_type="FACE",
        bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=True, bake_anim_force_startend_keying=True, bake_anim_step=1.0,
        bake_anim_simplify_factor=0.0, path_mode="COPY", embed_textures=True,
    )
    op = bpy.ops.export_scene.fbx
    try:
        res = op(**supported_kwargs(op, kw))
    except TypeError as e:
        print("[export] fbx kwargs fallback:", e)
        res = op(filepath=path, use_selection=True, object_types={"ARMATURE", "MESH"},
                 bake_anim=True, bake_anim_use_all_actions=True, add_leaf_bones=False)
    print("[export] FBX", os.path.basename(path), res, os.path.getsize(path), "bytes")


# ----------------------------------------------------------------------------
# Bonus: classic 64x64 Minecraft skin layout remap
# ----------------------------------------------------------------------------
def read_png_rgb(path):
    """Minimal decoder for filter-0 8-bit RGB/RGBA PNGs written by png_util.write_png."""
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos, idat, w, h, ctype = 8, b"", 0, 0, 0
    while pos < len(data):
        ln, tag = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + ln]
        pos += 12 + ln
        if tag == b"IHDR":
            w, h, bd, ctype, _, _, il = struct.unpack(">IIBBBBB", body)
            assert bd == 8 and il == 0, (bd, il)
        elif tag == b"IDAT":
            idat += body
        elif tag == b"IEND":
            break
    ch = 3 if ctype == 2 else 4
    raw = zlib.decompress(idat)
    stride = w * ch
    out = np.zeros((h, w, ch), dtype=np.uint8)
    for y in range(h):
        f = raw[y * (stride + 1)]
        assert f == 0, "unsupported PNG filter %d" % f
        out[y] = np.frombuffer(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)], dtype=np.uint8).reshape(w, ch)
    return out[:, :, :3]


def build_mc_skin():
    layout = json.load(open(os.path.join(TEX, "skin_layout.json"), encoding="utf-8"))
    pal = layout["palette"]
    atlas = read_png_rgb(os.path.join(TEX, "protagonist_skin_atlas.png"))
    bg = hex_arr("#2A2730")
    skin = np.zeros((64, 64, 3), dtype=np.uint8)
    skin[:, :] = bg

    def region(name):
        r = layout["regions"][name]
        return atlas[r["y"]:r["y"] + r["h"], r["x"]:r["x"] + r["w"]]

    def put(name, dx, dy, crop=None):
        img = region(name)
        if crop:
            x0, y0, x1, y1 = crop
            img = img[y0:y1, x0:x1]
        h, w, _ = img.shape
        skin[dy:dy + h, dx:dx + w] = img

    def chars(rows):
        char_map = {
            "J": "jacket_base", "K": "jacket_light", "S": "jacket_shade", "D": "jacket_deep",
            "P": "jacket_seam", "Z": "jacket_zip",
            "W": "skin_base", "A": "skin_base", "a": "skin_shade",
            "B": "bandage_base", "C": "bandage_pad", "E": "bandage_dot",
            "1": "shorts_base", "2": "shorts_light", "3": "shorts_shade", "4": "shorts_cuff",
        }
        return np.array([[hex_arr(pal[char_map[c]]) for c in row] for row in rows], dtype=np.uint8)

    # --- head (8x8x8) --------------------------------------------------------
    put("head_top", 8, 0)
    put("head_bottom", 16, 0)
    put("head_side", 0, 8)        # right side
    put("face_front", 8, 8)
    # The 3D model's eyes (proud block + separate 1x1 white glint) and mouth are separate
    # block meshes (so the eye only blinks, the highlight slides = gaze, and the mouth is
    # a static lip line), so the atlas face is plain skin there; the 2D skin overlays the
    # 2x3 eye block back onto face rows 3-5 (cols 9-10 right eye, cols 13-14 left eye),
    # the white highlight texel (upper-LEFT of each 2x2 eye = the rest position of the
    # glint block: face row 4, cols 9 and 13) and the closed-mouth texels back.
    _eye = region("eye_open")                      # 3 rows x 2 cols: ll / kk / ee
    skin[11:14, 9:11] = _eye                       # right eye
    skin[11:14, 13:15] = _eye                      # left eye
    _glint = region("eye_glint")                   # 1x1: i (pure-white highlight)
    skin[12:13, 9:10] = _glint                     # upper row, left column of each 2x2 eye
    skin[12:13, 13:14] = _glint
    _mouth = region("mouth_line")                  # 1 row x 2 cols: rr (closed smile line)
    skin[14:15, 11:13] = _mouth                    # face row 6, cols 3-4 -> x -1..1, z 25..26
    put("head_side", 16, 8)       # left side
    put("head_back", 24, 8)

    # --- torso (8x4x12): cropped pink jacket (9 rows) + ribbed hem (1 row) +
    # high-waisted denim shorts (2 rows at the bottom, matching the 3D waistline) --
    torso_front = chars([
        "SJJWWJJS",
        "JJJJJJJJ",
        "SJJPPJJS",
        "SJJPPJJS",
        "SJJPPJJS",
        "SJJPPJJS",
        "SJDDPJDS",
        "SSJPPJSS",
        "SJJPPJJS",
        "DSDSDSDS",
        "31121113",
        "11111111",
    ])
    torso_back = chars([
        "SJJJJJJS",
        "JJJJJJJJ",
        "SJJJJJJS",
        "SJJJJJJS",
        "SJJJJJJS",
        "SJJJJJJS",
        "SJJJJJJS",
        "SJJJJJJS",
        "SJJJJJJS",
        "DSDSDSDS",
        "13113113",
        "11111111",
    ])
    torso_side = chars([
        "SJJS", "JJJS", "SJJS", "SJJS", "SJJS", "SJJS",
        "SJJS", "SJJS", "SJJS", "DSDS", "3113", "1111",
    ])
    skin[16:20, 20:28] = chars(["JJJJJJJJ", "JJJJJJJJ", "JJJSSJJJ", "SSSSSSSS"])   # top (under head)
    skin[16:20, 28:36] = chars(["33333333"] * 4)                                   # bottom (hidden)
    skin[20:32, 16:20] = torso_side                                # right side 4x12
    skin[20:32, 20:28] = torso_front                               # front 8x12
    skin[20:32, 28:32] = torso_side                                # left side 4x12
    skin[20:32, 32:40] = torso_back                                # back 8x12

    # --- arms (4x4x12): base (40,16) right, (32,48) left ----------------------
    arm_front = chars([
        "SSSS", "JJJJ", "JJJJ", "JJJJ", "JJJS", "SJJS",
        "DJJS", "JJJS", "JJJS",
        "DSDS",
        "AAAA", "aAAa",
    ])
    arm_outer = chars([
        "SSSS", "JJJJ", "JJJJ", "JJJJ", "JJJJ", "SJJS",
        "DJJS", "JJJS", "JJJS",
        "SDSD",
        "AAAA", "aAAa",
    ])
    arm_inner = chars([
        "SJJS", "SJJS", "JJJJ", "JJJJ", "JJJJ", "SJJS",
        "SJJS", "JJJS", "SJJS",
        "DSDS",
        "AAAA", "aAAa",
    ])
    arm_top = chars(["JJJJ", "JJJJ", "JJJJ", "SSSS"])
    arm_bottom = chars(["AAAA", "AAAA", "AAAa", "AAAa"])
    for bx, by in ((40, 16), (32, 48)):
        skin[by:by + 4, bx + 4:bx + 8] = arm_top          # top
        skin[by:by + 4, bx + 8:bx + 12] = arm_bottom      # bottom
        skin[by + 4:by + 16, bx + 0:bx + 4] = arm_outer   # right/outer side
        skin[by + 4:by + 16, bx + 4:bx + 8] = arm_front   # front
        skin[by + 4:by + 16, bx + 8:bx + 12] = arm_inner  # left/inner side
        skin[by + 4:by + 16, bx + 12:bx + 16] = arm_front  # back

    # --- legs (4x4x12): base (0,20) right, (16,52) left; denim shorts on the
    # upper 4 rows, warm skin below + tiny tan band-aid on the left leg front
    shorts_strip = chars([                       # 4 faces x 4 px: right | front | left | back
        "3113112112113113",
        "1121111112111211",
        "1211111112111121",
        "4444444444444444",                      # pale rolled cuff
    ])
    shorts_top = chars(["1111"] * 4)
    skin_rgb = hex_arr(pal["skin_base"])
    shoe_rgb = hex_arr(pal["shoe_dark"])
    sole_rgb = hex_arr(pal["shoe_sole"])
    accent_rgb = hex_arr(pal["shoe_accent"])
    for bx, by in ((0, 20), (16, 52)):
        skin[by - 4:by, bx + 4:bx + 8] = shorts_top    # top (under torso)
        skin[by - 4:by, bx + 8:bx + 12] = sole_rgb     # sole
        skin[by:by + 12, bx:bx + 16] = skin_rgb        # right / front / left / back
        skin[by:by + 4, bx:bx + 16] = shorts_strip     # denim shorts
        skin[by + 10:by + 12, bx:bx + 16] = shoe_rgb   # dark sneaker upper above the sole
        skin[by + 11:by + 12, bx:bx + 16] = sole_rgb   # pale platform sole
        skin[by + 10, bx + 5:bx + 7] = accent_rgb      # pink tongue pixels on the front
    # tiny tan band-aid on the left leg front (cols 20..22, rows 59..61)
    skin[59:62, 20:23] = chars([["B", "E", "B"], ["B", "C", "B"], ["B", "B", "E"]])

    out = os.path.join(SIYI_EXPORTS, "protagonist_mc_skin_64x64.png")
    write_png(out, skin)
    write_png(os.path.join(SIYI_EXPORTS, "protagonist_mc_skin_x12_preview.png"), upscale(skin, 12))
    print("[export] MC skin layout ->", out)


# ----------------------------------------------------------------------------
# Verification (re-import the exports into a clean scene)
# ----------------------------------------------------------------------------
def verify_glb(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    meshes = [o for o in bpy.data.objects
              if o.type == "MESH" and not o.name.startswith("Icosphere")
              and any(m.type == "ARMATURE" for m in o.modifiers)]
    bones = sum(len(a.data.bones) for a in arms)
    acts = []
    for a in bpy.data.actions:
        fr = tuple(round(v, 1) for v in a.frame_range)
        acts.append(f"{a.name}{fr}")
    mats = sorted({m.name for m in bpy.data.materials if m.users})
    imgs = [f"{i.name}:{tuple(i.size)}" for i in bpy.data.images if i.size[0]]
    zmin, nmax, nbad = 10.0, 0, 0
    for o in meshes:
        for v in o.data.vertices:
            zmin = min(zmin, (o.matrix_world @ v.co).z)
            nmax = max(nmax, len(v.groups))
            nbad += 0 if abs(sum(g.weight for g in v.groups) - 1.0) < 1e-3 else 1
    print(f"[verify] GLB {os.path.basename(path)}: armatures={[a.name for a in arms]} bones={bones} "
          f"skinned_meshes={len(meshes)} mats={mats} imgs={imgs}")
    print(f"[verify]     actions={acts}")
    print(f"[verify]     rest min_z={zmin:.4f} m  max_influences/vert={nmax}  bad_weight_verts={nbad}")


def verify_fbx(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path)
    arms = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    bones = sum(len(a.data.bones) for a in arms)
    acts = [f"{a.name}{tuple(round(v, 1) for v in a.frame_range)}" for a in bpy.data.actions]
    print(f"[verify] FBX {os.path.basename(path)}: armatures={[a.name for a in arms]} bones={bones} meshes={len(meshes)} actions={acts}")


if __name__ == "__main__":
    if SKIPPED:
        print("[export] skipped targets (missing blend):", ", ".join(SKIPPED))
    for t in TARGETS:
        os.makedirs(t["out"], exist_ok=True)
    for t in TARGETS:
        acts = prune_to(t["blend"], t["coll"], t["rig"], t["prefix"])
        export_glb(os.path.join(t["out"], t["tag"] + ".glb"))
        export_fbx(os.path.join(t["out"], t["tag"] + ".fbx"))
        print("[export]", t["tag"], "actions:", acts)
    build_mc_skin()
    for t in TARGETS:
        verify_glb(os.path.join(t["out"], t["tag"] + ".glb"))
        verify_fbx(os.path.join(t["out"], t["tag"] + ".fbx"))
    print("[export] done")
