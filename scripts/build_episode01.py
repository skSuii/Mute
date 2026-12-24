# -*- coding: utf-8 -*-
"""
《下课铃没响》第 1 集 · Blender 场景 / 动画构建脚本
运行方式：
  blender -b 教室/教室_阴天版.blend --python scripts/build_episode01.py
输出：下课铃没响/下课铃没响_第1集.blend
"""
import bpy, math, os, sys, copy, random, json
from mathutils import Vector, Quaternion, Euler

ROOT = r'C:\Users\14853\Documents\Mute'
SCRIPTS = os.path.join(ROOT, 'scripts')
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)
import poses
import classroom_kit as K

U = 0.05625
FPS = 24
F_END = 1560
SEAT_TOP = 7.62
PLAT_Z = 2.95
DESK_Z = 13.5

OUT_DIR = os.path.join(ROOT, '下课铃没响')
os.makedirs(OUT_DIR, exist_ok=True)
OUT_BLEND = os.path.join(OUT_DIR, '下课铃没响_第1集.blend')

sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start = 1
sc.frame_end = F_END

siyi = bpy.data.objects['RIG_Protagonist']
tea = bpy.data.objects['RIG_沈知夏']
lin = bpy.data.objects['RIG_林伊伊']
pillow = bpy.data.objects.get('Class_NapPillow_Siyi')
cam = bpy.data.objects['Cam_Classroom']
sc.camera = cam

# hide the old square wall clock, we build an animated round clock in its place
old_clock = bpy.data.objects.get('CL_Clock')
if old_clock:
    old_clock.hide_render = True

# EP collection
COL_EP = bpy.data.collections.get('EP_Props')
if COL_EP is None:
    COL_EP = bpy.data.collections.new('EP_Props')
    sc.collection.children.link(COL_EP)

# mark Siyi's meshes for the B&W matte pass
for ob in siyi.children:
    if ob.type == 'MESH':
        ob['ep_siyi_part'] = True

rng = random.Random(20261219)


# ---------------------------------------------------------------------------
# Revision 2 helpers: clear Siyi's half of the desktop (stationery sat where her
# head / forearms / pillow rest, which caused visible clipping). The little plant
# at the back-right corner stays.
# ---------------------------------------------------------------------------
import bmesh


def _clear_siyi_desktop():
    ob = bpy.data.objects.get('CL_DeskItems')
    if ob is None:
        return
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
    mw = ob.matrix_world
    seen = set(); kill = []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack = [v]; seen.add(v.index); comp = []
        while stack:
            x = stack.pop(); comp.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y.index not in seen:
                    seen.add(y.index); stack.append(y)
        pts = [mw @ x.co / U for x in comp]
        xs = [p.x for p in pts]; ys = [p.y for p in pts]
        # rev2b: clear Siyi's entire half of desk 4 (stationery, bottles AND the plant pots —
        # the plant clipped her hair/forearm during the nap, the exit and the ending).
        if min(xs) >= 35.0 and max(xs) <= 51.5 and min(ys) >= 70.0 and max(ys) <= 84.6:
            kill.extend(comp)
    if kill:
        bmesh.ops.delete(bm, geom=kill, context='VERTS')
    bm.to_mesh(ob.data); bm.free(); ob.data.update()
    print('[rev2] cleared %d verts from Siyi desktop' % len(kill))


_clear_siyi_desktop()

# Revision 2: reload regenerated textures that now read "高二（3）班" and repack them into the episode blend
TEX_DIR = os.path.join(ROOT, '教室', 'textures')
for _imname, _fn in (('CL_bulletin_board.png', 'bulletin_board.png'), ('CL_door_plate.png', 'door_plate.png')):
    _im = bpy.data.images.get(_imname)
    if _im is None:
        print('[rev2] image missing', _imname)
        continue
    _p = os.path.join(TEX_DIR, _fn)
    _im.filepath = _p
    _im.filepath_raw = _p
    _im.reload()
    _im.pack()
    print('[rev2] reloaded+packed', _imname, 'packed=%s' % bool(_im.packed_file), 'size=%s' % (tuple(_im.size),))


# ============================================================================
# Materials & geometry helpers
# ============================================================================
def ep_mat(hexcol, rough=0.86, spec=0.08):
    return K.cmat(hexcol, rough, spec)


def make_mesh_object(name, verts, faces, mat, coll=COL_EP, origin=(0.0, 0.0, 0.0)):
    """verts in px relative to origin (will be multiplied by U)."""
    mesh = bpy.data.meshes.new(name + '_mesh')
    mesh.from_pydata([tuple(Vector(v) * U) for v in verts], [], faces)
    mesh.update()
    if mat is not None:
        mesh.materials.append(mat)
    ob = bpy.data.objects.new(name, mesh)
    coll.objects.link(ob)
    ob.location = Vector(origin) * U
    return ob


