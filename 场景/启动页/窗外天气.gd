extends Control
## 窗外天气：挂在「天气视口」（480×408 = 320×272 设计稿 ×1.5 高清）里的程序化像素小景。
## 四个季节（春 / 夏 / 秋 / 冬）× 13 种天气：晴、毛毛雨、春雨、雷阵雨、台风、冰雹、
## 秋风、秋雨、雪、暴风雪、雨夹雪……全部用 draw_rect / draw_line / draw_circle 实时画出来，
## 不依赖任何额外贴图。启动页每帧读取 flash 让「窗外光」跟着闪电闪一下。
##
## r15：① 画布放大到 480×408（_sc 等比缩放，坐标仍按 320×272 设计）；② 「窗外风景跟随现实时间」——
##   按系统时钟算太阳高度：清晨粉紫 → 白天用天气本色 → 黄昏橙红 → 夜晚深蓝 + 月牙星星，景物同步压暗染蓝；
##   real_time_meta() 给启动页驱动窗外光 / 主光 / 环境光。
##   调试：set_clock_override(h) 可把时钟钉在某个小时（命令行 --realtime=HH:MM）；clear_clock_override() 回到系统时间。
##
## r17（本轮）：① 去掉窗玻璃左上角「天气名 + 时刻」标签（只留风景本身）；② 天气画面更真实：
##   雨分远 / 中 / 近三层 + 阵风起伏 + 雨雾 + 地面溅水；云改软团叠层（有明暗体积）；台风云臂更细腻；
##   雪分远近层、带飘摆、去掉十字星；闪电多段回击（主闪 + 余闪）+ 折线主干 + 分叉 + 照亮云层/整窗余辉；
##   晴天太阳柔光晕 + 光柱；③ strike_count 每次新闪电 +1，启动页据此延迟播放雷声。
##
## r19：① 手动时间模式（墙上挂钟调时）——set_manual_time(h) 把时钟设在 h 点并继续按现实流速走动
##   （manual_mode=true、manual_hour 每帧 +delta/3600）；follow_real_time() 回到跟随系统时钟；
##   time_mode() 返回 "real" / "manual" / "override"（截图钉时）。② set_clock_override / clear_clock_override 保留。

const W := 320.0
const H := 272.0
const GROUND_Y := 220.0
const TREE_X := 242.0
const TREE_Y := 224.0

var weather_id := "spring_sun"
var _t := 0.0
var flash := 0.0
var active := true
var strike_count := 0          # r17：累计闪电次数（启动页轮询变化 → 延迟播雷声）
var last_bolt_x := 160.0       # 最近一次闪电主干的 x（设计坐标）
var _bolt_slot := -1
var debug_flash := -1.0        # >=0：把 flash 钉在这个值（截图 / 排查闪电画面用）
var _sc := 1.0                 # 实际视图宽 / 设计稿宽（480×408 → 1.5）
var real_time := true          # 窗外风景跟随现实时间
var debug_hour := -1.0         # >= 0：用这个假时刻（小时 0..24）代替系统时钟（截图钉死）
var manual_mode := false       # r19：手动时间（挂钟调时），照常按现实流速走
var manual_hour := 12.0        # r19：手动模式当前时刻（0..24 连续小时，含秒的小数）
var rt := {}                   # 当前时刻派生数据（见 _calc_rt）
var _rt_day_k := 1.0
var _rt_tw := 0.0
var _rt_night_w := 0.0
var _rt_dl := 1.0             # r16：日光权重 smoothstep(-0.08, 0.88, alt)，玻璃反光 / 整体压暗都用它

## 天气表：season 0春 1夏 2秋 3冬；sky[3] 上/中/下；gloom 阴郁度（把景物压暗压灰）；
## type 粒子类型；wind 风速（像素/秒）；lightning 是否打闪；glass 玻璃水汽效果；lcol/lenergy 窗外光
var WEATHERS := {
	"spring_sun": {"season": 0, "name": "春暖花开", "sky": ["#6FC3EE", "#A9E0F8", "#FBEAC8"], "gloom": 0.0, "type": "petals", "wind": 14.0, "lightning": false, "glass": "none", "lcol": "#FFE3B0", "lenergy": 0.44, "sun": 2},
	"spring_drizzle": {"season": 0, "name": "毛毛雨", "sky": ["#9FB6CC", "#BCCBDB", "#DCE3E8"], "gloom": 0.42, "type": "drizzle", "wind": 12.0, "lightning": false, "glass": "drops", "lcol": "#D5DDE8", "lenergy": 0.26, "sun": 0},
	"spring_rain": {"season": 0, "name": "淅沥春雨", "sky": ["#7E96B4", "#9CB2CB", "#C7D3DE"], "gloom": 0.55, "type": "rain", "wind": 24.0, "lightning": false, "glass": "drops", "lcol": "#C2CEE0", "lenergy": 0.22, "sun": 0},
	"summer_sun": {"season": 1, "name": "盛夏晴空", "sky": ["#3FA8EA", "#83D1F7", "#D9F3FF"], "gloom": 0.0, "type": "none", "wind": 6.0, "lightning": false, "glass": "none", "lcol": "#FFE9B8", "lenergy": 0.52, "sun": 2},
	"summer_thunder": {"season": 1, "name": "雷阵雨", "sky": ["#3D445E", "#59627F", "#8B93A8"], "gloom": 0.72, "type": "heavy_rain", "wind": 46.0, "lightning": true, "glass": "heavy", "lcol": "#9EAECE", "lenergy": 0.16, "sun": 0},
	"summer_typhoon": {"season": 1, "name": "刮台风", "sky": ["#2F3A50", "#47566F", "#6E7E92"], "gloom": 0.85, "type": "typhoon_rain", "wind": 240.0, "lightning": true, "glass": "heavy", "lcol": "#8C9BB8", "lenergy": 0.14, "sun": 0},
	"summer_hail": {"season": 1, "name": "下冰雹", "sky": ["#566478", "#7A889C", "#A9B6C4"], "gloom": 0.62, "type": "hail", "wind": 30.0, "lightning": false, "glass": "drops", "lcol": "#B8C6DA", "lenergy": 0.20, "sun": 0},
	"autumn_sun": {"season": 2, "name": "秋高气爽", "sky": ["#6BB3E0", "#F2C98B", "#FBE6BE"], "gloom": 0.0, "type": "leaves", "wind": 22.0, "lightning": false, "glass": "none", "lcol": "#FFD9A0", "lenergy": 0.44, "sun": 3},
	"autumn_wind": {"season": 2, "name": "秋风落叶", "sky": ["#8C9BAE", "#C9B08E", "#E6D2AF"], "gloom": 0.25, "type": "wind_leaves", "wind": 150.0, "lightning": false, "glass": "none", "lcol": "#F0D8B8", "lenergy": 0.32, "sun": 0},
	"autumn_rain": {"season": 2, "name": "秋雨绵绵", "sky": ["#7F8AA0", "#9DA6B6", "#C6C8CE"], "gloom": 0.55, "type": "drizzle", "wind": 18.0, "lightning": false, "glass": "drops", "lcol": "#C6CCD8", "lenergy": 0.2, "sun": 0},
	"winter_snow": {"season": 3, "name": "飘雪", "sky": ["#9FB4CE", "#C5D5E8", "#EAF1F8"], "gloom": 0.18, "type": "snow", "wind": 12.0, "lightning": false, "glass": "frost", "lcol": "#E6F0FF", "lenergy": 0.36, "sun": 0},
	"winter_blizzard": {"season": 3, "name": "暴风雪", "sky": ["#6E7F99", "#97A7BD", "#C4D0DF"], "gloom": 0.55, "type": "blizzard", "wind": 190.0, "lightning": false, "glass": "frost", "lcol": "#C9D8EE", "lenergy": 0.24, "sun": 0},
	"winter_sleet": {"season": 3, "name": "雨夹雪", "sky": ["#8C9BB0", "#AEBBCB", "#D3DBE4"], "gloom": 0.48, "type": "sleet", "wind": 30.0, "lightning": false, "glass": "sleet", "lcol": "#D2DDEC", "lenergy": 0.26, "sun": 0},
}
## 面板按季节列的按钮顺序
var SEASON_ORDER := [
	{"label": "春", "ids": ["spring_sun", "spring_drizzle", "spring_rain"]},
	{"label": "夏", "ids": ["summer_sun", "summer_thunder", "summer_typhoon", "summer_hail"]},
	{"label": "秋", "ids": ["autumn_sun", "autumn_wind", "autumn_rain"]},
	{"label": "冬", "ids": ["winter_snow", "winter_blizzard", "winter_sleet"]},
]

## 季节配色：远山 / 中山 / 草地 / 草地暗部 / 树干 / 树冠主色 / 树冠亮色 / 树冠暗色
var PALETTES := [
	{"far": "#9EC9BC", "mid": "#7FB49F", "ground": "#A6D592", "ground_d": "#84BA78", "trunk": "#8A6250", "leaf": "#F6A9C6", "leaf_l": "#FBD3E2", "leaf_d": "#E687AC"},
	{"far": "#7FB6C9", "mid": "#5E9F97", "ground": "#86CB7C", "ground_d": "#66AB60", "trunk": "#7A5A48", "leaf": "#57AD66", "leaf_l": "#8FD481", "leaf_d": "#3F8C55"},
	{"far": "#C9A48F", "mid": "#B88A6E", "ground": "#D9B36C", "ground_d": "#BD9256", "trunk": "#7E5A48", "leaf": "#E88A45", "leaf_l": "#F5B95B", "leaf_d": "#C46C33"},
	{"far": "#C9D6E6", "mid": "#AEBDD2", "ground": "#F2F6FB", "ground_d": "#D7E2EF", "trunk": "#7E6C78", "leaf": "#F7FAFF", "leaf_l": "#FFFFFF", "leaf_d": "#DCE7F3"},
]
const GLOOM_COL := Color("#5A667C")


func _ready() -> void:
	set_process(true)
	_update_real_time()


func set_weather(id: String) -> void:
	if not WEATHERS.has(id):
		return
	weather_id = id
	queue_redraw()


func current_meta() -> Dictionary:
	return WEATHERS.get(weather_id, WEATHERS["spring_sun"])


