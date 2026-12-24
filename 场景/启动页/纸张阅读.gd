extends Control
## 纸张阅读浮层：点开垃圾桶里捡出来的纸团后，把皱巴巴的纸展开成一张能读的纸。
## 三种纸：白稿纸（投稿原稿）/ 粉色横线便签 / 蓝色审稿单。点任意处或按 Esc 合上。
## 全程序化绘制（纸纹、折痕、胶带、批注、印章），不依赖贴图。

signal closed

const PAPER_W := 720.0
const PAPER_H := 540.0
const FIT_W := 760.0
const FIT_H := 600.0

var PAPERS := [
	{
		"kind": "grid", "item": "纸团_1", "name": "白稿纸",
		"paper": "#FBF4E6", "line": "#D99BAE", "ink": "#2B2731",
		"tag": "《未刊载》投稿原稿 · 第七稿",
		"title": "走廊尽头的窗",
		"byline": "高三(4)班  林晚",
		"lines": [
			"那扇窗总是比别的窗亮得早一点。",
			"早自习的朗读声漫过去的时候，",
			"它就安安静静地把一小块天光，",
			"放在我的课桌上。",
			"我想，总有一天要写一写它。",
		],
		"extra": "——写于晚自习第三节，窗外有风",
		"note": "开头太慢，但第三行很好。\n改一改再投！—— 编辑 周",
		"stamp": "退 修",
		"stamp_sub": "未刊载编辑部",
		"fold": "h",
	},
	{
		"kind": "note", "item": "纸团_2", "name": "粉色便签",
		"paper": "#FCE9F0", "line": "#E8B7CB", "ink": "#3A2B36",
		"tag": "便利贴 · 本来贴在冰箱上",
		"title": "给明天的自己",
		"byline": "",
		"lines": [
			"□ 把稿子投进《未刊载》的投稿箱",
			"□ 去三楼把走廊的窗关上，要下雨了",
			"□ 给窗台上的小花浇水",
			"□ 别又偷偷看隔壁班了（划掉）",
			"□ 记得买草莓牛奶！",
		],
		"extra": "—— 记得，别再忘了。",
		"note": "这一条最重要！",
		"stamp": "已 读",
		"stamp_sub": "明天的你",
		"fold": "h",
	},
	{
		"kind": "form", "item": "纸团_3", "name": "审稿单",
		"paper": "#EEF6FB", "line": "#B9D4E6", "ink": "#26303B",
		"tag": "《未刊载》第 1 期 · 审稿单",
		"title": "审 稿 单",
		"byline": "来稿：《山海纪行》观后感 · 高二(1)班 许澈",
		"lines": [
			"初审意见：",
			"　　写得很认真，山和海都写到了，",
			"只是窗外的天气好像比稿子还精彩。",
			"　　建议：留用，排在第八页。",
			"编辑部批注：别忘了给作者回信！",
		],
		"extra": "审稿人：周    日期：十一月十九日",
		"note": "留用！",
		"stamp": "留 用",
		"stamp_sub": "未刊载编辑部",
		"fold": "none",
	},
]

var _font_hand: SystemFont
var _font_bold: SystemFont
var _font_print: SystemFont
var _idx := -1
var _anim := 0.0
var _target := 0.0
var paper_open := false


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP
	_font_hand = _mk_font(["KaiTi", "楷体", "STKaiti", "Microsoft YaHei"])
	_font_bold = _mk_font(["Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC"])
	_font_bold.font_weight = 700
	_font_print = _mk_font(["Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC"])
	visible = false
	set_process(false)


func _mk_font(names: Array) -> SystemFont:
	var f := SystemFont.new()
	f.font_names = PackedStringArray(names)
	return f


func open_paper(idx: int) -> void:
	if idx < 0 or idx >= PAPERS.size():
		return
	_idx = idx
	paper_open = true
	_anim = 0.0
	_target = 1.0
	visible = true
	mouse_filter = Control.MOUSE_FILTER_STOP
	set_process(true)
	queue_redraw()


func close_paper() -> void:
	if not paper_open:
		return
	paper_open = false
	_target = 0.0
	set_process(true)


