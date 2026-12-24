extends Node3D
## Mute · 试玩场（无地板纯黑场景 + 空气墙边界 + 路人通模自由移动 + 暖墨夜色指数雾 + 手拎体素提灯 + 自动存档 + Esc 暂停界面）
## ------------------------------------------------------------------
## 挂在 `res://场景/内容/试玩场.tscn` 根节点。由启动页在「花屏 → 黑屏 → 相机推向黑屏」之后实例化为 `内容层`，
## 淡出演出遮罩后进入。
##   · 进入：读取自动存档（C:\Program Files\Mute\save\field.json，有则回到上次位置 / 朝向 / 视角），捕获鼠标
##   · 自动保存：在场景里每 3 秒存一次（位置 / 朝向 / 相机 yaw+pitch）；
##     打开 Esc 界面、返回登录界面、退出游戏、窗口直接关闭（_exit_tree 兜底）时各存一次
##   · Esc：打开 / 关闭「暂停层」（继续游戏 / 设置 / 退出游戏）；打开时冻结路人、放开鼠标
##   · 「设置」→ 暂停层内的 `设置页`（运行时搭建，r13 起整页全屏稿纸版式）：全屏开关、窗口分辨率（1280×720 / 1600×900 / 1920×1080 /
##     2560×1440）、五条独立音量滑条（音乐 / 环境 / 音效 / 电视底噪 / 界面，0~100% 连续可调，拖动即时生效，松手写入 user://settings.cfg）、
##     说明、返回
##   · 声音（音频/声音.gd 自动加载 Sound，动态取用 /root/Sound）：
##       - 进入试玩场：enter_field() 淡入场配乐 bgm_field + 六个点位的 3D 夜风 field_air_loop + 跟着提灯的 3D 火焰 lantern_loop
##       - 暂停层的设置页可分别拖「音乐 / 环境 / 音效 / 电视底噪 / 界面」五条滑条（_snd.set_*_volume(v, false) 连续生效，松手 save_audio_now）
##       - 界面音 ui_* 走「界面」总线：由声音总控在当前相机正前方 0.8 m 的 3D 声源播放（居中、跟随镜头）
##       - 打开暂停层：set_field_ducked(true) 把配乐与环境声压暗；关闭时恢复；离开场景 _exit_tree 调 leave_field()
##       - 界面音：打开 ui_open、关闭/返回 ui_close、进入二级页与选项切换 ui_click、开关切换 ui_toggle
##   · 「退出游戏」→ 暂停层内的 `退出确认` 弹窗（运行时搭建）：返回登录界面 / 退出到桌面 / 取消
##       - 返回登录界面 → 存档并 emit back_requested，启动页淡黑 → 释放试玩场 → 恢复书桌登录界面、电视重播开机
##       - 退出到桌面 → 存档后直接 quit
##   · 截图调试参数（写在 -- 之后）：--autowalk=<秒>  进入后自动按住 W 直走这么多秒（拍行走预览图用）
##                                  --open-menu       进入后直接打开 Esc 界面（拍暂停界面预览图用）
##                                  --open-settings   进入后打开 Esc → 设置页（拍设置页预览图用）
##                                  --open-exit       进入后打开 Esc → 退出确认（拍退出确认预览图用）
## ------------------------------------------------------------------

signal back_requested

const ProgressCache := preload("res://场景/启动页/进度缓存.gd")
const SliderStyle := preload("res://场景/启动页/滑条样式.gd")
const HudScript := preload("res://场景/内容/试玩场HUD.gd")
const SAVE_ID := "field"
const AUTOSAVE_INTERVAL := 3.0
const SETTINGS_PATH := "user://settings.cfg"
const RESOLUTIONS: Array[Vector2i] = [
	Vector2i(1280, 720),
	Vector2i(1600, 900),
	Vector2i(1920, 1080),
	Vector2i(2560, 1440),
]
const C_PAPER := Color("#FAF1E2")
const C_PAPER_LINE := Color("#E6D6C2")
const C_CREAM := Color("#FFF6E8")
const C_INK := Color("#26232D")
const C_INK_DEEP := Color("#3A3344")
const C_SUB_SOFT := Color("#9A8C98")
const C_ROSE_SOFT := Color("#F2A9C4")

