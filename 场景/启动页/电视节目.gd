extends Control
## 启动页 v2 · 电视节目控制器（挂在 512×384 的「节目视口」里）
## ------------------------------------------------------------------
## 循环播出（约 37.6 秒一轮，每轮开头是「未刊载 / MUTE」标题台标）：
##   title(标题台标 2.8s) → 雪花 → news(未刊新闻 4.4s) → 雪花 →
##   weather(天气预报 3.0s) → 雪花 → ad(草莓牛奶 3.2s) → 雪花 →
##   anime(放学后的我们 3.0s) → 雪花 → music(未刊音乐 3.6s) → 雪花 →
##   docu(山海纪行 3.8s) → 雪花 → cook(深夜食堂 3.4s) → 雪花 →
##   sport(校园体育 3.4s) → 雪花 → shop(电视购物 3.2s) → 雪花 → bars(信号测试 1.8s) → 雪花 → 循环
## 开机时先播 0.7s 的显像管开机动画（白线展开 → 雪花），再进入节目。
##
## 给 启动页.gd / 调试用：
##   current_state() -> { id, t, dur, seg_t }     当前播到哪、节目内时间
##   get_glow() -> Color                           当前画面主色（给 3D 电视光染色）
##   force(seg, t, animate)                        定格/跳到某个节目（截图用）；另有两个过场态：
##                                                   "glitch" 花屏（点击开始后的换台故障）、"black" 黑屏（推镜前）
##   clear_force()                                 恢复自动播出
##
## 桌面互动新增（启动页.gd 调用）：
##   switch_channel(dir) -> Dictionary             手动换上一台 / 下一台（±1）：0.24s 雪花过场 + 频道 OSD 1.6s，
##                                                   返回目标频道 {num, seg, name}；从当前频道按 CH 05→01→02→03→04→00 循环
##   signal_burst(dur)                             拨天线：n 秒雪花 + 「信号调整中」OSD（不换台）
##   set_power(on, with_boot) / is_powered()       待机 / 开机（开机重播显像管白线展开）；待机时画面全黑、光变暗
##   current_channel() -> Dictionary               当前频道信息（{num, seg, name}）
##
## 声音（接入 音频/声音.gd 自动加载「声音」）：
##   · 开机 / 重启 / 待机 / 开机键：tv_boot / tv_off 一次性音效 + 行扫描起振
##   · 雪花底噪：tv_static_loop 常驻循环，每帧由 _update_tv_audio() 给出目标强度（开机渐起 / 雪花 / 换台 / 拨天线 / 花屏）
##   · 换台：定位咔 + 频段滑动雪花（tv_tune）；拨天线：tv_signal；进入过场花屏：tv_glitch（force("glitch") 时）
##   · r18：11 个频道各有一句专属片头音（tv_ident_title / news / weather / ad / anime / music / docu / cook / sport / shop / bars），
##     排在换台雪花结束之后；节目播出期间还有同长的「节目音」循环（tv_prog_<频道>，由 _update_tv_audio() 交给
##     Sound.tv_program_target(key, gain) 淡入淡出），换台 / 待机 / 拨天线 / 花屏时自动停

const TV := "res://场景/启动页/assets/tv/"
const AS := "res://场景/启动页/assets/"

const BOOT := 1.05
## r16：每个频道的节目时长整体加长（约为原来的 2 倍），节奏更从容；手动调频后每台各自循环播放
const SEGS := [
	{"id": "title", "dur": 4.2},
	{"id": "static", "dur": 0.20},
	{"id": "news", "dur": 9.0},
	{"id": "static", "dur": 0.18},
	{"id": "weather", "dur": 6.5},
	{"id": "static", "dur": 0.18},
	{"id": "ad", "dur": 6.5},
	{"id": "static", "dur": 0.18},
	{"id": "anime", "dur": 6.5},
	{"id": "static", "dur": 0.18},
	{"id": "music", "dur": 8.0},
	{"id": "static", "dur": 0.18},
	{"id": "docu", "dur": 8.5},
	{"id": "static", "dur": 0.18},
	{"id": "cook", "dur": 7.5},
	{"id": "static", "dur": 0.18},
	{"id": "sport", "dur": 7.0},
	{"id": "static", "dur": 0.18},
	{"id": "shop", "dur": 6.5},
	{"id": "static", "dur": 0.18},
	{"id": "bars", "dur": 4.2},
	{"id": "static", "dur": 0.22},
]
## 手动换台顺序（与画面里的台标编号一致：CH 05 台标 → 01 新闻 → 02 天气 → 03 广告 → 04 动画 → 06 音乐 → 07 纪录 → 08 美食 → 09 体育 → 10 购物 → 00 信号）
const CHANNEL_SEQ := [
	{"num": "05", "seg": "title", "name": "未刊电视"},
	{"num": "01", "seg": "news", "name": "未刊新闻"},
	{"num": "02", "seg": "weather", "name": "天气预报"},
	{"num": "03", "seg": "ad", "name": "广告时间"},
	{"num": "04", "seg": "anime", "name": "动画剧场"},
	{"num": "06", "seg": "music", "name": "未刊音乐"},
	{"num": "07", "seg": "docu", "name": "山海纪行"},
	{"num": "08", "seg": "cook", "name": "深夜食堂"},
	{"num": "09", "seg": "sport", "name": "校园体育"},
	{"num": "10", "seg": "shop", "name": "电视购物"},
	{"num": "00", "seg": "bars", "name": "信号测试"},
]
const MANUAL_STATIC_TIME := 0.24
const SIGNAL_BURST_TIME := 0.42
const OSD_TIME := 1.6
## 频道片头音（进入节目段的第一时间播放，仅当节目刚开头 < 1.0 s）
## r18：11 个频道各有专属片头音（原来 5 个新频道借用老片头音，现在补齐）
const IDENT_BY_SEG := {
	"title": "tv_ident_title",
	"news": "tv_ident_news",
	"weather": "tv_ident_weather",
	"ad": "tv_ident_ad",
	"anime": "tv_ident_anime",
	"music": "tv_ident_music",
	"docu": "tv_ident_docu",
	"cook": "tv_ident_cook",
	"sport": "tv_ident_sport",
	"shop": "tv_ident_shop",
	"bars": "tv_ident_bars",
}
## r18：节目音循环（时长与 SEGS 里该频道段完全一致，手动锁台循环时音画同步绕圈）
const BED_BY_SEG := {
	"title": "tv_prog_title",
	"news": "tv_prog_news",
	"weather": "tv_prog_weather",
	"ad": "tv_prog_ad",
	"anime": "tv_prog_anime",
	"music": "tv_prog_music",
	"docu": "tv_prog_docu",
	"cook": "tv_prog_cook",
	"sport": "tv_prog_sport",
	"shop": "tv_prog_shop",
	"bars": "tv_prog_bars",
}

const C_DARK := Color("#0F0C16")
const C_INK := Color("#26232D")
const C_ROSE := Color("#C2427E")

var tx: Dictionary = {}

var _t := 0.0
var _boot := 0.0
var _forced := false
var _forced_seg := ""
var _forced_t := 0.0
var _forced_anim := false
var _powered := true
var _switch_t := 0.0
var _switch_elapsed := 0.0
var _signal_t := 0.0
var _signal_elapsed := 0.0
var _osd_t := 0.0
var _osd_anim := 0.0
var _osd_channel: Dictionary = {}
var _manual := false            # r16：true = 手动调频过：锁在当前频道循环播放，不再自动巡台
var _manual_idx := -1           # 手动锁定的频道（CHANNEL_SEQ 下标）
var _clock := 0.0
var _font_osd: SystemFont
var _audio_last_seg := ""   ## 上一次已触发片头 / 记录到的节目段（声音用）


var _snd = null   # 声音总控（/root/声音，autoload；动态取用）

func _ready() -> void:
	_snd = get_node_or_null("/root/Sound")
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_repeat = CanvasItem.TEXTURE_REPEAT_DISABLED
	var names := [
		"scanlines", "tv_ident_bg", "tv_title_footer", "tv_news_bg", "tv_news_desk",
		"tv_anchor", "tv_anchor_blink", "tv_news_headline_1", "tv_news_headline_2", "tv_ticker",
		"tv_weather_bg", "tv_sun", "tv_cloud_big", "tv_cloud_small", "tv_weather_title",
		"tv_weather_temp", "tv_weather_cond", "tv_weather_info", "tv_weather_days",
		"tv_ad_bg", "tv_milk", "tv_ad_title", "tv_ad_sub", "tv_ad_price",
		"tv_cat_bg", "tv_cat_1", "tv_cat_2", "tv_cat_title", "tv_cat_sub",
		"tv_bars_bg", "tv_bug_news", "tv_bug_weather", "tv_bug_ad", "tv_bug_anime",
		"tv_bug_bars", "tv_bug_title", "tv_onair", "tv_clock",
	]
	for n in names:
		tx[n] = load(TV + n + ".png")
	for i in 6:
		tx["noise_%d" % i] = load(TV + "noise_%d.png" % i)
	tx["title_w"] = load(AS + "title_weikanzai.png")
	tx["title_mute"] = load(AS + "title_mute.png")
	_font_osd = SystemFont.new()
	_font_osd.font_names = PackedStringArray(["Microsoft YaHei UI", "Microsoft YaHei", "SimHei", "Noto Sans CJK SC"])
	_font_osd.font_weight = 700
	_boot = 0.0
	_audio_last_seg = ""
	_snd.play_sfx("tv_boot")
	set_process(true)


# =====================================================================
# 时间轴
# =====================================================================
func cycle_length() -> float:
	var s := 0.0
	for sg in SEGS:
		s += float(sg.dur)
	return s