func set_clock_override(hours: float) -> void:
	## 把窗外时钟钉在 hours 点（0..24）；截图 / 自检用
	debug_hour = fposmod(hours, 24.0)
	_update_real_time()
	queue_redraw()


func clear_clock_override() -> void:
	debug_hour = -1.0
	_update_real_time()
	queue_redraw()


## r19：挂钟调时 —— 把时间设到 hours 点并切到手动模式（手动时间继续按现实流速走动）
func set_manual_time(hours: float) -> void:
	manual_mode = true
	debug_hour = -1.0
	manual_hour = fposmod(hours, 24.0)
	_update_real_time()
	queue_redraw()


## r19：挂钟「跟随现实时间」—— 关掉手动模式，回到系统时钟
func follow_real_time() -> void:
	manual_mode = false
	debug_hour = -1.0
	real_time = true
	_update_real_time()
	queue_redraw()


## r19：当前时钟模式："real" 跟随现实 / "manual" 手动 / "override" 截图钉时
func time_mode() -> String:
	if debug_hour >= 0.0:
		return "override"
	return "manual" if manual_mode else "real"


func real_time_meta() -> Dictionary:
	## 现实时刻派生数据：hour / hh / mm / clock / phase / alt / day_k / tw / night_w / is_night / pm
	return rt


func _update_real_time() -> void:
	var h := debug_hour
	if h < 0.0:
		if manual_mode:
			h = manual_hour
		elif real_time:
			var td := Time.get_time_dict_from_system()
			h = float(int(td["hour"])) + float(int(td["minute"])) / 60.0 + float(int(td["second"])) / 3600.0
		else:
			h = 12.0
	rt = _calc_rt(h)


func _calc_rt(hour_f: float) -> Dictionary:
	var t24 := fposmod(hour_f, 24.0)
	var alt := cos((t24 - 12.0) / 12.0 * PI)                    # 太阳高度：正午 +1，午夜 -1
	var day_k := smoothstep(-0.12, 0.24, alt)                  # 0 = 夜，1 = 白天
	var tw := clampf(1.0 - absf(alt + 0.05) / 0.24, 0.0, 1.0)  # 晨昏（太阳贴着地平线）权重
	var night_w := clampf((1.0 - day_k) * (1.0 - tw * 0.72), 0.0, 1.0)
	var hh := int(floor(t24)) % 24
	var mm := int(floor((t24 - floor(t24)) * 60.0))
	return {
		"hour": t24, "hh": hh, "mm": mm,
		"clock": "%02d:%02d" % [hh, mm],
		"phase": _rt_phase(t24),
		"pm": t24 >= 12.0,
		"alt": alt, "day_k": day_k, "tw": tw, "night_w": night_w,
		"dl": smoothstep(-0.08, 0.88, alt),
		"is_night": alt < -0.12,
	}


func _rt_phase(h: float) -> String:
	if h < 4.5: return "深夜"
	if h < 6.2: return "拂晓"
	if h < 8.5: return "清晨"
	if h < 11.0: return "上午"
	if h < 13.5: return "正午"
	if h < 16.8: return "午后"
	if h < 18.6: return "黄昏"
	if h < 20.0: return "入夜"
	return "夜晚"


func _process(delta: float) -> void:
	if not active:
		return
	_t += delta
	if debug_hour < 0.0:
		if manual_mode:
			# r19：手动时间照常按现实流速往前走（1 秒 = 1/3600 小时）
			manual_hour = fposmod(manual_hour + delta / 3600.0, 24.0)
		_update_real_time()
	var m := current_meta()
	flash = 0.0
	if m["lightning"]:
		# r17：多段回击 —— 主闪（0~0.05s）+ 两次余闪（0.075s / 0.14s）+ 极淡拖尾（0.23s）
		var rate := 1.35
		var slot := int(_t * rate)
		var ph := fposmod(_t * rate, 1.0)
		if _hash(slot * 7.0 + 3.0) < 0.66:
			if slot != _bolt_slot:
				_bolt_slot = slot
				strike_count += 1
				last_bolt_x = 172.0 + _hash(slot * 3.7 + 9.0) * 128.0
			var f := 0.0
			if ph < 0.05:
				var p0 := ph / 0.05
				f = maxf(f, 1.0 - p0 * p0)
			for p in [[0.075, 0.72, 0.04], [0.14, 0.56, 0.075], [0.23, 0.30, 0.10]]:
				var dt0: float = ph - float(p[0])
				if dt0 >= 0.0 and dt0 < float(p[2]):
					var k := 1.0 - dt0 / float(p[2])
					f = maxf(f, float(p[1]) * k * k)
			flash = clampf(f, 0.0, 1.0)
	if debug_flash >= 0.0:
		flash = clampf(debug_flash, 0.0, 1.0)
		if _bolt_slot < 0:
			_bolt_slot = 2
			last_bolt_x = 236.0
	queue_redraw()


func _hash(i: float) -> float:
	return fposmod(sin(i * 12.9898 + 4.1414) * 43758.5453, 1.0)


func _gcol(hex: String, gloom: float, extra: float = 0.0) -> Color:
	var c := Color(hex)
	var g := clampf(gloom + extra, 0.0, 1.0)
	c = c.lerp(GLOOM_COL, g * 0.55).darkened(g * 0.22)
	# r15：现实时间 —— 夜里偏蓝压暗，晨昏染一点暖
	if _rt_day_k < 0.999 or _rt_tw > 0.001:
		c = c.lerp(Color("#1B2A54"), _rt_night_w * 0.52)
		c = c.darkened((1.0 - _rt_day_k) * 0.40 * (1.0 - _rt_tw * 0.55))
		if _rt_tw > 0.001:
			c = c.lerp(Color("#FFB27A"), _rt_tw * 0.16)
	return c


func _rt_sky(m: Dictionary) -> Array:
	## 按现实时间把天气的天空三色换算成此刻的配色：夜（深蓝）→ 晨昏（粉紫 / 橙红）→ 白天（天气本色）
	var day := [Color(m["sky"][0]), Color(m["sky"][1]), Color(m["sky"][2])]
	var gloom := float(m["gloom"])
	var night := [
		Color("#0A1029").lerp((day[0] as Color).darkened(0.5), 0.20 + gloom * 0.26),
		Color("#141E3E").lerp((day[1] as Color).darkened(0.5), 0.20 + gloom * 0.26),
		Color("#26325A").lerp((day[2] as Color).darkened(0.45), 0.20 + gloom * 0.26),
	]
	var pm := bool(rt.get("pm", false))
	var tw_cols := [Color("#4A4E93"), Color("#F08A72"), Color("#FFD08E")] if pm else [Color("#66559A"), Color("#F28FA6"), Color("#FFCB96")]
	if gloom > 0.4:
		tw_cols = [
			(tw_cols[0] as Color).lerp(Color("#3A4668"), 0.5),
			(tw_cols[1] as Color).lerp(Color("#7A7F9C"), 0.45),
			(tw_cols[2] as Color).lerp(Color("#A8A6B8"), 0.30),
		]
	var out := []
	for i in 3:
		var c: Color = (night[i] as Color).lerp(day[i], _rt_day_k)
		c = c.lerp(tw_cols[i], _rt_tw * (0.86 - gloom * 0.30))
		out.append(c)
	return out


func _sky_at(y: float) -> Color:
	## 取当前天空渐变在设计坐标 y 处的颜色（给月牙「咬」掉一口用）
	var sky := _rt_sky(current_meta())
	var u := clampf(y / H, 0.0, 1.0)
	if u < 0.5:
		return (sky[0] as Color).lerp(sky[1], u * 2.0)
	return (sky[1] as Color).lerp(sky[2], (u - 0.5) * 2.0)


func _draw_sky_bodies(m: Dictionary, season: int, t: float) -> void:
	## 太阳 / 月亮 / 星星：位置由现实时钟决定
	var sun_kind: int = m["sun"]
	var gloom: float = m["gloom"]
	var h24: float = float(rt.get("hour", 12.0))
	# —— 星星（夜里、云不厚时）——
	if _rt_night_w > 0.25 and gloom < 0.66:
		var sn := int(46.0 * _rt_night_w * (1.0 - gloom * 0.85))
		for i in sn:
			var sx: float = roundf(_hash(float(i) + 101.0) * 306.0 + 8.0)
			var sy: float = roundf(_hash(float(i) + 202.0) * 150.0 + 4.0)
			var twk := 0.55 + 0.45 * sin(t * (0.8 + _hash(float(i) + 5.0) * 1.6) + float(i) * 1.7)
			var sa := (0.35 + 0.6 * _hash(float(i) + 9.0)) * twk * _rt_night_w * (1.0 - gloom * 0.75)
			draw_rect(Rect2(sx, sy, 2, 2), Color(1.0, 0.97, 0.88, sa))
			if _hash(float(i) + 33.0) > 0.82:
				draw_rect(Rect2(sx - 2, sy + 0.5, 6, 1), Color(1.0, 0.97, 0.88, sa * 0.6))
				draw_rect(Rect2(sx + 0.5, sy - 2, 1, 6), Color(1.0, 0.97, 0.88, sa * 0.6))
	# —— 月亮：18:00 升起、00:00 最高、06:00 落下（右 → 左的弧线）——
	if _rt_night_w > 0.15 and gloom < 0.86:
		var mn_u := fposmod(h24 + 6.0, 24.0) / 12.0
		if mn_u >= 0.0 and mn_u <= 1.0:
			var mp := Vector2(52.0 + mn_u * 216.0, 182.0 - sin(mn_u * PI) * 118.0)
			var mvis := clampf((1.0 - gloom) * 1.3, 0.0, 1.0) * _rt_night_w
			draw_circle(mp, 30.0, Color(0.80, 0.86, 1.0, 0.07 * mvis))
			draw_circle(mp, 22.0, Color(0.85, 0.90, 1.0, 0.09 * mvis))
			draw_circle(mp, 16.0, Color(Color("#FFF3CF"), mvis))
			var bite: Vector2 = mp + Vector2(7.5, -3.5)
			draw_circle(bite, 14.0, Color(_sky_at(bite.y), 1.0))
			draw_circle(mp + Vector2(-6.0, 3.0), 2.2, Color(0.85, 0.82, 0.74, 0.5 * mvis))
			draw_circle(mp + Vector2(-2.0, -5.0), 1.6, Color(0.85, 0.82, 0.74, 0.45 * mvis))
	# —— 太阳：晴天 / 夏 / 秋的白天，沿日出（6:00 左）到日落（18:00 右）的弧线走 ——
	if sun_kind >= 2 and _rt_day_k > 0.03 and h24 > 5.0 and h24 < 19.5:
		var u := clampf((h24 - 6.0) / 12.0, 0.0, 1.0)
		if u > 0.0 and u < 1.0:
			var sc := Vector2(40.0 + u * 240.0, 186.0 - sin(u * PI) * 128.0)
			var sun_col := Color("#FFF2B8") if sun_kind == 2 else Color("#FFE4A6")
			if _rt_tw > 0.2:
				sun_col = sun_col.lerp(Color("#FF9E5A"), _rt_tw * 0.8)
			var vis := clampf(_rt_day_k * 1.15 + _rt_tw * 0.4, 0.0, 1.0)
			# r17：晴天的柔和光柱（从太阳向外淡淡散开，慢慢转）
			if _rt_day_k > 0.5 and gloom < 0.2:
				for k2 in 7:
					var a2 := float(k2) * TAU / 7.0 + t * 0.045 + 0.35
					var dir := Vector2(cos(a2), sin(a2))
					draw_line(sc + dir * 24.0, sc + dir * 92.0, Color(sun_col, 0.05 * vis), 16.0, true)
					draw_line(sc + dir * 24.0, sc + dir * 70.0, Color(sun_col, 0.04 * vis), 6.0, true)
			for r in 3:
				draw_circle(sc, 30.0 + float(r) * 9.0, Color(sun_col, 0.10 * vis))
			if sun_kind == 2 and season == 1 and _rt_tw < 0.3:
				for k in 10:
					var a := float(k) * TAU / 10.0 + t * 0.25
					draw_line(sc + Vector2(cos(a), sin(a)) * 34.0, sc + Vector2(cos(a), sin(a)) * 44.0, Color(sun_col, 0.75 * vis), 2.0)
			draw_circle(sc, 21.0, Color(sun_col, vis))