@onready var _player: CharacterBody3D = $路人
@onready var _pause_layer: CanvasLayer = $暂停层
@onready var _menu_root: Control = $暂停层/暂停菜单
@onready var _btn_resume: Button = $暂停层/暂停菜单/居中/面板/内容/继续按钮
@onready var _btn_settings: Button = $暂停层/暂停菜单/居中/面板/内容/设置按钮
@onready var _btn_quit: Button = $暂停层/暂停菜单/居中/面板/内容/退出游戏按钮
@onready var _save_note: Label = $暂停层/暂停菜单/居中/面板/内容/保存说明

var _menu_open := false
var _back_sent := false
var _autosave_t := 0.0
var _last_save_ok := true
var _last_saved_at := ""
var _last_state: Dictionary = {}   # 每帧缓存的路人状态（_exit_tree 时子节点已先离树，不能再读 global_position）

# —— 暂停层里的两个二级页面（运行时搭建，挂在 暂停层 下）——
var _settings_page: Control
var _exit_page: Control
var _fs_btn: Button
var _res_opt: OptionButton
var _settings_note: Label
var _exit_btn_cancel: Button
var _exit_btn_desktop: Button
var _exit_btn_back: Button
var _music_slider: HSlider
var _amb_slider: HSlider
var _sfx_slider: HSlider
var _tv_slider: HSlider
var _ui_slider: HSlider
var _music_val: Label
var _amb_val: Label
var _sfx_val: Label
var _tv_val: Label
var _ui_val: Label
var _syncing_audio_ui := false
var _snd = null   # 声音总控（/root/Sound，autoload「Sound」）
var _settings_open := false
var _exit_open := false
var _pref_fullscreen := true
var _pref_res_idx := 0
var _persist_prefs := true

# —— r16：HUD（左上角 ESC 键帽 + 底部提示）与「按住 Alt 放开鼠标」——
var _hud_layer: CanvasLayer
var _hud: Control
var _mouse_capture := false
var _alt_held := false


func _ready() -> void:
	_back_sent = false
	_menu_open = false
	_pause_layer.visible = false
	_persist_prefs = not ("--selftest" in OS.get_cmdline_user_args())
	_snd = get_node_or_null("/root/Sound")
	_build_settings_page()
	_build_exit_page()
	_build_hud()
	if _snd != null:
		_snd.enter_field(1.6)
	_btn_resume.pressed.connect(_on_resume_pressed)
	_btn_settings.pressed.connect(_on_settings_pressed)
	_btn_quit.pressed.connect(_on_quit_pressed)
	_load_save()
	if _player != null and _player.is_inside_tree():
		_last_state = _player.call("get_state")
	_apply_mouse(true)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--autowalk="):
			_auto_walk(float(a.substr(11)))
		elif a == "--open-menu":
			_open_menu()
		elif a == "--open-settings":
			_open_menu()
			_on_settings_pressed()
		elif a == "--open-exit":
			_open_menu()
			_on_quit_pressed()


func _exit_tree() -> void:
	# 直接关窗口 / 场景被外部释放时兜底存一次（用缓存的状态，子节点此刻已先离树）
	if not _back_sent and not _last_state.is_empty():
		ProgressCache.write_save(SAVE_ID, _last_state)
	if _snd != null:
		_snd.leave_field(0.45)
	_alt_held = false
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _process(delta: float) -> void:
	_update_alt_and_hud()
	if _player == null:
		return
	if _player.is_inside_tree():
		_last_state = _player.call("get_state")
	if _menu_open or _back_sent:
		return
	_autosave_t += delta
	if _autosave_t >= AUTOSAVE_INTERVAL:
		_save_now(false)


# =====================================================================
# 自动存档（C:\Program Files\Mute\save\field.json）
# =====================================================================
func _load_save() -> void:
	if _player == null:
		return
	var data: Dictionary = ProgressCache.read_save(SAVE_ID)
	if data.is_empty():
		return
	var p: Variant = data.get("pos", null)
	if not (p is Array) or (p as Array).size() != 3:
		return
	var px := float(p[0])
	var py := float(p[1])
	var pz := float(p[2])
	if absf(px) > 400.0 or absf(pz) > 400.0 or py < -10.0 or py > 50.0:
		return
	var pos := Vector3(px, maxf(py, 0.0), pz)
	var rot := float(data.get("rot", PI))
	var yaw := float(data.get("cam_yaw", 0.0))
	var pitch := float(data.get("cam_pitch", 0.26))
	_player.call("apply_state", pos, rot, yaw, pitch)
	_last_saved_at = String(data.get("saved_at", ""))
	_refresh_save_note()


