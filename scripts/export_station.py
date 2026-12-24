"""Export 车站/车站.blend to 车站/exports/mingde_erzhong_station.glb (meshes + armatures + packed textures).
The train is placed just arriving at the platform end (nose X=310) so the GLB shows it; the hand-ticket
plane (hidden prop used only in the ticket shot) is skipped.
Run:  blender -b 车站/车站.blend --python scripts/export_station.py
"""
import os
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "车站", "exports", "mingde_erzhong_station.glb")
os.makedirs(os.path.dirname(OUT), exist_ok=True)

U = 0.05625
scene = bpy.context.scene

# park -> arriving (nose at X=310 px) so the train is visible in the export
try:
    park = float(scene["train_park_x"])
except Exception:
    park = 620.0
train_coll = bpy.data.collections.get("Station_Train")
if train_coll is not None:
    dx = (310.0 - park) * U
    for ob in train_coll.objects:
        ob.location.x += dx

for img in bpy.data.images:
    if img.source == "FILE" and img.packed_file is None and img.filepath:
        try:
            img.pack()
        except Exception as e:
            print("[export] pack skip", img.name, e)

counts = {"MESH": 0, "ARMATURE": 0}
for ob in bpy.data.objects:
    sel = ob.type in counts and ob.name != "ST_Sign_TicketHand"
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