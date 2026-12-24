"""Secondary-motion previews for 思艺 (hair sway / blink / gaze; mouth stays closed).

Renders frame sequences into 角色/思艺/renders/motion/ and composes:
  strip_blink.png          5 face cells (330 px): Idle f18 open · f20 half · f22 CLOSED · f23 quarter · f25 open
  strip_gaze.png           3 face cells (270 px): Idle f13 rest · Idle f30 glint slides +1 px right · Wave f24 glint slides −1 px down (dark eyes never move)
  strip_mouth.png          5 face cells (180 px): the frames that used to be mouth-open peaks (Idle f15 · Idle f32 · Walk f15 · Run f6 · Wave f12) — all now show the same closed rose lip line
  strip_hair_idle.png      8 back cells (210 px): Idle f1,7,13,19,25,31,37,43  (slow drift)
  strip_hair_walk.png      8 back cells (210 px): Walk f1,4,7,10,13,16,19,22  (per-step sway)
  strip_hair_run.png       8 back cells (210 px): Run  f1,3,5,7,9,11,13,15   (trailing hair)
  single frames: blink_src_*, gaze_*, mouth_closed, hair_*_src_* (2x source renders, kept for reference)
  looping GIF previews: anim_idle.gif · anim_walk.gif · anim_run.gif · anim_wave.gif · anim_blink.gif
  (the mouth is no longer animated — the old anim_mouth.gif / mouth_open.png are deleted)

Usage: blender --background --factory-startup --python scripts/render_motion.py -- [--only strips,gif] [--samples N]
"""
import argparse
import os
import shutil
import sys
import tempfile

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "_pylib"))
from studio import setup_render, set_view  # noqa: E402
import poses  # noqa: E402
from paths import SIYI_BLEND, SIYI_RENDERS  # noqa: E402

OUT = os.path.join(SIYI_RENDERS, "motion")
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=SIYI_BLEND)
for _c in bpy.data.collections:
    _c.hide_viewport = False
    _c.hide_render = False
for _o in bpy.data.objects:
    _o.hide_viewport = False
    _o.hide_render = False
_npc = bpy.data.collections.get("NPC_Base")
if _npc is not None:
    _npc.hide_render = True
scene = bpy.context.scene
rig = bpy.data.objects["RIG_Protagonist"]

FACE = dict(az=0.0, elev=3.0, ortho=0.52, tz=1.545)
BACK = dict(az=180.0, elev=5.0, ortho=1.05, tz=1.22)
SIDE = dict(az=90.0, elev=4.0, ortho=1.05, tz=1.22)
RUN34 = dict(az=150.0, elev=8.0, ortho=1.05, tz=1.22)   # back 3/4: run lean + trailing hair read clearly


def reset():
    if rig.animation_data:
        rig.animation_data.action = None
    poses.reset_pose(rig)
    bpy.context.view_layer.update()


def shot(path, cam, res, action=None, frame=1, samples=48):
    reset()
    if action:
        poses.assign_action(rig, bpy.data.actions[action], frame)
    else:
        scene.frame_set(1)
    bpy.context.view_layer.update()
    setup_render(scene, res[0], res[1], samples)
    set_view(scene, azimuth=cam["az"], elev=cam["elev"], ortho_scale=cam["ortho"], target_z=cam["tz"])
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def compose_strip(files, cell, out, gap=0, bg=(19, 17, 24)):
    """Downsamples the 2x source renders to `cell` px and lays them out in one horizontal strip PNG."""
    from PIL import Image
    n = len(files)
    W = n * cell + (n - 1) * gap
    strip = Image.new("RGB", (W, cell), bg)
    for i, p in enumerate(files):
        im = Image.open(p).convert("RGB").resize((cell, cell), Image.LANCZOS)
        strip.paste(im, (i * (cell + gap), 0))
    strip.save(out)
    print("[motion] strip ->", out, strip.size)


def make_gif(frames, out, duration_ms, size=None, colors=160):
    from PIL import Image
    ims = [Image.open(p).convert("RGB") for p in frames]
    if size:
        ims = [im.resize(size, Image.LANCZOS) for im in ims]
    pims = [im.quantize(colors=colors, method=Image.MEDIANCUT, dither=Image.NONE) for im in ims]
    pims[0].save(out, save_all=True, append_images=pims[1:], duration=duration_ms, loop=0, optimize=False, disposal=1)
    print("[motion] gif ->", out, len(pims), "frames")