func _save_now(feedback: bool) -> bool:
	var st: Dictionary
	if _player != null and _player.is_inside_tree():
		st = _player.call("get_state")
		_last_state = st
	elif not _last_state.is_empty():
		st = _last_state
	else:
		return false
	var res: Dictionary = ProgressCache.write_save(SAVE_ID, st)
	_last_save_ok = bool(res.get("saved", false))
	_last_saved_at = String(res.get("saved_at", ""))
	_autosave_t = 0.0
	if feedback:
		_refresh_save_note()
	return _last_save_ok


func _refresh_save_note() -> void:
	if _save_note == null:
		return
	if not _last_save_ok:
		_save_note.text = "自动保存失败：无写入权限"
	elif _last_saved_at.length() >= 19:
		_save_note.text = "进度已自动保存 · " + _last_saved_at.substr(11, 8)
	elif _last_saved_at != "":
		_save_note.text = "进度已自动保存"
	else:
		_save_note.text = "进度自动保存"


# =====================================================================
# Esc 界面（暂停层）：主面板 / 设置页 / 退出确认
# =====================================================================
func _open_menu() -> void:
	if _menu_open or _back_sent:
		return
	_menu_open = true
	if _player != null:
		_player.call("set_frozen", true)
	if _alt_held or _mouse_capture:
		_alt_held = false
		if _player != null:
			_player.set("alt_mode", false)
	_save_now(true)   # 打开暂停界面时顺手存一次，保存说明里显示刚才的时间
	_pause_layer.visible = true
	_apply_mouse(false)
	_show_main_panel()
	if _snd != null:
		_snd.set_field_ducked(true)
		_snd.play_sfx("ui_open")


func _close_menu() -> void:
	if not _menu_open:
		return
	_menu_open = false
	_settings_open = false
	_exit_open = false
	_pause_layer.visible = false
	if _settings_page != null:
		_settings_page.visible = false
	if _exit_page != null:
		_exit_page.visible = false
	_menu_root.visible = true
	if _player != null:
		_player.call("set_frozen", false)
	if not _back_sent:
		_apply_mouse(true)
	if _snd != null:
		_snd.set_field_ducked(false)
		_snd.play_sfx("ui_close")


func _show_main_panel() -> void:
	_settings_open = false
	_exit_open = false
	if _settings_page != null:
		_settings_page.visible = false
	if _exit_page != null:
		_exit_page.visible = false
	_menu_root.visible = true
	_btn_resume.grab_focus.call_deferred()


func is_menu_open() -> bool:
	return _menu_open


func is_settings_open() -> bool:
	return _settings_open


func is_exit_dialog_open() -> bool:
	return _exit_open


func _on_resume_pressed() -> void:
	_close_menu()


# ---------------- 设置页 ----------------
func _on_settings_pressed() -> void:
	if _back_sent:
		return
	if _snd != null:
		_snd.play_sfx("ui_click")
	_load_prefs()
	_refresh_settings_ui()
	_settings_open = true
	_exit_open = false
	_menu_root.visible = false
	_exit_page.visible = false
	_settings_page.visible = true
	_fs_btn.grab_focus.call_deferred()


func _close_settings_page() -> void:
	if not _settings_open:
		return
	_settings_open = false
	_settings_page.visible = false
	_menu_root.visible = true
	_btn_settings.grab_focus.call_deferred()
	if _snd != null:
		_snd.play_sfx("ui_close")


# ---------------- 退出确认（返回登录界面 / 退出到桌面 / 取消） ----------------
func _on_quit_pressed() -> void:
	if _back_sent:
		return
	if _snd != null:
		_snd.play_sfx("ui_click")
	_exit_open = true
	_settings_open = false
	_menu_root.visible = false
	_settings_page.visible = false
	_exit_page.visible = true
	_exit_btn_back.grab_focus.call_deferred()


func _close_exit_page() -> void:
	if not _exit_open:
		return
	_exit_open = false
	_exit_page.visible = false
	_menu_root.visible = true
	_btn_quit.grab_focus.call_deferred()
	if _snd != null:
		_snd.play_sfx("ui_close")


