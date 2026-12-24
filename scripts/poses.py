"""Pose library + actions (Idle / Walk / Run / Wave) for the protagonist and NPC rigs.

Conventions (armature space, character faces -Y, character's left = +X):
  rotations are given as [(axis, degrees), ...] in rest-aligned armature axes,
  applied in list order (first element first) and converted into each bone's local rest frame.
  hips_loc is an armature-space offset in skin pixels (1 px = 0.05625 m).
"""
import math

import bpy
from mathutils import Quaternion, Vector

U = 0.05625
AX = {"X": Vector((1, 0, 0)), "Y": Vector((0, 1, 0)), "Z": Vector((0, 0, 1))}


# ----------------------------------------------------------------------------
# Low-level rig helpers
# ----------------------------------------------------------------------------
def _axis_quat(ax, deg):
    v = AX[ax] if isinstance(ax, str) else Vector(ax)
    return Quaternion(v, math.radians(deg))


def _q_from_rots(rots):
    q = Quaternion((1, 0, 0, 0))
    for ax, deg in rots:
        q = _axis_quat(ax, deg) @ q
    return q


def set_bone_rot(pb, rots):
    B = pb.bone.matrix_local.to_quaternion()
    q = _q_from_rots(rots)
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (B.inverted() @ q @ B).normalized()


def set_bone_offset(pb, offset_px):
    B = pb.bone.matrix_local.to_quaternion()
    pb.location = B.inverted() @ (Vector(offset_px) * U)


def reset_pose(rig):
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)


def apply_pose(rig, pose):
    reset_pose(rig)
    for name, rots in pose.get("bones", {}).items():
        if name in rig.pose.bones:
            set_bone_rot(rig.pose.bones[name], rots)
    if "hips_loc" in pose and "hips" in rig.pose.bones:
        set_bone_offset(rig.pose.bones["hips"], pose["hips_loc"])
    if "root_loc" in pose and "root" in rig.pose.bones:
        set_bone_offset(rig.pose.bones["root"], pose["root_loc"])


# ----------------------------------------------------------------------------
# Pose building blocks
# ----------------------------------------------------------------------------
def scarf_rots(sf, sb, sb1=0.0):
    """sf = (front.02, .03, .04, .05) X rotations, sb = (back.02, .03), sb1 = back.01."""
    d = {
        "scarf_front.02": [("X", sf[0])],
        "scarf_front.03": [("X", sf[1])],
        "scarf_front.04": [("X", sf[2])],
        "scarf_front.05": [("X", sf[3])],
        "scarf_back.02": [("X", sb[0])],
        "scarf_back.03": [("X", sb[1])],
    }
    if sb1:
        d["scarf_back.01"] = [("X", sb1)]
    return d


def arm_rots(side, down_y, swing_x=0.0, elbow=10.0, hand_z=3.0, lift=0.0):
    """Standard arm: down_y = Y angle (L positive, R negative); swing_x negative = forward;
    elbow = forward bend degrees; lift = forearm up-bend degrees (for wave)."""
    s = 1.0 if side == "L" else -1.0
    d = {
        f"upper_arm.{side}": [("Y", down_y), ("X", swing_x)],
        f"forearm.{side}": ([("Z", -elbow * s), ("Y", -lift * s)] if elbow and lift else
                            ([("Z", -elbow * s)] if elbow else [("Y", -lift * s)])),
        f"hand.{side}": [("Z", -hand_z * s)],
    }
    return d


# ----------------------------------------------------------------------------
# Secondary motion (思艺 only — `RIG_NPC` owns none of these bones, and
# apply_pose / build_action silently skip bones a rig does not have)
# ----------------------------------------------------------------------------
EYE_BONES = ("eye.L", "eye.R")          # dark eye blocks: blink only (scale Z)
GLINT_BONES = ("glint.L", "glint.R")    # 1x1 white highlight blocks: slide inside the eye (gaze)
MOUTH_BONE = "mouth"
# Skipped by the main key pass and NEVER keyed by any track: the mouth stays at its rest
# pose (scale 1,1,1 = closed rose lip line, deep cavity hidden inside it) in every action.
FACE_BONES = EYE_BONES + GLINT_BONES + (MOUTH_BONE,)


