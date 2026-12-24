"""Render camera shots of 教室/教室_阴天版.blend with EEVEE.

Usage:
  blender -b 教室/教室_阴天版.blend --python scripts/render_classroom_overcast.py -- overcast_front ...
  options:  --draft (half res, low samples, *_draft.png)   --out <dir>   --samples N   --exposure X
"""
import os
import sys
import time

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CLS_DIR = os.path.join(ROOT, "教室")
U = 0.05625

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRAFT = "--draft" in argv
OUT_DIR = os.path.join(CLS_DIR, "renders_overcast")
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
ALL_SHOTS = ["overcast_front", "overcast_board_right", "overcast_board_left", "overcast_screen",
             "overcast_window_side", "overcast_siyi_nap", "overcast_siyi_desk", "overcast_overview_cutaway"]
if not shots:
    shots = ALL_SHOTS

# name: (cam loc px, target px, lens mm, cutaway)
SHOTS = {
    "overcast_front": ((0.0, 128.0, 49.0), (0.0, -34.0, 17.0), 20.0, False),
    "overcast_window_side": ((-36.0, -48.0, 55.0), (30.0, 30.0, 12.0), 23.5, False),
    "overcast_siyi_desk": ((-6.0, 34.0, 41.0), (37.0, 88.0, 18.0), 28.0, False),
    "overcast_siyi_nap": ((68.0, 58.0, 40.0), (43.0, 85.0, 15.5), 30.0, False),
    "overcast_overview_cutaway": ((4.0, 196.0, 292.0), (0.0, 36.0, -2.0), 27.0, True),
    "overcast_board_right": ((-35.0, -17.0, 37.3), (-35.0, -52.2, 37.3), 28.0, False),
    "overcast_board_left": ((35.0, -17.0, 37.3), (35.0, -52.2, 37.3), 28.0, False),
    "overcast_screen": ((0.0, -24.0, 43.5), (0.0, -52.2, 37.3), 24.0, False),
}

# optional per-shot hide lists (name substrings, matched against object & collection names)
HIDE = {"overcast_screen": ["沈知夏"], "overcast_board_left": ["沈知夏"]}

scene = bpy.context.scene
cam = bpy.data.objects["Cam_Classroom"]
ceil = bpy.data.objects.get("CL_Ceiling")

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
    loc, tgt, lens, cutaway = SHOTS[name]
    cam.location = Vector(loc) * U
    d = Vector(tgt) * U - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    if ceil is not None:
        ceil.hide_render = cutaway
    if DRAFT:
        scene.render.resolution_x = 800
        scene.render.resolution_y = 500
        suffix = "_draft"
    else:
        scene.render.resolution_x = 1600
        scene.render.resolution_y = 1000
        suffix = ""
    hidden = []
    for sub in HIDE.get(name, []):
        for ob in bpy.data.objects:
            tags = [c.name for c in ob.users_collection] + [ob.name]
            if any(sub in t for t in tags) and not ob.hide_render:
                ob.hide_render = True
                hidden.append(ob)
    scene.render.filepath = os.path.join(OUT_DIR, name + suffix + ".png")
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[render] {name}{suffix} -> {scene.render.filepath}  ({time.time() - t0:.1f}s)")
    for ob in hidden:
        ob.hide_render = False