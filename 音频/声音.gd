extends Node
## Mute（未刊载）· 声音总控（autoload 名：Sound，挂在 /root/Sound）
## ------------------------------------------------------------------
## 统一管理全部声音（r13：五路独立总线 + 全 3D 定位 + 软遮挡 / 绕射近似 + 全 CC0 录音配乐）：
##   · 总线：Master ←「音乐」「环境」「音效」「电视底噪」「界面」，五路各自 0~100% 连续可调
##        另有两条内部遮挡支路「音效·遮挡」→「音效」、「环境·遮挡」→「环境」，各挂一个低通滤波器；
##        3D 声源由「干声 + 湿声」两个同步播放器组成：干声走公开总线，湿声走低通遮挡支路（模拟绕射 / 透墙低频），
##        按平滑后的遮挡度做等功率交叉淡化（见「遮挡」一节）
##   · 配乐：双播放器交叉淡入淡出（bgm_title 40 s / bgm_field 44 s，CC0 真实录音音乐等功率环形无缝）
##   · 2D 一次性音效池（仅剩进入过场 enter_black / enter_riser 与无 3D 舞台时的兜底）
##   · 舞台 3D 声音（启动页书桌的 3D 视口世界，由 启动页.gd 调 setup_stage3d 登记）：
##       - 电视雪花底噪 tv_static_loop：AudioStreamPlayer3D 放在电视屏幕位置，走「电视底噪」总线
##       - 电视音效 tv_*：3D 声源放在电视位置；桌面小物 fx_*：3D 声源放在各自模型的世界坐标
##       - 界面音 ui_*：3D 声源放在当前相机前方 UI_NEAR 米处（跟随镜头、居中满音量），走「界面」总线
##       - r17 窗外天气环境声：rain / wind / snow 三路 3D 循环（weather_rain_loop / weather_wind_loop / weather_snow_loop）
##         放在窗外（舞台 props["weather"]），走「环境」总线；set_stage_weather_ambience(rain, wind, snow) 给目标 0..1，
##         _process 里按 WEATHER_FADE_S 秒平滑淡入淡出；雷声 weather_thunder_1..3（WEATHER_KEYS）→ 窗外位置 3D（「环境」）；
##         拉帘声 curtain_slide（FX_KEYS，props["curtain_slide"]）→ 窗外位置 3D（「音效」）
##       - r18 电视频道音效：
##         · 11 个频道专属片头音 tv_ident_*（新增 music / docu / cook / sport / shop）；
##         · 11 条「节目音」循环 tv_prog_<频道>（_loops，时长 = 该频道段时长）：同一时刻只播一条，由
##           电视节目.gd 每帧调 tv_program_target(key, gain) 指定；3D 声源挂在电视屏幕位置（无舞台时 2D 兜底），
##           启停按 TV_PROG_FADE_S 秒淡入淡出，音量 = gain（受「音效」总线管）。
##   · 试玩场 3D 一次性音效池：16 组「干 + 湿」播放器（脚步 / 跳跃 / 落地 / 试玩场界面的 ui_* 也走这里）
##   · 试玩场 3D 环境声：
##       - 夜风 field_air_loop：AIR_POINTS 六个固定点位各一组「干 + 湿」3D 循环声源（单声道流）
##       - 提灯 lantern_loop：一组「干 + 湿」3D 循环声源，每物理帧跟随 自由移动.gd 登记的提灯节点
##   · 遮挡（r13：多射线 + 平滑 + 等功率交叉淡化）：
##       - 每个物理帧从当前相机向每个在播 3D 声源打 OCC_RAYS=5 条射线（中心 + 上下左右偏移 OCC_RADIUS 米），
##         命中比例 0.2 / 0.4 / 0.6 / 0.8 / 1.0 即目标遮挡度（不再是 0/1 二值）
##       - 遮挡度按 OCC_ATTACK / OCC_RELEASE 秒线性趋近：干声 cos(occ·π/2)、湿声 sin(occ·π/2) 等功率交叉淡化，
##         不会在遮挡边界「啪」地硬切；湿声走低通支路（850 / 650 Hz）并压低 OCCLUSION_DB，满遮挡时仍保留低频残余，
##         作为绕射 / 透墙的近似（不做真正的边缘衍射建模）
##   · 试玩场：enter_field() 淡入；暂停时整体压低到 42%（duck）
##   · 音量偏好：user://settings.cfg 的 [audio] music_vol / amb_vol / sfx_vol / tv_vol / ui_vol（连续 0~1，
##        保留其它段；旧配置缺项时用默认值：0.6 / 0.8 / 1.0 / 0.7 / 0.8）
## 调用方式：各场景脚本先 get_node_or_null("/root/Sound") 存到 _snd，再 _snd.play_sfx("ui_click") /
##   _snd.play_sfx_3d("jump", pos) / _snd.play_step_3d(run, pos) / _snd.play_music("title") / _snd.enter_field() ...
## （不用全局标识符直接写 autoload 名：烘焙器 scripts/*.gd 以 -s 运行时不注册 autoload，动态取用可保证脚本照常加载）
## 自检（--selftest）不读写用户 settings.cfg，并从默认音量起步。

const AUDIO_DIR := "res://音频/"
const SETTINGS_PATH := "user://settings.cfg"
const BUS_MUSIC := "音乐"
const BUS_AMB := "环境"
const BUS_SFX := "音效"
const BUS_TV := "电视底噪"
const BUS_UI := "界面"
const BUS_AMB_OCC := "环境·遮挡"
const BUS_SFX_OCC := "音效·遮挡"
const MAIN_BUSES: Array[String] = ["音乐", "环境", "音效", "电视底噪", "界面"]

const DEFAULT_MUSIC := 0.6
const DEFAULT_AMB := 0.8
const DEFAULT_SFX := 1.0
const DEFAULT_TV := 0.7
const DEFAULT_UI := 0.8
const VOLUME_PREVIEW_KEY := "ui_toggle"
const SAVE_DEBOUNCE := 0.35

## 遮挡：多射线采样 / 时间平滑 / 湿支路参数
const OCC_RAYS := 5              # 中心 + 上 / 下 / 左 / 右 共 5 条
const OCC_RADIUS := 0.36         # 采样环半径（米，随距离略缩，最大为此值）
const OCC_ATTACK := 0.22         # 遮挡度 0→1 所需秒数（平滑过渡：变闷）
const OCC_RELEASE := 0.36        # 遮挡度 1→0 所需秒数（平滑过渡：变清）
const OCCLUSION_DB := -9.0       # 满遮挡时湿（绕射）支路相对干声的压低量；低通 850 / 650 Hz 由支路总线给
const OCC_CUTOFF_SFX := 850.0
const OCC_CUTOFF_AMB := 650.0
## 小于这个距离（米）的声源不做遮挡判定（贴着耳朵说话不会被自己的手挡住）
const OCC_MIN_DIST := 1.0

## 一次性音效响度配平（dB，叠加在 wav 归一化峰值之上；默认 -3 dB）
const TRIM_DB := {
	# 电视
	"tv_boot": -2.0, "tv_off": -2.0, "tv_glitch": -1.0, "tv_tune": -1.0, "tv_signal": -1.0, "tv_knob": -2.0,
	"tv_ident_title": 4.0, "tv_ident_news": 3.0, "tv_ident_weather": 7.0, "tv_ident_ad": 3.0,
	"tv_ident_anime": 3.0, "tv_ident_bars": 1.0,
	# 进入过场
	"enter_black": -1.0, "enter_riser": -1.0,
	# 桌面小物
	"fx_milk": -4.0, "fx_mug": -4.0, "fx_paper": -4.0, "fx_cup": -4.0, "fx_book": -3.0,
	"fx_pencil": -4.0, "fx_pot": -4.0, "fx_drawer": -4.0,
	# 界面
	"ui_click": -8.0, "ui_toggle": -8.0, "ui_open": -7.0, "ui_close": -7.0, "ui_init": -5.0,
	# 试玩场
	"step_walk_1": -5.0, "step_walk_2": -5.0, "step_walk_3": -5.0, "step_walk_4": -5.0,
	"step_run_1": -3.0, "step_run_2": -3.0, "step_run_3": -3.0, "step_run_4": -3.0,
	"jump": -4.0, "land": -2.0,
	# r17：窗外天气 / 窗帘
	"weather_thunder_1": 0.0, "weather_thunder_2": 1.5, "weather_thunder_3": 0.5, "curtain_slide": -4.0,
	# r18：电视频道专属片头音（与原有 6 个片头音同量级）
	"tv_ident_music": 4.0, "tv_ident_docu": 4.0, "tv_ident_cook": 4.0, "tv_ident_sport": 4.0, "tv_ident_shop": 4.0,
}
const DEFAULT_TRIM_DB := -3.0

