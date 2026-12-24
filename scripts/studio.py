"""Studio helpers: EEVEE render settings, neutral studio lights, camera rig, soft shadow plane."""
import math
import bpy
from mathutils import Vector


def srgb_hex_to_linear(hexstr):
    h = hexstr.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def setup_render(scene, res_x=960, res_y=1200, samples=96):
    """EEVEE (Blender 5.x real-time engine) — renders headless in seconds per shot."""
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            scene.render.engine = eng
            break
        except TypeError:
            continue
    scene.eevee.taa_render_samples = samples
    try:
        scene.eevee.use_shadows = True
    except Exception:
        pass
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 30
    scene.render.use_file_extension = True
    # colour management: keep pastel palette faithful
    for vt in ("Standard", "Khronos PBR Neutral", "AgX"):
        try:
            scene.view_settings.view_transform = vt
            print(f"[studio] view_transform = {vt}")
            break
        except Exception:
            continue
    try:
        scene.view_settings.look = "None"
    except Exception:
        pass
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    print(f"[studio] render engine = {scene.render.engine}, TAA samples = {scene.eevee.taa_render_samples}")


def _make_area(name, loc, target, energy, size, color, collection):
    ld = bpy.data.lights.new(name, type="AREA")
    ld.shape = "SQUARE"
    ld.size = size
    ld.energy = energy
    ld.color = color
    ob = bpy.data.objects.new(name, ld)
    collection.objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


def setup_studio(scene, main_collection=None):
    """Create Studio collection: dark world, neutral studio lights, camera rig, soft contact-shadow plane."""
    coll = bpy.data.collections.get("Studio")
    if coll is None:
        coll = bpy.data.collections.new("Studio")
        scene.collection.children.link(coll)

    # world: dark plain background
    world = bpy.data.worlds.get("StudioWorld") or bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (*srgb_hex_to_linear("#1F1D25"), 1.0)
    bg.inputs["Strength"].default_value = 1.0

    # camera / light orbit rig
    rig = bpy.data.objects.new("StudioRig", None)
    rig.empty_display_size = 0.3
    coll.objects.link(rig)

    # camera (orthographic, sits at local -Y)
    cam_data = bpy.data.cameras.new("Cam_Studio")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 2.75
    cam_data.clip_start = 0.1
    cam_data.clip_end = 100.0
    cam = bpy.data.objects.new("Cam_Studio", cam_data)
    coll.objects.link(cam)
    cam.parent = rig
    scene.camera = cam

    # lights (rig-local coordinates: camera looks from -Y toward +Y)
    # Calibrated for the Standard view transform (whites near 0.94, never clipped) in EEVEE.
    # EEVEE does not simulate multi-bounce GI, so the three side/back lights get a 1.55x
    # compensation (the top light only 1.15x) to keep the same airy pastel exposure as the
    # original Cycles calibration.
    lights = {}
    ls = 0.62 * 1.55   # EEVEE exposure compensation on the 0.62 Cycles calibration
    lights["key"] = _make_area("Light_Key", (-2.9, -4.4, 3.7), (0, 0, 1.15), 430.0 * ls, 3.4, (1.0, 0.975, 0.96), coll)
    lights["fill"] = _make_area("Light_Fill", (3.6, -3.6, 1.8), (0, 0, 1.0), 120.0 * ls, 4.5, (0.955, 0.97, 1.0), coll)
    lights["rim"] = _make_area("Light_Rim", (2.0, 3.8, 3.3), (0, 0, 1.3), 320.0 * ls, 2.8, (0.98, 0.97, 1.0), coll)
    lights["top"] = _make_area("Light_Top", (0.0, -0.6, 5.2), (0, 0, 1.4), 90.0 * 0.62 * 1.15, 4.0, (1.0, 0.98, 1.0), coll)
    for ob in lights.values():
        ob.parent = rig

    # soft contact-shadow floor: a 12 m plane at z = -0.001 with a radial alpha falloff
    # (dark emission blended over transparency). The world stays the exact flat #1F1D25 and
    # only a soft ellipse under the feet darkens by a few levels — EEVEE-friendly and the
    # plain Transparent/Emission mix also renders in Cycles (no Cycles-only shadow-catcher flag).
    mesh = bpy.data.meshes.new("Floor_SoftShadow")
    s = 6.0
    mesh.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    mesh.update()
    floor = bpy.data.objects.new("Floor_SoftShadow", mesh)
    floor.location = (0, 0, -0.001)
    coll.objects.link(floor)
    mat = bpy.data.materials.new("M_Floor_SoftShadow")
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*srgb_hex_to_linear("#0F0D15"), 1.0)
    em.inputs["Strength"].default_value = 1.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "DIVIDE"; mx.inputs[1].default_value = 0.88  # ellipse rx (m)
    my = nt.nodes.new("ShaderNodeMath"); my.operation = "DIVIDE"; my.inputs[1].default_value = 0.50  # ellipse ry (m)
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.interpolation = "EASE"
    cr.elements[0].position = 0.0
    cr.elements[0].color = (1, 1, 1, 1)
    cr.elements[1].position = 1.0
    cr.elements[1].color = (0, 0, 0, 1)
    mid = cr.elements.new(0.40)
    mid.color = (0.45, 0.45, 0.45, 1)
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    nt.links.new(sep.outputs[0], mx.inputs[0])
    nt.links.new(sep.outputs[1], my.inputs[0])
    nt.links.new(mx.outputs[0], comb.inputs[0])
    nt.links.new(my.outputs[0], comb.inputs[1])
    nt.links.new(comb.outputs[0], ln.inputs[0])
    nt.links.new(ln.outputs["Value"], ramp.inputs[0])
    nt.links.new(ramp.outputs["Color"], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    try:
        mat.surface_render_method = "BLENDED"
    except Exception:
        pass
    floor.data.materials.append(mat)

    set_view(scene, azimuth=0.0, elev=5.0)
    return {"rig": rig, "cam": cam, "lights": lights, "floor": floor, "collection": coll}


def set_view(scene, azimuth=0.0, elev=5.0, ortho_scale=2.75, target_z=1.03, dist=8.0):
    """Rotate the studio rig around Z (azimuth 0 = front view) and tilt camera down by elev deg."""
    rig = bpy.data.objects["StudioRig"]
    cam = bpy.data.objects["Cam_Studio"]
    rig.rotation_euler = (0.0, 0.0, math.radians(azimuth))
    e = math.radians(elev)
    cam.location = (0.0, -dist * math.cos(e), target_z + dist * math.sin(e))
    cam.rotation_euler = (math.radians(90.0 - elev), 0.0, 0.0)
    cam.data.ortho_scale = ortho_scale
