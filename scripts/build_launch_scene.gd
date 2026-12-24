extends SceneTree
## 启动页 v2「桌上的电视」· 3D 场景烘焙器
## ------------------------------------------------------------------
## 运行（headless 即可，纯 Node/资源构建，不渲染）：
##   & 'C:\Godot_v4.8-stable_win64_console.exe' --headless --path 'C:\Users\14853\Documents\Mute' -s res://scripts/build_launch_scene.gd
## 产出：res://场景/启动页/启动页.tscn（节点 owner 全部设为根，可在编辑器里直接打开修改）
##
## 结构：全 3D 程序化体素场景烘焙进场景树（SubViewportContainer → SubViewport 3D），
## 电视屏幕是一张 QuadMesh；嵌套 512×384 的「节目视口」跑 电视节目.gd，运行时由 启动页.gd
## 把它的 ViewportTexture 贴到屏幕材质上。UI（暗角 / 浮尘 / 设置按钮 / 提示条 / 弹窗 / 章节卡）为叠层 Control。
##
## r15 构图：全景拉远（16:9 时正交 size 5.4，可视宽 9.6 单位），俯角 12°，相机 (0, 2.749, 9.781)
##   投影：v = (Y-2.749)*0.978 + (9.781-Z)*0.208 → 屏幕 y = 360 - v*133.33；X 直接 640 + X*133.33
##   画面下缘露出木地板（y=-0.95）到桌面之间 100px 的地面带，落地大垃圾桶站在桌前地板上；左墙是一扇 2.6×2.21 的巨窗

const AS := "res://场景/启动页/assets/"
const SliderStyle := preload("res://场景/启动页/滑条样式.gd")
const OUT := "res://场景/启动页/启动页.tscn"
const FONT_BOLD := "C:/Windows/Fonts/msyhbd.ttc"
const FONT_REG := "C:/Windows/Fonts/msyh.ttc"

const MAT_TOP := 0.026
const FRONT_Z := 0.41          # 电视前面板正面
const SCREEN_X := -0.26
const SCREEN_Y := 1.36
const SCREEN_W := 1.98
const SCREEN_H := 1.485
const TV_Y := MAT_TOP

const C_INK := Color("#26232D")
const C_INK_SOFT := Color("#3A3344")
const C_PAPER := Color("#FAF1E2")
const C_PAPER_LINE := Color("#E6D6C2")
const C_CREAM := Color("#FFF6E8")
const C_ROSE := Color("#C2427E")
const C_ROSE_SOFT := Color("#F2A9C4")
const C_SUB := Color("#5E5260")
const C_SUB_SOFT := Color("#9A8C98")
const C_DIM := Color(0.10, 0.08, 0.13, 0.55)
const C_NIGHT := Color("#15121D")

var _root: Control
var _mats: Dictionary = {}
var _font_bold: Font
var _font_reg: Font


func _init() -> void:
	_run.call_deferred()


func _own(n: Node) -> void:
	n.owner = _root


func _add(parent: Node, n: Node, name: String) -> Node:
	n.name = name
	parent.add_child(n)
	n.owner = _root
	return n


# =====================================================================
# 材质
# =====================================================================
func _mat(hex: String, rough: float = 0.95, unshaded: bool = false) -> StandardMaterial3D:
	var key := ("U" if unshaded else "S") + hex
	if _mats.has(key):
		return _mats[key]
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(hex)
	m.roughness = rough
	m.metallic = 0.0
	m.metallic_specular = 0.0
	if unshaded:
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	else:
		m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	_mats[key] = m
	return m


func _texmat(path: String, unshaded: bool = false, filter_linear: bool = true) -> StandardMaterial3D:
	var key := ("UT|" if unshaded else "ST|") + path
	if _mats.has(key):
		return _mats[key]
	var m := StandardMaterial3D.new()
	m.albedo_texture = load(path)
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS if filter_linear else BaseMaterial3D.TEXTURE_FILTER_NEAREST
	m.roughness = 1.0
	m.metallic_specular = 0.0
	if unshaded:
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	else:
		m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	_mats[key] = m
	return m


func _box(parent: Node, name: String, size: Vector3, pos: Vector3, hex: String, rot_deg: Vector3 = Vector3.ZERO, unshaded: bool = false) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = name
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = _mat(hex, 0.95, unshaded)
	mi.position = pos
	mi.rotation_degrees = rot_deg
	parent.add_child(mi)
	mi.owner = _root
	return mi