## 一次性音效键（启动时全部预载入内存）
const SFX_KEYS: Array[String] = [
	"tv_boot", "tv_off", "tv_glitch", "tv_tune", "tv_signal", "tv_knob",
	"tv_ident_title", "tv_ident_news", "tv_ident_weather", "tv_ident_ad", "tv_ident_anime", "tv_ident_bars",
	"tv_ident_music", "tv_ident_docu", "tv_ident_cook", "tv_ident_sport", "tv_ident_shop",
	"enter_black", "enter_riser",
	"ui_click", "ui_toggle", "ui_open", "ui_close", "ui_init",
	"fx_milk", "fx_mug", "fx_paper", "fx_cup", "fx_book", "fx_pencil", "fx_pot", "fx_drawer",
	"step_walk_1", "step_walk_2", "step_walk_3", "step_walk_4",
	"step_run_1", "step_run_2", "step_run_3", "step_run_4",
	"jump", "land",
	"weather_thunder_1", "weather_thunder_2", "weather_thunder_3", "curtain_slide",
]
const UI_KEYS := ["ui_click", "ui_toggle", "ui_open", "ui_close", "ui_init"]
const TV_KEYS := [
	"tv_boot", "tv_off", "tv_glitch", "tv_tune", "tv_signal", "tv_knob",
	"tv_ident_title", "tv_ident_news", "tv_ident_weather", "tv_ident_ad", "tv_ident_anime", "tv_ident_bars",
	"tv_ident_music", "tv_ident_docu", "tv_ident_cook", "tv_ident_sport", "tv_ident_shop",
]
## r18：11 条频道节目音循环（与 电视节目.gd 的 BED_BY_SEG 一一对应；时长 = 该频道段时长）
const TV_PROG_KEYS: Array[String] = [
	"tv_prog_title", "tv_prog_news", "tv_prog_weather", "tv_prog_ad", "tv_prog_anime", "tv_prog_music",
	"tv_prog_docu", "tv_prog_cook", "tv_prog_sport", "tv_prog_shop", "tv_prog_bars",
]
const FX_KEYS := ["fx_milk", "fx_mug", "fx_paper", "fx_cup", "fx_book", "fx_pencil", "fx_pot", "fx_drawer", "curtain_slide"]
const WEATHER_KEYS := ["weather_thunder_1", "weather_thunder_2", "weather_thunder_3"]
const LOOP_STATIC := "tv_static_loop"
const LOOP_LANTERN := "lantern_loop"
const LOOP_AIR := "field_air_loop"
const LOOP_WEATHER_RAIN := "weather_rain_loop"
const LOOP_WEATHER_WIND := "weather_wind_loop"
const LOOP_WEATHER_SNOW := "weather_snow_loop"
const MUSIC_TITLE := "bgm_title"
const MUSIC_FIELD := "bgm_field"
## r17：窗外天气环境声（雨 / 风 / 雪三路 3D 循环放在窗外位置，走「环境」总线；增益 0..1 由启动页给目标值）
const WEATHER_LAYERS: Array[String] = ["rain", "wind", "snow"]
const WEATHER_BASES := {"rain": 0.52, "wind": 0.46, "snow": 0.34}
const WEATHER_FADE_S := 0.9      # 增益 0→1 渐变秒数（平滑淡入淡出）

const STATIC_BASE := 0.26        # 雪花底噪满档线性音量
const TV_PROG_FADE_S := 0.08     # r18：节目音循环启停的淡入淡出秒数（换台 0.24s 雪花盖住，几乎听不出来）
const FIELD_AIR_BASE := 0.90     # 夜风满档线性音量（3D 声源，还要再乘距离衰减）
const FIELD_LANTERN_BASE := 0.85 # 提灯火焰满档线性音量（3D 声源）
const FIELD_DUCK := 0.42         # 暂停时试玩场声音压低到的比例
const POOL_SIZE := 16
const POOL3D_SIZE := 16
const STAGE_POOL_SIZE := 12
const UI_NEAR := 0.8             # 界面音 3D 声源挂在相机正前方多少米（居中、近场满音量）

## 试玩场 3D 一次性音效（脚步 / 跳跃 / 落地）的声学参数：unit_size 约等于第三人称镜头到角色的距离
const VOICE3D_UNIT := 4.0
const VOICE3D_MAX := 40.0
## 夜风：六个固定点位（场地约 x∈[-20,20] z∈[-40,18]，都在空气墙内、避开雾柱），离 10 m 内为满音量
const AIR_POINTS: Array[Vector3] = [
	Vector3(-15.0, 3.2, -34.0),
	Vector3(14.0, 3.2, -33.0),
	Vector3(-16.5, 3.0, -12.0),
	Vector3(16.0, 3.0, -15.0),
	Vector3(-11.0, 3.0, 13.0),
	Vector3(11.0, 3.0, 13.0),
]
const AIR3D_UNIT := 10.0
const AIR3D_MAX := 60.0
## 提灯：挂在灯身上（握点下方约 14 cm），离 5 m 内为满音量
const LANTERN_OFFSET := Vector3(0.0, -0.14, 0.0)
const LANTERN3D_UNIT := 5.0
const LANTERN3D_MAX := 26.0
## 启动页书桌舞台：相机离书桌约 10 m，unit_size 取 12 让台面各点都处于满音量区、只保留声像与轻微距离差
const STAGE3D_UNIT := 12.0
const STAGE3D_MAX := 60.0
const STAGE_TV_OFFSET := Vector3(0.0, 0.0, 0.10)

# ---- 公开状态（自检 / 调试可读） ----
var music_vol: float = DEFAULT_MUSIC
var amb_vol: float = DEFAULT_AMB
var sfx_vol: float = DEFAULT_SFX
var tv_vol: float = DEFAULT_TV
var ui_vol: float = DEFAULT_UI
var current_music: String = ""
var last_played: String = ""
var play_counts: Dictionary = {}
var persist_enabled: bool = true
var missing_files: Array[String] = []


## 一组 3D 声源：干声（公开总线）+ 湿声（遮挡支路），同步播放，按遮挡度等功率交叉淡化
class Voice3D:
	var dry: AudioStreamPlayer3D
	var wet: AudioStreamPlayer3D
	var key: String = ""
	var base_db: float = 0.0
	var occ_target: float = 0.0
	var occ: float = 0.0
	var occ_enabled: bool = true

var _streams: Dictionary = {}
var _loops: Dictionary = {}
var _pool: Array[AudioStreamPlayer] = []
var _pool_idx: int = 0

var _pool3d: Array[Voice3D] = []
var _pool3d_idx: int = 0
var _last_voice3d: Voice3D = null
var _last_voice3d_key: String = ""

var _music_a: AudioStreamPlayer
var _music_b: AudioStreamPlayer
var _music_active: AudioStreamPlayer = null
var _music_gain_a: float = 0.0
var _music_gain_b: float = 0.0
var _music_target_a: float = 0.0
var _music_target_b: float = 0.0
var _music_fade_s: float = 1.0

var _tv_static: AudioStreamPlayer
var _tv_gain: float = 0.0
var _tv_target: float = 0.0
var _tv_pitch: float = 1.0

var _air_voices: Array[Voice3D] = []
var _air_points: Array[Vector3] = []
var _lantern_voice: Voice3D
var _field_lantern_pos: Vector3 = Vector3(0.0, -100.0, 0.0)
var _lantern_node: Node3D = null
var _field_on: bool = false
var _field_gain: float = 0.0
var _field_fade_s: float = 0.66
var _duck: float = 0.0
var _duck_target: float = 0.0
var _occ_count: int = 0
var _exclude_rids: Array[RID] = []

