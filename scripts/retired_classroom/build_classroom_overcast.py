"""Build 教室/教室_阴天版.blend from 教室/教室.blend  (S-A · 第 1 集《空区间》场 0–1)

开 教室.blend（不动原件）→ 换 5 张贴图（雨窗 / 黑屏智慧屏 / 两块黑黑板各写「自习」）/ 改阴天灯光 / 思艺趴睡 + 粉枕 → 另存 教室_阴天版.blend
Run:  blender --background --factory-startup --python scripts/build_classroom_overcast.py
"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import classroom_kit as K  # noqa: E402
import poses  # noqa: E402

ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "教室", "教室.blend")
DST = os.path.join(ROOT, "教室", "教室_阴天版.blend")
TEX = os.path.join(ROOT, "教室", "textures")

bpy.ops.wm.open_mainfile(filepath=SRC)
try:
    bpy.context.preferences.filepaths.save_version = 0
except Exception:
    pass
scene = bpy.context.scene


# ----------------------------------------------------------------------------
# 1. swap textures (any image node whose image name contains <needle>)
# ----------------------------------------------------------------------------
def swap_image(needle, png):
    path = os.path.join(TEX, png)
    img = bpy.data.images.load(path, check_existing=True)
    img.pack()
    n = 0
    for mat in bpy.data.materials:
        if mat.node_tree is None:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image and needle in node.image.name:
                node.image = img
                n += 1
    return n


def set_bsdf_value(needle, input_name, value):
    img = bpy.data.images.get(needle)
    if img is None:
        for im in bpy.data.images:
            if needle in im.name:
                img = im
                break
    if img is None:
        return 0
    n = 0
    for mat in bpy.data.materials:
        if mat.node_tree is None:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image == img:
                bsdf = next((x for x in mat.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
                if bsdf is not None:
                    bsdf.inputs[input_name].default_value = value
                    n += 1
    return n


print("[overcast] window_view ->", swap_image("window_view", "window_overcast.png"))
print("[overcast] screen_welcome ->", swap_image("screen_welcome", "screen_off.png"))
print("[overcast] board_right ->", swap_image("board_right", "board_signal.png"))
print("[overcast] board_left ->", swap_image("board_left", "board_left_signal.png"))
print("[overcast] window emit ->", set_bsdf_value("window_overcast", "Emission Strength", 1.05))
print("[overcast] screen emit ->", set_bsdf_value("screen_off", "Emission Strength", 0.0))

# ----------------------------------------------------------------------------
# 2. overcast lighting
# ----------------------------------------------------------------------------
sun = bpy.data.lights.get("Sun_Afternoon")
if sun is not None:
    sun.energy = 0.8
    sun.color = (0.72, 0.80, 0.88)

for ob in bpy.data.objects:
    if ob.type != "LIGHT":
        continue
    if ob.name.startswith("Ceil_"):
        ob.data.energy = 38.0
    elif ob.name == "Fill_WindowBounce":
        ob.data.color = (0.80, 0.88, 0.96)
        ob.data.energy = 125.0
    elif ob.name == "Fill_Back":
        ob.data.color = (0.92, 0.95, 1.0)
        ob.data.energy = 88.0

world = scene.world
if world is not None and world.node_tree is not None:
    bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
    if bg is not None:
        bg.inputs["Color"].default_value = (*K.hex2lin("#AFC0CC"), 1.0)
        bg.inputs["Strength"].default_value = 0.46

# ----------------------------------------------------------------------------
# 3. 思艺：趴睡（+ 桌上放一只粉枕）
# ----------------------------------------------------------------------------
siyi = bpy.data.objects["RIG_Protagonist"]
coll = siyi.users_collection[0]


def ov_mat(name, hexcol, rough=0.88, spec=0.08):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*K.hex2lin(hexcol), 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    return m


# 思艺的座位：(3,3) → x=43.0；第 3 排桌面 y 72..84，桌面 z=13.5
px_, py_, pz_ = 43.0, 72.0 + 4.6, 13.5
pb = K.MeshBuilder("Class_NapPillow_Siyi")
pb.box((px_ - 2.9, py_ - 1.9, pz_), (px_ + 2.9, py_ + 1.9, pz_ + 1.45), ov_mat("OV_PillowPink", "#F7C8DA", 0.9, 0.08))
pb.box((px_ - 1.9, py_ - 1.1, pz_ + 1.45), (px_ + 1.9, py_ + 1.1, pz_ + 1.56), ov_mat("OV_PillowHi", "#FBDCE8", 0.9, 0.08))
pb.build(coll)


def mirror(rots):
    return [(ax, deg if ax == "X" else -deg) for ax, deg in rots]


ua_l = [("Z", -80.0), ("X", -28.0)]
fa_l = [("Z", -32.0), ("Y", -38.0)]
arm_l = {"upper_arm.L": ua_l, "forearm.L": fa_l, "hand.L": []}
arm_r = {"upper_arm.R": mirror(ua_l), "forearm.R": mirror(fa_l), "hand.R": []}
nap, _theta, _dz = K.seated_pose(hipz=13.4, thigh_len=7.4, half_depth=3.35, seat_top=7.62,
                                 spine=34.0, chest=22.0, head=(20.0, 0.0, 6.0),
                                 arm_l_raw=arm_l, arm_r_raw=arm_r)
poses.apply_pose(siyi, nap)

# ----------------------------------------------------------------------------
# 4. save as a new file (keep the warm 教室.blend untouched)
# ----------------------------------------------------------------------------
bpy.ops.wm.save_as_mainfile(filepath=DST)
print("[overcast] saved", DST)
print("[overcast] objects:", len(bpy.data.objects), "materials:", len(bpy.data.materials))