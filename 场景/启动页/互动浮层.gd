extends Control
## 启动页 v3 · 桌面互动浮层（挂在「互动浮层」，盖在 3D 场景之上、UI 之下，不接收鼠标）
## ------------------------------------------------------------------
## 负责三件只跟表现有关的事（逻辑全在 启动页.gd）：
##   · set_hover(rect, label, sub, accent) / clear_hover()：
##       给当前悬停的可互动物件画四角像素角标 + 墨底提示胶囊（物件名 + 操作提示）。
##       换目标时角标会轻轻弹一下；点击后浮字出现期间胶囊暂时让位，只留角标。
##   · callout(pos, text, accent)：
##       在物件上方冒出一句短反馈（墨底小牌 + 彩色硬投影，上浮淡出，约 1.15s）。
##   · burst(pos, accent, amount, strength)：
##       在点击处迸出一小把像素方块（重力 + 淡出，约 0.5–0.7s）。
## 所有绘制都用启动页同一套「墨色 + 奶油 + 玫粉硬投影」配色，无贴图、无外部依赖。

const C_INK := Color("#26232D")
const C_CREAM := Color("#FFF6E8")
const C_ROSE := Color("#C2427E")
const C_ROSE_SOFT := Color("#F2A9C4")
const C_YELLOW := Color("#FFE08A")

const HOVER_FADE := 0.18
const CORNER_LEN := 18.0
const CORNER_THICK := 3.0
const CORNER_OFFSET := 7.0

var _font_bold: SystemFont
var _font_reg: SystemFont
var _clock := 0.0
var _rng := RandomNumberGenerator.new()

var _hover_on := false
var _hover_alpha := 0.0
var _hover_rect := Rect2()
var _hover_label := ""
var _hover_sub := ""
var _hover_accent := C_ROSE
var _hover_side_right := false
var _hover_pop := 0.0

var _particles: Array[Dictionary] = []
var _callouts: Array[Dictionary] = []

# 长按进度环：按住可拖动的小物时，在物件中心画一个慢慢合拢的像素圆环
var _hold_on := false
var _hold_rect := Rect2()
var _hold_progress := 0.0


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_process(true)
	_rng.seed = 20261223
	_font_bold = SystemFont.new()
	_font_bold.font_names = PackedStringArray(["Microsoft YaHei UI", "Microsoft YaHei", "SimHei", "Noto Sans CJK SC"])
	_font_bold.font_weight = 700
	_font_reg = SystemFont.new()
	_font_reg.font_names = PackedStringArray(["Microsoft YaHei UI", "Microsoft YaHei", "Noto Sans CJK SC"])
	_font_reg.font_weight = 400


# =====================================================================
# 对外接口
# =====================================================================
func set_hover(rect: Rect2, label: String, sub: String, accent: Color, side_right: bool = false) -> void:
	var changed := (not _hover_on) or label != _hover_label or sub != _hover_sub or side_right != _hover_side_right
	_hover_on = true
	_hover_rect = rect
	_hover_label = label
	_hover_sub = sub
	_hover_accent = accent
	_hover_side_right = side_right
	if changed:
		_hover_pop = 1.0


func clear_hover() -> void:
	_hover_on = false


## r16：失焦 / 鼠标移出窗口时立即收起悬停标签（不等 0.18s 淡出）
func clear_hover_now() -> void:
	_hover_on = false
	_hover_alpha = 0.0
	_hover_pop = 0.0
	queue_redraw()


func callout(pos: Vector2, text: String, accent: Color = C_ROSE) -> void:
	if text == "":
		return
	_callouts.append({"pos": pos, "text": text, "age": 0.0, "life": 1.15, "accent": accent})
	if _callouts.size() > 8:
		_callouts.pop_front()
	queue_redraw()


func burst(pos: Vector2, accent: Color, amount: int = 10, strength: float = 1.0) -> void:
	var palette: Array[Color] = [accent, accent.lightened(0.32), C_CREAM, C_ROSE_SOFT, C_YELLOW]
	for i in amount:
		var ang := _rng.randf_range(-PI * 0.94, -PI * 0.06)
		var spd := _rng.randf_range(75.0, 225.0) * strength
		_particles.append({
			"pos": pos + Vector2(_rng.randf_range(-6.0, 6.0), _rng.randf_range(-4.0, 4.0)),
			"vel": Vector2(cos(ang), sin(ang)) * spd,
			"age": 0.0,
			"life": _rng.randf_range(0.42, 0.74),
			"size": float(_rng.randi_range(5, 10)),
			"color": palette[_rng.randi_range(0, palette.size() - 1)],
		})
	queue_redraw()


