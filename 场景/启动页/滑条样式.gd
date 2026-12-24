extends RefCounted
## Mute · 音量滑条共享样式（启动页设置面板的烘焙节点 & 试玩场运行时设置页共用）
## ------------------------------------------------------------------
## 一个像素风 HSlider：墨边稿纸槽 + 玫粉已填充段 + 方块滑块（稿纸面 / 墨边 / 玫粉芯）。
## 滑条不在这里连信号，只负责外观；调用方自己接 value_changed / drag_ended。
##   var 滑条样式 := preload("res://场景/启动页/滑条样式.gd")
##   HSlider s := HSlider.new(); 滑条样式.apply(s)

const C_PAPER := Color("#FAF1E2")
const C_CREAM := Color("#FFF6E8")
const C_INK := Color("#26232D")
const C_ROSE := Color("#C2427E")
const C_ROSE_SOFT := Color("#E0609A")
const C_TRACK := Color("#EADBC6")

static var _grabber: ImageTexture
static var _grabber_hi: ImageTexture


static func _make_grabber(body: Color, band: Color) -> ImageTexture:
	# 22×30 像素方块：外圈墨边 3 px、内里稿纸面、中央 6 px 玫粉芯（无抗锯齿，和体素平涂一致）
	var img := Image.create(22, 30, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	img.fill_rect(Rect2i(1, 1, 20, 28), C_INK)
	img.fill_rect(Rect2i(4, 4, 14, 22), body)
	img.fill_rect(Rect2i(8, 8, 6, 14), band)
	return ImageTexture.create_from_image(img)


static func apply(s: HSlider) -> void:
	if s == null:
		return
	s.min_value = 0.0
	s.max_value = 1.0
	s.step = 0.01
	s.focus_mode = Control.FOCUS_ALL
	s.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	s.custom_minimum_size = Vector2(200.0, 34.0)
	s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	s.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var track := StyleBoxFlat.new()
	track.bg_color = C_TRACK
	track.border_color = C_INK
	track.set_border_width_all(2)
	track.content_margin_top = 5.0
	track.content_margin_bottom = 5.0
	var fill := StyleBoxFlat.new()
	fill.bg_color = C_ROSE
	fill.border_color = C_INK
	fill.set_border_width_all(2)
	fill.content_margin_top = 5.0
	fill.content_margin_bottom = 5.0
	var fill_hi := fill.duplicate() as StyleBoxFlat
	fill_hi.bg_color = C_ROSE_SOFT
	s.add_theme_stylebox_override("slider", track)
	s.add_theme_stylebox_override("grabber_area", fill)
	s.add_theme_stylebox_override("grabber_area_highlight", fill_hi)
	if _grabber == null:
		_grabber = _make_grabber(C_PAPER, C_ROSE)
		_grabber_hi = _make_grabber(C_CREAM, C_ROSE_SOFT)
	s.add_theme_icon_override("grabber", _grabber)
	s.add_theme_icon_override("grabber_highlight", _grabber_hi)
	s.add_theme_icon_override("grabber_disabled", _grabber)