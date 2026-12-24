extends Control
## r16 试玩场 HUD：左上角 76×52 的「Esc 暂停键帽」（20×14 像素图标，3×5 像素字 ESC）
## + 底部提示条「按住 Alt 显示鼠标 · 点左上角 ESC 暂停」。
## 平时整体 alpha 0.88；按住 Alt 放开鼠标时 1.0，键帽描边加粗并在悬停时提亮底色。
## 由 试玩场.gd 在运行时创建并驱动 set_alt() / set_hover()；鼠标事件不拦截（MOUSE_FILTER_IGNORE）。

const INK := Color("#26232D")
const PAPER := Color("#FAF1E2")
const PAPER_HOVER := Color("#FBF0DA")
const TIP_COL := Color(1.0, 0.96, 0.9, 0.82)
const SHADOW_COL := Color(0.06, 0.05, 0.08, 0.92)

const ESC_RECT := Rect2(24.0, 22.0, 76.0, 52.0)

var alt_held := false
var hover := false
var _font: Font


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_font = SystemFont.new()
	(_font as SystemFont).font_names = PackedStringArray(["Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC"])
	(_font as SystemFont).font_weight = 700
	modulate = Color(1, 1, 1, 0.88)


func set_alt(v: bool) -> void:
	if alt_held == v:
		return
	alt_held = v
	modulate = Color(1, 1, 1, 1.0 if alt_held else 0.88)
	queue_redraw()


func set_hover(v: bool) -> void:
	if hover == v:
		return
	hover = v
	queue_redraw()


func _draw() -> void:
	# —— 左上角 ESC 按钮底：阴影 + 奶白底 + 墨边（悬停时底色提亮、边框加粗到 5px）——
	var r := ESC_RECT
	draw_rect(Rect2(r.position.x + 3.0, r.position.y + 5.0, r.size.x, r.size.y), Color(0.149, 0.137, 0.176, 0.28))
	draw_rect(r, PAPER_HOVER if hover else PAPER)
	draw_rect(r, INK, false, 5.0 if hover else 3.0)

	# —— 键帽像素图 20×14：等比缩放居中 ——
	var kw := r.size.x - 16.0
	var kh := r.size.y - 12.0
	var s := minf(kw / 20.0, kh / 14.0)
	var ox := roundf(r.position.x + 8.0 + (kw - 20.0 * s) * 0.5)
	var oy := roundf(r.position.y + 6.0 + (kh - 14.0 * s) * 0.5)
	# 键帽切角（描边墨色）
	_draw_px(ox, oy, s, 2, 0, 16, 1, INK)
	_draw_px(ox, oy, s, 1, 1, 18, 12, INK)
	_draw_px(ox, oy, s, 0, 2, 20, 9, INK)
	_draw_px(ox, oy, s, 2, 13, 16, 1, INK)
	# 键面（奶白）
	_draw_px(ox, oy, s, 2, 2, 16, 8, Color("#FFF6E8"))
	# 3×5 像素字：E / S / C（每字 3 列宽 + 1 列字距）
	_draw_pixel_letter(ox, oy, s, 4, 4, ["111", "100", "110", "100", "111"], INK)
	_draw_pixel_letter(ox, oy, s, 8, 4, ["111", "100", "111", "001", "111"], INK)
	_draw_pixel_letter(ox, oy, s, 12, 4, ["111", "100", "100", "100", "111"], INK)

	# —— 底部提示 ——
	var tip := "按住 Alt 显示鼠标 · 点左上角 ESC 暂停"
	var fs := 14
	var tw := _font.get_string_size(tip, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var tx := roundf((size.x - tw) * 0.5)
	var ty := size.y - 16.0
	draw_string(_font, Vector2(tx + 1.0, ty + 1.0), tip, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, SHADOW_COL)
	draw_string(_font, Vector2(tx, ty), tip, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, TIP_COL)


func _draw_px(ox: float, oy: float, s: float, gx: int, gy: int, gw: int, gh: int, col: Color) -> void:
	draw_rect(Rect2(ox + float(gx) * s, oy + float(gy) * s, float(gw) * s + 0.5, float(gh) * s + 0.5), col)


func _draw_pixel_letter(ox: float, oy: float, s: float, sx: int, sy: int, rows: Array, col: Color) -> void:
	for ry in rows.size():
		var row := String(rows[ry])
		for cx in row.length():
			if row[cx] == "1":
				_draw_px(ox, oy, s, sx + cx, sy + ry, 1, 1, col)