def hair_pose(bx=(0.0, 0.0, 0.0), by=(0.0, 0.0, 0.0), lock=(0.0, 0.0), bangs=0.0):
    """Small hair sway rotations (degrees, armature axes) for the hair bones:
      bx    hair_back.01/.02/.03 X   (+ swings the back hair backward, away from the body;
                                      - swings it forward, toward the body / scarf)
      by    hair_back.01/.02/.03 Y   (+ swings the tips to the character's right, -X)
      lock  hair_lock.L / .R      X   (+ tucks the face-framing side locks back toward the body)
      bangs hair_bangs            X   (+ tucks the fringe tips back toward the forehead)
    Amplitudes are deliberately small (a few degrees per link, phase-lagged down the
    hair_back chain) so the hair only hints at air movement / follow-through."""
    d = {}
    for i, n in enumerate(("hair_back.01", "hair_back.02", "hair_back.03")):
        d[n] = [("X", bx[i]), ("Y", by[i])]
    d["hair_lock.L"] = [("X", lock[0])]
    d["hair_lock.R"] = [("X", lock[1])]
    d["hair_bangs"] = [("X", bangs)]
    return d


def eye_track(frames):
    """Absolute key track for both dark eye bones — BLINK ONLY.
    frames = [(frame, open_scale_z), ...] sorted by frame.
    The eye bones point +Y with roll 0 (identity rest frame), so pose-bone scale
    (1, 1, sz) squashes the 2x3-px eye block (2-px lash row + 2x2 ink-black eye) about its bottom edge (z 26.0):
    sz 1.0 = open, 0.10 = closed-eye lash line. The eye bones never translate — the
    black eye stays put, it only opens and closes. Both eyes share the same keys."""
    keys = []
    for f, sz in sorted(frames, key=lambda k: k[0]):
        keys.append((f, {"loc": (0.0, 0.0, 0.0), "scale": (1.0, 1.0, sz)}))
    return {"eye.L": keys, "eye.R": keys}


GLINT_RANGE_X = (0.0, 1.0)     # px from rest: highlight slides to the other column of the 2-px eye
GLINT_RANGE_Z = (-1.0, 0.0)    # px from rest: highlight slides to the lower row of the 2-px open eye


def glint_track(frames):
    """Absolute key track for the two highlight bones — GAZE (the white glint moves).
    frames = [(frame, dx_px, dz_px), ...] sorted by frame, offsets from the rest texel
    (UPPER-LEFT of each 2x2 ink-black eye). The glint bones are +Y / roll-0 children
    of eye.L/.R, so pose-bone location is an armature-space offset in px (and a parent
    blink still squashes the glint together with the eye). Valid range: dx 0…+1.0 px
    (left column → right column, i.e. toward +X = her left), dz −1.0…0 px (upper row →
    lower row); the 1x1-px highlight always stays fully inside the fixed 2x2-px eye."""
    keys = []
    for f, dx, dz in sorted(frames, key=lambda k: k[0]):
        dx = max(GLINT_RANGE_X[0], min(GLINT_RANGE_X[1], dx))
        dz = max(GLINT_RANGE_Z[0], min(GLINT_RANGE_Z[1], dz))
        keys.append((f, {"loc": (dx, 0.0, dz), "scale": (1.0, 1.0, 1.0)}))
    return {"glint.L": keys, "glint.R": keys}


# ----------------------------------------------------------------------------
# IDLE (48-frame loop @ 24 fps)
# ----------------------------------------------------------------------------
def _idle_pose(dz, spine_x, chest_x, head, arm_y, elbow, sf, sb, hair=None):
    d = {
        "hips_loc": (0.0, 0.0, dz),
        "bones": {
            "spine": [("X", spine_x)],
            "chest": [("X", chest_x)],
            "neck": [("X", -1.0)],
            "head": [("X", head[0]), ("Y", head[1]), ("Z", head[2])],
        },
    }
    d["bones"].update(arm_rots("L", arm_y, -2.0, elbow, 3.0))
    d["bones"].update(arm_rots("R", -arm_y, -2.0, elbow, 3.0))
    d["bones"].update(scarf_rots(sf, sb))
    if hair is not None:
        d["bones"].update(hair_pose(*hair))
    return d