func _locate(t: float) -> Dictionary:
	var tt := fposmod(t, cycle_length())
	var acc := 0.0
	for sg in SEGS:
		var d := float(sg.dur)
		if tt < acc + d:
			return {"id": sg.id, "t": tt - acc, "dur": d}
		acc += d
	return {"id": SEGS[0].id, "t": 0.0, "dur": float(SEGS[0].dur)}


func current_state() -> Dictionary:
	if not _powered and not _forced:
		return {"id": "black", "t": 0.0, "dur": 1.0, "off": true}
	if _boot < BOOT and not _forced:
		return {"id": "boot", "t": _boot, "dur": BOOT}
	if _forced:
		var d := 1.0
		for sg in SEGS:
			if sg.id == _forced_seg:
				d = float(sg.dur)
				break
		return {"id": _forced_seg, "t": fposmod(_forced_t, d), "dur": d}
	# r16：手动调过台之后锁在这个频道里循环播，不再自动巡台
	if _manual and _manual_idx >= 0 and _manual_idx < CHANNEL_SEQ.size():
		var mid := String(CHANNEL_SEQ[_manual_idx].seg)
		var md := 1.0
		for sg in SEGS:
			if sg.id == mid:
				md = float(sg.dur)
				break
		return {"id": mid, "t": fposmod(_t, md), "dur": md}
	var st := _locate(_t)
	st["t"] = float(st.t)
	return st


func force(seg: String, t: float = 0.0, animate: bool = false) -> void:
	_forced = true
	_forced_seg = seg
	_forced_t = t
	_forced_anim = animate
	_boot = BOOT
	if seg == "glitch":
		# 点击开始后的换台故障：碎块噪声一记；底噪在 _update_tv_audio() 里压低加抖
		_snd.play_sfx("tv_glitch")
	queue_redraw()


func clear_force() -> void:
	_forced = false
	_audio_last_seg = ""


## 跳过开机动画（自检用）
func skip_boot() -> void:
	_boot = BOOT
	_audio_last_seg = ""


## 从开机重新播放（返回书桌 / 重新开始时调用）
func restart() -> void:
	_forced = false
	_manual = false
	_manual_idx = -1
	_powered = true
	_boot = 0.0
	_t = 0.0
	_switch_t = 0.0
	_switch_elapsed = 0.0
	_signal_t = 0.0
	_signal_elapsed = 0.0
	_osd_t = 0.0
	_osd_anim = 0.0
	_osd_channel = {}
	_audio_last_seg = ""
	_snd.play_sfx("tv_boot")
	queue_redraw()


# =====================================================================
# 手动互动：换台 / 拔天线 / 开关机
# =====================================================================
func _seg_start(seg_id: String) -> float:
	var acc := 0.0
	for sg in SEGS:
		if String(sg.id) == seg_id:
			return acc
		acc += float(sg.dur)
	return 0.0


func _seq_index(seg_id: String) -> int:
	for i in CHANNEL_SEQ.size():
		if String(CHANNEL_SEQ[i].seg) == seg_id:
			return i
	return -1


func current_channel() -> Dictionary:
	var idx := _seq_index(String(current_state().id))
	if idx < 0:
		return {}
	return (CHANNEL_SEQ[idx] as Dictionary).duplicate()


## r18：当前正在播的节目音循环 key（没有则 ""）——给自检 / 暂停恢复核对用
func current_program_key() -> String:
	if _snd == null or not _snd.has_method("tv_program_current"):
		return ""
	if not _powered and not _forced:
		return ""
	if not _forced and (_boot < BOOT or _switch_t > 0.0 or _signal_t > 0.0):
		return ""
	return String(_snd.call("tv_program_current"))


func switch_channel(dir: int) -> Dictionary:
	## 手动换台：dir = +1 下一台 / -1 上一台。0.24s 雪花过场，期间画面暂停；OSD 停留 1.6s。
	if not _powered or dir == 0:
		return {}
	var cur_id := String(current_state().id)
	_forced = false
	var cur_idx := _seq_index(cur_id)
	var next_idx := 0
	if cur_idx < 0:
		next_idx = 0 if dir > 0 else CHANNEL_SEQ.size() - 1
	else:
		var n := CHANNEL_SEQ.size()
		next_idx = ((cur_idx + dir) % n + n) % n
	var ch: Dictionary = CHANNEL_SEQ[next_idx]
	# r16：手动换台后锁定该频道循环（_t 变成频道内本地时间）
	_manual = true
	_manual_idx = next_idx
	_t = 0.0
	_boot = BOOT
	_switch_t = MANUAL_STATIC_TIME
	_switch_elapsed = 0.0
	_signal_t = 0.0
	_osd_channel = (ch as Dictionary).duplicate()
	_osd_t = OSD_TIME
	_osd_anim = 0.0
	# 换台声：定位咔 + 雪花频段滑动；频道片头等雪花过场结束再补
	_snd.play_sfx("tv_tune")
	queue_redraw()
	return (ch as Dictionary).duplicate()


func signal_burst(duration: float = SIGNAL_BURST_TIME) -> void:
	## 拨动兔耳天线：短暂雪花 + 「信号调整中」OSD，不改变频道与进度
	if not _powered or _boot < BOOT or _switch_t > 0.0:
		return
	_forced = false
	_signal_t = maxf(0.1, duration)
	_signal_elapsed = 0.0
	_snd.play_sfx("tv_signal")
	queue_redraw()


func set_power(on: bool, with_boot: bool = true) -> void:
	if on == _powered:
		return
	_powered = on
	_forced = false
	_switch_t = 0.0
	_signal_t = 0.0
	_osd_t = 0.0
	_osd_anim = 0.0
	_boot = (0.0 if with_boot else BOOT) if on else BOOT
	if _manual:
		_t = 0.0
	_audio_last_seg = ""
	if on:
		if with_boot:
			_snd.play_sfx("tv_boot")
	else:
		_snd.play_sfx("tv_off")
	queue_redraw()


## 每帧把「当前该有多少电视雪花底噪」告诉声音总控（0 = 静音，1 = 满档）
func _update_tv_audio() -> void:
	var gain := 0.0
	var pitch := 1.0
	if _forced:
		match _forced_seg:
			"static":
				gain = 0.95
				pitch = 0.99
			"glitch":
				gain = 0.58
				pitch = 0.86
			"boot":
				gain = 0.62 * clampf((_forced_t / BOOT - 0.30) / 0.55, 0.0, 1.0)
				pitch = 0.94
			_:
				gain = 0.0
	elif not _powered:
		gain = 0.0
	elif _boot < BOOT:
		gain = 0.62 * clampf((_boot / BOOT - 0.30) / 0.55, 0.0, 1.0)
		pitch = 0.94
	elif _switch_t > 0.0:
		gain = 0.95
		pitch = 1.06
	elif _signal_t > 0.0:
		gain = 0.92
		pitch = 0.96
	else:
		# 手动锁定频道时只在频道内循环，不会转到雪花段
		if not _manual:
			var st := _locate(_t)
			if String(st.id) == "static":
				gain = 0.92
				pitch = 0.99
	if _snd != null:
		_snd.tv_static_target(gain, pitch)
		# r18：节目音循环（每台专属；换台 / 拨天线 / 待机 / 开关机 / 花屏期间静音）
		var bed_key := ""
		var bed_gain := 0.0
		if _forced:
			if BED_BY_SEG.has(_forced_seg):
				bed_key = String(BED_BY_SEG[_forced_seg])
				bed_gain = 1.0
		elif _powered and _boot >= BOOT and _switch_t <= 0.0 and _signal_t <= 0.0:
			if _manual and _manual_idx >= 0 and _manual_idx < CHANNEL_SEQ.size():
				var mid := String(CHANNEL_SEQ[_manual_idx].seg)
				if BED_BY_SEG.has(mid):
					bed_key = String(BED_BY_SEG[mid])
					bed_gain = 1.0
			elif not _manual:
				var st := _locate(_t)
				var sid := String(st.id)
				if BED_BY_SEG.has(sid):
					bed_key = String(BED_BY_SEG[sid])
					bed_gain = 1.0
		if _snd.has_method("tv_program_target"):
			_snd.tv_program_target(bed_key, bed_gain)


func is_powered() -> bool:
	return _powered


func get_glow() -> Color:
	if not _powered and not _forced:
		return Color("#14101C")
	if not _forced and (_switch_t > 0.0 or _signal_t > 0.0):
		return Color("#D9D4EC")
	var id := String(current_state().id)
	match id:
		"title":
			return Color("#FFD0DD")
		"news":
			return Color("#B9C8FF")
		"weather":
			return Color("#FFE9BC")
		"ad":
			return Color("#FFB7D6")
		"anime":
			return Color("#D9C2FF")
		"music":
			return Color("#F2B4E0")
		"docu":
			return Color("#C4E6D6")
		"cook":
			return Color("#FFD6A6")
		"sport":
			return Color("#BFE4FF")
		"shop":
			return Color("#FFE58E")
		"bars":
			return Color("#D6E4F2")
		"glitch":
			return Color("#EFE6FF")
		"black":
			return Color("#14101C")
		_:
			return Color("#C9C6E0")


func _process(delta: float) -> void:
	_clock += delta
	if _osd_t > 0.0:
		_osd_t = maxf(0.0, _osd_t - delta)
		_osd_anim += delta
	if _forced:
		if _forced_anim:
			_forced_t += delta
			queue_redraw()
		_update_tv_audio()
		return
	if not _powered:
		_update_tv_audio()
		return
	if _boot < BOOT:
		_boot += delta
		queue_redraw()
		_update_tv_audio()
		return
	if _switch_t > 0.0:
		_switch_t = maxf(0.0, _switch_t - delta)
		_switch_elapsed += delta
		queue_redraw()
		_update_tv_audio()
		return
	if _signal_t > 0.0:
		_signal_t = maxf(0.0, _signal_t - delta)
		_signal_elapsed += delta
		queue_redraw()
		_update_tv_audio()
		return
	_t += delta
	# r16：手动锁定频道 → 播完一段从头循环
	if _manual and _manual_idx >= 0 and _manual_idx < CHANNEL_SEQ.size():
		var mmid := String(CHANNEL_SEQ[_manual_idx].seg)
		var mmd := 1.0
		for sg in SEGS:
			if sg.id == mmid:
				mmd = float(sg.dur)
				break
		if _t >= mmd:
			_t = fposmod(_t, mmd)
			_audio_last_seg = ""
	# 频道片头音：进入节目段的第一时间（换台 / 拨天线结束后才补）
	var st := current_state()
	var id := String(st.id)
	if id != _audio_last_seg:
		_audio_last_seg = id
		if IDENT_BY_SEG.has(id) and float(st.t) < 1.0:
			_snd.play_sfx(String(IDENT_BY_SEG[id]))
	queue_redraw()
	_update_tv_audio()