func _draw() -> void:
	_sc = size.x / W if size.x > 1.0 else 1.0
	if _sc <= 0.01:
		_sc = 1.0
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(_sc, _sc))
	if rt.is_empty():
		_update_real_time()
	_rt_day_k = float(rt.get("day_k", 1.0))
	_rt_tw = float(rt.get("tw", 0.0))
	_rt_night_w = float(rt.get("night_w", 0.0))
	_rt_dl = float(rt.get("dl", 1.0))
	var m := current_meta()
	var season: int = m["season"]
	var pal: Dictionary = PALETTES[season]
	var gloom: float = m["gloom"]
	var wind: float = m["wind"]
	var wtype: String = m["type"]
	var t := _t
	# —— 天空（24 段渐变；配色按现实时间换算）——
	var sky := _rt_sky(m)
	var top: Color = sky[0]
	var mid: Color = sky[1]
	var bot: Color = sky[2]
	for i in 24:
		var u := float(i) / 23.0
		var c: Color = top.lerp(mid, u * 2.0) if u < 0.5 else mid.lerp(bot, (u - 0.5) * 2.0)
		draw_rect(Rect2(0, float(i) * 9.5, W, 9.6), c)
	# —— 太阳 / 月亮 / 星星（按现实时钟）——
	_draw_sky_bodies(m, season, t)
	# —— 云层 ——
	_draw_clouds(m, t)
	# —— 雷阵雨 / 台风的乌云压顶 ——
	if wtype == "typhoon_rain":
		_draw_typhoon_clouds(t)
	elif wtype == "heavy_rain" or wtype == "hail" or wtype == "blizzard":
		# r17：压顶乌云改多层软团（云底暗、云顶微亮受天光），滚动更快更有厚度
		for i in 6:
			var fi := float(i)
			var cx := fposmod(fi * 68.0 - t * (18.0 + wind * 0.12) * (0.7 + _hash(fi * 1.7 + 3.0) * 0.6), 420.0) - 65.0
			var cy := 16.0 + float(i % 3) * 14.0
			var cw := 108.0 + _hash(fi * 2.3 + 1.0) * 56.0
			var dark := _hash(fi * 4.1 + 2.0)
			_cloud(cx, cy, cw, Color(0.20 + dark * 0.06, 0.24 + dark * 0.06, 0.33 + dark * 0.06, 0.78))
			_cloud(cx + cw * 0.07, cy + 10.0, cw * 0.82, Color(0.12, 0.15, 0.23, 0.50))
			_cloud(cx + cw * 0.10, cy - 8.0, cw * 0.58, Color(0.38, 0.43, 0.55, 0.30))
	# —— 远山 / 近山 ——
	var far := _gcol(pal["far"], gloom)
	var midc := _gcol(pal["mid"], gloom, 0.08)
	draw_colored_polygon(PackedVector2Array([Vector2(0, 186), Vector2(46, 150), Vector2(92, 172), Vector2(148, 138), Vector2(206, 176), Vector2(252, 156), Vector2(320, 180), Vector2(320, 226), Vector2(0, 226)]), far)
	draw_colored_polygon(PackedVector2Array([Vector2(0, 200), Vector2(64, 170), Vector2(126, 196), Vector2(190, 172), Vector2(254, 198), Vector2(320, 180), Vector2(320, 228), Vector2(0, 228)]), midc)
	if season == 3:
		# 冬：山脊积雪
		draw_line(Vector2(46, 150), Vector2(66, 164), Color("#FFFFFF", 0.9), 3.0)
		draw_line(Vector2(148, 138), Vector2(176, 158), Color("#FFFFFF", 0.9), 3.0)
		draw_line(Vector2(252, 156), Vector2(270, 168), Color("#FFFFFF", 0.85), 3.0)
	elif season == 0:
		# 春：山坡上淡淡的花点
		for i in 9:
			var fx := 20.0 + _hash(float(i) + 5.0) * 280.0
			var fy := 190.0 + _hash(float(i) + 21.0) * 26.0
			draw_rect(Rect2(round(fx), round(fy), 3, 3), Color("#F9C6D8", 0.85))
	# —— 地面 ——
	# r17：雨天湿地（压暗 + 反光带），湿度和雨量走
	var wet_ground := wtype == "drizzle" or wtype == "rain" or wtype == "heavy_rain" or wtype == "typhoon_rain" or wtype == "sleet" or wtype == "hail"
	var wet_k := 0.35
	if wtype == "rain":
		wet_k = 0.55
	elif wtype == "heavy_rain":
		wet_k = 0.78
	elif wtype == "typhoon_rain":
		wet_k = 0.9
	elif wtype == "hail":
		wet_k = 0.6
	elif wtype == "sleet":
		wet_k = 0.45
	var gc := _gcol(pal["ground"], gloom, 0.05)
	var gcd := _gcol(pal["ground_d"], gloom, 0.1)
	draw_rect(Rect2(0, GROUND_Y, W, H - GROUND_Y), gc)
	draw_rect(Rect2(0, GROUND_Y, W, 4), gcd)
	if season == 3:
		# 雪地起伏的小雪堆
		for i in 4:
			var sx := float(i) * 86.0 + 12.0
			_ellipse(Vector2(sx, GROUND_Y + 16.0 + float(i % 2) * 12.0), 46.0, 10.0, Color("#FFFFFF", 0.55))
	draw_rect(Rect2(0, GROUND_Y + 26, W, 4), Color(gcd, 0.5))
	draw_rect(Rect2(0, GROUND_Y + 40, W, H - GROUND_Y - 40), Color(gcd, 0.65))
	if wet_ground:
		draw_rect(Rect2(0, GROUND_Y, W, H - GROUND_Y), Color(0.12, 0.18, 0.26, 0.16 * wet_k))
		draw_rect(Rect2(0, GROUND_Y + 2, W, 2.0), Color(0.86, 0.93, 1.0, 0.16 * wet_k))
		# 湿地面上的碎反光（缓缓滑过的横向高光）
		for i in 5:
			var hy := GROUND_Y + 10.0 + float(i) * 8.0
			var hx := fposmod(t * 9.0 + float(i) * 71.0, 360.0) - 20.0
			_ellipse(Vector2(hx, hy), 26.0, 1.6, Color(0.88, 0.95, 1.0, 0.10 * wet_k))
	# 草叶 / 花 / 落叶 / 雪点
	if season == 1:
		for i in 16:
			var gx := float(i) * 21.0 + _hash(float(i) + 60.0) * 12.0
			var sway := sin(t * 2.0 + float(i)) * (1.5 + wind * 0.02)
			draw_line(Vector2(gx, GROUND_Y + 12.0), Vector2(gx + sway, GROUND_Y + 4.0), Color("#4E9B5E", 0.8), 2.0)
	elif season == 0:
		for i in 10:
			var gx2 := 8.0 + float(i) * 31.0 + _hash(float(i) + 9.0) * 10.0
			var gy2 := GROUND_Y + 10.0 + _hash(float(i) + 15.0) * 26.0
			draw_rect(Rect2(round(gx2), round(gy2), 4, 4), Color("#FFF6E8") if i % 2 == 0 else Color("#F9A8C6"))
			draw_rect(Rect2(round(gx2) + 1, round(gy2) + 4, 2, 5), Color("#5FA868"))
	elif season == 2:
		for i in 9:
			var gx3 := 10.0 + float(i) * 34.0 + _hash(float(i) + 3.0) * 14.0
			var gy3 := GROUND_Y + 8.0 + _hash(float(i) + 11.0) * 30.0
			draw_rect(Rect2(round(gx3), round(gy3), 5, 3), Color("#D9822B", 0.8) if i % 2 == 0 else Color("#E9A84E", 0.8))
	# —— 雨天地面水洼（r17：多层水面 + 映天高光 + 双圈扩散涟漪）——
	if wet_ground and wtype != "hail":
		var pn := 3
		if wtype == "heavy_rain" or wtype == "typhoon_rain" or wtype == "sleet":
			pn = 4
		for i in pn:
			var px := 34.0 + float(i) * 78.0 + _hash(float(i) + 33.0) * 18.0
			var py := GROUND_Y + 16.0 + float(i % 2) * 16.0
			var pw := 26.0 + _hash(float(i) + 47.0) * 12.0
			_ellipse(Vector2(px, py + 1.6), pw, 6.6, Color(0.16, 0.22, 0.30, 0.30 * (0.5 + wet_k * 0.5)))
			_ellipse(Vector2(px, py), pw, 6.0, Color(0.72, 0.85, 0.94, 0.78))
			_ellipse(Vector2(px - pw * 0.18, py - 1.4), pw * 0.52, 2.2, Color(0.92, 0.97, 1.0, 0.42))
			var rr := fposmod(t * 0.7 + float(i) * 0.37, 1.0)
			_ellipse_ring(Vector2(px - 6.0 + float(i) * 5.0, py), 4.0 + rr * pw * 0.55, 1.2 + rr * 2.8, Color(1, 1, 1, (1.0 - rr) * 0.6))
			var rr2 := fposmod(t * 0.7 + float(i) * 0.37 + 0.45, 1.0)
			_ellipse_ring(Vector2(px + pw * 0.30, py + 1.0), 2.0 + rr2 * 10.0, 0.8 + rr2 * 2.0, Color(1, 1, 1, (1.0 - rr2) * 0.42))
	# —— 树（随季节换装、随天气摇摆）——
	_draw_tree(season, pal, t, wind, gloom, m)
	# —— 季节小点缀：蝴蝶 / 飞鸟 / 雪人（前三样只在白天出来）——
	if weather_id == "spring_sun":
		if _rt_day_k > 0.3:
			_draw_butterflies(t)
	elif weather_id == "summer_sun":
		if _rt_day_k > 0.3:
			_draw_birds(t, 3, Color("#FFFDF4"))
	elif weather_id == "autumn_sun":
		if _rt_day_k > 0.3:
			_draw_geese(t)
	elif weather_id == "winter_snow" or weather_id == "winter_blizzard" or weather_id == "winter_sleet":
		_draw_snowman(gloom)
	elif weather_id == "summer_thunder" or weather_id == "summer_hail" or weather_id == "autumn_rain":
		# 雨天的小蘑菇
		for i in 2:
			var mx := 36.0 + float(i) * 44.0
			var my := GROUND_Y + 22.0 + float(i) * 12.0
			draw_rect(Rect2(mx + 3, my, 3, 8), Color("#FFF6E8"))
			_ellipse(Vector2(mx + 4.5, my), 8.0, 4.5, Color("#E0667E"))
			draw_rect(Rect2(mx + 1, my - 3, 2, 2), Color("#FFF6E8"))
	# —— 天气粒子 ——
	match wtype:
		"petals":
			_draw_petals(t, wind)
		"drizzle":
			_draw_rain(t, 40, 6.0, 140.0, wind, 0.40, 0.95)
		"rain":
			_draw_rain(t, 78, 11.0, 235.0, wind, 0.50, 1.35)
		"heavy_rain":
			_draw_rain(t, 120, 17.0, 340.0, wind, 0.52, 1.55)
		"typhoon_rain":
			_draw_rain(t, 140, 23.0, 430.0, wind, 0.50, 1.45)
			_draw_wind_streaks(t, 9, 0.42)
			_draw_flying_leaves(t, 16)
		"snow":
			_draw_snow(t, 62, 26.0, 52.0, wind, 2.6)
		"blizzard":
			_draw_snow(t, 120, 70.0, 120.0, wind, 2.8)
			_draw_wind_streaks(t, 7, 0.40)
		"sleet":
			_draw_rain(t, 34, 7.0, 190.0, wind, 0.38, 0.95)
			_draw_snow(t, 32, 28.0, 56.0, wind, 2.4)
		"hail":
			_draw_hail(t)
		"leaves":
			_draw_leaves(t, 22, wind)
		"wind_leaves":
			_draw_leaves(t, 38, wind)
			_draw_wind_streaks(t, 8, 0.5)
	# —— 闪电（r17：多段回击 + 折线主干 + 分叉 + 云层亮斑 + 整窗余辉）——
	if flash > 0.0:
		_draw_lightning(t)
	# —— r16 现实时间 / 天气的三层罩：白天微压暗（dl）→ 夜色 → 阴雨灰压（同一层罩住雨雪 / 闪电 / 草地）——
	if _rt_dl < 0.999:
		draw_rect(Rect2(0, 0, W, H), Color(0.05, 0.08, 0.18, 0.20 * (1.0 - _rt_dl)))
	if _rt_night_w > 0.002:
		draw_rect(Rect2(0, 0, W, H), Color(0.04, 0.07, 0.20, 0.52 * _rt_night_w))
	if gloom > 0.001:
		draw_rect(Rect2(0, 0, W, H), Color(0.16, 0.20, 0.27, 0.22 * gloom))
	# —— 玻璃（r16 重绘）：反光带 / 四角斜切 / 四边高光 / 晴天扫光 / 雨珠 + 水痕 / 霜花冰晶 ——
	_draw_glass(m, t, wtype, wind, gloom, flash)
	# r17：窗玻璃左上角的「天气名 + 时刻」标签已去掉（只留风景本身）
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _reset_xf() -> void:
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(_sc, _sc))