## 舞台（启动页书桌 3D 世界）：由 启动页.gd 登记宿主节点 / 相机 / 电视坐标 / 小物坐标
var _stage_root: Node3D = null
var _stage_pool: Array[AudioStreamPlayer3D] = []
var _stage_pool_idx: int = 0
var _stage_tv_static: AudioStreamPlayer3D = null
var _stage_tv_prog: AudioStreamPlayer3D = null   # r18：电视节目音循环（3D，电视屏幕位置）
var _tv_prog_2d: AudioStreamPlayer = null         # r18：电视节目音循环（无舞台时 2D 兜底）
var _tv_prog_key: String = ""
var _tv_prog_gain: float = 0.0
var _tv_prog_target: float = 0.0
var _stage_active: bool = false
var _stage_cam: Camera3D = null
var _stage_tv_pos: Vector3 = Vector3.ZERO
var _stage_props: Dictionary = {}
var _stage_last_key: String = ""
var _stage_last_player: AudioStreamPlayer3D = null
var _stage_play_count: int = 0
var _stage_ui_count: int = 0
var _stage_tv_count: int = 0
var _stage_fx_count: int = 0
## r17：窗外天气环境声（启动页书桌舞台的窗外位置）：rain / wind / snow 三路 3D 循环
var _stage_weather: Dictionary = {}
var _stage_weather_target: Dictionary = {"rain": 0.0, "wind": 0.0, "snow": 0.0}
var _stage_weather_gain: Dictionary = {"rain": 0.0, "wind": 0.0, "snow": 0.0}

var _step_i: int = 0
var _rng := RandomNumberGenerator.new()
var _save_timer: float = 0.0


func _ready() -> void:
	_rng.seed = 20261222
	process_mode = Node.PROCESS_MODE_ALWAYS
	if OS.get_cmdline_user_args().has("--selftest"):
		persist_enabled = false
	_ensure_buses()
	if persist_enabled:
		_load_audio_settings()
	_build_players()
	_apply_volumes()


func _ensure_bus(bus_name: String, send_to: String) -> int:
	var idx := AudioServer.get_bus_index(bus_name)
	if idx >= 0:
		return idx
	idx = AudioServer.bus_count
	AudioServer.add_bus(idx)
	AudioServer.set_bus_name(idx, bus_name)
	AudioServer.set_bus_send(idx, send_to)
	AudioServer.set_bus_volume_db(idx, 0.0)
	return idx


func _add_lowpass(bus_name: String, cutoff_hz: float) -> void:
	var idx := AudioServer.get_bus_index(bus_name)
	if idx < 0:
		return
	for i in AudioServer.get_bus_effect_count(idx):
		if AudioServer.get_bus_effect(idx, i) is AudioEffectLowPassFilter:
			return
	var lp := AudioEffectLowPassFilter.new()
	lp.cutoff_hz = cutoff_hz
	lp.resonance = 0.6
	AudioServer.add_bus_effect(idx, lp)


func _ensure_buses() -> void:
	for bus_name in MAIN_BUSES:
		_ensure_bus(bus_name, "Master")
		AudioServer.set_bus_volume_db(AudioServer.get_bus_index(bus_name), 0.0)
	# 遮挡支路：各自送回对应的公开总线（音量滑条照样管得到），只多挂一个低通
	_ensure_bus(BUS_AMB_OCC, BUS_AMB)
	_add_lowpass(BUS_AMB_OCC, OCC_CUTOFF_AMB)
	_ensure_bus(BUS_SFX_OCC, BUS_SFX)
	_add_lowpass(BUS_SFX_OCC, OCC_CUTOFF_SFX)


func _load_stream(key: String) -> AudioStream:
	var path := AUDIO_DIR + key + ".wav"
	if not ResourceLoader.exists(path):
		missing_files.append(key)
		return null
	return load(path) as AudioStream


func _load_loop(key: String) -> AudioStream:
	var st := _load_stream(key)
	if st == null:
		return null
	var wav := st as AudioStreamWAV
	if wav == null:
		return st
	var d: AudioStreamWAV = wav.duplicate()
	d.loop_mode = AudioStreamWAV.LOOP_FORWARD
	d.loop_begin = 0
	d.loop_end = int(round(d.get_length() * float(d.mix_rate)))
	return d


func _new_player(bus: String, looped: AudioStream = null) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.name = "声_" + bus if looped == null else "循环_" + str(looped.resource_path.get_file())
	p.bus = bus
	p.process_mode = Node.PROCESS_MODE_ALWAYS
	if looped != null:
		p.stream = looped
	p.volume_db = -80.0
	add_child(p)
	return p


func _make_player3d(bus: String, unit_size: float, max_distance: float, panning: float) -> AudioStreamPlayer3D:
	var p := AudioStreamPlayer3D.new()
	p.bus = bus
	p.process_mode = Node.PROCESS_MODE_ALWAYS
	p.attenuation_model = AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE
	p.unit_size = unit_size
	p.max_distance = max_distance
	p.panning_strength = panning
	p.attenuation_filter_cutoff_hz = 20500.0
	p.volume_db = -80.0
	return p


## 一组「干 + 湿」3D 播放器，加到 parent 下（试玩场声源加在 Sound 自己身上，即主视口世界）
func _new_voice3d(bus_dry: String, bus_wet: String, unit_size: float, max_distance: float, panning: float, parent: Node, tag: String) -> Voice3D:
	var v := Voice3D.new()
	v.dry = _make_player3d(bus_dry, unit_size, max_distance, panning)
	v.dry.name = tag + "_干"
	v.wet = _make_player3d(bus_wet, unit_size, max_distance, panning)
	v.wet.name = tag + "_湿"
	parent.add_child(v.dry)
	parent.add_child(v.wet)
	return v


func _build_players() -> void:
	for key in SFX_KEYS:
		var st := _load_stream(key)
		if st != null:
			_streams[key] = st
	for key in [LOOP_STATIC, LOOP_LANTERN, LOOP_AIR, LOOP_WEATHER_RAIN, LOOP_WEATHER_WIND, LOOP_WEATHER_SNOW, MUSIC_TITLE, MUSIC_FIELD]:
		var lp := _load_loop(key)
		if lp != null:
			_loops[key] = lp
	# r18：11 条频道节目音循环（loop_forward 整段无缝）
	for key in TV_PROG_KEYS:
		var plp := _load_loop(key)
		if plp != null:
			_loops[key] = plp
	for i in POOL_SIZE:
		var p := _new_player(BUS_SFX)
		p.name = "音效位%02d" % i
		_pool.append(p)
	for i in POOL3D_SIZE:
		var v := _new_voice3d(BUS_SFX, BUS_SFX_OCC, VOICE3D_UNIT, VOICE3D_MAX, 1.0, self, "音效位3D_%02d" % i)
		_pool3d.append(v)
	_music_a = _new_player(BUS_MUSIC)
	_music_a.name = "配乐A"
	_music_b = _new_player(BUS_MUSIC)
	_music_b.name = "配乐B"
	_tv_static = _new_player(BUS_SFX, _loops.get(LOOP_STATIC, null))
	# —— 试玩场 3D 环境：六个夜风点位（各一组干 + 湿）——
	for i in AIR_POINTS.size():
		var av := _new_voice3d(BUS_AMB, BUS_AMB_OCC, AIR3D_UNIT, AIR3D_MAX, 0.9, self, "夜风点位%02d" % (i + 1))
		av.dry.stream = _loops.get(LOOP_AIR, null)
		av.wet.stream = _loops.get(LOOP_AIR, null)
		av.dry.position = AIR_POINTS[i]
		av.wet.position = AIR_POINTS[i]
		_air_voices.append(av)
		_air_points.append(AIR_POINTS[i])
	# —— 试玩场 3D 环境：提灯（位置每物理帧跟随提灯节点）——
	_lantern_voice = _new_voice3d(BUS_AMB, BUS_AMB_OCC, LANTERN3D_UNIT, LANTERN3D_MAX, 1.0, self, "提灯火焰3D")
	_lantern_voice.dry.stream = _loops.get(LOOP_LANTERN, null)
	_lantern_voice.wet.stream = _loops.get(LOOP_LANTERN, null)
	_lantern_voice.dry.position = _field_lantern_pos
	_lantern_voice.wet.position = _field_lantern_pos
	# —— 舞台（启动页书桌）：先建好节点挂在 _stage_root 下，等 启动页.gd 把 _stage_root 交给书桌 3D 世界 ——
	_stage_root = Node3D.new()
	_stage_root.name = "舞台3D声源"
	_stage_root.process_mode = Node.PROCESS_MODE_ALWAYS
	_stage_root.top_level = true
	for i in STAGE_POOL_SIZE:
		var sp := _make_player3d(BUS_SFX, STAGE3D_UNIT, STAGE3D_MAX, 1.0)
		sp.name = "舞台3D位%02d" % i
		_stage_root.add_child(sp)
		_stage_pool.append(sp)
	_stage_tv_static = _make_player3d(BUS_TV, STAGE3D_UNIT, STAGE3D_MAX, 0.9)
	_stage_tv_static.name = "电视底噪3D"
	_stage_tv_static.stream = _loops.get(LOOP_STATIC, null)
	_stage_root.add_child(_stage_tv_static)
	# r18：电视节目音循环（3D，走「音效」总线；2D 播放器做无舞台兜底）
	_stage_tv_prog = _make_player3d(BUS_SFX, STAGE3D_UNIT, STAGE3D_MAX, 0.9)
	_stage_tv_prog.name = "电视节目音3D"
	_stage_root.add_child(_stage_tv_prog)
	_tv_prog_2d = _new_player(BUS_SFX)
	_tv_prog_2d.name = "电视节目音2D"
	# r17：窗外天气环境声三路（雨 / 风 / 雪），走「环境」总线，位置在窗外（setup_stage3d 里摆位）
	for wk in WEATHER_LAYERS:
		var wp := _make_player3d(BUS_AMB, STAGE3D_UNIT, STAGE3D_MAX, 0.85)
		wp.name = "天气环境3D_" + wk
		var lkey := "weather_%s_loop" % wk
		wp.stream = _loops.get(lkey, null)
		_stage_root.add_child(wp)
		_stage_weather[wk] = wp


