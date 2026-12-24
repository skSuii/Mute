"""Render camera shots of 车站/车站.blend with EEVEE.

Usage:
  blender -b 车站/车站.blend --python scripts/render_station.py -- station_wide station_door ...
  options:  --draft (half res, low samples, *_draft.png)   --out <dir>   --samples N   --exposure X
"""
import math
import os
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ST_DIR = os.path.join(ROOT, "车站")
U = 0.05625
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import poses  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRAFT = "--draft" in argv
OUT_DIR = os.path.join(ST_DIR, "renders")
SAMPLES = None
EXPOSURE = None
shots = []
i = 0
while i < len(argv):
    a = argv[i]
    if a == "--draft":
        i += 1
    elif a == "--out":
        OUT_DIR = argv[i + 1]; i += 2
    elif a == "--samples":
        SAMPLES = int(argv[i + 1]); i += 2
    elif a == "--exposure":
        EXPOSURE = float(argv[i + 1]); i += 2
    elif a.startswith("--"):
        i += 1
    else:
        shots.append(a); i += 1
if not shots:
    shots = ["station_wide", "station_door", "station_line", "station_hook_track", "station_control",
             "station_overview_cutaway", "station_axle", "station_ticket", "station_train_approach",
             "station_train_windows", "station_train_stop"]

# name: dict(loc px, tgt px, lens mm, optional switches)
RIGHT_LINE_HIDE = ["何雨桐", "沈嘉树", "陆思远", "王梓涵", "李诗雨", "张浩然", "吴天宇",
                   "ST_Card_07", "ST_Card_08", "ST_Card_09", "ST_Card_10", "ST_Card_11", "ST_Card_12", "ST_Card_13"]
SHOTS = {
    "station_wide": dict(loc=(-205.0, 90.0, 44.0), tgt=(95.0, 84.0, 6.0), lens=19.5),
    "station_door": dict(loc=(0.0, 92.0, 37.0), tgt=(-2.0, 3.0, 26.5), lens=20.0, siyi="door"),
    "station_line": dict(loc=(70.0, 122.0, 23.0), tgt=(70.0, 78.0, 18.0), lens=19.0),
    "station_control": dict(loc=(-8.0, 45.0, 37.0), tgt=(-42.0, 3.0, 33.0), lens=19.0),
    "station_hook_track": dict(loc=(-10.0, 80.0, 32.0), tgt=(40.0, 126.0, -6.0), lens=22.0,
                               siyi="track", signal="red", hide=RIGHT_LINE_HIDE),
    "station_overview_cutaway": dict(loc=(0.0, 380.0, 500.0), tgt=(0.0, 78.0, 0.0), lens=30.0, cutaway=True),
    # ---- 新增：计轴器 / 路票 / 列车 ----
    "station_axle": dict(loc=(300.0, 50.0, 33.0), tgt=(268.0, 86.0, 14.5), lens=24.0,
                         siyi="axle", axle="one", signal="red", console="occupied"),
    "station_ticket": dict(loc=(10.0, 14.0, 26.5), tgt=(10.0, 46.0, 19.5), lens=26.0,
                           siyi="ticket", ticket="hand",
                           hide=["林伊伊", "ST_Card_Lin"] + RIGHT_LINE_HIDE),
    "station_train_approach": dict(loc=(206.0, 88.0, 32.0), tgt=(326.0, 126.0, 4.0), lens=21.0,
                                   train=310.0, signal="red"),
    "station_train_windows": dict(loc=(66.0, 42.0, 25.5), tgt=(66.0, 100.0, 18.5), lens=24.5,
                                  train=-12.0, hide=RIGHT_LINE_HIDE + ["ST_Sign_PIDS"]),
    "station_train_stop": dict(loc=(4.0, 84.0, 36.0), tgt=(46.0, 124.0, -4.0), lens=21.0,
                               siyi="track", train=52.0, signal="red", hide=RIGHT_LINE_HIDE),
}

scene = bpy.context.scene
cam = bpy.data.objects["Cam_Station"]
siyi = bpy.data.objects["RIG_Protagonist"]
ceil_coll = bpy.data.collections.get("Station_Ceiling")
siyi_home = list(scene["siyi_home"])
siyi_door = list(scene["siyi_door"]) if "siyi_door" in scene else siyi_home
siyi_track = list(scene["siyi_track"])
siyi_axle = list(scene["siyi_axle"]) if "siyi_axle" in scene else siyi_home
siyi_ticket = list(scene["siyi_ticket"]) if "siyi_ticket" in scene else siyi_home

M_G_ON = bpy.data.materials["ST_SIG_G_ON"]
M_G_OFF = bpy.data.materials["ST_SIG_G_OFF"]
M_R_ON = bpy.data.materials["ST_SIG_R_ON"]
M_R_OFF = bpy.data.materials["ST_SIG_R_OFF"]
M_CON_IDLE = bpy.data.materials["ST_TEX_console_idle"]
M_CON_OCC = bpy.data.materials["ST_TEX_console_occupied"]
M_MON_EMPTY = bpy.data.materials["ST_TEX_monitor_without_siyi"]
M_MON_WITH = bpy.data.materials["ST_TEX_monitor_with_siyi"]
M_AXLE_ZERO = bpy.data.materials.get("ST_TEX_axle_zero")
M_AXLE_ONE = bpy.data.materials.get("ST_TEX_axle_one")

train_coll = bpy.data.collections.get("Station_Train")
train_base = {}
if train_coll is not None:
    for ob in train_coll.objects:
        train_base[ob.name] = ob.location.x