func _ellipse(c: Vector2, rx: float, ry: float, col: Color) -> void:
	draw_set_transform(c * _sc, 0.0, Vector2(_sc, _sc * ry / maxf(1.0, rx)))
	draw_circle(Vector2.ZERO, rx, col)
	_reset_xf()


func _ellipse_ring(c: Vector2, rx: float, ry: float, col: Color) -> void:
	draw_set_transform(c * _sc, 0.0, Vector2(_sc, _sc * ry / maxf(1.0, rx)))
	draw_circle(Vector2.ZERO, rx, col, false, 1.5)
	_reset_xf()


func _cloud(cx: float, cy: float, w: float, col: Color) -> void:
	## r17：软团云 —— 底边压平、上缘由几团大小不同的圆弧叠出（不再用方块楼梯）
	var h := w * 0.17
	_ellipse(Vector2(cx + w * 0.50, cy + h * 0.62), w * 0.50, h * 0.40, col)
	_ellipse(Vector2(cx + w * 0.24, cy + h * 0.30), w * 0.20, h * 0.44, col)
	_ellipse(Vector2(cx + w * 0.45, cy - h * 0.05), w * 0.23, h * 0.68, col)
	_ellipse(Vector2(cx + w * 0.66, cy + h * 0.16), w * 0.20, h * 0.54, col)
	_ellipse(Vector2(cx + w * 0.82, cy + h * 0.44), w * 0.13, h * 0.34, col)
	_ellipse(Vector2(cx + w * 0.38, cy - h * 0.36), w * 0.12, h * 0.42, col)


func _draw_clouds(m: Dictionary, t: float) -> void:
	var wtype: String = m["type"]
	var gloom: float = m["gloom"]
	if wtype == "typhoon_rain" or wtype == "heavy_rain" or wtype == "hail" or wtype == "blizzard":
		return
	var wind: float = m["wind"]
	var n := 4
	if wtype == "none" or wtype == "petals" or wtype == "leaves" or wtype == "wind_leaves":
		n = 5
	elif wtype == "rain" or wtype == "drizzle" or wtype == "sleet":
		n = 6
	elif wtype == "snow":
		n = 5
	# r17：远近两层（远层小、慢、淡；近层大、快、更实）＋ 阵风让漂移速度轻轻起伏
	var gust := 0.86 + 0.14 * sin(t * 0.7 + 0.3)
	for i in n:
		var fi := float(i)
		var far_layer := (i % 2 == 0)
		var sp := (4.0 + fi * 1.6 + wind * 0.05) * 0.62 * gust if far_layer else (5.5 + fi * 1.9 + wind * 0.06) * gust
		var cx := fposmod(fi * 91.0 + 14.0 + t * sp, 460.0) - 70.0
		var cy := (28.0 + float(i % 2) * 12.0) if far_layer else (24.0 + float(i % 3) * 15.0)
		var cw := (62.0 + _hash(fi * 3.1 + 1.0) * 34.0) if far_layer else (92.0 + _hash(fi * 2.3 + 1.0) * 44.0)
		var col: Color
		if gloom < 0.3:
			col = Color(1.0, 0.995, 0.975, 0.66 if far_layer else 0.94)
		else:
			var g := 0.80 + (1.0 - gloom) * 0.12
			col = Color(g, g + 0.02, g + 0.06, 0.68 if far_layer else 0.90)
		col = col.lerp(Color(0.42, 0.48, 0.62, col.a), _rt_night_w * 0.42)
		_cloud(cx, cy, cw, col)
		if gloom > 0.15:
			# 阴天：云底再压一层冷灰
			_cloud(cx + cw * 0.05, cy + 8.0, cw * 0.88, Color(0.36, 0.41, 0.50, 0.42 * (0.45 + gloom * 0.55)))
		elif _rt_night_w < 0.35:
			# 晴天：云底一点淡淡的藕荷灰，有体积不呆板
			_cloud(cx + cw * 0.06, cy + 7.0, cw * 0.86, Color(0.78, 0.82, 0.92, 0.30 if far_layer else 0.38))


func _draw_typhoon_clouds(t: float) -> void:
	# r17：台风眼 —— 外圈压顶暗云 + 四臂旋转软云（内圈紧、外圈松；云臂暗底 + 受光面亮层，比天色更暗/更亮能读出来），
	#      云眼透出一小块天光，底层压一层雨幕纱
	var c := Vector2(224.0, 70.0)
	for i in 4:
		var fi := float(i)
		var cx := fposmod(fi * 86.0 - t * 26.0, 480.0) - 80.0
		_cloud(cx, 6.0 + float(i % 2) * 10.0, 152.0, Color(0.09, 0.115, 0.17, 0.88))
	for arm in 4:
		var base_a := float(arm) * TAU / 4.0 + t * (1.15 + 0.12 * float(arm % 2))
		for k in 8:
			var fk := float(k)
			var a := base_a + fk * 0.30
			var r := 14.0 + fk * 12.5
			var p := c + Vector2(cos(a), sin(a) * 0.60) * r
			var sz := 42.0 - fk * 3.4
			var bc := 0.11 + 0.10 * (1.0 - fk / 8.0)
			_cloud(p.x - sz * 0.5, p.y - 5.0, sz, Color(bc, bc + 0.03, bc + 0.085, 0.88))
			# 云臂受光面（偏上、靠云眼一侧略亮，螺旋更有体积）
			_cloud(p.x - sz * 0.5 + 6.0, p.y - 11.0, sz * 0.62, Color(bc + 0.15, bc + 0.18, bc + 0.24, 0.52))
	# 云眼
	draw_circle(c, 18.0, Color(0.55, 0.64, 0.76, 0.42))
	draw_circle(c + Vector2(cos(t * 0.6) * 2.0, sin(t * 0.6) * 1.2), 11.0, Color(0.84, 0.90, 0.96, 0.60))
	draw_rect(Rect2(0, 0, W, 112), Color(0.14, 0.18, 0.26, 0.22))


