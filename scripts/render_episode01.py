# -*- coding: utf-8 -*-
"""
《空区间》第1集 渲染脚本
用法示例：
  blender -b 空区间_第1集.blend --python scripts/render_episode01.py -- --mode color --start 1 --end 520 --out D:\...\renders\color
  blender -b 空区间_第1集.blend --python scripts/render_episode01.py -- --mode mask  --start 714 --end 926 --out D:\...\renders\masks
"""
import bpy, sys, os, time, json
from bpy_extras.object_utils import world_to_camera_view

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
kw = {}
i = 0
while i < len(argv):
    if argv[i].startswith('--'):
        kw[argv[i][2:]] = argv[i + 1] if i + 1 < len(argv) else ''
        i += 2
    else:
        i += 1
mode = kw.get('mode', 'color')
start = int(kw.get('start', 1)); end = int(kw.get('end', 1560))
out = kw.get('out')
os.makedirs(out, exist_ok=True)
samples = int(kw.get('samples', 8 if mode == 'color' else 4))
W = int(kw.get('width', 1600)); H = int(kw.get('height', 900))

sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = samples
try:
    sc.eevee.use_raytracing = False
except Exception:
    pass
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
sc.render.fps = 24
sc.render.use_sequencer = False
sc.render.use_compositing = False
sc.render.image_settings.media_type = 'IMAGE'
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_depth = '8'
sc.render.image_settings.compression = 10
sc.render.use_file_extension = True

if mode == 'mask':
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = 'RGBA'
    # hide everything except Siyi's marked meshes (16 body parts + chalk smudge)
    for ob in sc.objects:
        if ob.type in ('MESH', 'CURVE', 'SURFACE', 'FONT', 'META'):
            if not ob.get('ep_siyi_part', False):
                # clear hide_render animation so frame_set() cannot un-hide props like teacher brows/mouth
                if ob.animation_data:
                    ob.animation_data_clear()
                ob.hide_render = True
    # any curves/lights etc. keep (lights don't show with transparent film)
elif mode == 'occl':
    # 遮挡遮罩：隐藏思艺，只渲染其余场景（RGBA）。后期 keep = 思艺遮罩 * (1 - occl alpha)
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = 'RGBA'
    for ob in sc.objects:
        if ob.type in ('MESH', 'CURVE', 'SURFACE', 'FONT', 'META'):
            if ob.get('ep_siyi_part', False):
                if ob.animation_data:
                    ob.animation_data_clear()
                ob.hide_render = True
elif mode in ('zdepth_siyi', 'zdepth_other'):
    # 深度图模式：zdepth_siyi=只显示思艺；zdepth_other=隐藏思艺。用 16 位灰度 PNG 输出 Z 深度，
    # 后期据此判断思艺是否被老师等前景遮挡：d_siyi <= d_other 处保留彩色。
    sc.render.film_transparent = True
    sc.render.image_settings.color_mode = 'BW'
    sc.render.image_settings.color_depth = '16'
    hide_siyi = (mode == 'zdepth_other')
    for ob in sc.objects:
        if ob.type in ('MESH', 'CURVE', 'SURFACE', 'FONT', 'META'):
            is_s = bool(ob.get('ep_siyi_part', False))
            if (hide_siyi and is_s) or ((not hide_siyi) and not is_s):
                if ob.animation_data:
                    ob.animation_data_clear()
                ob.hide_render = True
    vl = sc.view_layers[0]
    vl.use_pass_z = True
    try:
        sc.view_settings.view_transform = 'Raw'
        sc.view_settings.look = 'None'
    except Exception as e:
        print('[zdepth] view_settings warn', e)
    ng = bpy.data.node_groups.new('ZDepthComp', 'CompositorNodeTree')
    ng.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = ng.nodes.new('CompositorNodeRLayers')
    rl.scene = sc
    rl.layer = vl.name
    print('[zdepth] rl outputs', [o.name for o in rl.outputs], flush=True)
    outn = ng.nodes.new('NodeGroupOutput')
    print('[zdepth] out inputs', [x.name for x in outn.inputs], flush=True)
    # 深度单位是 Blender 单位（几~几十），需除以 clip_end 压到 0..1 才能写入 16 位 PNG
    try:
        mul = ng.nodes.new('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        mul.inputs[1].default_value = 0.9 / float(sc.camera.data.clip_end)
        mul.use_clamp = False
        ng.links.new(rl.outputs['Depth'], mul.inputs[0])
        ng.links.new(mul.outputs[0], outn.inputs[0])
        print('[zdepth] math node ok', mul.bl_idname, flush=True)
    except Exception as e:
        print('[zdepth] math node FAIL', e, flush=True)
        ng.links.new(rl.outputs['Depth'], outn.inputs[0])
    sc.compositing_node_group = ng
    sc.render.use_compositing = True
else:
    sc.render.film_transparent = False
    sc.render.image_settings.color_mode = 'RGB'
    # dump chalk screen projection for post trail (once, cheap)
    try:
        cam = sc.camera
        ch = bpy.data.objects['EP_Chalk']
        proj = {}
        for f in range(280, 339):
            sc.frame_set(f); bpy.context.view_layer.update()
            co = world_to_camera_view(sc, cam, ch.matrix_world.translation)
            proj[f] = [round(co.x, 4), round(co.y, 4), bool(ch.hide_render)]
        with open(os.path.join(out, '..', 'chalk_proj.json'), 'w') as fp:
            json.dump(proj, fp)
    except Exception as e:
        print('[render] proj dump failed:', e)

t_all = time.time()
for f in range(start, end + 1):
    sc.frame_set(f)
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(out, f'f{f:04d}.png')
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    if f % 20 == 0 or f == start:
        print(f'[render:{mode}] f{f} {time.time()-t0:.2f}s total {time.time()-t_all:.0f}s', flush=True)
print(f'[render:{mode}] DONE {start}-{end} in {time.time()-t_all:.0f}s', flush=True)