func clear_all() -> void:
	_hover_on = false
	_hover_alpha = 0.0
	_hover_pop = 0.0
	_hover_label = ""
	_hover_sub = ""
	_hover_side_right = false
	_hover_rect = Rect2()
	_hold_on = false
	_hold_progress = 0.0
	_particles.clear()
	_callouts.clear()
	queue_redraw()


func set_hold(rect: Rect2, progress: float) -> void:
	_hold_on = true
	_hold_rect = rect
	_hold_progress = clampf(progress, 0.0, 1.0)
	queue_redraw()


func clear_hold() -> void:
	if not _hold_on:
		return
	_hold_on = false
	_hold_progress = 0.0
	queue_redraw()


func hover_visible() -> bool:
	return _hover_alpha > 0.01 and _hover_label != ""


func callout_count() -> int:
	return _callouts.size()


func particle_count() -> int:
	return _particles.size()


# =====================================================================
# 动画
# =====================================================================
func _process(delta: float) -> void:
	_clock += delta
	var hover_was_visible := _hover_alpha > 0.0
	_hover_alpha = move_toward(_hover_alpha, 1.0 if _hover_on else 0.0, delta / HOVER_FADE)
	_hover_pop = move_toward(_hover_pop, 0.0, delta / 0.24)
	# r16 修复：淡出的最后一帧（alpha 刚好归 0）也要再重绘一次，否则会残留上一帧半透明的标签
	var active := hover_was_visible or _hover_alpha > 0.0 or _hover_on or _hold_on or not _particles.is_empty() or not _callouts.is_empty()
	for i in range(_particles.size() - 1, -1, -1):
		var p: Dictionary = _particles[i]
		p["age"] = float(p.age) + delta
		if float(p.age) >= float(p.life):
			_particles.remove_at(i)
			continue
		var vel: Vector2 = p.vel
		vel.y += 430.0 * delta
		vel *= maxf(0.0, 1.0 - 1.4 * delta)
		p["vel"] = vel
		p["pos"] = (p.pos as Vector2) + vel * delta
	for i in range(_callouts.size() - 1, -1, -1):
		var c: Dictionary = _callouts[i]
		c["age"] = float(c.age) + delta
		if float(c.age) >= float(c.life):
			_callouts.remove_at(i)
	if active:
		queue_redraw()


# =====================================================================
# 绘制
# =====================================================================
func _draw() -> void:
	if _hover_alpha > 0.01 and _hover_rect.size.x > 1.0:
		_draw_hover_brackets(_hover_alpha)
	if _hold_on:
		_draw_hold()
	_draw_particles()
	_draw_callouts()
	if _hover_alpha > 0.01 and _hover_rect.size.x > 1.0 and _hover_label != "" and _callouts.is_empty():
		_draw_hover_tooltip(_hover_alpha)


func _draw_hover_brackets(alpha: float) -> void:
	var pop := _ease_out_cubic(_hover_pop)
	var grow := CORNER_OFFSET + 5.0 * pop
	var r := _hover_rect.grow(grow)
	r.position.x = roundf(r.position.x)
	r.position.y = roundf(r.position.y)
	r.size.x = roundf(r.size.x)
	r.size.y = roundf(r.size.y)
	# 角标限制在画面内（抽屉贴底 / 天线贴顶时也能看到完整四角）
	r = r.intersection(Rect2(Vector2(6, 6), Vector2(maxf(0.0, size.x - 12.0), maxf(0.0, size.y - 12.0))))
	if r.size.x < 2.0 or r.size.y < 2.0:
		return
	var x0 := r.position.x
	var y0 := r.position.y
	var x1 := r.end.x
	var y1 := r.end.y
	var a := clampf(alpha, 0.0, 1.0)
	# 玫粉硬投影 + 墨色角标（往右下偏 3px）
	var offs: Array[Vector2] = [Vector2(3, 3), Vector2.ZERO]
	for off in offs:
		var is_shadow: bool = off != Vector2.ZERO
		var col: Color = _hover_accent if is_shadow else C_INK
		var ca: float = 0.92 * a if is_shadow else a
		var ox := off.x
		var oy := off.y
		_draw_corner(x0 + ox, y0 + oy, x1 + ox, y1 + oy, true, true, col, ca)
		_draw_corner(x0 + ox, y0 + oy, x1 + ox, y1 + oy, false, true, col, ca)
		_draw_corner(x0 + ox, y0 + oy, x1 + ox, y1 + oy, true, false, col, ca)
		_draw_corner(x0 + ox, y0 + oy, x1 + ox, y1 + oy, false, false, col, ca)
	# 四条边中点的小方块，轻轻呼吸
	var pulse := 0.65 + 0.35 * sin(_clock * 5.5)
	var mids := [Vector2((x0 + x1) * 0.5, y0), Vector2((x0 + x1) * 0.5, y1), Vector2(x0, (y0 + y1) * 0.5), Vector2(x1, (y0 + y1) * 0.5)]
	for m in mids:
		var mp: Vector2 = m
		draw_rect(Rect2(roundf(mp.x) - 4.0, roundf(mp.y) - 4.0, 8.0, 8.0), Color(_hover_accent, 0.95 * a * pulse))
		draw_rect(Rect2(roundf(mp.x) - 2.0, roundf(mp.y) - 2.0, 4.0, 4.0), Color(C_CREAM, a))