# =====================================================================
# 绘制
# =====================================================================
func _draw() -> void:
	draw_rect(Rect2(0, 0, 512, 384), C_DARK)
	if not _powered and not _forced:
		_draw_black()
		return
	if _boot < BOOT and not _forced:
		_draw_boot(_boot / BOOT)
		return
	if _switch_t > 0.0 and not _forced:
		_draw_manual_static()
		draw_texture(tx["scanlines"], Vector2.ZERO)
		_draw_osd(false)
		return
	if _signal_t > 0.0 and not _forced:
		_draw_signal_noise()
		draw_texture(tx["scanlines"], Vector2.ZERO)
		_draw_osd(true)
		return
	var st := current_state()
	var id := String(st.id)
	var t := float(st.t)
	var dur := float(st.dur)
	match id:
		"title":
			_draw_title(t, dur)
		"static":
			_draw_static(t)
		"news":
			_draw_news(t, dur)
		"weather":
			_draw_weather(t, dur)
		"ad":
			_draw_ad(t, dur)
		"anime":
			_draw_anime(t, dur)
		"music":
			_draw_music(t, dur)
		"docu":
			_draw_docu(t, dur)
		"cook":
			_draw_cook(t, dur)
		"sport":
			_draw_sport(t, dur)
		"shop":
			_draw_shop(t, dur)
		"bars":
			_draw_bars(t, dur)
		"glitch":
			_draw_glitch(t)
		"black":
			_draw_black()
			return
		_:
			_draw_static(t)
	# 轻微整屏亮度呼吸（CRT 荧光粉感）
	var fl := 0.03 + 0.03 * sin(_t * 17.0 + sin(_t * 5.3) * 2.0)
	if _forced:
		fl = 0.0
	draw_rect(Rect2(0, 0, 512, 384), Color(1, 1, 1, max(0.0, fl)))
	# 扫描线 + 暗角 + 玻璃反光
	draw_texture(tx["scanlines"], Vector2.ZERO)
	# 手动换台 OSD（叠在扫描线上，保持清晰）
	if _osd_t > 0.0 and not _forced:
		_draw_osd(false)


## 手动换台过场：雪花 + 错位彩带 + 底部调谐进度条（固定 MANUAL_STATIC_TIME）
func _draw_manual_static() -> void:
	var t := _switch_elapsed
	var fi := int(t * 36.0)
	draw_texture_rect(tx["noise_%d" % (fi % 6)], Rect2(0, 0, 512, 384), false, Color(0.88, 0.86, 0.94))
	var roll := fposmod(t * 1700.0, 440.0) - 28.0
	draw_rect(Rect2(0, roll, 512, 26), Color(0.04, 0.03, 0.06, 0.40))
	draw_rect(Rect2(0, roll - 4.0, 512, 3), Color(1, 1, 1, 0.72))
	var cols := [Color("#FF4FA3"), Color("#3EE0FF"), Color("#FFE45E"), Color("#B78CFF")]
	for i in 2:
		var y := _hash01(float(fi) * 2.3 + float(i) * 9.1) * 220.0 + 40.0
		var c: Color = cols[(fi + i * 2) % cols.size()]
		draw_rect(Rect2(0, y, 512, 10.0 + float(i) * 8.0), Color(c, 0.55))
	# 调谐进度条
	var q := clampf(t / MANUAL_STATIC_TIME, 0.0, 1.0)
	draw_rect(Rect2(96, 306, 320, 30), Color(0.05, 0.04, 0.08, 0.84))
	draw_rect(Rect2(96, 306, 320, 3), Color(C_ROSE, 0.95))
	draw_string(_font_osd, Vector2(110, 328), "调 谐 中", HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color("#FFF6E8"))
	draw_rect(Rect2(200, 315, 180, 10), Color(0.24, 0.20, 0.28, 0.95))
	var bx := 200.0 + 170.0 * _ease_out(q)
	draw_rect(Rect2(round(bx), 312, 10, 16), Color("#FFE08A"))


## 拨天线雪花：比换台更亮，带扩散信号波纹（持续 _signal_t）
func _draw_signal_noise() -> void:
	var t := _signal_elapsed
	var fi := int(t * 38.0)
	draw_texture_rect(tx["noise_%d" % (fi % 6)], Rect2(0, 0, 512, 384), false, Color(0.94, 0.92, 0.98))
	for i in 4:
		var by := _hash01(float(fi) * 1.9 + float(i) * 7.3) * 360.0
		var bh := 8.0 + _hash01(float(fi) * 2.7 + float(i)) * 30.0
		draw_rect(Rect2(0, by, 512, bh), Color(0.05, 0.04, 0.08, 0.22 + 0.10 * float(i)))
		if i < 2:
			draw_rect(Rect2(0, by + bh * 0.5, 512, 3), Color(1, 1, 1, 0.55))
	for i in 3:
		var a := fposmod(t * 4.0 + float(i) / 3.0, 1.0)
		var r := 30.0 + a * 90.0
		draw_arc(Vector2(256, 192), r, -PI * 0.85, -PI * 0.15, 10, Color(1.0, 0.96, 0.9, (1.0 - a) * 0.55), 2.5)


## 电视 OSD：右上角墨底硬投影小牌（换台显示 CH + 频道名；拨天线显示「信号调整中…」）
func _draw_osd(signal_mode: bool) -> void:
	if not signal_mode and (_osd_t <= 0.0 or _osd_channel.is_empty()):
		return
	var a := 1.0
	var slide := 0.0
	if not signal_mode:
		var fade_in := clampf(_osd_anim / 0.12, 0.0, 1.0)
		var fade_out := clampf(_osd_t / 0.22, 0.0, 1.0)
		a = minf(fade_in, fade_out)
		slide = (1.0 - _ease_out(fade_in)) * 22.0
	if a <= 0.01:
		return
	var rect := Rect2(294.0 + slide, 18.0, 198.0, 56.0)
	draw_rect(Rect2(rect.position + Vector2(4, 4), rect.size), Color(C_ROSE, 0.9 * a))
	draw_rect(rect, Color(C_INK, 0.94 * a))
	draw_rect(Rect2(rect.position, Vector2(6, rect.size.y)), Color("#F2A9C4", a))
	if signal_mode:
		var dots := 1 + int(_signal_elapsed * 12.0) % 3
		var label := "信号调整中" + ".".repeat(dots)
		draw_string(_font_osd, rect.position + Vector2(18, 34), label, HORIZONTAL_ALIGNMENT_LEFT, -1, 18, Color(1, 0.97, 0.91, a))
		for i in 4:
			var bh := 6.0 + float(i) * 5.0
			var col := Color("#FFE08A", a) if i <= int(_signal_elapsed * 9.0) % 4 else Color(0.42, 0.36, 0.46, a)
			draw_rect(Rect2(rect.position + Vector2(136 + i * 10, 44 - bh), Vector2(6, bh)), col)
		return
	var num := String(_osd_channel.get("num", "--"))
	var nm := String(_osd_channel.get("name", ""))
	draw_string(_font_osd, rect.position + Vector2(16, 24), "CH", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color("#F2A9C4", a))
	draw_string(_font_osd, rect.position + Vector2(16, 48), num, HORIZONTAL_ALIGNMENT_LEFT, -1, 27, Color("#FFF6E8", a))
	draw_rect(Rect2(rect.position + Vector2(64, 12), Vector2(2, 32)), Color(0.95, 0.66, 0.77, 0.7 * a))
	draw_string(_font_osd, rect.position + Vector2(77, 42), nm, HORIZONTAL_ALIGNMENT_LEFT, -1, 19, Color("#FFF6E8", a))


func _draw_boot(p: float) -> void:
	# 0.0–0.42：黑屏中央一条白线向左右展开；0.42–1：上下撑开成雪花
	if p < 0.42:
		var q := p / 0.42
		var w: float = maxf(6.0, q * 512.0)
		draw_rect(Rect2(256.0 - w * 0.5, 190.0, w, 5.0), Color("#FFF8FF"))
		draw_rect(Rect2(256.0 - w * 0.2, 188.0, w * 0.4, 9.0), Color("#FFD9E8"))
	else:
		var q2 := clampf((p - 0.42) / 0.58, 0.0, 1.0)
		var h := 5.0 + (384.0 - 5.0) * (1.0 - pow(1.0 - q2, 3.0))
		var y0 := 192.0 - h * 0.5
		var n: Texture2D = tx["noise_%d" % (int(p * 40.0) % 6)]
		draw_texture_rect_region(n, Rect2(0, y0, 512, h), Rect2(0, 192.0 - h * 0.5, 512, h))
		draw_rect(Rect2(0, y0, 512, h), Color(1, 1, 1, (1.0 - q2) * 0.85))


func _draw_static(t: float) -> void:
	var idx := int(t * 26.0) % 6
	draw_texture_rect(tx["noise_%d" % idx], Rect2(0, 0, 512, 384), false)
	var by := fposmod(t * 1400.0, 520.0) - 68.0
	draw_rect(Rect2(0, by, 512, 44), Color(0.04, 0.03, 0.06, 0.30))
	draw_rect(Rect2(0, by - 6.0, 512, 3), Color(1, 1, 1, 0.35))


