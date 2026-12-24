extends SceneTree
## Mute（未刊载）· 内容场景烘焙器：试玩场（无地板纯黑虚空 + 空气墙 + 体素书堆雾柱 + 手拎提灯真实体积光 + 夜墨配色 + Esc 暂停界面）
## ------------------------------------------------------------------
## 烘焙 `res://场景/内容/试玩场.tscn`：由启动页在启动瞬间用 ResourceLoader 线程动态加载
## （并缓存到 C:\Program Files\Mute\cache\field.scn）。改了布局 / 雾 / 灯光 / 提灯模型后：
##   & Godot --headless --path . --import
##   & Godot --headless --path . -s res://scripts/build_content_scene.gd
## 并把 启动页.gd 里的 CONTENT_VERSION 加一，让旧缓存失效（mtime 变化也会自动失效）。
##
## 风格：和启动页同一套「体素 + 墨色 + 玫粉」平涂语言，换成极暗的夜 ——
##   暖墨色夜空与雾（不带紫调、无地板、四面空气墙）＋ 书脊色块堆成的「雾柱」
##   ＋ 路人手拎一盏墨框玫顶的小提灯：OmniLight 开真实阴影 + 提灯上的局部雾团（FogVolume）+ 全局薄体积雾，
##     在空气里散出一团随距离衰减、会被身体和书堆遮住的真实体积光；灯芯高亮再经环境 bloom 自然晕开。
##
## 节点树：
##   试玩场 (Node3D, 试玩场.gd)
##   ├ 世界环境 (WorldEnvironment：纯色天空 #120F0D + 线性色调 + 暖色环境光 + 暖墨深度雾 + 薄体积雾 + bloom)
##   ├ 主光 (DirectionalLight3D 暖奶油白，阴影)
##   ├ 地面 (StaticBody3D + WorldBoundaryShape3D 无限平面 y=0，不可见；地板网格已删除)
##   ├ 空气墙 (Node3D：四面不可见 StaticBody3D + BoxShape3D 边界墙 墙_北/南/西/东，范围 x ∈ [-20,20]、z ∈ [-40,18])
##   ├ 雾柱 (Node3D：15 组「书堆」柱，每组 5–11 层奶油/玫粉/灰蓝/铅笔黄/墨灰书脊色块，含 StaticBody3D 碰撞；9 组柱顶有玫粉小灯)
##   ├ 路人 (CharacterBody3D, 自由移动.gd)
##   │  ├ 碰撞 (CapsuleShape3D r0.32 h1.8 @ y0.9)
##   │  ├ 模型 (npc_base.glb 实例：路人通模 + AnimationPlayer NPC_Idle/Walk/Run/Wave)
##   │  ├ 提灯 (Node3D：墨色提梁/灯框/灯座 + 玫粉顶盖 + 发光奶白灯芯 + 灯芯里的 OmniLight3D（开阴影，提灯本体不投影）
##   │  │       + 挂在灯芯的 FogVolume `灯雾` + additive 光晕贴片 `光晕`；
##   │  │       运行时由 自由移动.gd 挂到右手骨骼 hand.R 的 BoneAttachment3D 上，靠重力保持竖直)
##   │  └ 背光 (OmniLight3D 很弱的暖奶油补光，只把路人背面从墨色里提出来，不投影)
##   ├ 相机 (Camera3D current，fov 66；由 自由移动.gd 做第三人称环绕跟随)
##   └ 暂停层 (CanvasLayer layer 10, visible=false) └ 暂停菜单 (Control 全屏)
##        ├ 压暗 (ColorRect 暖墨 74%)
##        └ 居中 (CenterContainer) └ 面板 (PanelContainer 奶油稿纸 + 墨边 + 黑硬投影) └ 内容 (VBoxContainer)
##             ├ 标题「暂停」/ 副标「游戏已暂停」/ 分隔线
##             ├ 继续按钮「继续游戏」/ 设置按钮「设置」/ 退出游戏按钮「退出游戏」
##             └ 保存说明「进度自动保存」/ 按键说明「Esc 继续」
##        （运行时 试玩场.gd 在 暂停层 下再补两页叠层：`设置页`（全屏 / 分辨率 / 返回）、`退出确认`（返回登录界面 / 退出到桌面 / 取消））
## ------------------------------------------------------------------