func _on_back_pressed() -> void:
	if _back_sent:
		return
	if _snd != null:
		_snd.play_sfx("ui_close")
	if _player != null:
		_player.call("set_frozen", true)
	_save_now(false)
	_menu_open = false
	_settings_open = false
	_exit_open = false
	_pause_layer.visible = false
	_back_sent = true
	_apply_mouse(false)
	back_requested.emit()


func _on_quit_desktop_pressed() -> void:
	if _back_sent:
		return
	if _snd != null:
		_snd.play_sfx("ui_close")
	if _player != null:
		_player.call("set_frozen", true)
	_save_now(false)
	_back_sent = true
	_apply_mouse(false)
	get_tree().quit()


## 兼容旧入口（启动页自检 / 外部调用）：等同于在退出确认里按「返回登录界面」
func request_back() -> void:
	_on_back_pressed()


# =====================================================================
# 显示偏好（与启动页共用 user://settings.cfg 的 [display] 段；即时生效）
# =====================================================================
func _is_fullscreen() -> bool:
	var mode := DisplayServer.window_get_mode()
	return mode == DisplayServer.WINDOW_MODE_FULLSCREEN or mode == DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN


func _load_prefs() -> void:
	_pref_fullscreen = _is_fullscreen()
	_pref_res_idx = 0
	# 自检不读用户配置：始终从「全屏 / 1280×720」默认值开始（与启动页自检一致，结果不受本机 user://settings.cfg 影响）
	if not _persist_prefs:
		_pref_fullscreen = true
		_pref_res_idx = 0
		return
	var cfg := ConfigFile.new()
	if cfg.load(SETTINGS_PATH) != OK:
		return
	_pref_fullscreen = bool(cfg.get_value("display", "fullscreen", _pref_fullscreen))
	var raw: Variant = cfg.get_value("display", "window_size", Vector2i(1280, 720))
	if raw is Vector2i:
		for i in RESOLUTIONS.size():
			if RESOLUTIONS[i] == raw:
				_pref_res_idx = i
				break


func _save_prefs() -> void:
	if not _persist_prefs:
		return
	var cfg := ConfigFile.new()
	cfg.load(SETTINGS_PATH)   # 保留 [ui] hint_enabled 等其它段
	cfg.set_value("display", "fullscreen", _pref_fullscreen)
	cfg.set_value("display", "window_size", RESOLUTIONS[_pref_res_idx])
	cfg.save(SETTINGS_PATH)


func _apply_prefs() -> void:
	if _pref_fullscreen:
		if not _is_fullscreen():
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
	else:
		if _is_fullscreen():
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)
		var want: Vector2i = RESOLUTIONS[_pref_res_idx]
		if DisplayServer.window_get_size() != want:
			DisplayServer.window_set_size(want)
		get_window().move_to_center.call_deferred()


func _refresh_settings_ui() -> void:
	if _fs_btn != null:
		_fs_btn.text = "全屏：开" if _pref_fullscreen else "全屏：关"
	if _res_opt != null:
		_res_opt.select(_pref_res_idx)
	# 声音三条滑条：读声音总控当前的连续音量（自检 / 首次启动从默认值开始）
	_syncing_audio_ui = true
	var mv: float = float(_snd.music_vol) if _snd != null else 0.6
	var av: float = float(_snd.amb_vol) if _snd != null else 0.8
	var sv: float = float(_snd.sfx_vol) if _snd != null else 1.0
	var tv: float = float(_snd.tv_vol) if _snd != null else 0.7
	var uv: float = float(_snd.ui_vol) if _snd != null else 0.8
	if _music_slider != null:
		_music_slider.set_value_no_signal(mv)
	if _music_val != null:
		_music_val.text = _snd.vol_text(mv) if _snd != null else "60%"
	if _amb_slider != null:
		_amb_slider.set_value_no_signal(av)
	if _amb_val != null:
		_amb_val.text = _snd.vol_text(av) if _snd != null else "80%"
	if _sfx_slider != null:
		_sfx_slider.set_value_no_signal(sv)
	if _sfx_val != null:
		_sfx_val.text = _snd.vol_text(sv) if _snd != null else "100%"
	if _tv_slider != null:
		_tv_slider.set_value_no_signal(tv)
	if _tv_val != null:
		_tv_val.text = _snd.vol_text(tv) if _snd != null else "70%"
	if _ui_slider != null:
		_ui_slider.set_value_no_signal(uv)
	if _ui_val != null:
		_ui_val.text = _snd.vol_text(uv) if _snd != null else "80%"
	_syncing_audio_ui = false
	if _settings_note != null:
		if _pref_fullscreen:
			_settings_note.text = "当前全屏 · 按屏幕分辨率显示；切回窗口时使用所选分辨率"
		else:
			var sz: Vector2i = RESOLUTIONS[_pref_res_idx]
			_settings_note.text = "当前窗口 %d × %d · 更改分辨率即时生效" % [sz.x, sz.y]