# =====================================================================
# 音量设置（音乐 / 环境 / 音效 / 电视底噪 / 界面 五路独立，0~1 连续）
# =====================================================================
static func vol_text(v: float) -> String:
	if v <= 0.0001:
		return "关"
	return "%d%%" % int(round(v * 100.0))


func _set_bus_volume(bus_name: String, v: float) -> void:
	var idx := AudioServer.get_bus_index(bus_name)
	if idx < 0:
		return
	if v <= 0.0001:
		AudioServer.set_bus_mute(idx, true)
		AudioServer.set_bus_volume_db(idx, -80.0)
	else:
		AudioServer.set_bus_mute(idx, false)
		AudioServer.set_bus_volume_db(idx, linear_to_db(v))


func _apply_volumes() -> void:
	_set_bus_volume(BUS_MUSIC, music_vol)
	_set_bus_volume(BUS_AMB, amb_vol)
	_set_bus_volume(BUS_SFX, sfx_vol)
	_set_bus_volume(BUS_TV, tv_vol)
	_set_bus_volume(BUS_UI, ui_vol)


func _mark_dirty() -> void:
	if persist_enabled:
		_save_timer = SAVE_DEBOUNCE


func set_music_volume(v: float, save: bool = true) -> void:
	music_vol = clampf(v, 0.0, 1.0)
	_apply_volumes()
	if save:
		save_audio_now()
	else:
		_mark_dirty()


func set_amb_volume(v: float, save: bool = true) -> void:
	amb_vol = clampf(v, 0.0, 1.0)
	_apply_volumes()
	if save:
		save_audio_now()
	else:
		_mark_dirty()


func set_sfx_volume(v: float, save: bool = true) -> void:
	sfx_vol = clampf(v, 0.0, 1.0)
	_apply_volumes()
	if save:
		save_audio_now()
	else:
		_mark_dirty()


func set_tv_volume(v: float, save: bool = true) -> void:
	tv_vol = clampf(v, 0.0, 1.0)
	_apply_volumes()
	if save:
		save_audio_now()
	else:
		_mark_dirty()


func set_ui_volume(v: float, save: bool = true) -> void:
	ui_vol = clampf(v, 0.0, 1.0)
	_apply_volumes()
	if save:
		save_audio_now()
	else:
		_mark_dirty()


func save_audio_now() -> void:
	_save_timer = 0.0
	_save_audio_settings()


func _clamp01(raw: Variant) -> float:
	var f := float(raw)
	if is_nan(f):
		return 0.0
	return clampf(f, 0.0, 1.0)


func _load_audio_settings() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(SETTINGS_PATH) != OK:
		return
	if cfg.has_section_key("audio", "music_vol"):
		music_vol = _clamp01(cfg.get_value("audio", "music_vol"))
	if cfg.has_section_key("audio", "amb_vol"):
		amb_vol = _clamp01(cfg.get_value("audio", "amb_vol"))
	if cfg.has_section_key("audio", "sfx_vol"):
		sfx_vol = _clamp01(cfg.get_value("audio", "sfx_vol"))
	if cfg.has_section_key("audio", "tv_vol"):
		tv_vol = _clamp01(cfg.get_value("audio", "tv_vol"))
	if cfg.has_section_key("audio", "ui_vol"):
		ui_vol = _clamp01(cfg.get_value("audio", "ui_vol"))


func _save_audio_settings() -> void:
	_save_timer = 0.0
	if not persist_enabled:
		return
	var cfg := ConfigFile.new()
	cfg.load(SETTINGS_PATH)  # 保留 [display] [ui] 等其它段
	cfg.set_value("audio", "music_vol", music_vol)
	cfg.set_value("audio", "amb_vol", amb_vol)
	cfg.set_value("audio", "sfx_vol", sfx_vol)
	cfg.set_value("audio", "tv_vol", tv_vol)
	cfg.set_value("audio", "ui_vol", ui_vol)
	cfg.save(SETTINGS_PATH)


func reset_audio_defaults(apply: bool = true) -> void:
	music_vol = DEFAULT_MUSIC
	amb_vol = DEFAULT_AMB
	sfx_vol = DEFAULT_SFX
	tv_vol = DEFAULT_TV
	ui_vol = DEFAULT_UI
	if apply:
		_apply_volumes()


# =====================================================================
# 舞台（启动页书桌 3D 世界）：登记 / 3D 声源
# =====================================================================
func setup_stage3d(host: Node3D, cam: Camera3D, tv_pos: Vector3, props: Dictionary) -> void:
	if host == null or _stage_root == null:
		return
	if _stage_root.get_parent() != host:
		if _stage_root.get_parent() != null:
			_stage_root.get_parent().remove_child(_stage_root)
		host.add_child(_stage_root)
	_stage_root.top_level = true
	_stage_root.global_transform = Transform3D.IDENTITY
	_stage_cam = cam
	_stage_tv_pos = tv_pos
	_stage_props = props.duplicate()
	_stage_tv_static.position = tv_pos + STAGE_TV_OFFSET
	if _stage_tv_prog != null:
		_stage_tv_prog.position = tv_pos + STAGE_TV_OFFSET
	# r17：天气环境声摆在窗外（启动页传 props["weather"]；缺省用电视左前方的窗户方向）
	var wpos: Vector3 = _stage_props.get("weather", tv_pos + Vector3(-2.9, 0.4, 1.2))
	for wk in _stage_weather.keys():
		var wp: AudioStreamPlayer3D = _stage_weather[wk]
		if wp != null:
			wp.position = wpos
	_stage_active = true


func clear_stage3d() -> void:
	_stage_active = false
	if _stage_tv_static != null:
		_stage_tv_static.stop()
	# r18：节目音循环随舞台拆除一起停（key/gain 也归零，重进舞台后由 电视节目.gd 重新指定）
	if _stage_tv_prog != null:
		_stage_tv_prog.stop()
	if _tv_prog_2d != null:
		_tv_prog_2d.stop()
	_tv_prog_key = ""
	_tv_prog_gain = 0.0
	_tv_prog_target = 0.0
	for p in _stage_pool:
		if p != null:
			p.stop()
	for wk in _stage_weather.keys():
		var wp: AudioStreamPlayer3D = _stage_weather[wk]
		if wp != null:
			wp.stop()
		_stage_weather_gain[wk] = 0.0
	if _stage_root != null and _stage_root.get_parent() != null:
		_stage_root.get_parent().remove_child(_stage_root)
	_stage_cam = null


## r17：设置窗外天气环境声目标增益（雨 / 风 / 雪，0..1；启动页每帧按当前天气 + 帘子开合 + 是否在试玩场给值）
func set_stage_weather_ambience(rain: float, wind: float, snow: float) -> void:
	_stage_weather_target["rain"] = clampf(rain, 0.0, 1.0)
	_stage_weather_target["wind"] = clampf(wind, 0.0, 1.0)
	_stage_weather_target["snow"] = clampf(snow, 0.0, 1.0)


