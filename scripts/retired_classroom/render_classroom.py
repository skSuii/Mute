"""Render camera shots of 教室/教室.blend with EEVEE.

Usage:
  blender -b 教室/教室.blend --python scripts/render_classroom.py -- overview_cutaway front_view ...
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
OUT_DIR = os.path.join(CLS_DIR, "renders")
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
    shots = ["overview_cutaway", "front_view", "window_side", "siyi_desk", "back_wall", "teacher_podium"]

# name: (cam loc px, target px, lens mm, cutaway)   -- v4 room: x -87..87, y -52..140, z 0..62
SHOTS = {
    "overview_cutaway": ((4.0, 196.0, 292.0), (0.0, 36.0, -2.0), 27.0, True),
    "front_view": ((0.0, 128.0, 49.0), (0.0, -34.0, 17.0), 20.0, False),
    "window_side": ((-36.0, -48.0, 55.0), (30.0, 30.0, 12.0), 23.5, False),
    "siyi_desk": ((-4.0, 38.0, 41.0), (37.0, 88.5, 18.5), 28.0, False),
    "back_wall": ((-32.0, 6.0, 50.0), (2.0, 140.0, 30.0), 20.0, False),
    "teacher_podium": ((8.0, 36.0, 43.0), (14.5, -45.5, 23.0), 27.0, False),
    "nook": ((-40.0, 74.0, 40.0), (-74.0, 102.0, 16.0), 18.0, False),
    "door_side": ((64.0, 108.0, 46.0), (-80.0, -6.0, 22.0), 21.0, False),
}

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
for k in ("HighQuality", "Standard"):
    pass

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
    scene.render.filepath = os.path.join(OUT_DIR, name + suffix + ".png")
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[render] {name}{suffix} -> {scene.render.filepath}  ({time.time() - t0:.1f}s)")