func _draw_tree(season: int, pal: Dictionary, t: float, wind: float, gloom: float, _m: Dictionary) -> void:
	var osc := sin(t * (1.4 + wind * 0.03)) * (1.5 + wind * 0.055)
	var lean := wind * 0.085
	var sway := osc + lean
	var trunk_col := _gcol(pal["trunk"], gloom)
	# 树干
	var bx := Vector2(TREE_X, TREE_Y)
	var top := Vector2(TREE_X + sway * 0.55, TREE_Y - 62.0)
	draw_colored_polygon(PackedVector2Array([bx + Vector2(-6, 0), bx + Vector2(-4, -1), top + Vector2(-3.5, 0), top + Vector2(3.5, 0), bx + Vector2(4, -1), bx + Vector2(6, 0)]), trunk_col)
	# 枝桠
	draw_line(top + Vector2(0, 8), top + Vector2(-20 + sway * 0.4, -18), trunk_col, 4.0)
	draw_line(top + Vector2(0, 16), top + Vector2(22 + sway * 0.5, -8), trunk_col, 4.0)
	draw_line(top + Vector2(0, 2), top + Vector2(4 + sway * 0.5, -24), trunk_col, 4.0)
	if season == 3:
		# 冬：光秃秃的枝桠上积着雪（r17：沿着枝桠走向描一层白，不再用悬空的横条）
		var wc := Color("#FFFFFF", 0.92)
		var b1 := top + Vector2(0, 8)
		var e1 := top + Vector2(-20 + sway * 0.4, -18)
		var b2 := top + Vector2(0, 16)
		var e2 := top + Vector2(22 + sway * 0.5, -8)
		var b3 := top + Vector2(0, 2)
		var e3 := top + Vector2(4 + sway * 0.5, -24)
		draw_line(b1.lerp(e1, 0.28) + Vector2(0, -2), e1 + Vector2(0, -2), wc, 3.6, true)
		draw_line(b2.lerp(e2, 0.30) + Vector2(0, -2), e2 + Vector2(0, -2), wc, 3.6, true)
		draw_line(b3.lerp(e3, 0.18) + Vector2(0, -2), e3 + Vector2(0, -2), wc, 3.6, true)
		draw_circle(top + Vector2(0, -3), 3.4, wc)
		return
	# 树冠：三团像素圆叶
	var cc := Vector2(TREE_X + sway, TREE_Y - 74.0)
	var leaf := _gcol(pal["leaf"], gloom)
	var leaf_l := _gcol(pal["leaf_l"], gloom, -0.3)
	var leaf_d := _gcol(pal["leaf_d"], gloom, 0.15)
	draw_circle(cc + Vector2(-20, 8), 22.0, leaf_d)
	draw_circle(cc + Vector2(20, 6), 23.0, leaf_d)
	draw_circle(cc + Vector2(0, -10), 25.0, leaf)
	draw_circle(cc + Vector2(-14, -2), 18.0, leaf)
	draw_circle(cc + Vector2(15, -4), 18.0, leaf)
	draw_circle(cc + Vector2(-12, -14), 13.0, leaf_l)
	draw_circle(cc + Vector2(8, -18), 10.0, leaf_l)
	# 树冠上的小亮点（花 / 果 / 叶脉）
	var dots := 7
	for i in dots:
		var dx := (float(i) - 3.0) * 9.0 + sin(float(i) * 2.1) * 4.0
		var dy := -18.0 + _hash(float(i) + float(season) * 13.0) * 34.0
		var dotc := leaf_l.lightened(0.25) if season != 2 else Color("#FFD98A")
		draw_rect(Rect2(round(cc.x + dx), round(cc.y + dy), 4, 4), Color(dotc, 0.9))
	# 台风 / 暴风雪里被吹跑的叶子
	if wind > 120.0:
		for i in 5:
			var a := fposmod(t * 1.3 + float(i) * 0.2, 1.0)
			var lp := Vector2(cc.x + 20.0 + a * 90.0, cc.y - 10.0 + sin(a * 9.0 + float(i)) * 14.0 - a * 10.0)
			draw_set_transform(lp * _sc, a * 8.0, Vector2(_sc, _sc))
			draw_rect(Rect2(-4, -2.5, 8, 5), Color(leaf, (1.0 - a) * 0.9))
			_reset_xf()


func _draw_butterflies(t: float) -> void:
	for i in 2:
		var cx := 96.0 + float(i) * 74.0 + sin(t * 0.9 + float(i) * 2.0) * 26.0
		var cy := 150.0 + sin(t * 1.7 + float(i) * 1.4) * 12.0 - float(i) * 22.0
		var flap := 2.0 + 3.0 * absf(sin(t * 9.0 + float(i)))
		var col := Color("#FFF6E8") if i == 0 else Color("#FFE08A")
		_ellipse(Vector2(cx - flap, cy), 4.5, 3.3, col)
		_ellipse(Vector2(cx + flap, cy), 4.5, 3.3, col)
		draw_rect(Rect2(cx - 1, cy - 3, 2, 7), Color("#4A3A52"))


func _draw_birds(t: float, n: int, col: Color) -> void:
	for i in n:
		var bx := 150.0 + float(i) * 28.0 + fposmod(t * 16.0 + float(i) * 12.0, 130.0)
		var by := 74.0 + float(i % 2) * 12.0 + sin(t * 2.2 + float(i)) * 4.0
		var wing := 4.0 + 2.5 * sin(t * 7.5 + float(i) * 1.3)
		draw_line(Vector2(bx - 7, by - wing), Vector2(bx, by), col, 2.0)
		draw_line(Vector2(bx, by), Vector2(bx + 7, by - wing), col, 2.0)


func _draw_geese(t: float) -> void:
	# 人字形南飞的大雁
	var hx := fposmod(t * 20.0 + 30.0, 420.0) - 40.0
	var hy := 70.0 + sin(t * 0.8) * 6.0
	for i in 5:
		var off := Vector2(-float(i) * 13.0, (2.5 - absf(float(i) - 2.0)) * 7.0) if i > 0 else Vector2.ZERO
		var p := Vector2(hx, hy) + off
		var wing := 3.0 + 2.0 * sin(t * 6.0 + float(i))
		draw_line(p + Vector2(-6, -wing), p, Color("#3A3344"), 2.0)
		draw_line(p, p + Vector2(6, -wing), Color("#3A3344"), 2.0)


func _draw_snowman(gloom: float) -> void:
	var bx := 58.0
	var by := GROUND_Y + 26.0
	var wc := Color("#FFFFFF").lerp(GLOOM_COL, gloom * 0.2)
	draw_circle(Vector2(bx, by), 16.0, wc)
	draw_circle(Vector2(bx, by - 22.0), 11.0, wc)
	draw_circle(Vector2(bx - 4, by - 26.0), 1.6, Color("#3A3344"))
	draw_circle(Vector2(bx + 4, by - 26.0), 1.6, Color("#3A3344"))
	draw_rect(Rect2(bx - 1, by - 23.0, 9, 3), Color("#E88A45"))
	draw_rect(Rect2(bx - 10, by - 40.0, 20, 3), Color("#5A4A5A"))
	draw_rect(Rect2(bx - 7, by - 49.0, 14, 10), Color("#5A4A5A"))
	draw_rect(Rect2(bx - 11, by - 13.0, 22, 4), Color("#E0667E"))
	draw_circle(Vector2(bx, by - 6.0), 2.2, Color("#3A3344"))
	draw_circle(Vector2(bx, by + 3.0), 2.2, Color("#3A3344"))
	draw_line(Vector2(bx - 15, by - 18.0), Vector2(bx - 28, by - 26.0), Color("#8A6250"), 2.0)
	draw_line(Vector2(bx + 15, by - 18.0), Vector2(bx + 28, by - 28.0), Color("#8A6250"), 2.0)


func _draw_petals(t: float, wind: float) -> void:
	for i in 26:
		var sp := 20.0 + _hash(float(i) + 1.0) * 16.0
		var y := fposmod(t * sp + _hash(float(i) + 7.0) * 300.0, 300.0) - 12.0
		var x := fposmod(_hash(float(i) + 3.0) * 360.0 + t * wind + sin(t * 1.6 + float(i)) * 16.0 - y * 0.25, 360.0) - 20.0
		var sz := 3.0 + _hash(float(i) + 11.0) * 2.0
		var col := Color("#F9B7CF") if i % 3 != 0 else Color("#FFE3EC")
		draw_set_transform(Vector2(x, y) * _sc, t * (1.5 + _hash(float(i)) * 1.5) + float(i), Vector2(_sc, _sc))
		draw_rect(Rect2(-sz, -sz * 0.6, sz * 2.0, sz * 1.2), Color(col, 0.92))
		_reset_xf()