## r17：天气环境声调试状态（自检 / 排查用）
func stage_weather_state() -> Dictionary:
	var out := {
		"loops": _stage_weather.size(),
		"playing": 0,
		"rain": float(_stage_weather_gain.get("rain", 0.0)),
		"wind": float(_stage_weather_gain.get("wind", 0.0)),
		"snow": float(_stage_weather_gain.get("snow", 0.0)),
		"rain_target": float(_stage_weather_target.get("rain", 0.0)),
		"wind_target": float(_stage_weather_target.get("wind", 0.0)),
		"snow_target": float(_stage_weather_target.get("snow", 0.0)),
		"pos": Vector3.ZERO,
	}
	var wpos: Vector3 = _stage_props.get("weather", Vector3.ZERO)
	out["pos"] = wpos
	for wk in _stage_weather.keys():
		var wp: AudioStreamPlayer3D = _stage_weather[wk]
		if wp != null and wp.playing:
			out["playing"] = int(out["playing"]) + 1
	return out


# =====================================================================
# r18：频道节目音循环
# =====================================================================
## 电视节目音循环：key 取 TV_PROG_KEYS 之一（空串 = 停）；gain 0..1（雪花 / 换台 / 开机中由 电视节目.gd 给 0）
## 可在每帧重复调用：只有 key 变化时才换流并从头播，增益按 TV_PROG_FADE_S 平滑趋近
func tv_program_target(key: String, gain: float = 1.0) -> void:
	if key == "" or not _loops.has(key):
		_tv_prog_target = 0.0
		return
	if key != _tv_prog_key:
		_tv_prog_key = key
		_tv_prog_gain = 0.0
		var st: AudioStream = _loops.get(key, null)
		if _stage_tv_prog != null:
			_stage_tv_prog.stop()
			_stage_tv_prog.stream = st
		if _tv_prog_2d != null:
			_tv_prog_2d.stop()
			_tv_prog_2d.stream = st
	_tv_prog_target = clampf(gain, 0.0, 1.0)


## 当前真正在播（目标增益 > 0）的节目音 key；没有则返回 ""（电视节目.gd 用来判断「是不是还在同一档」）
func tv_program_current() -> String:
	return _tv_prog_key if _tv_prog_target > 0.0 else ""


## r18：节目音循环调试状态（自检 / 排查用）
func tv_program_state() -> Dictionary:
	var out := {
		"key": _tv_prog_key,
		"target": _tv_prog_target,
		"gain": _tv_prog_gain,
		"playing": false,
		"volume_db": -80.0,
		"three_d": false,
		"pos": Vector3.ZERO,
	}
	if _stage_active and _stage_tv_prog != null:
		out["playing"] = _stage_tv_prog.playing
		out["volume_db"] = _stage_tv_prog.volume_db
		out["three_d"] = true
		out["pos"] = _stage_tv_prog.position
	elif _tv_prog_2d != null:
		out["playing"] = _tv_prog_2d.playing
		out["volume_db"] = _tv_prog_2d.volume_db
	return out


func set_stage_prop_pos(key: String, pos: Vector3) -> void:
	_stage_props[key] = pos


func _stage_center_pos() -> Vector3:
	return _stage_tv_pos + Vector3(0.0, -0.9, 0.6)


func _pick_stage_player() -> AudioStreamPlayer3D:
	for i in STAGE_POOL_SIZE:
		var idx := (_stage_pool_idx + i) % STAGE_POOL_SIZE
		if not _stage_pool[idx].playing:
			_stage_pool_idx = (idx + 1) % STAGE_POOL_SIZE
			return _stage_pool[idx]
	var p := _stage_pool[_stage_pool_idx]
	_stage_pool_idx = (_stage_pool_idx + 1) % STAGE_POOL_SIZE
	return p


func _play_stage_voice(key: String, st: AudioStream, pos: Vector3, bus: String, pitch: float, base_db: float) -> bool:
	if not _stage_active or _stage_root == null or not _stage_root.is_inside_tree():
		return false
	var p := _pick_stage_player()
	p.stream = st
	p.bus = bus
	p.pitch_scale = clampf(pitch, 0.25, 4.0)
	p.position = pos
	p.volume_db = base_db
	p.play()
	_stage_last_key = key
	_stage_last_player = p
	_stage_play_count += 1
	if UI_KEYS.has(key):
		_stage_ui_count += 1
	elif TV_KEYS.has(key):
		_stage_tv_count += 1
	else:
		_stage_fx_count += 1
	return true


func _cam_front(cam: Camera3D, dist: float) -> Vector3:
	return cam.global_position - cam.global_transform.basis.z.normalized() * dist


# =====================================================================
# 2D 一次性音效（只剩进入过场 enter_* 与无 3D 舞台时的兜底）
# =====================================================================
func _pick_player() -> AudioStreamPlayer:
	for i in POOL_SIZE:
		var idx := (_pool_idx + i) % POOL_SIZE
		if not _pool[idx].playing:
			_pool_idx = (idx + 1) % POOL_SIZE
			return _pool[idx]
	var p := _pool[_pool_idx]
	_pool_idx = (_pool_idx + 1) % POOL_SIZE
	return p


func _play_2d(key: String, st: AudioStream, bus: String, pitch: float, base_db: float) -> void:
	var p := _pick_player()
	p.stream = st
	p.bus = bus
	p.pitch_scale = clampf(pitch, 0.25, 4.0)
	p.volume_db = base_db
	p.play()


## 播放一个一次性音效（按类别自动选路）：
##   · ui_*  →「界面」总线，3D 声源挂在当前相机前方 UI_NEAR 米（试玩场 / 启动页书桌各自的世界）
##   · tv_*  →「音效」总线，启动页里放在电视屏幕位置的 3D 声源
##   · fx_*  →「音效」总线，启动页里放在对应桌面小物模型位置的 3D 声源
##   · enter_*（进入过场）以及没有 3D 舞台 / 相机时 → 2D 兜底（类别对应的总线）
## 所有路径都计入 play_counts / last_played。
func play_sfx(key: String, pitch: float = 1.0, volume_db: float = 0.0) -> bool:
	var st: AudioStream = _streams.get(key, null)
	if st == null:
		return false
	var base_db := float(TRIM_DB.get(key, DEFAULT_TRIM_DB)) + volume_db
	var done := false
	if UI_KEYS.has(key):
		done = _play_ui_3d(key, st, pitch, base_db)
	elif _stage_active and TV_KEYS.has(key):
		done = _play_stage_voice(key, st, _stage_tv_pos + STAGE_TV_OFFSET, BUS_SFX, pitch, base_db)
	elif _stage_active and WEATHER_KEYS.has(key):
		# r17：雷声 → 窗外位置的舞台 3D 声源，走「环境」总线
		var wpos: Vector3 = _stage_props.get("weather", _stage_center_pos())
		done = _play_stage_voice(key, st, wpos, BUS_AMB, pitch, base_db)
	elif _stage_active and FX_KEYS.has(key):
		var ppos: Vector3 = _stage_props.get(key, _stage_center_pos())
		done = _play_stage_voice(key, st, ppos, BUS_SFX, pitch, base_db)
	if not done:
		var fallback_bus := BUS_SFX
		if UI_KEYS.has(key):
			fallback_bus = BUS_UI
		elif WEATHER_KEYS.has(key):
			fallback_bus = BUS_AMB
		_play_2d(key, st, fallback_bus, pitch, base_db)
	last_played = key
	play_counts[key] = int(play_counts.get(key, 0)) + 1
	return true


## 界面音：优先进试玩场世界（_field_on）的相机前 3D 声源，其次启动页书桌舞台的相机前 3D 声源；都不在则返回 false 走 2D 兜底
func _play_ui_3d(key: String, st: AudioStream, pitch: float, base_db: float) -> bool:
	if _field_on:
		var fcam: Camera3D = null
		if is_inside_tree():
			fcam = get_viewport().get_camera_3d()
		if fcam != null and fcam.is_inside_tree():
			return _play_field_voice(key, st, _cam_front(fcam, UI_NEAR), pitch, base_db, BUS_UI, false)
		return false
	if _stage_active and is_instance_valid(_stage_cam) and _stage_cam.is_inside_tree():
		return _play_stage_voice(key, st, _cam_front(_stage_cam, UI_NEAR), BUS_UI, pitch, base_db)
	return false


# =====================================================================
# 试玩场 3D 一次性音效（干 + 湿，定位 + 距离衰减 + 软遮挡）
# =====================================================================
func _pick_voice3d() -> Voice3D:
	for i in POOL3D_SIZE:
		var idx := (_pool3d_idx + i) % POOL3D_SIZE
		if not _pool3d[idx].dry.playing:
			_pool3d_idx = (idx + 1) % POOL3D_SIZE
			return _pool3d[idx]
	var v := _pool3d[_pool3d_idx]
	_pool3d_idx = (_pool3d_idx + 1) % POOL3D_SIZE
	return v