## 花屏：点击开始后的换台故障 —— 底噪 + 撕裂色带 + 错位噪块 + 滚动条 + 整屏色闪
## （每帧 42 次换样式，全部由 _forced_t 散列决定，截图可复现）
func _draw_glitch(t: float) -> void:
	var fi := int(t * 42.0)
	var seed := float(fi)
	var cols := [Color("#FF4FA3"), Color("#3EE0FF"), Color("#FFE45E"), Color("#B78CFF"), Color("#FFFFFF")]
	# 底噪（压暗一点，让色带和彩块更跳）
	draw_texture_rect(tx["noise_%d" % (fi % 6)], Rect2(0, 0, 512, 384), false, Color(0.70, 0.68, 0.76))
	# 大块彩条错位 ×3（每帧保证有几块明显的颜色在乱跳）
	for i in 3:
		var cc: Color = cols[(fi * 3 + i * 2) % cols.size()]
		var cy := _hash01(seed * 2.9 + float(i) * 17.3) * 384.0
		var ch := 22.0 + _hash01(seed * 4.7 + float(i) * 3.1) * 70.0
		var cw := 120.0 + _hash01(seed * 6.1 + float(i) * 8.9) * 260.0
		var cx := _hash01(seed * 7.3 + float(i) * 2.7) * maxf(1.0, 512.0 - cw * 0.5)
		draw_rect(Rect2(cx, cy, cw, ch), Color(cc, 0.62))
		draw_rect(Rect2(cx - 14.0, cy + ch * 0.35, cw + 40.0, ch * 0.22), Color(cc.lightened(0.45), 0.85))
	# 撕裂横带 ×8（彩色色带 / 错位彩色噪带 / 黑场 / 白细条）
	for i in 8:
		var h1 := _hash01(seed * 1.7 + float(i) * 13.1)
		var h2 := _hash01(seed * 2.3 + float(i) * 7.7)
		var h3 := _hash01(seed * 3.1 + float(i) * 5.3)
		var by := h1 * 384.0
		var bh := 6.0 + h2 * 34.0
		var mode := int(h3 * 400.0) % 4
		if i < 2:
			mode = 0   # 前两条必为彩色色带
		if mode == 0:
			var c: Color = cols[(fi + i * 2) % cols.size()]
			draw_rect(Rect2(0, by, 512, bh), Color(c, 0.82))
		elif mode == 1:
			var n: Texture2D = tx["noise_%d" % (int(h3 * 310.0) % 6)]
			var sh := 20.0 + h2 * 90.0
			var tint: Color = cols[(fi + i) % cols.size()]
			draw_texture_rect_region(n, Rect2(0, by, 512, bh), Rect2(sh, by, 512, bh), tint.lightened(0.35))
		elif mode == 2:
			draw_rect(Rect2(0, by, 512, bh), Color(0.04, 0.03, 0.06, 0.86))
		else:
			draw_rect(Rect2(0, by + bh * 0.5, 512, 3.0), Color(1, 1, 1, 0.9))
	# 错位噪块 ×5
	for i in 5:
		var bx := _hash01(seed * 4.1 + float(i) * 9.2) * 512.0
		var by2 := _hash01(seed * 5.3 + float(i) * 3.9) * 384.0
		var bw := 18.0 + _hash01(seed * 6.7 + float(i)) * 90.0
		var bh2 := 8.0 + _hash01(seed * 7.9 + float(i)) * 26.0
		var n2: Texture2D = tx["noise_%d" % ((fi + i * 3 + 1) % 6)]
		draw_texture_rect_region(n2, Rect2(bx, by2, bw, bh2), Rect2(fposmod(bx + 61.0, 512.0 - bw), by2 + 18.0, bw, bh2))
	# 滚动横线
	var roll := fposmod(t * 520.0, 470.0) - 40.0
	draw_rect(Rect2(0, roll, 512, 30), Color(0.04, 0.03, 0.06, 0.35))
	draw_rect(Rect2(0, roll - 4.0, 512, 3), Color(1, 1, 1, 0.55))
	# 偶发整屏变色闪
	var flash := _hash01(seed * 0.77)
	if flash > 0.58:
		var fc: Color = cols[int(flash * 530.0) % cols.size()]
		draw_rect(Rect2(0, 0, 512, 384), Color(fc, 0.20))


## 黑屏：整块近黑，只留一点 CRT 余辉（两条极淡的横向扫描痕）
func _draw_black() -> void:
	# r16：待机纯净黑屏（去掉旧版两条很淡的装饰线）
	draw_rect(Rect2(0, 0, 512, 384), Color("#050409"))


func _hash01(x: float) -> float:
	return fposmod(sin(x * 12.9898) * 43758.5453, 1.0)


func _ease_out(x: float) -> float:
	var c := clampf(x, 0.0, 1.0)
	return 1.0 - pow(1.0 - c, 3.0)


func _tex_alpha(name: String, pos: Vector2, a: float) -> void:
	var tex: Texture2D = tx[name]
	draw_texture_rect(tex, Rect2(pos.x, pos.y, tex.get_width(), tex.get_height()), false, Color(1, 1, 1, clampf(a, 0.0, 1.0)))


func _tex_centered(name: String, y: float, a: float = 1.0, xoff: float = 0.0) -> void:
	var tex: Texture2D = tx[name]
	_tex_alpha(name, Vector2(round((512.0 - tex.get_width()) * 0.5 + xoff), y), a)


# ------------------------------------------------------------------ 台标
func _draw_title(t: float, _dur: float) -> void:
	draw_texture(tx["tv_ident_bg"], Vector2.ZERO)
	# 标题：从稍大缩回 1.0 + 淡入
	var tq := _ease_out(t / 0.30)
	var s := 1.0 + 0.09 * (1.0 - tq)
	var a := clampf(t / 0.12, 0.0, 1.0)
	var tw: Texture2D = tx["title_w"]
	draw_set_transform(Vector2(256, 54.0 + tw.get_height() * 0.5), 0.0, Vector2(s, s))
	draw_texture_rect(tw, Rect2(-tw.get_width() * 0.5, -tw.get_height() * 0.5, tw.get_width(), tw.get_height()), false, Color(1, 1, 1, a))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# MUTE 字标 ×2
	var a2 := clampf((t - 0.16) / 0.2, 0.0, 1.0)
	draw_texture_rect(tx["title_mute"], Rect2(126, 238, 260, 70), false, Color(1, 1, 1, a2))
	# 底部小字
	var a3 := clampf((t - 0.28) / 0.22, 0.0, 1.0)
	_tex_centered("tv_title_footer", 330, a3)
	# 角标 + ON AIR（呼吸闪）
	_tex_alpha("tv_bug_title", Vector2(12, 12), 1.0)
	var onair: Texture2D = tx["tv_onair"]
	var oa := 0.72 + 0.28 * (0.5 + 0.5 * sin(t * 7.0))
	_tex_alpha("tv_onair", Vector2(512.0 - 12.0 - onair.get_width(), 12), oa)
	# 轻微闪烁的小像素点
	var sp := 0.35 + 0.65 * (0.5 + 0.5 * sin(t * 9.0))
	draw_rect(Rect2(40, 318, 8, 8), Color(0.95, 0.66, 0.77, sp))
	draw_rect(Rect2(468, 318, 8, 8), Color(1, 1, 1, 0.9 - sp * 0.6))


# ------------------------------------------------------------------ 未刊新闻
func _draw_news(t: float, dur: float) -> void:
	draw_texture(tx["tv_news_bg"], Vector2.ZERO)
	# 头条卡：前一半 / 后一半两张，带滑入
	var half := dur * 0.5
	var card_name := "tv_news_headline_1"
	var lt := t
	if t >= half:
		card_name = "tv_news_headline_2"
		lt = t - half
	var card: Texture2D = tx[card_name]
	var cq := _ease_out(lt / 0.20)
	var ca := clampf(lt / 0.10, 0.0, 1.0)
	var cx := 512.0 - 24.0 - card.get_width() + (1.0 - cq) * 44.0
	_tex_alpha(card_name, Vector2(round(cx), 56), ca)
	# 主播：轻微上下 + 眨眼
	var bt := fposmod(t, 2.1)
	var blink := bt > 1.84 and bt < 1.98
	var anchor_name := "tv_anchor_blink" if blink else "tv_anchor"
	var bob: float = round(sin(t * 2.4) * 2.0)
	draw_texture(tx[anchor_name], Vector2(52, 34.0 + bob))
	# 演播桌
	draw_texture(tx["tv_news_desk"], Vector2.ZERO)
	# 滚动字幕条
	draw_rect(Rect2(0, 340, 512, 44), C_INK)
	draw_rect(Rect2(0, 340, 512, 3), C_ROSE)
	var strip: Texture2D = tx["tv_ticker"]
	var tw := float(strip.get_width())
	var scroll := fposmod(t * 78.0, tw)
	draw_texture(strip, Vector2(-scroll, 346))
	draw_texture(strip, Vector2(-scroll + tw, 346))
	# 左右渐隐一点
	draw_rect(Rect2(0, 343, 10, 41), Color(0.15, 0.137, 0.176, 0.55))
	draw_rect(Rect2(502, 343, 10, 41), Color(0.15, 0.137, 0.176, 0.55))
	# 角标 / 时钟
	_tex_alpha("tv_bug_news", Vector2(12, 12), 1.0)
	var ck: Texture2D = tx["tv_clock"]
	_tex_alpha("tv_clock", Vector2(512.0 - 12.0 - ck.get_width(), 12), 1.0)
	# LIVE 红点（直接画在角标右侧）
	var ldot := 0.35 + 0.65 * (0.5 + 0.5 * sin(t * 6.5))
	draw_rect(Rect2(24, 52, 8, 8), Color(0.95, 0.30, 0.42, ldot))


