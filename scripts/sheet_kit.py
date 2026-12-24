"""Tiny 2D compositor built on Blender: emission planes with SDF rounded corners + text objects.

Layout is in pixels with a TOP-LEFT origin; 1 world unit = 1 px.  Layers are stacked along +Z and
alpha-composited through Transparent BSDF masks (rendered with Cycles, Standard view transform,
so flat sRGB colours round-trip exactly).  Used by make_sheets.py to typeset the preview sheets.
"""
import os

import bpy

from studio import srgb_hex_to_linear

FONT_DIR = "C:/Windows/Fonts"
FONT_FILES = {
    "sans": ("bahnschrift.ttf",),
    "semi": ("seguisb.ttf", "segoeuib.ttf"),
    "bold": ("segoeuib.ttf", "seguisb.ttf"),
    "mono": ("consola.ttf",),
    "monob": ("consolab.ttf", "consola.ttf"),
    "cjk": ("msyh.ttc", "simhei.ttf"),
    "cjkb": ("msyhbd.ttc", "msyh.ttc"),
}
# measured: cap height (px) = CAP_RATIO[font] * Blender font size
CAP_RATIO = {
    "sans": 0.515, "semi": 0.405, "bold": 0.405,
    "mono": 0.485, "monob": 0.505,
    "cjk": 0.585, "cjkb": 0.585,
}


class _N:
    """Math-node expression helper."""

    def __init__(self, nt):
        self.nt = nt

    def math(self, op, a, b=None, clamp=False):
        n = self.nt.nodes.new("ShaderNodeMath")
        n.operation = op
        n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = float(v)
            else:
                self.nt.links.new(v, n.inputs[i])
        return n.outputs[0]


def _ident(socks, ident):
    return next(s for s in socks if s.identifier == ident)


def _build_material(name, qw, qh, w, h, r, fill_hex=None, border_hex=None, bw=0.0, image=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    N = _N(nt)
    uv = nt.nodes.new("ShaderNodeTexCoord").outputs["UV"]
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(uv, sep.inputs[0])
    px = N.math("MULTIPLY", sep.outputs[0], qw)
    py = N.math("MULTIPLY", sep.outputs[1], qh)

    def sdf(ww, hh, rr):
        qx = N.math("SUBTRACT", N.math("ABSOLUTE", N.math("SUBTRACT", px, qw / 2.0)), ww / 2.0 - rr)
        qy = N.math("SUBTRACT", N.math("ABSOLUTE", N.math("SUBTRACT", py, qh / 2.0)), hh / 2.0 - rr)
        mx = N.math("MAXIMUM", qx, 0.0)
        my = N.math("MAXIMUM", qy, 0.0)
        ln = N.math("SQRT", N.math("ADD", N.math("MULTIPLY", mx, mx), N.math("MULTIPLY", my, my)))
        mn = N.math("MINIMUM", N.math("MAXIMUM", qx, qy), 0.0)
        return N.math("SUBTRACT", N.math("ADD", ln, mn), rr)

    mask = N.math("SUBTRACT", 0.5, sdf(w, h, r), clamp=True)

    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 1.0
    if image is not None:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = image
        tex.interpolation = "Linear"
        tex.extension = "CLIP"
        nt.links.new(uv, tex.inputs["Vector"])
        col = tex.outputs["Color"]
    else:
        rgb = nt.nodes.new("ShaderNodeRGB")
        rgb.outputs[0].default_value = (*srgb_hex_to_linear(fill_hex), 1.0)
        col = rgb.outputs[0]

    if border_hex:
        inner = N.math("SUBTRACT", 0.5, sdf(w - 2.0 * bw, h - 2.0 * bw, max(r - bw, 0.0)), clamp=True)
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MIX"
        mix.clamp_factor = True
        nt.links.new(inner, _ident(mix.inputs, "Factor_Float"))
        _ident(mix.inputs, "A_Color").default_value = (*srgb_hex_to_linear(border_hex), 1.0)
        nt.links.new(col, _ident(mix.inputs, "B_Color"))
        col = _ident(mix.outputs, "Result_Color")

    nt.links.new(col, em.inputs["Color"])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    ms = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mask, ms.inputs[0])
    nt.links.new(tr.outputs[0], ms.inputs[1])
    nt.links.new(em.outputs[0], ms.inputs[2])
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(ms.outputs[0], out.inputs["Surface"])
    return mat