func _on_fullscreen_pressed() -> void:
	_pref_fullscreen = not _is_fullscreen()
	_apply_prefs()
	_refresh_settings_ui()
	_save_prefs()
	if _snd != null:
		_snd.play_sfx("ui_toggle")


func _on_resolution_selected(index: int) -> void:
	if index < 0 or index >= RESOLUTIONS.size():
		return
	_pref_res_idx = index
	if not _is_fullscreen():
		_apply_prefs()
	_refresh_settings_ui()
	_save_prefs()
	if _snd != null:
		_snd.play_sfx("ui_click")


## 音量滑条：拖动中（value_changed）即时生效但不落盘，松手（drag_ended）才写 settings.cfg 并播一声试听
func _on_volume_slider_changed(v: float, kind: String) -> void:
	if _syncing_audio_ui or _snd == null:
		return
	match kind:
		"music":
			_snd.set_music_volume(v, false)
			if _music_val != null:
				_music_val.text = _snd.vol_text(v)
		"amb":
			_snd.set_amb_volume(v, false)
			if _amb_val != null:
				_amb_val.text = _snd.vol_text(v)
		"sfx":
			_snd.set_sfx_volume(v, false)
			if _sfx_val != null:
				_sfx_val.text = _snd.vol_text(v)
		"tv":
			_snd.set_tv_volume(v, false)
			if _tv_val != null:
				_tv_val.text = _snd.vol_text(v)
		"ui":
			_snd.set_ui_volume(v, false)
			if _ui_val != null:
				_ui_val.text = _snd.vol_text(v)


func _on_volume_drag_ended(_changed: bool, _kind: String) -> void:
	if _snd == null:
		return
	_snd.save_audio_now()
	_snd.play_sfx("ui_toggle")


# =====================================================================
# 运行时搭建：设置页 / 退出确认（沿用暂停面板的稿纸 + 墨边 + 玫粉硬投影风格）
# =====================================================================
## page_name 页面：fullscreen=true 时整页铺满屏幕（稿纸底 + 居中竖排内容，设置页用）；否则是居中卡片弹窗（退出确认用）
func _build_overlay_page(page_name: String, title_text: String, sub_text: String, fullscreen: bool = false) -> VBoxContainer:
	var page := Control.new()
	page.name = page_name
	page.set_anchors_preset(Control.PRESET_FULL_RECT)
	page.mouse_filter = Control.MOUSE_FILTER_STOP
	page.visible = false
	_pause_layer.add_child(page)

	var dim := ColorRect.new()
	dim.name = "压暗"
	dim.color = Color(0.10, 0.086, 0.078, 0.74)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_STOP
	page.add_child(dim)

	var panel := PanelContainer.new()
	panel.name = "面板"
	var box := VBoxContainer.new()
	box.name = "内容"
	if fullscreen:
		var center := Control.new()
		center.name = "居中"
		center.set_anchors_preset(Control.PRESET_FULL_RECT)
		center.mouse_filter = Control.MOUSE_FILTER_IGNORE
		page.add_child(center)
		var psb := StyleBoxFlat.new()
		psb.bg_color = C_PAPER
		psb.border_color = C_INK
		psb.set_border_width_all(0)
		psb.set_corner_radius_all(0)
		psb.shadow_color = Color(0, 0, 0, 0)
		psb.shadow_size = 0
		psb.content_margin_left = 200.0
		psb.content_margin_right = 200.0
		psb.content_margin_top = 34.0
		psb.content_margin_bottom = 28.0
		panel.add_theme_stylebox_override("panel", psb)
		center.add_child(panel)
		panel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		box.add_theme_constant_override("separation", 10)
		box.alignment = BoxContainer.ALIGNMENT_CENTER
		panel.add_child(box)
	else:
		var center := CenterContainer.new()
		center.name = "居中"
		center.set_anchors_preset(Control.PRESET_FULL_RECT)
		center.mouse_filter = Control.MOUSE_FILTER_IGNORE
		page.add_child(center)
		panel.custom_minimum_size = Vector2(460.0, 0.0)
		var psb2 := StyleBoxFlat.new()
		psb2.bg_color = C_PAPER
		psb2.border_color = C_INK
		psb2.set_border_width_all(3)
		psb2.set_corner_radius_all(0)
		psb2.shadow_color = Color(0.0, 0.0, 0.0, 0.55)
		psb2.shadow_offset = Vector2(8, 10)
		psb2.shadow_size = 2
		psb2.content_margin_left = 46.0
		psb2.content_margin_right = 46.0
		psb2.content_margin_top = 34.0
		psb2.content_margin_bottom = 30.0
		panel.add_theme_stylebox_override("panel", psb2)
		center.add_child(panel)
		box.add_theme_constant_override("separation", 12)
		box.alignment = BoxContainer.ALIGNMENT_CENTER
		panel.add_child(box)

	_overlay_label(box, "标题", title_text, 40, C_INK, true)
	_overlay_label(box, "副标", sub_text, 15, C_SUB_SOFT, false)
	var sep := ColorRect.new()
	sep.name = "分隔线"
	sep.color = C_PAPER_LINE
	sep.custom_minimum_size = Vector2(0.0, 2.0)
	sep.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sep.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(sep)
	return box


