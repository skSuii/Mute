# -*- coding: utf-8 -*-
"""渲染深度对比图（16 位灰度）：zd_siyi = 只显示思艺；zd_other = 隐藏思艺。
用法：blender -b 空区间_第1集.blend --python render_zdepth.py -- --start 716 --end 912 --root DIR
输出：DIR/zd_siyi/f%04d.png, DIR/zd_other/f%04d.png
"""
import bpy, sys, os, time

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
kw = {}
i = 0
while i < len(argv):
    if argv[i].startswith('--'):
        kw[argv[i][2:]] = argv[i + 1] if i + 1 < len(argv) else ''
        i += 2
    else:
        i += 1
start = int(kw.get('start', 716)); end = int(kw.get('end', 912))
root = kw.get('root')
s_dir = os.path.join(root, 'zd_siyi'); o_dir = os.path.join(root, 'zd_other')
os.makedirs(s_dir, exist_ok=True); os.makedirs(o_dir, exist_ok=True)
W = int(kw.get('width', 1600)); H = int(kw.get('height', 900))

sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 4
try:
    sc.eevee.use_raytracing = False
except Exception:
    pass
sc.render.resolution_x = W; sc.render.resolution_y = H; sc.render.resolution_percentage = 100
sc.render.fps = 24
sc.render.use_sequencer = False
sc.render.film_transparent = True
sc.render.image_settings.media_type = 'IMAGE'
sc.render.image_settings.file_format = 'PNG'
sc.render.image_settings.color_mode = 'BW'
sc.render.image_settings.color_depth = '16'
sc.render.image_settings.compression = 10
sc.render.use_file_extension = True
try:
    sc.view_settings.view_transform = 'Raw'
    sc.view_settings.look = 'None'
except Exception as e:
    print('[zdepth] view warn', e)

siyi = []; other = []
for ob in sc.objects:
    if ob.type in ('MESH', 'CURVE', 'SURFACE', 'FONT', 'META'):
        if ob.animation_data:
            ob.animation_data_clear()
        if ob.get('ep_siyi_part', False):
            siyi.append(ob)
        else:
            other.append(ob)
print('[zdepth] siyi', len(siyi), 'other', len(other), flush=True)

vl = sc.view_layers[0]
vl.use_pass_z = True
ng = bpy.data.node_groups.new('ZDepthComp', 'CompositorNodeTree')
ng.interface.new_socket(name='Image', in_out='OUTPUT', socket_type='NodeSocketColor')
rl = ng.nodes.new('CompositorNodeRLayers'); rl.scene = sc; rl.layer = vl.name
outn = ng.nodes.new('NodeGroupOutput')
mul = ng.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.use_clamp = False
mul.inputs[1].default_value = 0.9 / float(sc.camera.data.clip_end)
ng.links.new(rl.outputs['Depth'], mul.inputs[0])
ng.links.new(mul.outputs[0], outn.inputs[0])
sc.compositing_node_group = ng
sc.render.use_compositing = True


def set_vis(show_list, hide_list):
    for ob in show_list:
        ob.hide_render = False
    for ob in hide_list:
        ob.hide_render = True


t_all = time.time()
for f in range(start, end + 1):
    sc.frame_set(f)
    bpy.context.view_layer.update()
    # 1) Siyi only
    set_vis(siyi, other)
    # v4: the blocky watch is tagged ep_siyi_part (kept colored in S12b) but it only exists from f1369
    if f < 1369:
        for _ob in siyi:
            if _ob.name == 'EP_PocketWatch':
                _ob.hide_render = True
    sc.render.filepath = os.path.join(s_dir, 'f%04d.png' % f)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    t1 = time.time()
    # 2) Others only
    set_vis(other, siyi)
    sc.render.filepath = os.path.join(o_dir, 'f%04d.png' % f)
    bpy.ops.render.render(write_still=True)
    if f % 10 == 0 or f == start:
        print('[zdepth] f%d siyi %.2fs other %.2fs total %.0fs' % (f, t1 - t0, time.time() - t1, time.time() - t_all), flush=True)
print('[zdepth] DONE %d-%d in %.0fs' % (start, end, time.time() - t_all), flush=True)