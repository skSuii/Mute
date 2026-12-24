"""Renders all individual shots into the per-character folders:
  角色/思艺/renders/  (protag turnaround + pose tests)
  角色/路人/renders/  (npc turnaround + pose tests)

Usage:
  blender --background --python scripts/render_views.py -- [--shots all|name1,name2] [--samples N] [--scale F]
"""
import argparse
import os
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from studio import setup_render, set_view  # noqa: E402
import poses  # noqa: E402
from paths import SIYI_BLEND, LUREN_BLEND, SIYI_RENDERS, LUREN_RENDERS  # noqa: E402

RENDER_DIR = {"protag": SIYI_RENDERS, "npc": LUREN_RENDERS}
for _d in RENDER_DIR.values():
    os.makedirs(_d, exist_ok=True)

scene = None


def load_who(who):
    """Open the standalone scene of the character being rendered (the old dual-character
    master 主场景/voxel_characters.blend was deleted; no master scene is needed)."""
    global scene
    path = SIYI_BLEND if who == "protag" else LUREN_BLEND
    bpy.ops.wm.open_mainfile(filepath=path)
    # viewport-only hiding saved in the .blend must never affect renders
    for _c in bpy.data.collections:
        _c.hide_viewport = False
        _c.hide_render = False
    for _o in bpy.data.objects:
        _o.hide_viewport = False
        _o.hide_render = False
    scene = bpy.context.scene
    setup_render(scene, 960, 1200, 96)  # EEVEE; per-shot overrides applied in render_shot()

# ----------------------------------------------------------------------------
# Shot list
# ----------------------------------------------------------------------------
SHOTS = [
    # protagonist T-pose turnaround
    dict(name="protag_front", who="protag", res=(960, 1200), samples=96, az=0.0, elev=5.0, ortho=2.75, tz=1.03),
    dict(name="protag_side", who="protag", res=(960, 1200), samples=96, az=90.0, elev=5.0, ortho=2.75, tz=1.03),
    dict(name="protag_back", who="protag", res=(960, 1200), samples=96, az=180.0, elev=5.0, ortho=2.75, tz=1.03),
    dict(name="protag_three_quarter", who="protag", res=(960, 1200), samples=96, az=38.0, elev=9.0, ortho=2.75, tz=1.03),
    # npc T-pose turnaround
    dict(name="npc_front", who="npc", res=(960, 1200), samples=96, az=0.0, elev=5.0, ortho=2.75, tz=1.03),
    dict(name="npc_side", who="npc", res=(960, 1200), samples=96, az=90.0, elev=5.0, ortho=2.75, tz=1.03),
    dict(name="npc_back", who="npc", res=(960, 1200), samples=96, az=180.0, elev=5.0, ortho=2.75, tz=1.03),
    dict(name="npc_three_quarter", who="npc", res=(960, 1200), samples=96, az=-38.0, elev=9.0, ortho=2.75, tz=1.03),
    # protagonist pose tests
    dict(name="pose_protag_idle", who="protag", res=(880, 1100), samples=80, az=-30.0, elev=6.0, ortho=2.62, tz=1.05, rig="RIG_Protagonist", action="Idle", frame=13),
    dict(name="pose_protag_walk", who="protag", res=(880, 1100), samples=80, az=-35.0, elev=6.0, ortho=2.62, tz=1.05, rig="RIG_Protagonist", action="Walk", frame=1),
    dict(name="pose_protag_run", who="protag", res=(880, 1100), samples=80, az=-52.0, elev=6.0, ortho=2.62, tz=1.05, rig="RIG_Protagonist", action="Run", frame=1),
    dict(name="pose_protag_wave", who="protag", res=(880, 1100), samples=80, az=-22.0, elev=6.0, ortho=2.62, tz=1.05, rig="RIG_Protagonist", action="Wave", frame=1),
    # npc pose tests (same actions / rig standard)
    dict(name="pose_npc_idle", who="npc", res=(720, 900), samples=64, az=-30.0, elev=6.0, ortho=2.62, tz=1.05, rig="RIG_NPC", action="NPC_Idle", frame=13),
    dict(name="pose_npc_walk", who="npc", res=(720, 900), samples=64, az=-35.0, elev=6.0, ortho=2.62, tz=1.05, rig="RIG_NPC", action="NPC_Walk", frame=1),
    dict(name="pose_npc_run", who="npc", res=(720, 900), samples=64, az=-52.0, elev=6.0, ortho=2.62, tz=1.05, rig="RIG_NPC", action="NPC_Run", frame=1),
    dict(name="pose_npc_wave", who="npc", res=(720, 900), samples=64, az=-22.0, elev=6.0, ortho=2.62, tz=1.05, rig="RIG_NPC", action="NPC_Wave", frame=1),
    # extra: protagonist rig/back 3/4 detail + npc A-pose comparison (extra views)
    dict(name="protag_three_quarter_back", who="protag", res=(960, 1200), samples=96, az=142.0, elev=9.0, ortho=2.75, tz=1.03),
    dict(name="npc_three_quarter_back", who="npc", res=(960, 1200), samples=96, az=142.0, elev=9.0, ortho=2.75, tz=1.03),
    # protagonist secondary-motion showcase: hair sway, blink, gaze (思艺 only)
    dict(name="pose_protag_idle_blink", who="protag", res=(880, 1100), samples=80, az=-30.0, elev=6.0, ortho=2.62, tz=1.05, rig="RIG_Protagonist", action="Idle", frame=22),
    dict(name="pose_protag_idle_glance", who="protag", res=(880, 1100), samples=80, az=-30.0, elev=6.0, ortho=2.62, tz=1.05, rig="RIG_Protagonist", action="Idle", frame=30),
    dict(name="pose_protag_run_flight", who="protag", res=(880, 1100), samples=80, az=90.0, elev=6.0, ortho=2.62, tz=1.05, rig="RIG_Protagonist", action="Run", frame=5),
    dict(name="pose_protag_wave_blink", who="protag", res=(880, 1100), samples=80, az=-22.0, elev=6.0, ortho=2.62, tz=1.05, rig="RIG_Protagonist", action="Wave", frame=15),
    dict(name="protag_back_idle", who="protag", res=(880, 1100), samples=80, az=158.0, elev=6.0, ortho=2.62, tz=1.05, rig="RIG_Protagonist", action="Idle", frame=13),
    dict(name="protag_face_open", who="protag", res=(720, 720), samples=96, az=0.0, elev=3.0, ortho=0.52, tz=1.545, rig="RIG_Protagonist", action="Idle", frame=13),
    dict(name="protag_face_blink", who="protag", res=(720, 720), samples=96, az=0.0, elev=3.0, ortho=0.52, tz=1.545, rig="RIG_Protagonist", action="Idle", frame=22),
    dict(name="protag_face_gaze", who="protag", res=(720, 720), samples=96, az=0.0, elev=3.0, ortho=0.52, tz=1.545, rig="RIG_Protagonist", action="Idle", frame=30),
    dict(name="protag_face_mouth", who="protag", res=(720, 720), samples=96, az=0.0, elev=3.0, ortho=0.52, tz=1.545, rig="RIG_Protagonist", action="Idle", frame=15),
]