# ------------------------------------------------------------------ 天气预报
func _draw_weather(t: float, dur: float) -> void:
	draw_texture(tx["tv_weather_bg"], Vector2.ZERO)
	_tex_alpha("tv_bug_weather", Vector2(12, 12), 1.0)
	# 标题牌
	var q := _ease_out(t / 0.25)
	_tex_alpha("tv_weather_title", Vector2(14, 54 - (1.0 - q) * 10.0), clampf(t / 0.12, 0.0, 1.0))
	# 云（在文字后面飘）
	var cb: Texture2D = tx["tv_cloud_big"]
	var cbx := 150.0 + sin(t * 0.9) * 10.0
	draw_texture_rect(cb, Rect2(cbx, 108.0 + sin(t * 1.4) * 3.0, cb.get_width(), cb.get_height()), false)
	var cs: Texture2D = tx["tv_cloud_small"]
	var csx := fposmod(430.0 - t * 22.0 + 120.0, 640.0) - 120.0
	draw_texture_rect(cs, Rect2(csx, 182.0 + sin(t * 1.8 + 1.0) * 3.0, cs.get_width(), cs.get_height()), false, Color(1, 1, 1, 0.92))
	# 太阳（轻微呼吸缩放）
	var sun: Texture2D = tx["tv_sun"]
	var ss := 1.0 + 0.035 * sin(t * 3.2)
	var sc := Vector2(28.0 + 68.0, 104.0 + 68.0)
	draw_set_transform(sc, 0.0, Vector2(ss, ss))
	draw_texture_rect(sun, Rect2(-68, -68, 136, 136), false)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# 温度 / 天气 / 小字
	var q2 := _ease_out(clampf((t - 0.08) / 0.28, 0.0, 1.0))
	_tex_alpha("tv_weather_temp", Vector2(286, 84 - (1.0 - q2) * 12.0), q2)
	var q3 := _ease_out(clampf((t - 0.16) / 0.28, 0.0, 1.0))
	_tex_alpha("tv_weather_cond", Vector2(300, 170 - (1.0 - q3) * 10.0), q3)
	_tex_alpha("tv_weather_info", Vector2(272, 214), q3)
	# 三日预报
	var q4 := _ease_out(clampf((t - 0.22) / 0.32, 0.0, 1.0))
	_tex_alpha("tv_weather_days", Vector2(18, 286 + (1.0 - q4) * 18.0), q4)
	# 小闪光
	for i in 3:
		var ph := float(i) * 2.1
		var a := 0.5 + 0.5 * sin(t * 5.0 + ph)
		if a > 0.4:
			var px := 214.0 + i * 84.0
			var py := 78.0 + (i % 2) * 14.0
			draw_rect(Rect2(px, py, 6, 6), Color(1, 1, 1, 0.85 * a))


# ------------------------------------------------------------------ 草莓牛奶广告
func _draw_ad(t: float, dur: float) -> void:
	draw_texture(tx["tv_ad_bg"], Vector2.ZERO)
	_tex_alpha("tv_bug_ad", Vector2(12, 12), 1.0)
	# 牛奶盒：弹跳
	var by := absf(sin(t * 3.3)) * 12.0
	draw_texture(tx["tv_milk"], Vector2(34, 92 - by))
	# 标题：入场弹一下
	var q := _ease_out(t / 0.26)
	var ts := 1.0 + 0.07 * (1.0 - q)
	var ttl: Texture2D = tx["tv_ad_title"]
	var tc := Vector2(226.0 + ttl.get_width() * 0.5, 58.0 + ttl.get_height() * 0.5)
	draw_set_transform(tc, 0.0, Vector2(ts, ts))
	draw_texture_rect(ttl, Rect2(-ttl.get_width() * 0.5, -ttl.get_height() * 0.5, ttl.get_width(), ttl.get_height()), false, Color(1, 1, 1, clampf(t / 0.12, 0.0, 1.0)))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# 副标题：呼吸
	var sub: Texture2D = tx["tv_ad_sub"]
	var ss := 1.0 + 0.035 * sin(t * 5.2)
	var sc := Vector2(250.0 + sub.get_width() * 0.5, 136.0 + sub.get_height() * 0.5)
	draw_set_transform(sc, 0.0, Vector2(ss, ss))
	draw_texture_rect(sub, Rect2(-sub.get_width() * 0.5, -sub.get_height() * 0.5, sub.get_width(), sub.get_height()), false, Color(1, 1, 1, clampf((t - 0.12) / 0.16, 0.0, 1.0)))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# 价格爆炸贴：摇摆
	var pr: Texture2D = tx["tv_ad_price"]
	var rot := deg_to_rad(7.0 * sin(t * 4.2))
	var ps := 1.0 + 0.045 * sin(t * 6.0)
	var pc := Vector2(384, 282)
	draw_set_transform(pc, rot, Vector2(ps, ps))
	draw_texture_rect(pr, Rect2(-86, -86, 172, 172), false, Color(1, 1, 1, clampf((t - 0.18) / 0.2, 0.0, 1.0)))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# 闪烁小星
	var pts := [Vector2(226, 250), Vector2(492, 54), Vector2(210, 86), Vector2(470, 372), Vector2(232, 330)]
	for i in pts.size():
		var a := 0.5 + 0.5 * sin(t * 6.0 + float(i) * 1.7)
		if a > 0.35:
			var col := Color(1, 1, 1, 0.9 * a) if i % 2 == 0 else Color(1.0, 0.88, 0.54, 0.95 * a)
			var p: Vector2 = pts[i]
			draw_rect(Rect2(p.x - 4, p.y, 9, 4), col)
			draw_rect(Rect2(p.x, p.y - 4, 4, 9), col)


# ------------------------------------------------------------------ 动画剧场
func _draw_anime(t: float, dur: float) -> void:
	draw_texture(tx["tv_cat_bg"], Vector2.ZERO)
	_tex_alpha("tv_bug_anime", Vector2(12, 12), 1.0)
	# 飘落的像素花瓣
	for i in 7:
		var ph := float(i) * 1.37
		var py := fposmod(t * 26.0 + float(i) * 57.0, 400.0) - 24.0
		var px := 40.0 + float(i) * 66.0 + sin(t * 1.6 + ph) * 18.0
		var a := 0.55 + 0.35 * sin(t * 2.2 + ph)
		draw_rect(Rect2(round(px), round(py), 7, 7), Color(0.96, 0.66, 0.78, a))
	# 白猫走过
	var catx := -150.0 + (t / dur) * (512.0 + 150.0 + 190.0)
	var frame := int(t * 7.0) % 2
	var cat_name := "tv_cat_1" if frame == 0 else "tv_cat_2"
	draw_texture(tx[cat_name], Vector2(round(catx), 186))
	# 标题
	var q := _ease_out(t / 0.28)
	_tex_alpha("tv_cat_title", Vector2(24, 50 - (1.0 - q) * 10.0), clampf(t / 0.14, 0.0, 1.0))
	_tex_alpha("tv_cat_sub", Vector2(24, 96), clampf((t - 0.15) / 0.2, 0.0, 1.0))


# ------------------------------------------------------------------ 信号测试
func _draw_bars(t: float, _dur: float) -> void:
	draw_texture(tx["tv_bars_bg"], Vector2.ZERO)
	_tex_alpha("tv_bug_bars", Vector2(12, 12), 1.0)
	# 扫描亮带
	var sy := fposmod(t * 150.0, 430.0) - 20.0
	draw_rect(Rect2(0, sy, 512, 12), Color(1, 1, 1, 0.16))
	# 跑来跑去的小方块（“信号”）
	var bx := 60.0 + 392.0 * (0.5 - 0.5 * cos(t * 3.4))
	draw_rect(Rect2(round(bx), 250, 14, 14), Color("#26232D"))
	draw_rect(Rect2(round(bx) + 3, 253, 8, 8), Color("#FFE08A"))


# =====================================================================
# 新增频道（程序化像素画面，不依赖额外贴图）
# =====================================================================
func _ctext(pos: Vector2, text: String, fsize: int, color: Color) -> void:
	## 以 pos.x 为中点、pos.y 为基线居中绘制一行字
	var tw := _font_osd.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize).x
	draw_string(_font_osd, Vector2(round(pos.x - tw * 0.5), round(pos.y)), text, HORIZONTAL_ALIGNMENT_LEFT, -1, fsize, color)


func _chip(pos: Vector2, w: float, h: float, bg: Color, text: String, fg: Color, fsize: int) -> void:
	draw_rect(Rect2(pos + Vector2(3, 3), Vector2(w, h)), Color(0, 0, 0, 0.25))
	draw_rect(Rect2(pos, Vector2(w, h)), bg)
	draw_rect(Rect2(pos, Vector2(5, h)), Color(1, 1, 1, 0.25))
	_ctext(Vector2(pos.x + w * 0.5 + 2.0, pos.y + h * 0.5 + fsize * 0.36), text, fsize, fg)


func _ellipse(c: Vector2, rx: float, ry: float, col: Color) -> void:
	draw_set_transform(c, 0.0, Vector2(1.0, ry / maxf(1.0, rx)))
	draw_circle(Vector2.ZERO, rx, col)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _pixnote(pos: Vector2, col: Color, a: float) -> void:
	var p := Vector2(round(pos.x), round(pos.y))
	var cc := Color(col, a)
	draw_circle(p, 6.0, cc)
	draw_rect(Rect2(p.x + 4, p.y - 22, 3, 22), cc)
	draw_rect(Rect2(p.x + 6, p.y - 23, 3, 6), cc)
	draw_rect(Rect2(p.x + 8, p.y - 19, 3, 6), cc)
	draw_rect(Rect2(p.x + 9, p.y - 14, 2, 5), cc)