func _overlay_label(parent: Node, node_name: String, text: String, font_size: int, color: Color, bold: bool) -> Label:
	var l := Label.new()
	l.name = node_name
	l.text = text
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if bold:
		l.add_theme_font_override("font", _btn_resume.get_theme_font("font"))
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_color", color)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	parent.add_child(l)
	return l


func _copy_menu_style(b: Button, font_size: int) -> void:
	for st in ["normal", "hover", "pressed", "focus", "disabled"]:
		var sb := _btn_resume.get_theme_stylebox(st)
		if sb != null:
			b.add_theme_stylebox_override(st, sb)
	for c in ["font_color", "font_hover_color", "font_focus_color", "font_pressed_color", "font_hover_pressed_color", "font_disabled_color",
			"icon_normal_color", "icon_hover_color", "icon_focus_color", "icon_pressed_color", "icon_hover_pressed_color", "icon_disabled_color"]:
		b.add_theme_color_override(c, _btn_resume.get_theme_color(c))
	b.add_theme_font_override("font", _btn_resume.get_theme_font("font"))
	b.add_theme_font_size_override("font_size", font_size)
	b.focus_mode = Control.FOCUS_ALL
	b.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND


func _overlay_button(parent: Node, node_name: String, text: String) -> Button:
	var b := Button.new()
	b.name = node_name
	b.text = text
	b.custom_minimum_size = Vector2(320.0, 52.0)
	b.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_copy_menu_style(b, 22)
	parent.add_child(b)
	return b


## 设置页的一行音量滑条：[左侧名称, 中间 HSlider, 右侧百分比]，返回 [HSlider, 数值 Label]
func _overlay_slider_row(parent: Node, row_name: String, title: String, slider_name: String, value_name: String) -> Array:
	var row := HBoxContainer.new()
	row.name = row_name
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_theme_constant_override("separation", 10)
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(row)
	var font: Font = _btn_resume.get_theme_font("font")
	var l := Label.new()
	l.name = row_name.trim_suffix("行") + "标签"
	l.text = title
	l.custom_minimum_size = Vector2(96.0, 34.0)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.add_theme_font_override("font", font)
	l.add_theme_font_size_override("font_size", 19)
	l.add_theme_color_override("font_color", C_INK)
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	row.add_child(l)
	var s := HSlider.new()
	s.name = slider_name
	SliderStyle.apply(s)
	row.add_child(s)
	var v := Label.new()
	v.name = value_name
	v.text = "100%"
	v.custom_minimum_size = Vector2(58.0, 34.0)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	v.add_theme_font_override("font", font)
	v.add_theme_font_size_override("font_size", 19)
	v.add_theme_color_override("font_color", C_INK)
	v.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	v.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	row.add_child(v)
	return [s, v]