func _draw_corner(x0: float, y0: float, x1: float, y1: float, left: bool, top: bool, col: Color, alpha: float) -> void:
	var c := CORNER_LEN + 4.0 * _ease_out_cubic(_hover_pop)
	var t := CORNER_THICK
	var hx := x0 if left else x1 - c
	var hy := y0 if top else y1 - t
	draw_rect(Rect2(hx, hy, c, t), Color(col, alpha))
	var vx := x0 if left else x1 - t
	var vy := y0 if top else y1 - c
	draw_rect(Rect2(vx, vy, t, c), Color(col, alpha))


func _draw_hover_tooltip(alpha: float) -> void:
	var label_size := _font_bold.get_string_size(_hover_label, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 20)
	var sub_w := 0.0
	if _hover_sub != "":
		sub_w = _font_reg.get_string_size(_hover_sub, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14).x
	var total_w := 14.0 + label_size.x + 16.0
	if sub_w > 0.0:
		total_w += 17.0 + sub_w
	var h := 38.0
	var max_x := maxf(12.0, size.x - total_w - 12.0)
	var tx := clampf(_hover_rect.get_center().x - total_w * 0.5, 12.0, max_x)
	var ty := _hover_rect.position.y - h - 16.0
	var placed_below := false
	var placed_side := false
	# 电视右侧的旋钮 / 开关：胶囊放到物件右边，避免盖住电视画面
	if _hover_side_right:
		var sx := _hover_rect.end.x + 18.0
		if sx + total_w <= size.x - 12.0:
			tx = sx
			ty = clampf(_hover_rect.get_center().y - h * 0.5, 82.0, maxf(82.0, size.y - h - 12.0))
			placed_side = true
	if not placed_side:
		if ty < 82.0:
			ty = _hover_rect.end.y + 16.0
			placed_below = true
		if ty + h > size.y - 12.0:
			ty = _hover_rect.position.y - h - 16.0
			placed_below = false
		ty = clampf(ty, 82.0, maxf(82.0, size.y - h - 12.0))
	var a := clampf(alpha, 0.0, 1.0)
	# 硬投影 + 墨底 + 左侧玫粉条
	draw_rect(Rect2(tx + 4.0, ty + 4.0, total_w, h), Color(_hover_accent, 0.95 * a))
	draw_rect(Rect2(tx, ty, total_w, h), Color(C_INK, 0.95 * a))
	draw_rect(Rect2(tx, ty, 6.0, h), Color(_hover_accent, a))
	var base_y := ty + 26.0
	draw_string(_font_bold, Vector2(tx + 14.0, base_y), _hover_label, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 20, Color(C_CREAM, a))
	if sub_w > 0.0:
		var div_x := roundf(tx + 14.0 + label_size.x + 8.0)
		draw_rect(Rect2(div_x, ty + 9.0, 2.0, h - 18.0), Color(C_CREAM, 0.26 * a))
		draw_string(_font_reg, Vector2(div_x + 10.0, base_y - 1.0), _hover_sub, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14, Color(C_ROSE_SOFT, a))
	# 指向物件的小像素点（上 / 下 / 左），让胶囊和物件连起来
	var ax := clampf(_hover_rect.get_center().x, tx + 18.0, tx + total_w - 18.0)
	var ay := clampf(_hover_rect.get_center().y, ty + 8.0, ty + h - 8.0)
	if placed_side:
		for i in 3:
			draw_rect(Rect2(tx - 6.0 - i * 5.0, roundf(ay) - 2.0, 4.0, 4.0), Color(C_INK, a))
	elif placed_below:
		for i in 3:
			draw_rect(Rect2(roundf(ax) - 2.0 + i * 2.0, ty - 6.0 - i * 5.0, 4.0, 4.0), Color(C_INK, a))
	else:
		for i in 3:
			draw_rect(Rect2(roundf(ax) - 2.0 + i * 2.0, ty + h + 2.0 + i * 5.0, 4.0, 4.0), Color(C_INK, a))


