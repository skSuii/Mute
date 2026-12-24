"""Structural check for the 50 voxel items in 物品/ (v10).

Run:  blender --background --factory-startup --python scripts/check_items.py

Per item it verifies:
  * 物品/<名>/<名>.blend exists and loads with exactly one scene named <名>
  * the scene has one collection named <名> holding the objects
  * there is exactly one voxel mesh object named <名> (plus, for texture items, one plane)
  * the voxel object has identity transform (unit loc/rot/scale)
  * xy bounding box is centred on the origin
  * anchor: 'floor' -> min z == 0 ; 'center' -> z centre == 0
  * texture planes use a packed image (no external dependency)
  * scene custom prop version == v10 ; renders/<名>.png exists and is 720x720
Exit code 0 only when 50/50 pass.
"""
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import build_items as BI  # noqa: E402
from paths import ITEMS_DIR  # noqa: E402

TOL = 1e-3          # metres
XY_TOL = 2e-3


def world_bbox(ob):
    mw = ob.matrix_world
    pts = [mw @ v.co for v in ob.data.vertices]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def check_one(spec):
    name = spec["name"]
    errs = []
    info = {}
    blend = os.path.join(ITEMS_DIR, name, name + ".blend")
    render = os.path.join(ITEMS_DIR, name, "renders", name + ".png")
    if not os.path.isfile(blend):
        return ["missing blend"], info
    bpy.ops.wm.open_mainfile(filepath=blend, load_ui=False)

    if len(bpy.data.scenes) != 1:
        errs.append("scenes=%d" % len(bpy.data.scenes))
    scene = bpy.data.scenes[0] if bpy.data.scenes else None
    if scene is None or scene.name != name:
        errs.append("scene name %r != %r" % (scene.name if scene else None, name))
    if scene is not None:
        if scene.get("version") != "v10":
            errs.append("version=%r" % scene.get("version"))
        top = list(scene.collection.children)
        if len(top) != 1 or top[0].name != name:
            errs.append("collections=%r" % [c.name for c in top])
        else:
            objs = list(top[0].objects)
            meshes = [o for o in objs if o.type == "MESH"]
            main = [o for o in meshes if o.name == name]
            if len(main) != 1:
                errs.append("main mesh named %r not found among %r" % (name, [o.name for o in meshes]))
            else:
                ob = main[0]
                loc = ob.location
                if max(abs(v) for v in loc) > TOL:
                    errs.append("loc=%s" % (tuple(round(v, 5) for v in loc),))
                eul = ob.rotation_euler
                if max(abs(v) for v in eul) > TOL:
                    errs.append("rot=%s" % (tuple(round(v, 5) for v in eul),))
                if max(abs(s - 1.0) for s in ob.scale) > TOL:
                    errs.append("scale=%s" % (tuple(round(v, 5) for v in ob.scale),))
                x0, x1, y0, y1, z0, z1 = world_bbox(ob)
                cx = 0.5 * (x0 + x1)
                cy = 0.5 * (y0 + y1)
                if abs(cx) > XY_TOL or abs(cy) > XY_TOL:
                    errs.append("xy centre=(%.4f, %.4f)" % (cx, cy))
                if spec["anchor"] == "floor":
                    if abs(z0) > XY_TOL:
                        errs.append("floor min z=%.4f" % z0)
                else:
                    if abs(0.5 * (z0 + z1)) > XY_TOL:
                        errs.append("centre z mid=%.4f" % (0.5 * (z0 + z1)))
                info["verts"] = len(ob.data.vertices)
                info["polys"] = len(ob.data.polygons)
                info["dims"] = (round((x1 - x0) * 100, 1), round((y1 - y0) * 100, 1), round((z1 - z0) * 100, 1))
                info["mats"] = len(ob.data.materials)
            others = [o for o in meshes if o.name != name]
            if len(others) != (1 if spec["tex"] else 0):
                errs.append("extra meshes=%r" % [o.name for o in others])
            n_tex = 0
            for o in others:
                if o.type != "MESH":
                    continue
                if len(o.data.polygons) != 1:
                    errs.append("plane %r has %d polys" % (o.name, len(o.data.polygons)))
                for m in o.data.materials:
                    if not m or not m.use_nodes:
                        errs.append("plane material missing")
                        continue
                    tex_nodes = [n for n in m.node_tree.nodes if n.type == "TEX_IMAGE"]
                    if not tex_nodes:
                        continue          # plain colour slot (character-coloured sub-mesh)
                    n_tex += 1
                    img = tex_nodes[0].image
                    if img is None:
                        errs.append("plane image missing")
                    elif img.packed_file is None:
                        errs.append("image %r not packed" % img.name)
                info["plane"] = o.name
            if spec["tex"] and n_tex != 1:
                errs.append("textured plane slots=%d" % n_tex)
    if not os.path.isfile(render):
        errs.append("missing render")
    else:
        raw = open(render, "rb").read(24)
        if raw[:8] != b"\x89PNG\r\n\x1a\n":
            errs.append("render not png")
        else:
            w = int.from_bytes(raw[16:20], "big")
            h = int.from_bytes(raw[20:24], "big")
            if (w, h) != (720, 720):
                errs.append("render %dx%d" % (w, h))
    return errs, info


def main():
    specs = BI.ITEMS
    ok = 0
    fails = []
    tot_v = 0
    for spec in specs:
        errs, info = check_one(spec)
        if errs:
            fails.append((spec["name"], errs))
            print("[check] FAIL %s: %s" % (spec["name"], "; ".join(errs)))
        else:
            ok += 1
            tot_v += info.get("verts", 0)
            print("[check] ok   %-6s verts=%-6d polys=%-6d dims=%s cm" %
                  (spec["name"], info.get("verts", 0), info.get("polys", 0), info.get("dims")))
    print("[check] ============================================================")
    print("[check] %d / %d items pass  (total verts %d, avg %d)" %
          (ok, len(specs), tot_v, tot_v // max(1, ok)))
    if fails:
        print("[check] FAILED: %s" % ", ".join(n for n, _ in fails))
        sys.exit(1)
    print("[check] ALL PASS")


if __name__ == "__main__":
    main()