class Sheet:
    """One sheet = one throw-away Blender scene."""

    def __init__(self, width, height, name="Sheet"):
        self.W, self.H, self.name = width, height, name
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc = bpy.context.scene
        sc.name = name
        self.scene = sc
        self.z = 0.0
        self.fonts = {}
        for key, files in FONT_FILES.items():
            for fn in files:
                p = os.path.join(FONT_DIR, fn)
                if os.path.exists(p):
                    self.fonts[key] = bpy.data.fonts.load(p, check_existing=True)
                    break
        self.plain_mats = {}
        self.mat_count = 0
        self.images = {}

        cd = bpy.data.cameras.new("SheetCam")
        cd.type = "ORTHO"
        cd.ortho_scale = float(width)
        cd.sensor_fit = "HORIZONTAL"
        cd.clip_start = 0.1
        cd.clip_end = 600.0
        cam = bpy.data.objects.new("SheetCam", cd)
        sc.collection.objects.link(cam)
        cam.location = (width / 2.0, height / 2.0, 250.0)
        sc.camera = cam

    # ------------------------------------------------------------------ utils
    def _next_z(self):
        self.z += 0.05
        return self.z

    def _image(self, path):
        key = os.path.abspath(path)
        if key not in self.images:
            self.images[key] = bpy.data.images.load(key, check_existing=True)
        return self.images[key]

    def _plain(self, hexstr):
        if hexstr not in self.plain_mats:
            mat = bpy.data.materials.new("M_plain_" + hexstr[1:])
            mat.use_nodes = True
            nt = mat.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            em = nt.nodes.new("ShaderNodeEmission")
            em.inputs["Color"].default_value = (*srgb_hex_to_linear(hexstr), 1.0)
            em.inputs["Strength"].default_value = 1.0
            nt.links.new(em.outputs[0], out.inputs["Surface"])
            self.plain_mats[hexstr] = mat
        return self.plain_mats[hexstr]

    def _quad(self, x, y_top, w, h, mat, name="quad"):
        me = bpy.data.meshes.new(name)
        y0 = self.H - y_top - h
        y1 = self.H - y_top
        z = self._next_z()
        me.from_pydata([(x, y0, z), (x + w, y0, z), (x + w, y1, z), (x, y1, z)], [], [(0, 1, 2, 3)])
        uvl = me.uv_layers.new(name="UVMap")
        for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
            uvl.data[i].uv = c
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        self.scene.collection.objects.link(ob)
        return ob

    # ------------------------------------------------------------- primitives
    def rect(self, x, y, w, h, fill, r=0.0, border=None, bw=0.0, name="rect"):
        if not r and not border:
            mat = self._plain(fill)
        else:
            self.mat_count += 1
            mat = _build_material(f"m{self.mat_count:03d}", w, h, w, h, r, fill_hex=fill,
                                  border_hex=border, bw=bw)
        return self._quad(x, y, w, h, mat, name)

    def circle(self, cx, cy, rad, fill, border=None, bw=0.0, name="dot"):
        return self.rect(cx - rad, cy - rad, 2 * rad, 2 * rad, fill, r=rad, border=border, bw=bw, name=name)

    def image(self, x, y, w, h, path, r=0.0, border=None, bw=0.0, name="img"):
        self.mat_count += 1
        mat = _build_material(f"m{self.mat_count:03d}", w, h, w, h, r,
                              border_hex=border, bw=bw, image=self._image(path))
        return self._quad(x, y, w, h, mat, name)

    def text(self, x, y_base, s, cap, color, font="sans", align="left", tracking=1.0,
             measure=False, name=None, valign=None):
        """Baseline-anchored text.  y_base is the baseline measured from the sheet top.

        valign='mid' interprets y_base as the optical vertical centre of capital/CJK glyphs.
        Returns the object; if measure=True returns (object, advance width in px).
        """
        if valign == "mid":
            y_base = y_base + cap * 0.5
        cu = bpy.data.curves.new(name or ("t_" + s[:12]), "FONT")
        cu.body = s
        cu.font = self.fonts[font]
        cu.size = float(cap) / CAP_RATIO[font]
        cu.space_character = tracking
        cu.space_line = 1.2
        cu.align_x = {"left": "LEFT", "center": "CENTER", "right": "RIGHT"}[align]
        cu.align_y = "BOTTOM_BASELINE"
        cu.resolution_u = 16
        cu.materials.append(self._plain(color))
        ob = bpy.data.objects.new(cu.name, cu)
        self.scene.collection.objects.link(ob)
        ob.location = (x, self.H - y_base, self._next_z())
        if measure:
            bpy.context.view_layer.update()
            return ob, ob.dimensions.x
        return ob

    # ----------------------------------------------------------------- output
    def render(self, out_path, samples=32):
        sc = self.scene
        sc.render.engine = "CYCLES"
        try:
            sc.cycles.device = "CPU"
        except Exception:
            pass
        sc.cycles.samples = samples
        sc.cycles.use_adaptive_sampling = False
        sc.cycles.use_denoising = False
        sc.cycles.max_bounces = 0
        sc.cycles.transparent_max_bounces = 32
        sc.cycles.filter_width = 1.5
        sc.render.resolution_x = self.W
        sc.render.resolution_y = self.H
        sc.render.resolution_percentage = 100
        sc.render.film_transparent = False
        sc.render.image_settings.file_format = "PNG"
        sc.render.image_settings.color_mode = "RGB"
        sc.render.image_settings.color_depth = "8"
        sc.render.image_settings.compression = 40
        sc.view_settings.view_transform = "Standard"
        try:
            sc.view_settings.look = "None"
        except Exception:
            pass
        sc.view_settings.exposure = 0.0
        sc.view_settings.gamma = 1.0
        sc.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f"[sheet] {self.name} {self.W}x{self.H} -> {out_path}")
