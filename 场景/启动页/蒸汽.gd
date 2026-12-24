extends Node3D
## 启动页 v2 · 马克杯蒸汽
## 9 枚半透明像素小方块从杯口缓缓升起、左右轻摆、淡出后循环。
## 挂在 场景/马克杯上方（蒸汽节点），不占资源，不需要贴图。
## 桌面互动：启动页.gd 在点击马克杯时调用 burst()，让热气猛地涌出一团（速度 / 大小 / 亮度短暂增强）。

const COUNT := 9
const RISE := 0.62
const SPEED := 0.17

var _puffs: Array[Dictionary] = []
var _t := 0.0
var _boost := 0.0
var _rng := RandomNumberGenerator.new()


func _ready() -> void:
	_rng.seed = 20261222
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.albedo_color = Color(1.0, 0.98, 0.95, 0.5)
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	for i in COUNT:
		var mi := MeshInstance3D.new()
		var bm := BoxMesh.new()
		var s := _rng.randf_range(0.045, 0.085)
		bm.size = Vector3(s, s, s)
		mi.mesh = bm
		mi.material_override = mat.duplicate()
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		_puffs.append({
			"node": mi,
			"phase": float(i) / float(COUNT),
			"f": float(i) / float(COUNT),
			"sway": _rng.randf_range(0.035, 0.085),
			"wob": _rng.randf_range(1.2, 2.4),
			"ph": _rng.randf_range(0.0, TAU),
			"base_scale": s,
		})
	set_process(true)


## 点击马克杯：全部蒸汽团重新打散位置并短暂加速 / 放大 / 提亮
func burst() -> void:
	_boost = 1.0
	for p in _puffs:
		p["f"] = _rng.randf_range(0.0, 0.32)


func _process(delta: float) -> void:
	_t += delta
	_boost = move_toward(_boost, 0.0, delta * 1.45)
	var mul := 1.0 + _boost * 3.4
	for p in _puffs:
		var f := fposmod(float(p.f) + delta * SPEED * mul, 1.0)
		p["f"] = f
		var mi: MeshInstance3D = p.node
		var x := sin(f * 5.2 + float(p.ph)) * float(p.sway) * (0.4 + f) * (1.0 + _boost * 0.55)
		var z := cos(f * 3.1 + float(p.ph)) * 0.05
		mi.position = Vector3(x, f * RISE, z)
		var sc := (0.55 + 1.1 * f) * (float(p.base_scale) / 0.065) * (1.0 + _boost * 0.65)
		mi.scale = Vector3(sc, sc, sc)
		var a := 0.52 * sin(clampf(f, 0.0, 1.0) * PI) * (0.55 + 0.45 * sin(_t * float(p.wob) + float(p.ph))) * (1.0 + _boost * 0.85)
		var m: StandardMaterial3D = mi.material_override
		m.albedo_color = Color(1.0, 0.97, 0.94, clampf(a, 0.0, 0.95))