func _play_field_voice(key: String, st: AudioStream, pos: Vector3, pitch: float, base_db: float, bus_dry: String = BUS_SFX, occlude: bool = true) -> bool:
	var v := _pick_voice3d()
	var pk := clampf(pitch, 0.25, 4.0)
	v.key = key
	v.base_db = base_db
	v.occ = 0.0
	v.occ_target = 0.0
	v.occ_enabled = occlude
	v.dry.stream = st
	v.wet.stream = st
	v.dry.bus = bus_dry
	v.wet.bus = BUS_SFX_OCC
	v.dry.position = pos
	v.wet.position = pos
	v.dry.pitch_scale = pk
	v.wet.pitch_scale = pk
	v.dry.volume_db = base_db
	v.wet.volume_db = -80.0
	v.dry.play()
	v.wet.play()
	_last_voice3d = v
	_last_voice3d_key = key
	return true


## 在 3D 世界坐标 pos 播放一次性音效（同样计入 play_counts / last_played）
func play_sfx_3d(key: String, pos: Vector3, pitch: float = 1.0, volume_db: float = 0.0) -> bool:
	var st: AudioStream = _streams.get(key, null)
	if st == null:
		return false
	var base_db := float(TRIM_DB.get(key, DEFAULT_TRIM_DB)) + volume_db
	_play_field_voice(key, st, pos, pitch, base_db, BUS_SFX, true)
	last_played = key
	play_counts[key] = int(play_counts.get(key, 0)) + 1
	return true


## 脚步（3D）：走 / 跑各 4 个变体轮换，叠加 ±4% 随机音高；pos 为脚底位置
func play_step_3d(run: bool, pos: Vector3) -> void:
	_step_i = (_step_i + 1) % 4
	var key := ("step_run_" if run else "step_walk_") + str(_step_i + 1)
	play_sfx_3d(key, pos, _rng.randf_range(0.95, 1.06) * (1.05 if run else 1.0))


func reset_play_counts() -> void:
	play_counts.clear()
	last_played = ""


func count(key: String) -> int:
	return int(play_counts.get(key, 0))


# =====================================================================
# 遮挡：多射线遮挡度 → 时间平滑 → 干湿等功率交叉淡化
# =====================================================================
## 自由移动.gd 登记玩家自身的 RID：从相机到声源的射线永远排除玩家胶囊体（提灯在身前、相机在身后）
func set_occlusion_exclude(body_rid: RID) -> void:
	_exclude_rids.clear()
	if body_rid.is_valid():
		_exclude_rids.append(body_rid)


func clear_occlusion_exclude() -> void:
	_exclude_rids.clear()


## 自由移动.gd 登记提灯节点（BoneAttachment3D 下的体素提灯）；传 null 解除
func set_lantern_node(node: Node3D) -> void:
	_lantern_node = node


func clear_lantern_node(node: Node3D = null) -> void:
	if node == null or _lantern_node == node:
		_lantern_node = null


func _ray_blocked(space: PhysicsDirectSpaceState3D, from: Vector3, to: Vector3) -> bool:
	if space == null:
		return false
	var q := PhysicsRayQueryParameters3D.create(from, to)
	q.collide_with_areas = false
	q.collide_with_bodies = true
	q.hit_from_inside = false
	if not _exclude_rids.is_empty():
		q.exclude = _exclude_rids
	var hit := space.intersect_ray(q)
	return not hit.is_empty()


## 多射线遮挡度 0..1：以相机 → 声源为中心，再在声源处沿垂直于视线的平面取上下左右 4 个偏移点（OCC_RAYS=5），
## 返回被挡住的射线比例（0 = 全通，1 = 全挡，中间值 = 被柱子 / 墙边部分遮挡）
func _occlusion_fraction(space: PhysicsDirectSpaceState3D, from: Vector3, target: Vector3) -> float:
	if space == null:
		return 0.0
	var d := target - from
	var dist := d.length()
	if dist < OCC_MIN_DIST:
		return 0.0
	var dir := d / dist
	var up := Vector3.UP
	if absf(dir.dot(up)) > 0.985:
		up = Vector3.RIGHT
	var right := dir.cross(up).normalized()
	var up2 := right.cross(dir).normalized()
	var rad := minf(OCC_RADIUS, maxf(0.12, dist * 0.04))
	var hits := 0
	var offs: Array[Vector3] = [Vector3.ZERO, right * rad, -right * rad, up2 * rad, -up2 * rad]
	for off in offs:
		var dst := target + off
		if dst.distance_to(from) < OCC_MIN_DIST:
			continue
		if _ray_blocked(space, from, dst):
			hits += 1
	return float(hits) / float(offs.size())


func _main_space_and_cam() -> Array:
	if not is_inside_tree():
		return [null, Vector3.ZERO]
	var vp := get_viewport()
	if vp == null:
		return [null, Vector3.ZERO]
	var cam: Camera3D = vp.get_camera_3d()
	var world: World3D = vp.find_world_3d()
	if cam == null or not cam.is_inside_tree() or world == null:
		return [null, Vector3.ZERO]
	return [world.direct_space_state, cam.global_position]


## 供自检 / 调试：世界坐标 from → to 之间是否被碰撞体挡住（与遮挡判定同一套规则：遮挡度 ≥ 0.5 记为被挡）
func probe_occluded(from: Vector3, to: Vector3) -> bool:
	return probe_occlusion(from, to) >= 0.5


## 供自检 / 调试：世界坐标 from → to 的 5 射线遮挡度（0..1，主视口 3D 世界）
func probe_occlusion(from: Vector3, to: Vector3) -> float:
	if not is_inside_tree():
		return 0.0
	var vp := get_viewport()
	if vp == null:
		return 0.0
	var world: World3D = vp.find_world_3d()
	if world == null:
		return 0.0
	return _occlusion_fraction(world.direct_space_state, from, to)


## 等功率交叉淡化：occ=0 → 干声满、湿声静；occ=1 → 干声静、湿声满（再叠加 OCCLUSION_DB 与支路低通）
func _apply_voice_mix(v: Voice3D, base_db: float) -> void:
	var th := clampf(v.occ, 0.0, 1.0) * PI * 0.5
	v.dry.volume_db = base_db + linear_to_db(maxf(cos(th), 0.0001))
	v.wet.volume_db = base_db + OCCLUSION_DB + linear_to_db(maxf(sin(th), 0.0001))


func _advance_voice_occ(v: Voice3D, delta: float) -> void:
	if v.occ == v.occ_target:
		return
	var rate := 1.0 / (OCC_ATTACK if v.occ_target > v.occ else OCC_RELEASE)
	v.occ = move_toward(v.occ, v.occ_target, delta * rate)


func _spatial_active() -> bool:
	if _field_on or _field_gain > 0.0001:
		return true
	if _lantern_voice.dry.playing:
		return true
	for v in _pool3d:
		if v.dry.playing:
			return true
	return false


func _physics_process(_delta: float) -> void:
	if not _spatial_active():
		_occ_count = 0
		return
	# 提灯 3D 声源跟随提灯节点（灯身在握点下方 LANTERN_OFFSET）
	if is_instance_valid(_lantern_node) and _lantern_node.is_inside_tree():
		_field_lantern_pos = _lantern_node.global_position + LANTERN_OFFSET
	else:
		_field_lantern_pos = Vector3(0.0, -100.0, 0.0)
	if _lantern_voice != null:
		_lantern_voice.dry.position = _field_lantern_pos
		_lantern_voice.wet.position = _field_lantern_pos
	var ctx := _main_space_and_cam()
	var space: PhysicsDirectSpaceState3D = ctx[0]
	var cam_pos: Vector3 = ctx[1]
	var has_space := space != null
	_occ_count = 0
	# 一次性 3D 音效
	for v in _pool3d:
		if not v.dry.playing:
			v.occ_target = 0.0
			continue
		if not v.occ_enabled:
			v.occ_target = 0.0
			continue
		var vo := _occlusion_fraction(space, cam_pos, v.dry.position) if has_space else 0.0
		v.occ_target = vo
		if vo >= 0.5:
			_occ_count += 1
	# 夜风点位
	for av in _air_voices:
		if not av.dry.playing:
			av.occ_target = 0.0
			continue
		var ao := _occlusion_fraction(space, cam_pos, av.dry.position) if has_space else 0.0
		av.occ_target = ao
		if ao >= 0.5:
			_occ_count += 1
	# 提灯
	if _lantern_voice != null and _lantern_voice.dry.playing:
		var lo := _occlusion_fraction(space, cam_pos, _lantern_voice.dry.position) if has_space else 0.0
		_lantern_voice.occ_target = lo
		if lo >= 0.5:
			_occ_count += 1
	else:
		if _lantern_voice != null:
			_lantern_voice.occ_target = 0.0