def idle_def():
    # slow, soft hair drift: one lazy circle per 48-frame loop, lagging link by link
    # (bx backward, by lateral) — reads as a light breeze / breathing follow-through
    h1 = ((0.6, 0.3, 0.0), (1.0, 0.7, 0.3), (0.8, 0.5), 0.7)
    h13 = ((1.3, 1.2, 1.0), (0.0, 0.6, 0.9), (1.5, 1.3), 1.6)
    h25 = ((0.6, 1.0, 1.3), (-1.0, -0.5, 0.2), (0.6, 0.9), 0.8)
    h37 = ((-0.2, -0.1, 0.3), (-0.2, -0.9, -0.9), (-0.2, 0.0), -0.2)
    k1 = _idle_pose(0.0, 2.0, 0.0, (3.0, -4.0, 2.0), 68.0, 10.0, (1.0, -1.0, -2.0, -1.0), (2.0, 3.0), h1)
    k13 = _idle_pose(0.10, 1.2, -1.5, (2.0, -4.5, 2.0), 67.1, 11.5, (2.5, 0.5, -0.5, 1.0), (4.0, 5.5), h13)
    k25 = _idle_pose(0.0, 2.0, 0.0, (3.5, -4.0, 2.0), 68.0, 10.0, (1.0, -1.5, -2.5, -1.5), (2.0, 3.0), h25)
    k37 = _idle_pose(0.02, 2.6, 0.9, (3.8, -4.2, 2.6), 68.7, 9.0, (-0.5, -3.5, -4.5, -3.5), (0.5, 1.0), h37)
    keys = [(1, k1), (13, k13), (25, k25), (37, k37), (49, k1)]
    # eyes: blink only — the dark eye blocks never slide (closed f22, f42)
    eyes = eye_track([
        (1, 1.0), (18, 1.0), (22, 0.10), (25, 1.0), (39, 1.0), (42, 0.10), (45, 1.0), (49, 1.0),
    ])
    # glint: the white highlight is what moves when she glances — it slides inside the
    # fixed ink-black eye from the rest texel (upper-left) one column to the RIGHT
    # (+1.0 px) from f26 to f34 (glance to her left, +X) and comes back at f38
    glint = glint_track([
        (1, 0.0, 0.0), (25, 0.0, 0.0), (28, 1.0, 0.0), (34, 1.0, 0.0), (38, 0.0, 0.0), (49, 0.0, 0.0),
    ])
    # mouth: NOT animated — stays at rest (closed lip line) for the whole loop
    # NPC has no eye / glint / hair / mouth bones: skip_main + missing bones leave its core keys untouched
    return {"keys": keys, "extras": [], "skip_main": FACE_BONES, "end": 49,
            "tracks": {**eyes, **glint}}


# ----------------------------------------------------------------------------
# WALK (24-frame loop @ 24 fps, 2 steps)
# ----------------------------------------------------------------------------
def _walk_pose(lead, passing, contact_dz=0.22, hair=None):
    s = 1.0 if lead == "L" else -1.0
    o = "R" if lead == "L" else "L"
    b = {}
    if not passing:
        b[f"thigh.{lead}"] = [("X", -22.0)]
        b[f"shin.{lead}"] = [("X", 6.0)]
        b[f"foot.{lead}"] = [("X", -12.0)]
        b[f"thigh.{o}"] = [("X", 24.0)]
        b[f"shin.{o}"] = [("X", 32.0)]
        b[f"foot.{o}"] = [("X", 8.0)]
        hips_loc = (0.0, 0.0, contact_dz)
        b["hips"] = [("Z", -7.0 * s)]
        b["spine"] = [("Z", 9.0 * s), ("X", 3.5)]
        b["chest"] = [("X", 0.5)]
        b["head"] = [("X", 2.0), ("Y", 0.0), ("Z", -4.0 * s)]
        b.update(arm_rots(lead, 66.0 if lead == "L" else -66.0, 20.0, 12.0, 4.0))
        b.update(arm_rots(o, 66.0 if o == "L" else -66.0, -24.0, 28.0, 4.0))
        b.update(scarf_rots((-4.0, -3.0, 2.0, 5.0), (6.0, 11.0), 3.0))
    else:
        b[f"thigh.{lead}"] = [("X", 3.0)]
        b[f"shin.{lead}"] = [("X", 2.0)]
        b[f"foot.{lead}"] = [("X", -5.0)]
        b[f"thigh.{o}"] = [("X", -14.0)]
        b[f"shin.{o}"] = [("X", 46.0)]          # rev2b: was 55 — lifts the swinging ankle clear of the floor
        b[f"foot.{o}"] = [("X", -8.0)]           # rev2b: was -35 — toe no longer dips 0.8px through the floor
        hips_loc = (0.3 * s, 0.0, 0.20)          # rev2b: was 0.02
        b["hips"] = [("Z", 0.0)]
        b["spine"] = [("Z", 0.0), ("X", 3.5)]
        b["chest"] = [("X", 0.5)]
        b["head"] = [("X", 2.0), ("Y", 0.0), ("Z", 0.0)]
        b.update(arm_rots(lead, 66.0 if lead == "L" else -66.0, 2.0, 18.0, 3.0))
        b.update(arm_rots(o, 66.0 if o == "L" else -66.0, -2.0, 18.0, 3.0))
        b.update(scarf_rots((-1.0, 0.0, 0.0, 1.0), (2.0, 4.0), 1.0))
    if hair is not None:
        b.update(hair_pose(*hair))
    return {"hips_loc": hips_loc, "bones": b}