TRAIN_PARK = float(scene["train_park_x"]) if "train_park_x" in scene else 620.0
IDLE_POSE = poses.idle_def()["keys"][0][1]


def hold_pose():
    base = poses.idle_def()["keys"][0][1]
    bones = dict(base["bones"])
    bones.update(poses.arm_rots("L", 66.0, -42.0, 88.0, 16.0))
    bones.update(poses.arm_rots("R", -66.0, -42.0, 88.0, 16.0))
    return {"hips_loc": base.get("hips_loc", (0.0, 0.0, 0.0)), "bones": bones}


def set_axle(state="zero"):
    ob = bpy.data.objects.get("ST_Sign_AxleCounter")
    if ob is not None and M_AXLE_ZERO is not None and M_AXLE_ONE is not None:
        ob.data.materials[0] = M_AXLE_ONE if state == "one" else M_AXLE_ZERO


def set_ticket(mode="shelf"):
    sh = bpy.data.objects.get("ST_Sign_TicketShelf")
    hd = bpy.data.objects.get("ST_Sign_TicketHand")
    if sh is not None:
        sh.hide_render = (mode != "shelf")
    if hd is not None:
        hd.hide_render = (mode != "hand")


def set_train(front_x=None):
    if train_coll is None:
        return
    fx = TRAIN_PARK if front_x is None else float(front_x)
    dx = (fx - TRAIN_PARK) * U
    for ob in train_coll.objects:
        ob.location.x = train_base[ob.name] + dx


def set_siyi(px, py, pz=0.0, rot=0.0):
    siyi.location = Vector((px, py, pz)) * U
    siyi.rotation_euler = (0.0, 0.0, math.radians(rot))


def set_signal(green=True):
    g = bpy.data.objects["ST_Signal_GreenLamp"]
    r = bpy.data.objects["ST_Signal_RedLamp"]
    g.data.materials[0] = M_G_ON if green else M_G_OFF
    r.data.materials[0] = M_R_OFF if green else M_R_ON


def set_console(state="idle"):
    ob = bpy.data.objects["ST_Sign_Console"]
    ob.data.materials[0] = M_CON_OCC if state == "occupied" else M_CON_IDLE


def set_monitor(with_siyi=False):
    ob = bpy.data.objects["ST_Sign_Monitor"]
    ob.data.materials[0] = M_MON_WITH if with_siyi else M_MON_EMPTY


scene.render.engine = "BLENDER_EEVEE"
try:
    scene.eevee.taa_render_samples = SAMPLES or (12 if DRAFT else 32)
except Exception as e:
    print("[render] samples opt:", e)
try:
    scene.eevee.use_raytracing = False
except Exception:
    pass
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
if EXPOSURE is not None:
    scene.view_settings.exposure = EXPOSURE

os.makedirs(OUT_DIR, exist_ok=True)
for name in shots:
    if name not in SHOTS:
        print("[render] unknown shot", name)
        continue
    cfg = SHOTS[name]
    cam.location = Vector(cfg["loc"]) * U
    d = Vector(cfg["tgt"]) * U - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = cfg["lens"]

    # ceiling / cutaway
    hide_ceil = bool(cfg.get("cutaway", False))
    if ceil_coll is not None:
        for ob in ceil_coll.objects:
            ob.hide_render = hide_ceil

    # 思艺 placement
    siyi_mode = cfg.get("siyi", "home")
    if siyi_mode == "track":
        set_siyi(*siyi_track)
    elif siyi_mode == "door":
        set_siyi(*siyi_door)
    elif siyi_mode == "axle":
        set_siyi(*siyi_axle)
    elif siyi_mode == "ticket":
        set_siyi(*siyi_ticket)
    else:
        set_siyi(*siyi_home)
    poses.apply_pose(siyi, hold_pose() if siyi_mode == "ticket" else IDLE_POSE)

    set_signal(cfg.get("signal", "green") == "green")
    set_console(cfg.get("console", "idle"))
    set_monitor(cfg.get("monitor", "without"))
    set_axle(cfg.get("axle", "zero"))
    set_ticket(cfg.get("ticket", "shelf"))
    set_train(cfg.get("train"))

    # optionally hide objects/collections by name substring (keeps the frame clean)
    hidden = []
    hide_subs = cfg.get("hide", [])
    if hide_subs:
        for ob in bpy.data.objects:
            tags = [c.name for c in ob.users_collection] + [ob.name]
            if any(any(sub in t for t in tags) for sub in hide_subs):
                if not ob.hide_render:
                    ob.hide_render = True
                    hidden.append(ob)

    if DRAFT:
        scene.render.resolution_x = 800
        scene.render.resolution_y = 500
        suffix = "_draft"
    else:
        scene.render.resolution_x = 1600
        scene.render.resolution_y = 1000
        suffix = ""
    scene.render.filepath = os.path.join(OUT_DIR, name + suffix + ".png")
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[render] {name}{suffix} -> {scene.render.filepath}  ({time.time() - t0:.1f}s)")
    for ob in hidden:
        ob.hide_render = False
    set_ticket("shelf")
    set_train(None)
    set_axle("zero")
    poses.apply_pose(siyi, IDLE_POSE)

# leave scene in the default state
if ceil_coll is not None:
    for ob in ceil_coll.objects:
        ob.hide_render = False
set_siyi(*siyi_home)
poses.apply_pose(siyi, IDLE_POSE)
set_signal(True)
set_console("idle")
set_monitor(False)
set_axle("zero")
set_ticket("shelf")
set_train(None)