const OUT := "res://场景/内容/试玩场.tscn"
const NPC_SCENE := "res://角色/路人/exports/npc_base.glb"

const C_INK := Color("#26232D")
const C_INK_DEEP := Color("#3A3344")
const C_PAPER := Color("#FAF1E2")
const C_PAPER_LINE := Color("#E6D6C2")
const C_CREAM := Color("#FFF6E8")
const C_ROSE := Color("#E97FA8")
const C_ROSE_SOFT := Color("#F2A9C4")
const C_SUB_SOFT := Color("#9A8C98")

var _root: Node3D
var _font_bold: SystemFont
var _font_reg: SystemFont
var _mats: Dictionary = {}


func _matte(hex: String, rough: float = 1.0) -> StandardMaterial3D:
	var key := "M|" + hex + "|" + str(rough)
	if _mats.has(key):
		return _mats[key]
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(hex)
	m.roughness = rough
	m.metallic = 0.0
	m.metallic_specular = 0.0
	m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	_mats[key] = m
	return m


func _emit(hex: String, emission_hex: String, energy: float) -> StandardMaterial3D:
	var key := "E|" + hex + "|" + emission_hex + "|" + str(energy)
	if _mats.has(key):
		return _mats[key]
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(hex)
	m.roughness = 1.0
	m.metallic = 0.0
	m.metallic_specular = 0.0
	m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	m.emission_enabled = true
	m.emission = Color(emission_hex)
	m.emission_energy_multiplier = energy
	_mats[key] = m
	return m


func _box(parent: Node, node_name: String, size: Vector3, pos: Vector3, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = node_name
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)
	mi.owner = _root
	return mi


func _make_halo_tex() -> ImageTexture:
	# 64×64 柔和径向光晕（中心暖奶油白 → 边缘全透明），给提灯做 additive 光晕贴片，让灯光在空气里也看得见
	var n := 64
	var img := Image.create_empty(n, n, false, Image.FORMAT_RGBA8)
	var c := Vector2(n - 1, n - 1) * 0.5
	for y in n:
		for x in n:
			var d := Vector2(x, y).distance_to(c) / (n * 0.5)
			var f := clampf(1.0 - d, 0.0, 1.0)
			var a := pow(f, 2.4)
			img.set_pixel(x, y, Color(1.0, 0.90, 0.72, a))
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)