# ------------------------------------------------------------------ 未刊音乐（CH 06）
func _draw_music(t: float, _dur: float) -> void:
	draw_rect(Rect2(0, 0, 512, 384), Color("#241733"))
	draw_rect(Rect2(0, 112, 512, 70), Color("#2E1C41"))
	draw_rect(Rect2(0, 182, 512, 126), Color("#3E2552"))
	draw_rect(Rect2(0, 306, 512, 78), Color("#1B1228"))
	draw_rect(Rect2(0, 306, 512, 3), Color("#F2A9C4", 0.55))
	# 聚光灯锥
	var cone_a := 0.10 + 0.05 * sin(t * 3.0)
	draw_colored_polygon(PackedVector2Array([Vector2(256, -22), Vector2(96, 310), Vector2(416, 310)]), Color(1.0, 0.72, 0.86, cone_a))
	# 黑胶唱片（旋转）
	var vc := Vector2(152, 190)
	var spin := t * 2.6
	draw_circle(vc, 108.0, Color("#0F0B16"))
	draw_circle(vc, 104.0, Color("#17111F"))
	for i in 4:
		draw_circle(vc, 92.0 - float(i) * 14.0, Color("#211929"), false, 2.0)
	draw_circle(vc, 102.0, Color("#2E2438"), false, 2.0)
	# 转起来的高光弧
	draw_arc(vc, 84.0, spin, spin + 0.65, 12, Color(1, 1, 1, 0.36), 4.0, true)
	draw_arc(vc, 70.0, spin + PI, spin + PI + 0.42, 10, Color(1, 0.78, 0.9, 0.34), 3.0, true)
	draw_arc(vc, 56.0, spin + 2.2, spin + 2.5, 8, Color(1, 1, 1, 0.22), 3.0, true)
	# 唱片芯（玫粉 / 奶黄每 1.8 秒换色）
	var label_col: Color = Color("#F2A9C4") if int(t / 1.8) % 2 == 0 else Color("#FFE08A")
	draw_circle(vc, 34.0, label_col)
	draw_circle(vc, 26.0, label_col.darkened(0.10))
	draw_circle(vc, 6.0, Color("#241733"))
	_ctext(vc + Vector2(0, 4.5), "MUTE", 11, Color("#241733"))
	# 唱臂
	draw_line(Vector2(338, 62), Vector2(262, 150), Color("#FFF6E8"), 8.0)
	draw_line(Vector2(338, 62), Vector2(262, 150), Color("#C7B5C0"), 2.5)
	draw_circle(Vector2(338, 62), 15.0, Color("#FFF6E8"))
	draw_circle(Vector2(338, 62), 7.0, Color("#C2427E"))
	draw_rect(Rect2(248, 144, 28, 18), Color("#FFF6E8"))
	draw_rect(Rect2(254, 158, 16, 8), Color("#C2427E"))
	# 均衡器（18 根，随节拍跳）
	var eq_cols := [Color("#F2A9C4"), Color("#FFE08A"), Color("#8FD3F4"), Color("#B78CFF")]
	for i in 18:
		var ph := float(i) * 0.73
		var h := 24.0 + 64.0 * absf(sin(t * 4.6 + ph)) * (0.45 + 0.55 * absf(sin(t * 2.3 + ph * 1.7)))
		var c: Color = eq_cols[(i / 3 + int(t * 2.0)) % eq_cols.size()]
		draw_rect(Rect2(300.0 + float(i) * 10.0, 304.0 - h, 7.0, h), c)
		draw_rect(Rect2(300.0 + float(i) * 10.0, 304.0 - h - 4.0, 7.0, 4.0), c.lightened(0.4))
	draw_rect(Rect2(296, 304, 186, 3), Color("#5A3E6E"))
	# 飘起的音符
	for i in 6:
		var a := fposmod(t * 0.42 + float(i) / 6.0, 1.0)
		var npos := Vector2(74.0 + float(i) * 74.0 + sin(t * 2.0 + float(i)) * 14.0, 296.0 - a * 250.0)
		var na := (1.0 - a) * clampf(a * 6.0, 0.0, 1.0)
		_pixnote(npos, Color("#FFF6E8") if i % 2 == 0 else Color("#FFE08A"), na * 0.9)
	# 角标 + 歌名卡
	_chip(Vector2(12, 12), 116, 30, Color("#C2427E"), "♪ 未刊音乐", Color("#FFF6E8"), 15)
	_chip(Vector2(396, 12), 104, 30, Color(0.1, 0.07, 0.14, 0.82), "MV 首播", Color("#F2A9C4"), 14)
	draw_rect(Rect2(12, 50, 264, 48), Color(0.08, 0.06, 0.12, 0.74))
	draw_rect(Rect2(12, 50, 4, 48), Color("#FFE08A"))
	draw_string(_font_osd, Vector2(26, 72), "♪ 晚风信号", HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color("#FFF6E8"))
	draw_string(_font_osd, Vector2(26, 91), "点歌台 · 高三(4)班 林晚", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color("#F2A9C4"))
	# 底部播放条
	draw_rect(Rect2(0, 344, 512, 40), Color(0.08, 0.06, 0.12, 0.92))
	draw_rect(Rect2(20, 360, 326, 6), Color(0.30, 0.25, 0.36, 0.95))
	var prog := clampf(0.28 + t / 12.0, 0.0, 1.0)
	draw_rect(Rect2(20, 360, 326.0 * prog, 6), Color("#F2A9C4"))
	draw_circle(Vector2(20.0 + 326.0 * prog, 363), 6.0, Color("#FFF6E8"))
	draw_string(_font_osd, Vector2(360, 369), "01:%02d / 03:46" % (12 + int(t)), HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color("#FFF6E8"))


# ------------------------------------------------------------------ 山海纪行（CH 07）
func _draw_docu(t: float, _dur: float) -> void:
	# 暮色天空：6 段渐变
	var sky := [Color("#2B2A52"), Color("#4A3A6E"), Color("#7C4B7C"), Color("#B8647C"), Color("#E58A74"), Color("#FFC98E")]
	for i in 6:
		draw_rect(Rect2(0, float(i) * 42.0, 512, 42.5), sky[i])
	# 落日
	var sun_y := 152.0 + t * 7.0
	for i in 3:
		draw_circle(Vector2(356, sun_y), 62.0 + float(i) * 14.0, Color(1.0, 0.86, 0.6, 0.05 + 0.04 * float(2 - i)))
	draw_circle(Vector2(356, sun_y), 54.0, Color("#FFE7B0"))
	# 飞鸟
	for i in 4:
		var bx := fposmod(t * 26.0 + float(i) * 37.0 + 60.0, 560.0) - 24.0
		var by := 78.0 + float(i) * 15.0 + sin(t * 2.0 + float(i)) * 6.0
		var wing := 5.0 + 3.0 * sin(t * 7.0 + float(i) * 1.3)
		draw_line(Vector2(bx - 9, by - wing), Vector2(bx, by), Color("#2B2A52"), 2.0)
		draw_line(Vector2(bx, by), Vector2(bx + 9, by - wing), Color("#2B2A52"), 2.0)
	# 远山剪影 + 山脊亮边
	draw_colored_polygon(PackedVector2Array([Vector2(0, 258), Vector2(58, 206), Vector2(108, 232), Vector2(182, 168), Vector2(258, 228), Vector2(326, 190), Vector2(402, 226), Vector2(466, 186), Vector2(512, 214), Vector2(512, 322), Vector2(0, 322)]), Color("#5C4276"))
	draw_polyline(PackedVector2Array([Vector2(0, 258), Vector2(58, 206), Vector2(108, 232), Vector2(182, 168), Vector2(258, 228), Vector2(326, 190), Vector2(402, 226), Vector2(466, 186), Vector2(512, 214)]), Color(1.0, 0.82, 0.72, 0.55), 2.0)
	draw_colored_polygon(PackedVector2Array([Vector2(0, 282), Vector2(84, 240), Vector2(156, 268), Vector2(232, 232), Vector2(312, 276), Vector2(390, 246), Vector2(512, 280), Vector2(512, 330), Vector2(0, 330)]), Color("#3D3259"))
	# 近处河岸 + 河面
	draw_rect(Rect2(0, 296, 512, 38), Color("#253348"))
	draw_rect(Rect2(0, 330, 512, 54), Color("#2F5876"))
	draw_rect(Rect2(0, 330, 512, 4), Color("#6FA0B8"))
	for i in 9:
		var wy := 338.0 + float(i) * 5.5
		var ww := 16.0 + absf(sin(t * 2.2 + float(i) * 1.4)) * 46.0
		var wx := 356.0 - ww * 0.5 + sin(t * 1.6 + float(i)) * 6.0
		draw_rect(Rect2(round(wx), round(wy), round(ww), 3.0), Color(1.0, 0.84, 0.62, 0.42 + 0.25 * sin(t * 3.0 + float(i))))
	for i in 7:
		var sx := fposmod(t * 14.0 + float(i) * 83.0, 520.0) - 8.0
		var sy2 := 342.0 + float(i % 4) * 10.0
		draw_rect(Rect2(round(sx), round(sy2), 22, 2), Color(0.82, 0.93, 0.98, 0.35))
	# 岸边小镇：亮着窗的小屋
	draw_rect(Rect2(420, 266, 34, 22), Color("#1E2A3C"))
	draw_colored_polygon(PackedVector2Array([Vector2(416, 266), Vector2(437, 248), Vector2(458, 266)]), Color("#1E2A3C"))
	draw_rect(Rect2(430, 273, 8, 8), Color("#FFD98A"))
	draw_rect(Rect2(446, 273, 6, 6), Color("#FFD98A", 0.7 + 0.3 * sin(t * 4.0)))
	draw_rect(Rect2(464, 274, 26, 14), Color("#1A2434"))
	draw_colored_polygon(PackedVector2Array([Vector2(461, 274), Vector2(477, 260), Vector2(493, 274)]), Color("#1A2434"))
	draw_rect(Rect2(474, 278, 6, 6), Color("#FFD98A", 0.8 + 0.2 * sin(t * 3.1 + 1.0)))
	# 角标 + 片名
	_chip(Vector2(12, 12), 112, 28, Color("#C2427E"), "纪录 · 山海", Color("#FFF6E8"), 14)
	_chip(Vector2(374, 12), 126, 28, Color(0.08, 0.07, 0.14, 0.72), "第 3 集 · 暮色", Color("#FFE0B8"), 13)
	var q := _ease_out(t / 0.35)
	draw_rect(Rect2(24, 54 - (1.0 - q) * 8.0, 6, 46), Color("#FFD9A0"))
	draw_string(_font_osd, Vector2(40, 74 - (1.0 - q) * 8.0), "暮色里的山脊", HORIZONTAL_ALIGNMENT_LEFT, -1, 30, Color("#FFF6E8"))
	draw_string(_font_osd, Vector2(41, 96 - (1.0 - q) * 8.0), "M O U N T A I N   J O U R N E Y", HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color(1, 0.9, 0.8, 0.82))
	# 底部字幕条
	var cap_a := clampf((t - 0.25) / 0.3, 0.0, 1.0)
	draw_rect(Rect2(0, 350, 512, 34), Color(0.07, 0.06, 0.10, 0.74 * cap_a))
	_ctext(Vector2(256, 373), "「风从山口吹下来的时候，整座小镇的窗都亮了。」", 17, Color(1.0, 0.96, 0.88, cap_a))