def show_only(which):
    # standalone scenes only contain their own character collection — toggle whichever exist
    for key, cname in (("protag", "Protagonist"), ("npc", "NPC_Base")):
        c = bpy.data.collections.get(cname)
        if c is not None:
            c.hide_render = (which != key)


def reset_all():
    for rn in ("RIG_Protagonist", "RIG_NPC"):
        rig = bpy.data.objects.get(rn)
        if rig is None:
            continue
        if rig.animation_data:
            rig.animation_data.action = None
        poses.reset_pose(rig)
    bpy.context.view_layer.update()


def render_shot(shot, samples_override=None, scale=1.0):
    reset_all()
    show_only(shot["who"])
    if shot.get("rig"):
        rig = bpy.data.objects[shot["rig"]]
        act = bpy.data.actions[shot["action"]]
        poses.assign_action(rig, act, shot["frame"])
    else:
        scene.frame_set(1)
    bpy.context.view_layer.update()
    w, h = shot["res"]
    w, h = int(round(w * scale)), int(round(h * scale))
    setup_render(scene, w, h, samples_override or shot["samples"])
    set_view(scene, azimuth=shot["az"], elev=shot["elev"], ortho_scale=shot["ortho"], target_z=shot["tz"])
    out = os.path.join(RENDER_DIR[shot["who"]], shot["name"] + ".png")
    scene.render.filepath = out
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[render] {shot['name']} {w}x{h} {time.time() - t0:.1f}s -> {out}")


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="all")
    ap.add_argument("--samples", type=int, default=0)
    ap.add_argument("--scale", type=float, default=1.0)
    args = ap.parse_args(argv)
    if args.shots == "all":
        todo = SHOTS
    else:
        names = set(args.shots.split(","))
        todo = [s for s in SHOTS if s["name"] in names]
    print(f"[render] {len(todo)} shots")
    for who in ("protag", "npc"):
        group = [s for s in todo if s["who"] == who]
        if not group:
            continue
        load_who(who)
        for s in group:
            render_shot(s, args.samples or None, args.scale)
    print("[render] done")