def walk_def(contact_dz=0.22):
    # hair: each step the back hair sways side to side (±~1.6-1.9° per link, lagging
    # down the chain: bone 03 peaks one key after bone 01) and lifts slightly on the
    # contacts; the side lock on the arm that swings back tucks in a touch, the one
    # on the forward-swinging arm floats forward; the fringe bounces gently
    hA = ((1.8, 1.3, 0.8), (2.4, 1.4, 0.0), (1.5, -1.2), 1.3)      # f1  L contact
    hB = ((0.6, 0.4, 0.2), (0.0, 1.4, 2.8), (0.2, 0.2), 0.2)        # f7  passing
    hC = ((1.8, 1.3, 0.8), (-2.4, -1.4, 0.0), (-1.2, 1.5), 1.3)     # f13 R contact (mirrored sway)
    hD = ((0.6, 0.4, 0.2), (0.0, -1.4, -2.8), (0.2, 0.2), 0.2)      # f19 passing
    k1 = _walk_pose("L", False, contact_dz, hA)
    k7 = _walk_pose("L", True, contact_dz, hB)
    k13 = _walk_pose("R", False, contact_dz, hC)
    k19 = _walk_pose("R", True, contact_dz, hD)
    # eyes: one natural blink per stride cycle (closed f8) — dark eyes only blink
    eyes = eye_track([
        (1, 1.0), (5, 1.0), (8, 0.10), (11, 1.0), (25, 1.0),
    ])
    # glint: stays at its rest texel for the whole walk loop
    glint = glint_track([(1, 0.0, 0.0), (25, 0.0, 0.0)])
    # mouth: NOT animated — stays closed
    return {"keys": [(1, k1), (7, k7), (13, k13), (19, k19), (25, k1)], "extras": [],
            "skip_main": FACE_BONES, "end": 25, "tracks": {**eyes, **glint}}