def strips(samples):
    tmp = tempfile.mkdtemp(prefix="motion_strip_")
    try:
        # ---- blink strip: 5 cells of 330 px (sources 660) --------------------------------
        fr = []
        for i, f in enumerate((18, 20, 22, 23, 25)):
            p = os.path.join(tmp, "blink_%02d.png" % i)
            shot(p, FACE, (660, 660), "Idle", f, samples)
            fr.append(p)
        compose_strip(fr, 330, os.path.join(OUT, "strip_blink.png"))
        # keep the closed-eye close-up as a stand-alone reference
        shutil.copyfile(fr[2], os.path.join(OUT, "face_blink_closed.png"))
        shutil.copyfile(fr[0], os.path.join(OUT, "face_open.png"))
        # ---- gaze strip: 3 cells of 270 px (sources 540) --------------------------------
        fr = []
        for nm, act, f in (("gaze_center", "Idle", 13), ("gaze_left", "Idle", 30), ("gaze_right", "Wave", 24)):
            p = os.path.join(tmp, nm + ".png")
            shot(p, FACE, (540, 540), act, f, samples)
            fr.append(p)
        compose_strip(fr, 270, os.path.join(OUT, "strip_gaze.png"))
        for p, nm in zip(fr, ("gaze_center", "gaze_left", "gaze_right")):
            shutil.copyfile(p, os.path.join(OUT, nm + ".png"))
        # ---- mouth strip: 5 cells of 180 px (sources 360) --------------------------------
        # The mouth is static (closed) now: show the frames that USED to be the open peaks of
        # each action — all five cells read as the same closed rose lip line.
        fr = []
        for i, (act, f) in enumerate((("Idle", 15), ("Idle", 32), ("Walk", 15), ("Run", 6), ("Wave", 12))):
            p = os.path.join(tmp, "mouth_%02d.png" % i)
            shot(p, FACE, (360, 360), act, f, samples)
            fr.append(p)
        compose_strip(fr, 180, os.path.join(OUT, "strip_mouth.png"))
        shutil.copyfile(fr[0], os.path.join(OUT, "mouth_closed.png"))
        for stale in ("mouth_open.png", "anim_mouth.gif"):
            sp = os.path.join(OUT, stale)
            if os.path.exists(sp):
                os.remove(sp)
        # ---- hair strips: 8 cells of 210 px (sources 420) --------------------------------
        def hair_strip(tag, cam, act, frames, save_rest=None):
            fr = []
            for i, f in enumerate(frames):
                p = os.path.join(tmp, "%s_%02d.png" % (tag, i))
                shot(p, cam, (420, 420), act, f, samples)
                fr.append(p)
            compose_strip(fr, 210, os.path.join(OUT, "strip_hair_%s.png" % tag))
        hair_strip("idle", BACK, "Idle", (1, 7, 13, 19, 25, 31, 37, 43))
        hair_strip("walk", BACK, "Walk", (1, 4, 7, 10, 13, 16, 19, 22))
        hair_strip("run", RUN34, "Run", (1, 3, 5, 7, 9, 11, 13, 15))
        # extra stand-alone close-ups (not on the sheet): rest, wave 3/4, run back 3/4, run side flight
        shot(os.path.join(OUT, "hair_rest_back.png"), BACK, (420, 420), None, 1, samples)
        shot(os.path.join(OUT, "hair_wave_10_34.png"), dict(az=-32.0, elev=6.0, ortho=1.45, tz=1.16), (420, 420), "Wave", 10, samples)
        shot(os.path.join(OUT, "hair_run_5_side.png"), dict(az=90.0, elev=4.0, ortho=1.25, tz=1.25), (600, 600), "Run", 5, samples)
        shot(os.path.join(OUT, "hair_run_5_back34.png"), RUN34, (420, 420), "Run", 5, samples)
        print("[motion] strips done")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def gifs(samples):
    tmp = tempfile.mkdtemp(prefix="motion_gif_")
    try:
        FULL = (384, 480)
        cam_full = dict(az=-30.0, elev=6.0, ortho=2.62, tz=1.05)
        # idle: 24 frames (every 2nd frame of the 48-frame loop) shown at 12 fps -> 2.0 s
        fr = []
        for k, f in enumerate(range(1, 49, 2)):
            p = os.path.join(tmp, "idle_%02d.png" % k)
            shot(p, cam_full, FULL, "Idle", f, samples)
            fr.append(p)
        make_gif(fr, os.path.join(OUT, "anim_idle.gif"), 83, FULL)
        # walk: 24 frames at 24 fps -> 1.0 s
        fr = []
        for k, f in enumerate(range(1, 25)):
            p = os.path.join(tmp, "walk_%02d.png" % k)
            shot(p, cam_full, FULL, "Walk", f, samples)
            fr.append(p)
        make_gif(fr, os.path.join(OUT, "anim_walk.gif"), 42, FULL)
        # run: 16 frames at 24 fps -> 0.67 s
        fr = []
        for k, f in enumerate(range(1, 17)):
            p = os.path.join(tmp, "run_%02d.png" % k)
            shot(p, cam_full, FULL, "Run", f, samples)
            fr.append(p)
        make_gif(fr, os.path.join(OUT, "anim_run.gif"), 42, FULL)
        # wave: 18 frames (every 2nd frame) at 12 fps -> 1.5 s
        fr = []
        for k, f in enumerate(range(1, 37, 2)):
            p = os.path.join(tmp, "wave_%02d.png" % k)
            shot(p, cam_full, FULL, "Wave", f, samples)
            fr.append(p)
        make_gif(fr, os.path.join(OUT, "anim_wave.gif"), 83, FULL)
        # blink close-up: Idle f14..f26, 12 frames at 12 fps -> 1.0 s
        fr = []
        for k, f in enumerate(range(14, 26)):
            p = os.path.join(tmp, "blink_%02d.png" % k)
            shot(p, FACE, FULL, "Idle", f, samples)
            fr.append(p)
        make_gif(fr, os.path.join(OUT, "anim_blink.gif"), 83, FULL)
        # mouth close-up GIF removed: the mouth is no longer animated (always closed)
        stale_gif = os.path.join(OUT, "anim_mouth.gif")
        if os.path.exists(stale_gif):
            os.remove(stale_gif)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("[motion] gifs done")


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="strips,gif")
    ap.add_argument("--samples", type=int, default=48)
    args = ap.parse_args(argv)
    todo = {s.strip() for s in args.only.split(",")}
    if "strips" in todo:
        strips(args.samples)
    if "gif" in todo:
        gifs(min(args.samples, 24))
    print("[motion] done")