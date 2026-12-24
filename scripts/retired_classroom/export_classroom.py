"""Export 教室/教室.blend to 教室/exports/classroom_g10_class3.glb (meshes + armatures + packed textures).
Run:  blender -b 教室/教室.blend --python scripts/export_classroom.py
"""
import os
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "教室", "exports", "classroom_g10_class3.glb")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

# make sure textures are packed into the .blend so the GLB is self-contained
for img in bpy.data.images:
    if img.source == "FILE" and img.packed_file is None and img.filepath:
        try:
            img.pack()
        except Exception as e:
            print("[export] pack skip", img.name, e)

counts = {"MESH": 0, "ARMATURE": 0}
for ob in bpy.data.objects:
    sel = ob.type in counts
    ob.hide_set(False)
    ob.select_set(sel)
    if sel:
        counts[ob.type] += 1
print("[export] selected", counts)

t0 = time.time()
kwargs = dict(filepath=OUT, export_format="GLB", use_selection=True, export_animations=False,
              export_lights=False, export_cameras=False, export_apply=False, export_texcoords=True,
              export_normals=True, export_materials="EXPORT", export_yup=True)
try:
    bpy.ops.export_scene.gltf(**kwargs)
except TypeError as e:
    print("[export] retry with minimal kwargs:", e)
    bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True)
print(f"[export] done in {time.time() - t0:.1f}s -> {OUT}  size={os.path.getsize(OUT) / 1e6:.1f} MB")