# ----------------------------------------------------------------------------
# RUN (16-frame loop @ 24 fps, 2 steps + flight)
# ----------------------------------------------------------------------------
def _run_pose(lead, flight, contact_dz=-0.26, flight_dz=0.85, hair=None):
    s = 1.0 if lead == "L" else -1.0
    o = "R" if lead == "L" else "L"
    b = {}
    if not flight:
        # contact: lead leg reaching forward, other leg trailing high behind
        # (swing angles kept moderate so the thighs stay inside the shorts)
        b[f"thigh.{lead}"] = [("X", -23.0)]
        b[f"shin.{lead}"] = [("X", 24.0)]
        b[f"foot.{lead}"] = [("X", -6.0)]
        b[f"thigh.{o}"] = [("X", 22.0)]
        b[f"shin.{o}"] = [("X", 58.0)]
        b[f"foot.{o}"] = [("X", 28.0)]
        hips_loc = (0.0, 0.0, contact_dz)
        b["hips"] = [("Z", -10.0 * s), ("X", 3.0)]
        b["spine"] = [("Z", 13.0 * s), ("X", 11.0)]
        b["chest"] = [("X", 2.0)]
        b["head"] = [("X", -7.0), ("Y", 0.0), ("Z", -5.0 * s)]
        b.update(arm_rots(lead, 62.0 if lead == "L" else -62.0, 36.0, 60.0, 5.0))
        b.update(arm_rots(o, 62.0 if o == "L" else -62.0, -34.0, 66.0, 5.0))
        b.update(scarf_rots((-5.0, -6.0, -4.0, -2.0), (18.0, 12.0), 28.0))
    else:
        # flight / push-off: lead leg pushing below-behind, other knee driving forward
        b[f"thigh.{lead}"] = [("X", 10.0)]
        b[f"shin.{lead}"] = [("X", 20.0)]
        b[f"foot.{lead}"] = [("X", 22.0)]
        b[f"thigh.{o}"] = [("X", -23.0)]
        b[f"shin.{o}"] = [("X", 78.0)]
        b[f"foot.{o}"] = [("X", 18.0)]
        hips_loc = (0.25 * s, 0.0, flight_dz)
        b["hips"] = [("Z", 0.0), ("X", 4.0)]
        b["spine"] = [("Z", 0.0), ("X", 13.0)]
        b["chest"] = [("X", 2.0)]
        b["head"] = [("X", -8.0), ("Y", 0.0), ("Z", 0.0)]
        b.update(arm_rots(lead, 64.0 if lead == "L" else -64.0, 4.0, 76.0, 5.0))
        b.update(arm_rots(o, 64.0 if o == "L" else -64.0, -4.0, 76.0, 5.0))
        b.update(scarf_rots((-8.0, -5.0, -8.0, -6.0), (20.0, 14.0), 34.0))
    if hair is not None:
        b.update(hair_pose(*hair))
    return {"hips_loc": hips_loc, "bones": b}


def run_def(contact_dz=-0.26, flight_dz=0.85):
    # hair: the back hair streams backward with the run (base trail 4-8.5° per link =
    # 17-20.5° total, so the tips fly ~3.5 px behind), fluttering ±1-1.5° per step
    # with the chain lag and swaying ±2° laterally; side locks trail back ~3.3° with
    # a small alternating flutter; the fringe is pressed back toward the forehead
    h1 = ((6.5, 5.5, 8.5), (2.0, 1.0, 0.0), (3.8, 2.8), 1.8)       # f1  L contact
    h2 = ((4.0, 6.8, 6.0), (0.0, 1.0, 2.2), (2.8, 3.8), 2.8)       # f5  flight
    h3 = ((6.5, 5.5, 8.5), (-2.0, -1.0, 0.0), (3.8, 2.8), 1.8)     # f9  R contact
    h4 = ((4.0, 6.8, 6.0), (0.0, -1.0, -2.2), (2.8, 3.8), 2.8)     # f13 flight
    k1 = _run_pose("L", False, contact_dz, flight_dz, h1)
    k5 = _run_pose("L", True, contact_dz, flight_dz, h2)
    k9 = _run_pose("R", False, contact_dz, flight_dz, h3)
    k13 = _run_pose("R", True, contact_dz, flight_dz, h4)
    # eyes: one quick blink per cycle (closed f8) — dark eyes only blink
    eyes = eye_track([
        (1, 1.0), (6, 1.0), (8, 0.12), (10, 1.0), (17, 1.0),
    ])
    # glint: stays at its rest texel for the whole run loop
    glint = glint_track([(1, 0.0, 0.0), (17, 0.0, 0.0)])
    # mouth: NOT animated — stays closed
    return {"keys": [(1, k1), (5, k5), (9, k9), (13, k13), (17, k1)], "extras": [],
            "skip_main": FACE_BONES, "end": 17, "tracks": {**eyes, **glint}}


# ----------------------------------------------------------------------------
# WAVE (36-frame loop @ 24 fps): character's right arm (-X) raised, waving
# ----------------------------------------------------------------------------
def _wave_pose(phase, hand_y, up_y, lift, head, dz, sf, sb, hair=None):
    b = {
        "spine": [("Y", -3.2), ("X", 1.5)],
        "chest": [("Y", -1.5), ("X", 0.0)],
        "neck": [("Y", 1.0)],
        "head": [("X", head[0]), ("Y", head[1]), ("Z", head[2])],
    }
    b.update(arm_rots("R", up_y, -6.0, 0.0, 0.0, lift=lift))
    b["hand.R"] = [("Y", hand_y)]
    b.update(arm_rots("L", 68.0, -2.0, 10.0, 3.0))
    b.update(scarf_rots(sf, sb))
    if hair is not None:
        b.update(hair_pose(*hair))
    return {"hips_loc": (0.25, 0.0, dz), "bones": b}


