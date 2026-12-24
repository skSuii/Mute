"""Numeric checks: lowest deformed vertex per animation frame (ground contact), plus part stats.
Checks each standalone character scene (角色/思艺/思艺.blend and 角色/路人/路人.blend);
the old dual-character master 主场景/voxel_characters.blend was deleted."""
import bpy, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import poses
from paths import SIYI_BLEND, LUREN_BLEND

SPECS = [
    (SIYI_BLEND, "思艺", [("RIG_Protagonist", "Protagonist", [
        ("Idle", [1, 13, 25, 37]), ("Walk", [1, 7, 13, 19]),
        ("Run", [1, 5, 9, 13]), ("Wave", [1, 10, 19, 28])])]),
    (LUREN_BLEND, "路人", [("RIG_NPC", "NPC_Base", [
        ("NPC_Walk", [1, 7, 13, 19]), ("NPC_Run", [1, 5, 9, 13]), ("NPC_Wave", [1, 10])])]),
]


def minz_for(coll_name):
    dg = bpy.context.evaluated_depsgraph_get()
    mz = 1e9
    who = ""
    for ob in bpy.data.collections[coll_name].objects:
        if ob.type != "MESH":
            continue
        eo = ob.evaluated_get(dg)
        me = eo.to_mesh()
        for v in me.vertices:
            w = eo.matrix_world @ v.co
            if w.z < mz:
                mz = w.z
                who = ob.name
        eo.to_mesh_clear()
    return mz, who


for blend, char_label, specs in SPECS:
    bpy.ops.wm.open_mainfile(filepath=blend)
    for _c in bpy.data.collections:
        _c.hide_viewport = False
    for _o in bpy.data.objects:
        _o.hide_viewport = False
    print(f"=== {char_label} · {os.path.basename(blend)} ===")
    for rn, cn, acts in specs:
        rig = bpy.data.objects[rn]
        for an, frames in acts:
            act = bpy.data.actions[an]
            for f in frames:
                poses.assign_action(rig, act, f)
                bpy.context.view_layer.update()
                mz, who = minz_for(cn)
                print(f"GROUND {an:9s} f{f:02d}: min_z={mz*100:6.2f} cm  ({mz/0.05625:5.2f} px) lowest={who}")
        rig.animation_data.action = None
        poses.reset_pose(rig)

    # mesh stats
    print("STATS", char_label)
    tot_v = tot_f = 0
    for ob in sorted(bpy.data.collections[specs[0][1]].objects, key=lambda o: o.name):
        if ob.type == "MESH":
            v, f = len(ob.data.vertices), len(ob.data.polygons)
            tot_v += v
            tot_f += f
            print(f"  {specs[0][1]:12s} {ob.name:16s} verts={v:4d} faces={f:4d} mats={[m.name for m in ob.data.materials]} vgroups={[g.name for g in ob.vertex_groups]}")
    print("TOTAL verts", tot_v, "faces", tot_f)