func close_instant() -> void:
	## 立即合上并隐藏（重置桌面 / 自检用，不播动画）
	var was := _idx >= 0 or visible
	paper_open = false
	_target = 0.0
	_anim = 0.0
	_idx = -1
	visible = false
	set_process(false)
	if was:
		closed.emit()


func _process(delta: float) -> void:
	_anim = move_toward(_anim, _target, delta / 0.22)
	queue_redraw()
	if _anim <= 0.0 and _target <= 0.0:
		visible = false
		set_process(false)
		closed.emit()


func _geometry() -> Dictionary:
	var s := minf((size.x - 120.0) / FIT_W, (size.y - 60.0) / FIT_H)
	s = clampf(s, 0.5, 1.6)
	var ox := (size.x - PAPER_W * s) * 0.5
	var oy := (size.y - PAPER_H * s) * 0.5
	return {"s": s, "ox": ox, "oy": oy}


func _draw() -> void:
	if _idx < 0:
		return
	var P: Dictionary = PAPERS[_idx]
	var a := clampf(_anim, 0.0, 1.0)
	var ease_a := 1.0 - pow(1.0 - a, 3.0)
	# 背后压暗
	draw_rect(Rect2(0, 0, size.x, size.y), Color(0.09, 0.07, 0.11, 0.58 * a))
	var g := _geometry()
	var s: float = g["s"] * (0.92 + 0.08 * ease_a)
	var center := Vector2(size.x * 0.5, size.y * 0.5)
	var origin := center - Vector2(PAPER_W, PAPER_H) * s * 0.5 + Vector2(0, (1.0 - ease_a) * 16.0)
	var rot := deg_to_rad(-1.6 * (1.0 - ease_a))
	var paper_col := Color(P["paper"], a)
	# 投影
	draw_set_transform(center + Vector2(6, 14), 0.0, Vector2.ONE)
	draw_colored_polygon(PackedVector2Array([Vector2(-PAPER_W, -PAPER_H) * s * 0.5, Vector2(PAPER_W, -PAPER_H) * s * 0.5, Vector2(PAPER_W, PAPER_H) * s * 0.5, Vector2(-PAPER_W, PAPER_H) * s * 0.5]), Color(0.05, 0.03, 0.06, 0.30 * a))
	# 纸张主体
	draw_set_transform(origin + Vector2(PAPER_W, PAPER_H) * s * 0.5, rot, Vector2(s, s))
	var half := Vector2(PAPER_W, PAPER_H) * 0.5
	var quad := PackedVector2Array([Vector2(-half.x, -half.y), Vector2(half.x, -half.y), Vector2(half.x, half.y), Vector2(-half.x, half.y)])
	draw_colored_polygon(quad, paper_col)
	# 纸边：略深的描边 + 内侧高光
	draw_polyline(PackedVector2Array([Vector2(-half.x, -half.y), Vector2(half.x, -half.y), Vector2(half.x, half.y), Vector2(-half.x, half.y), Vector2(-half.x, -half.y)]), Color(0.45, 0.32, 0.26, 0.35 * a), 2.0)
	draw_line(Vector2(-half.x + 6, -half.y + 6), Vector2(half.x - 6, -half.y + 6), Color(1, 1, 1, 0.5 * a), 3.0)
	# 四角胶带（把撕破的地方粘起来了）
	for tp in [Vector2(-half.x + 26, -half.y + 4), Vector2(half.x - 26, -half.y + 2), Vector2(-half.x + 18, half.y - 4), Vector2(half.x - 22, half.y - 6)]:
		draw_set_transform(origin + (tp + half) * s, rot + deg_to_rad(38.0 if tp.x < 0 else -38.0), Vector2(s, s))
		draw_rect(Rect2(-30, -11, 60, 22), Color(1.0, 0.89, 0.55, 0.62 * a))
		draw_rect(Rect2(-30, -11, 60, 3), Color(1, 1, 1, 0.3 * a))
	draw_set_transform(origin + Vector2(PAPER_W, PAPER_H) * s * 0.5, rot, Vector2(s, s))
	# 折痕 / 揉皱的痕迹
	var fold: String = P["fold"]
	if fold == "h":
		draw_rect(Rect2(-half.x, -3, PAPER_W, 6), Color(0, 0, 0, 0.055 * a))
		draw_rect(Rect2(-half.x, 3, PAPER_W, 2), Color(1, 1, 1, 0.5 * a))
	draw_line(Vector2(0, -half.y), Vector2(0, half.y), Color(0, 0, 0, 0.05 * a), 5.0)
	draw_line(Vector2(3, -half.y), Vector2(3, half.y), Color(1, 1, 1, 0.4 * a), 2.0)
	_draw_wrinkle(Vector2(-half.x + 60, half.y - 150), Vector2(150, 96), deg_to_rad(-24.0), a)
	_draw_wrinkle(Vector2(half.x - 210, -half.y + 70), Vector2(150, 100), deg_to_rad(20.0), a)
	_draw_wrinkle(Vector2(half.x - 130, half.y - 110), Vector2(120, 80), deg_to_rad(-34.0), a)
	# 内容
	match P["kind"]:
		"grid":
			_draw_grid_paper(P, a, half)
		"note":
			_draw_note_paper(P, a, half)
		_:
			_draw_form_paper(P, a, half)
	# 底部提示（画在纸下方，不随纸旋转）
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	var hint := "点任意处 / Esc 合上"
	var tw := _font_print.get_string_size(hint, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x
	var hy := size.y - 26.0
	draw_rect(Rect2(center.x - tw * 0.5 - 16, hy - 18, tw + 32, 28), Color(0.10, 0.09, 0.14, 0.66 * a))
	draw_string(_font_print, Vector2(center.x - tw * 0.5, hy + 1), hint, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color(1.0, 0.96, 0.9, a))


func _draw_wrinkle(center: Vector2, sz: Vector2, ang: float, a: float) -> void:
	draw_set_transform(center, ang, Vector2.ONE)
	draw_colored_polygon(PackedVector2Array([Vector2(0, -sz.y * 0.5), Vector2(sz.x * 0.5, 0), Vector2(0, sz.y * 0.5)]), Color(0, 0, 0, 0.045 * a))
	draw_colored_polygon(PackedVector2Array([Vector2(0, -sz.y * 0.5), Vector2(-sz.x * 0.5, 0), Vector2(0, sz.y * 0.5)]), Color(1, 1, 1, 0.22 * a))
	draw_line(Vector2(0, -sz.y * 0.5), Vector2(0, sz.y * 0.5), Color(0, 0, 0, 0.06 * a), 1.5)
	# 恢复纸张坐标系
	var P: Dictionary = PAPERS[_idx]
	var g := _geometry()
	var s: float = g["s"] * (0.92 + 0.08 * (1.0 - pow(1.0 - clampf(_anim, 0.0, 1.0), 3.0)))
	var origin := Vector2(size.x * 0.5, size.y * 0.5) - Vector2(PAPER_W, PAPER_H) * s * 0.5 + Vector2(0, (1.0 - (1.0 - pow(1.0 - clampf(_anim, 0.0, 1.0), 3.0))) * 16.0)
	draw_set_transform(origin + Vector2(PAPER_W, PAPER_H) * s * 0.5, deg_to_rad(-1.6 * (1.0 - (1.0 - pow(1.0 - clampf(_anim, 0.0, 1.0), 3.0)))), Vector2(s, s))


func _draw_grid_paper(P: Dictionary, a: float, half: Vector2) -> void:
	# 稿纸格子
	var gx0 := -half.x + 52.0
	var gy0 := -half.y + 128.0
	var cols := 20
	var rows := 14
	var cw := (PAPER_W - 104.0) / float(cols)
	var ch := (PAPER_H - 128.0 - 34.0) / float(rows)
	var line_col := Color(P["line"], 0.5 * a)
	for c in cols + 1:
		draw_line(Vector2(gx0 + float(c) * cw, gy0), Vector2(gx0 + float(c) * cw, gy0 + rows * ch), line_col, 1.2)
	for r in rows + 1:
		draw_line(Vector2(gx0, gy0 + float(r) * ch), Vector2(gx0 + cols * cw, gy0 + float(r) * ch), line_col, 1.2)
	# 页眉
	draw_string(_font_print, Vector2(-half.x + 52, -half.y + 44), P["tag"], HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Color(0.62, 0.38, 0.46, a))
	draw_line(Vector2(-half.x + 52, -half.y + 56), Vector2(half.x - 52, -half.y + 56), Color(0.62, 0.38, 0.46, 0.5 * a), 2.0)
	draw_string(_font_hand, Vector2(-half.x + 52, -half.y + 108), P["title"], HORIZONTAL_ALIGNMENT_LEFT, -1, 40, Color(P["ink"], a))
	draw_string(_font_print, Vector2(half.x - 250, -half.y + 106), P["byline"], HORIZONTAL_ALIGNMENT_LEFT, -1, 19, Color(0.28, 0.25, 0.3, a))
	# 正文（隔行书写，每字一格）
	var lines: Array = P["lines"]
	for li in lines.size():
		var txt: String = lines[li]
		var base_y := gy0 + float(li) * ch * 2.0 + ch * 0.98
		var indent := 2 if li == 0 else 0
		for ci in txt.length():
			var col := indent + ci
			if col >= cols:
				break
			var chpos := Vector2(gx0 + float(col) * cw + cw * 0.5, base_y)
			var chs := txt.substr(ci, 1)
			var cw2 := _font_hand.get_string_size(chs, HORIZONTAL_ALIGNMENT_LEFT, -1, 25).x
			draw_string(_font_hand, Vector2(chpos.x - cw2 * 0.5, chpos.y), chs, HORIZONTAL_ALIGNMENT_LEFT, -1, 25, Color(P["ink"], a))
	draw_string(_font_hand, Vector2(gx0 + 4.0 * cw, gy0 + 11.0 * ch + 22.0), P["extra"], HORIZONTAL_ALIGNMENT_LEFT, -1, 23, Color(P["ink"], a))
	# 编辑批注（玫红笔迹，斜着写）
	_draw_rotated_text(Vector2(half.x - 236, gy0 + 5.2 * ch), deg_to_rad(-7.0), P["note"], 22, Color(0.78, 0.22, 0.40, a), _font_hand, 32)
	# 印章
	_draw_stamp(Vector2(half.x - 150, -half.y + 146), deg_to_rad(12.0), P["stamp"], P["stamp_sub"], Color(0.85, 0.22, 0.36, 0.85 * a))


func _draw_note_paper(P: Dictionary, a: float, half: Vector2) -> void:
	# 便签：顶部粉色胶带 + 右上角折角
	draw_set_transform(Vector2(half.x, -half.y), deg_to_rad(45.0), Vector2.ONE)
	draw_colored_polygon(PackedVector2Array([Vector2(-26, -26), Vector2(26, -26), Vector2(26, 26)]), Color(0.84, 0.62, 0.72, 0.45 * a))
	_draw_reset_paper_transform()
	draw_string(_font_print, Vector2(-half.x + 58, -half.y + 48), P["tag"], HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Color(0.66, 0.36, 0.48, a))
	draw_string(_font_hand, Vector2(-half.x + 58, -half.y + 122), P["title"], HORIZONTAL_ALIGNMENT_LEFT, -1, 46, Color(0.72, 0.24, 0.42, a))
	draw_line(Vector2(-half.x + 58, -half.y + 144), Vector2(half.x - 58, -half.y + 144), Color(0.80, 0.45, 0.58, 0.6 * a), 2.0)
	# 横线
	var lines: Array = P["lines"]
	for r in 7:
		var ly := -half.y + 186.0 + float(r) * 44.0
		draw_line(Vector2(-half.x + 46, ly), Vector2(half.x - 46, ly), Color(P["line"], 0.75 * a), 1.5)
	for li in lines.size():
		var txt: String = lines[li]
		var by := -half.y + 186.0 + float(li) * 44.0 - 8.0
		draw_string(_font_hand, Vector2(-half.x + 64, by), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 27, Color(P["ink"], a))
		if li == 3:
			# 划掉的第四行
			draw_line(Vector2(-half.x + 82, by - 10), Vector2(-half.x + 82 + 360, by - 10), Color(0.78, 0.22, 0.4, 0.85 * a), 3.0)
		if li == 4:
			# 重点行：波浪线
			var xs := -half.x + 78.0
			for k in 22:
				var px := xs + float(k) * 12.0
				draw_line(Vector2(px, by + 8.0 + (2.0 if k % 2 == 0 else -2.0)), Vector2(px + 12.0, by + 8.0 + (-2.0 if k % 2 == 0 else 2.0)), Color(0.78, 0.22, 0.4, 0.85 * a), 2.5)
	draw_string(_font_hand, Vector2(-half.x + 70, -half.y + 186.0 + 6.0 * 44.0), P["extra"], HORIZONTAL_ALIGNMENT_LEFT, -1, 24, Color(P["ink"], a))
	# 右下角小爱心 + 批注
	var hc := Vector2(half.x - 78, half.y - 76)
	draw_circle(hc + Vector2(-8, -4), 11.0, Color(0.88, 0.34, 0.5, a))
	draw_circle(hc + Vector2(8, -4), 11.0, Color(0.88, 0.34, 0.5, a))
	draw_colored_polygon(PackedVector2Array([hc + Vector2(-18, 2), hc + Vector2(18, 2), hc + Vector2(0, 24)]), Color(0.88, 0.34, 0.5, a))
	_draw_rotated_text(Vector2(half.x - 340, half.y - 62), deg_to_rad(-5.0), P["note"], 27, Color(0.80, 0.24, 0.42, a), _font_hand, 32)
	_draw_stamp(Vector2(half.x - 150, -half.y + 84), deg_to_rad(-11.0), P["stamp"], P["stamp_sub"], Color(0.86, 0.30, 0.48, 0.8 * a))


func _draw_form_paper(P: Dictionary, a: float, half: Vector2) -> void:
	# 审稿单：表格抬头
	draw_rect(Rect2(-half.x + 52, -half.y + 34, PAPER_W - 104.0, 62.0), Color(0.24, 0.36, 0.48, a))
	draw_string(_font_bold, Vector2(-half.x + 72, -half.y + 74), P["tag"], HORIZONTAL_ALIGNMENT_LEFT, -1, 25, Color(0.96, 0.98, 1.0, a))
	draw_string(_font_print, Vector2(half.x - 196, -half.y + 72), "NO. 01", HORIZONTAL_ALIGNMENT_LEFT, -1, 19, Color(0.8, 0.9, 0.98, a))
	draw_string(_font_bold, Vector2(-half.x + 52, -half.y + 150), P["title"], HORIZONTAL_ALIGNMENT_LEFT, -1, 46, Color(0.16, 0.24, 0.34, a))
	draw_line(Vector2(-half.x + 52, -half.y + 166), Vector2(half.x - 52, -half.y + 166), Color(0.24, 0.36, 0.48, 0.8 * a), 3.0)
	draw_string(_font_print, Vector2(-half.x + 52, -half.y + 196), P["byline"], HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color(0.22, 0.3, 0.4, a))
	draw_line(Vector2(-half.x + 52, -half.y + 210), Vector2(half.x - 52, -half.y + 210), Color(P["line"], 0.9 * a), 1.5)
	# 横线 + 正文
	for r in 8:
		var ly := -half.y + 252.0 + float(r) * 42.0
		draw_line(Vector2(-half.x + 52, ly), Vector2(half.x - 52, ly), Color(P["line"], 0.8 * a), 1.5)
	var lines: Array = P["lines"]
	for li in lines.size():
		var txt: String = lines[li]
		var by := -half.y + 252.0 + float(li) * 42.0 - 9.0
		draw_string(_font_hand, Vector2(-half.x + 64, by), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 27, Color(P["ink"], a))
	draw_line(Vector2(-half.x + 52, -half.y + 252.0 + 5.0 * 42.0 + 6.0), Vector2(half.x - 52, -half.y + 252.0 + 5.0 * 42.0 + 6.0), Color(0.24, 0.36, 0.48, 0.6 * a), 1.5)
	draw_string(_font_print, Vector2(-half.x + 64, -half.y + 252.0 + 5.0 * 42.0 + 38.0), P["extra"], HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color(0.24, 0.32, 0.42, a))
	# 批注 + 印章
	_draw_rotated_text(Vector2(half.x - 214, -half.y + 238), deg_to_rad(-6.0), P["note"], 32, Color(0.84, 0.24, 0.42, a), _font_hand, 36)
	_draw_stamp(Vector2(half.x - 150, half.y - 150), deg_to_rad(-14.0), P["stamp"], P["stamp_sub"], Color(0.86, 0.22, 0.36, 0.86 * a))


func _draw_reset_paper_transform() -> void:
	var a := clampf(_anim, 0.0, 1.0)
	var ease_a := 1.0 - pow(1.0 - a, 3.0)
	var g := _geometry()
	var s: float = g["s"] * (0.92 + 0.08 * ease_a)
	var origin := Vector2(size.x * 0.5, size.y * 0.5) - Vector2(PAPER_W, PAPER_H) * s * 0.5 + Vector2(0, (1.0 - ease_a) * 16.0)
	draw_set_transform(origin + Vector2(PAPER_W, PAPER_H) * s * 0.5, deg_to_rad(-1.6 * (1.0 - ease_a)), Vector2(s, s))


func _draw_rotated_text(pos: Vector2, ang: float, text: String, fsize: int, col: Color, font: Font, line_gap: int) -> void:
	# pos 为纸张局部坐标；切到屏幕坐标后再叠加旋转
	var g := _geometry()
	var a := clampf(_anim, 0.0, 1.0)
	var ease_a := 1.0 - pow(1.0 - a, 3.0)
	var s: float = g["s"] * (0.92 + 0.08 * ease_a)
	var origin := Vector2(size.x * 0.5, size.y * 0.5) - Vector2(PAPER_W, PAPER_H) * s * 0.5 + Vector2(0, (1.0 - ease_a) * 16.0)
	var center := origin + Vector2(PAPER_W, PAPER_H) * s * 0.5
	var base_rot := deg_to_rad(-1.6 * (1.0 - ease_a))
	var world := center + pos.rotated(base_rot) * s
	draw_set_transform(world, base_rot + ang, Vector2(s, s))
	var arr := text.split("\n")
	for i in arr.size():
		draw_string(font, Vector2(0, float(i) * line_gap), arr[i], HORIZONTAL_ALIGNMENT_LEFT, -1, fsize, col)
	_draw_reset_paper_transform()


func _draw_stamp(pos: Vector2, ang: float, text: String, sub: String, col: Color) -> void:
	var g := _geometry()
	var a := clampf(_anim, 0.0, 1.0)
	var ease_a := 1.0 - pow(1.0 - a, 3.0)
	var s: float = g["s"] * (0.92 + 0.08 * ease_a)
	var origin := Vector2(size.x * 0.5, size.y * 0.5) - Vector2(PAPER_W, PAPER_H) * s * 0.5 + Vector2(0, (1.0 - ease_a) * 16.0)
	var center := origin + Vector2(PAPER_W, PAPER_H) * s * 0.5
	var base_rot := deg_to_rad(-1.6 * (1.0 - ease_a))
	var world := center + pos.rotated(base_rot) * s
	draw_set_transform(world, base_rot + ang, Vector2(s, s))
	var w := 132.0
	var h := 96.0
	draw_rect(Rect2(-w * 0.5, -h * 0.5, w, h), Color(col, col.a * 0.9), false, 5.0)
	draw_rect(Rect2(-w * 0.5 + 7, -h * 0.5 + 7, w - 14, h - 14), Color(col, col.a * 0.55), false, 2.0)
	var tw := _font_bold.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 40).x
	draw_string(_font_bold, Vector2(-tw * 0.5, 8), text, HORIZONTAL_ALIGNMENT_LEFT, -1, 40, col)
	var sw := _font_print.get_string_size(sub, HORIZONTAL_ALIGNMENT_LEFT, -1, 13).x
	draw_string(_font_print, Vector2(-sw * 0.5, 30), sub, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color(col, col.a * 0.9))
	_draw_reset_paper_transform()