def wave_def():
    # hair: a gentle wave-like drift synced to the 1.5 s body sway (same slow circle
    # as Idle, a touch wider); the raised-arm side lock lifts a little as the arm waves
    h1 = ((0.8, 0.6, 0.4), (1.4, 1.0, 0.5), (0.8, 0.6), 0.5)
    h10 = ((1.5, 1.4, 1.2), (0.0, 0.8, 1.3), (1.4, 1.2), 1.3)
    h19 = ((0.6, 1.0, 1.4), (-1.4, -0.6, 0.3), (0.5, 0.7), 0.6)
    h28 = ((0.0, 0.1, 0.5), (-0.2, -1.1, -1.1), (-0.1, 0.0), 0.0)
    peak = _wave_pose(0, 16.0, 41.0, 31.0, (-3.0, -5.0, -5.0), 0.08, (0.0, -1.0, -2.0, -1.0), (2.0, 3.0), h1)
    trough = _wave_pose(1, -15.0, 36.0, 40.0, (-1.0, -3.0, -4.0), 0.0, (-1.0, -3.0, -4.0, -3.0), (0.5, 1.5), h10)
    mid = _wave_pose(0, 16.0, 41.0, 31.0, (-3.0, -5.0, -5.0), 0.08, (0.0, -1.0, -2.0, -1.0), (2.0, 3.0), h19)
    mid2 = _wave_pose(1, -15.0, 36.0, 40.0, (-1.0, -3.0, -4.0), 0.0, (-1.0, -3.0, -4.0, -3.0), (0.5, 1.5), h28)
    # eyes: a happy blink (closed f15) — dark eyes only blink
    eyes = eye_track([
        (1, 1.0), (12, 1.0), (15, 0.10), (18, 1.0), (37, 1.0),
    ])
    # glint: the white highlight slides one row DOWN (dz −1.0 px, to the lower-left texel)
    # inside the fixed ink-black eye from f21 to f28 — a little look down toward the
    # waving right hand — and rises back to the rest texel at f32
    glint = glint_track([
        (1, 0.0, 0.0), (18, 0.0, 0.0), (21, 0.0, -1.0), (28, 0.0, -1.0), (32, 0.0, 0.0), (37, 0.0, 0.0),
    ])
    # mouth: NOT animated — stays closed for the whole loop
    return {"keys": [(1, peak), (10, trough), (19, mid), (28, mid2), (37, peak)], "extras": [],
            "skip_main": FACE_BONES, "end": 37, "tracks": {**eyes, **glint}}