# =====================================================================
# 配乐（双播放器交叉淡化）
# =====================================================================
func play_music(kind: String, fade: float = 1.0) -> void:
	if kind == current_music:
		return
	var prev := _music_active
	var next: AudioStreamPlayer = _music_b if prev == _music_a else _music_a
	if prev == _music_a:
		_music_target_a = 0.0
	elif prev == _music_b:
		_music_target_b = 0.0
	current_music = kind
	_music_fade_s = maxf(fade, 0.05)
	if kind == "":
		_music_active = null
		return
	var key := "bgm_" + kind
	var st: AudioStream = _loops.get(key, null)
	if st == null:
		_music_active = null
		return
	next.stream = st
	next.volume_db = -80.0
	if next == _music_a:
		_music_gain_a = 0.0
		_music_target_a = 1.0
	else:
		_music_gain_b = 0.0
		_music_target_b = 1.0
	_music_active = next
	next.play()
	play_counts[key] = int(play_counts.get(key, 0)) + 1


func stop_music(fade: float = 0.6) -> void:
	play_music("", fade)


func is_music_playing() -> bool:
	return _music_active != null and _music_active.playing


# =====================================================================
# 电视雪花底噪（循环：启动页里在电视屏幕位置的 3D 声源，总线「电视底噪」；无舞台时退回 2D「音效」）
# =====================================================================
## 每帧由 电视节目.gd 告知目标强度（0 = 静音，1 = 满档雪花）
func tv_static_target(gain: float, pitch: float = 1.0) -> void:
	_tv_target = clampf(gain, 0.0, 1.0)
	_tv_pitch = pitch


func tv_silence() -> void:
	_tv_target = 0.0


func tv_static_level() -> float:
	return _tv_gain


# =====================================================================
# 试玩场环境（夜风点位 + 提灯 + 配乐入场；全部 3D，干湿成对）
# =====================================================================
func enter_field(fade: float = 1.6) -> void:
	_field_on = true
	_field_fade_s = 1.0 / maxf(fade, 0.05)
	_duck_target = 0.0
	play_music("field", fade)
	for av in _air_voices:
		if av.dry.stream != null and not av.dry.playing:
			av.dry.bus = BUS_AMB
			av.wet.bus = BUS_AMB_OCC
			av.dry.volume_db = -80.0
			av.wet.volume_db = -80.0
			av.occ = 0.0
			av.occ_target = 0.0
			av.dry.play()
			av.wet.play()
	if _lantern_voice.dry.stream != null and not _lantern_voice.dry.playing:
		_lantern_voice.dry.bus = BUS_AMB
		_lantern_voice.wet.bus = BUS_AMB_OCC
		_lantern_voice.dry.volume_db = -80.0
		_lantern_voice.wet.volume_db = -80.0
		_lantern_voice.occ = 0.0
		_lantern_voice.occ_target = 0.0
		_lantern_voice.dry.play()
		_lantern_voice.wet.play()


func leave_field(fade: float = 0.45) -> void:
	_field_on = false
	_field_fade_s = 1.0 / maxf(fade, 0.05)
	_duck_target = 0.0
	_lantern_node = null
	if current_music == "field":
		play_music("", fade)


## 暂停菜单打开 / 关闭时压低 / 恢复试玩场声音（不掐断，保留空间感）
func set_field_ducked(ducked: bool) -> void:
	_duck_target = 1.0 if ducked else 0.0


func field_active() -> bool:
	return _field_on


func is_field_ducked() -> bool:
	return _duck_target > 0.5


# =====================================================================
# 每帧平滑
# =====================================================================
func _process(delta: float) -> void:
	# —— 音量偏好延迟落盘（滑条拖动停止 0.35 s 后写一次）——
	if _save_timer > 0.0:
		_save_timer -= delta
		if _save_timer <= 0.0:
			_save_audio_settings()
	# —— 配乐交叉淡化 ——
	var mstep := delta / _music_fade_s
	_music_gain_a = move_toward(_music_gain_a, _music_target_a, mstep)
	_music_gain_b = move_toward(_music_gain_b, _music_target_b, mstep)
	# —— 暂停压低 ——
	_duck = move_toward(_duck, _duck_target, delta / 0.30)
	var duck_k := lerpf(1.0, FIELD_DUCK, _duck)
	# A / B
	for i in 2:
		var p: AudioStreamPlayer = _music_a if i == 0 else _music_b
		var g: float = _music_gain_a if i == 0 else _music_gain_b
		var tg: float = _music_target_a if i == 0 else _music_target_b
		if g <= 0.0001 and tg <= 0.0:
			if p.playing:
				p.stop()
			continue
		var eff := g
		if p == _music_active and current_music == "field":
			eff *= duck_k
		p.volume_db = linear_to_db(maxf(eff, 0.0001))
	# —— 试玩场 3D 一次性音效：遮挡度平滑 + 干湿交叉淡化 ——
	for v in _pool3d:
		if v.dry.playing or v.wet.playing or v.occ > 0.0001:
			_advance_voice_occ(v, delta)
			_apply_voice_mix(v, v.base_db)
		if not v.dry.playing and v.occ <= 0.0001 and v.wet.playing:
			v.wet.stop()
	# —— 试玩场 3D 环境：夜风六点位 + 提灯（干湿成对，遮挡度平滑）——
	_field_gain = move_toward(_field_gain, 1.0 if _field_on else 0.0, delta * _field_fade_s)
	var fk := _field_gain * duck_k
	if fk > 0.0001:
		var air_base := linear_to_db(maxf(FIELD_AIR_BASE * fk, 0.0001))
		for av in _air_voices:
			if av.dry.playing:
				_advance_voice_occ(av, delta)
				_apply_voice_mix(av, air_base)
		if _lantern_voice.dry.playing:
			_advance_voice_occ(_lantern_voice, delta)
			_apply_voice_mix(_lantern_voice, linear_to_db(maxf(FIELD_LANTERN_BASE * fk, 0.0001)))
	else:
		for av in _air_voices:
			if av.dry.playing:
				av.dry.stop()
			if av.wet.playing:
				av.wet.stop()
			av.occ = 0.0
			av.occ_target = 0.0
		if _lantern_voice != null:
			if _lantern_voice.dry.playing:
				_lantern_voice.dry.stop()
			if _lantern_voice.wet.playing:
				_lantern_voice.wet.stop()
			_lantern_voice.occ = 0.0
			_lantern_voice.occ_target = 0.0
	# —— r17：窗外天气环境声（雨 / 风 / 雪三路 3D 循环）：按目标增益平滑淡入淡出 ——
	for wk in WEATHER_LAYERS:
		var want := float(_stage_weather_target.get(wk, 0.0))
		var wg := move_toward(float(_stage_weather_gain.get(wk, 0.0)), want, delta / WEATHER_FADE_S)
		_stage_weather_gain[wk] = wg
		var wp: AudioStreamPlayer3D = _stage_weather.get(wk, null)
		if wp == null:
			continue
		if _stage_active and _stage_root != null and _stage_root.is_inside_tree() and wg > 0.001 and wp.stream != null:
			if not wp.playing:
				wp.play()
			var wbase := float(WEATHER_BASES.get(wk, 0.4))
			wp.volume_db = linear_to_db(maxf(wbase * wg, 0.0001))
		elif wp.playing:
			wp.stop()
	# —— 电视雪花底噪：启动页舞台里是电视屏幕位置的 3D 声源（「电视底噪」总线），否则 2D 兜底 ——
	var rate := 9.0 if _tv_target > _tv_gain else 12.0
	_tv_gain = move_toward(_tv_gain, _tv_target, delta * rate)
	var stage_static := _stage_tv_static != null and _stage_active and _stage_tv_static.is_inside_tree()
	if stage_static:
		if _tv_static.playing:
			_tv_static.stop()
		if _tv_gain > 0.001 and _stage_tv_static.stream != null:
			if not _stage_tv_static.playing:
				_stage_tv_static.play()
			_stage_tv_static.pitch_scale = _tv_pitch
			_stage_tv_static.volume_db = linear_to_db(maxf(STATIC_BASE * _tv_gain, 0.0001))
		elif _stage_tv_static.playing:
			_stage_tv_static.stop()
	else:
		if _tv_gain > 0.001 and _tv_static.stream != null:
			if not _tv_static.playing:
				_tv_static.play()
			_tv_static.pitch_scale = _tv_pitch
			_tv_static.volume_db = linear_to_db(maxf(STATIC_BASE * _tv_gain, 0.0001))
		elif _tv_static.playing:
			_tv_static.stop()
	# —— r18：电视频道节目音循环（3D 挂在电视屏幕位置；无舞台时 2D 兜底）——
	_tv_prog_gain = move_toward(_tv_prog_gain, _tv_prog_target, delta / TV_PROG_FADE_S)
	var prog_on := _tv_prog_gain > 0.001 and _tv_prog_key != "" and _loops.has(_tv_prog_key)
	var prog_db := -80.0
	if prog_on:
		prog_db = linear_to_db(maxf(_tv_prog_gain, 0.0001)) + float(TRIM_DB.get(_tv_prog_key, 0.0))
	var stage_prog := _stage_tv_prog != null and _stage_active and _stage_tv_prog.is_inside_tree()
	if stage_prog:
		if _tv_prog_2d != null and _tv_prog_2d.playing:
			_tv_prog_2d.stop()
		if prog_on:
			if not _stage_tv_prog.playing:
				_stage_tv_prog.play()
			_stage_tv_prog.volume_db = prog_db
		elif _stage_tv_prog.playing:
			_stage_tv_prog.stop()
	elif _tv_prog_2d != null:
		if prog_on:
			if not _tv_prog_2d.playing:
				_tv_prog_2d.play()
			_tv_prog_2d.volume_db = prog_db
		elif _tv_prog_2d.playing:
			_tv_prog_2d.stop()


