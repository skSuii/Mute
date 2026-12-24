extends Control
## 启动页 · 浮尘粒子层
## 26 枚缓缓上浮的像素小方块 + 轻微闪烁：给静止的稿纸背景一点呼吸感。
## 由 场景/启动页/启动页.tscn 的「粒子层」节点挂载。

const COLORS: Array[Color] = [
	Color("#FFFFFF"), Color("#F2A9C4"), Color("#FBE3EC"), Color("#EBCFDB"), Color("#FFFFFF"),
]
const COUNT := 26
const FIELD_W := 1280.0
const FIELD_H := 720.0

var _items: Array[Dictionary] = []
var _t := 0.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var rng := RandomNumberGenerator.new()
	rng.seed = 20261221
	for i in COUNT:
		_items.append({
			"x": rng.randf_range(0.0, FIELD_W),
			"y": rng.randf_range(0.0, FIELD_H),
			"size": float(rng.randi_range(4, 10)),
			"speed": rng.randf_range(7.0, 20.0),
			"sway": rng.randf_range(6.0, 22.0),
			"phase": rng.randf_range(0.0, TAU),
			"speed_ph": rng.randf_range(0.4, 1.1),
			"alpha": rng.randf_range(0.35, 0.85),
			"color": COLORS[rng.randi_range(0, COLORS.size() - 1)],
		})
	set_process(true)


func _process(delta: float) -> void:
	_t += delta
	queue_redraw()


func _draw() -> void:
	for p in _items:
		var y: float = fposmod(p.y - _t * p.speed, FIELD_H + 32.0) - 16.0
		var x: float = p.x + sin(_t * p.speed_ph + p.phase) * p.sway
		var a: float = p.alpha * (0.62 + 0.38 * sin(_t * 0.9 + p.phase))
		var c: Color = p.color
		c.a = a
		draw_rect(Rect2(round(x), round(y), p.size, p.size), c)