func _draw_rain(t: float, count: int, length: float, speed: float, wind: float, alpha: float, width: float) -> void:
	# r17：雨分远 / 中 / 近三层（远：细短淡慢；中：主雨层；近：粗长亮快，带渐淡拖尾）
	#      阵风让雨线斜度 / 疏密 / 长短轻轻起伏；倾斜方向与水平漂移一致（风从左往右吹）；
	#      再叠一层贴地雨雾与地面溅起的水花 / 水圈
	var gust := 0.84 + 0.16 * sin(t * 1.7) + 0.07 * sin(t * 4.3 + 1.1)
	var eff_wind := wind * gust
	var slant := clampf(eff_wind / maxf(speed, 1.0), 0.0, 0.95)   # 与雨滴实际速度方向一致（原版斜率过大像斜纹布）
	var base_col := Color(0.80, 0.88, 0.98)
	var hi_col := Color(0.95, 0.98, 1.0)
	# —— 贴地雨雾（大雨 / 大风时更明显，压在草地底部前面）——
	var mist_a := clampf(0.22 + wind / 240.0 * 0.5 + float(count) / 400.0, 0.0, 0.8)
	if mist_a > 0.25:
		var breathe := 0.85 + 0.15 * sin(t * 0.9 + 0.6)
		draw_rect(Rect2(0, GROUND_Y - 44.0, W, 72.0), Color(0.82, 0.88, 0.95, 0.09 * mist_a * breathe))
		for i in 3:
			var mx := fposmod(t * (13.0 + float(i) * 8.0) + float(i) * 118.0, W + 170.0) - 85.0
			_ellipse(Vector2(mx, GROUND_Y - 8.0 + float(i) * 6.0), 112.0, 13.0, Color(0.84, 0.90, 0.96, 0.10 * mist_a * breathe))
	# —— ① 远景薄雨：细、短、慢、淡 ——
	var far_n := count / 2
	for i in far_n:
		var fi := float(i) + 400.0
		var sp := speed * 0.52 * (0.8 + 0.4 * _hash(fi * 1.7 + 2.0))
		var y := fposmod(t * sp + _hash(fi * 2.3 + 5.0) * 310.0, 310.0) - 8.0
		var x0 := _hash(fi * 3.1 + 17.0) * 360.0
		var x := fposmod(x0 + y * slant * 0.72 + t * eff_wind * 0.55, 380.0) - 30.0
		var l := length * 0.55 * (0.7 + 0.6 * _hash(fi * 1.3 + 23.0))
		draw_line(Vector2(x, y), Vector2(x - l * slant * 0.72, y - l), Color(base_col, alpha * 0.36), maxf(0.8, width * 0.6))
	# —— ② 主雨层 ——
	for i in count:
		var sp := speed * (0.78 + _hash(float(i) + 2.0) * 0.44)
		var y := fposmod(t * sp + _hash(float(i) + 5.0) * 320.0, 300.0) - 8.0
		var x0 := _hash(float(i) + 17.0) * 360.0
		var x := fposmod(x0 + y * slant + t * eff_wind, 380.0) - 30.0
		var l := length * (0.7 + _hash(float(i) + 23.0) * 0.6)
		var a2 := alpha * (0.58 + 0.42 * _hash(float(i) + 41.0))
		draw_line(Vector2(x, y), Vector2(x - l * slant, y - l), Color(base_col, a2), width)
		# 雨滴头部（下端）更亮一点：模拟下落的动态模糊
		draw_line(Vector2(x, y), Vector2(x + 2.0 * slant, y - 2.0), Color(hi_col, a2 * 0.95), maxf(1.0, width * 0.85))
	# —— ③ 近景大雨滴：粗、长、快、亮，前段虚后段实的渐淡拖尾 ——
	var near_n := 5 + count / 9
	for j in near_n:
		var fj := float(j) + 800.0
		var sp2 := speed * 1.25 * (0.8 + 0.4 * _hash(fj * 1.9 + 1.0))
		var y2 := fposmod(t * sp2 + _hash(fj * 2.7 + 3.0) * 340.0, 330.0) - 14.0
		var x2 := fposmod(_hash(fj * 3.3 + 11.0) * 380.0 + y2 * slant + t * eff_wind * 1.15, 400.0) - 40.0
		var l2 := length * 1.7 * (0.8 + 0.5 * _hash(fj * 1.1 + 7.0))
		var a3 := alpha * 0.85
		draw_line(Vector2(x2, y2), Vector2(x2 - l2 * slant, y2 - l2), Color(0.90, 0.95, 1.0, a3 * 0.24), width * 1.9)
		draw_line(Vector2(x2, y2), Vector2(x2 - l2 * 0.60 * slant, y2 - l2 * 0.60), Color(0.96, 0.98, 1.0, a3 * 0.85), width * 1.05)
	# —— ④ 地面溅起的水花 + 扩散水圈 ——
	_draw_ground_splashes(t, count, alpha, slant)


func _draw_ground_splashes(t: float, count: int, alpha: float, slant: float) -> void:
	## 雨点打在地面上的溅花（小皇冠）与扩散水圈：每滴都有独立节奏，随时间循环
	var n := clampi(count / 5, 6, 26)
	for i in n:
		var fi := float(i) + 1200.0
		var rate := 2.0 + _hash(fi * 1.3) * 1.7
		var tt := t * rate + _hash(fi * 2.1 + 1.0) * 7.0
		var cyc := floorf(tt)
		var k := tt - cyc
		var sx := _hash(fi * 3.7 + cyc * 5.13) * (W - 12.0) + 6.0
		var sy := GROUND_Y + 6.0 + _hash(fi * 2.9 + cyc * 3.31) * (H - GROUND_Y - 12.0)
		var fade := 1.0 - k
		# 扩散水圈（扁椭圆环）
		if k > 0.08:
			var u0 := clampf((k - 0.08) / 0.92, 0.0, 1.0)
			_ellipse_ring(Vector2(sx, sy), 2.0 + u0 * 8.0, 0.9 + u0 * 2.4, Color(0.88, 0.95, 1.0, 0.52 * (1.0 - u0) * (1.0 - u0) * (0.45 + alpha)))
		# 溅起的小水花（一簇向上再落下的短线）
		if k < 0.36:
			var u := k / 0.36
			var h := sin(u * PI) * 4.2
			var ca := 0.80 * (1.0 - u) * (0.5 + alpha)
			draw_line(Vector2(sx, sy), Vector2(sx - 0.6 + slant * 3.0, sy - h * 1.25), Color(0.95, 0.98, 1.0, ca), 1.15)
			draw_line(Vector2(sx - 1.2, sy), Vector2(sx - 3.4, sy - h), Color(0.92, 0.97, 1.0, ca * 0.9), 1.0)
			draw_line(Vector2(sx + 1.2, sy), Vector2(sx + 2.6 + slant * 2.0, sy - h * 0.9), Color(0.92, 0.97, 1.0, ca * 0.9), 1.0)
			if u < 0.30:
				draw_circle(Vector2(sx, sy - h * 0.2), 1.5, Color(0.96, 0.99, 1.0, 0.55 * (1.0 - u / 0.30)))


func _draw_snow(t: float, count: int, speed_min: float, speed_max: float, wind: float, size: float) -> void:
	# r17：雪分三层 —— 远景细雪（小方粒、慢、淡）/ 主雪层（圆润雪片 + 高光）/ 近景大雪片（带虚化光晕），
	#      全部带左右飘摆与阵风偏移；去掉原来每隔几片就画的「十字星」
	var gust := 0.85 + 0.15 * sin(t * 0.9 + 0.4)
	var eff_wind := wind * gust
	var sway_w := 3.0 + minf(wind, 70.0) * 0.10
	# ① 远景细雪
	for i in count:
		var fi := float(i) + 500.0
		var sp := (speed_min + _hash(fi * 1.7 + 2.0) * (speed_max - speed_min)) * 0.55
		var y := fposmod(t * sp + _hash(fi * 2.3 + 5.0) * 300.0, 300.0) - 10.0
		var sway := sin(t * 1.4 + fi * 0.9) * sway_w
		var x := fposmod(_hash(fi * 3.1 + 17.0) * 360.0 + t * eff_wind * 0.6 + sway - y * wind * 0.0025, 380.0) - 30.0
		var s := (1.0 + _hash(fi * 2.7 + 23.0) * 1.3) * (size / 2.6)
		var a := 0.30 + 0.24 * _hash(fi * 1.9 + 31.0)
		draw_rect(Rect2(round(x), round(y), maxf(1.0, round(s)), maxf(1.0, round(s))), Color(0.96, 0.98, 1.0, a))
	# ② 主雪层
	for i in count:
		var sp := speed_min + _hash(float(i) + 2.0) * (speed_max - speed_min)
		var y := fposmod(t * sp + _hash(float(i) + 5.0) * 300.0, 300.0) - 10.0
		var sway := sin(t * 1.8 + float(i) * 0.9) * sway_w * 1.25
		var x := fposmod(_hash(float(i) + 17.0) * 360.0 + t * eff_wind + sway - y * wind * 0.0028, 380.0) - 30.0
		var s := (1.6 + _hash(float(i) + 23.0) * 2.0) * (size / 2.6)
		var a := 0.66 + 0.28 * _hash(float(i) + 31.0)
		draw_circle(Vector2(x, y), s * 0.62, Color(1, 1, 1, a))
		if s > 2.6:
			draw_circle(Vector2(x - s * 0.2, y - s * 0.2), s * 0.26, Color(1, 1, 1, a * 0.95))
	# ③ 近景大雪片（柔和光晕 + 实心雪片）
	var near_n := maxi(4, count / 8)
	for j in near_n:
		var fj := float(j) + 900.0
		var sp2 := speed_max * 1.2 * (0.8 + 0.4 * _hash(fj * 1.3))
		var y2 := fposmod(t * sp2 + _hash(fj * 2.9 + 5.0) * 320.0, 320.0) - 12.0
		var x2 := fposmod(_hash(fj * 3.7 + 17.0) * 360.0 + t * eff_wind * 1.15 + sin(t * 1.2 + fj) * sway_w * 1.5 - y2 * wind * 0.004, 390.0) - 35.0
		var s2 := (3.2 + _hash(fj * 2.1 + 7.0) * 2.4) * (size / 2.6)
		draw_circle(Vector2(x2, y2), s2 * 1.5, Color(1, 1, 1, 0.14))
		draw_circle(Vector2(x2, y2), s2 * 0.82, Color(1, 1, 1, 0.80))
		draw_circle(Vector2(x2 - s2 * 0.25, y2 - s2 * 0.25), s2 * 0.34, Color(1, 1, 1, 0.95))