BOX_FACES = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
BOX_VERTS = [(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
             (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]


def make_prop_box(name, size_px, mat, coll=COL_EP, origin=(0.0, 0.0, 0.0)):
    sx, sy, sz = size_px
    verts = [(v[0] * sx * 0.5, v[1] * sy * 0.5, v[2] * sz * 0.5) for v in BOX_VERTS]
    return make_mesh_object(name, verts, [list(f) for f in BOX_FACES], mat, coll, origin)


def make_disc_local(name, radius_px, depth_px, mat, n=48, coll=COL_EP):
    """disc in XZ plane, thickness along Y, origin at center, +Y is front."""
    verts = []
    for y in (-depth_px * 0.5, depth_px * 0.5):
        for i in range(n):
            a = 2 * math.pi * i / n
            verts.append((math.cos(a) * radius_px, y, math.sin(a) * radius_px))
    faces = []
    # back cap (normal -Y): increasing order ; front cap (normal +Y): reversed
    faces.append(list(range(n)))
    faces.append(list(range(2 * n - 1, n - 1, -1)))
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
    return make_mesh_object(name, verts, faces, mat, coll, origin=(0, 0, 0))


def make_hand_local(name, length_px, width_px, tail_px, mat, thickness_px=0.12, weight_w=0.0):
    verts = []
    faces = []

    def add_bar(z0, z1, w):
        base = len(verts)
        for y in (-thickness_px * 0.5, thickness_px * 0.5):
            for x, z in ((-w * 0.5, z0), (w * 0.5, z0), (w * 0.5, z1), (-w * 0.5, z1)):
                verts.append((x, y, z))
        # faces for this bar
        b = base
        faces.extend([
            [b, b + 3, b + 2, b + 1], [b + 4, b + 5, b + 6, b + 7],
            [b, b + 1, b + 5, b + 4], [b + 1, b + 2, b + 6, b + 5],
            [b + 2, b + 3, b + 7, b + 6], [b + 3, b, b + 4, b + 7],
        ])

    add_bar(-tail_px, length_px, width_px)
    if weight_w > 0:
        add_bar(-tail_px, -tail_px + 0.45, weight_w)
    return make_mesh_object(name, verts, faces, mat, COL_EP, origin=(0, 0, 0))


def attach_box(rig, bone, name, mn, mx, mat, rot=None):
    mb = K.MeshBuilder(name)
    mb.box(mn, mx, mat, weight=bone, rot=rot)
    ob = mb.build(COL_EP, rig=rig)
    return ob


def set_channelbag_interp(act, slot=None, paths=None, mode='LINEAR'):
    slot = slot or act.slots[0]
    strip = act.layers[0].strips[0]
    cb = strip.channelbag(slot)
    for fc in cb.fcurves:
        if paths is None or fc.data_path in paths:
            for kp in fc.keyframe_points:
                kp.interpolation = mode


def set_obj_action_interp(ob, mode='LINEAR'):
    ad = ob.animation_data
    if not ad or not ad.action:
        return
    act = ad.action
    slot = ad.action_slot or act.slots[0]
    strip = act.layers[0].strips[0]
    cb = strip.channelbag(slot)
    if cb:
        for fc in cb.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = mode


def clear_action(rig):
    if rig.animation_data:
        rig.animation_data.action = None


# ============================================================================
# Props: animated wall clock
# ============================================================================
CLOCK_C = Vector((0.0, -50.95, 52.4))
clock_root = bpy.data.objects.new('EP_ClockRoot', None)
COL_EP.objects.link(clock_root)
clock_root.empty_display_size = 0.2
clock_root.location = CLOCK_C * U

m_rim = ep_mat('#45362B', 0.7, 0.12)
m_face = ep_mat('#FFF9EC', 0.95, 0.02)
m_tick = ep_mat('#322D35', 0.8, 0.1)
m_hour = ep_mat('#2A2730', 0.7, 0.12)
m_min = ep_mat('#2A2730', 0.7, 0.12)
m_sec = ep_mat('#D44963', 0.55, 0.2)


def parent_clock_part(ob, loc_px=(0, 0, 0)):
    ob.parent = clock_root
    ob.matrix_parent_inverse.identity()
    ob.location = Vector(loc_px) * U
    return ob


rim = make_disc_local('EP_ClockRim', 4.48, 0.55, m_rim, 48)
parent_clock_part(rim, (0, 0.0, 0))
face = make_disc_local('EP_ClockFace', 4.0, 0.52, m_face, 48)
parent_clock_part(face, (0, 0.055, 0))
inner_ring = make_disc_local('EP_ClockInnerRing', 3.82, 0.06, ep_mat('#E4D7C2', 0.9, 0.04), 48)
parent_clock_part(inner_ring, (0, 0.32, 0))
cover = make_disc_local('EP_ClockCover', 3.74, 0.06, m_face, 48)
parent_clock_part(cover, (0, 0.345, 0))

# 12 ticks, built in clock-root local px
tick_mat = m_tick
mb_ticks = K.MeshBuilder('EP_ClockTicks')
for i in range(12):
    a = i * 30.0
    ar = math.radians(a)
    r = 3.15
    cx, cz = math.sin(ar) * r, math.cos(ar) * r
    major = (i % 3 == 0)
    length = 0.62 if major else 0.34
    width = 0.22 if major else 0.14
    y0, y1 = 0.38, 0.43
    mb_ticks.box((cx - width * 0.5, y0, cz - length * 0.5), (cx + width * 0.5, y1, cz + length * 0.5), tick_mat, rot=('Y', a))
ticks = mb_ticks.build(COL_EP)
ticks.parent = clock_root
ticks.matrix_parent_inverse.identity()
ticks.location = (0, 0, 0)

# hands: pointing +Z, rotate around local Y (clockwise when viewed from +Y)
hand_hour = make_hand_local('EP_ClockHour', 2.15, 0.42, 0.55, m_hour, 0.10)
parent_clock_part(hand_hour, (0, 0.44, 0))
hand_min = make_hand_local('EP_ClockMinute', 2.95, 0.30, 0.65, m_min, 0.10)
parent_clock_part(hand_min, (0, 0.48, 0))
hand_sec = make_hand_local('EP_ClockSecond', 3.25, 0.10, 0.80, m_sec, 0.09, weight_w=0.42)
parent_clock_part(hand_sec, (0, 0.52, 0))
cap = make_disc_local('EP_ClockCap', 0.32, 0.20, m_sec, 24)
cap.rotation_euler = (math.radians(90), 0, 0)
parent_clock_part(cap, (0, 0.58, 0))

# clock animation: 19:42:30.2 -> 19:43:00 at f716, frozen through f924, jump +3min by f936
CLOCK_KEYS = [
    (1, 19, 42, 30.2, 1.0),
    (716, 19, 43, 0.0, 1.0),
    (924, 19, 43, 0.0, 1.0),
    (925, 19, 43, 0.0, 1.0),
    (929, 19, 44, 0.0, 1.0),   # minute hand starts snapping
    (933, 19, 45, 57.0, 1.0),
    (937, 19, 46, 1.0, 1.0),
    (1560, 19, 46, 27.0, 1.0),
]


def clock_angles(h, m, s):
    hh = (h % 12) + m / 60.0 + s / 3600.0
    return hh * 30.0, (m + s / 60.0) * 6.0, s * 6.0


for f, h, m, s, _ in CLOCK_KEYS:
    ha, ma, sa = clock_angles(h, m, s)
    # camera looks along -Y, so screen right = -X: real-clockwise on screen is NEGATIVE Y rotation
    hand_hour.rotation_euler = (0, -math.radians(ha), 0)
    hand_hour.keyframe_insert('rotation_euler', frame=f)
    hand_min.rotation_euler = (0, -math.radians(ma), 0)
    hand_min.keyframe_insert('rotation_euler', frame=f)
    sa_special = sa
    if f == 929:
        sa_special = 180.0
    elif f == 933:
        sa_special = 660.0
    elif f == 937:
        sa_special = 720.0 + 6.0
    hand_sec.rotation_euler = (0, -math.radians(sa_special), 0)
    hand_sec.keyframe_insert('rotation_euler', frame=f)

# second hand ticks between 1..716 and after 937: add small tick keys every 24 frames? we need continuous sweep, linear interpolation is fine
# make clock hands move continuously except snap: set LINEAR for clock hands; seconds spin at snap
for ob in (hand_hour, hand_min, hand_sec):
    set_obj_action_interp(ob, 'LINEAR')

# clock shake on the 3-minute jump
for f, dx in [(1, 0.0), (924, 0.0), (927, 0.32), (929, -0.28), (931, 0.20), (933, -0.12), (936, 0.0), (1560, 0.0)]:
    clock_root.location = (CLOCK_C.x + dx) * U, CLOCK_C.y * U, CLOCK_C.z * U
    clock_root.keyframe_insert('location', frame=f)
set_obj_action_interp(clock_root, 'LINEAR')


# ============================================================================
# Props: old pocket watch (engraved back cover: 你是其中之一)
# ============================================================================
WATCH_POS = Vector((41.8, 77.25, DESK_Z))        # px, flat on the cleared half of Siyi's desk
WATCH_HOLD_LOC = Vector((40.00, 80.85, 22.40))    # px, held up on her right palm in S12b


def make_watch():
    """方块风黄铜怀表（秒表式）：全部由方盒拼成——八角形表壳、奶油色方表盘、方块指针、顶部红色按钮、方形提环、方块表链。无刻字、无贴图。"""
    c_body = K.cmat('#8E6A35', 0.55, 0.35, 0.60)
    c_hi = K.cmat('#C79A4E', 0.42, 0.45, 0.72)
    c_dial = K.cmat('#F1E6C8', 0.75, 0.10, 0.25)
    c_ink = K.cmat('#2E251C', 0.70, 0.15, 0.30)
    c_red = K.cmat('#C0392B', 0.50, 0.25, 0.50)
    c_low = K.cmat('#6E5027', 0.60, 0.30, 0.50)
    mats = [c_body, c_hi, c_dial, c_ink, c_red, c_low]
    V = []; F = []; FM = []

    def add_box(mn, mx, mi):
        base = len(V)
        for k in range(8):
            V.append((mx[0] if k & 1 else mn[0], mx[1] if k & 2 else mn[1], mx[2] if k & 4 else mn[2]))
        for fc in [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]:
            F.append(tuple(base + i for i in fc)); FM.append(mi)

    # octagonal voxel case (3.0 x 3.0 px), dial faces +Z
    add_box((-1.50, -1.00, 0.00), (1.50, 1.00, 0.36), 0)          # middle slab
    add_box((-1.00, 1.00, 0.00), (1.00, 1.50, 0.36), 0)           # top band (+Y)
    add_box((-1.00, -1.50, 0.00), (1.00, -1.00, 0.36), 0)         # bottom band (-Y)
    add_box((-1.30, 1.00, 0.00), (-1.00, 1.30, 0.36), 5)          # voxel corner steps (darker)
    add_box((1.00, 1.00, 0.00), (1.30, 1.30, 0.36), 5)
    add_box((-1.30, -1.30, 0.00), (-1.00, -1.00, 0.36), 5)
    add_box((1.00, -1.30, 0.00), (1.30, -1.00, 0.36), 5)
    # raised bezel frame around the dial
    add_box((-1.16, 1.00, 0.36), (1.16, 1.20, 0.46), 1)
    add_box((-1.16, -1.20, 0.36), (1.16, -1.00, 0.46), 1)
    add_box((-1.20, -1.00, 0.36), (-1.00, 1.00, 0.46), 1)
    add_box((1.00, -1.00, 0.36), (1.20, 1.00, 0.46), 1)
    # dial
    add_box((-1.00, -1.00, 0.36), (1.00, 1.00, 0.42), 2)
    # tick marks at 12 / 3 / 6 / 9
    for mn, mx in [((-0.10, 0.66, 0.42), (0.10, 0.88, 0.46)), ((-0.10, -0.88, 0.42), (0.10, -0.66, 0.46)),
                   ((0.66, -0.10, 0.42), (0.88, 0.10, 0.46)), ((-0.88, -0.10, 0.42), (-0.66, 0.10, 0.46))]:
        add_box(mn, mx, 3)
    # block hands + red hub
    add_box((-0.08, 0.06, 0.42), (0.08, 0.64, 0.50), 3)           # minute hand -> 12
    add_box((0.06, -0.08, 0.42), (0.50, 0.08, 0.50), 3)           # hour hand -> 3
    add_box((-0.18, -0.18, 0.42), (0.18, 0.18, 0.53), 4)          # red hub
    # top plunger button on the -Y edge (becomes the top button when the watch is held upright)
    add_box((-0.22, -1.76, 0.10), (0.22, -1.50, 0.26), 5)         # stem
    add_box((-0.36, -1.98, 0.06), (0.36, -1.72, 0.32), 1)         # cap
    add_box((-0.24, -1.96, 0.12), (0.24, -1.82, 0.26), 4)         # red dot on cap
    # square bow ring on the +X side
    add_box((1.52, 0.16, 0.12), (2.02, 0.32, 0.26), 1)
    add_box((1.52, -0.32, 0.12), (2.02, -0.16, 0.26), 1)
    add_box((1.86, -0.16, 0.12), (2.02, 0.16, 0.26), 1)
    # blocky chain: five cubes trailing off the bow
    for i, (cx_, cy_) in enumerate([(2.24, 0.02), (2.52, 0.16), (2.82, 0.06), (3.10, -0.14), (3.36, -0.30)]):
        z0 = 0.02 + 0.035 * (i % 2)
        add_box((cx_ - 0.15, cy_ - 0.15, z0), (cx_ + 0.15, cy_ + 0.15, z0 + 0.11), 1 if i % 2 == 0 else 0)

    mesh = bpy.data.meshes.new('EP_PocketWatch_mesh')
    mesh.from_pydata([tuple(Vector(v) * U) for v in V], [], F)
    mesh.update()
    for m in mats:
        mesh.materials.append(m)
    for p, mi in zip(mesh.polygons, FM):
        p.material_index = mi
        p.use_smooth = False
    ob = bpy.data.objects.new('EP_PocketWatch', mesh)
    COL_EP.objects.link(ob)
    ob.location = WATCH_POS * U
    ob.rotation_mode = 'XYZ'
    ob.rotation_euler = (0.0, 0.0, math.radians(16.0))
    ob['ep_siyi_part'] = True   # held in Siyi's hand in S12 -> stays colored with her in B&W
    return ob


watch = make_watch()
# watch transform: flat on desk -> grasped -> lifted -> held up in right palm (S12b) -> two button presses -> hugged closer
_d2r = math.radians
_wkeys = [
    (1, WATCH_POS, (0.0, 0.0, 16.0)),
    (1369, WATCH_POS, (0.0, 0.0, 16.0)),
    (1404, WATCH_POS, (0.0, 0.0, 14.0)),
    (1416, WATCH_POS, (0.0, 0.0, 12.0)),
    (1420, (41.35, 77.75, 15.2), (10.0, 0.0, 4.0)),
    (1424, (40.75, 78.75, 18.0), (24.0, 0.0, -8.0)),
    (1428, (40.25, 80.00, 20.7), (35.0, 0.0, -14.0)),
    (1432, WATCH_HOLD_LOC, (40.0, 0.0, -16.0)),
    (1454, WATCH_HOLD_LOC, (40.0, 0.0, -16.0)),
    (1457, (WATCH_HOLD_LOC.x, WATCH_HOLD_LOC.y + 0.08, WATCH_HOLD_LOC.z - 0.20), (38.0, 0.0, -16.0)),
    (1460, WATCH_HOLD_LOC, (40.0, 0.0, -16.0)),
    (1499, WATCH_HOLD_LOC, (40.0, 0.0, -16.0)),
    (1502, (WATCH_HOLD_LOC.x, WATCH_HOLD_LOC.y + 0.08, WATCH_HOLD_LOC.z - 0.20), (38.0, 0.0, -16.0)),
    (1505, WATCH_HOLD_LOC, (40.0, 0.0, -16.0)),
    (1560, WATCH_HOLD_LOC, (40.0, 0.0, -16.0)),
]
for _f, _loc, _rot in _wkeys:
    watch.location = Vector(_loc) * U
    watch.rotation_euler = (_d2r(_rot[0]), _d2r(_rot[1]), _d2r(_rot[2]))
    watch.keyframe_insert('location', frame=_f)
    watch.keyframe_insert('rotation_euler', frame=_f)
for _f, _sc in [(1, (1.0, 1.0, 1.0)), (1455, (1.0, 1.0, 1.0)), (1457, (1.06, 1.06, 0.78)), (1460, (1.0, 1.0, 1.0)),
                (1500, (1.0, 1.0, 1.0)), (1502, (1.06, 1.06, 0.78)), (1505, (1.0, 1.0, 1.0)), (1560, (1.0, 1.0, 1.0))]:
    watch.scale = _sc
    watch.keyframe_insert('scale', frame=_f)
set_obj_action_interp(watch, 'LINEAR')


# ============================================================================
# Props: chalk, dust, smudge, sweat, teacher face overlays
# ============================================================================
m_chalk = ep_mat('#FBF6EA', 1.0, 0.0)
m_chalk2 = ep_mat('#F1E8D6', 1.0, 0.0)
m_dust = ep_mat('#F8F4EC', 1.0, 0.0)
chalk = make_prop_box('EP_Chalk', (1.35, 0.34, 0.34), m_chalk, COL_EP, origin=(0, 0, 0))

dust_objs = []
for i in range(14):
    s = rng.uniform(0.28, 0.72)
    ob = make_prop_box(f'EP_Dust_{i:02d}', (s, s, s), m_dust if i % 3 else m_chalk2, COL_EP, origin=(0, 0, 0))
    ob.scale = (0, 0, 0)
    dust_objs.append((ob, s))

# chalk smudge on Siyi bangs / forehead (follows head bone)
smudge = K.MeshBuilder('EP_ChalkSmudge')
smudge.box((-2.45, -5.06, 28.78), (-0.70, -4.80, 29.90), m_chalk, weight='head', rot=('Y', -9.0))
smudge.box((-0.35, -5.04, 27.95), (0.20, -4.82, 28.50), m_dust, weight='head')
smudge_ob = smudge.build(COL_EP, rig=siyi)
smudge_ob['ep_siyi_part'] = True

# comic sweat drop (close-up S10b)
m_sweat = ep_mat('#7ACFF0', 0.4, 0.3)
sweat = K.MeshBuilder('EP_SweatDrop')
sweat.box((3.0, -4.95, 28.2), (3.65, -4.58, 29.55), m_sweat, weight='head')
sweat.box((3.18, -4.95, 27.75), (3.47, -4.58, 28.25), m_sweat, weight='head')
sweat_ob = sweat.build(COL_EP, rig=siyi)

# teacher scolding face overlays
m_brow = ep_mat('#38231B', 0.9, 0.05)
m_mouth = ep_mat('#5A1C2A', 0.85, 0.08)
m_mouth_line = ep_mat('#7A2638', 0.85, 0.08)

brows = K.MeshBuilder('EP_TeacherBrows')
brows.box((0.95, -5.08, 29.22), (2.72, -4.84, 29.64), m_brow, weight='head', rot=('Y', -22.0))
brows.box((-2.72, -5.08, 29.22), (-0.95, -4.84, 29.64), m_brow, weight='head', rot=('Y', 22.0))
brows_ob = brows.build(COL_EP, rig=tea)

mouth_open = K.MeshBuilder('EP_TeacherMouthOpen')
mouth_open.box((-1.22, -5.08, 24.72), (1.22, -4.84, 25.86), m_mouth, weight='head')
mouth_open_ob = mouth_open.build(COL_EP, rig=tea)

mouth_closed = K.MeshBuilder('EP_TeacherMouthClosed')
mouth_closed.box((-1.15, -5.09, 25.12), (1.15, -4.85, 25.46), m_mouth_line, weight='head')
mouth_closed_ob = mouth_closed.build(COL_EP, rig=tea)

for ob in (brows_ob, mouth_open_ob, mouth_closed_ob):
    ob.hide_render = True


# ============================================================================
# Pose builders
# ============================================================================
def pack_arm(t):
    """(down_y, swing_x, elbow, hand_z[, lift]) -> arm_rots kwargs"""
    down, swing, elbow, hand = t[0], t[1], t[2], t[3]
    lift = t[4] if len(t) > 4 else 0.0
    return down, swing, elbow, hand, lift


def siyi_pose(lean=0.0, twist=0.0, side=0.0, chest=0.0, neck=-1.0, head=(0.0, 0.0, 2.0),
              L=(72.0, -4.0, 15.0, 4.0), R=(-72.0, -4.0, 15.0, 4.0), hips=(0.0, 0.0, 0.0),
              legs=None, scarf=((-1.0, 0.0, 0.0, 0.0), (2.0, 4.0, 0.0)), hair=None, extra=None):
    b = {
        'spine': [('X', lean), ('Z', twist), ('Y', side)],
        'chest': [('X', chest)],
        'neck': [('X', neck)],
        'head': [('X', head[0]), ('Y', head[1]), ('Z', head[2])],
    }
    b.update(poses.arm_rots('L', *pack_arm(L)))
    b.update(poses.arm_rots('R', *pack_arm(R)))
    if scarf:
        sf, sb = scarf
        b.update(poses.scarf_rots(sf, sb[:2], sb[2] if len(sb) > 2 else 0.0))
    if hair is not None:
        b.update(poses.hair_pose(*hair))
    if legs:
        b.update(legs)
    if extra:
        b.update(extra)
    return {'hips_loc': hips, 'bones': b}


def tea_pose(lean=2.0, twist=0.0, side=0.0, chest=0.0, neck=-1.0, head=(2.0, 0.0, 0.0),
             L=(68.0, -2.0, 10.0, 3.0), R=(-68.0, -2.0, 10.0, 3.0), hips=(0.0, 0.0, 0.0),
             legs=None, extra=None):
    b = {
        'spine': [('X', lean), ('Z', twist), ('Y', side)],
        'chest': [('X', chest)],
        'neck': [('X', neck)],
        'head': [('X', head[0]), ('Y', head[1]), ('Z', head[2])],
    }
    b.update(poses.arm_rots('L', *pack_arm(L)))
    b.update(poses.arm_rots('R', *pack_arm(R)))
    if legs:
        b.update(legs)
    if extra:
        b.update(extra)
    return {'hips_loc': hips, 'bones': b}


def make_nap():
    def mirror(rots):
        return [(ax, deg if ax == 'X' else -deg) for ax, deg in rots]
    ua_l = [('Z', -80.0), ('X', -28.0)]
    fa_l = [('Z', -32.0), ('Y', -38.0)]
    arm_l = {'upper_arm.L': ua_l, 'forearm.L': fa_l, 'hand.L': []}
    arm_r = {'upper_arm.R': mirror(ua_l), 'forearm.R': mirror(fa_l), 'hand.R': []}
    p, _, _ = K.seated_pose(hipz=13.4, thigh_len=7.4, half_depth=3.35, seat_top=SEAT_TOP,
                            spine=30.0, chest=18.0, head=(20.0, 0.0, 6.0),
                            arm_l_raw=arm_l, arm_r_raw=arm_r)
    return p


NAP = make_nap()


def nap_var(b):
    p = copy.deepcopy(NAP)
    x, y, z = p['hips_loc']
    p['hips_loc'] = (x, y, z + 0.10 * b)
    p['bones']['spine'] = [('X', 30.0 - 0.35 * b), ('Z', 0.0)]
    p['bones']['chest'] = [('X', 18.0 - 1.0 * b)]
    p['bones']['head'] = [('X', 20.0 - 0.5 * b), ('Y', 0.0), ('Z', 6.0)]
    return p


def nap_jolt():
    p = copy.deepcopy(NAP)
    x, y, z = p['hips_loc']
    p['hips_loc'] = (x, y, z + 0.5)
    p['bones']['spine'] = [('X', 24.0), ('Z', 0.0)]
    p['bones']['chest'] = [('X', 11.0)]
    p['bones']['head'] = [('X', 4.0), ('Y', 0.0), ('Z', 6.0)]
    return p


def nap_rise():
    # rev2c: pushing up off the desk — torso/head lift while the forearms stay on the desk top
    p = copy.deepcopy(NAP)
    x, y, z = p['hips_loc']
    p['hips_loc'] = (x, y, z + 0.85)
    p['bones']['spine'] = [('X', 20.0), ('Z', 0.0)]
    p['bones']['chest'] = [('X', 9.0)]
    p['bones']['head'] = [('X', 8.0), ('Y', 0.0), ('Z', 4.0)]
    return p


def sit_pose(spine=6.0, chest=2.5, spine_z=0.0, head=(-2.0, -2.0, -8.0),
             arm_l=(82.0, 0.0, 22.0, 3.0), arm_r=(-82.0, 0.0, 22.0, 3.0)):
    # rev2b: hands rest beside her thighs on the seat — the old "hands on desk" arms
    # (84,-22,93,3) pushed the forearms ~1px through the desk top for her proportions.
    p, _, _ = K.seated_pose(hipz=13.4, thigh_len=7.4, half_depth=3.35, seat_top=SEAT_TOP,
                            spine=spine, chest=chest, spine_z=spine_z, head=head,
                            arm_l=arm_l, arm_r=arm_r)
    return p


def sit_custom(spine=14.0, chest=4.0, head=(8.0, 0.0, 0.0), hips_z=-1.45, thigh=-30.0, shin=34.0,
               foot=-4.0, arm_l=(82.0, 0.0, 30.0, 3.0), arm_r=(-82.0, 0.0, 30.0, 3.0)):
    p = sit_pose(spine=spine, chest=chest, head=head, arm_l=arm_l, arm_r=arm_r)
    p['hips_loc'] = (0.0, 0.0, hips_z)
    p['bones']['thigh.L'] = [('X', thigh)]
    p['bones']['thigh.R'] = [('X', thigh)]
    p['bones']['shin.L'] = [('X', shin)]
    p['bones']['shin.R'] = [('X', shin)]
    p['bones']['foot.L'] = [('X', foot)]
    p['bones']['foot.R'] = [('X', foot)]
    return p


def legs(th_l=0.0, sh_l=0.0, ft_l=0.0, th_r=0.0, sh_r=0.0, ft_r=0.0):
    return {
        'thigh.L': [('X', th_l)], 'shin.L': [('X', sh_l)], 'foot.L': [('X', ft_l)],
        'thigh.R': [('X', th_r)], 'shin.R': [('X', sh_r)], 'foot.R': [('X', ft_r)],
    }


# pose shorthands
S_ATT = siyi_pose(lean=0.0, head=(-2.0, 0.0, -22.0), L=(73.0, -3.0, 13.0, 3.0), R=(-73.0, -3.0, 13.0, 3.0))
S_ATT_SHY = siyi_pose(lean=1.0, head=(-2.0, 0.0, -19.0), L=(72.0, -6.0, 20.0, 4.0), R=(-72.0, -6.0, 20.0, 4.0))
S_SHRINK = siyi_pose(lean=4.5, head=(6.0, 0.0, -12.0), L=(72.0, -22.0, 48.0, 6.0), R=(-72.0, -22.0, 48.0, 6.0), hips=(0.0, 0.0, -0.25))
S_SHRINK_DEEP = siyi_pose(lean=5.5, head=(10.0, 0.0, -4.0), L=(72.0, -24.0, 50.0, 7.0), R=(-72.0, -24.0, 50.0, 7.0), hips=(0.0, 0.0, -0.3))
S_BOW = siyi_pose(lean=12.0, head=(18.0, 0.0, 0.0), L=(71.0, -15.0, 46.0, 8.0), R=(-71.0, -15.0, 46.0, 8.0), hips=(0.0, 0.0, -0.15))
S_FLINCH = siyi_pose(lean=0.5, head=(-6.0, 3.0, -6.0), L=(75.0, -26.0, 66.0, 6.0), R=(-75.0, -26.0, 66.0, 6.0), hips=(0.0, 0.0, -0.05))
S_FLINCH2 = siyi_pose(lean=0.0, head=(-7.0, 3.0, -3.0), L=(75.0, -28.0, 68.0, 6.0), R=(-75.0, -28.0, 68.0, 6.0), hips=(0.0, 0.0, -0.08))
S_FLINCH3 = siyi_pose(lean=1.8, head=(-4.0, 2.0, -10.0), L=(74.0, -22.0, 58.0, 6.0), R=(-74.0, -22.0, 58.0, 6.0), hips=(0.0, 0.0, 0.0))
S_MINITURN = siyi_pose(lean=3.0, twist=10.0, head=(0.0, 0.0, -6.0), L=(72.0, -3.0, 15.0, 4.0), R=(-72.0, -3.0, 15.0, 4.0),
                       legs=legs(th_l=-8.0, sh_l=10.0, th_r=8.0, sh_r=8.0), hips=(0.0, 0.0, 0.08))

WALK_CYC = [k[1] for k in poses.walk_def(0.23)['keys'][:4]]

# ---- Revision 2 staging (px): wider podium separation, clear of front wall / teacher desk ----
SEAT_Y = 87.30                       # Siyi sits so her chest clears the desk edge (84.0) and her back stays off the backrest (91.2)
SY_POD = (6.5, -41.7, PLAT_Z, 160.0)         # Siyi podium mark: left arm clears teacher's desk (x~-4), right side clears teacher's pointing arm
SY_POD_BACK = (6.15, -41.95, PLAT_Z, 160.0)  # small step back while scolded
SY_S8A = (5.6, -40.5, PLAT_Z, 146.0)         # S8a exploring step (downstage, clear of teacher desk)
SY_S8B = (7.0, -39.0, PLAT_Z, 168.0)         # S8b small step downstage toward audience; raised hand passes in front of the pointing hand
TE_DUTY = (25.0, -43.3, PLAT_Z, 180.0)       # teacher at her usual spot during self-study
TE_POD = (31.5, -43.6, PLAT_Z, 214.0)        # teacher strides over to scold Siyi; fingertip (x~15.1) stops ~1.7px short of her hair
PIL_OFF = (4.6, -1.3, 0.0, 10.0)             # pillow parked at the front-right corner of Siyi's desk

# ============================================================================
# Siyi animation keys
# ============================================================================
siyi_keys = {}
siyi_trans = {}


def sk(f, pose):
    siyi_keys[int(f)] = pose


def rk(f, x, y, z=0.0, rot=0.0):
    siyi_trans[int(f)] = (x, y, z, rot)


def root_line(f0, f1, a, b, r0, r1, step=6):
    """linear root keys; a/b=(x,y,z) in px, rot in deg"""
    n = max(1, int(round((f1 - f0) / step)))
    for i in range(n + 1):
        t = i / n
        f = int(round(f0 + (f1 - f0) * t))
        rk(f, a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t,
           r0 + (r1 - r0) * t)


# --- S1/S2: 打瞌睡三连 -> 彻底趴睡 (f1..338)  [new cut: dozing cycles before she flops onto her arms]
def doze(spine=8.0, chest=3.0, spine_z=0.0, head=(4.0, -2.0, -4.0),
         arm_l=(82.0, 0.0, 24.0, 3.0), arm_r=(-82.0, 0.0, 24.0, 3.0)):
    return sit_pose(spine=spine, chest=chest, spine_z=spine_z, head=head, arm_l=arm_l, arm_r=arm_r)

# 第一连：开始犯困 -> 猛点头 -> 惊醒四顾
sk(1, doze(7.0, 2.5, 0.0, (6.0, -2.0, -6.0)))
sk(14, doze(9.0, 3.5, 0.0, (16.0, 2.0, -2.0)))
sk(28, doze(14.0, 7.0, 0.0, (32.0, 4.0, 4.0)))
sk(36, doze(4.0, 1.5, 0.0, (-6.0, -2.0, 16.0), arm_l=(82.0, -2.0, 26.0, 3.0), arm_r=(-82.0, -2.0, 26.0, 3.0)))
sk(46, doze(6.0, 2.5, 0.0, (-4.0, -2.0, 24.0)))
sk(58, doze(6.0, 2.5, 0.0, (-3.0, 1.0, -26.0)))
sk(72, doze(7.0, 2.5, 0.0, (4.0, 0.0, -4.0)))
# 第二连：揉眼睛 -> 又点头
sk(84, doze(8.0, 3.0, 0.0, (10.0, 0.0, 2.0), arm_r=(-52.0, -34.0, 84.0, 10.0)))
sk(94, doze(11.0, 5.0, 0.0, (22.0, 2.0, 2.0), arm_r=(-66.0, -30.0, 70.0, 8.0)))
sk(104, doze(16.0, 8.0, 0.0, (34.0, 4.0, 6.0), arm_r=(-80.0, -8.0, 40.0, 4.0)))
sk(112, doze(4.0, 1.5, 0.0, (-8.0, 0.0, -6.0)))
sk(122, doze(8.0, 3.0, 0.0, (6.0, -1.0, -4.0)))
# 第三连：撑不住了
sk(136, doze(12.0, 5.5, 0.0, (20.0, 2.0, 2.0)))
sk(148, doze(17.0, 8.5, 0.0, (36.0, 5.0, 8.0)))
sk(156, doze(8.0, 3.5, 0.0, (0.0, 0.0, -10.0)))
sk(166, doze(13.0, 6.0, 0.0, (16.0, 2.0, 4.0)))
sk(180, doze(20.0, 10.0, 0.0, (34.0, 5.0, 8.0)))
# 趴下 -> 呼吸起伏
sk(194, nap_var(0.15))
sk(208, nap_var(0.55))
sk(222, nap_var(0.25))
sk(238, nap_var(0.85))
sk(256, nap_var(0.20))
sk(274, nap_var(0.80))
sk(292, nap_var(0.30))
sk(308, nap_var(0.75))
sk(322, nap_var(0.50))
sk(334, nap_var(0.60))
sk(338, nap_var(0.45))
for f in (1, 120, 216, 312, 338, 352):
    rk(f, 43.0, SEAT_Y, 0.0, 0.0)

# --- impact & sit-up (f341..364)  [rev2c: hands lift off the desk up toward the chest before dropping to the sides — no sweep through the desk top]
sk(341, nap_jolt())
sk(344, nap_rise())
sk(348, siyi_pose(lean=13.0, chest=7.0, head=(-2.0, 0.0, -4.0), L=(68.0, -34.0, 102.0, 14.0), R=(-68.0, -34.0, 102.0, 14.0),
                  hips=(0.0, 0.0, 0.0), legs=legs(-22.0, 26.0, -4.0, -22.0, 26.0, -4.0)))
sk(352, siyi_pose(lean=8.0, chest=4.0, head=(-4.0, 0.0, -8.0), L=(80.0, -4.0, 98.0, 14.0), R=(-80.0, -4.0, 98.0, 14.0),
                  legs=legs(-22.0, 26.0, -4.0, -22.0, 26.0, -4.0)))
sk(357, sit_pose(spine=5.0, chest=2.2, head=(-6.0, -2.0, -8.0), arm_l=(82.0, 0.0, 22.0, 3.0), arm_r=(-82.0, 0.0, 22.0, 3.0)))
sk(362, sit_pose(spine=7.0, chest=4.0, head=(-5.0, -2.0, -12.0), arm_l=(82.0, 0.0, 24.0, 3.0), arm_r=(-82.0, 0.0, 24.0, 3.0)))
sk(367, sit_pose(spine=12.0, chest=5.0, head=(-2.0, -2.0, -16.0), arm_l=(82.0, 0.0, 26.0, 3.0), arm_r=(-82.0, 0.0, 26.0, 3.0)))

# --- stand up (f372..388) + root  [rev2c: rises first with chest behind the desk edge (root y>=88), then steps right and turns]
rk(364, 43.4, 87.30, 0.0, 4.0)
rk(372, 43.6, 87.30, 0.0, 4.0)
rk(380, 44.8, 87.30, 0.0, 6.0)
rk(388, 49.0, 87.30, 0.0, 4.0)
rk(396, 56.6, 87.20, 0.0, 10.0)
rk(404, 61.4, 86.10, 0.0, 26.0)
sk(372, siyi_pose(lean=1.5, chest=1.0, head=(-2.0, 0.0, -10.0), L=(82.0, 5.0, 8.0, 3.0), R=(-82.0, 5.0, 8.0, 3.0),
                  hips=(0.0, 0.0, -0.95), legs=legs(-28.0, 36.0, -8.0, -28.0, 36.0, -8.0)))
sk(380, siyi_pose(lean=2.0, head=(-2.0, 0.0, -8.0), L=(82.0, 5.0, 8.0, 3.0), R=(-82.0, 5.0, 8.0, 3.0),
                  hips=(0.0, 0.0, -0.30), legs=legs(-10.0, 14.0, -4.0, -10.0, 14.0, -4.0)))
sk(388, siyi_pose(lean=2.0, head=(-2.0, 0.0, -12.0), L=(82.0, 5.0, 8.0, 3.0), R=(-82.0, 5.0, 8.0, 3.0)))
sk(404, siyi_pose(lean=1.0, head=(-2.0, 0.0, -18.0), L=(78.0, -2.0, 16.0, 4.0), R=(-78.0, -2.0, 16.0, 4.0)))
sk(420, siyi_pose(lean=1.0, head=(-2.0, 0.0, -17.0), L=(76.0, -4.0, 18.0, 4.0), R=(-76.0, -4.0, 18.0, 4.0)))

# --- S5/S6 walking  [rev2: exit right into the side aisle, walk to the open back
# lane behind row 4 (y=104), cross to the central aisle there, then walk forward.
# The old lateral lane at y~65.7 squeezed between row-3 students and row-4 desks
# and cut straight through 李诗雨 / 王梓涵 and their desks.]
rk(420, 61.4, 85.8, 0.0, 20.0)
rk(424, 61.6, 85.6, 0.0, 60.0)
rk(428, 62.0, 88.6, 0.0, 170.0)
rk(434, 62.2, 93.4, 0.0, 180.0)
rk(440, 62.2, 98.2, 0.0, 180.0)
rk(444, 60.0, 101.6, 0.0, 205.0)
rk(448, 54.0, 103.6, 0.0, 252.0)
rk(452, 49.4, 104.0, 0.0, 270.0)
rk(456, 45.6, 104.0, 0.0, 270.0)
for _f, _x in ((462, 39.6), (468, 33.6), (474, 27.6), (480, 21.6), (486, 15.6), (492, 9.6), (498, 3.6)):
    rk(_f, _x, 104.0, 0.0, 270.0)
rk(500, 2.4, 103.9, 0.0, 288.0)
rk(506, 0.6, 101.8, 0.0, 335.0)
rk(512, 0.3, 99.2, 0.0, 0.0)

# segment 1 poses (exit + back lane)
_k = 0
for _f in range(424, 507, 6):
    sk(_f, WALK_CYC[_k % 4]); _k += 1
sk(446, S_MINITURN)
sk(500, S_MINITURN)
sk(512, S_MINITURN)

# long central-aisle walk f512 -> 641 (constant ~1.017 px/frame)
for _f in range(516, 641, 4):
    rk(_f, 0.3, 99.2 - 1.017 * (_f - 512), 0.0, 0.0)
rk(641, 0.3, -32.0, 0.0, 0.0)
_k = 0
for _f in range(516, 641, 6):
    sk(_f, WALK_CYC[_k % 4]); _k += 1
sk(641, WALK_CYC[_k % 4])

# turn / step up to podium f646..666  [rev2b mark SY_POD; path kept right of the teacher's desk]
rk(641, 0.3, -32.0, 0.0, 0.0)
rk(646, 1.8, -36.0, 1.35, 12.0)
rk(652, 4.3, -38.8, 2.95, 48.0)
rk(658, 6.2, -40.8, 2.95, 118.0)
rk(666, *SY_POD)
rk(674, *SY_POD)
sk(646, siyi_pose(lean=8.0, head=(-2.0, 0.0, -10.0), L=(80.0, -4.0, 20.0, 4.0), R=(-80.0, -4.0, 20.0, 4.0),
                  hips=(0.0, 0.0, -0.1), legs=legs(-32.0, 34.0, -6.0, 10.0, 20.0, 4.0)))
sk(652, siyi_pose(lean=6.0, twist=-8.0, head=(-1.0, 0.0, -12.0), L=(80.0, -4.0, 18.0, 4.0), R=(-80.0, -4.0, 18.0, 4.0),
                  legs=legs(8.0, 10.0, 2.0, -26.0, 34.0, -4.0)))
sk(658, siyi_pose(lean=3.0, twist=10.0, head=(-1.0, 0.0, -16.0), L=(80.0, -4.0, 16.0, 4.0), R=(-80.0, -4.0, 16.0, 4.0),
                  legs=legs(-12.0, 16.0, -2.0, 10.0, 8.0, 2.0)))
sk(666, siyi_pose(lean=2.0, twist=4.0, head=(-1.0, 0.0, -14.0), L=(80.0, -4.0, 18.0, 4.0), R=(-80.0, -4.0, 18.0, 4.0)))
sk(678, S_ATT_SHY)
sk(690, S_ATT)
sk(696, S_ATT)
sk(704, siyi_pose(lean=0.0, head=(-2.0, 0.0, -20.0), L=(73.0, -3.0, 13.0, 3.0), R=(-73.0, -3.0, 13.0, 3.0)))
sk(712, siyi_pose(lean=0.0, head=(-2.0, 0.0, -21.0), L=(73.0, -3.0, 13.0, 3.0), R=(-73.0, -3.0, 13.0, 3.0)))
sk(724, siyi_pose(lean=0.0, head=(-1.0, 0.0, -20.0), L=(73.0, -3.0, 13.0, 3.0), R=(-73.0, -3.0, 13.0, 3.0)))
sk(736, siyi_pose(lean=0.0, head=(-1.0, 1.0, -18.0), L=(72.5, -3.0, 13.5, 3.0), R=(-72.5, -3.0, 13.5, 3.0)))

# S7 realization (wide-eyed, looks around, checks her own hands)
SY_PEEK = (3.6, -42.4, PLAT_Z, 150.0)      # tiptoe to the right end of the teacher's desk (clear of the podium volume)

for f in (760, 766, 774, 780):
    rk(f, *SY_POD)
sk(742, siyi_pose(lean=-0.5, head=(-4.0, 2.0, -16.0), L=(72.0, -4.0, 15.0, 4.0), R=(-72.0, -4.0, 15.0, 4.0)))
sk(746, siyi_pose(lean=-1.0, twist=4.0, head=(-9.0, -2.0, -22.0), L=(66.0, -24.0, 58.0, 9.0), R=(-66.0, -24.0, 58.0, 9.0)))
sk(750, siyi_pose(lean=-1.0, twist=6.0, head=(-8.0, -3.0, 24.0), L=(66.0, -24.0, 58.0, 9.0), R=(-66.0, -24.0, 58.0, 9.0)))
sk(756, siyi_pose(lean=0.0, twist=-6.0, head=(-3.0, 3.0, -30.0), L=(70.0, -10.0, 30.0, 5.0), R=(-70.0, -10.0, 30.0, 5.0)))
sk(760, siyi_pose(lean=1.0, twist=0.0, head=(-2.0, 0.0, 4.0), L=(64.0, -34.0, 66.0, 10.0), R=(-64.0, -34.0, 66.0, 10.0)))
sk(766, siyi_pose(lean=2.0, head=(-4.0, 0.0, -18.0), L=(72.0, -6.0, 18.0, 4.0), R=(-72.0, -6.0, 18.0, 4.0)))
sk(774, siyi_pose(lean=2.0, twist=8.0, head=(-6.0, -4.0, 26.0), L=(70.0, -8.0, 22.0, 4.0), R=(-70.0, -8.0, 22.0, 4.0)))
sk(780, siyi_pose(lean=2.0, twist=-6.0, head=(-5.0, 3.0, -24.0), L=(70.0, -8.0, 22.0, 4.0), R=(-70.0, -8.0, 22.0, 4.0)))

# S8a: tiptoes across the platform to peek over the teacher's desk (colour figure in the frozen grey class)
_TIP_A = siyi_pose(lean=3.0, twist=4.0, head=(-3.0, 0.0, -16.0), L=(74.0, -10.0, 26.0, 5.0), R=(-74.0, -10.0, 26.0, 5.0),
                   hips=(0.0, 0.0, 0.03), legs=legs(-16.0, 20.0, -5.0, 12.0, 10.0, 2.0))
_TIP_B = siyi_pose(lean=3.0, twist=-2.0, head=(-3.0, 0.0, -14.0), L=(74.0, -10.0, 26.0, 5.0), R=(-74.0, -10.0, 26.0, 5.0),
                   hips=(0.0, 0.0, 0.03), legs=legs(12.0, 10.0, 2.0, -16.0, 20.0, -5.0))
sk(786, _TIP_A)
root_line(788, 822, SY_POD[:3], SY_PEEK[:3], SY_POD[3], SY_PEEK[3], step=8)
for _i, _f in enumerate(range(790, 823, 8)):
    sk(_f, _TIP_A if _i % 2 == 0 else _TIP_B)
sk(826, siyi_pose(lean=7.0, twist=14.0, head=(2.0, -4.0, 20.0), L=(74.0, -20.0, 70.0, 4.0), R=(-76.0, -4.0, 20.0, 4.0)))
sk(830, siyi_pose(lean=14.0, twist=24.0, head=(18.0, -4.0, 24.0), L=(62.0, -46.0, 56.0, 6.0), R=(-78.0, 4.0, 20.0, 4.0),
                  hips=(0.0, 0.0, -0.08)))
sk(836, siyi_pose(lean=10.0, twist=16.0, head=(2.0, 4.0, 20.0), L=(68.0, -36.0, 62.0, 5.0), R=(-76.0, -4.0, 20.0, 4.0)))
rk(824, *SY_PEEK)
rk(840, *SY_PEEK)

# S8b: hurries back from the desk, waves at the frozen fingertip, checks the clock, returns to her mark
rk(842, *SY_PEEK)
root_line(842, 856, SY_PEEK[:3], (7.0, -39.0, PLAT_Z), SY_PEEK[3], 168.0, step=7)
rk(860, SY_S8B[0], SY_S8B[1], 2.95, SY_S8B[3])
rk(888, 7.1, -39.1, 2.95, 170.0)
rk(900, *SY_POD)
rk(912, *SY_POD)
sk(842, _TIP_B)
sk(848, _TIP_A)
sk(856, siyi_pose(lean=1.0, head=(-2.0, 0.0, -20.0), L=(72.0, -4.0, 15.0, 4.0), R=(-72.0, -4.0, 15.0, 4.0)))
sk(862, siyi_pose(lean=1.0, head=(-2.0, 0.0, -20.0), L=(72.0, -4.0, 15.0, 4.0), R=(-50.0, -50.0, 45.0, 5.0)))
sk(868, siyi_pose(lean=1.0, head=(-2.0, 0.0, -18.0), L=(72.0, -4.0, 15.0, 4.0), R=(-24.0, -62.0, 78.0, 12.0)))
sk(874, siyi_pose(lean=1.0, head=(-2.0, 0.0, -20.0), L=(72.0, -4.0, 15.0, 4.0), R=(-31.0, -55.0, 56.0, 5.0)))
sk(880, siyi_pose(lean=1.0, head=(-2.0, 0.0, -18.0), L=(72.0, -4.0, 15.0, 4.0), R=(-22.0, -65.0, 84.0, 14.0)))
sk(886, siyi_pose(lean=1.0, head=(-3.0, 0.0, -14.0), L=(72.0, -4.0, 15.0, 4.0), R=(-55.0, -30.0, 30.0, 6.0)))
sk(894, siyi_pose(lean=0.0, twist=22.0, head=(-16.0, 0.0, 30.0), L=(72.0, -4.0, 15.0, 4.0), R=(-70.0, -6.0, 18.0, 4.0)))
sk(902, siyi_pose(lean=1.0, head=(-2.0, 0.0, -22.0), L=(72.0, -4.0, 15.0, 4.0), R=(-72.0, -4.0, 15.0, 4.0)))
sk(908, S_ATT)
sk(912, S_ATT)
sk(924, S_ATT)
sk(936, S_ATT)

# S10a reactions
sk(948, S_ATT)
sk(961, S_ATT)
sk(968, S_FLINCH)
sk(978, siyi_pose(lean=1.0, head=(0.0, 0.0, -20.0), L=(70.0, -8.0, 25.0, 5.0), R=(-70.0, -8.0, 25.0, 5.0)))
sk(983, siyi_pose(lean=1.0, twist=-6.0, head=(-2.0, 0.0, -20.0), L=(70.0, -8.0, 25.0, 5.0), R=(-68.0, -8.0, 98.0, 8.0)))
sk(987, siyi_pose(lean=1.0, twist=-8.0, head=(-1.0, 0.0, -22.0), L=(70.0, -8.0, 25.0, 5.0), R=(-64.0, -12.0, 112.0, 12.0)))
sk(990, S_FLINCH2)
sk(998, siyi_pose(lean=0.5, head=(-1.0, 0.0, -20.0), L=(71.0, -7.0, 22.0, 4.5), R=(-71.0, -7.0, 22.0, 4.5)))
sk(1008, S_SHRINK)
sk(1013, siyi_pose(lean=1.0, twist=6.0, head=(-2.0, 0.0, -19.0), L=(66.0, -10.0, 105.0, 10.0), R=(-70.0, -8.0, 25.0, 5.0)))
sk(1020, S_FLINCH)
sk(1028, siyi_pose(lean=1.0, head=(0.0, 0.0, -20.0), L=(70.0, -8.0, 25.0, 5.0), R=(-70.0, -8.0, 25.0, 5.0)))
sk(1038, S_FLINCH3)
sk(1048, S_SHRINK)
sk(1056, S_SHRINK)

# S10b close-up reactions
sk(1066, siyi_pose(lean=3.0, twist=4.0, head=(3.0, 0.0, 22.0), L=(66.0, -22.0, 58.0, 11.0), R=(-66.0, -22.0, 58.0, 11.0), hips=(0.0, 0.0, -0.2)))
sk(1076, S_SHRINK_DEEP)
sk(1086, siyi_pose(lean=3.5, twist=-4.0, head=(5.0, 0.0, -24.0), L=(64.5, -23.0, 60.0, 11.0), R=(-64.5, -23.0, 60.0, 11.0), hips=(0.0, 0.0, -0.25)))
sk(1094, S_SHRINK_DEEP)
sk(1102, S_FLINCH2)
sk(1112, S_SHRINK_DEEP)
sk(1122, siyi_pose(lean=1.0, head=(-2.0, -2.0, -18.0), L=(68.0, -18.0, 46.0, 8.0), R=(-68.0, -18.0, 46.0, 8.0)))
sk(1132, siyi_pose(lean=3.0, head=(3.0, 2.0, -10.0), L=(64.0, -22.0, 58.0, 11.0), R=(-64.0, -22.0, 58.0, 11.0)))
sk(1142, siyi_pose(lean=5.0, head=(11.0, 0.0, -3.0), L=(64.0, -24.0, 62.0, 12.0), R=(-64.0, -24.0, 62.0, 12.0), hips=(0.0, 0.0, -0.25)))
sk(1152, S_SHRINK_DEEP)

# S10c wide reactions + small step backs
rk(1152, *SY_POD)
rk(1178, SY_POD_BACK[0], SY_POD_BACK[1], 2.95, 160.0)
rk(1218, 6.0, -42.0, 2.95, 160.0)
rk(1248, 6.0, -42.0, 2.95, 160.0)
rk(1262, 6.0, -42.0, 2.95, 160.0)
sk(1166, siyi_pose(lean=2.0, head=(-5.0, 3.0, -6.0), L=(72.0, -12.0, 34.0, 5.0), R=(-72.0, -12.0, 34.0, 5.0), hips=(0.0, 0.0, -0.05)))
sk(1178, siyi_pose(lean=8.0, head=(13.0, 0.0, -4.0), L=(66.0, -20.0, 48.0, 10.0), R=(-66.0, -20.0, 48.0, 10.0), hips=(0.0, 0.0, -0.15)))
sk(1192, S_SHRINK)
sk(1204, siyi_pose(lean=2.0, head=(-2.0, 0.0, -18.0), L=(68.0, -18.0, 46.0, 8.0), R=(-68.0, -18.0, 46.0, 8.0)))
sk(1216, S_FLINCH)
sk(1228, S_SHRINK)
sk(1238, S_BOW)
sk(1250, S_BOW)
sk(1258, siyi_pose(lean=3.0, head=(2.0, 0.0, -12.0), L=(70.0, -8.0, 24.0, 5.0), R=(-70.0, -8.0, 24.0, 5.0)))
sk(1262, S_ATT_SHY)

# turn & step off podium  [rev2b: descends along x~6 -> 4 -> 2.4 into the central aisle, clear of teacher desk]
rk(1266, 6.4, -41.5, 2.95, 170.0)
rk(1270, 5.8, -39.4, 1.38, 178.0)
rk(1274, 4.0, -37.0, 0.0, 180.0)
rk(1279, 2.4, -34.2, 0.0, 180.0)
sk(1266, siyi_pose(lean=2.0, twist=6.0, head=(0.0, 0.0, 0.0), L=(70.0, -6.0, 22.0, 4.0), R=(-70.0, -6.0, 22.0, 4.0)))
sk(1270, siyi_pose(lean=4.0, head=(2.0, 0.0, 0.0), L=(66.0, -10.0, 28.0, 5.0), R=(-66.0, -10.0, 28.0, 5.0),
                   hips=(0.0, 0.0, -0.25), legs=legs(-22.0, 28.0, -6.0, 14.0, 16.0, 4.0)))
sk(1274, siyi_pose(lean=2.0, head=(1.0, 0.0, 0.0), L=(72.0, -4.0, 15.0, 4.0), R=(-72.0, -4.0, 15.0, 4.0),
                   legs=legs(6.0, 8.0, 2.0, -8.0, 10.0, -2.0), hips=(0.0, 0.0, 0.05)))

# S11 walk back up the aisle f1279 -> 1368
root_line(1279, 1368, (2.4, -34.2, 0.0), (0.8, 34.2, 0.0), 180.0, 180.0, step=6)
k = 0
for f in range(1279, 1364, 6):
    sk(f, WALK_CYC[k % 4])
    k += 1
sk(1368, WALK_CYC[k % 4])
sk(1369 - 1, WALK_CYC[(k - 1) % 4]) if False else None

# S12a: return to seat (cut at f1369)
rk(1369, 60.8, 85.8, 0.0, -90.0)
rk(1374, 59.4, 87.0, 0.0, -84.0)
rk(1380, 51.6, 87.7, 0.0, -38.0)
rk(1386, 46.0, 87.45, 0.0, -6.0)
rk(1392, 43.6, 87.4, 0.0, 0.0)
rk(1398, 43.0, SEAT_Y, 0.0, 0.0)
rk(1408, 43.0, SEAT_Y, 0.0, 0.0)
rk(1416, 43.0, SEAT_Y, 0.0, 0.0)
rk(1495, 43.0, SEAT_Y, 0.0, 0.0)
rk(1560, 43.0, SEAT_Y, 0.0, 0.0)
sk(1369, siyi_pose(lean=3.0, head=(8.0, 0.0, 0.0), L=(70.0, -4.0, 18.0, 4.0), R=(-70.0, -4.0, 18.0, 4.0)))
sk(1374, siyi_pose(lean=3.0, twist=5.0, head=(10.0, 0.0, 8.0), L=(74.0, -4.0, 20.0, 4.0), R=(-74.0, -4.0, 20.0, 4.0),
                   legs=legs(th_l=-6.0, sh_l=8.0, th_r=8.0, sh_r=6.0), hips=(0.0, 0.0, 0.05)))
sk(1380, siyi_pose(lean=6.0, head=(8.0, 0.0, 4.0), L=(80.0, 0.0, 16.0, 4.0), R=(-80.0, 0.0, 16.0, 4.0),
                   hips=(0.0, 0.0, -0.30), legs=legs(-14.0, 20.0, -4.0, -12.0, 18.0, -3.0)))
sk(1386, sit_custom(spine=10.0, chest=3.5, head=(8.0, 0.0, 0.0), hips_z=-1.45, thigh=-30.0, shin=34.0, foot=-4.0,
                    arm_l=(82.0, 0.0, 22.0, 3.0), arm_r=(-82.0, 0.0, 22.0, 3.0)))
sk(1392, sit_custom(spine=8.0, chest=3.0, head=(10.0, 0.0, 0.0), hips_z=-2.1, thigh=-42.0, shin=42.0, foot=0.0))
sk(1398, sit_pose(spine=8.0, chest=3.0, head=(10.0, 0.0, 0.0)))
sk(1404, sit_pose(spine=9.0, chest=3.0, head=(13.0, 0.0, -2.0)))
sk(1408, sit_pose(spine=10.0, chest=3.5, head=(17.0, 0.0, -8.0), arm_r=(-94.0, -54.0, 104.0, 4.0)))
sk(1412, sit_pose(spine=10.5, chest=4.0, head=(18.0, 0.0, -9.0), arm_r=(-96.0, -61.0, 114.0, 4.0)))
sk(1416, sit_pose(spine=11.0, chest=4.0, head=(19.0, 0.0, -10.0), arm_r=(-96.0, -62.0, 116.0, 4.0)))
sk(1420, sit_pose(spine=10.0, chest=3.5, head=(18.0, 0.0, -8.0), arm_r=(-86.0, -74.0, 126.0, 6.0, 14.0)))
sk(1424, sit_pose(spine=9.0, chest=3.0, head=(16.0, 0.0, -6.0), arm_r=(-72.0, -88.0, 135.0, 8.0, 28.0)))
sk(1428, sit_pose(spine=8.5, chest=3.0, head=(14.0, 0.0, -5.0), arm_r=(-55.0, -98.0, 143.0, 10.0, 39.0)))
sk(1432, sit_pose(spine=8.0, chest=3.0, head=(13.0, -2.0, -5.0), arm_r=(-45.0, -105.0, 150.0, 10.0, 45.0)))
# S12b: inspect the blocky watch — puzzled tilt, glance up ("where did this come from?"), back to the watch
sk(1438, sit_pose(spine=8.0, chest=3.0, head=(13.0, -2.0, -13.0), arm_r=(-45.0, -105.0, 150.0, 10.0, 45.0)))
sk(1444, sit_pose(spine=7.5, chest=3.0, spine_z=2.0, head=(2.0, 16.0, -4.0), arm_r=(-45.0, -105.0, 150.0, 10.0, 45.0)))
sk(1450, sit_pose(spine=8.0, chest=3.0, head=(14.0, -2.0, -6.0), arm_r=(-45.0, -105.0, 150.0, 10.0, 45.0)))
# press #1 (f1457): thumb pushes the top button -> world turns B&W at f1458
sk(1454, sit_pose(spine=8.0, chest=3.0, head=(14.0, -2.0, -6.0), arm_r=(-47.0, -110.0, 154.0, 10.0, 49.0)))
sk(1457, sit_pose(spine=8.5, chest=3.2, head=(15.0, -2.0, -6.0), arm_r=(-39.0, -97.0, 141.0, 8.0, 37.0)))
sk(1460, sit_pose(spine=8.0, chest=3.0, head=(13.0, -2.0, -5.0), arm_r=(-45.0, -105.0, 150.0, 10.0, 45.0)))
# world is B&W: she looks up, left, right, then back at the watch
sk(1468, sit_pose(spine=7.5, chest=3.0, head=(4.0, 2.0, -2.0), arm_r=(-45.0, -105.0, 150.0, 10.0, 45.0)))
sk(1478, sit_pose(spine=7.0, chest=3.0, spine_z=3.0, head=(0.0, 17.0, 3.0), arm_r=(-45.0, -105.0, 150.0, 10.0, 45.0)))
sk(1490, sit_pose(spine=7.0, chest=3.0, spine_z=-3.0, head=(0.0, -15.0, -3.0), arm_r=(-45.0, -105.0, 150.0, 10.0, 45.0)))
sk(1497, sit_pose(spine=8.0, chest=3.0, head=(13.0, -2.0, -5.0), arm_r=(-45.0, -105.0, 150.0, 10.0, 45.0)))
# press #2 (f1502): click again -> colour snaps back at f1506
sk(1499, sit_pose(spine=8.0, chest=3.0, head=(13.0, -2.0, -5.0), arm_r=(-47.0, -110.0, 154.0, 10.0, 49.0)))
sk(1502, sit_pose(spine=8.5, chest=3.2, head=(14.0, -2.0, -5.0), arm_r=(-39.0, -97.0, 141.0, 8.0, 37.0)))
sk(1505, sit_pose(spine=8.0, chest=3.0, head=(13.0, -2.0, -5.0), arm_r=(-45.0, -105.0, 150.0, 10.0, 45.0)))
# colour is back: a beat of relief, she hugs the watch closer to her chest
sk(1514, sit_pose(spine=7.5, chest=3.0, head=(11.0, 0.0, -4.0), arm_r=(-45.0, -105.0, 150.0, 10.0, 45.0)))
sk(1522, sit_pose(spine=7.0, chest=3.0, head=(7.0, 0.0, 0.0), arm_r=(-45.0, -105.0, 150.0, 10.0, 45.0)))
sk(1530, sit_pose(spine=8.0, chest=3.2, head=(9.0, 0.0, 2.0), arm_r=(-45.0, -104.0, 149.0, 10.0, 44.0)))
sk(1536, sit_pose(spine=8.0, chest=3.2, head=(9.0, 0.0, 2.0), arm_r=(-45.0, -104.0, 149.0, 10.0, 44.0)))
sk(1560, sit_pose(spine=8.0, chest=3.2, head=(9.0, 0.0, 2.0), arm_r=(-45.0, -104.0, 149.0, 10.0, 44.0)))

# blink / wide-eye tracks  [new cut: 11 soft blinks only (old list had 29 twitchy 2-frame blinks)]
blink_centers = [396, 470, 560, 648, 906, 1078, 1196, 1336, 1402, 1516, 1530]
siyi_tracks = {}
for eye_bone in ('eye.L', 'eye.R'):
    keys = [(1, {'scale': (1.0, 1.0, 1.0)}),
            (338, {'scale': (1.0, 1.0, 1.0)}),
            (342, {'scale': (1.16, 1.16, 1.22)}),
            (358, {'scale': (1.10, 1.10, 1.14)}),
            (366, {'scale': (1.0, 1.0, 1.0)}),
            (1456, {'scale': (1.0, 1.0, 1.0)}),
            (1460, {'scale': (1.18, 1.18, 1.24)}),
            (1476, {'scale': (1.10, 1.10, 1.14)}),
            (1486, {'scale': (1.0, 1.0, 1.0)}),
            (1500, {'scale': (1.0, 1.0, 1.0)}),
            (1504, {'scale': (1.16, 1.16, 1.22)}),
            (1512, {'scale': (1.0, 1.0, 1.0)})]
    for bf in blink_centers:
        keys.append((bf - 3, {'scale': (1.0, 1.0, 1.0)}))
        keys.append((bf - 1, {'scale': (1.0, 1.0, 0.55)}))
        keys.append((bf, {'scale': (1.0, 1.0, 0.12)}))
        keys.append((bf + 1, {'scale': (1.0, 1.0, 0.55)}))
        keys.append((bf + 3, {'scale': (1.0, 1.0, 1.0)}))
    keys.append((1560, {'scale': (1.0, 1.0, 1.0)}))
    keys.sort(key=lambda kv: kv[0])
    ded = []
    for k in keys:
        if ded and ded[-1][0] == k[0]:
            ded[-1] = k
        else:
            ded.append(k)
    siyi_tracks[eye_bone] = ded


# ============================================================================
# Teacher animation keys
# ============================================================================
tea_keys = {}
tea_trans = {}


def tk(f, pose):
    tea_keys[int(f)] = pose


def trk(f, x, y, z=PLAT_Z, rot=180.0):
    tea_trans[int(f)] = (x, y, z, rot)


T_IDLE_READ = tea_pose(lean=9.0, head=(18.0, 0.0, -5.0), L=(62.0, -30.0, 65.0, 8.0), R=(-62.0, -30.0, 65.0, 8.0))
T_IDLE_READ2 = tea_pose(lean=9.5, head=(19.0, 0.0, -6.0), L=(62.0, -30.0, 65.0, 8.0), R=(-62.0, -30.0, 65.0, 8.0))
T_WAIT = tea_pose(lean=2.0, head=(-1.0, 0.0, -10.0), L=(68.0, -5.0, 15.0, 4.0), R=(-68.0, -5.0, 15.0, 4.0))
T_CROSS = tea_pose(lean=1.0, head=(0.0, 0.0, -6.0), L=(62.0, -22.0, 70.0, 10.0), R=(-62.0, -22.0, 70.0, 10.0))
T_POINT_FROZEN = tea_pose(lean=8.0, twist=-2.0, head=(3.0, 0.0, -7.0), L=(40.0, -90.0, 15.0, 2.0), R=(-68.0, -2.0, 12.0, 3.0))
T_POINT = tea_pose(lean=9.0, twist=-2.0, head=(3.0, 0.0, -10.0), L=(43.0, -92.0, 12.0, 2.0), R=(-64.0, -12.0, 35.0, 6.0))
T_POINT_HARD = tea_pose(lean=12.0, twist=-3.0, head=(4.0, 0.0, -12.0), L=(40.0, -94.0, 8.0, 0.0), R=(-62.0, -16.0, 42.0, 6.0))
T_POINT_WAG = tea_pose(lean=8.0, twist=-1.0, head=(2.0, 0.0, -8.0), L=(52.0, -84.0, 55.0, 8.0), R=(-68.0, -4.0, 15.0, 4.0))
T_POINT_BENT = tea_pose(lean=11.0, twist=-2.0, head=(4.0, 0.0, -10.0), L=(42.0, -92.0, 18.0, 2.0), R=(-62.0, -16.0, 45.0, 6.0))
T_BOTH_HIGH = tea_pose(lean=-2.0, head=(-3.0, 0.0, -4.0), L=(28.0, -46.0, 30.0, 8.0), R=(-28.0, -46.0, 30.0, 8.0))
T_PALMS = tea_pose(lean=1.0, head=(2.0, 0.0, -6.0), L=(45.0, -25.0, 58.0, 9.0), R=(-45.0, -25.0, 58.0, 9.0))
T_WIDE = tea_pose(lean=3.0, head=(2.0, 0.0, -8.0), L=(33.0, -20.0, 22.0, 5.0), R=(-33.0, -20.0, 22.0, 5.0))
T_CHOP = tea_pose(lean=14.0, twist=-2.0, head=(7.0, 0.0, -7.0), L=(60.0, -44.0, 55.0, 6.0), R=(-60.0, -44.0, 55.0, 6.0))
T_SLAM = tea_pose(lean=18.0, twist=-2.0, head=(10.0, 0.0, -6.0), L=(66.0, -10.0, 30.0, 4.0), R=(-66.0, -10.0, 30.0, 4.0))
T_SWEEP = tea_pose(lean=2.0, twist=4.0, head=(0.0, 0.0, -8.0), L=(48.0, -50.0, 45.0, 6.0), R=(-18.0, -35.0, 18.0, 4.0))
T_HIPS = tea_pose(lean=2.0, head=(3.0, 0.0, -8.0), L=(62.0, 3.0, 48.0, 4.0), R=(-62.0, 3.0, 48.0, 4.0))
T_FINAL_YELL = tea_pose(lean=14.0, twist=-2.0, head=(6.0, 0.0, -4.0), L=(45.0, -88.0, 15.0, 2.0), R=(-45.0, -88.0, 15.0, 2.0))
T_DISMISS = tea_pose(lean=9.0, twist=-3.0, head=(4.0, 0.0, -8.0), L=(38.0, -72.0, 8.0, 0.0), R=(-60.0, -20.0, 30.0, 5.0))

# roots  [rev2b: duty spot (25.0,-43.3); teacher strides over to TE_POD (31.5,-43.6) while Siyi climbs the steps]
# opening: teacher slowly patrols in from stage-left while reading, stops around f124
trk(1, 14.2, -43.2, PLAT_Z, 166.0)
trk(36, 17.4, -43.22, PLAT_Z, 171.0)
trk(72, 20.5, -43.26, PLAT_Z, 176.0)
trk(104, 23.2, -43.28, PLAT_Z, 180.0)
trk(126, 24.4, -43.3, PLAT_Z, 182.0)
trk(170, 24.7, -43.3, PLAT_Z, 183.0)
trk(240, *TE_DUTY)
trk(400, *TE_DUTY)
trk(620, *TE_DUTY)
trk(624, *TE_DUTY)
trk(638, 25.4, -43.35, PLAT_Z, 186.0)
trk(650, 28.2, -43.45, PLAT_Z, 205.0)
trk(660, 30.6, -43.55, PLAT_Z, 212.0)
trk(668, *TE_POD)
trk(960, *TE_POD)
trk(974, 30.4, -43.5, PLAT_Z, 210.0)
trk(990, 32.1, -43.7, PLAT_Z, 217.0)
trk(1004, 30.7, -43.55, PLAT_Z, 212.0)
trk(1020, 31.9, -43.66, PLAT_Z, 216.0)
trk(1034, 30.9, -43.55, PLAT_Z, 212.0)
trk(1042, 30.6, -43.5, PLAT_Z, 210.0)
trk(1048, 31.6, -43.62, PLAT_Z, 215.0)
trk(1056, *TE_POD)
trk(1152, *TE_POD)
trk(1168, 30.4, -43.3, PLAT_Z, 207.0)
trk(1188, 33.6, -43.85, PLAT_Z, 218.0)
trk(1208, 30.2, -43.3, PLAT_Z, 207.0)
trk(1228, 33.5, -43.8, PLAT_Z, 217.0)
trk(1248, 30.8, -43.5, PLAT_Z, 214.0)
trk(1278, 30.8, -43.5, PLAT_Z, 214.0)
trk(1296, 28.0, -43.4, PLAT_Z, 194.0)
trk(1312, 25.8, -43.32, PLAT_Z, 183.0)
trk(1320, *TE_DUTY)
trk(1368, *TE_DUTY)
trk(1560, *TE_DUTY)

# duty / S3
def _t_patrol(lead):
    l = legs(-13.0, 15.0, -3.0, 9.0, 8.0, 2.0) if lead == 'L' else legs(9.0, 8.0, 2.0, -13.0, 15.0, -3.0)
    return tea_pose(lean=9.0, head=(18.0, 0.0, -5.0), L=(62.0, -30.0, 65.0, 8.0), R=(-62.0, -30.0, 65.0, 8.0), legs=l)
for _f, _ld in [(1, 'L'), (16, 'R'), (32, 'L'), (48, 'R'), (64, 'L'), (80, 'R'), (96, 'L'), (112, 'R'), (126, 'L')]:
    tk(_f, _t_patrol(_ld))
tk(136, T_IDLE_READ)
tk(160, T_IDLE_READ2); tk(216, T_IDLE_READ)
tk(217, T_IDLE_READ)
tk(228, T_IDLE_READ2)
tk(236, tea_pose(lean=6.0, head=(-3.0, 0.0, -8.0), L=(68.0, -15.0, 25.0, 5.0), R=(-68.0, -15.0, 25.0, 5.0)))
tk(246, tea_pose(lean=2.0, head=(-2.0, 0.0, -10.0), L=(70.0, -2.0, 10.0, 3.0), R=(-70.0, -2.0, 10.0, 3.0)))
tk(256, tea_pose(lean=6.0, head=(4.0, 0.0, -8.0), L=(72.0, 0.0, 12.0, 3.0), R=(-82.0, -25.0, 22.0, 0.0)))
tk(264, tea_pose(lean=4.0, head=(-1.0, 0.0, -8.0), L=(70.0, -2.0, 12.0, 3.0), R=(-52.0, -38.0, 75.0, 12.0)))
tk(272, tea_pose(lean=-1.0, twist=5.0, head=(-1.0, 0.0, -10.0), L=(56.0, -24.0, 50.0, 8.0), R=(-28.0, 18.0, 86.0, 24.0)))
tk(278, tea_pose(lean=-2.0, twist=7.0, head=(-1.0, 0.0, -12.0), L=(55.0, -25.0, 55.0, 8.0), R=(-22.0, 28.0, 95.0, 35.0)))
tk(281, tea_pose(lean=8.0, twist=-5.0, head=(2.0, 0.0, -12.0), L=(58.0, -20.0, 45.0, 8.0), R=(-55.0, -92.0, 6.0, 0.0)))
tk(286, tea_pose(lean=10.0, twist=-5.0, head=(2.0, 0.0, -12.0), L=(58.0, -18.0, 42.0, 8.0), R=(-62.0, -98.0, 4.0, 0.0)))
tk(294, tea_pose(lean=5.0, head=(1.0, 0.0, -10.0), L=(66.0, -8.0, 18.0, 4.0), R=(-68.0, -40.0, 25.0, 4.0)))
tk(304, tea_pose(lean=4.0, twist=3.0, head=(0.0, 0.0, -8.0), L=(68.0, -5.0, 15.0, 4.0), R=(-68.0, -5.0, 15.0, 4.0)))
tk(312, tea_pose(lean=4.0, twist=3.0, head=(0.0, 2.0, -8.0), L=(68.0, -5.0, 15.0, 4.0), R=(-68.0, -5.0, 15.0, 4.0)))
tk(360, T_WAIT)
tk(430, T_CROSS)
tk(560, tea_pose(lean=1.0, head=(0.0, 0.0, -8.0), L=(62.0, -22.0, 70.0, 10.0), R=(-62.0, -22.0, 70.0, 10.0)))
tk(600, tea_pose(lean=1.0, head=(0.0, 0.0, -16.0), L=(62.0, -22.0, 70.0, 10.0), R=(-62.0, -22.0, 70.0, 10.0)))
tk(624, tea_pose(lean=1.0, head=(0.0, 0.0, -16.0), L=(62.0, -22.0, 70.0, 10.0), R=(-62.0, -22.0, 70.0, 10.0)))
tk(640, tea_pose(lean=2.0, head=(-1.0, 0.0, -14.0), L=(68.0, -8.0, 20.0, 4.0), R=(-68.0, -8.0, 20.0, 4.0)))
tk(650, tea_pose(lean=3.0, head=(-1.0, 0.0, -16.0), L=(68.0, -8.0, 20.0, 4.0), R=(-68.0, -8.0, 20.0, 4.0),
                legs=legs(-12.0, 14.0, -3.0, 10.0, 8.0, 2.0)))
tk(656, tea_pose(lean=2.0, head=(-1.0, 0.0, -16.0), L=(69.0, -4.0, 14.0, 4.0), R=(-69.0, -4.0, 14.0, 4.0)))
tk(660, tea_pose(lean=2.5, head=(-1.0, 0.0, -17.0), L=(69.0, -4.0, 14.0, 4.0), R=(-69.0, -4.0, 14.0, 4.0),
                legs=legs(10.0, 8.0, 2.0, -12.0, 14.0, -3.0)))
tk(668, tea_pose(lean=2.0, head=(-1.0, 0.0, -18.0), L=(70.0, -2.0, 10.0, 3.0), R=(-70.0, -2.0, 10.0, 3.0)))
tk(690, tea_pose(lean=2.0, head=(0.0, 0.0, -16.0), L=(70.0, -2.0, 10.0, 3.0), R=(-70.0, -2.0, 10.0, 3.0)))
tk(697, tea_pose(lean=3.0, head=(1.0, 0.0, -10.0), L=(62.0, -30.0, 60.0, 8.0), R=(-68.0, -2.0, 12.0, 3.0)))
tk(704, tea_pose(lean=5.0, twist=-1.0, head=(2.0, 0.0, -8.0), L=(46.0, -78.0, 80.0, 12.0), R=(-68.0, -2.0, 12.0, 3.0)))
tk(712, tea_pose(lean=7.0, twist=-2.0, head=(3.0, 0.0, -7.0), L=(42.0, -88.0, 25.0, 4.0), R=(-68.0, -2.0, 12.0, 3.0)))
tk(716, T_POINT_FROZEN)
tk(924, T_POINT_FROZEN)
tk(925, T_POINT_FROZEN)
tk(934, tea_pose(lean=7.0, twist=-1.0, head=(2.0, 0.0, -8.0), L=(48.0, -82.0, 40.0, 6.0), R=(-68.0, -2.0, 12.0, 3.0)))
tk(944, tea_pose(lean=5.0, twist=-1.0, head=(2.0, 0.0, -8.0), L=(60.0, -76.0, 70.0, 10.0), R=(-68.0, -2.0, 12.0, 3.0)))
tk(961, T_POINT)
tk(970, T_POINT_HARD)
tk(978, T_POINT_WAG)
tk(986, T_POINT_BENT)
tk(994, T_CHOP)
tk(1002, T_BOTH_HIGH)
tk(1010, T_PALMS)
tk(1018, T_WIDE)
tk(1026, T_CHOP)
tk(1034, T_POINT)
tk(1042, T_SLAM)
tk(1050, tea_pose(lean=6.0, head=(0.0, 0.0, -8.0), L=(50.0, -60.0, 40.0, 6.0), R=(-55.0, -40.0, 50.0, 6.0)))
tk(1056, T_POINT)
tk(1064, T_BOTH_HIGH)
tk(1074, T_POINT_HARD)
tk(1084, T_POINT_WAG)
tk(1094, T_POINT_BENT)
tk(1104, T_PALMS)
tk(1114, T_CHOP)
tk(1124, T_SLAM)
tk(1134, T_BOTH_HIGH)
tk(1144, T_POINT)
tk(1152, tea_pose(lean=10.0, twist=-2.0, head=(4.0, 0.0, -10.0), L=(44.0, -90.0, 14.0, 2.0), R=(-62.0, -16.0, 42.0, 6.0)))
tk(1153, T_WIDE)
tk(1164, T_POINT)
tk(1174, tea_pose(lean=16.0, twist=-2.0, head=(8.0, 0.0, -6.0), L=(62.0, -42.0, 55.0, 6.0), R=(-62.0, -42.0, 55.0, 6.0)))
tk(1184, tea_pose(lean=1.0, head=(0.0, 3.0, -6.0), L=(44.0, -25.0, 60.0, 10.0), R=(-44.0, -25.0, 60.0, 10.0)))
tk(1194, tea_pose(lean=-3.0, head=(-4.0, 0.0, -2.0), L=(24.0, -52.0, 26.0, 8.0), R=(-24.0, -52.0, 26.0, 8.0)))
tk(1204, T_SWEEP)
tk(1214, T_POINT_WAG)
tk(1224, T_HIPS)
tk(1232, T_FINAL_YELL)
tk(1240, T_FINAL_YELL)
tk(1248, tea_pose(lean=8.0, twist=-2.0, head=(3.0, 0.0, -6.0), L=(58.0, -50.0, 25.0, 4.0), R=(-58.0, -50.0, 25.0, 4.0)))
tk(1256, T_DISMISS)
tk(1264, T_CROSS)
tk(1290, tea_pose(lean=1.0, head=(0.0, 0.0, -8.0), L=(62.0, -22.0, 70.0, 10.0), R=(-62.0, -22.0, 70.0, 10.0)))
tk(1306, tea_pose(lean=2.0, head=(2.0, 0.0, -4.0), L=(68.0, -5.0, 18.0, 4.0), R=(-68.0, -5.0, 18.0, 4.0)))
tk(1322, tea_pose(lean=8.0, head=(16.0, 0.0, -2.0), L=(64.0, -28.0, 60.0, 8.0), R=(-64.0, -28.0, 60.0, 8.0)))
tk(1360, T_IDLE_READ)
tk(1368, T_IDLE_READ)
tk(1560, T_IDLE_READ)

# foot shuffle for teacher pacing f1160..1240 (small discrete steps layered via leg rots in keys during S10c)
# add slight leg offsets to selected pacing keys so she doesn't slide like a statue
for pf, ld in [(978, (-8, 10, -2, 7, 7, 1)), (994, (7, 7, 1, -8, 10, -2)), (1010, (-7, 9, -2, 6, 7, 1)),
               (1026, (8, 8, 1, -7, 9, -2)), (1042, (-9, 12, -2, 8, 9, 1)), (1050, (5, 6, 1, -5, 7, -1)),
               (1164, (-8, 10, 0, 6, 6, 0)), (1184, (6, 6, 0, -8, 10, 0)), (1204, (-8, 10, 0, 6, 6, 0)),
               (1224, (6, 8, 0, -6, 8, 0)), (1248, (-6, 8, 0, 5, 6, 0))]:
    if pf in tea_keys:
        tea_keys[pf]['bones'].update(legs(*ld))


# ============================================================================
# Lin Yiyi small reactions
# ============================================================================
def lin_pose(spine=7.0, chest=3.2, spine_z=4.0, head=(1.0, 4.0, 11.0)):
    p, _, _ = K.seated_pose(seat_top=SEAT_TOP, spine=spine, chest=chest, spine_z=spine_z, head=head,
                            arm_l=(84.0, -22.0, 92.0, 3.0), arm_r=(-84.0, -22.0, 92.0, 3.0))
    return p


lin_keys = [
    (1, lin_pose()),
    (337, lin_pose()),
    (345, lin_pose(spine_z=6.0, head=(0.0, 2.0, 28.0))),
    (380, lin_pose(spine_z=9.0, head=(-4.0, 0.0, 34.0))),
    (430, lin_pose(spine_z=8.0, head=(-6.0, 0.0, 30.0))),
    (520, lin_pose(spine_z=3.0, head=(2.0, 0.0, 6.0))),
    (700, lin_pose(spine_z=3.5, head=(4.0, 0.0, 12.0))),
    (960, lin_pose(spine_z=3.0, head=(5.0, 0.0, 10.0))),
    (1050, lin_pose(spine_z=4.0, head=(3.0, 0.0, 22.0))),
    (1240, lin_pose(spine_z=3.0, head=(4.0, 0.0, 12.0))),
    (1420, lin_pose(spine_z=7.0, head=(4.0, 0.0, 30.0))),
    (1470, lin_pose(spine_z=4.0, head=(8.0, 0.0, 18.0))),
    (1540, lin_pose(spine_z=4.0, head=(6.0, 0.0, 12.0))),
    (1560, lin_pose(spine_z=4.0, head=(6.0, 0.0, 12.0))),
]


# ============================================================================
# Classmates: ambient life (writing, breathing, glancing), story reactions and
# frozen mid-gesture poses during the grey time-stop (f708..f925)
# ============================================================================
NPC_CFG = {
    # name: seat px, writing intensity, animation phase
    '何雨桐': dict(sx=43.0, sy=24.5, w=1.00, ph=0.4),
    '吴天宇': dict(sx=-26.0, sy=88.5, w=0.90, ph=1.7),
    '唐可欣': dict(sx=43.0, sy=-7.5, w=1.00, ph=2.9),
    '张浩然': dict(sx=-43.0, sy=88.5, w=0.80, ph=0.9),
    '李诗雨': dict(sx=43.0, sy=56.5, w=0.70, ph=1.2),
    '沈嘉树': dict(sx=-43.0, sy=56.5, w=0.95, ph=2.2),
    '王梓涵': dict(sx=26.0, sy=56.5, w=0.80, ph=3.3),
    '罗杰': dict(sx=-43.0, sy=-7.5, w=0.75, ph=0.2),
    '苏晓彤': dict(sx=26.0, sy=-7.5, w=1.00, ph=1.9),
    '许星然': dict(sx=26.0, sy=24.5, w=0.90, ph=2.6),
    '赵明远': dict(sx=-26.0, sy=24.5, w=0.80, ph=3.8),
    '陆思远': dict(sx=-26.0, sy=56.5, w=0.90, ph=1.1),
    '陈宇航': dict(sx=-26.0, sy=-7.5, w=0.85, ph=0.6),
    '顾言': dict(sx=-43.0, sy=24.5, w=0.90, ph=2.4),
}

# frozen mid-gesture deltas (armature rest axes, degrees) applied on top of their seated base pose
FREEZE_POSES = {
    '唐可欣': {'upper_arm.L': [('Y', -118.0), ('X', -12.0)], 'forearm.L': [('Y', -18.0)], 'hand.L': [('Z', 8.0)],
               'head': [('X', -8.0), ('Z', 6.0)], 'spine': [('X', -2.0), ('Z', 4.0)]},                       # 举手
    '何雨桐': {'head': [('X', 6.0), ('Y', -8.0), ('Z', 40.0)], 'spine': [('Z', 15.0)], 'chest': [('Z', 6.0)],
               'forearm.R': [('X', -42.0)], 'upper_arm.R': [('X', -22.0)]},                                  # 托腮回头
    '李诗雨': {'head': [('X', 2.0), ('Y', 4.0), ('Z', 54.0)], 'spine': [('Z', 21.0), ('X', 2.0)], 'chest': [('Z', 8.0)],
               'upper_arm.R': [('X', -52.0), ('Y', 24.0)], 'forearm.R': [('X', -76.0)]},                     # 回头捂嘴
    '许星然': {'head': [('X', -26.0), ('Y', 4.0), ('Z', -6.0)], 'spine': [('X', -5.0)], 'chest': [('X', -4.0)],
               'upper_arm.R': [('X', -88.0), ('Y', 28.0)], 'forearm.R': [('X', -52.0)]},                     # 打哈欠
    '王梓涵': {'spine': [('Z', 26.0), ('X', 2.0)], 'chest': [('Z', 10.0)], 'head': [('Z', 22.0), ('X', 2.0)],
               'upper_arm.R': [('X', -46.0), ('Y', 10.0)], 'forearm.R': [('X', -38.0)], 'upper_arm.L': [('X', -18.0)]},   # 侧身说话
    '苏晓彤': {'spine': [('X', 24.0), ('Z', -8.0)], 'chest': [('X', 14.0)], 'head': [('X', 26.0), ('Z', -12.0)],
               'upper_arm.R': [('X', -18.0)], 'upper_arm.L': [('X', -10.0)]},                                  # 低头捡笔
    '吴天宇': {'upper_arm.R': [('X', -115.0), ('Y', 38.0)], 'forearm.R': [('X', -90.0)], 'head': [('X', -6.0), ('Y', -8.0), ('Z', -10.0)],
               'spine': [('X', 2.0)]},                                                                         # 挠头
    '陆思远': {'upper_arm.L': [('Y', -104.0), ('X', 10.0)], 'upper_arm.R': [('Y', 104.0), ('X', 10.0)],
               'forearm.L': [('Y', -28.0)], 'forearm.R': [('Y', 28.0)], 'spine': [('X', -8.0)], 'chest': [('X', -5.0)],
               'head': [('X', -14.0)]},                                                                        # 伸懒腰
    '赵明远': {'head': [('X', -4.0), ('Y', 8.0), ('Z', 4.0)], 'upper_arm.L': [('X', -26.0)], 'forearm.L': [('X', -56.0)],
               'spine': [('X', 2.0)]},                                                                         # 托腮
    '陈宇航': {'spine': [('Z', -24.0)], 'chest': [('Z', -8.0)], 'head': [('Z', -30.0), ('X', -2.0)],
               'upper_arm.L': [('X', -32.0)], 'forearm.L': [('X', -28.0)]},                                    # 转身说话
    '张浩然': {'head': [('Z', 48.0), ('X', -4.0)], 'spine': [('Z', 16.0)], 'chest': [('Z', 6.0)]},            # 转头看
    '沈嘉树': {'forearm.R': [('X', -14.0)], 'hand.R': [('Z', 12.0)], 'head': [('X', 4.0), ('Z', 2.0)]},       # 笔悬纸面
    '顾言': {'spine': [('X', 8.0), ('Z', -6.0)], 'head': [('X', -10.0), ('Z', 8.0), ('Y', 6.0)],
             'upper_arm.L': [('X', -16.0)], 'upper_arm.R': [('X', -12.0)]},                                    # 撑桌发呆
    '罗杰': {'head': [('X', -22.0), ('Z', -6.0)], 'spine': [('X', -10.0)], 'chest': [('X', -5.0)],
             'upper_arm.L': [('Y', 32.0)], 'upper_arm.R': [('Y', -32.0)]},                                     # 靠椅背仰头
}

# story look-windows: (f0, f1, target_x, target_y, weight, max_yaw, pitch)
NPC_LOOKS = {
    '唐可欣': [(964, 1018, 19, -43.5, 1.0, 26, 1), (1178, 1246, 19, -43.5, 1.0, 26, 1), (1300, 1362, 1.5, 26, 0.6, 26, 0)],
    '何雨桐': [(966, 1010, 19, -43.5, 1.0, 26, 1), (1080, 1130, 19, -43.5, 0.9, 26, 1), (1184, 1250, 19, -43.5, 1.0, 26, 1)],
    '李诗雨': [(964, 1024, 19, -43.5, 1.0, 26, 1), (1182, 1252, 19, -43.5, 1.0, 26, 1), (1286, 1366, 1.5, 28, 0.8, 30, 0),
               (1370, 1412, 43, 86, 1.0, 52, 3)],
    '王梓涵': [(972, 1030, 19, -43.5, 1.0, 26, 1), (1084, 1140, 19, -43.5, 0.9, 26, 1), (1292, 1360, 1.5, 28, 0.7, 30, 0),
               (1374, 1404, 43, 86, 0.75, 44, 3)],
    '许星然': [(1090, 1146, 19, -43.5, 0.9, 26, 1), (1190, 1250, 19, -43.5, 1.0, 26, 1), (1294, 1358, 1.5, 26, 0.6, 26, 0)],
    '苏晓彤': [(966, 1014, 19, -43.5, 1.0, 26, 1), (1186, 1244, 19, -43.5, 0.9, 26, 1)],
    '顾言': [(1176, 1244, 19, -43.5, 0.9, 24, 1)],
    '张浩然': [(1080, 1136, 19, -43.5, 0.85, 24, 1)],
    '沈嘉树': [(966, 1012, 19, -43.5, 0.85, 24, 1)],
    '赵明远': [(1288, 1356, 1.5, 26, 0.6, 26, 0)],
    '陈宇航': [(1298, 1360, 1.5, 26, 0.6, 26, 0)],
}


def _npc_dadd(d, bone, rots):
    d.setdefault(bone, []).extend(rots)


def _npc_merge(*ds):
    out = {}
    for d in ds:
        for b, rots in d.items():
            out.setdefault(b, []).extend(rots)
    return out


def _npc_scale(d, k):
    return {b: [(ax, deg * k) for ax, deg in rots] for b, rots in d.items()}


def _npc_bump(f, f0, f1, attack=8.0, release=12.0):
    if f <= f0 or f >= f1:
        return 0.0
    if f < f0 + attack:
        return 0.5 - 0.5 * math.cos(math.pi * (f - f0) / attack)
    if f > f1 - release:
        return 0.5 - 0.5 * math.cos(math.pi * (f1 - f) / release)
    return 1.0


def _npc_ambient(c, f):
    p = c['ph']; w = c['w']
    d = {}
    br = math.sin(2 * math.pi * f / 76.0 + p)
    slow = math.sin(2 * math.pi * f / 154.0 + p * 0.7)
    _npc_dadd(d, 'spine', [('X', 0.85 * br + 1.1 * slow)])
    _npc_dadd(d, 'chest', [('X', 0.6 * br)])
    wv = math.sin(2 * math.pi * f / 9.0 + p * 2.3)
    wv2 = math.sin(2 * math.pi * f / 13.0 + p * 1.1)
    wv3 = math.sin(2 * math.pi * f / 7.0 + p * 0.6)
    _npc_dadd(d, 'forearm.R', [('X', 2.0 * w * wv), ('Z', 2.4 * w * wv2)])
    _npc_dadd(d, 'hand.R', [('Z', 4.2 * w * wv3)])
    if w > 0.85:
        _npc_dadd(d, 'forearm.L', [('X', 1.1 * w * wv2)])
    _npc_dadd(d, 'head', [('X', 2.0 + 1.7 * math.sin(2 * math.pi * f / 17.0 + p) + 1.0 * wv2),
                          ('Z', 2.2 * w * math.sin(2 * math.pi * f / 54.0 + p * 1.7))])
    return d


def _npc_events(name, c, f):
    d = {}
    # 1) chalk hit: startle thump, then everyone steals a look at Siyi's desk
    s_amp = _npc_bump(f, 340, 350, 2.5, 6.0)
    if s_amp > 0:
        k = 1.0 if abs(c['sx']) < 35 else 0.75
        _npc_dadd(d, 'spine', [('X', -3.6 * s_amp * k)])
        _npc_dadd(d, 'head', [('X', -5.5 * s_amp * k)])
    la = _npc_bump(f, 342, 404, 9.0, 16.0)
    if la > 0:
        tx, ty = 43.0, 86.0
        yaw = math.degrees(math.atan2(tx - c['sx'], -(ty - c['sy'])))
        k = 1.0 if c['sx'] > 0 else 0.55
        yaw = max(-52.0, min(52.0, yaw)) * k * la
        _npc_dadd(d, 'head', [('X', -4.0 * la), ('Z', yaw)])
        _npc_dadd(d, 'spine', [('Z', 0.30 * yaw), ('X', 1.0 * la)])
        _npc_dadd(d, 'chest', [('Z', 0.10 * yaw)])
    # 2) scripted look windows
    for (f0, f1, tx, ty, k, myaw, pitch) in NPC_LOOKS.get(name, []):
        amp = _npc_bump(f, f0, f1, 10.0, 14.0)
        if amp <= 0:
            continue
        yaw = math.degrees(math.atan2(tx - c['sx'], -(ty - c['sy'])))
        yaw = max(-myaw, min(myaw, yaw)) * k * amp
        _npc_dadd(d, 'head', [('X', pitch * amp), ('Z', yaw)])
        _npc_dadd(d, 'spine', [('Z', 0.32 * yaw)])
        _npc_dadd(d, 'chest', [('Z', 0.10 * yaw)])
    return d


def _npc_frozen(name):
    return FREEZE_POSES.get(name, {'head': [('X', 3.0), ('Z', 6.0)], 'spine': [('X', 1.0)]})


def _npc_delta_at(name, c, f, prev_f=None):
    """delta for key frame f (handles freeze blend)."""
    if f <= 700:
        return _npc_merge(_npc_ambient(c, f), _npc_events(name, c, f))
    if f < 708:
        t = {700: 0.0, 704: 0.55}.get(f, (f - 700) / 8.0)
        reg = _npc_merge(_npc_ambient(c, f), _npc_events(name, c, f))
        return _npc_merge(_npc_scale(reg, 1.0 - t), _npc_scale(_npc_frozen(name), t))
    if f <= 925:
        return _npc_frozen(name)
    if f == 929:
        return _npc_frozen(name)
    if f == 934:
        reg = _npc_merge(_npc_ambient(c, f), _npc_events(name, c, f))
        return _npc_merge(reg, {'spine': [('X', -3.2)], 'head': [('X', -6.0)]})
    return _npc_merge(_npc_ambient(c, f), _npc_events(name, c, f))


def build_npc_action(rig, name, c):
    act = bpy.data.actions.new('EP_NPC_' + name)
    act.use_fake_user = True
    if rig.animation_data is None:
        rig.animation_data_create()
    try:
        slot = act.slots.new(id_type='OBJECT', name=rig.name)
    except Exception as e:
        print('[npc] slot create failed:', e)
        slot = None
    rig.animation_data.action = act
    if slot is not None:
        rig.animation_data.action_slot = slot
    bones = []
    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        B = pb.bone.matrix_local.to_quaternion().copy()
        bones.append((pb, B, B.inverted(), pb.rotation_quaternion.copy(), pb.location.copy()))
    # key frames: dense grid outside freeze, sparse boundary keys through the freeze
    frames = set(range(1, 700, 4)) | {700, 704, 708, 925, 929, 934, 940} | set(range(940, 1561, 4)) | {1560}
    frames = sorted(frames)
    last_q = {}
    for f in frames:
        d = _npc_delta_at(name, c, f)
        for pb, B, Bi, base_q, base_loc in bones:
            rots = d.get(pb.name, [])
            qd = poses._q_from_rots(rots) if rots else Quaternion((1, 0, 0, 0))
            q = (Bi @ qd @ B) @ base_q
            q.normalize()
            if pb.name in last_q and q.dot(last_q[pb.name]) < 0:
                q.negate()
            last_q[pb.name] = q.copy()
            pb.rotation_quaternion = q
            pb.keyframe_insert('rotation_quaternion', frame=f)
    # keep original pose-bone locations (seated hips offset) safe: key once at both ends
    for pb, B, Bi, base_q, base_loc in bones:
        pb.location = base_loc
        pb.keyframe_insert('location', frame=1)
        pb.keyframe_insert('location', frame=F_END)
    set_channelbag_interp(act, slot=slot or act.slots[0], paths={'location'}, mode='LINEAR')
    rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
    return act


for _nm, _cfg in NPC_CFG.items():
    _rig = bpy.data.objects.get('RIG_' + _nm)
    if _rig is None:
        print('[npc] rig missing', _nm)
        continue
    _act = build_npc_action(_rig, _nm, _cfg)
    poses.assign_action(_rig, _act)


# ============================================================================
# Build actions
# ============================================================================
def build_full_rig_action(rig, name, pose_keys, trans_keys, tracks=None):
    kf = sorted(pose_keys.items(), key=lambda kv: kv[0])
    act = poses.build_action(rig, name, kf, skip_main=poses.FACE_BONES, end_frame=F_END, tracks=tracks)
    poses.assign_action(rig, act)
    rig.rotation_mode = 'XYZ'
    for f, (x, y, z, rot) in sorted(trans_keys.items()):
        rig.location = Vector((x * U, y * U, z * U))
        rig.rotation_euler = (0.0, 0.0, math.radians(rot))
        rig.keyframe_insert('location', frame=f)
        rig.keyframe_insert('rotation_euler', frame=f)
    set_channelbag_interp(act, paths={'location', 'rotation_euler'}, mode='LINEAR')
    return act


siyi_act = build_full_rig_action(siyi, 'EP_Siyi', siyi_keys, siyi_trans, tracks=siyi_tracks)
tea_act = build_full_rig_action(tea, 'EP_Teacher', tea_keys, tea_trans, tracks=None)
lin_act = poses.build_action(lin, 'EP_LinYiyi', sorted(lin_keys, key=lambda kv: kv[0]),
                            skip_main=poses.FACE_BONES, end_frame=F_END, tracks=None)
poses.assign_action(lin, lin_act)

# Siyi's custom props in same collection as her: mark smudge; keep sweat drop normal
# ensure rig transforms evaluate
poses.assign_action(siyi, siyi_act)
poses.assign_action(tea, tea_act)


# ============================================================================
# Camera animation
# ============================================================================
def aim_quat(loc_px, tgt_px):
    loc = Vector(loc_px) * U
    tgt = Vector(tgt_px) * U
    return (tgt - loc).to_track_quat('-Z', 'Y')


shot_cam = []
_prev_q = [None]


def add_camera_keys(keys):
    """keys: [(frame, (locx,locy,locz), (tx,ty,tz), lens)]; start a new shot call -> pass newshot=True via lens-key boundary"""
    prev = None
    for f, loc, tgt, lens in keys:
        q = aim_quat(loc, tgt)
        if prev is not None and q.dot(prev) < 0:
            q.negate()
        prev = q.copy()
        shot_cam.append((int(f), loc, tgt, q.copy(), lens))


# S1 opening
add_camera_keys([
    (1, (0, 128, 46), (0, -32, 18), 21.5),
    (60, (0, 115, 43.5), (0, -33, 18), 21.5),
    (120, (0, 102, 41), (0, -34, 18), 21.5),
])
# S2 nap (side-on from Siyi's left: silhouette of head on desk + pink sleeve, neighbor watching)
add_camera_keys([
    (121, (80.5, 77.7, 33.8), (43, 78.2, 16.5), 34),
    (216, (78, 75.7, 31.5), (43, 78.2, 16.5), 35),
])
# S3 teacher finds out  [rev2: teacher at TE_DUTY (25.0,-43.3)]
add_camera_keys([
    (217, (27.0, 3.0, 33.5), (24.8, -43.2, 23.5), 27),
    (312, (26.2, -2.5, 32.5), (24.8, -43.2, 23.5), 27),
])
# S4 chalk hits: whole desk + standing Siyi in frame
add_camera_keys([
    (313, (68, 46, 40), (45, 84, 20.5), 26),
    (420, (66, 48, 39.5), (45.5, 84, 21.0), 26),
])
# S5 stand up & leave desk  [rev2: follows her out to the side aisle, up to the back lane (y~104) and into the central aisle]
add_camera_keys([
    (421, (14, 60, 36.0), (59.0, 85.5, 22.0), 27.5),
    (446, (14, 65, 37.0), (55.5, 102.5, 21.5), 27.5),
    (470, (5, 69, 38.0), (31.0, 104.0, 20.5), 27.5),
    (494, (-5, 63, 37.0), (8.5, 103.6, 21.5), 27.5),
    (514, (-14, 54, 35.5), (0.3, 96, 22.0), 27.5),
    (540, (-16, 44, 33.0), (0.3, 83, 22.5), 27.5),
])
# S6a tracking walk (f541-616): front view, pulled back so whole body fits
# [rev2: Siyi now walks the central aisle at ~1.017 px/frame starting f512 from y=99.2]
s6a_keys = []
for f in (541, 560, 580, 600, 616):
    sy = 99.2 - 1.017 * (f - 512)
    s6a_keys.append((f, (0.6, sy - 38.0, 23.5), (0.0, sy, 25.0), 28))
add_camera_keys(s6a_keys)
# S6b podium arrival: from the class side-right, clear of her path  [rev2b: marks Siyi x=6.5 / teacher x=31.5, mid x~19]
add_camera_keys([
    (617, (24.5, -13.0, 34.5), (17.0, -42.8, 24.6), 25),
    (696, (25.0, -16.0, 33.8), (19.0, -42.8, 24.6), 25),
])
# S7 freeze  [rev2b: wider two-shot for marks x=6.5 / x=31.5]
add_camera_keys([
    (697, (24.5, -19.0, 33.0), (19.1, -42.6, 25.2), 24),
    (768, (24.0, -21.5, 32.4), (19.1, -42.6, 25.2), 24),
])
# S8a wide grey classroom
add_camera_keys([
    (769, (-16.0, 46.0, 45.0), (15.0, -41.0, 22.5), 24),
    (840, (-6.0, 30.0, 42.0), (15.0, -41.0, 22.5), 24),
])
# S8b testing frozen teacher / looking at clock  [rev2b: two-shot across the gap, Siyi x~6.9, teacher x=31.5]
add_camera_keys([
    (841, (20.6, -14.6, 31.6), (19.2, -43.0, 26.5), 29.5),
    (912, (19.6, -18.5, 31.2), (19.2, -43.0, 26.5), 29.5),
])
# S9 clock close-up
add_camera_keys([
    (913, (0.3, -25.5, 52.4), (0.0, -51.35, 52.4), 55),
    (960, (0.0, -21.0, 52.4), (0.0, -51.35, 52.4), 55),
])
# S10a two-shot scolding
add_camera_keys([
    (961, (24.5, -19.0, 32.6), (19.3, -42.6, 25.2), 26),
    (1056, (24.0, -21.5, 32.0), (19.3, -42.6, 25.2), 26),
])
# S10b Siyi close-up (face + blue sweat drop); teacher's pointing hand enters from frame-left
add_camera_keys([
    (1057, (2.6, -8.6, 29.4), (6.9, -42.0, 28.0), 58),
    (1152, (3.2, -10.2, 29.2), (6.9, -42.0, 28.0), 58),
])
# S10c wide scolding & dismissal  [rev2b: marks Siyi 6.5 / teacher 31.5, centred x~19]
add_camera_keys([
    (1153, (11.5, 14.0, 37.5), (18.0, -42.5, 23.2), 24.5),
    (1278, (10.5, 8.0, 36.0), (18.0, -42.5, 23.2), 24.5),
])
# S11 walking back up the aisle, seen from behind
add_camera_keys([
    (1279, (0.9, -50.0, 38.0), (0.8, 6.0, 22.0), 24.5),
    (1300, (0.9, -47.0, 37.0), (0.8, 8.0, 22.0), 24.5),
    (1325, (0.95, -40.0, 35.5), (0.8, 11.0, 22.0), 24.5),
    (1350, (1.0, -30.0, 33.5), (0.8, 14.0, 22.0), 24.5),
    (1368, (1.0, -24.0, 33.0), (0.8, 14.0, 22.0), 24.5),
])
# S12a back at seat (front-right high angle): sits, notices the watch, picks it up and raises it
add_camera_keys([
    (1369, (57.0, 63.0, 40.5), (45.5, 83.3, 20.3), 33),
    (1432, (55.6, 64.4, 39.6), (43.2, 83.2, 21.6), 33),
])
# S12b medium close-up: holding the blocky watch, puzzled, clicks the button -> B&W; clicks again -> colour returns
add_camera_keys([
    (1433, (54.8, 61.4, 26.2), (41.9, 82.4, 23.0), 40),
    (1470, (54.1, 62.3, 26.0), (42.0, 82.3, 23.0), 40),
    (1500, (53.4, 63.1, 25.8), (42.0, 82.6, 22.9), 40),
    (1536, (52.8, 63.7, 25.5), (42.0, 82.6, 22.6), 40),
    (1560, (52.6, 63.9, 25.4), (42.0, 82.6, 22.5), 40),
])

# create camera object action
cam.animation_data_create()
cam_act = bpy.data.actions.new('EP_Camera')
cam.animation_data.action = cam_act
cam_slot = cam_act.slots.new(id_type='OBJECT', name=cam.name)
cam.animation_data.action_slot = cam_slot
cam.rotation_mode = 'QUATERNION'
for f, loc, tgt, q, lens in shot_cam:
    cam.location = Vector(loc) * U
    cam.rotation_quaternion = q
    cam.keyframe_insert('location', frame=f)
    cam.keyframe_insert('rotation_quaternion', frame=f)
set_channelbag_interp(cam_act, slot=cam_slot, paths={'location', 'rotation_quaternion'}, mode='BEZIER')

# lens keys (data action)
cam.data.animation_data_clear()
cam.data.animation_data_create()
lens_act = bpy.data.actions.new('EP_CameraLens')
cam.data.animation_data.action = lens_act
lens_slot = lens_act.slots.new(id_type='CAMERA', name=cam.data.name)
cam.data.animation_data.action_slot = lens_slot
# keys at shot boundaries: start and end of every shot (lens constant inside)
shot_bounds = [(1, 120, 21.5), (121, 216, 34.5), (217, 312, 27), (313, 420, 26), (421, 540, 27.5),
               (541, 616, 28), (617, 696, 25), (697, 768, 24), (769, 840, 24), (841, 912, 29.5),
               (913, 960, 55), (961, 1056, 26), (1057, 1152, 58), (1153, 1278, 24.5), (1279, 1368, 24.5),
               (1369, 1432, 33), (1433, 1560, 40)]
for f0, f1, ln in shot_bounds:
    for ff in (f0, f1):
        cam.data.lens = ln
        cam.data.keyframe_insert('lens', frame=ff)
# constant interpolation for lens keys
try:
    cb = lens_act.layers[0].strips[0].channelbag(lens_slot)
    for fc in cb.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'
except Exception as e:
    print('[warn] lens interp:', e)


# ============================================================================
# Chalk: hand -> flight -> impact -> desk; dust burst
# ============================================================================
def eval_mesh_bbox_center(obj):
    deps = bpy.context.evaluated_depsgraph_get()
    deps.update()
    ev = obj.evaluated_get(deps)
    mw = ev.matrix_world
    pts = [mw @ Vector(c) for c in ev.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return (mn + mx) * 0.5


def eval_bone_world(rig, bone, frame, tail=True):
    sc.frame_set(int(frame))
    bpy.context.view_layer.update()
    pb = rig.pose.bones[bone]
    p = pb.tail if tail else pb.head
    return rig.matrix_world @ p.copy()


sc.frame_set(338)
bpy.context.view_layer.update()
head_center_338 = eval_mesh_bbox_center(siyi.children['Head'] if 'Head' in siyi.children else bpy.data.objects['Head'])
# top-back of the head where a chalk from the teacher lands (world: +Y is toward the back of the class, +Z up)
hit_pos = head_center_338 + Vector((-0.8, 3.0, 3.2)) * U
print('[chalk] head center@338 px', tuple(round(v / U, 2) for v in head_center_338),
      'hit px', tuple(round(v / U, 2) for v in hit_pos))

# chalk world keys
chalk_loc_keys = []  # (frame, Vector world, rot euler)
# hand positions f264..280
for f in (264, 269, 274, 278, 280):
    p = eval_bone_world(tea, 'hand.R', f, tail=True)
    # a little outward offset so the chalk reads in the fingers
    p = p + Vector((0.3, 0.5, 0.2)) * U
    chalk_loc_keys.append((f, p, (0.2, 0.4, 1.1)))
# flight f280 -> 338
start_p = chalk_loc_keys[-1][1]
for f in range(282, 338, 2):
    t = (f - 280) / 58.0
    # horizontal ease-in (slight), parabolic arc
    ux = t * t * (3 - 2 * t) * 0.25 + t * 0.75
    p = start_p.lerp(hit_pos, ux)
    p.z += 11.0 * U * 4 * t * (1 - t) * 0.5  # arc apex ~ +11px*0.5? keep moderate
    rot = (0.7 * t * 10, 0.4 + 6.0 * t, 0.9 * t * 5)
    chalk_loc_keys.append((f, p, rot))
chalk_loc_keys.append((338, hit_pos.copy(), (2.5, 7.5, 4.0)))
# bounce: hit -> desk  [rev2: lands on the cleared desk area, left of the plant pot]
desk_y = 81.2
desk_x = 45.8
bounce_pts = [
    (342, hit_pos + Vector((1.5, 1.8, 4.0)) * U, (3.2, 10.5, 5.0)),
    (347, Vector((45.2, 80.4, 15.4)) * U, (1.4, 13.0, 3.4)),
    (351, Vector((desk_x, desk_y, DESK_Z + 0.22)) * U, (0.0, 14.8, 0.0)),
    (355, Vector((desk_x - 0.9, desk_y + 0.35, DESK_Z + 0.20)) * U, (0.0, 16.8, 0.0)),
    (360, Vector((desk_x - 0.4, desk_y + 0.1, DESK_Z + 0.18)) * U, (0.0, 16.2, 0.0)),
    (1560, Vector((desk_x - 0.4, desk_y + 0.1, DESK_Z + 0.18)) * U, (0.0, 16.2, 0.0)),
]
for f, p, rot in bounce_pts:
    chalk_loc_keys.append((f, p, rot))

# remove duplicates and sort
chalk_loc_keys = sorted(chalk_loc_keys, key=lambda kv: kv[0])
seen = set()
chalk_clean = []
for k in chalk_loc_keys:
    if k[0] in seen:
        # overwrite later entries (bounce points matter)
        chalk_clean = [x for x in chalk_clean if x[0] != k[0]]
    seen.add(k[0])
    chalk_clean.append(k)

chalk.animation_data_create()
for f, p, rot in chalk_clean:
    chalk.location = p
    chalk.rotation_euler = rot
    chalk.keyframe_insert('location', frame=f)
    chalk.keyframe_insert('rotation_euler', frame=f)
set_obj_action_interp(chalk, 'LINEAR')

# visible from f263 onward, hidden before
chalk.hide_render = True
chalk.keyframe_insert('hide_render', frame=1)
chalk.hide_render = True
chalk.keyframe_insert('hide_render', frame=262)
chalk.hide_render = False
chalk.keyframe_insert('hide_render', frame=263)
set_obj_action_interp(chalk, 'CONSTANT')

# dust burst at f338
for i, (ob, s) in enumerate(dust_objs):
    ang = rng.uniform(0, 2 * math.pi)
    rad = rng.uniform(0.8, 3.2)
    up = rng.uniform(1.5, 5.5)
    vx = math.cos(ang) * rad
    vy = math.sin(ang) * rad * 0.8 + 0.8
    p0 = hit_pos + Vector((vx, vy, up)) * U
    p1 = hit_pos + Vector((vx * 1.4, vy * 1.4, up * 0.6 - 2.2)) * U
    p2 = hit_pos + Vector((vx * 1.6, vy * 1.5, up * 0.3 - 4.5)) * U
    ob.animation_data_create()
    for f, loc, sca in [(1, hit_pos, 0.0), (337, hit_pos, 0.0), (338, p0, 0.25 * s), (340, p0, s),
                        (344, p1, s * 0.85), (349, p2, 0.0), (352, p2, 0.0), (1560, p2, 0.0)]:
        ob.location = loc
        ob.scale = (sca, sca, sca)
        ob.keyframe_insert('location', frame=f)
        ob.keyframe_insert('scale', frame=f)
    set_obj_action_interp(ob, 'LINEAR')


# ============================================================================
# Pillow animation, note/overlay visibility, sweat drop
# ============================================================================
if pillow:
    pillow.rotation_mode = 'XYZ'
    pillow.animation_data_create()
    # rev2: the pillow mesh is modelled in world space with its object origin at (0,0,0);
    # rotating the object about Z therefore swung it around the whole classroom (it flew
    # through desks/students and landed inside Lin Yiyi). Rotate about its own centre instead.
    _PC = Vector((43.0, 76.6, 0.0))
    def _pil_loc(tx, ty, tz, rz):
        a = math.radians(rz)
        c, s = math.cos(a), math.sin(a)
        rx = _PC.x * c - _PC.y * s
        ry = _PC.x * s + _PC.y * c
        return Vector((_PC.x + tx - rx, _PC.y + ty - ry, tz)) * U
    pkeys = [
        (1, (0.0, 0.0, 0.0), 0.0),
        (360, (0.0, 0.0, 0.0), 0.0),
        (372, (1.6, -0.45, 0.45), 3.0),
        (392, (PIL_OFF[0] - 0.2, PIL_OFF[1] + 0.1, 0.25), PIL_OFF[3] - 2.0),
        (402, (PIL_OFF[0], PIL_OFF[1], 0.0), PIL_OFF[3]),
        (1560, (PIL_OFF[0], PIL_OFF[1], 0.0), PIL_OFF[3]),
    ]
    for f, off, rz in pkeys:
        pillow.location = _pil_loc(off[0], off[1], off[2], rz)
        pillow.rotation_euler = (0.0, 0.0, math.radians(rz))
        pillow.keyframe_insert('location', frame=f)
        pillow.keyframe_insert('rotation_euler', frame=f)
    set_obj_action_interp(pillow, 'LINEAR')


def set_hidden_intervals(ob, visible_intervals, default_visible=False):
    """visible_intervals: [(f0, f1), ...] inclusive; toggles hide_render with CONSTANT fcurves."""
    events = []
    if default_visible:
        events.append((1, False))
    else:
        events.append((1, True))
    for f0, f1 in visible_intervals:
        events.append((f0, False))
        events.append((f1 + 1, True))
    # clean duplicates keeping last for same frame
    d = {}
    for f, hid in events:
        d[f] = hid
    # insert keys at boundary-1 and boundary to guarantee crisp cut even with interpolation
    keys = []
    prev = None
    for f in sorted(d):
        if f > 1:
            keys.append((f - 1, d[f] if prev is None else prev))
        keys.append((f, d[f]))
        prev = d[f]
    keys.append((F_END, prev if prev is not None else True))
    # dedupe
    dd = {}
    for f, h in keys:
        dd[f] = h
    ob.animation_data_create()
    for f in sorted(dd):
        ob.hide_render = bool(dd[f])
        ob.keyframe_insert('hide_render', frame=f)
    set_obj_action_interp(ob, 'CONSTANT')


# pocket watch appears on her desk only after Siyi returns to seat
set_hidden_intervals(watch, [(1369, F_END)], default_visible=False)
# sweat drop only in S10b close-up
set_hidden_intervals(sweat_ob, [(1064, 1148)], default_visible=False)
# teacher brows / mouth
set_hidden_intervals(brows_ob, [(700, 1284)], default_visible=False)
# mouth speaks: open intervals
open_intervals = [(702, 924), (926, 934), (942, 948), (954, 960), (962, 968), (971, 977), (980, 986),
                  (988, 995), (998, 1004), (1007, 1014), (1017, 1024), (1026, 1033), (1036, 1042),
                  (1045, 1050), (1052, 1058), (1060, 1066), (1068, 1074), (1076, 1082), (1084, 1090),
                  (1092, 1098), (1100, 1107), (1110, 1116), (1118, 1124), (1126, 1132), (1134, 1141),
                  (1143, 1150), (1152, 1158), (1160, 1166), (1168, 1174), (1176, 1182), (1184, 1190),
                  (1192, 1199), (1201, 1207), (1209, 1215), (1217, 1223), (1225, 1231), (1233, 1241),
                  (1243, 1250), (1252, 1258), (1260, 1264)]
set_hidden_intervals(mouth_open_ob, open_intervals, default_visible=False)
# closed mouth overlay: ONLY in the gaps between open intervals (was always-on -> overlapped the open mouth = double mouth)
_closed_intervals = []
_cur = 700
for _o0, _o1 in open_intervals:
    if _o0 > _cur:
        _closed_intervals.append((_cur, _o0 - 1))
    _cur = max(_cur, _o1 + 1)
if _cur <= 1266:
    _closed_intervals.append((_cur, 1266))
set_hidden_intervals(mouth_closed_ob, _closed_intervals, default_visible=False)

# ensure all visibility fcurves are constant
for ob in (watch, sweat_ob, brows_ob, mouth_open_ob, mouth_closed_ob):
    set_obj_action_interp(ob, 'CONSTANT')

# smudge visible from impact onwards; hidden before f338
set_hidden_intervals(smudge_ob, [(338, F_END)], default_visible=False)


# ============================================================================
# Scene render settings, markers, save
# ============================================================================
sc.render.engine = 'BLENDER_EEVEE'
try:
    sc.eevee.taa_render_samples = 8
except Exception:
    pass
try:
    sc.eevee.use_raytracing = False
except Exception:
    pass
sc.render.resolution_x = 1600
sc.render.resolution_y = 900
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'RGB'
sc.render.film_transparent = False
sc.render.use_file_extension = True
sc.render.fps = FPS

# timeline markers
for m in list(sc.timeline_markers):
    sc.timeline_markers.remove(m)
markers = [
    ('S01_雨夜自习', 1), ('S02_思艺打瞌睡', 121), ('S03_老师发现', 217), ('S04_粉笔命中', 313),
    ('S05_起立离座', 421), ('S06a_走廊跟拍', 541), ('S06b_走上讲台', 617), ('S07_瞬间褪色', 697),
    ('S08a_定格全景', 769), ('S08b_试探老师', 841), ('S09_时钟跳字', 913), ('S10a_训话双人', 961),
    ('S10b_思艺特写', 1057), ('S10c_训话全景', 1153), ('S11_走下讲台', 1279), ('S12a_回到座位', 1369),
    ('S12b_按下按钮', 1433),
]
for name, f in markers:
    sc.timeline_markers.new(name, frame=f)

# set frame 1, assign actions, update
sc.frame_set(1)
bpy.context.view_layer.update()

# custom scene metadata for renderer / post
sc['ep_total_frames'] = F_END
sc['ep_fps'] = FPS
sc['ep_bw_start'] = 716       # desaturation begins
sc['ep_bw_full'] = 738        # fully B&W
sc['ep_bw_end'] = 925         # colour snaps back at this frame
sc['ep_siyi_spot'] = [2.5, -44.0, 2.95]
sc['ep_bw2_start'] = 1458
sc['ep_bw2_full'] = 1466
sc['ep_bw2_end'] = 1506

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print('[build_ep01] saved', OUT_BLEND)