func _draw_callouts() -> void:
	for c in _callouts:
		var life := float(c.life)
		var q := clampf(float(c.age) / life, 0.0, 1.0)
		var a := minf(1.0, q / 0.12) * (1.0 - smoothstep(0.68, 1.0, q))
		if a <= 0.01:
			continue
		var text := String(c.text)
		var accent: Color = c.accent
		var ts := _font_bold.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 19)
		var w := ts.x + 30.0
		var h := 34.0
		var p: Vector2 = c.pos
		var yoff := -24.0 * _ease_out_cubic(q) - 4.0 * q
		var px := clampf(p.x - w * 0.5, 10.0, maxf(10.0, size.x - w - 10.0))
		var py := clampf(p.y - 42.0 + yoff, 12.0, maxf(12.0, size.y - h - 12.0))
		draw_rect(Rect2(px + 3.0, py + 4.0, w, h), Color(accent, 0.92 * a))
		draw_rect(Rect2(px, py, w, h), Color(C_INK, 0.95 * a))
		draw_rect(Rect2(px, py, 5.0, h), Color(accent, a))
		draw_string(_font_bold, Vector2(px + 16.0, py + 24.0), text, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 19, Color(C_CREAM, a))


func _draw_hold() -> void:
	var c := _hold_rect.get_center()
	c.x = clampf(c.x, 40.0, size.x - 40.0)
	c.y = clampf(c.y, 96.0, size.y - 44.0)
	var r := 24.0
	# 底环（墨）+ 进度弧（玫粉 → 奶黄）
	draw_arc(c, r, 0.0, TAU, 32, Color(C_INK, 0.72), 6.0, false)
	if _hold_progress > 0.001:
		var pc := C_ROSE.lerp(C_YELLOW, clampf((_hold_progress - 0.6) / 0.4, 0.0, 1.0))
		draw_arc(c, r, -PI * 0.5, -PI * 0.5 + TAU * _hold_progress, 32, pc, 6.0, true)
	draw_rect(Rect2(roundf(c.x) - 5.0, roundf(c.y) - 5.0, 10.0, 10.0), Color(C_CREAM, 0.95))
	# 小提示牌：按住拖动
	var text := "按住拖动…" if _hold_progress < 0.99 else "可以拿起来啦"
	var tw_text := _font_bold.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14).x
	var w: float = tw_text + 20.0
	var px := clampf(c.x - w * 0.5, 8.0, maxf(8.0, size.x - w - 8.0))
	var py := c.y + r + 10.0
	draw_rect(Rect2(px + 3.0, py + 3.0, w, 26.0), Color(C_ROSE, 0.9))
	draw_rect(Rect2(px, py, w, 26.0), Color(C_INK, 0.94))
	draw_string(_font_bold, Vector2(px + 10.0, py + 18.0), text, HORIZONTAL_ALIGNMENT_LEFT, -1.0, 14, Color(C_CREAM))


func _draw_particles() -> void:
	for p in _particles:
		var q := clampf(float(p.age) / float(p.life), 0.0, 1.0)
		var a := 1.0 - smoothstep(0.55, 1.0, q)
		var s := float(p.size) * (1.0 - 0.45 * q)
		var pos: Vector2 = p.pos
		var col: Color = p.color
		draw_rect(Rect2(roundf(pos.x - s * 0.5), roundf(pos.y - s * 0.5), s, s), Color(col, a))


func _ease_out_cubic(x: float) -> float:
	var c := clampf(x, 0.0, 1.0)
	return 1.0 - pow(1.0 - c, 3.0)