func _draw_hail(t: float) -> void:
	for i in 58:
		var cyc := fposmod(t * (0.75 + _hash(float(i) + 1.0) * 0.35) + _hash(float(i) + 3.0), 1.0)
		var x := fposmod(_hash(float(i) + 9.0) * 380.0 + t * 26.0 - cyc * 40.0, 360.0) - 20.0
		var ground := GROUND_Y + 4.0 + _hash(float(i) + 13.0) * 44.0
		var start_y := -8.0
		var s := 3.5 + _hash(float(i) + 21.0) * 2.0
		if cyc < 0.72:
			var u := cyc / 0.72
			var y := lerpf(start_y, ground, u)
			draw_rect(Rect2(round(x + (1.0 - u) * 30.0), round(y), round(s), round(s + 1.0)), Color("#EAF6FF"))
			draw_rect(Rect2(round(x + (1.0 - u) * 30.0), round(y), round(s * 0.5), round(s * 0.5)), Color("#FFFFFF"))
			# 尾迹
			draw_line(Vector2(x + (1.0 - u) * 30.0 + 6.0, y - 6.0), Vector2(x + (1.0 - u) * 30.0 + 2.0, y), Color(0.85, 0.94, 1.0, 0.42), 1.5)
		else:
			var u2 := (cyc - 0.72) / 0.28
			var up := sin(u2 * PI) * (10.0 + _hash(float(i) + 5.0) * 10.0)
			var a := 1.0 - u2
			draw_rect(Rect2(round(x), round(ground - up), round(s), round(s)), Color(0.92, 0.97, 1.0, a))
			_ellipse_ring(Vector2(x + s * 0.5, ground + 1.0), 4.0 + u2 * 8.0, 1.5 + u2 * 2.5, Color(1, 1, 1, a * 0.55))


func _draw_leaves(t: float, count: int, wind: float) -> void:
	var palette := [Color("#E88A45"), Color("#F5B95B"), Color("#D96B38"), Color("#F2D07A")]
	for i in count:
		var sp := 26.0 + _hash(float(i) + 1.0) * 26.0
		var y := fposmod(t * sp + _hash(float(i) + 7.0) * 300.0, 300.0) - 12.0
		var x := fposmod(_hash(float(i) + 3.0) * 380.0 + t * wind + sin(t * 1.4 + float(i)) * 18.0 - y * wind * 0.004, 380.0) - 30.0
		var c: Color = palette[i % 4]
		var sz := 3.5 + _hash(float(i) + 11.0) * 2.0
		draw_set_transform(Vector2(x, y) * _sc, t * (2.0 + _hash(float(i)) * 2.2) + float(i), Vector2(_sc, _sc))
		draw_rect(Rect2(-sz, -sz * 0.55, sz * 2.0, sz * 1.1), Color(c, 0.94))
		draw_line(Vector2(-sz, 0), Vector2(sz, 0), Color(0.55, 0.3, 0.15, 0.55), 1.0)
		_reset_xf()


func _draw_flying_leaves(t: float, count: int) -> void:
	for i in count:
		var a := fposmod(t * (0.9 + _hash(float(i) + 2.0) * 0.7) + _hash(float(i) + 6.0), 1.0)
		var y := 60.0 + _hash(float(i) + 9.0) * 190.0 + sin(a * 12.0 + float(i)) * 16.0
		var x := -20.0 + a * 380.0
		var c := Color("#E88A45") if i % 2 == 0 else Color("#F5B95B")
		draw_set_transform(Vector2(x, y) * _sc, a * 14.0 + float(i), Vector2(_sc, _sc))
		draw_rect(Rect2(-5, -2.5, 10, 5), Color(c, 0.92))
		_reset_xf()


func _draw_lightning(_t: float) -> void:
	## r17：闪电画面 —— 整窗余辉 + 闪电方向云层亮斑 + 折线主干（三层描边：光晕 / 暖白 / 白芯）+ 分叉
	var f := flash
	draw_rect(Rect2(0, 0, W, H), Color(0.86, 0.90, 1.0, 0.30 * f))
	# 云层被从里面照亮（大光斑 + 小亮核，位置在主闪落点上方）
	draw_circle(Vector2(last_bolt_x, 26.0), 104.0, Color(0.90, 0.93, 1.0, 0.22 * f))
	draw_circle(Vector2(last_bolt_x, 26.0), 56.0, Color(0.96, 0.97, 1.0, 0.28 * f))
	draw_circle(Vector2(last_bolt_x, 24.0), 26.0, Color(1.0, 0.99, 0.95, 0.34 * f))
	if f <= 0.20:
		return
	var s := float(_bolt_slot)
	var pts := PackedVector2Array()
	var bx := last_bolt_x
	var by := 16.0
	pts.append(Vector2(bx, by))
	for i in 6:
		bx += (_hash(s * 5.3 + float(i) * 2.7 + 1.0) - 0.5) * 44.0
		by += 22.0 + _hash(s + float(i) * 1.9) * 14.0
		pts.append(Vector2(bx, by))
	draw_polyline(pts, Color(0.78, 0.86, 1.0, 0.32 * f), 10.0, true)
	draw_polyline(pts, Color(1.0, 0.97, 0.86, 0.92 * f), 3.4, true)
	draw_polyline(pts, Color(1, 1, 1, 0.96 * f), 1.5, true)
	# 分叉：从主干中段再劈出去的小折线
	for b in 2:
		var idx := 2 + b * 2
		if idx >= pts.size():
			continue
		var p0: Vector2 = pts[idx]
		var p1 := p0 + Vector2((_hash(s * 9.1 + float(b)) - 0.5) * 36.0, 24.0)
		var p2 := p1 + Vector2((_hash(s * 4.7 + float(b) * 3.0) - 0.5) * 22.0, 22.0)
		draw_polyline(PackedVector2Array([p0, p1, p2]), Color(0.92, 0.95, 1.0, 0.55 * f), 3.2, true)
		draw_polyline(PackedVector2Array([p0, p1, p2]), Color(1, 1, 1, 0.85 * f), 1.2, true)


func _draw_wind_streaks(t: float, count: int, alpha: float) -> void:
	for i in count:
		var a := fposmod(t * (1.6 + _hash(float(i) + 4.0) * 1.2) + _hash(float(i) + 8.0), 1.0)
		var y := 40.0 + _hash(float(i) + 15.0) * 200.0
		var x := -60.0 + a * 420.0
		var l := 34.0 + _hash(float(i) + 29.0) * 46.0
		draw_line(Vector2(x - l, y + sin(a * 8.0 + float(i)) * 4.0), Vector2(x, y), Color(1, 1, 1, alpha * sin(a * PI)), 1.5)