func _build_settings_page() -> void:
	var box := _build_overlay_page("设置页", "设置", "显示与声音", true)
	_settings_page = box.get_parent().get_parent().get_parent() as Control

	_fs_btn = _overlay_button(box, "全屏按钮", "全屏：开")
	_fs_btn.pressed.connect(_on_fullscreen_pressed)

	_overlay_label(box, "分辨率标签", "窗口分辨率", 13, C_SUB_SOFT, false)
	_res_opt = OptionButton.new()
	_res_opt.name = "分辨率选择"
	_res_opt.custom_minimum_size = Vector2(320.0, 52.0)
	_res_opt.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	for r in RESOLUTIONS:
		_res_opt.add_item("%d × %d" % [r.x, r.y])
	_copy_menu_style(_res_opt, 21)
	_res_opt.add_theme_constant_override("arrow_margin", 12)
	_res_opt.item_selected.connect(_on_resolution_selected)
	box.add_child(_res_opt)
	_style_res_popup()

	_settings_note = _overlay_label(box, "说明", "当前全屏 · 按屏幕分辨率显示；切回窗口时使用所选分辨率", 13, C_SUB_SOFT, false)
	_settings_note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART

	_overlay_label(box, "声音标签", "声音", 13, C_SUB_SOFT, false)
	var mr := _overlay_slider_row(box, "音乐行", "音乐", "音乐滑条", "音乐数值")
	_music_slider = mr[0] as HSlider
	_music_val = mr[1] as Label
	_music_slider.value_changed.connect(_on_volume_slider_changed.bind("music"))
	_music_slider.drag_ended.connect(_on_volume_drag_ended.bind("music"))
	var ar := _overlay_slider_row(box, "环境行", "环境", "环境滑条", "环境数值")
	_amb_slider = ar[0] as HSlider
	_amb_val = ar[1] as Label
	_amb_slider.value_changed.connect(_on_volume_slider_changed.bind("amb"))
	_amb_slider.drag_ended.connect(_on_volume_drag_ended.bind("amb"))
	var sr := _overlay_slider_row(box, "音效行", "音效", "音效滑条", "音效数值")
	_sfx_slider = sr[0] as HSlider
	_sfx_val = sr[1] as Label
	_sfx_slider.value_changed.connect(_on_volume_slider_changed.bind("sfx"))
	_sfx_slider.drag_ended.connect(_on_volume_drag_ended.bind("sfx"))
	var tr := _overlay_slider_row(box, "电视底噪行", "电视底噪", "电视底噪滑条", "电视底噪数值")
	_tv_slider = tr[0] as HSlider
	_tv_val = tr[1] as Label
	_tv_slider.value_changed.connect(_on_volume_slider_changed.bind("tv"))
	_tv_slider.drag_ended.connect(_on_volume_drag_ended.bind("tv"))
	var ur := _overlay_slider_row(box, "界面行", "界面", "界面滑条", "界面数值")
	_ui_slider = ur[0] as HSlider
	_ui_val = ur[1] as Label
	_ui_slider.value_changed.connect(_on_volume_slider_changed.bind("ui"))
	_ui_slider.drag_ended.connect(_on_volume_drag_ended.bind("ui"))

	var sep2 := ColorRect.new()
	sep2.name = "分隔线2"
	sep2.color = C_PAPER_LINE
	sep2.custom_minimum_size = Vector2(0.0, 2.0)
	sep2.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sep2.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(sep2)

	var back := _overlay_button(box, "返回按钮", "返回")
	back.pressed.connect(_close_settings_page)


func _style_res_popup() -> void:
	var pop := _res_opt.get_popup()
	if pop == null:
		return
	pop.add_theme_font_override("font", _btn_resume.get_theme_font("font"))
	pop.add_theme_font_size_override("font_size", 20)
	pop.add_theme_color_override("font_color", C_INK)
	pop.add_theme_color_override("font_hover_color", C_CREAM)
	pop.add_theme_color_override("font_focus_color", C_CREAM)
	pop.add_theme_color_override("font_pressed_color", C_CREAM)
	pop.add_theme_color_override("font_accelerator_color", Color("#9A8C98"))
	var bg := StyleBoxFlat.new()
	bg.bg_color = C_PAPER
	bg.border_color = C_INK
	bg.set_border_width_all(3)
	bg.shadow_color = Color(0.05, 0.04, 0.08, 0.35)
	bg.shadow_offset = Vector2(5, 6)
	bg.shadow_size = 2
	bg.content_margin_left = 8
	bg.content_margin_right = 8
	bg.content_margin_top = 8
	bg.content_margin_bottom = 8
	pop.add_theme_stylebox_override("panel", bg)
	var hov := StyleBoxFlat.new()
	hov.bg_color = C_INK
	hov.set_corner_radius_all(0)
	pop.add_theme_stylebox_override("hover", hov)