func _quad(parent: Node, name: String, size: Vector2, pos: Vector3, rot_deg: Vector3, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = name
	var qm := QuadMesh.new()
	qm.size = size
	mi.mesh = qm
	mi.material_override = mat
	mi.position = pos
	mi.rotation_degrees = rot_deg
	parent.add_child(mi)
	mi.owner = _root
	return mi


func _pivot(parent: Node, name: String, pos: Vector3, rot_deg: Vector3 = Vector3.ZERO) -> Node3D:
	var n := Node3D.new()
	n.name = name
	n.position = pos
	n.rotation_degrees = rot_deg
	parent.add_child(n)
	n.owner = _root
	return n


# =====================================================================
# 主流程
# =====================================================================
func _run() -> void:
	_font_bold = SystemFont.new()
	_font_bold.font_names = PackedStringArray(["Microsoft YaHei UI", "Microsoft YaHei", "SimHei"])
	_font_bold.font_weight = 700
	_font_reg = SystemFont.new()
	_font_reg.font_names = PackedStringArray(["Microsoft YaHei UI", "Microsoft YaHei"])
	_font_reg.font_weight = 400

	_root = Control.new()
	_root.name = "启动页"
	_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_root.set_script(load("res://场景/启动页/启动页.gd"))

	_build_3d()
	_build_ui()

	var ps := PackedScene.new()
	var err := ps.pack(_root)
	if err != OK:
		push_error("pack failed: %s" % err)
		quit(1)
		return
	err = ResourceSaver.save(ps, OUT)
	print("[build_launch_scene] save ", OUT, " -> ", err, "  nodes=", _count(_root))
	_root.free()
	quit(0 if err == OK else 1)


func _count(n: Node) -> int:
	var c := 1
	for ch in n.get_children():
		c += _count(ch)
	return c


# =====================================================================
# 3D
# =====================================================================
func _build_3d() -> void:
	var cont := SubViewportContainer.new()
	cont.name = "三维容器"
	cont.stretch = true
	cont.stretch_shrink = 1
	cont.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cont.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_root.add_child(cont)
	cont.owner = _root

	var vp := SubViewport.new()
	vp.name = "三维视口"
	vp.size = Vector2i(1280, 720)
	vp.own_world_3d = true
	vp.transparent_bg = false
	vp.msaa_3d = Viewport.MSAA_4X
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.handle_input_locally = false
	cont.add_child(vp)
	vp.owner = _root

	# ---------------- 环境 ----------------
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("#EFDFC8")
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#FFF3E6")
	env.ambient_light_energy = 0.28
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.adjustment_enabled = true
	env.adjustment_contrast = 1.08
	env.adjustment_saturation = 1.10
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	var we := WorldEnvironment.new()
	we.name = "世界环境"
	we.environment = env
	vp.add_child(we)
	we.owner = _root

	# ---------------- 灯 ----------------
	_add_dir(vp, "主光", Vector3(-42, -28, 0), Color("#FFF4E4"), 0.60, true)
	_add_dir(vp, "辅光", Vector3(-8, 46, 0), Color("#FFDCE8"), 0.11, false)
	_add_dir(vp, "轮廓光", Vector3(-20, 160, 0), Color("#FFFFFF"), 0.08, false)

	var omni := OmniLight3D.new()
	omni.name = "电视光"
	omni.position = Vector3(SCREEN_X, TV_Y + SCREEN_Y, FRONT_Z + 0.72)
	omni.light_color = Color("#FFD0DD")
	omni.light_energy = 0.62
	omni.omni_range = 4.4
	omni.omni_attenuation = 1.1
	omni.shadow_enabled = false
	vp.add_child(omni)
	omni.owner = _root

	# ---------------- 相机 ----------------
	var cam := Camera3D.new()
	cam.name = "相机"
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = 5.4
	cam.position = Vector3(0, 2.749, 9.781)
	cam.rotation_degrees = Vector3(-12, 0, 0)
	cam.near = 0.05
	cam.far = 80.0
	cam.current = true
	vp.add_child(cam)
	cam.owner = _root

	# ---------------- 场景 ----------------
	var scene := Node3D.new()
	scene.name = "场景"
	vp.add_child(scene)
	scene.owner = _root

	_build_wall(scene)
	_build_desk(scene)
	_build_mat(scene)
	_build_tv(scene)
	_build_props(scene)
	_build_trash(scene)
	_build_window(scene, vp)

	# ---------------- 节目视口（2D 电视内容） ----------------
	var program_vp := SubViewport.new()
	program_vp.name = "节目视口"
	program_vp.size = Vector2i(512, 384)
	program_vp.transparent_bg = false
	program_vp.disable_3d = true
	program_vp.gui_disable_input = true
	program_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	program_vp.handle_input_locally = false
	vp.add_child(program_vp)
	program_vp.owner = _root

	var show := Control.new()
	show.name = "电视节目"
	show.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	show.mouse_filter = Control.MOUSE_FILTER_IGNORE
	show.set_script(load("res://场景/启动页/电视节目.gd"))
	program_vp.add_child(show)
	show.owner = _root


func _add_dir(vp: Node, name: String, rot: Vector3, col: Color, energy: float, shadow: bool) -> DirectionalLight3D:
	var l := DirectionalLight3D.new()
	l.name = name
	l.rotation_degrees = rot
	l.light_color = col
	l.light_energy = energy
	l.shadow_enabled = shadow
	if shadow:
		l.shadow_blur = 2.5
		l.light_angular_distance = 2.0
		l.directional_shadow_max_distance = 30.0
		l.shadow_opacity = 0.85
	vp.add_child(l)
	l.owner = _root
	return l


func _build_wall(scene: Node3D) -> void:
	var wm := _texmat(AS + "ui_wall_paper.png", false)
	var q := _quad(scene, "墙", Vector2(10.0, 5.625), Vector3(0, 1.35, -1.55), Vector3.ZERO, wm)
	q.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _build_desk(scene: Node3D) -> void:
	var desk := _pivot(scene, "书桌", Vector3.ZERO)
	_box(desk, "桌面", Vector3(9.8, 0.18, 3.1), Vector3(0, -0.09, -0.05), "#C99472")
	_box(desk, "桌沿亮条", Vector3(9.8, 0.05, 0.07), Vector3(0, -0.03, 1.50), "#DDA983")
	# r15：前挡板只做「桌裙」（底边 y=-0.64），下面露出五只桌脚 + 桌底地板 —— 落地垃圾桶才看得出是站在地上
	_box(desk, "前挡板", Vector3(9.8, 0.46, 0.20), Vector3(0, -0.41, 1.42), "#B27E62")
	_box(desk, "桌裙底条", Vector3(9.8, 0.06, 0.06), Vector3(0, -0.61, 1.54), "#9C6C54")
	for lx in [-4.5, -2.25, 0.0, 2.25, 4.5]:
		var lxi := int(round(float(lx) * 100.0))
		_box(desk, "桌脚_%d" % lxi, Vector3(0.34, 0.44, 0.34), Vector3(float(lx), -0.76, 1.34), "#9C6C54")
		_box(desk, "桌脚亮面_%d" % lxi, Vector3(0.22, 0.34, 0.03), Vector3(float(lx), -0.78, 1.515), "#B98A6E")
	# —— 地板（y = -0.95）：木纹拼缝 + 桌底影 + 垃圾桶脚下的浅粉小地毯 ——
	var fl := _pivot(scene, "地板", Vector3.ZERO)
	_box(fl, "地板面", Vector3(12.0, 0.10, 9.2), Vector3(0, -1.0, 3.1), "#8E6253")
	_box(fl, "桌底影", Vector3(9.8, 0.008, 0.72), Vector3(0, -0.946, 1.88), "#614038")
	for sz in [2.08, 2.78, 3.62, 4.72, 6.2]:
		_box(fl, "地板缝_%d" % int(float(sz) * 10.0), Vector3(12.0, 0.006, 0.035), Vector3(0, -0.9485, float(sz)), "#77503F")
	var joints := [
		[-3.3, 2.08, 2.78], [-1.1, 2.08, 2.78], [1.4, 2.08, 2.78], [3.6, 2.08, 2.78],
		[-2.4, 2.78, 3.62], [0.2, 2.78, 3.62], [2.7, 2.78, 3.62],
		[-3.9, 3.62, 4.72], [-0.8, 3.62, 4.72], [1.9, 3.62, 4.72],
		[-2.0, 4.72, 6.2], [1.2, 4.72, 6.2],
	]
	var ji := 0
	for j in joints:
		var z0: float = j[1]
		var z1: float = j[2]
		_box(fl, "地板竖缝_%d" % ji, Vector3(0.035, 0.006, (z1 - z0) - 0.035), Vector3(float(j[0]), -0.9485, (z0 + z1) * 0.5), "#77503F")
		ji += 1
	_box(fl, "小地毯_边", Vector3(3.46, 0.014, 1.50), Vector3(-2.88, -0.943, 3.18), "#C98F9C")
	_box(fl, "小地毯_面", Vector3(3.22, 0.016, 1.26), Vector3(-2.88, -0.941, 3.18), "#E7BEC2")
	_box(fl, "小地毯_心", Vector3(2.66, 0.018, 0.82), Vector3(-2.88, -0.939, 3.18), "#F0D2D2")
	# 三个可拉开的抽屉：面板组（只含面板 + 钮，用于命中框）+ 托盘（底板 / 三面侧壁 / 垫纸 / 抽屉里的小物）
	for i in 3:
		_build_drawer(desk, i)


## 抽屉内小物的摆放（局部坐标：x ∈ [-1.16, 1.16]，z ∈ [-0.95, -0.10]，底面 y = -0.148）
func _build_drawer(desk: Node3D, i: int) -> void:
	var dx: float = [-3.0, 0.0, 3.0][i]
	var drawer := _pivot(desk, "抽屉_%d" % (i + 1), Vector3(dx, -0.42, 1.545))
	# —— 面板组（命中区）——
	var face := _pivot(drawer, "面板组", Vector3.ZERO)
	_box(face, "面板", Vector3(2.60, 0.40, 0.06), Vector3.ZERO, "#C08D6E")
	_box(face, "面板亮线", Vector3(2.60, 0.035, 0.02), Vector3(0, 0.175, 0.035), "#D9A886")
	_box(face, "钮", Vector3(0.34, 0.09, 0.07), Vector3(0, 0, 0.06), "#EFD08C")
	# —— 托盘 ——
	_box(drawer, "托盘底", Vector3(2.46, 0.05, 0.94), Vector3(0, -0.185, -0.50), "#A9785A")
	_box(drawer, "托盘左壁", Vector3(0.06, 0.34, 0.94), Vector3(-1.20, -0.03, -0.50), "#D2A27F")
	_box(drawer, "托盘右壁", Vector3(0.06, 0.34, 0.94), Vector3(1.20, -0.03, -0.50), "#D2A27F")
	_box(drawer, "托盘后壁", Vector3(2.46, 0.34, 0.06), Vector3(0, -0.03, -0.97), "#C79775")
	_box(drawer, "垫纸", Vector3(2.32, 0.012, 0.84), Vector3(0, -0.154, -0.50), "#F7E8D6")
	var cy := -0.148
	match i:
		0:
			# 左抽屉：文具杂物（便签、胶带卷、彩铅、小本子、回形针、糖果）
			_box(drawer, "便签本", Vector3(0.42, 0.10, 0.36), Vector3(-0.60, cy + 0.052, -0.34), "#FFE08A", Vector3(0, 8, 0))
			_box(drawer, "便签封条", Vector3(0.42, 0.035, 0.07), Vector3(-0.60, cy + 0.108, -0.27), "#E97FA8", Vector3(0, 8, 0))
			_box(drawer, "胶带蓝", Vector3(0.22, 0.09, 0.22), Vector3(-0.04, cy + 0.045, -0.30), "#8FD3F4")
			_box(drawer, "胶带蓝芯", Vector3(0.10, 0.02, 0.10), Vector3(-0.04, cy + 0.095, -0.30), "#5B6B8C")
			_box(drawer, "胶带粉", Vector3(0.20, 0.08, 0.20), Vector3(0.24, cy + 0.04, -0.46), "#F2A9C4")
			_box(drawer, "胶带粉芯", Vector3(0.09, 0.02, 0.09), Vector3(0.24, cy + 0.085, -0.46), "#9A5A78")
			_box(drawer, "彩铅黄", Vector3(0.66, 0.05, 0.05), Vector3(-0.30, cy + 0.03, -0.66), "#F5CF6E", Vector3(0, 10, 0))
			_box(drawer, "彩铅绿", Vector3(0.62, 0.05, 0.05), Vector3(0.06, cy + 0.03, -0.76), "#8FC9A8", Vector3(0, -8, 0))
			_box(drawer, "彩铅粉", Vector3(0.58, 0.05, 0.05), Vector3(-0.58, cy + 0.03, -0.80), "#E97FA8", Vector3(0, 5, 0))
			_box(drawer, "小本子", Vector3(0.46, 0.06, 0.34), Vector3(0.70, cy + 0.032, -0.52), "#C2427E", Vector3(0, -7, 0))
			_box(drawer, "小本子页", Vector3(0.42, 0.03, 0.32), Vector3(0.72, cy + 0.045, -0.50), "#FFF6E8", Vector3(0, -7, 0))
			_box(drawer, "小夹子", Vector3(0.10, 0.12, 0.08), Vector3(0.68, cy + 0.06, -0.22), "#26232D")
			_box(drawer, "夹子柄", Vector3(0.14, 0.03, 0.03), Vector3(0.68, cy + 0.135, -0.22), "#C7B5C0")
			_box(drawer, "糖果", Vector3(0.16, 0.11, 0.16), Vector3(0.92, cy + 0.056, -0.32), "#E0476F", Vector3(0, 20, 0))
			_box(drawer, "糖纸左", Vector3(0.07, 0.05, 0.10), Vector3(0.82, cy + 0.056, -0.30), "#F7A8C4", Vector3(0, 20, 0))
			_box(drawer, "糖纸右", Vector3(0.07, 0.05, 0.10), Vector3(1.02, cy + 0.056, -0.34), "#F7A8C4", Vector3(0, 20, 0))
		1:
			# 中抽屉：信件与明信片（丝带捆着的信、带爱心封口的信、两张明信片、小册子）
			_box(drawer, "信堆_底", Vector3(0.72, 0.12, 0.50), Vector3(-0.42, cy + 0.06, -0.48), "#FBE9D8", Vector3(0, -4, 0))
			_box(drawer, "信堆_上", Vector3(0.70, 0.13, 0.48), Vector3(-0.42, cy + 0.10, -0.53), "#FFF6E8", Vector3(0, 7, 0))
			_box(drawer, "丝带_纵", Vector3(0.10, 0.20, 0.52), Vector3(-0.40, cy + 0.085, -0.52), "#E97FA8", Vector3(0, 7, 0))
			_box(drawer, "丝带_横", Vector3(0.74, 0.20, 0.08), Vector3(-0.42, cy + 0.085, -0.51), "#E97FA8", Vector3(0, 7, 0))
			_box(drawer, "蝴蝶结_左", Vector3(0.14, 0.08, 0.10), Vector3(-0.52, cy + 0.18, -0.51), "#F2A9C4", Vector3(0, 7, 20))
			_box(drawer, "蝴蝶结_右", Vector3(0.14, 0.08, 0.10), Vector3(-0.30, cy + 0.18, -0.49), "#F2A9C4", Vector3(0, 7, -20))
			_box(drawer, "爱心信", Vector3(0.52, 0.05, 0.36), Vector3(0.46, cy + 0.028, -0.34), "#FBE9D8", Vector3(0, -11, 0))
			_box(drawer, "爱心封口", Vector3(0.11, 0.025, 0.11), Vector3(0.40, cy + 0.064, -0.39), "#E0476F", Vector3(0, -11, 45))
			_box(drawer, "明信片_蓝", Vector3(0.58, 0.03, 0.40), Vector3(0.60, cy + 0.018, -0.72), "#BFE6FA", Vector3(0, 13, 0))
			_box(drawer, "邮票_蓝", Vector3(0.10, 0.014, 0.10), Vector3(0.82, cy + 0.036, -0.79), "#FFE08A", Vector3(0, 13, 0))
			_box(drawer, "明信片_粉", Vector3(0.54, 0.03, 0.36), Vector3(0.50, cy + 0.05, -0.68), "#F7D6E2", Vector3(0, -7, 0))
			_box(drawer, "小册子", Vector3(0.36, 0.07, 0.46), Vector3(-1.00, cy + 0.04, -0.66), "#8FC9A8", Vector3(0, 4, 0))
			_box(drawer, "小册子脊", Vector3(0.05, 0.08, 0.46), Vector3(-1.17, cy + 0.04, -0.66), "#5E9E86", Vector3(0, 4, 0))
			_box(drawer, "纸星星", Vector3(0.13, 0.13, 0.06), Vector3(0.05, cy + 0.06, -0.22), "#FFE08A", Vector3(0, 0, 45))
			_box(drawer, "纸星星_粉", Vector3(0.10, 0.10, 0.05), Vector3(0.84, cy + 0.05, -0.24), "#F2A9C4", Vector3(0, 0, 45))
		_:
			# 右抽屉：小收藏（弹珠罐、拍立得、掌机、糖盒、星星挂饰）
			_box(drawer, "弹珠罐", Vector3(0.32, 0.30, 0.32), Vector3(0.60, cy + 0.15, -0.44), "#CFE4F2")
			_box(drawer, "弹珠罐口", Vector3(0.36, 0.06, 0.36), Vector3(0.60, cy + 0.33, -0.44), "#A9785A")
			_box(drawer, "弹珠_玫", Vector3(0.10, 0.10, 0.05), Vector3(0.54, cy + 0.08, -0.265), "#E0476F")
			_box(drawer, "弹珠_黄", Vector3(0.10, 0.10, 0.05), Vector3(0.66, cy + 0.08, -0.265), "#FFE08A")
			_box(drawer, "弹珠_蓝", Vector3(0.10, 0.10, 0.05), Vector3(0.60, cy + 0.18, -0.265), "#8FD3F4")
			_box(drawer, "拍立得_底", Vector3(0.48, 0.04, 0.40), Vector3(-0.52, cy + 0.022, -0.38), "#FFF6E8", Vector3(0, 11, 0))
			_box(drawer, "拍立得_底图", Vector3(0.36, 0.02, 0.24), Vector3(-0.52, cy + 0.046, -0.40), "#F2A9C4", Vector3(0, 11, 0))
			_box(drawer, "拍立得_面", Vector3(0.48, 0.04, 0.40), Vector3(-0.42, cy + 0.05, -0.56), "#FFF6E8", Vector3(0, -9, 0))
			_box(drawer, "拍立得_面图", Vector3(0.36, 0.02, 0.24), Vector3(-0.43, cy + 0.074, -0.59), "#8FD3F4", Vector3(0, -9, 0))
			_box(drawer, "掌机", Vector3(0.46, 0.08, 0.28), Vector3(-0.58, cy + 0.042, -0.80), "#F2E2CB", Vector3(0, -6, 0))
			_box(drawer, "掌机屏", Vector3(0.22, 0.02, 0.16), Vector3(-0.64, cy + 0.086, -0.81), "#3A3344", Vector3(0, -6, 0))
			_box(drawer, "掌机键粉", Vector3(0.06, 0.02, 0.06), Vector3(-0.40, cy + 0.086, -0.78), "#E0476F", Vector3(0, -6, 0))
			_box(drawer, "掌机键黄", Vector3(0.06, 0.02, 0.06), Vector3(-0.33, cy + 0.086, -0.77), "#FFE08A", Vector3(0, -6, 0))
			_box(drawer, "糖盒", Vector3(0.30, 0.16, 0.24), Vector3(0.02, cy + 0.08, -0.78), "#FFE08A", Vector3(0, 5, 0))
			_box(drawer, "糖盒盖", Vector3(0.32, 0.05, 0.26), Vector3(0.02, cy + 0.18, -0.78), "#E0476F", Vector3(0, 5, 0))
			_box(drawer, "星星挂饰", Vector3(0.14, 0.14, 0.06), Vector3(-0.02, cy + 0.07, -0.24), "#FFE08A", Vector3(0, 0, 45))
			_box(drawer, "星星挂饰_粉", Vector3(0.11, 0.11, 0.05), Vector3(-0.97, cy + 0.06, -0.24), "#F2A9C4", Vector3(0, 0, 45))


# =====================================================================
# 桌面垃圾桶 + 倒出来 / 捡起来的垃圾物品
# =====================================================================
func _build_trash(scene: Node3D) -> void:
	# r15：垃圾桶落地上 —— 一只站在书桌前小地毯上的天蓝色大垃圾桶（地板 y = -0.95）
	var bin := _pivot(scene, "垃圾桶", Vector3(-4.00, -0.95, 2.95))
	_box(bin, "桶底", Vector3(1.00, 0.09, 0.98), Vector3(0, 0.045, 0), "#7E96B4")
	_box(bin, "桶身下", Vector3(0.92, 0.42, 0.90), Vector3(0, 0.30, 0), "#A8C4DE")
	_box(bin, "桶身", Vector3(1.06, 0.56, 1.04), Vector3(0, 0.79, 0), "#9BB9D6")
	_box(bin, "桶身亮条", Vector3(0.10, 0.56, 0.03), Vector3(-0.32, 0.79, 0.525), "#BAD2E8")
	_box(bin, "桶身暗条", Vector3(0.10, 0.56, 0.03), Vector3(0.32, 0.79, 0.525), "#83A4C6")
	_box(bin, "桶沿", Vector3(1.20, 0.13, 1.18), Vector3(0, 1.135, 0), "#FFF3E0")
	_box(bin, "桶口", Vector3(1.02, 0.03, 1.00), Vector3(0, 1.205, 0), "#3F4758", Vector3.ZERO, true)
	# 桶口探头的两个纸团（一直留在桶里）
	_box(bin, "桶里纸团_白", Vector3(0.24, 0.20, 0.24), Vector3(0.16, 1.185, 0.10), "#FFF8EC", Vector3(10, 20, 6))
	_box(bin, "桶里纸团_粉", Vector3(0.18, 0.15, 0.18), Vector3(-0.22, 1.175, -0.06), "#F7A8C4", Vector3(-8, 30, -12))
	# 正面的心形贴牌
	_box(bin, "心形牌", Vector3(0.46, 0.36, 0.03), Vector3(0, 0.74, 0.525), "#FFF3E0")
	_box(bin, "心_左", Vector3(0.125, 0.125, 0.03), Vector3(-0.065, 0.79, 0.545), "#E97FA8")
	_box(bin, "心_右", Vector3(0.125, 0.125, 0.03), Vector3(0.065, 0.79, 0.545), "#E97FA8")
	_box(bin, "心_下", Vector3(0.16, 0.16, 0.03), Vector3(0, 0.715, 0.545), "#E97FA8", Vector3(0, 0, 45))
	# 脚踏板
	_box(bin, "脚踏板", Vector3(0.34, 0.08, 0.20), Vector3(0, 0.05, 0.60), "#6F88A8")
	_box(bin, "踏板面", Vector3(0.26, 0.03, 0.10), Vector3(0, 0.10, 0.60), "#A8C4DE")

	# 垃圾物品（初始藏在桶里，运行时倒到小地毯上；r15 放大 1.40 倍让地上的小东西看得清）
	var trash := _pivot(scene, "垃圾物品", Vector3.ZERO)
	var TS := Vector3(1.40, 1.40, 1.40)

	# 落点：垃圾桶右前方的小地毯上摊成一道斜弧（屏幕横向错开，命中框互不遮挡）
	var p1 := _pivot(trash, "纸团_1", Vector3(-2.95, -0.95, 3.16), Vector3(0, 12, 0))
	p1.scale = TS
	_box(p1, "团芯", Vector3(0.13, 0.12, 0.13), Vector3(0, 0.062, 0), "#FFF8EC", Vector3(12, 20, 8))
	_box(p1, "团_左", Vector3(0.09, 0.10, 0.09), Vector3(-0.055, 0.07, 0.02), "#F2E6D6", Vector3(0, 30, 25))
	_box(p1, "团_右", Vector3(0.08, 0.09, 0.08), Vector3(0.06, 0.075, -0.02), "#FBF2E2", Vector3(20, 0, -22))
	_box(p1, "团_顶", Vector3(0.07, 0.07, 0.09), Vector3(0.005, 0.125, 0.02), "#FFF8EC", Vector3(24, 10, -14))
	_box(p1, "团_前", Vector3(0.06, 0.06, 0.06), Vector3(0.045, 0.04, 0.06), "#E9DAC4", Vector3(0, 15, 0))
	_box(p1, "团_后", Vector3(0.055, 0.055, 0.055), Vector3(-0.045, 0.038, -0.055), "#E9DAC4", Vector3(0, 0, 15))

	var p2 := _pivot(trash, "纸团_2", Vector3(-2.62, -0.95, 3.34), Vector3(0, -24, 0))
	p2.scale = TS
	_box(p2, "团芯", Vector3(0.12, 0.11, 0.12), Vector3(0, 0.058, 0), "#F7A8C4", Vector3(-10, 15, 6))
	_box(p2, "团_左", Vector3(0.085, 0.09, 0.085), Vector3(-0.05, 0.062, 0.015), "#F2A9C4", Vector3(0, 25, -20))
	_box(p2, "团_右", Vector3(0.075, 0.085, 0.08), Vector3(0.055, 0.07, -0.02), "#FBD0DF", Vector3(18, 0, 22))
	_box(p2, "团_顶", Vector3(0.065, 0.065, 0.085), Vector3(0.0, 0.115, 0.015), "#F9BFD3", Vector3(20, 8, 12))
	_box(p2, "团_前", Vector3(0.055, 0.055, 0.055), Vector3(0.04, 0.036, 0.055), "#E97FA8", Vector3(0, 12, 0))

	var p3 := _pivot(trash, "纸团_3", Vector3(-2.29, -0.95, 3.18), Vector3(0, 38, 0))
	p3.scale = TS
	_box(p3, "团芯", Vector3(0.125, 0.115, 0.125), Vector3(0, 0.06, 0), "#BFE6FA", Vector3(8, -18, -10))
	_box(p3, "团_左", Vector3(0.085, 0.095, 0.085), Vector3(-0.052, 0.066, 0.018), "#D6EFFB", Vector3(0, -26, 20))
	_box(p3, "团_右", Vector3(0.08, 0.085, 0.08), Vector3(0.055, 0.068, -0.018), "#8FD3F4", Vector3(-16, 0, -22))
	_box(p3, "团_顶", Vector3(0.065, 0.07, 0.085), Vector3(0.0, 0.12, 0.012), "#E6F4FB", Vector3(-20, 12, 14))
	_box(p3, "团_前", Vector3(0.055, 0.055, 0.055), Vector3(0.038, 0.036, 0.058), "#8FD3F4", Vector3(0, -10, 0))

	var cap := _pivot(trash, "瓶盖", Vector3(-1.96, -0.95, 3.32), Vector3(0, 18, 0))
	cap.scale = TS
	_box(cap, "盖身", Vector3(0.16, 0.055, 0.16), Vector3(0, 0.028, 0), "#F5CF6E")
	_box(cap, "盖顶", Vector3(0.115, 0.02, 0.115), Vector3(0, 0.062, 0), "#FFE08A")
	_box(cap, "盖纹_1", Vector3(0.17, 0.012, 0.03), Vector3(0, 0.02, 0.05), "#E0B84E")
	_box(cap, "盖纹_2", Vector3(0.17, 0.012, 0.03), Vector3(0, 0.02, -0.05), "#E0B84E")
	_box(cap, "盖标", Vector3(0.03, 0.02, 0.05), Vector3(0, 0.072, 0), "#C99A2E")

	var er := _pivot(trash, "半块橡皮", Vector3(-1.63, -0.95, 3.16), Vector3(0, 24, 0))
	er.scale = TS
	_box(er, "橡皮身", Vector3(0.17, 0.065, 0.10), Vector3(0, 0.033, 0), "#F7D6E2")
	_box(er, "橡皮套", Vector3(0.075, 0.072, 0.106), Vector3(-0.028, 0.034, 0), "#8FD3F4")
	_box(er, "橡皮标", Vector3(0.035, 0.02, 0.05), Vector3(-0.028, 0.074, 0), "#FFF6E8")
	for nm in ["纸团_1", "纸团_2", "纸团_3", "瓶盖", "半块橡皮"]:
		var n := trash.get_node(nm) as Node3D
		n.visible = false


func _build_window(scene: Node3D, vp: Node) -> void:
	# r15：左墙上的「巨窗」—— 玻璃 2.60×2.21（与 320×272 同比例），奶油窗框 + 三列两行窗棂 + 宽窗台 + 两片粉窗帘 + 窗台植物；
	# 中间玻璃贴「天气视口」的实时画面（480×408 高清 2D，昼夜随现实时间）
	var win := _pivot(scene, "窗户", Vector3(-2.92, 1.84, -1.50))
	var gmat := StandardMaterial3D.new()
	gmat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	gmat.albedo_color = Color.WHITE
	gmat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR
	var glass := _quad(win, "玻璃", Vector2(2.60, 2.21), Vector3(0, 0, -0.035), Vector3.ZERO, gmat)
	glass.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_box(win, "框_上", Vector3(2.90, 0.13, 0.20), Vector3(0, 1.17, 0.02), "#EED9C0")
	_box(win, "框_下", Vector3(2.90, 0.13, 0.20), Vector3(0, -1.17, 0.02), "#E3C9AC")
	_box(win, "框_左", Vector3(0.13, 2.21, 0.20), Vector3(-1.385, 0, 0.02), "#EED9C0")
	_box(win, "框_右", Vector3(0.13, 2.21, 0.20), Vector3(1.385, 0, 0.02), "#EED9C0")
	# 窗棂：三列两行
	_box(win, "棂_竖_1", Vector3(0.07, 2.21, 0.12), Vector3(-0.433, 0, 0.03), "#F6E7D2")
	_box(win, "棂_竖_2", Vector3(0.07, 2.21, 0.12), Vector3(0.433, 0, 0.03), "#F6E7D2")
	_box(win, "棂_横", Vector3(2.60, 0.07, 0.12), Vector3(0, 0.02, 0.03), "#F6E7D2")
	# 宽窗台（台面 y≈0.605，与框底齐平）
	_box(win, "窗台", Vector3(3.16, 0.11, 0.40), Vector3(0, -1.29, 0.12), "#E3C4A4")
	_box(win, "窗台亮条", Vector3(3.16, 0.025, 0.05), Vector3(0, -1.2475, 0.31), "#F0D6BA")
	# 两片落地感的大粉窗帘 + 褶皱 + 束带 + 帘头
	for sgn in [-1.0, 1.0]:
		var s: float = sgn
		var nm := "帘_左" if s < 0 else "帘_右"
		_box(win, nm, Vector3(0.46, 2.42, 0.07), Vector3(s * 1.36, -0.055, 0.10), "#F2A9C4")
		_box(win, nm + "_亮", Vector3(0.12, 2.40, 0.085), Vector3(s * 1.40, -0.055, 0.105), "#F7BED3")
		_box(win, nm + "_折1", Vector3(0.07, 2.40, 0.085), Vector3(s * 1.30, -0.055, 0.105), "#E895B4")
		_box(win, nm + "_折2", Vector3(0.07, 2.40, 0.085), Vector3(s * 1.50, -0.055, 0.105), "#E895B4")
		_box(win, nm + "_束带", Vector3(0.50, 0.13, 0.09), Vector3(s * 1.36, -0.78, 0.11), "#E47FA8")
		_box(win, nm + "_顶", Vector3(0.50, 0.11, 0.10), Vector3(s * 1.36, 1.155, 0.10), "#E47FA8")
	# 窗台植物：右端一盆花、左端一小盆仙人掌
	_box(win, "窗台花盆", Vector3(0.24, 0.20, 0.18), Vector3(1.08, -1.135, 0.16), "#D98E7A")
	_box(win, "窗台叶", Vector3(0.15, 0.20, 0.09), Vector3(1.08, -0.935, 0.16), "#8FC9A8")
	_box(win, "窗台叶_侧", Vector3(0.09, 0.11, 0.08), Vector3(0.965, -0.985, 0.16), "#7DB998", Vector3(0, 0, 28))
	_box(win, "窗台花", Vector3(0.10, 0.10, 0.10), Vector3(1.08, -0.80, 0.16), "#F29BBE")
	_box(win, "窗台仙人掌盆", Vector3(0.20, 0.15, 0.16), Vector3(-1.05, -1.16, 0.16), "#C9A27E")
	_box(win, "窗台仙人掌", Vector3(0.12, 0.24, 0.12), Vector3(-1.05, -0.965, 0.16), "#7FB894")
	_box(win, "窗台仙人掌_臂", Vector3(0.07, 0.11, 0.08), Vector3(-0.965, -0.985, 0.16), "#6FA986", Vector3(0, 0, -24))
	_box(win, "窗台仙人掌_花", Vector3(0.06, 0.06, 0.06), Vector3(-1.05, -0.81, 0.16), "#F29BBE")

	# 窗外光：随天气变色 / 变亮；r15 还会跟着现实时间（白天暖亮 / 黄昏橙 / 夜晚冷暗）变化
	var wl := OmniLight3D.new()
	wl.name = "窗外光"
	wl.position = Vector3(-2.92, 1.85, -0.70)
	wl.light_color = Color("#FFE7BE")
	wl.light_energy = 0.34
	wl.omni_range = 5.2
	wl.omni_attenuation = 0.9
	wl.shadow_enabled = false
	vp.add_child(wl)
	wl.owner = _root

	# 天气视口（480×408 像素 2D，按 320×272 设计稿 ×1.5 高清绘制）
	var wvp := SubViewport.new()
	wvp.name = "天气视口"
	wvp.size = Vector2i(480, 408)
	wvp.transparent_bg = false
	wvp.disable_3d = true
	wvp.gui_disable_input = true
	wvp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	wvp.handle_input_locally = false
	vp.add_child(wvp)
	wvp.owner = _root
	var show := Control.new()
	show.name = "窗外天气"
	show.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	show.mouse_filter = Control.MOUSE_FILTER_IGNORE
	show.set_script(load("res://场景/启动页/窗外天气.gd"))
	wvp.add_child(show)
	show.owner = _root


func _build_mat(scene: Node3D) -> void:
	var mat := _pivot(scene, "桌垫", Vector3.ZERO)
	_box(mat, "桌垫边", Vector3(6.12, 0.012, 2.36), Vector3(0, 0.006, 0.02), "#F2A9C4")
	_box(mat, "桌垫面", Vector3(5.96, 0.02, 2.20), Vector3(0, 0.016, 0.02), "#F6D2DF")


func _build_tv(scene: Node3D) -> void:
	var tv := _pivot(scene, "电视", Vector3(0, TV_Y, 0))
	# 脚
	_box(tv, "左脚", Vector3(0.26, 0.14, 0.60), Vector3(-1.06, 0.07, -0.10), "#3A3344")
	_box(tv, "右脚", Vector3(0.26, 0.14, 0.60), Vector3(1.06, 0.07, -0.10), "#3A3344")
	# 主体
	_box(tv, "机身", Vector3(3.24, 2.36, 0.98), Vector3(0, 1.32, -0.18), "#F2E2CB")
	_box(tv, "顶盖", Vector3(3.34, 0.12, 1.06), Vector3(0, 2.56, -0.18), "#FAF0DF")
	_box(tv, "底饰条", Vector3(3.28, 0.10, 1.00), Vector3(0, 0.19, -0.18), "#DAC4A6")
	# 后鼓包 + 散热槽
	_box(tv, "后鼓包", Vector3(2.10, 1.66, 0.56), Vector3(0, 1.40, -0.94), "#D8C2A4")
	_box(tv, "后盖", Vector3(1.30, 1.10, 0.10), Vector3(0, 1.40, -1.25), "#CBB392")
	for i in 4:
		_box(tv, "散热槽_%d" % (i + 1), Vector3(0.80, 0.055, 0.04), Vector3(0, 1.06 + 0.17 * i, -1.305), "#8E7A66")
	# 前面板
	_box(tv, "前面板", Vector3(3.24, 2.36, 0.10), Vector3(0, 1.32, 0.36), "#FAF0DF")
	# 屏幕凹框
	_box(tv, "屏幕框", Vector3(2.12, 1.625, 0.05), Vector3(SCREEN_X, SCREEN_Y, FRONT_Z + 0.005), "#3B3547")
	# 屏幕（运行时贴 节目视口 纹理）
	var smat := StandardMaterial3D.new()
	smat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	smat.albedo_color = Color.WHITE
	smat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR
	var screen := _quad(tv, "屏幕", Vector2(SCREEN_W, SCREEN_H), Vector3(SCREEN_X, SCREEN_Y, FRONT_Z + 0.035), Vector3.ZERO, smat)
	screen.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# 铭牌「MUTE」（纯像素字，无中文）
	var bmat := _texmat(AS + "ui_tv_badge.png", true)
	_quad(tv, "铭牌", Vector2(0.62, 0.20), Vector3(-1.01, 0.385, FRONT_Z + 0.015), Vector3.ZERO, bmat)

	# ---- 右侧控制栏 ----
	for i in 5:
		_box(tv, "喇叭槽_%d" % (i + 1), Vector3(0.56, 0.055, 0.045), Vector3(1.21, 2.03 - 0.12 * i, FRONT_Z + 0.018), "#5C4F63")
	_box(tv, "旋钮面板", Vector3(0.66, 1.04, 0.05), Vector3(1.21, 0.98, FRONT_Z + 0.018), "#F6D3E0")
	_add_knob(tv, "旋钮_左", Vector3(1.05, 1.26, FRONT_Z + 0.04), 28.0)
	_add_knob(tv, "旋钮_右", Vector3(1.37, 1.26, FRONT_Z + 0.04), -18.0)
	var led := _box(tv, "电源灯", Vector3(0.12, 0.09, 0.04), Vector3(1.21, 0.72, FRONT_Z + 0.045), "#FF7FB0", Vector3.ZERO, true)
	led.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_box(tv, "铭条", Vector3(0.34, 0.045, 0.03), Vector3(1.21, 0.62, FRONT_Z + 0.045), "#5C4F63")

	# ---- 兔耳天线 ----
	_box(tv, "天线座", Vector3(0.36, 0.10, 0.26), Vector3(0.05, 2.67, -0.20), "#3A3344")
	for sgn in [-1.0, 1.0]:
		var nm := "天线_左" if sgn < 0 else "天线_右"
		var pv := _pivot(tv, nm, Vector3(0.05, 2.70, -0.20), Vector3(0, 0, sgn * 28.0))
		var rod := _box(pv, "杆", Vector3(0.06, 0.64, 0.06), Vector3(0, 0.34, 0), "#3A3344")
		rod.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		var tip := _box(pv, "杆头", Vector3(0.11, 0.11, 0.11), Vector3(0, 0.69, 0), "#E0609A")
		tip.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _add_knob(parent: Node, name: String, pos: Vector3, ang: float) -> void:
	var k := _pivot(parent, name, pos)
	_box(k, "底座", Vector3(0.26, 0.26, 0.05), Vector3(0, 0, 0.025), "#E5CFB2")
	_box(k, "旋帽", Vector3(0.21, 0.21, 0.07), Vector3(0, 0, 0.06), "#FFF6E8")
	_box(k, "指示条", Vector3(0.05, 0.13, 0.035), Vector3(0, 0.035, 0.10), "#C2427E", Vector3(0, 0, ang))


func _build_props(scene: Node3D) -> void:
	# ---------------- 稿纸堆 ----------------
	var pp := _pivot(scene, "稿纸堆", Vector3(-2.42, MAT_TOP, 0.30))
	_box(pp, "纸_1", Vector3(0.92, 0.05, 0.66), Vector3(0, 0.025, 0), "#E9DAC4", Vector3(0, 7, 0))
	_box(pp, "纸_2", Vector3(0.90, 0.05, 0.64), Vector3(0.02, 0.075, -0.01), "#FBF2E2", Vector3(0, -5, 0))
	_box(pp, "纸_3", Vector3(0.86, 0.04, 0.60), Vector3(-0.01, 0.12, 0.01), "#E9A6C4", Vector3(0, 4, 0))
	_box(pp, "纸_4", Vector3(0.84, 0.035, 0.58), Vector3(0.0, 0.157, 0.0), "#FFF8EC", Vector3(0, -8, 0))
	var top_pivot := _pivot(pp, "顶页", Vector3(0.0, 0.177, 0.0), Vector3(0, -8, 0))
	_quad(top_pivot, "格线", Vector2(0.74, 0.50), Vector3.ZERO, Vector3(-90, 0, 0), _texmat(AS + "ui_paper_lines.png", false))

	# ---------------- 笔筒 + 三支铅笔 ----------------
	var cup := _pivot(scene, "笔筒", Vector3(-3.12, MAT_TOP, 0.14))
	_box(cup, "筒身", Vector3(0.36, 0.36, 0.36), Vector3(0, 0.18, 0), "#A9C3DD")
	_box(cup, "筒沿", Vector3(0.40, 0.06, 0.40), Vector3(0, 0.39, 0), "#86A8CB")
	_box(cup, "筒内", Vector3(0.30, 0.02, 0.30), Vector3(0, 0.421, 0), "#4E5A72")
	var pens := [
		{"nm": "铅笔_玫", "pos": Vector3(-0.08, 0.42, 0.02), "rot": Vector3(6, 0, 12), "col": "#E97FA8"},
		{"nm": "铅笔_黄", "pos": Vector3(0.07, 0.42, -0.04), "rot": Vector3(-5, 0, -10), "col": "#F5CF6E"},
		{"nm": "铅笔_绿", "pos": Vector3(0.0, 0.42, 0.07), "rot": Vector3(-9, 0, 3), "col": "#8FC9A8"},
	]
	for pd in pens:
		var pv := _pivot(cup, pd.nm, pd.pos, pd.rot)
		_box(pv, "杆", Vector3(0.06, 0.56, 0.06), Vector3(0, 0.26, 0), pd.col)
		_box(pv, "尖", Vector3(0.055, 0.08, 0.055), Vector3(0, 0.58, 0), "#F2D5B8")

	# ---------------- 马克杯 ----------------
	var mug := _pivot(scene, "马克杯", Vector3(-1.72, MAT_TOP, 0.56))
	_box(mug, "杯底", Vector3(0.42, 0.05, 0.42), Vector3(0, 0.025, 0), "#C9658E")
	_box(mug, "杯身", Vector3(0.36, 0.34, 0.36), Vector3(0, 0.20, 0), "#E97FA8")
	_box(mug, "杯口", Vector3(0.42, 0.06, 0.42), Vector3(0, 0.385, 0), "#F4C2D6")
	_box(mug, "茶面", Vector3(0.32, 0.02, 0.32), Vector3(0, 0.418, 0), "#B07A5A")
	_box(mug, "杯柄_上", Vector3(0.10, 0.07, 0.10), Vector3(0.25, 0.33, 0), "#E97FA8")
	_box(mug, "杯柄_外", Vector3(0.07, 0.20, 0.10), Vector3(0.31, 0.23, 0), "#E97FA8")
	_box(mug, "杯柄_下", Vector3(0.10, 0.07, 0.10), Vector3(0.25, 0.13, 0), "#E97FA8")

	# ---------------- 书堆 ----------------
	var bk := _pivot(scene, "书堆", Vector3(2.08, MAT_TOP, 0.24))
	_box(bk, "书_蓝_封", Vector3(1.08, 0.11, 0.80), Vector3(0, 0.055, 0), "#82AAD6", Vector3(0, -6, 0))
	_box(bk, "书_蓝_页", Vector3(0.98, 0.06, 0.78), Vector3(0.01, 0.055, 0.035), "#FBF2E2", Vector3(0, -6, 0))
	_box(bk, "书_粉_封", Vector3(0.96, 0.10, 0.72), Vector3(-0.02, 0.165, 0.01), "#C2427E", Vector3(0, 5, 0))
	_box(bk, "书_粉_页", Vector3(0.88, 0.055, 0.70), Vector3(-0.01, 0.165, 0.045), "#FBF2E2", Vector3(0, 5, 0))
	_box(bk, "书_米_封", Vector3(0.84, 0.09, 0.64), Vector3(0.02, 0.265, -0.01), "#F2E3CD", Vector3(0, -9, 0))
	_box(bk, "书_米_页", Vector3(0.78, 0.05, 0.62), Vector3(0.03, 0.265, 0.028), "#FBF2E2", Vector3(0, -9, 0))

	# ---------------- 草莓牛奶 ----------------
	var mk := _pivot(scene, "草莓牛奶", Vector3(2.78, MAT_TOP, 0.52))
	_box(mk, "盒身", Vector3(0.34, 0.48, 0.34), Vector3(0, 0.24, 0), "#FFF6EC")
	_box(mk, "标签", Vector3(0.29, 0.30, 0.02), Vector3(0, 0.23, 0.172), "#F7A8C4")
	_box(mk, "草莓", Vector3(0.11, 0.12, 0.02), Vector3(0, 0.26, 0.182), "#E0476F")
	_box(mk, "蒂", Vector3(0.07, 0.03, 0.02), Vector3(0, 0.325, 0.182), "#7BBE8E")
	_box(mk, "眼_左", Vector3(0.025, 0.035, 0.02), Vector3(-0.032, 0.265, 0.184), "#26232D")
	_box(mk, "眼_右", Vector3(0.025, 0.035, 0.02), Vector3(0.032, 0.265, 0.184), "#26232D")
	_box(mk, "屋顶", Vector3(0.26, 0.08, 0.34), Vector3(0, 0.52, 0), "#FFF6EC")
	_box(mk, "屋脊", Vector3(0.08, 0.08, 0.34), Vector3(0, 0.585, 0), "#FFFDF8")
	_box(mk, "吸管_下", Vector3(0.05, 0.34, 0.05), Vector3(0.09, 0.63, 0.02), "#E0619F", Vector3(0, 0, 10))
	_box(mk, "吸管_上", Vector3(0.05, 0.11, 0.05), Vector3(0.135, 0.79, 0.02), "#E0619F", Vector3(0, 0, 55))

	# ---------------- 小盆栽 ----------------
	var pot := _pivot(scene, "小盆栽", Vector3(3.38, 0.0, 0.10))
	_box(pot, "盆身", Vector3(0.34, 0.28, 0.34), Vector3(0, 0.14, 0), "#E8A38E")
	_box(pot, "盆沿", Vector3(0.40, 0.07, 0.40), Vector3(0, 0.30, 0), "#D98E7A")
	_box(pot, "仙人掌", Vector3(0.18, 0.36, 0.18), Vector3(0, 0.52, 0), "#8FC9A8")
	_box(pot, "枝_左", Vector3(0.10, 0.20, 0.10), Vector3(-0.14, 0.56, 0), "#8FC9A8")
	_box(pot, "枝_右", Vector3(0.10, 0.13, 0.10), Vector3(0.13, 0.48, 0), "#8FC9A8")
	_box(pot, "花", Vector3(0.09, 0.09, 0.09), Vector3(0, 0.745, 0), "#F29BBE")
	_box(pot, "花心", Vector3(0.04, 0.04, 0.04), Vector3(0, 0.76, 0.032), "#FFE08A")

	# ---------------- 铅笔（桌垫上） ----------------
	var pen := _pivot(scene, "铅笔", Vector3(1.42, MAT_TOP, 0.84), Vector3(0, 24, 0))
	_box(pen, "杆", Vector3(0.56, 0.055, 0.055), Vector3(0, 0.028, 0), "#F5CF6E")
	_box(pen, "橡皮", Vector3(0.07, 0.058, 0.058), Vector3(-0.315, 0.028, 0), "#E97FA8")
	_box(pen, "木头", Vector3(0.09, 0.05, 0.05), Vector3(0.325, 0.028, 0), "#F2D5B8")
	_box(pen, "笔尖", Vector3(0.035, 0.035, 0.035), Vector3(0.387, 0.028, 0), "#26232D")

	# ---------------- 蒸汽 ----------------
	var steam := Node3D.new()
	steam.name = "蒸汽"
	steam.position = Vector3(-1.72, MAT_TOP + 0.45, 0.56)
	steam.set_script(load("res://场景/启动页/蒸汽.gd"))
	scene.add_child(steam)
	steam.owner = _root


# =====================================================================
# UI
# =====================================================================
func _flat(bg: Color, border: Color = Color.TRANSPARENT, bw: int = 0, radius: int = 0) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(bw)
	sb.set_corner_radius_all(radius)
	return sb


func _label(parent: Node, name: String, text: String, pos: Vector2, size: Vector2, font_size: int, color: Color, bold: bool = true, align: int = HORIZONTAL_ALIGNMENT_LEFT) -> Label:
	var l := Label.new()
	l.name = name
	l.text = text
	l.position = pos
	l.size = size
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.add_theme_font_override("font", _font_bold if bold else _font_reg)
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_color", color)
	l.horizontal_alignment = align
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	parent.add_child(l)
	l.owner = _root
	return l


func _rule(parent: Node, name: String, pos: Vector2, size: Vector2, color: Color) -> void:
	var r := ColorRect.new()
	r.name = name
	r.color = color
	r.position = pos
	r.size = size
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(r)
	r.owner = _root


## 全屏设置面板（1280×720 画布右栏）的一行音量滑条：名称（96 px）+ HSlider（380 px）+ 百分比（66 px，右对齐）
func _slider_row(panel: Node, prefix: String, title: String, y: float, value: float, value_text: String) -> void:
	_label(panel, prefix + "标签", title, Vector2(656, y), Vector2(96, 38), 20, C_SUB, false)
	var s := HSlider.new()
	s.name = prefix + "滑条"
	SliderStyle.apply(s)
	s.position = Vector2(760, y)
	s.size = Vector2(380, 38)
	s.value = value
	panel.add_child(s)
	s.owner = _root
	_label(panel, prefix + "数值", value_text, Vector2(1150, y), Vector2(66, 38), 19, C_INK, true, HORIZONTAL_ALIGNMENT_RIGHT)


func _style_button(btn: Button, icon_size: int, font_size: int, big_shadow: bool = true) -> void:
	btn.focus_mode = Control.FOCUS_ALL
	btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	# normal
	var n := _flat(C_PAPER, C_INK, 3)
	n.shadow_color = Color(C_INK, 0.28)
	n.shadow_offset = Vector2(3, 5) if big_shadow else Vector2(2, 4)
	n.shadow_size = 1
	n.content_margin_left = 14
	n.content_margin_right = 16
	# hover / focus
	var h := _flat(C_INK, C_INK, 3)
	h.shadow_color = Color(C_ROSE_SOFT, 0.95)
	h.shadow_offset = Vector2(4, 6) if big_shadow else Vector2(3, 5)
	h.shadow_size = 1
	h.content_margin_left = 14
	h.content_margin_right = 16
	# pressed
	var p := _flat(Color("#3A3547"), C_INK, 3)
	p.shadow_color = Color(C_ROSE, 0.9)
	p.shadow_offset = Vector2(1, 2)
	p.shadow_size = 1
	p.content_margin_left = 14
	p.content_margin_right = 16
	# disabled
	var d := _flat(Color("#EFE6D8"), C_SUB_SOFT, 3)
	d.content_margin_left = 14
	d.content_margin_right = 16
	btn.add_theme_stylebox_override("normal", n)
	btn.add_theme_stylebox_override("hover", h)
	btn.add_theme_stylebox_override("focus", h)
	btn.add_theme_stylebox_override("pressed", p)
	btn.add_theme_stylebox_override("disabled", d)
	btn.add_theme_color_override("font_color", C_INK)
	btn.add_theme_color_override("font_hover_color", C_CREAM)
	btn.add_theme_color_override("font_focus_color", C_CREAM)
	btn.add_theme_color_override("font_pressed_color", C_CREAM)
	btn.add_theme_color_override("font_hover_pressed_color", C_CREAM)
	btn.add_theme_color_override("font_disabled_color", C_SUB_SOFT)
	btn.add_theme_color_override("icon_normal_color", C_INK)
	btn.add_theme_color_override("icon_hover_color", C_CREAM)
	btn.add_theme_color_override("icon_focus_color", C_CREAM)
	btn.add_theme_color_override("icon_pressed_color", C_CREAM)
	btn.add_theme_color_override("icon_hover_pressed_color", C_CREAM)
	btn.add_theme_color_override("icon_disabled_color", C_SUB_SOFT)
	btn.add_theme_font_override("font", _font_bold)
	btn.add_theme_font_size_override("font_size", font_size)
	btn.add_theme_constant_override("icon_max_width", icon_size)
	btn.add_theme_constant_override("h_separation", 8)


func _build_ui() -> void:
	# ---------------- 浮尘 ----------------
	var dust := Control.new()
	dust.name = "粒子层"
	_set_full(dust)
	dust.mouse_filter = Control.MOUSE_FILTER_IGNORE
	dust.set_script(load("res://场景/启动页/浮尘.gd"))
	_root.add_child(dust)
	dust.owner = _root

	# ---------------- 暗角 ----------------
	var vig := TextureRect.new()
	vig.name = "暗角"
	vig.texture = load(AS + "ui_vignette.png")
	vig.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	vig.stretch_mode = TextureRect.STRETCH_SCALE
	_set_full(vig)
	vig.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(vig)
	vig.owner = _root

	# ---------------- 界面 ----------------
	# ---- 桌面互动浮层：角标 / 提示胶囊 / 浮字 / 像素粒子（在 UI 之下，不接收鼠标） ----
	var fx := Control.new()
	fx.name = "互动浮层"
	_set_full(fx)
	fx.mouse_filter = Control.MOUSE_FILTER_IGNORE
	fx.set_script(load("res://场景/启动页/互动浮层.gd"))
	_root.add_child(fx)
	fx.owner = _root

	var ui := Control.new()
	ui.name = "界面"
	_set_full(ui)
	ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(ui)
	ui.owner = _root

	# 右上角 设置按钮
	var bs := Button.new()
	bs.name = "设置按钮"
	bs.text = "设置"
	bs.icon = load(AS + "btn_settings.png")
	bs.anchor_left = 1.0
	bs.anchor_right = 1.0
	bs.offset_left = -164.0
	bs.offset_right = -36.0
	bs.offset_top = 28.0
	bs.offset_bottom = 76.0
	_style_button(bs, 27, 22)
	ui.add_child(bs)
	bs.owner = _root

	# 周期提示条（位置由 启动页.gd 居中）
	var hint := PanelContainer.new()
	hint.name = "提示条"
	hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var hsb := _flat(C_INK, C_INK, 0)
	hsb.shadow_color = Color(C_ROSE_SOFT, 0.95)
	hsb.shadow_offset = Vector2(5, 5)
	hsb.shadow_size = 2
	hsb.content_margin_left = 20
	hsb.content_margin_right = 26
	hsb.content_margin_top = 9
	hsb.content_margin_bottom = 12
	hint.add_theme_stylebox_override("panel", hsb)
	hint.position = Vector2(440, 640)
	ui.add_child(hint)
	hint.owner = _root

	var hrow := HBoxContainer.new()
	hrow.name = "提示行"
	hrow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hrow.add_theme_constant_override("separation", 12)
	hint.add_child(hrow)
	hrow.owner = _root

	var mouse := TextureRect.new()
	mouse.name = "鼠标图标"
	mouse.texture = load(AS + "ui_mouse.png")
	mouse.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	mouse.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	mouse.custom_minimum_size = Vector2(34, 42)
	mouse.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	mouse.modulate = C_CREAM
	mouse.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hrow.add_child(mouse)
	mouse.owner = _root

	var htext := Label.new()
	htext.name = "提示文字"
	htext.text = "点击空白处开始 · 试试电视换台"
	htext.mouse_filter = Control.MOUSE_FILTER_IGNORE
	htext.add_theme_font_override("font", _font_bold)
	htext.add_theme_font_size_override("font_size", 25)
	htext.add_theme_color_override("font_color", C_CREAM)
	htext.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	hrow.add_child(htext)
	htext.owner = _root

	# ---------------- 弹窗层 ----------------
	var modal := Control.new()
	modal.name = "弹窗层"
	_set_full(modal)
	modal.visible = false
	modal.mouse_filter = Control.MOUSE_FILTER_STOP
	ui.add_child(modal)
	modal.owner = _root

	var dim := ColorRect.new()
	dim.name = "压暗"
	dim.color = C_DIM
	_set_full(dim)
	dim.mouse_filter = Control.MOUSE_FILTER_STOP
	modal.add_child(dim)
	dim.owner = _root

	# 全屏稿纸底：设置面板改成整页全屏（1280×720 设计画布按窗口等比缩放居中，四周也铺满稿纸）
	var full_bg := ColorRect.new()
	full_bg.name = "全屏底"
	full_bg.color = C_PAPER
	_set_full(full_bg)
	full_bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	modal.add_child(full_bg)
	full_bg.owner = _root

	var panel := Panel.new()
	panel.name = "设置面板"
	panel.position = Vector2.ZERO
	panel.size = Vector2(1280, 720)
	var psb := _flat(C_PAPER, C_INK, 0)
	psb.shadow_color = Color(0, 0, 0, 0)
	psb.shadow_size = 0
	panel.add_theme_stylebox_override("panel", psb)
	modal.add_child(panel)
	panel.owner = _root

	# ---- 页眉（全屏 1280×720 画布：左栏 显示 / 界面 / 游戏，右栏 声音五路滑条）----
	_label(panel, "标题", "设置", Vector2(64, 34), Vector2(300, 50), 38, C_INK)
	_label(panel, "保存提示", "更改即时生效 · 自动保存", Vector2(840, 52), Vector2(250, 28), 14, C_SUB_SOFT, false, HORIZONTAL_ALIGNMENT_RIGHT)
	_label(panel, "关闭提示", "Esc 关闭", Vector2(1110, 50), Vector2(106, 30), 15, C_SUB_SOFT, false, HORIZONTAL_ALIGNMENT_RIGHT)
	_rule(panel, "分隔线", Vector2(64, 100), Vector2(1152, 3), C_PAPER_LINE)

	# ---- 左栏 · 显示 ----
	_label(panel, "显示节标", "显示", Vector2(64, 126), Vector2(200, 24), 16, C_ROSE)
	_label(panel, "全屏标签", "全屏显示", Vector2(64, 158), Vector2(220, 44), 21, C_SUB, false)
	var b_full := Button.new()
	b_full.name = "全屏按钮"
	b_full.text = "全屏：开"
	b_full.position = Vector2(300, 158)
	b_full.size = Vector2(296, 44)
	_style_button(b_full, 0, 21, false)
	panel.add_child(b_full)
	b_full.owner = _root

	_label(panel, "分辨率标签", "窗口分辨率", Vector2(64, 216), Vector2(220, 44), 21, C_SUB, false)
	var opt := OptionButton.new()
	opt.name = "分辨率选择"
	opt.position = Vector2(300, 216)
	opt.size = Vector2(296, 44)
	opt.focus_mode = Control.FOCUS_ALL
	opt.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	for res_name in ["1280 × 720", "1600 × 900", "1920 × 1080", "2560 × 1440"]:
		opt.add_item(res_name)
	opt.add_theme_font_override("font", _font_bold)
	opt.add_theme_font_size_override("font_size", 21)
	panel.add_child(opt)
	opt.owner = _root

	_label(panel, "说明", "当前全屏 · 按屏幕分辨率显示", Vector2(64, 270), Vector2(532, 22), 14, C_SUB_SOFT, false)
	_rule(panel, "分隔线2", Vector2(64, 308), Vector2(532, 2), Color("#EDE0CD"))

	# ---- 左栏 · 界面 ----
	_label(panel, "界面节标", "界面", Vector2(64, 324), Vector2(200, 24), 16, C_ROSE)
	_label(panel, "提示标签", "操作提示条", Vector2(64, 354), Vector2(220, 44), 21, C_SUB, false)
	var b_hint := Button.new()
	b_hint.name = "提示按钮"
	b_hint.text = "提示条：开"
	b_hint.position = Vector2(300, 354)
	b_hint.size = Vector2(296, 44)
	_style_button(b_hint, 0, 21, false)
	panel.add_child(b_hint)
	b_hint.owner = _root
	_rule(panel, "分隔线3", Vector2(64, 420), Vector2(532, 2), Color("#EDE0CD"))

	# ---- 左栏 · 游戏 ----
	_label(panel, "游戏节标", "游戏", Vector2(64, 436), Vector2(200, 24), 16, C_ROSE)
	var b_exit := Button.new()
	b_exit.name = "退出按钮"
	b_exit.text = "退出游戏"
	b_exit.position = Vector2(300, 466)
	b_exit.size = Vector2(296, 42)
	_style_button(b_exit, 0, 21, false)
	panel.add_child(b_exit)
	b_exit.owner = _root

	_label(panel, "初始化标签", "进度缓存", Vector2(64, 520), Vector2(220, 42), 21, C_SUB, false)
	var b_init := Button.new()
	b_init.name = "初始化按钮"
	b_init.text = "初始化游戏"
	b_init.position = Vector2(300, 520)
	b_init.size = Vector2(296, 42)
	_style_button(b_init, 0, 21, false)
	panel.add_child(b_init)
	b_init.owner = _root

	_label(panel, "缓存说明", "进度与内容缓存：C:\\Program Files\\Mute\n初始化游戏会清空它们，让你从头重新体验全部内容", Vector2(64, 576), Vector2(532, 44), 13, C_SUB_SOFT, false)

	var b_back := Button.new()
	b_back.name = "返回按钮"
	b_back.text = "返回"
	b_back.icon = load(AS + "btn_back.png")
	b_back.position = Vector2(64, 648)
	b_back.size = Vector2(168, 44)
	_style_button(b_back, 22, 21, false)
	panel.add_child(b_back)
	b_back.owner = _root

	# ---- 右栏 · 声音（五路独立滑条：音乐 / 环境 / 音效 / 电视底噪 / 界面，0~100% 连续）----
	_rule(panel, "竖线", Vector2(620, 126), Vector2(2, 520), Color("#EDE0CD"))
	_label(panel, "声音节标", "声音", Vector2(656, 126), Vector2(200, 24), 16, C_ROSE)
	_label(panel, "声音副标", "五路独立音量 · 0~100% 连续可调", Vector2(656, 156), Vector2(560, 24), 14, C_SUB_SOFT, false)
	_slider_row(panel, "音乐", "音乐", 200.0, 0.6, "60%")
	_slider_row(panel, "环境", "环境", 252.0, 0.8, "80%")
	_slider_row(panel, "音效", "音效", 304.0, 1.0, "100%")
	_slider_row(panel, "电视底噪", "电视底噪", 356.0, 0.7, "70%")
	_slider_row(panel, "界面", "界面", 408.0, 0.8, "80%")
	_label(panel, "声音备注", "音乐 / 环境是配乐与场景底噪；音效管脚步、电视节目音与桌面小物；\n电视底噪只管雪花声，界面只管按钮与菜单提示音。", Vector2(656, 478), Vector2(560, 56), 13, C_SUB_SOFT, false)

	# ---------------- 演出遮罩 ----------------
	var fade := ColorRect.new()
	fade.name = "演出遮罩"
	fade.color = Color("#120F18")
	_set_full(fade)
	fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	fade.modulate = Color(1, 1, 1, 0)
	_root.add_child(fade)
	fade.owner = _root


func _set_full(c: Control) -> void:
	c.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)