func _draw_glass(m: Dictionary, t: float, wtype: String, wind: float, gloom: float, fl: float) -> void:
	# r16 重绘：玻璃本体（斜向反光 + 四角斜切 + 四边高光）→ 晴天扫光 → 雨珠 / 撞击涟漪 / 溅珠 / 滑落水痕 → 雪天霜花冰晶
	var lum := 0.60 + 0.40 * _rt_dl + fl * 0.45
	var cool := Color(0.86, 0.93, 1.0)
	var wet := wtype == "drizzle" or wtype == "rain" or wtype == "heavy_rain" or wtype == "typhoon_rain" or wtype == "sleet" or wtype == "hail"
	var frost := wtype == "snow" or wtype == "blizzard"

	# ---------- 1. 玻璃本体：斜向反光带 + 四边玻璃厚度高光 ----------
	draw_line(Vector2(58, 0), Vector2(0, 102), Color(1, 1, 1, 0.06 * lum + 0.015), 20.0, true)
	draw_line(Vector2(84, 0), Vector2(0, 150), Color(1, 1, 1, 0.045 * lum), 7.0, true)
	draw_line(Vector2(40, 0), Vector2(0, 72), Color(1, 1, 1, 0.035 * lum), 3.0, true)
	draw_colored_polygon(PackedVector2Array([Vector2(0, 0), Vector2(34, 0), Vector2(0, 26)]), Color(1, 1, 1, 0.06 * lum))
	draw_colored_polygon(PackedVector2Array([Vector2(W, 0), Vector2(W - 34, 0), Vector2(W, 26)]), Color(1, 1, 1, 0.055 * lum))
	draw_rect(Rect2(0, 0, W, 2.2), Color(1, 1, 1, 0.15 * lum))
	draw_rect(Rect2(0, 0, 2.2, H), Color(1, 1, 1, 0.08 * lum))
	draw_rect(Rect2(W - 2.2, 0, 2.2, H), Color(1, 1, 1, 0.05 * lum))
	draw_rect(Rect2(0, H - 2.6, W, 2.6), Color(0.05, 0.07, 0.16, 0.22))
	draw_rect(Rect2(4.5, 4.5, W - 9.0, 1.0), Color(1, 1, 1, 0.07 * lum))

	# ---------- 2. 晴天 / 无雨的玻璃：缓慢扫过的一道柔光 ----------
	if not wet and not frost:
		var sweep := fposmod(t * 0.045, 1.0)
		var bx := lerpf(-40.0, W + 30.0, sweep)
		draw_line(Vector2(bx, 0), Vector2(bx - 34, 92), Color(1, 1, 1, 0.045 * lum), 16.0, true)
		draw_line(Vector2(bx + 10, 0), Vector2(bx - 24, 92), Color(1, 1, 1, 0.03 * lum), 5.0, true)

	if wet:
		# ---------- 3. 附着的细密水汽珠（随时间轻轻闪烁） ----------
		var beads := 22
		if wtype == "rain":
			beads = 34
		elif wtype == "heavy_rain":
			beads = 48
		elif wtype == "typhoon_rain":
			beads = 54
		elif wtype == "hail":
			beads = 28
		elif wtype == "sleet":
			beads = 24
		for i in beads:
			var fi := float(i)
			var bx := _hash(fi * 4.13 + 9.1) * W
			var by := 5.0 + _hash(fi * 7.77 + 3.3) * (H - 10.0)
			var big := wtype == "heavy_rain" or wtype == "typhoon_rain"
			var br := 0.7 + _hash(fi * 2.9 + 1.1) * (2.1 if big else 1.6)
			var tw := 0.52 + 0.48 * sin(t * (1.1 + _hash(fi * 1.37 + 0.2) * 1.9) + fi * 2.3)
			draw_circle(Vector2(bx, by), br, Color(cool.r, cool.g, cool.b, 0.26 * tw * lum + 0.05), true, -1.0, true)
			if br > 1.2:
				draw_circle(Vector2(bx - br * 0.34, by - br * 0.34), br * 0.36, Color(1, 1, 1, 0.38 * tw * lum), true, -1.0, true)

		# ---------- 4. 雨点打在玻璃上：撞击亮斑 + 扩散涟漪 + 溅起的小水珠 ----------
		var impacts := 7
		var rate := 1.9
		var max_r := 8.5
		var is_hail := wtype == "hail"
		if wtype == "drizzle":
			impacts = 7
			rate = 1.6
			max_r = 6.5
		elif wtype == "rain":
			impacts = 12
			rate = 2.3
			max_r = 9.5
		elif wtype == "heavy_rain":
			impacts = 18
			rate = 3.1
			max_r = 11.0
		elif wtype == "typhoon_rain":
			impacts = 24
			rate = 3.8
			max_r = 11.5
		elif wtype == "hail":
			impacts = 13
			rate = 3.4
			max_r = 15.0
		for i in impacts:
			var seed := float(i) * 17.31 + 5.7
			var rt_i := rate * (0.72 + 0.56 * _hash(seed + 0.3))
			var tt := t * rt_i + _hash(seed + 1.9)
			var cyc := floorf(tt)
			var k := tt - cyc
			var cx := 8.0 + (W - 16.0) * _hash(seed + cyc * 3.713 + 0.11)
			var cy2 := 7.0 + (H - 14.0) * _hash(seed * 2.3 + cyc * 7.137 + 0.47)
			var ctr := Vector2(cx, cy2)
			var fade := 1.0 - k
			var rr := 1.6 + max_r * (1.0 - fade * fade)
			draw_arc(ctr, rr, 0.0, TAU, 14, Color(0.88, 0.95, 1.0, 0.54 * fade * fade * lum), 1.05, true)
			if k > 0.14:
				draw_arc(ctr, rr * 0.60, 0.0, TAU, 10, Color(0.88, 0.95, 1.0, 0.24 * fade * fade * lum), 0.8, true)
			if k < 0.22:
				var b := 1.0 - k / 0.22
				draw_circle(ctr, 2.0 + (4.6 if is_hail else 3.6) * b, Color(cool.r, cool.g, cool.b, 0.18 * b * lum), true, -1.0, true)
				draw_circle(ctr, 1.1 + (1.9 if is_hail else 1.5) * b, Color(1, 1, 1, 0.85 * b * lum), true, -1.0, true)
			if k < 0.46:
				var u := k / 0.46
				var drops := 4 if is_hail else 3
				for j in drops:
					var fj := float(j)
					var ang := -PI * 0.5 + (fj - float(drops - 1) * 0.5) * 0.62 + (_hash(seed + fj * 2.1 + cyc) - 0.5) * 0.35
					var sp := (25.0 if is_hail else 15.0) * (0.55 + 0.45 * _hash(seed * 1.3 + fj))
					var pos := Vector2(cx + cos(ang) * sp * u, cy2 + sin(ang) * sp * u + (34.0 if is_hail else 26.0) * u * u)
					var sr := (1.25 if is_hail else 0.95) * (1.0 - u * 0.45)
					draw_circle(pos, sr, Color(cool.r, cool.g, cool.b, 0.72 * (1.0 - u) * lum + 0.08), true, -1.0, true)

		# ---------- 5. 滑落的水滴：沿玻璃蜿蜒滑下，拖出一条渐淡水痕 ----------
		if not is_hail:
			var slides := 4
			if wtype == "drizzle":
				slides = 3
			elif wtype == "rain":
				slides = 6
			elif wtype == "heavy_rain":
				slides = 9
			elif wtype == "typhoon_rain":
				slides = 8
			var cyc_len := 6.7
			if wtype == "drizzle":
				cyc_len = 8.5
			elif wtype == "rain":
				cyc_len = 6.2
			elif wtype == "heavy_rain":
				cyc_len = 4.6
			elif wtype == "typhoon_rain":
				cyc_len = 4.2
			for i in slides:
				var fi2 := float(i)
				var seed2 := fi2 * 11.73 + 2.9
				var x0 := 11.0 + (W - 22.0) * _hash(seed2 + 0.7)
				var spd := 0.80 + 0.55 * _hash(seed2 + 2.1)
				var prog := fposmod(t / cyc_len * spd + _hash(seed2 + 4.4), 1.0)
				var drift_k := 0.4
				if wtype == "typhoon_rain":
					drift_k = wind * 0.012
				elif wtype == "heavy_rain":
					drift_k = 0.9
				var drift := drift_k * (prog - 0.5) * 2.0
				var wob_amp := 1.6 + _hash(seed2 + 8.8) * 1.6
				var phase := fi2 * 1.7
				var p0 := maxf(0.0, prog - 0.15)
				var seg := 7
				var prev := Vector2.ZERO
				for s in seg + 1:
					var p := lerpf(p0, prog, float(s) / float(seg))
					var pt := Vector2(x0 + drift * (p - 0.5) * 2.0 + sin(p * 15.7 + phase) * wob_amp * minf(1.0, p * 3.0), -8.0 + p * (H + 16.0))
					if s > 0:
						var a := float(s) / float(seg)
						draw_line(prev, pt, Color(cool.r, cool.g, cool.b, (0.035 + 0.17 * a * a) * lum), 1.5, true)
					prev = pt
				var head_x := x0 + drift * (prog - 0.5) * 2.0 + sin(prog * 15.7 + phase) * wob_amp * minf(1.0, prog * 3.0)
				var head_y := -8.0 + prog * (H + 16.0)
				var hp := Vector2(head_x, head_y)
				var hr := 1.8 + _hash(seed2 + 6.6) * 1.3
				draw_circle(hp, hr * 1.9, Color(cool.r, cool.g, cool.b, 0.17 * lum), true, -1.0, true)
				draw_circle(hp, hr, Color(0.90, 0.96, 1.0, 0.78 * lum), true, -1.0, true)
				draw_circle(Vector2(head_x - hr * 0.35, head_y - hr * 0.35), hr * 0.38, Color(1, 1, 1, 0.88 * lum), true, -1.0, true)
				draw_circle(Vector2(head_x + hr * 0.5, head_y + hr * 0.55), hr * 0.45, Color(0.10, 0.16, 0.32, 0.20 * lum), true, -1.0, true)

	# ---------- 6. 雪天：玻璃四角霜花 + 边缘结霜 ----------
	if frost:
		var fa := 0.55 + gloom * 0.12
		var fc := Color(0.94, 0.97, 1.0, minf(0.85, fa))
		draw_colored_polygon(PackedVector2Array([Vector2(0, 0), Vector2(62, 0), Vector2(40, 14), Vector2(0, 52)]), fc)
		draw_colored_polygon(PackedVector2Array([Vector2(W, 0), Vector2(W - 52, 0), Vector2(W - 32, 14), Vector2(W, 42)]), Color(0.94, 0.97, 1.0, fa * 0.9))
		draw_colored_polygon(PackedVector2Array([Vector2(0, H), Vector2(46, H), Vector2(24, H - 16), Vector2(0, H - 42)]), Color(0.94, 0.97, 1.0, fa * 0.85))
		draw_colored_polygon(PackedVector2Array([Vector2(W, H), Vector2(W - 40, H), Vector2(W - 22, H - 14), Vector2(W, H - 38)]), Color(0.94, 0.97, 1.0, fa * 0.8))
		draw_rect(Rect2(0, 0, W, 3.0), Color(0.92, 0.96, 1.0, 0.45 * lum + 0.1))
		draw_rect(Rect2(0, 0, 3.0, H), Color(0.92, 0.96, 1.0, 0.26 * lum + 0.06))
		draw_rect(Rect2(0, H - 3.0, W, 3.0), Color(0.92, 0.96, 1.0, 0.32))
		for i in 12:
			var fk := float(i)
			var kx := (8.0 + _hash(fk * 3.7 + 1.0) * 46.0) if i < 6 else (W - 8.0 - _hash(fk * 3.7 + 1.0) * 46.0)
			var ky := (6.0 + _hash(fk * 5.3 + 2.0) * 26.0) if (i % 3 == 0) else (H - 6.0 - _hash(fk * 5.3 + 2.0) * 26.0)
			var ks := 2.2 + _hash(fk * 7.9) * 2.2
			var ka := 0.38 + 0.22 * sin(t * 0.9 + fk)
			var kc := Color(1, 1, 1, ka * lum)
			draw_line(Vector2(kx - ks, ky), Vector2(kx + ks, ky), kc, 1.0, true)
			draw_line(Vector2(kx, ky - ks), Vector2(kx, ky + ks), kc, 1.0, true)
			draw_line(Vector2(kx - ks * 0.6, ky - ks * 0.6), Vector2(kx + ks * 0.6, ky + ks * 0.6), kc, 0.8, true)
			draw_line(Vector2(kx - ks * 0.6, ky + ks * 0.6), Vector2(kx + ks * 0.6, ky - ks * 0.6), kc, 0.8, true)


func _draw_frost_corner(origin: Vector2, dir: Vector2, k: float, size: float) -> void:
	var c := Color(0.94, 0.98, 1.0, 0.55 * k)
	draw_colored_polygon(PackedVector2Array([origin, origin + Vector2(dir.x * size, dir.y * 0.0), origin + Vector2(dir.x * size * 0.7, dir.y * size * 0.22), origin + Vector2(dir.x * size * 0.34, dir.y * size * 0.34), origin + Vector2(dir.x * size * 0.18, dir.y * size * 0.62), origin + Vector2(0.0, dir.y * size)]), c)
	# 霜花小十字
	for i in 3:
		var p := origin + Vector2(dir.x * (12.0 + float(i) * 11.0), dir.y * (10.0 + float(i) * 9.0))
		draw_rect(Rect2(p.x - 4, p.y - 1, 8, 2), Color(1, 1, 1, 0.7 * k))
		draw_rect(Rect2(p.x - 1, p.y - 4, 2, 8), Color(1, 1, 1, 0.7 * k))