# ----------------------------------------------------------------------------
# Action building
# ----------------------------------------------------------------------------
def build_action(rig, name, keyframes, extras=(), skip_main=(), end_frame=None, tracks=None):
    """tracks: optional {bone: [(frame, {"loc": px | None, "scale": (x, y, z) | None, "rots": [...] | None}), ...]}.
    Track keys are ABSOLUTE keys (every listed channel is keyed on every listed frame) and are
    used for the face bones (dark eyes = blink scale, glint highlights = gaze location — the
    `mouth` bone is in `skip_main` but gets no track, so it stays at rest = closed), which are
    left out of the main key pass (`skip_main`)."""
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    if rig.animation_data is None:
        rig.animation_data_create()
    slot = None
    try:
        slot = act.slots.new(id_type="OBJECT", name=rig.name)
    except Exception as e:
        print("[poses] slot create failed:", e)
    rig.animation_data.action = act
    if slot is not None:
        rig.animation_data.action_slot = slot

    last_q = {}
    for frame, pose in sorted(keyframes, key=lambda kv: kv[0]):
        apply_pose(rig, pose)
        for pb in rig.pose.bones:
            if pb.name in skip_main:
                continue
            q = pb.rotation_quaternion.copy()
            if pb.name in last_q and q.dot(last_q[pb.name]) < 0:
                q.negate()
                pb.rotation_quaternion = q
            last_q[pb.name] = q
            pb.keyframe_insert("rotation_quaternion", frame=frame)
            pb.keyframe_insert("location", frame=frame)
    for frame, bone, rots in sorted(extras, key=lambda kv: kv[0]):
        if bone not in rig.pose.bones:
            continue
        pb = rig.pose.bones[bone]
        set_bone_rot(pb, rots)
        q = pb.rotation_quaternion.copy()
        if pb.name in last_q and q.dot(last_q[pb.name]) < 0:
            q.negate()
            pb.rotation_quaternion = q
        last_q[pb.name] = q
        pb.keyframe_insert("rotation_quaternion", frame=frame)
    # absolute per-bone tracks (eyes: location = gaze offset in px, scale = blink squash)
    if tracks:
        for bone, tkeys in tracks.items():
            if bone not in rig.pose.bones:
                continue        # e.g. RIG_NPC has no eye / hair bones
            pb = rig.pose.bones[bone]
            pb.rotation_mode = "QUATERNION"
            for frame, spec in sorted(tkeys, key=lambda kv: kv[0]):
                rots = spec.get("rots")
                if rots:
                    set_bone_rot(pb, rots)
                else:
                    pb.rotation_quaternion = (1, 0, 0, 0)
                q = pb.rotation_quaternion.copy()
                if pb.name in last_q and q.dot(last_q[pb.name]) < 0:
                    q.negate()
                    pb.rotation_quaternion = q
                last_q[pb.name] = q
                pb.keyframe_insert("rotation_quaternion", frame=frame)
                set_bone_offset(pb, spec.get("loc", (0.0, 0.0, 0.0)))
                pb.keyframe_insert("location", frame=frame)
                # pose-bone local scale; only used on the +Y / roll-0 eye bones whose rest
                # frame is the armature frame (so local Z == armature Z)
                pb.scale = Vector(spec.get("scale", (1.0, 1.0, 1.0)))
                pb.keyframe_insert("scale", frame=frame)
        for bone in tracks:
            if bone in rig.pose.bones:
                pb = rig.pose.bones[bone]
                pb.rotation_quaternion = (1, 0, 0, 0)
                pb.location = (0.0, 0.0, 0.0)
                pb.scale = (1.0, 1.0, 1.0)
    try:
        act.use_frame_range = True
        act.frame_start = 1
        act.frame_end = end_frame if end_frame else max(f for f, _ in keyframes)
    except Exception as e:
        print("[poses] frame range:", e)
    rig.animation_data.action = None
    reset_pose(rig)
    return act


def assign_action(rig, act, frame=None):
    if rig.animation_data is None:
        rig.animation_data_create()
    rig.animation_data.action = act
    try:
        rig.animation_data.action_slot = act.slots[0]
    except Exception as e:
        print("[poses] assign slot:", e)
    if frame is not None:
        bpy.context.scene.frame_set(frame)


# Ground-contact fit of the shared pose keys (hips_loc dz in px): the protagonist's
# hip joints sit 1.4 px higher than the NPC base, so her contact keys drop slightly
# further to keep the soles on z = 0. The NPC base keeps the original values.
RIG_FIT = {
    # refitted for the chunky sneakers (longer platform sole reaching y -3.64, toes-down
    # poses dip the toe cap lower than the old block shoe, flight phase lifted to clear)
    "": dict(walk_contact=0.23, run_contact=-0.33, run_flight=1.25),   # RIG_Protagonist
    "NPC_": dict(walk_contact=0.27, run_contact=-0.26, run_flight=0.97),  # RIG_NPC
}


def build_all_actions(protag_rig, npc_rig):
    built = {}
    for prefix, rig in (("", protag_rig), ("NPC_", npc_rig)):
        fit = RIG_FIT[prefix]
        defs = {
            "Idle": idle_def(),
            "Walk": walk_def(fit["walk_contact"]),
            "Run": run_def(fit["run_contact"], fit["run_flight"]),
            "Wave": wave_def(),
        }
        for name, d in defs.items():
            act = build_action(rig, prefix + name, d["keys"], d.get("extras", ()),
                               d.get("skip_main", ()), d["end"], d.get("tracks"))
            built[prefix + name] = act
    return built