func _build_exit_page() -> void:
	var box := _build_overlay_page("退出确认", "退出游戏", "要回到哪里？")
	_exit_page = box.get_parent().get_parent().get_parent() as Control

	_exit_btn_back = _overlay_button(box, "返回登录按钮", "返回登录界面")
	_exit_btn_back.pressed.connect(_on_back_pressed)
	_exit_btn_desktop = _overlay_button(box, "退出桌面按钮", "退出到桌面")
	_exit_btn_desktop.pressed.connect(_on_quit_desktop_pressed)
	_exit_btn_cancel = _overlay_button(box, "取消按钮", "取消")
	_exit_btn_cancel.pressed.connect(_close_exit_page)

	var tip := _overlay_label(box, "提示", "退出前会自动保存当前进度", 13, C_SUB_SOFT, false)
	tip.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		# r16：按住 Alt 放开鼠标后，鼠标点左上角 ESC 键帽 → 暂停
		var mb := event as InputEventMouseButton
		if mb.pressed and mb.button_index == MOUSE_BUTTON_LEFT and _alt_held and not _menu_open and not _back_sent:
			if HudScript.ESC_RECT.has_point(mb.position):
				get_viewport().set_input_as_handled()
				_open_menu()
				return
	if event is InputEventKey:
		var ke := event as InputEventKey
		if ke.pressed and not ke.echo and ke.keycode == KEY_ESCAPE:
			get_viewport().set_input_as_handled()
			if _back_sent:
				return
			if _menu_open:
				if _exit_open:
					_close_exit_page()
				elif _settings_open:
					_close_settings_page()
				else:
					_close_menu()
			else:
				_open_menu()


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_IN and is_inside_tree() and not _back_sent and not _menu_open and not _alt_held:
		if _pause_layer != null and not _pause_layer.visible:
			_apply_mouse(true)


func _apply_mouse(capture: bool) -> void:
	_mouse_capture = capture
	if DisplayServer.get_name() == "headless":
		return
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED if capture else Input.MOUSE_MODE_VISIBLE


# =====================================================================
# r16：HUD（左上角 ESC 键帽 + 底部提示）与按住 Alt 放开鼠标
# =====================================================================
func _build_hud() -> void:
	_hud_layer = CanvasLayer.new()
	_hud_layer.name = "HUD层"
	_hud_layer.layer = 5
	add_child(_hud_layer)
	_hud = Control.new()
	_hud.name = "试玩场HUD"
	_hud.set_script(HudScript)
	_hud_layer.add_child(_hud)
	_hud.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_hud.set("hover", false)
	_hud.visible = false


func _update_alt_and_hud() -> void:
	# 仅当鼠标处于捕获状态（正常游玩）时 Alt 才生效；打开暂停界面 / 返回登录途中一律不算
	var alt_now := Input.is_key_pressed(KEY_ALT) and not _menu_open and not _back_sent and (_mouse_capture or _alt_held)
	if alt_now != _alt_held:
		_alt_held = alt_now
		if _player != null:
			_player.set("alt_mode", _alt_held)
		_apply_mouse(not _alt_held)
	if _hud != null:
		var vis := (_mouse_capture or _alt_held) and not _menu_open and not _back_sent
		_hud.visible = vis
		if vis:
			_hud.call("set_alt", _alt_held)
			var mp := get_viewport().get_mouse_position()
			_hud.call("set_hover", _alt_held and HudScript.ESC_RECT.has_point(mp))


func _auto_walk(seconds: float) -> void:
	if _player == null:
		return
	await get_tree().create_timer(0.25).timeout
	Input.action_press("move_forward")
	await get_tree().create_timer(maxf(0.1, seconds)).timeout
	Input.action_release("move_forward")