func _initialize() -> void:
	_font_bold = SystemFont.new()
	_font_bold.font_names = PackedStringArray(["Microsoft YaHei UI", "Microsoft YaHei", "SimHei"])
	_font_bold.font_weight = 700
	_font_reg = SystemFont.new()
	_font_reg.font_names = PackedStringArray(["Microsoft YaHei UI", "Microsoft YaHei"])
	_font_reg.font_weight = 400

	_root = Node3D.new()
	_root.name = "试玩场"
	_root.set_script(load("res://场景/内容/试玩场.gd"))

	# ---------------- 世界环境：暖墨夜色 + 线性色调 + 暖墨深度雾（和启动页同一套哑光平涂，不用写实体积雾） ----------------
	var we := WorldEnvironment.new()
	we.name = "世界环境"
	var env := Environment.new()
	# 背景用纯色天空（天空盒三色全 = #120F0D）：只有天空背景才能接住体积雾，提灯散射的光才会在空气里看得见
	var sky := Sky.new()
	var sky_mat := ProceduralSkyMaterial.new()
	sky_mat.sky_top_color = Color("#120F0D")
	sky_mat.sky_horizon_color = Color("#120F0D")
	sky_mat.ground_bottom_color = Color("#120F0D")
	sky_mat.ground_horizon_color = Color("#120F0D")
	sky_mat.sky_curve = 0.0
	sky_mat.ground_curve = 0.0
	sky_mat.sun_angle_max = 0.0
	sky_mat.sun_curve = 0.0
	sky_mat.use_debanding = false
	sky_mat.energy_multiplier = 1.0
	sky.sky_material = sky_mat
	sky.radiance_size = Sky.RADIANCE_SIZE_32
	sky.process_mode = Sky.PROCESS_MODE_QUALITY
	env.background_mode = Environment.BG_SKY
	env.sky = sky
	env.background_energy_multiplier = 1.0
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#FFEAD4")
	env.ambient_light_energy = 0.032
	env.ambient_light_sky_contribution = 0.0
	env.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	env.tonemap_exposure = 1.0
	# 镜头辉光（bloom）：灯芯这种超过 1.0 的亮部会自然晕开，像真实相机拍到的一盏灯
	env.glow_enabled = true
	env.glow_intensity = 0.3
	env.glow_strength = 1.0
	env.glow_bloom = 0.0
	env.glow_blend_mode = Environment.GLOW_BLEND_MODE_SCREEN
	env.glow_hdr_threshold = 1.1
	env.glow_hdr_scale = 2.0
	# 深度指数雾：暖墨色（≈ 9.2 m 处 50%、18.5 m 处 75%、28 m 处 88% 融进夜色，远处书堆只剩剪影）
	env.fog_enabled = true
	env.fog_mode = Environment.FOG_MODE_EXPONENTIAL
	env.fog_light_color = Color("#120F0D")
	env.fog_light_energy = 1.0
	env.fog_sun_scatter = 0.0
	env.fog_density = 0.075
	env.fog_aerial_perspective = 0.0
	env.fog_sky_affect = 1.0
	# 真实的光散射：薄体积雾（暖墨色、不发光），提灯在雾里散出一团随距离衰减的 3D 光晕，
	# 会被路人/书堆挡住、随视角和位置变化，而不是贴在屏幕上的圆形贴片
	env.volumetric_fog_enabled = true
	env.volumetric_fog_density = 0.007
	env.volumetric_fog_albedo = Color(0.86, 0.80, 0.72)
	env.volumetric_fog_emission = Color(0.0, 0.0, 0.0)
	env.volumetric_fog_emission_energy = 0.0
	env.volumetric_fog_anisotropy = 0.35
	env.volumetric_fog_length = 48.0
	env.volumetric_fog_detail_spread = 1.0
	env.volumetric_fog_ambient_inject = 0.0
	env.volumetric_fog_sky_affect = 1.0
	env.volumetric_fog_temporal_reprojection_enabled = true
	env.volumetric_fog_temporal_reprojection_amount = 0.85
	we.environment = env
	_root.add_child(we)
	we.owner = _root

	# ---------------- 主光（暖奶油白，像桌上的台灯从左上打下来，带阴影） ----------------
	var sun := DirectionalLight3D.new()
	sun.name = "主光"
	sun.rotation_degrees = Vector3(-50.0, -36.0, 0.0)
	sun.light_color = Color("#FFE3C4")
	sun.light_energy = 0.05
	sun.light_volumetric_fog_energy = 0.15
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 44.0
	sun.shadow_blur = 1.5
	_root.add_child(sun)
	sun.owner = _root

	# ---------------- 地面碰撞（不可见平面 y=0，地板网格已删除：脚下只剩空气墙围出来的无形地面） ----------------
	var gb := StaticBody3D.new()
	gb.name = "地面"
	_root.add_child(gb)
	gb.owner = _root
	var gcol := CollisionShape3D.new()
	gcol.name = "碰撞"
	var wb := WorldBoundaryShape3D.new()
	wb.plane = Plane(Vector3.UP, 0.0)
	gcol.shape = wb
	gb.add_child(gcol)
	gcol.owner = _root

	# ---------------- 空气墙（看不见的四面边界墙：把可活动范围围在 x ∈ [-20, 20]、z ∈ [-40, 18] 内，没有任何网格） ----------------
	var air := Node3D.new()
	air.name = "空气墙"
	_root.add_child(air)
	air.owner = _root
	# [名字, 中心, 尺寸]
	var wall_defs := [
		["墙_北", Vector3(0.0, 4.0, -40.5), Vector3(42.0, 8.0, 1.0)],
		["墙_南", Vector3(0.0, 4.0, 18.5), Vector3(42.0, 8.0, 1.0)],
		["墙_西", Vector3(-20.5, 4.0, -11.0), Vector3(1.0, 8.0, 60.0)],
		["墙_东", Vector3(20.5, 4.0, -11.0), Vector3(1.0, 8.0, 60.0)],
	]
	for wd in wall_defs:
		var wbody := StaticBody3D.new()
		wbody.name = String(wd[0])
		wbody.position = Vector3(wd[1])
		air.add_child(wbody)
		wbody.owner = _root
		var wcs := CollisionShape3D.new()
		wcs.name = "碰撞"
		var wshape := BoxShape3D.new()
		wshape.size = Vector3(wd[2])
		wcs.shape = wshape
		wbody.add_child(wcs)
		wcs.owner = _root

	# ---------------- 雾柱（用启动页里的书脊/稿纸色块堆成的「书堆塔」；每组带碰撞，部分柱顶有玫粉小灯） ----------------
	var book_mats: Array[StandardMaterial3D] = [
		_matte("#EFE3CF"),   # 奶油稿纸
		_matte("#E97FA8"),   # 玫粉
		_matte("#F2A9C4"),   # 浅粉
		_matte("#7C93AE"),   # 灰蓝（笔筒 / 书脊）
		_matte("#E8C36A"),   # 铅笔黄
		_matte("#3A3344"),   # 墨灰
		_matte("#8FC9A8"),   # 薄荷绿（盆栽）
	]
	var cap_mat := _emit("#FFF2F7", "#FFD9E6", 1.15)
	var cap_base_mat := _matte("#26232D")

	var pillars := Node3D.new()
	pillars.name = "雾柱"
	_root.add_child(pillars)
	pillars.owner = _root

	# [x, z, 高, 宽, 柱顶是否有发光小方块]
	var defs := [
		[-6.5, -6.0, 2.8, 0.80, false],
		[10.0, -8.0, 3.6, 1.00, true],
		[-3.2, -11.0, 5.0, 0.90, true],
		[4.6, -14.0, 7.2, 1.10, true],
		[-8.5, -19.0, 4.2, 1.20, false],
		[1.2, -24.0, 8.0, 1.30, true],
		[13.0, -26.0, 6.0, 1.40, true],
		[-15.0, -28.0, 5.5, 1.20, false],
		[0.5, -36.0, 9.0, 1.60, true],
		[-11.0, -34.0, 6.5, 1.30, true],
		[8.0, -4.5, 2.4, 0.90, false],
		[-5.0, 9.0, 3.4, 1.00, true],
		[7.0, 12.0, 4.8, 1.10, false],
		[-16.0, 4.0, 5.2, 1.30, true],
		[18.0, 2.0, 4.4, 1.20, false],
	]
	for i in defs.size():
		var d: Array = defs[i]
		var px := float(d[0])
		var pz := float(d[1])
		var ph := float(d[2])
		var pw := float(d[3])
		var has_cap := bool(d[4])
		var tag := "%02d" % (i + 1)

		var grp := Node3D.new()
		grp.name = "柱_" + tag
		grp.position = Vector3(px, 0.0, pz)
		pillars.add_child(grp)
		grp.owner = _root

		# 从下往上叠书脊色块：每层厚度随柱高自适应，宽深略微参差，相邻层不重色
		var rng := RandomNumberGenerator.new()
		rng.seed = 20261221 + i * 97
		var slab_base := clampf(ph / 8.5, 0.30, 0.95)
		var y := 0.0
		var k := 0
		var last_idx := -1
		while y < ph - 0.02:
			var remain := ph - y
			var t := minf(remain, slab_base * (0.78 + rng.randf() * 0.44))
			if remain - t < 0.16:
				t = remain
			var w := pw * (0.88 + rng.randf() * 0.28)
			var dep := pw * (0.88 + rng.randf() * 0.28)
			var ox := (rng.randf() - 0.5) * pw * 0.10
			var oz := (rng.randf() - 0.5) * pw * 0.10
			var mi_idx := rng.randi() % book_mats.size()
			if mi_idx == last_idx:
				mi_idx = (mi_idx + 1 + rng.randi() % (book_mats.size() - 1)) % book_mats.size()
			last_idx = mi_idx
			k += 1
			var slab_pos := Vector3(ox, y + t * 0.5, oz)
			var slab_size := Vector3(w, t - 0.025, dep)
			_box(grp, "书脊_%02d" % k, slab_size, slab_pos, book_mats[mi_idx])
			y += t

		var sb := StaticBody3D.new()
		sb.name = "碰撞_" + tag
		sb.position = Vector3(px, ph * 0.5, pz)
		pillars.add_child(sb)
		sb.owner = _root
		var cs := CollisionShape3D.new()
		cs.name = "形状"
		var bs := BoxShape3D.new()
		bs.size = Vector3(pw, ph, pw)
		cs.shape = bs
		sb.add_child(cs)
		cs.owner = _root

		if has_cap:
			# 柱顶：墨色小底座 + 玫粉发光小方块（像电视上的 ON AIR 灯）
			var plate := MeshInstance3D.new()
			plate.name = "顶座_" + tag
			var plm := BoxMesh.new()
			plm.size = Vector3(0.34, 0.07, 0.34)
			plate.mesh = plm
			plate.material_override = cap_base_mat
			plate.position = Vector3(px, ph + 0.035, pz)
			pillars.add_child(plate)
			plate.owner = _root
			var cap := MeshInstance3D.new()
			cap.name = "顶灯_" + tag
			var cm := BoxMesh.new()
			cm.size = Vector3(0.26, 0.26, 0.26)
			cap.mesh = cm
			cap.material_override = cap_mat
			cap.position = Vector3(px, ph + 0.07 + 0.13, pz)
			pillars.add_child(cap)
			cap.owner = _root

	# ---------------- 路人（CharacterBody3D + 通模 + 手拎提灯 + 背光） ----------------
	var npc := CharacterBody3D.new()
	npc.name = "路人"
	npc.set_script(load("res://场景/内容/自由移动.gd"))
	npc.position = Vector3.ZERO
	npc.floor_snap_length = 0.35
	npc.floor_max_angle = deg_to_rad(46.0)
	_root.add_child(npc)
	npc.owner = _root

	var cs2 := CollisionShape3D.new()
	cs2.name = "碰撞"
	cs2.position = Vector3(0.0, 0.9, 0.0)
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.32
	capsule.height = 1.8
	cs2.shape = capsule
	npc.add_child(cs2)
	cs2.owner = _root

	var npc_packed: PackedScene = load(NPC_SCENE)
	var model: Node3D = npc_packed.instantiate()
	model.name = "模型"
	npc.add_child(model)
	model.owner = _root

	# 提灯：体素小提灯（原点 = 手握的提梁顶，灯身挂在 -Y 下方）
	# 运行时 自由移动.gd 把它挂到右手骨骼 hand.R 的 BoneAttachment3D 上，每帧保持竖直
	var lantern := Node3D.new()
	lantern.name = "提灯"
	npc.add_child(lantern)
	lantern.owner = _root
	var lit_ink := _matte("#26232D")
	var lit_rose := _matte("#E97FA8")
	var lit_trim := _matte("#F2A9C4")
	var lit_glow := _emit("#FFF3D6", "#FFE2A8", 1.9)

	_box(lantern, "提梁_横", Vector3(0.18, 0.032, 0.032), Vector3(0.0, 0.0, 0.0), lit_ink)
	_box(lantern, "提梁_左", Vector3(0.032, 0.080, 0.032), Vector3(-0.074, -0.038, 0.0), lit_ink)
	_box(lantern, "提梁_右", Vector3(0.032, 0.080, 0.032), Vector3(0.074, -0.038, 0.0), lit_ink)
	_box(lantern, "顶盖", Vector3(0.24, 0.06, 0.24), Vector3(0.0, -0.102, 0.0), lit_rose)
	_box(lantern, "顶盖沿", Vector3(0.20, 0.028, 0.20), Vector3(0.0, -0.144, 0.0), lit_ink)
	_box(lantern, "灯芯", Vector3(0.14, 0.19, 0.14), Vector3(0.0, -0.256, 0.0), lit_glow)
	_box(lantern, "灯柱_左前", Vector3(0.034, 0.21, 0.034), Vector3(-0.086, -0.256, 0.086), lit_ink)
	_box(lantern, "灯柱_右前", Vector3(0.034, 0.21, 0.034), Vector3(0.086, -0.256, 0.086), lit_ink)
	_box(lantern, "灯柱_左后", Vector3(0.034, 0.21, 0.034), Vector3(-0.086, -0.256, -0.086), lit_ink)
	_box(lantern, "灯柱_右后", Vector3(0.034, 0.21, 0.034), Vector3(0.086, -0.256, -0.086), lit_ink)
	_box(lantern, "灯座", Vector3(0.24, 0.055, 0.24), Vector3(0.0, -0.372, 0.0), lit_ink)
	_box(lantern, "灯脚", Vector3(0.10, 0.032, 0.10), Vector3(0.0, -0.412, 0.0), lit_trim)
	# 提灯本体不投影：灯芯盒/灯柱如果投影会把灯芯里的 OmniLight 完全罩死（开阴影后光出不来），
	# 灯罩按玻璃处理；阴影只交给路人、书堆这些真正的遮挡物
	for ch in lantern.get_children():
		if ch is GeometryInstance3D:
			(ch as GeometryInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	var lamp := OmniLight3D.new()
	lamp.name = "灯光"
	lamp.position = Vector3(0.0, -0.256, 0.0)
	lamp.light_color = Color("#FFE0A8")
	lamp.light_energy = 1.35
	lamp.omni_range = 5.6
	lamp.omni_attenuation = 1.8   # 接近真实平方反比衰减：越远越暗，而不是均匀的一团
	lamp.shadow_enabled = true     # 真实遮挡：路人、提灯框、书堆会挡住灯光并投下软阴影
	lamp.omni_shadow_mode = OmniLight3D.SHADOW_CUBE
	lamp.shadow_blur = 1.6
	lamp.shadow_bias = 0.06
	lamp.light_specular = 0.15
	lamp.light_volumetric_fog_energy = 1.1   # 提灯在空气里散射出的真实体积光
	lantern.add_child(lamp)
	lamp.owner = _root

	# 局部雾团（FogVolume 球体，挂在提灯上跟着走）：把提灯的散射集中灯芯周围，形成随距离自然变淡的 3D 光晕，
	# 会被路人、灯框、书堆真实遮挡 —— 不是贴片
	var fog_mat := FogMaterial.new()
	fog_mat.density = 0.055
	fog_mat.albedo = Color(0.92, 0.84, 0.72)
	fog_mat.emission = Color(0.0, 0.0, 0.0)
	fog_mat.edge_fade = 0.8
	fog_mat.height_falloff = 0.0
	var fog_vol := FogVolume.new()
	fog_vol.name = "灯雾"
	fog_vol.shape = RenderingServer.FOG_VOLUME_SHAPE_ELLIPSOID
	fog_vol.size = Vector3(3.0, 3.0, 3.0)
	fog_vol.material = fog_mat
	fog_vol.position = Vector3(0.0, -0.256, 0.0)
	lantern.add_child(fog_vol)
	fog_vol.owner = _root

	# 灯芯外的极弱暖光晕（additive 贴片只做镜头近处的辉光；带深度测试，会被身体/书堆挡住，体积光由上面体积雾负责）
	var halo_mat := StandardMaterial3D.new()
	halo_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	halo_mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	halo_mat.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
	halo_mat.albedo_texture = _make_halo_tex()
	halo_mat.albedo_color = Color(1.0, 0.88, 0.70, 0.12)
	halo_mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	halo_mat.billboard_keep_scale = true
	halo_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	halo_mat.no_depth_test = false
	halo_mat.disable_receive_shadows = true
	var halo := MeshInstance3D.new()
	halo.name = "光晕"
	var hq := QuadMesh.new()
	hq.size = Vector2(0.7, 0.7)
	halo.mesh = hq
	halo.material_override = halo_mat
	halo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	halo.position = Vector3(0.0, -0.256, 0.0)
	lantern.add_child(halo)
	halo.owner = _root

	# 背光：只把路人背面从墨色里提出来一点（不投影、只照人）
	var fill := OmniLight3D.new()
	fill.name = "背光"
	fill.position = Vector3(0.0, 2.25, 1.05)
	fill.light_color = Color("#FFE6C6")
	fill.light_energy = 0.62
	fill.omni_range = 4.2
	fill.omni_attenuation = 1.35
	fill.light_volumetric_fog_energy = 0.0
	fill.shadow_enabled = false
	fill.light_specular = 0.0
	npc.add_child(fill)
	fill.owner = _root

	# ---------------- 相机（第三人称环绕，由 自由移动.gd 驱动） ----------------
	var cam := Camera3D.new()
	cam.name = "相机"
	cam.current = true
	cam.fov = 66.0
	cam.near = 0.05
	cam.far = 140.0
	cam.position = Vector3(0.0, 2.56, 4.44)
	_root.add_child(cam)
	cam.owner = _root

	# ---------------- 暂停层：Esc 界面 ----------------
	var layer := CanvasLayer.new()
	layer.name = "暂停层"
	layer.layer = 10
	layer.visible = false
	_root.add_child(layer)
	layer.owner = _root

	var menu := Control.new()
	menu.name = "暂停菜单"
	menu.anchor_left = 0.0
	menu.anchor_right = 1.0
	menu.anchor_top = 0.0
	menu.anchor_bottom = 1.0
	menu.offset_left = 0.0
	menu.offset_right = 0.0
	menu.offset_top = 0.0
	menu.offset_bottom = 0.0
	menu.mouse_filter = Control.MOUSE_FILTER_STOP
	layer.add_child(menu)
	menu.owner = _root

	var dim := ColorRect.new()
	dim.name = "压暗"
	dim.color = Color(0.10, 0.086, 0.078, 0.74)
	dim.anchor_left = 0.0
	dim.anchor_right = 1.0
	dim.anchor_top = 0.0
	dim.anchor_bottom = 1.0
	dim.offset_left = 0.0
	dim.offset_right = 0.0
	dim.offset_top = 0.0
	dim.offset_bottom = 0.0
	dim.mouse_filter = Control.MOUSE_FILTER_STOP
	menu.add_child(dim)
	dim.owner = _root

	var center := CenterContainer.new()
	center.name = "居中"
	center.anchor_left = 0.0
	center.anchor_right = 1.0
	center.anchor_top = 0.0
	center.anchor_bottom = 1.0
	center.offset_left = 0.0
	center.offset_right = 0.0
	center.offset_top = 0.0
	center.offset_bottom = 0.0
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	menu.add_child(center)
	center.owner = _root

	var panel := PanelContainer.new()
	panel.name = "面板"
	panel.custom_minimum_size = Vector2(440.0, 0.0)
	var psb := StyleBoxFlat.new()
	psb.bg_color = C_PAPER
	psb.border_color = C_INK
	psb.set_border_width_all(3)
	psb.set_corner_radius_all(0)
	psb.shadow_color = Color(0.0, 0.0, 0.0, 0.55)
	psb.shadow_offset = Vector2(8, 10)
	psb.shadow_size = 2
	psb.content_margin_left = 46.0
	psb.content_margin_right = 46.0
	psb.content_margin_top = 34.0
	psb.content_margin_bottom = 30.0
	panel.add_theme_stylebox_override("panel", psb)
	center.add_child(panel)
	panel.owner = _root

	var box := VBoxContainer.new()
	box.name = "内容"
	box.add_theme_constant_override("separation", 12)
	box.alignment = BoxContainer.ALIGNMENT_CENTER
	panel.add_child(box)
	box.owner = _root

	var title := _label(box, "标题", "暂停", 40, C_INK, true)
	title.add_theme_constant_override("line_spacing", 0)
	var sub := _label(box, "副标", "游戏已暂停", 15, C_SUB_SOFT, false)
	sub.add_theme_constant_override("line_spacing", 0)

	var sep := ColorRect.new()
	sep.name = "分隔线"
	sep.color = C_PAPER_LINE
	sep.custom_minimum_size = Vector2(0.0, 2.0)
	sep.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sep.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(sep)
	sep.owner = _root

	_style_menu_button(_menu_button(box, "继续按钮", "继续游戏"))
	_style_menu_button(_menu_button(box, "设置按钮", "设置"))
	_style_menu_button(_menu_button(box, "退出游戏按钮", "退出游戏"))

	_label(box, "保存说明", "进度自动保存", 13, C_SUB_SOFT, false)
	_label(box, "按键说明", "Esc 继续", 13, C_SUB_SOFT, false)

	# ---------------- 保存 ----------------
	var ps := PackedScene.new()
	var err := ps.pack(_root)
	if err != OK:
		push_error("pack failed: %d" % err)
	err = ResourceSaver.save(ps, OUT)
	var total := _count(_root) + _count(model) - 1
	print("[build_content_scene] save ", OUT, " err=", err, " nodes=", total)
	_root.free()
	quit(0 if err == OK else 1)


func _label(parent: Node, node_name: String, text: String, font_size: int, color: Color, bold: bool) -> Label:
	var l := Label.new()
	l.name = node_name
	l.text = text
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	l.add_theme_font_override("font", _font_bold if bold else _font_reg)
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_color", color)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	parent.add_child(l)
	l.owner = _root
	return l


func _menu_button(parent: Node, node_name: String, text: String) -> Button:
	var b := Button.new()
	b.name = node_name
	b.text = text
	b.custom_minimum_size = Vector2(320.0, 52.0)
	b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	parent.add_child(b)
	b.owner = _root
	return b


func _flat(bg: Color, border: Color, bw: int) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(bw)
	sb.set_corner_radius_all(0)
	return sb


func _style_menu_button(btn: Button) -> void:
	btn.focus_mode = Control.FOCUS_ALL
	btn.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	# normal
	var n := _flat(C_CREAM, C_INK, 3)
	n.shadow_color = Color(C_INK, 0.32)
	n.shadow_offset = Vector2(3, 5)
	n.shadow_size = 1
	n.content_margin_left = 16.0
	n.content_margin_right = 16.0
	n.content_margin_top = 6.0
	n.content_margin_bottom = 8.0
	# hover / focus：墨底奶白字 + 玫粉硬投影
	var h := _flat(C_INK, C_INK, 3)
	h.shadow_color = Color(C_ROSE_SOFT, 0.95)
	h.shadow_offset = Vector2(4, 6)
	h.shadow_size = 1
	h.content_margin_left = 16.0
	h.content_margin_right = 16.0
	h.content_margin_top = 6.0
	h.content_margin_bottom = 8.0
	# pressed
	var p := _flat(C_INK_DEEP, C_INK, 3)
	p.shadow_color = Color(C_ROSE_SOFT, 0.9)
	p.shadow_offset = Vector2(1, 2)
	p.shadow_size = 1
	p.content_margin_left = 16.0
	p.content_margin_right = 16.0
	p.content_margin_top = 6.0
	p.content_margin_bottom = 8.0
	btn.add_theme_stylebox_override("normal", n)
	btn.add_theme_stylebox_override("hover", h)
	btn.add_theme_stylebox_override("focus", h)
	btn.add_theme_stylebox_override("pressed", p)
	btn.add_theme_color_override("font_color", C_INK)
	btn.add_theme_color_override("font_hover_color", C_CREAM)
	btn.add_theme_color_override("font_focus_color", C_CREAM)
	btn.add_theme_color_override("font_pressed_color", C_CREAM)
	btn.add_theme_color_override("font_hover_pressed_color", C_CREAM)
	btn.add_theme_font_override("font", _font_bold)
	btn.add_theme_font_size_override("font_size", 22)


func _count(n: Node) -> int:
	var c := 1
	for ch in n.get_children():
		c += _count(ch)
	return c