# ------------------------------------------------------------------ 深夜食堂（CH 08）
func _draw_cook(t: float, _dur: float) -> void:
	draw_rect(Rect2(0, 0, 512, 384), Color("#3A2430"))
	for iy in 4:
		for ix in 8:
			if (ix + iy) % 2 == 0:
				draw_rect(Rect2(float(ix) * 64.0, float(iy) * 40.0, 64, 40), Color("#452C38"))
	draw_rect(Rect2(0, 160, 512, 224), Color("#B97850"))
	draw_rect(Rect2(0, 160, 512, 6), Color("#8E5538"))
	draw_rect(Rect2(0, 166, 512, 4), Color(1, 0.92, 0.8, 0.18))
	# 垫布
	draw_rect(Rect2(66, 288, 256, 72), Color("#E9C79F"))
	draw_rect(Rect2(66, 288, 256, 10), Color("#D5A77A"))
	for i in 5:
		draw_rect(Rect2(86 + i * 46, 312, 22, 4), Color("#C25B7E", 0.6))
		draw_rect(Rect2(98 + i * 46, 326, 22, 4), Color("#C25B7E", 0.45))
	# 热气
	for i in 4:
		var a := fposmod(t * 0.5 + float(i) * 0.25, 1.0)
		var sy := 200.0 - a * 130.0
		var sx := 148.0 + float(i) * 26.0 + sin(t * 2.4 + float(i) * 1.7) * 12.0
		var sa := (1.0 - a) * clampf(a * 5.0, 0.0, 1.0) * 0.7
		draw_rect(Rect2(round(sx), round(sy), 12, 16), Color(1, 1, 1, sa))
		draw_rect(Rect2(round(sx) - 5, round(sy) + 5, 22, 8), Color(1, 1, 1, sa))
		draw_rect(Rect2(round(sx) + 2, round(sy) - 8, 8, 10), Color(1, 1, 1, sa * 0.8))
	# 碗
	draw_colored_polygon(PackedVector2Array([Vector2(84, 236), Vector2(292, 236), Vector2(266, 306), Vector2(110, 306)]), Color("#F6EFE6"))
	draw_rect(Rect2(110, 306, 156, 8), Color("#E3D6C8"))
	draw_rect(Rect2(130, 314, 116, 6), Color("#CFC0B2"))
	# 碗沿 + 汤面
	_ellipse(Vector2(188, 236), 104.0, 26.0, Color("#E0609A"))
	_ellipse(Vector2(188, 234), 94.0, 21.0, Color("#F7C27A"))
	# 配料：蛋、叉烧、葱花
	_ellipse(Vector2(144, 238), 22.0, 10.0, Color("#FFF6E8"))
	_ellipse(Vector2(144, 237), 10.0, 5.0, Color("#FFC24A"))
	_ellipse(Vector2(228, 242), 20.0, 9.0, Color("#B96B4A"))
	_ellipse(Vector2(232, 240), 14.0, 6.0, Color("#D48A62"))
	_ellipse(Vector2(196, 245), 16.0, 7.0, Color("#F6E2CF"))
	for i in 4:
		draw_circle(Vector2(174 + i * 12, 248 + (i % 2) * 4), 3.0, Color("#7BBE8E"))
	# 面条（被筷子挑起来）
	var lift := 14.0 + 8.0 * sin(t * 3.2)
	var noodle_top := Vector2(244, 188 - lift * 0.5)
	for i in 6:
		var nx := 204.0 + float(i) * 8.0
		var pts := PackedVector2Array()
		for k in 6:
			var u := float(k) / 5.0
			var px := lerpf(nx, noodle_top.x + (float(i) - 2.5) * 4.0, u) + sin(u * 9.0 + t * 6.0 + float(i)) * 5.0
			var py := lerpf(236.0, noodle_top.y, u)
			pts.append(Vector2(px, py))
		draw_polyline(pts, Color("#FFE9A8"), 3.0)
	# 筷子
	draw_line(Vector2(310, 52), Vector2(252, 186 - lift * 0.3), Color("#6B3F2E"), 5.0)
	draw_line(Vector2(322, 58), Vector2(262, 186 - lift * 0.3), Color("#6B3F2E"), 5.0)
	# 食谱卡
	draw_rect(Rect2(344, 76, 150, 196), Color(0.08, 0.05, 0.08, 0.35))
	draw_rect(Rect2(338, 70, 150, 196), Color("#FFF6E8"))
	draw_rect(Rect2(338, 70, 150, 40), Color("#C2427E"))
	_ctext(Vector2(413, 98), "深 夜 食 堂", 20, Color("#FFF6E8"))
	_ctext(Vector2(413, 134), "番茄鸡蛋面", 17, Color("#26232D"))
	draw_rect(Rect2(354, 144, 118, 2), Color("#E6D6C2"))
	var steps := ["① 水开下面", "② 淋蛋液撒葱花", "③ 关火焖三十秒"]
	for i in 3:
		var sa2 := clampf((t - 0.15 - float(i) * 0.25) / 0.25, 0.0, 1.0)
		draw_string(_font_osd, Vector2(354, 168 + i * 26.0), steps[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(0.15, 0.13, 0.18, sa2))
	draw_rect(Rect2(354, 232, 118, 1), Color("#E6D6C2"))
	_ctext(Vector2(413, 250), "¥ 12 · 暖胃", 15, Color("#C2427E"))
	# 角标
	_chip(Vector2(12, 12), 84, 28, Color("#C2427E"), "美食", Color("#FFF6E8"), 15)
	_chip(Vector2(402, 12), 98, 28, Color(0.08, 0.05, 0.08, 0.72), "营业中", Color("#FFE08A"), 14)
	# 底部跑马字幕
	draw_rect(Rect2(0, 344, 512, 40), Color(0.12, 0.07, 0.09, 0.92))
	draw_rect(Rect2(0, 344, 512, 3), Color("#FFE08A"))
	var msg := "今日营业到凌晨两点 · 招牌菜：番茄鸡蛋面 ¥12 · 加蛋另算 ¥2 · 热汤免费续"
	var mw := _font_osd.get_string_size(msg, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x
	var mx := 520.0 - fposmod(t * 58.0 + 250.0, mw + 520.0)
	draw_string(_font_osd, Vector2(round(mx), 369), msg, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color("#FFF6E8"))


# ------------------------------------------------------------------ 校园体育（CH 09）
func _draw_sport(t: float, _dur: float) -> void:
	draw_rect(Rect2(0, 0, 512, 384), Color("#8FD3F4"))
	draw_rect(Rect2(0, 118, 512, 78), Color("#BFE6FA"))
	# 云
	for i in 3:
		var cx := fposmod(60.0 + float(i) * 190.0 - t * 9.0, 600.0) - 40.0
		draw_rect(Rect2(cx, 46 + i * 22, 70, 14), Color(1, 1, 1, 0.85))
		draw_rect(Rect2(cx + 14, 36 + i * 22, 42, 12), Color(1, 1, 1, 0.85))
	# 看台 + 观众小人
	draw_rect(Rect2(0, 150, 512, 74), Color("#6C7FA6"))
	for r in 3:
		draw_rect(Rect2(0, 160 + r * 22.0, 512, 4), Color(0.2, 0.24, 0.36, 0.35))
	var fan_cols := [Color("#FFD95E"), Color("#F2A9C4"), Color("#FFF6E8"), Color("#8FD3F4")]
	for i in 26:
		var fx := float(i) * 21.0 + 8.0
		var fy := 168.0 + float(i % 3) * 20.0
		var wave := 2.0 * sin(t * 6.0 + float(i) * 0.7)
		draw_rect(Rect2(fx, fy + wave, 9, 9), fan_cols[i % 4])
	# 广告牌
	draw_rect(Rect2(0, 224, 512, 22), Color("#FFF6E8"))
	draw_rect(Rect2(0, 224, 512, 3), Color("#C2427E"))
	_ctext(Vector2(256, 241), "未 刊 载 第 十 二 届 校 运 会", 15, Color("#C2427E"))
	# 跑道与分道线
	draw_rect(Rect2(0, 246, 512, 138), Color("#D9694E"))
	for i in 4:
		draw_rect(Rect2(0, 282.0 + float(i) * 34.0, 512, 3), Color(1, 0.95, 0.9, 0.75))
	# 栏架（向左滚动）
	var hx := 520.0 - fposmod(t * 132.0, 660.0)
	var runner_x := 188.0
	var near := clampf(1.0 - absf(hx - runner_x) / 64.0, 0.0, 1.0)
	var jump := 34.0 * sin(near * PI * 0.5)
	var hip_y := 284.0 - jump
	# 影子
	_ellipse(Vector2(runner_x, 316), 30.0 - jump * 0.25, 8.0, Color(0.2, 0.1, 0.08, 0.28 - jump * 0.003))
	# 栏架
	draw_rect(Rect2(hx - 3, 270 - jump * 0.0, 5, 44), Color("#FFF6E8"))
	draw_rect(Rect2(hx + 31, 270, 5, 44), Color("#FFF6E8"))
	draw_rect(Rect2(hx - 6, 268, 46, 8), Color("#FFF6E8"))
	draw_rect(Rect2(hx - 6, 271, 46, 3), Color("#C2427E"))
	# 选手（像素小人：摆臂 + 迈腿 + 马尾）
	var sw := sin(t * 10.0)
	draw_set_transform(Vector2(runner_x - 2, hip_y - 6), sw * 0.9, Vector2.ONE)
	draw_rect(Rect2(-4, 0, 8, 24), Color("#FFD9B8"))
	draw_set_transform(Vector2(runner_x - 2, hip_y - 6), -sw * 0.9, Vector2.ONE)
	draw_rect(Rect2(-4, 0, 8, 24), Color("#E8B996"))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	draw_rect(Rect2(runner_x - 11, hip_y - 36, 22, 32), Color("#FFE08A"))
	draw_rect(Rect2(runner_x - 5, hip_y - 30, 12, 14), Color("#C2427E"))
	draw_set_transform(Vector2(runner_x - 10, hip_y - 33), -sw * 0.85, Vector2.ONE)
	draw_rect(Rect2(-3, 0, 6, 21), Color("#FFD9B8"))
	draw_set_transform(Vector2(runner_x + 10, hip_y - 33), sw * 0.85, Vector2.ONE)
	draw_rect(Rect2(-3, 0, 6, 21), Color("#E8B996"))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	draw_rect(Rect2(runner_x - 11, hip_y - 58, 22, 22), Color("#FFD9B8"))
	draw_rect(Rect2(runner_x - 12, hip_y - 64, 24, 9), Color("#3A2E3E"))
	draw_rect(Rect2(runner_x - 19, hip_y - 54, 8, 14), Color("#3A2E3E"))
	# 号码布飘动的小尘点
	for i in 4:
		var da := fposmod(t * 1.4 + float(i) * 0.25, 1.0)
		draw_rect(Rect2(runner_x - 18 - da * 34.0, 314 - da * 8.0, 5, 5), Color(1, 0.92, 0.82, (1.0 - da) * 0.7))
	# 记分牌
	draw_rect(Rect2(292, 10, 208, 52), Color(0.10, 0.09, 0.14, 0.9))
	draw_rect(Rect2(292, 10, 208, 4), Color("#FFD95E"))
	draw_string(_font_osd, Vector2(302, 30), "高三(2)", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color("#FFF6E8"))
	draw_string(_font_osd, Vector2(430, 30), "高三(5)", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color("#FFF6E8"))
	draw_string(_font_osd, Vector2(372, 34), "2", HORIZONTAL_ALIGNMENT_LEFT, -1, 26, Color("#FFD95E"))
	draw_string(_font_osd, Vector2(392, 32), ":", HORIZONTAL_ALIGNMENT_LEFT, -1, 22, Color("#FFF6E8"))
	draw_string(_font_osd, Vector2(404, 34), "1", HORIZONTAL_ALIGNMENT_LEFT, -1, 26, Color("#FFD95E"))
	draw_string(_font_osd, Vector2(302, 52), "女子 4×100 接力", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color("#F2A9C4"))
	draw_string(_font_osd, Vector2(448, 52), "67:%02d" % (30 + int(t)), HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color("#FFF6E8"))
	# 直播角标
	_chip(Vector2(12, 12), 118, 28, Color("#C2427E"), "直播 · 体育", Color("#FFF6E8"), 14)
	var ld := 0.35 + 0.65 * (0.5 + 0.5 * sin(t * 6.5))
	draw_circle(Vector2(24, 54), 5.0, Color(1.0, 0.35, 0.5, ld))
	# 底部解说条
	draw_rect(Rect2(0, 344, 512, 40), Color(0.10, 0.09, 0.14, 0.92))
	draw_rect(Rect2(0, 344, 512, 3), Color("#FFD95E"))
	draw_string(_font_osd, Vector2(16, 369), "「最后一棒！她超过了两个人——」", HORIZONTAL_ALIGNMENT_LEFT, -1, 17, Color("#FFF6E8"))
	draw_rect(Rect2(438, 356, 58, 20), Color("#C2427E"))
	_ctext(Vector2(467, 371), "解说台", 12, Color("#FFF6E8"))


# ------------------------------------------------------------------ 电视购物（CH 10）
func _draw_shop(t: float, _dur: float) -> void:
	# 放射状太阳纹背景（缓慢旋转）
	var c := Vector2(250, 196)
	for i in 12:
		var a0 := float(i) * TAU / 12.0 + t * 0.22
		var a1 := a0 + TAU / 12.0
		var col := Color("#FFD14F") if i % 2 == 0 else Color("#FFE58E")
		draw_colored_polygon(PackedVector2Array([c, c + Vector2(cos(a0), sin(a0)) * 640.0, c + Vector2(cos(a1), sin(a1)) * 640.0]), col)
	# 商品展台卡片
	var bob := sin(t * 3.0) * 5.0
	draw_rect(Rect2(110, 84, 190, 232), Color(0.4, 0.12, 0.2, 0.25))
	draw_rect(Rect2(104, 78, 190, 232), Color("#FFF6E8"))
	draw_rect(Rect2(104, 78, 190, 232), Color("#C2427E"), false, 3.0)
	# 商品：会自己翻页的稿纸本（左右摇）
	draw_set_transform(Vector2(199, 190 + bob * 0.5), deg_to_rad(4.0 * sin(t * 2.6)), Vector2.ONE)
	draw_rect(Rect2(-60, -80, 128, 164), Color("#5A3A2E"))
	draw_rect(Rect2(-66, -86, 128, 164), Color("#E05B97"))
	draw_rect(Rect2(-48, -72, 102, 140), Color("#FFF8EC"))
	for i in 6:
		draw_rect(Rect2(-34, -52 + i * 19.0, 76, 2), Color("#E6D6C2"))
	draw_rect(Rect2(-34, -64, 48, 6), Color("#C2427E"))
	for i in 7:
		draw_rect(Rect2(-74, -74 + i * 22.0, 18, 8), Color("#FFF6E8"))
		draw_rect(Rect2(-74, -74 + i * 22.0, 18, 8), Color("#B9A7B4"), false, 1.0)
	draw_rect(Rect2(24, 46, 22, 16), Color("#FFE08A"))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	_ctext(Vector2(199, 300), "会自己翻页的稿纸本", 16, Color("#26232D"))
	# 价格爆炸贴
	var pc := Vector2(392, 150)
	var pulse := 1.0 + 0.06 * sin(t * 6.0)
	draw_set_transform(pc, deg_to_rad(8.0 * sin(t * 3.0)), Vector2(pulse, pulse))
	draw_circle(Vector2.ZERO, 66.0, Color("#FFF6E8"))
	draw_circle(Vector2.ZERO, 66.0, Color("#C2427E"), false, 4.0)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	_ctext(pc + Vector2(0, -4), "¥19.9", 31, Color("#C2427E"))
	_ctext(pc + Vector2(0, 28), "原价 ¥39.9", 13, Color("#7A6C78"))
	draw_line(pc + Vector2(-34, 23), pc + Vector2(34, 23), Color("#C2427E"), 2.0)
	# 最后 3 件！小牌（左右摇摆）
	draw_set_transform(Vector2(420, 268), deg_to_rad(-6.0 + 6.0 * sin(t * 4.4)), Vector2.ONE)
	draw_rect(Rect2(-58, -22, 116, 44), Color("#26232D"))
	draw_rect(Rect2(-54, -18, 108, 36), Color("#FFE08A"))
	_ctext(Vector2(0, 7), "最后 3 件！", 20, Color("#26232D"))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# 闪光小星
	var pts := [Vector2(328, 100), Vector2(466, 60), Vector2(332, 232), Vector2(94, 60), Vector2(86, 172), Vector2(474, 200)]
	for i in pts.size():
		var a := 0.5 + 0.5 * sin(t * 6.0 + float(i) * 1.7)
		if a > 0.35:
			var sc := Color(1, 1, 1, 0.9 * a) if i % 2 == 0 else Color(1.0, 0.93, 0.62, 0.95 * a)
			var p: Vector2 = pts[i]
			draw_rect(Rect2(p.x - 5, p.y, 11, 4), sc)
			draw_rect(Rect2(p.x, p.y - 5, 4, 11), sc)
	# 角标
	_chip(Vector2(12, 12), 100, 28, Color("#C2427E"), "电视购物", Color("#FFF6E8"), 14)
	var blink := 0.55 + 0.45 * sin(t * 7.0)
	_chip(Vector2(388, 12), 112, 28, Color(0.10, 0.09, 0.14, 0.86), "限时特惠", Color(1.0, 0.88, 0.4, blink), 14)
	# 底部订购条
	draw_rect(Rect2(0, 344, 512, 40), Color(0.10, 0.09, 0.14, 0.92))
	draw_rect(Rect2(0, 344, 512, 3), Color("#C2427E"))
	_ctext(Vector2(256, 370), "订购热线 400-000-0000 · 前 10 位加送贴纸一张", 16, Color("#FFF6E8"))