# =====================================================================
# 退出清理：停掉全部播放器并释放流引用，避免退出时音频线程还攥着播放实例
# =====================================================================
func _stop_voice(v: Voice3D) -> void:
	if v == null:
		return
	for p in [v.dry, v.wet]:
		if p != null:
			p.stop()
			p.stream = null


func _exit_tree() -> void:
	_save_timer = 0.0
	for p in _pool:
		if p != null:
			p.stop()
			p.stream = null
	for v in _pool3d:
		_stop_voice(v)
	for av in _air_voices:
		_stop_voice(av)
	_stop_voice(_lantern_voice)
	for p in _stage_pool:
		if p != null:
			p.stop()
			p.stream = null
	if _stage_tv_static != null:
		_stage_tv_static.stop()
		_stage_tv_static.stream = null
	for wk in _stage_weather.keys():
		var wp: AudioStreamPlayer3D = _stage_weather[wk]
		if wp != null:
			wp.stop()
			wp.stream = null
	if _stage_tv_prog != null:
		_stage_tv_prog.stop()
		_stage_tv_prog.stream = null
	if _tv_prog_2d != null:
		_tv_prog_2d.stop()
		_tv_prog_2d.stream = null
	var nodes: Array = [_music_a, _music_b, _tv_static]
	for p in nodes:
		if p != null:
			p.stop()
			p.stream = null
	_streams.clear()
	_loops.clear()


# =====================================================================
# 自检信息
# =====================================================================
func debug_state() -> Dictionary:
	return {
		"music": current_music,
		"music_playing": is_music_playing(),
		"music_vol": music_vol,
		"amb_vol": amb_vol,
		"sfx_vol": sfx_vol,
		"tv_vol": tv_vol,
		"ui_vol": ui_vol,
		"music_bus_db": AudioServer.get_bus_volume_db(AudioServer.get_bus_index(BUS_MUSIC)),
		"amb_bus_db": AudioServer.get_bus_volume_db(AudioServer.get_bus_index(BUS_AMB)),
		"sfx_bus_db": AudioServer.get_bus_volume_db(AudioServer.get_bus_index(BUS_SFX)),
		"tv_bus_db": AudioServer.get_bus_volume_db(AudioServer.get_bus_index(BUS_TV)),
		"ui_bus_db": AudioServer.get_bus_volume_db(AudioServer.get_bus_index(BUS_UI)),
		"sfx_loaded": _streams.size(),
		"loops_loaded": _loops.size(),
		"missing": missing_files.duplicate(),
		"static_gain": _tv_gain,
		"tv_prog_key": _tv_prog_key,
		"tv_prog_target": _tv_prog_target,
		"tv_prog_gain": _tv_prog_gain,
		"field_gain": _field_gain,
		"ducked": _duck_target > 0.5,
		"counts": play_counts.duplicate(),
	}


func spatial_state() -> Dictionary:
	var has_node := is_instance_valid(_lantern_node)
	var node_pos := Vector3.ZERO
	if has_node:
		node_pos = _lantern_node.global_position
	var air_playing := 0
	for av in _air_voices:
		if av.dry.playing:
			air_playing += 1
	var pool3d_playing := 0
	for v in _pool3d:
		if v.dry.playing:
			pool3d_playing += 1
	var air_occ: Array = []
	for av in _air_voices:
		air_occ.append(av.occ_target)
	var full_now := 0
	var partial_now := 0
	for av in _air_voices:
		if av.occ_target >= 0.999:
			full_now += 1
		elif av.occ_target > 0.0:
			partial_now += 1
	for v in _pool3d:
		if v.dry.playing:
			if v.occ_target >= 0.999:
				full_now += 1
			elif v.occ_target > 0.0:
				partial_now += 1
	if _lantern_voice != null and _lantern_voice.dry.playing:
		if _lantern_voice.occ_target >= 0.999:
			full_now += 1
		elif _lantern_voice.occ_target > 0.0:
			partial_now += 1
	return {
		"pool3d": _pool3d.size(),
		"pool3d_playing": pool3d_playing,
		"air_sources": _air_voices.size(),
		"air_playing": air_playing,
		"air_points": _air_points.duplicate(),
		"air_occluded": air_occ,
		"lantern_playing": _lantern_voice != null and _lantern_voice.dry.playing,
		"lantern_has_node": has_node,
		"lantern_pos": _field_lantern_pos,
		"lantern_node_pos": node_pos,
		"lantern_occluded": _lantern_voice != null and _lantern_voice.occ_target >= 0.5,
		"lantern_occ_target": _lantern_voice.occ_target if _lantern_voice != null else 0.0,
		"occluded_now": _occ_count,
		"occluded_full": full_now,
		"occluded_partial": partial_now,
		"exclude_count": _exclude_rids.size(),
		"occ_rays": OCC_RAYS,
		"occ_radius": OCC_RADIUS,
		"occ_attack": OCC_ATTACK,
		"occ_release": OCC_RELEASE,
		"last_voice3d": debug_last_voice3d(),
		"stage_active": _stage_active,
		"stage_pool": _stage_pool.size(),
		"stage_play_count": _stage_play_count,
		"stage_ui_count": _stage_ui_count,
		"stage_tv_count": _stage_tv_count,
		"stage_fx_count": _stage_fx_count,
		"stage_tv_static_playing": _stage_tv_static != null and _stage_tv_static.playing,
		"stage_tv_static_bus": _stage_tv_static.bus if _stage_tv_static != null else "",
		"stage_tv_static_pos": _stage_tv_static.position if _stage_tv_static != null else Vector3.ZERO,
		"stage_tv_static_volume_db": _stage_tv_static.volume_db if _stage_tv_static != null else -80.0,
		"stage_tv_pos": _stage_tv_pos,
		"stage_props": _stage_props.duplicate(),
		"stage_last": debug_last_stage_voice(),
	}


func debug_last_voice3d() -> Dictionary:
	var v := _last_voice3d
	if v == null:
		return {}
	var th := clampf(v.occ, 0.0, 1.0) * PI * 0.5
	return {
		"key": _last_voice3d_key,
		"bus": v.dry.bus,
		"wet_bus": v.wet.bus,
		"pos": v.dry.position,
		"playing": v.dry.playing,
		"occ": v.occ_target >= 0.5,
		"occ_target": v.occ_target,
		"occ_now": v.occ,
		"dry_db": v.dry.volume_db,
		"wet_db": v.wet.volume_db,
		"dry_gain": cos(th),
		"wet_gain": sin(th),
	}


func debug_last_stage_voice() -> Dictionary:
	if _stage_last_player == null:
		return {}
	return {
		"key": _stage_last_key,
		"bus": _stage_last_player.bus,
		"pos": _stage_last_player.position,
		"playing": _stage_last_player.playing,
	}