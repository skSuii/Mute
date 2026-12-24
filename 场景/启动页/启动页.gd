extends Control
## Mute（未刊载）· 启动页 v2 ·「桌上的电视」
## ------------------------------------------------------------------
## 一张书桌，一台老电视。电视自己换台：标题台标 → 未刊新闻 → 天气预报 →
## 草莓牛奶广告 → 动画剧场 → 信号测试 → 循环；每轮开头电视上出现标题。
##
## 交互（没有菜单）：
##   · 点击空白处（或 Enter / 空格）→ 进入动画（固定时长，共约 2.1s；推镜用非线性曲线）：
##       电视花屏（glitch，0.38s）→ 电视黑屏（black，0.22s）
##       → 相机推向黑屏（固定 1.15s，三次缓入缓出曲线：慢起 → 加速 → 慢收，黑屏铺满视口；花屏时相机轻抖）
##       → 演出遮罩淡开（0.35s，缓出）露出 3D 试玩场（res://场景/内容/试玩场.tscn，
##         优先从 C:\Program Files\Mute\cache\field.scn 读缓存，缓存缺失/过期时从源场景读并写回缓存），
##         同时隐藏整张标题 2D 叠层（三维容器/暗角/粒子层/互动浮层/界面）
##   · 桌面物件互动（悬停出像素角标 + 提示胶囊，点击有 3D 动画、像素粒子、浮动短句；不影响点空白处开始）：
##       电视：屏幕 / 右旋钮 / 机身 = 换台（CH 05→01→02→03→04→00 循环，0.24s 雪花过场 + 1.6s 频道 OSD）；
##             右键 / 滚轮 / ←→ = 上一台下一台；左旋钮 = 画面模式（标准/暖光/冷调）；电源灯附近 = 待机/开机；
##             兔耳天线 = 晃一下（开机时 0.42s 雪花 + 「信号调整中」OSD）
##       草莓牛奶 = 跳起转圈冒爱心字；马克杯 = 顿杯 + 蒸汽 burst；稿纸堆 = 翻页；笔筒 = 三支铅笔弹出；
##       书堆 = 三本依次弹跳；铅笔 = 原地翻转一圈；小盆栽 = 压扁回弹 + 小花开合；三个抽屉 = 拉出再弹回
##       悬停时底部提示条让位；点物件只触发物件，点空白处 / Enter / 空格才进入
##   · r18：电视频道音效：11 个频道各有专属片头音 + 节目音循环（电视节目.gd / 声音.gd）
##   · 待机镜头微视差：鼠标移动时相机 ±0.055 / ±0.03 世界单位缓动，增加桌面层次（进入 / 设置面板时回正）
##   · 进入试玩场后：奶油稿纸格地面 + 暖墨夜色指数雾 + 书堆塔 + 路人通模手拎体素提灯（WASD 移动 · 鼠标转视角 · Shift 跑 · Space 跳，无 HUD 提示）；
##     按 Esc → 打开「暂停」界面（继续游戏 / 返回登录界面 / 退出游戏），再按 Esc 或点「继续游戏」关掉；
##     点「返回登录界面」才释放试玩场、回到书桌登录界面、电视重播开机动画；试玩场每 3 秒自动存档（位置 / 朝向 / 视角）
##     → C:\Program Files\Mute\save\field.json，下次进入接着上次的位置
##   · 右上角「设置」按钮（或 Esc）→ 设置面板：
##       显示：全屏开关 / 窗口分辨率（1280×720 · 1600×900 · 1920×1080 · 2560×1440）
##       界面：操作提示条 开/关
##       声音：音乐 / 环境 / 音效 三条独立滑条（0~100% 连续可调，拖动即时生效，松手写入 settings.cfg [audio]）
##       游戏：退出游戏 / 初始化游戏（二次确认，清空 C:\Program Files\Mute 的进度 + 内容缓存，从头重玩）
##     更改即时生效并自动保存到 user://settings.cfg（[audio] 段由 声音总控 写入）；首次启动默认全屏
##   · 声音（音频/声音.gd 自动加载「声音」）：
##       主界面配乐「桌边」（bgm_title 无缝循环，72 BPM 电钢 + 八音盒）；
##       电视开机 / 待机 / 换台 / 拨天线 / 花屏各有音效，雪花底噪随画面状态起伏，进入各频道播一句片头音；
##       桌面八件小物点击各有专属音效（咕嘟咕嘟 / 陶瓷叮 + 蒸汽 / 翻纸 / 铅笔弹出 / 书堆三连咚 / 翻转咻 / boing + 花开 / 抽屉滑轨）；
##       设置面板按钮点击 / 开关 / 开合 / 初始化确认音；进入过场：花屏碎响 → 黑屏闷响 → 推镜上升气流 + 落地暖咚，接入试玩场配乐
##   · 持久化进度（进度缓存.gd）：每次进入试玩场在 C:\Program Files\Mute\progress.json 记一次进入；
##     Program Files 不可写时回退 user://MuteCache
##   · 底部提示条：隔一段时间显示一次（首次约 1.0s，之后每 7.0s 一轮：显示 2.8s + 隐藏 4.2s，每轮轮换一句：
##     「点击空白处开始 · 试试电视换台」/「点击空白处开始 · 桌上的小物都能点」）
##   · 电视光（OmniLight3D）的 color / energy 随频道、花屏、黑屏、换台闪烁与画面模式变化；
##     屏幕材质贴的是嵌套 节目视口（512×384，电视节目.gd）的 ViewportTexture
##   · 正交相机按高度取景（16:9 时 size=4.5）；更窄的画面（如 3:2 全屏）自动拉远，横向至少看到 8 个世界单位
##
## 截图 / 调试命令行（写在 -- 之后）：
##   --capture=<绝对路径.png>   延时截图后退出
##   --delay=<毫秒>             截图前等待（默认 2400）
##   --tv=<seg>[@<t>]           把电视定格在某个节目（title/static/news/weather/ad/anime/bars/glitch/black）
##   --hint=show|hide           强制显示 / 隐藏提示条
##   --modal=settings           打开设置面板
##   --popup-res                配合 --modal=settings：展开分辨率下拉菜单（截图用）
##   --start-now                直接走「点击开始」流程（花屏→黑屏→推镜→淡开→内容；配足够大的 --delay）
##   --enter-freeze=glitch|black|push  调试：把进入过场定格在花屏 / 黑屏 / 推镜中段（截 花屏/黑屏/推镜黑屏 用）
##   --hover=<目标id>           悬停高亮某个互动物件（target id 见 _setup_interactions，如 tv_knob_r / milk / pot）
##   --poke=<目标id>@<毫秒>     延时触发一次物件互动（如 --poke=milk@1300；配 --delay 截动效瞬间）
##   --no-intro / --with-intro  跳过 / 保留入场淡入
##   --windowed / --fullscreen  强制以窗口(1280×720) / 全屏启动，忽略已保存的设置
##   --isolated                 进度与内容缓存改用 C:\Program Files\Mute\_capture（截图不污染真实进度）
##   --selftest                 串一遍交互逻辑并退出（缓存改用 C:\Program Files\Mute\_selftest，结束删除）
## ------------------------------------------------------------------

const ProgressCache := preload("res://场景/启动页/进度缓存.gd")

const C_CREAM := Color("#FFF6E8")
const C_INK := Color("#26232D")
const C_ROSE := Color("#C2427E")

const HINT_FIRST := 1.0      # 进场后第一次提示（秒）
const HINT_SHOW := 2.8       # 每次显示时长
const HINT_GAP := 4.2        # 两次提示之间的间隔
const HINT_FADE := 0.26      # 淡入淡出时长
const HINT_TEXTS: Array[String] = [
	"点击空白处开始 · 试试电视换台",
	"点击空白处开始 · 桌上的小物都能点",
]
const PIC_TINTS: Array[Color] = [
	Color(1.0, 1.0, 1.0),        # 标准
	Color(1.06, 0.965, 0.88),    # 暖光
	Color(0.90, 0.99, 1.09),     # 冷调
]
const PIC_NAMES: Array[String] = ["标准", "暖光", "冷调"]
const TV_SCENE := "三维容器/三维视口/场景/电视"
const SCENE := "三维容器/三维视口/场景"
const DESK := "三维容器/三维视口/场景/书桌"

const SETTINGS_PATH := "user://settings.cfg"
const RESOLUTIONS: Array[Vector2i] = [
	Vector2i(1280, 720),
	Vector2i(1600, 900),
	Vector2i(1920, 1080),
	Vector2i(2560, 1440),
]
const CAM_VIEW_W := 9.6      # 相机横向至少看到的世界宽度（r15 全景：16:9 时 size = 9.6/1.7778 = 5.4，可视宽 9.6 单位）
const CAM_SIZE_MIN := 5.4
const CAM_SIZE_MAX := 7.4

# 动态加载的内容（3D 试玩场：稿纸格地面 + 暖墨夜色 + 书堆塔 + 手拎体素提灯）与内容缓存
const CONTENT_ID := "field"
const CONTENT_SCENE_PATH := "res://场景/内容/试玩场.tscn"
const CONTENT_VERSION := "9"   # 改了 试玩场.tscn 就 +1，旧缓存自动失效
# 点击开始后的过场：固定时长（不随帧率变快变慢），总时长约 2.1s（比原来的 4s 短一半）
# 花屏 → 黑屏 → 相机推向黑屏（非线性三次缓入缓出曲线：慢起 → 加速 → 慢收）→ 遮罩缓出淡开露出试玩场
const ENTER_GLITCH_TIME := 0.38
const ENTER_BLACK_TIME := 0.22
const ENTER_PUSH_TIME := 1.15
const ENTER_REVEAL_TIME := 0.35
const PUSH_DIST := 0.82       # 推镜终点：屏幕中心沿相机 forward 前移的距离
const PUSH_FREEZE_T := 0.55   # --enter-freeze=push 定格在推镜进度的哪个位置（0..1）

# ---- v4 桌面扩展：抽屉可拉开 / 小物长按拖动 / 垃圾桶 / 纸张展开 / 窗户天气 ----
const HOLD_DRAG_TIME := 0.42      # 按住多久算「长按拿起」
const HOLD_MOVE_TOL := 14.0       # 长按期间鼠标允许的抖动像素；超过则取消长按
const DRAG_LIFT := 0.15           # 拿起时抬高
const DRAWER_SLIDE := 0.82        # 抽屉拉出距离（+Z）
const DRAWER_TILT := 16.0         # 抽屉拉出后前倾角度（度，顶面朝向镜头）
const DESK_X_MIN := -4.28
const DESK_X_MAX := 4.28
const DESK_Z_MIN := -1.28
const DESK_Z_MAX := 1.36
const TV_KEEP_OUT_X := 1.82       # 电视占位：|x| 小于它时 z 必须 ≥ TV_KEEP_OUT_Z
const TV_KEEP_OUT_Z := 0.62
const TRASH_IDS: Array[String] = ["trash_paper_1", "trash_paper_2", "trash_paper_3", "trash_cap", "trash_eraser"]
const TRASH_PAPER_IDS: Array[String] = ["trash_paper_1", "trash_paper_2", "trash_paper_3"]
const TRASH_NODES := {
	"trash_paper_1": "纸团_1", "trash_paper_2": "纸团_2", "trash_paper_3": "纸团_3",
	"trash_cap": "瓶盖", "trash_eraser": "半块橡皮",
}
const TRASH_PICK_TEXT := {
	"trash_cap": ["捡起一枚汽水瓶盖！", "限量款金色瓶盖！"],
	"trash_eraser": ["捡起半块橡皮", "还能用，别浪费"],
}
const WEATHER_DEFAULT := "spring_sun"

var _tv_show: Control
var _tv_view: SubViewport
var _cam: Camera3D
var _screen: MeshInstance3D
var _screen_mat: StandardMaterial3D
var _glow: OmniLight3D
var _hint: PanelContainer
var _hint_text: Label
var _hint_icon: TextureRect
var _btn_settings: Button
var _modal: Control
var _panel: Panel
var _fs_btn: Button
var _res_opt: OptionButton
var _hint_btn: Button
var _music_slider: HSlider
var _amb_slider: HSlider
var _sfx_slider: HSlider
var _tv_slider: HSlider
var _ui_slider: HSlider
var _music_value: Label
var _amb_value: Label
var _sfx_value: Label
var _tv_value: Label
var _ui_value: Label
var _syncing_audio := false
var _panel_scale := Vector2.ONE   # 全屏设置面板（1280×720 设计画布）等比缩放居中
const PANEL_W := 1280.0
const PANEL_H := 720.0
var _note: Label
var _exit_btn: Button
var _init_btn: Button
var _cache_note: Label
var _back_btn: Button
var _fade: ColorRect
var _particles: CanvasItem
var _title_layers: Array[CanvasItem] = []   # 进入 3D 试玩场时整体隐藏的标题界面层（三维容器 / 暗角 / 粒子层 / 互动浮层 / 界面）

# 桌面互动（v3）：浮层 / 命中区域 / 物件动效 / 电视状态
var _overlay: Control
var _steam: Node3D
var _power_led: MeshInstance3D
var _led_mat: StandardMaterial3D
var _knob_l: Node3D
var _knob_r: Node3D
var _knob_l_home := Vector3.ZERO
var _knob_r_home := Vector3.ZERO
var _tv_root: Node3D
var _interact_inited := false
var _target_order: Array[String] = []
var _target_defs: Dictionary = {}
var _hit_meshes: Dictionary = {}
var _hit_rects: Dictionary = {}
var _prop_nodes: Dictionary = {}
var _prop_home: Dictionary = {}
var _prop_tweens: Dictionary = {}
var _fx_tweens: Array[Tween] = []
var _screen_tween: Tween
var _hover_id := ""
var _hover_rect := Rect2()
var _hover_info_key := ""
var _mouse_pos := Vector2(-999.0, -999.0)
var _has_mouse_motion := false
var _mouse_move_acc := 0.0
var _tv_knob_l_steps := 0
var _tv_knob_r_steps := 0
var _tv_pic_mode := 0
var _tv_flash := 0.0
var _callout_idx: Dictionary = {}
var _look := Vector2.ZERO
var _look_now := Vector2.ZERO
var _hint_text_idx := -1
var _arg_hover := ""
var _arg_poke := ""
var _arg_hover_hold := false
# v4 截图调试参数
var _arg_weather_set := ""
var _arg_drag := ""
var _arg_drawer := 0
var _arg_trash_open := false
var _arg_paper := 0
var _arg_weather_panel := -1
var _arg_curtain_closed := false
var _arg_curtain_half := false
var _arg_clock_panel := false
var _arg_flash := -1.0
var _arg_lamp_on := false

# v4 桌面扩展状态
var _movable: Dictionary = {}          # 可长按拖动的 prop id
var _press_id := ""
var _press_pos := Vector2.ZERO
var _press_t := 0.0
var _dragging_id := ""
var _drag_plane_y := 0.0
var _drag_grab := Vector2.ZERO
var _drawer_home: Dictionary = {}      # id -> Vector3（抽屉关闭时的基准位置）
var _prop_spawn: Dictionary = {}       # 可拖动物件 id -> Vector3（原始摆放位置，重置时恢复）
var _drawer_open: Dictionary = {}      # id -> bool
var _drawer_focus_id := ""
var _cam_focus_now := Vector3.ZERO     # 相机聚焦（x 偏移 / y 偏移 / 放大增量）
var _cam_focus_target := Vector3.ZERO
var _trash_open := false
var _trash_busy := false
var _trash_gone: Dictionary = {}       # tid -> true（已被捡走）
var _trash_land: Dictionary = {}       # tid -> {"pos","rot"}
var _trash_tweens: Dictionary = {}     # tid -> Tween
var _trash_op_seq := 0
var _paper_layer: Control
var _paper_origin_tid := ""
var _paper_open := false
var _paper_closing_silent := false
var _weather_show: Control
var _window_light: OmniLight3D
var _glass_mat: StandardMaterial3D
var _weather_id := WEATHER_DEFAULT
var _wl_col := Color("#FFE3B0")
var _wl_energy := 0.44
var _weather_panel: PanelContainer
var _weather_open := false
var _weather_btns: Dictionary = {}     # weather id -> Button
var _weather_note: Label
# r15：窗外风景跟随现实时间——窗外光 / 主光 / 辅光 / 轮廓光 / 环境光 一起联动
var _arg_realtime := -1.0              # --realtime=HH:MM（<0 表示用系统时钟）
var _wk_key: DirectionalLight3D
var _wk_fill: DirectionalLight3D
var _wk_rim: DirectionalLight3D
var _wk_env: Environment
var _wk_ready := false
var _wk_base_key_col := Color("#FFF4E4")
var _wk_base_key_e := 0.60
var _wk_base_fill_col := Color("#FFDCE8")
var _wk_base_fill_e := 0.11
var _wk_base_rim_col := Color("#FFFFFF")
var _wk_base_rim_e := 0.08
var _wk_base_amb_col := Color("#FFF3E6")
var _wk_base_amb_e := 0.28
var _wk_base_bg := Color("#EFDFC8")
var _wk_wcol := Color("#FFE3B0")      # 窗外光当前（平滑后）颜色 / 亮度
var _wk_we := 0.44
var _wk_day_k := 1.0                   # 当前现实时刻：白天权重（1 白天 / 0 夜）
var _wk_tw := 0.0                      # 晨昏权重
var _wk_night_w := 0.0                 # 夜色权重
var _wk_dl := 1.0                      # r16：连续日光权重（窗外光 / 室内光压暗用）
# r17：窗外天气音效（雨 / 风 / 雪循环由 SoundManager 放在窗外位置播放；雷声按闪电延迟触发）
var _thunder_pending := 0.0
var _thunder_variant := 1
var _last_strike_count := 0

# r16：悬停标签自动收起（Unity HoverOverlay 同款）
const HOVER_IDLE_HIDE := 2.2           # 鼠标停在物件上不动多久自动淡出
const HOVER_LOST_GRACE := 0.6          # 鼠标离开命中区多久后收起
const HOVER_CLICK_LINGER := 0.9        # 点完物品后标签最多再停留多久
const HOVER_MOVE_EPS := 3.0            # 鼠标移动超过多少像素才重新出现 / 重置计时
var _hover_anchor_pos := Vector2(-999.0, -999.0)
var _hover_dismiss_pos := Vector2(-999.0, -999.0)
var _hover_dismissed := false
var _hover_idle_t := 0.0
var _hover_lost_t := 0.0
var _pointer_inside := true

# r16：3D 窗帘（积木块，两片可开合）/ 3D 台灯 / 3D 电源按钮 / 3D 铭牌
# r19：窗帘三态 0 全开 / 1 半拉（留一道帘缝）/ 2 全关；点击窗户依次循环
var _curtain3d_left: Node3D
var _curtain3d_right: Node3D
var _curtain_target := 0.0             # 0 收拢 / 0.55 半拉 / 1 全关
var _curtain_now := 0.0
var _curtain_state := 0
var _lamp_root: Node3D
var _lamp_light: OmniLight3D
var _lamp_bulb_mat: StandardMaterial3D
var _lamp_cord: Node3D
var _lamp_cord_base := Vector3(0.17, 0.878, 0.255)
var _lamp_on := false
var _lamp_pull_t := 1.0
var _lamp_glow := 0.0
var _pbtn_root: Node3D
var _pbtn_face_mat: StandardMaterial3D
var _pbtn_sym_mat: StandardMaterial3D
var _pbtn_on := true
var _pbtn_press := 0.0
# r19：3D 挂钟 + 时间设置面板（可改时间 / 跟随现实时间）
var _clock3d: Node3D
var _clock_hour_pivot: Node3D
var _clock_min_pivot: Node3D
var _clock_sec_pivot: Node3D
var _clock_led_mat: StandardMaterial3D
var _clock_panel: PanelContainer
var _clock_open := false
var _clock_ui_time: Label
var _clock_ui_mode: Label
var _clock_ui_h: Label
var _clock_ui_m: Label
var _clock_ui_follow: Button
var _clock_ui_key := ""
const CLOCK_POS := Vector3(3.55, 2.30, -1.44)
const CURTAIN_HALF_T := 0.55
const CURTAIN_STATE_OPEN := 0
const CURTAIN_STATE_HALF := 1
const CURTAIN_STATE_CLOSED := 2
const CLOCK_COL_REAL := Color(0.56, 0.83, 0.51)    # 跟随现实：柔绿
const CLOCK_COL_MANUAL := Color(1.0, 0.80, 0.44)   # 手动调时：暖黄
var _plaque3d: Node3D

var _clock := 0.0
var _intro_done := false
var _starting := false
var _in_chapter := false
var _content: Node3D
var _content_tween: Tween
var _ui_tween: Tween

# 相机：原位（进入 / 返回都不再做推镜或拉回，只保留待机取景）
var _cam_home_pos := Vector3.ZERO
var _cam_home_size := CAM_SIZE_MIN
var _glitching := false
# 进入过场状态机："" / "glitch" / "black" / "push" / "reveal"
var _enter_stage := ""
var _enter_freeze_hold := false
var _push_t := 0.0
var _push_from_pos := Vector3.ZERO
var _push_from_size := CAM_SIZE_MIN
var _push_to_pos := Vector3.ZERO
var _push_to_size := CAM_SIZE_MIN

# 后台线程动态加载内容
var _preload_pending := false
var _preload_path := ""
var _content_loaded := false
var _content_from_cache := false
var _content_cache_written := false
var _content_source := ""
var _content_scene: PackedScene

var _hint_mode := "auto"     # auto / show / hide
var _hint_enabled := true    # 设置面板里的「提示条：开/关」
var _hint_wait := HINT_FIRST
var _hint_hold := 0.0
var _hint_alpha := 0.0
var _hint_target := 0.0
var _test_manual_hint := false

# 设置偏好（默认：全屏、1280×720、提示条开）
var _pref_fullscreen := true
var _pref_res_idx := 0
var _pref_hint := true
var _persist_enabled := true

# 设置面板「初始化游戏」二次确认
var _init_armed := false
var _init_done_flash := false
var _init_timer := 0.0

# 命令行
var _arg_capture := ""
var _arg_delay := 2400
var _arg_tv := ""
var _arg_hint := ""
var _arg_modal := false
var _arg_popup_res := false
var _arg_start := false
var _arg_enter_freeze := ""   # 调试：--enter-freeze=glitch|black 把进入过场定格在第 1 / 2 步（截 花屏.png / 黑屏.png 用）
var _arg_no_intro := false
var _arg_with_intro := false
var _arg_selftest := false
var _test_allow_mouse := false
var _test_synth := false   # 自检里只有「测试自己 push_input 的事件」才放行，忽略真实鼠标 / 输入法带来的杂讯事件
var _arg_windowed := false
var _arg_fullscreen := false
var _arg_isolated := false
## 桌面互动浮层在 _ready 里取；--hover / --poke 是截图调试参数（上面 _arg_hover / _arg_poke）


var _snd = null   # 声音总控（/root/Sound，autoload「Sound」；动态取用，烘焙脚本时也无需注册 autoload）

func _ready() -> void:
	_parse_args()
	_snd = get_node_or_null("/root/Sound")
	if _arg_selftest:
		ProgressCache.set_base_dir_override(ProgressCache.CACHE_DIR + "/_selftest")
		# 自检不读不写用户的声音偏好（总控在 _ready 里已按 --selftest 设为默认音量）
		_snd.persist_enabled = false
	elif _arg_isolated:
		ProgressCache.set_base_dir_override(ProgressCache.CACHE_DIR + "/_capture")

	_tv_show = get_node("三维容器/三维视口/节目视口/电视节目")
	_tv_view = get_node("三维容器/三维视口")
	_cam = get_node("三维容器/三维视口/相机")
	_screen = get_node("三维容器/三维视口/场景/电视/屏幕")
	_screen_mat = _screen.material_override
	_glow = get_node("三维容器/三维视口/电视光")
	_tv_root = get_node_or_null(TV_SCENE) as Node3D
	_knob_l = get_node_or_null(TV_SCENE + "/旋钮_左") as Node3D
	_knob_r = get_node_or_null(TV_SCENE + "/旋钮_右") as Node3D
	_power_led = get_node_or_null(TV_SCENE + "/电源灯") as MeshInstance3D
	_steam = get_node_or_null("三维容器/三维视口/场景/蒸汽") as Node3D
	# r16：蒸汽节点挂到马克杯上（杯子晃动 / 热饮特效时热气跟着走）
	var mug_n := get_node_or_null(SCENE + "/马克杯") as Node3D
	if _steam != null and mug_n != null:
		_steam.reparent(mug_n, false)
		_steam.position = Vector3(0.0, 0.45, 0.0)
		_steam.rotation = Vector3.ZERO
		_steam.scale = Vector3.ONE
	_overlay = get_node_or_null("互动浮层") as Control
	_hint = get_node("界面/提示条")
	_hint_text = get_node("界面/提示条/提示行/提示文字")
	_hint_icon = get_node("界面/提示条/提示行/鼠标图标")
	_btn_settings = get_node("界面/设置按钮")
	_modal = get_node("界面/弹窗层")
	_panel = get_node("界面/弹窗层/设置面板")
	_fs_btn = get_node("界面/弹窗层/设置面板/全屏按钮")
	_res_opt = get_node("界面/弹窗层/设置面板/分辨率选择")
	_hint_btn = get_node("界面/弹窗层/设置面板/提示按钮")
	_music_slider = get_node_or_null("界面/弹窗层/设置面板/音乐滑条") as HSlider
	_amb_slider = get_node_or_null("界面/弹窗层/设置面板/环境滑条") as HSlider
	_sfx_slider = get_node_or_null("界面/弹窗层/设置面板/音效滑条") as HSlider
	_tv_slider = get_node_or_null("界面/弹窗层/设置面板/电视底噪滑条") as HSlider
	_ui_slider = get_node_or_null("界面/弹窗层/设置面板/界面滑条") as HSlider
	_music_value = get_node_or_null("界面/弹窗层/设置面板/音乐数值") as Label
	_amb_value = get_node_or_null("界面/弹窗层/设置面板/环境数值") as Label
	_sfx_value = get_node_or_null("界面/弹窗层/设置面板/音效数值") as Label
	_tv_value = get_node_or_null("界面/弹窗层/设置面板/电视底噪数值") as Label
	_ui_value = get_node_or_null("界面/弹窗层/设置面板/界面数值") as Label
	_note = get_node("界面/弹窗层/设置面板/说明")
	_exit_btn = get_node("界面/弹窗层/设置面板/退出按钮")
	_init_btn = get_node("界面/弹窗层/设置面板/初始化按钮")
	_cache_note = get_node("界面/弹窗层/设置面板/缓存说明")
	_back_btn = get_node("界面/弹窗层/设置面板/返回按钮")
	_fade = get_node("演出遮罩")
	_particles = get_node_or_null("粒子层")
	for lp in ["三维容器", "暗角", "粒子层", "互动浮层", "界面"]:
		var ln := get_node_or_null(lp)
		if ln is CanvasItem:
			_title_layers.append(ln as CanvasItem)

	_cam_home_pos = _cam.position
	_setup_screen()
	_setup_buttons()
	_setup_scene_3d_r16()     # r16：3D 窗帘 / 3D 台灯 / 3D 电源按钮 / 3D 铭牌（必须先于互动目标表）
	_setup_interactions()
	_setup_weather()
	_setup_clock_panel()      # r19：挂钟时间设置面板（改时间 / 跟随现实时间）
	_setup_paper_layer()
	# r16：窗外风景不再手动选择：每次启动随机天气
	_randomize_weather(false)
	_load_desk_layout()
	_apply_curtain_visual()
	_setup_stage_audio()
	_setup_display_prefs()
	_reset_state()
	resized.connect(_relayout)
	_tv_view.size_changed.connect(_fit_camera)
	_fit_camera()
	_relayout.call_deferred()
	_refresh_hit_rects.call_deferred()

	# 启动瞬间就开始在后台线程动态加载内容（优先读 C:\Program Files\Mute\cache 的缓存）
	_begin_content_preload()
	print("[启动页] cache_dir=", ProgressCache.base_dir(), " fallback=", ProgressCache.is_fallback(),
		" content_preload=", _content_source)

	if _arg_hint == "show":
		_hint_mode = "show"
	elif _arg_hint == "hide":
		_hint_mode = "hide"
		_hint_alpha = 0.0
		_hint_target = 0.0

	if _arg_no_intro or _arg_selftest or (_arg_capture != "" and not _arg_with_intro):
		_skip_intro()
	else:
		_play_intro()

	# 主界面配乐「桌边」（返回书桌 / 进入试玩场时由各自流程淡出淡入）
	_snd.play_music("title", 0.9)

	if _arg_capture != "":
		_capture_flow.call_deferred()
	elif _arg_selftest:
		_selftest.call_deferred()


# =====================================================================
# 初始化
# =====================================================================
func _setup_screen() -> void:
	_screen_mat.albedo_texture = _tv_show.get_viewport().get_texture()


func _setup_buttons() -> void:
	_btn_settings.pressed.connect(_open_settings)
	_fs_btn.pressed.connect(_on_fullscreen_toggled)
	_res_opt.item_selected.connect(_on_resolution_selected)
	_hint_btn.pressed.connect(_on_hint_toggled)
	# 三条音量滑条：拖动中 value_changed 即时生效（不落盘），松手 drag_ended 才保存并播一声试听
	if _music_slider != null:
		_music_slider.value_changed.connect(_on_volume_changed.bind("music"))
		_music_slider.drag_ended.connect(_on_volume_drag_ended.bind("music"))
	if _amb_slider != null:
		_amb_slider.value_changed.connect(_on_volume_changed.bind("amb"))
		_amb_slider.drag_ended.connect(_on_volume_drag_ended.bind("amb"))
	if _sfx_slider != null:
		_sfx_slider.value_changed.connect(_on_volume_changed.bind("sfx"))
		_sfx_slider.drag_ended.connect(_on_volume_drag_ended.bind("sfx"))
	if _tv_slider != null:
		_tv_slider.value_changed.connect(_on_volume_changed.bind("tv"))
		_tv_slider.drag_ended.connect(_on_volume_drag_ended.bind("tv"))
	if _ui_slider != null:
		_ui_slider.value_changed.connect(_on_volume_changed.bind("ui"))
		_ui_slider.drag_ended.connect(_on_volume_drag_ended.bind("ui"))
	_exit_btn.pressed.connect(_on_exit_pressed)
	_init_btn.pressed.connect(_on_init_pressed)
	_back_btn.pressed.connect(_close_settings)
	_hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_style_resolution_popup()


## 把书桌 3D 视口世界登记给声音总控：电视底噪 / 电视音效 / 桌面小物 / 界面音都改用 3D 声源定位播放
func _setup_stage_audio() -> void:
	if _snd == null:
		return
	var host := get_node_or_null("三维容器/三维视口/场景") as Node3D
	if host == null or _cam == null or _screen == null:
		return
	var props := {}
	var map := {"fx_milk": "milk", "fx_mug": "mug", "fx_paper": "paper", "fx_cup": "cup", "fx_book": "book", "fx_pencil": "pencil", "fx_pot": "pot"}
	for k in map:
		var arr: Array = _prop_nodes.get(map[k], [])
		if not arr.is_empty() and arr[0] is Node3D:
			props[k] = (arr[0] as Node3D).global_position
	for i in 3:
		var arr2: Array = _prop_nodes.get("drawer_%d" % (i + 1), [])
		if not arr2.is_empty() and arr2[0] is Node3D:
			props["fx_drawer_%d" % (i + 1)] = (arr2[0] as Node3D).global_position
	props["fx_drawer"] = props.get("fx_drawer_1", _screen.global_position + Vector3(0.0, -1.2, 0.6))
	# r17：天气环境音 / 雷声 / 拉帘声的 3D 声源位置（窗外玻璃前一点）
	var win_pos := Vector3(-2.92, 1.72, -0.55)
	var glass := get_node_or_null(SCENE + "/窗户/玻璃") as Node3D
	if glass != null:
		win_pos = glass.global_position + Vector3(0.0, -0.08, 0.85)
	props["weather"] = win_pos
	props["curtain_slide"] = win_pos
	_snd.call("setup_stage3d", host, _cam, _screen.global_position, props)


func _setup_display_prefs() -> void:
	# 自检不读不写用户配置，始终从「默认全屏 / 1280×720 / 提示条开」开始
	_persist_enabled = not _arg_selftest
	if _arg_windowed:
		_pref_fullscreen = false
		_pref_res_idx = 0
		_pref_hint = true
	elif _arg_fullscreen or _arg_selftest:
		_pref_fullscreen = true
		_pref_res_idx = 0
		_pref_hint = true
	else:
		_load_settings()
	_hint_enabled = _pref_hint
	_refresh_buttons()
	_apply_display_settings.call_deferred()


func _reset_state() -> void:
	_clock = 0.0
	_intro_done = false
	_starting = false
	_in_chapter = false
	_hint_wait = HINT_FIRST
	_hint_hold = 0.0
	_hint_alpha = 0.0
	_hint_target = 0.0
	_fade.modulate = Color(1, 1, 1, 1)
	_btn_settings.modulate = Color(1, 1, 1, 0)
	_modal.visible = false
	_hint.visible = false
	_hint.modulate = Color(1, 1, 1, 0)
	_hover_dismissed = false
	_hover_idle_t = 0.0
	_hover_lost_t = 0.0
	_clear_hover()


func _relayout() -> void:
	# 提示条贴底部居中、设置面板居中（窗口拉伸 / 全屏后依然居中；内容层自己居中自己的卡片）
	if _hint == null:
		return
	_hint.reset_size()
	var hs := _hint.size
	_hint.position = Vector2(round(size.x * 0.5 - hs.x * 0.5), round(size.y - 76.0))
	if _hint_icon != null:
		_hint_icon.pivot_offset = _hint_icon.size * 0.5
	if _panel != null:
		# 全屏设置面板：1280×720 设计画布按窗口等比缩放并居中（16:9 下正好铺满整个窗口）；背后「全屏底」始终铺满稿纸
		var k := minf(size.x / PANEL_W, size.y / PANEL_H)
		if k <= 0.01:
			k = 1.0
		_panel_scale = Vector2(k, k)
		_panel.size = Vector2(PANEL_W, PANEL_H)
		_panel.scale = _panel_scale
		_panel.position = Vector2(round((size.x - PANEL_W * k) * 0.5), round((size.y - PANEL_H * k) * 0.5))
	if _weather_panel != null and _weather_open:
		_position_weather_panel()
	if _clock_panel != null and _clock_open:
		_position_clock_panel()


func _cam_fit_size() -> float:
	# 相机按高度取景：16:9 保持 4.5；更窄的画面自动拉远，横向始终至少 8 个世界单位
	if _tv_view == null:
		return CAM_SIZE_MIN
	var vs := Vector2(_tv_view.size)
	if vs.y < 8.0:
		return CAM_SIZE_MIN
	var aspect := vs.x / vs.y
	return clampf(CAM_VIEW_W / aspect, CAM_SIZE_MIN, CAM_SIZE_MAX)


func _fit_camera() -> void:
	if _cam == null or _tv_view == null:
		return
	_cam_home_size = _cam_fit_size()
	if not _in_chapter and not _starting:
		_cam.size = _cam_home_size


# =====================================================================
# 后台动态加载内容 + 持久化缓存
# =====================================================================
func _begin_content_preload() -> void:
	_content_loaded = false
	_content_scene = null
	_content_cache_written = false
	var use_cache := ProgressCache.content_cache_fresh(CONTENT_ID, CONTENT_VERSION, CONTENT_SCENE_PATH)
	_content_from_cache = use_cache
	_content_source = ProgressCache.content_cache_path(CONTENT_ID) if use_cache else CONTENT_SCENE_PATH
	var err := ResourceLoader.load_threaded_request(_content_source, "PackedScene", false)
	if err == OK:
		_preload_pending = true
		_preload_path = _content_source
	else:
		_preload_pending = false
		_content_source = CONTENT_SCENE_PATH
		_finish_preload(load(CONTENT_SCENE_PATH), false)


func _poll_preload() -> void:
	if not _preload_pending:
		return
	var st := ResourceLoader.load_threaded_get_status(_preload_path)
	if st == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
		return
	_preload_pending = false
	if st == ResourceLoader.THREAD_LOAD_LOADED:
		var res: Resource = ResourceLoader.load_threaded_get(_preload_path)
		_finish_preload(res, _content_source != CONTENT_SCENE_PATH)
	else:
		# 缓存损坏 / 读不出来 → 回到 res:// 源场景
		_content_source = CONTENT_SCENE_PATH
		_content_from_cache = false
		_finish_preload(load(CONTENT_SCENE_PATH), false)


func _finish_preload(res: Resource, from_cache: bool) -> void:
	if res is PackedScene:
		_content_scene = res as PackedScene
		_content_loaded = true
		_content_from_cache = from_cache
		if not from_cache:
			_content_cache_written = ProgressCache.write_content_cache(CONTENT_ID, CONTENT_VERSION, CONTENT_SCENE_PATH, _content_scene)
		else:
			_content_cache_written = true
	else:
		push_warning("[启动页] 内容场景加载失败")


func _ensure_content_loaded() -> PackedScene:
	if _content_loaded and _content_scene != null:
		return _content_scene
	if _preload_pending:
		var res: Resource = ResourceLoader.load_threaded_get(_preload_path)   # 阻塞等它读完
		_preload_pending = false
		_finish_preload(res, _content_source != CONTENT_SCENE_PATH)
		if _content_loaded:
			return _content_scene
	_content_source = CONTENT_SCENE_PATH
	_finish_preload(load(CONTENT_SCENE_PATH), false)
	return _content_scene


# =====================================================================
# 显示偏好：全屏 / 分辨率 / 提示条（即时生效并写入 user://settings.cfg）
# =====================================================================
func _is_fullscreen() -> bool:
	var mode := DisplayServer.window_get_mode()
	return mode == DisplayServer.WINDOW_MODE_FULLSCREEN or mode == DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN


func _apply_display_settings() -> void:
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


func _load_settings() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(SETTINGS_PATH) != OK:
		return
	_pref_fullscreen = bool(cfg.get_value("display", "fullscreen", true))
	_pref_res_idx = 0
	var raw: Variant = cfg.get_value("display", "window_size", Vector2i(1280, 720))
	if raw is Vector2i:
		for i in RESOLUTIONS.size():
			if RESOLUTIONS[i] == raw:
				_pref_res_idx = i
				break
	_pref_hint = bool(cfg.get_value("ui", "hint_enabled", true))


func _save_settings() -> void:
	if not _persist_enabled:
		return
	var cfg := ConfigFile.new()
	cfg.load(SETTINGS_PATH)   # 保留 声音总控 写入的 [audio] 段
	cfg.set_value("display", "fullscreen", _pref_fullscreen)
	cfg.set_value("display", "window_size", RESOLUTIONS[_pref_res_idx])
	cfg.set_value("ui", "hint_enabled", _pref_hint)
	cfg.save(SETTINGS_PATH)


func _refresh_buttons() -> void:
	if _fs_btn != null:
		_fs_btn.text = "全屏：开" if _pref_fullscreen else "全屏：关"
	if _hint_btn != null:
		_hint_btn.text = "提示条：开" if _pref_hint else "提示条：关"
	# 三条音量滑条：位置与右侧百分比都和声音总控同步（静默写入，不触发 value_changed）
	_syncing_audio = true
	var mv: float = float(_snd.music_vol) if _snd != null else 0.6
	var av: float = float(_snd.amb_vol) if _snd != null else 0.8
	var sv: float = float(_snd.sfx_vol) if _snd != null else 1.0
	var tv: float = float(_snd.tv_vol) if _snd != null else 0.7
	var uv: float = float(_snd.ui_vol) if _snd != null else 0.8
	if _music_slider != null:
		_music_slider.set_value_no_signal(mv)
	if _music_value != null:
		_music_value.text = _snd.vol_text(mv) if _snd != null else "60%"
	if _amb_slider != null:
		_amb_slider.set_value_no_signal(av)
	if _amb_value != null:
		_amb_value.text = _snd.vol_text(av) if _snd != null else "80%"
	if _sfx_slider != null:
		_sfx_slider.set_value_no_signal(sv)
	if _sfx_value != null:
		_sfx_value.text = _snd.vol_text(sv) if _snd != null else "100%"
	if _tv_slider != null:
		_tv_slider.set_value_no_signal(tv)
	if _tv_value != null:
		_tv_value.text = _snd.vol_text(tv) if _snd != null else "70%"
	if _ui_slider != null:
		_ui_slider.set_value_no_signal(uv)
	if _ui_value != null:
		_ui_value.text = _snd.vol_text(uv) if _snd != null else "80%"
	_syncing_audio = false
	if _res_opt != null:
		_res_opt.select(_pref_res_idx)
	if _note != null:
		if _pref_fullscreen:
			_note.text = "当前全屏 · 按屏幕分辨率显示；切回窗口时使用所选分辨率"
		else:
			var sz: Vector2i = RESOLUTIONS[_pref_res_idx]
			_note.text = "当前窗口 %d × %d · 更改分辨率即时生效" % [sz.x, sz.y]
	if _init_btn != null:
		if _init_armed:
			_init_btn.text = "再按一次确认"
		elif _init_done_flash:
			_init_btn.text = "已初始化"
		else:
			_init_btn.text = "初始化游戏"
	if _cache_note != null:
		if _init_done_flash:
			_cache_note.text = "已清空进度、存档与内容缓存 · 下次进入将重新记录"
		else:
			var dir_shown := ProgressCache.base_dir().replace("/", "\\")
			if ProgressCache.is_fallback():
				_cache_note.text = "进度、存档与内容缓存：%s（Program Files 不可写，已回退）\n初始化游戏会清空它们，让你从头重新体验全部内容" % dir_shown
			else:
				_cache_note.text = "进度、存档与内容缓存：%s\n初始化游戏会清空它们，让你从头重新体验全部内容" % dir_shown


func _on_fullscreen_toggled() -> void:
	_pref_fullscreen = not _is_fullscreen()
	_apply_display_settings()
	_refresh_buttons()
	_save_settings()
	_snd.play_sfx("ui_toggle")


func _on_resolution_selected(index: int) -> void:
	if index < 0 or index >= RESOLUTIONS.size():
		return
	_pref_res_idx = index
	if not _pref_fullscreen:
		_apply_display_settings()
	_refresh_buttons()
	_save_settings()
	_snd.play_sfx("ui_click")


func _on_hint_toggled() -> void:
	_pref_hint = not _pref_hint
	_hint_enabled = _pref_hint
	_hint_wait = HINT_FIRST
	_hint_hold = 0.0
	if not _hint_enabled and _hint_mode == "auto":
		_hint_alpha = 0.0
		_hint_target = 0.0
		_apply_hint()
	_refresh_buttons()
	_save_settings()
	_snd.play_sfx("ui_toggle")


## 声音滑条（音乐 / 环境 / 音效 / 电视底噪 / 界面 五路独立）：拖动中即时生效（set_*_volume(v, false)，0.35 s 内自动落盘）
func _on_volume_changed(v: float, kind: String) -> void:
	if _syncing_audio or _snd == null:
		return
	_init_armed = false
	_init_timer = 0.0
	match kind:
		"music":
			_snd.set_music_volume(v, false)
			if _music_value != null:
				_music_value.text = _snd.vol_text(v)
		"amb":
			_snd.set_amb_volume(v, false)
			if _amb_value != null:
				_amb_value.text = _snd.vol_text(v)
		"sfx":
			_snd.set_sfx_volume(v, false)
			if _sfx_value != null:
				_sfx_value.text = _snd.vol_text(v)
		"tv":
			_snd.set_tv_volume(v, false)
			if _tv_value != null:
				_tv_value.text = _snd.vol_text(v)
		"ui":
			_snd.set_ui_volume(v, false)
			if _ui_value != null:
				_ui_value.text = _snd.vol_text(v)


## 松开滑条（鼠标 / 触摸拖动结束）：立即保存 settings.cfg，并用短促的开关音试听当前音效档位
func _on_volume_drag_ended(_changed: bool, _kind: String) -> void:
	_init_armed = false
	_init_timer = 0.0
	if _snd == null:
		return
	_snd.save_audio_now()
	_snd.play_sfx("ui_toggle")


func _snd_music_is_title() -> bool:
	return _snd != null and String(_snd.get("current_music")) == "title"


func _on_init_pressed() -> void:
	# 初始化游戏：第一次按下变成「再按一次确认」（3 秒不按自动还原），第二次按下清空进度 + 内容缓存
	if _starting:
		return
	if not _init_armed:
		_init_armed = true
		_init_done_flash = false
		_init_timer = 3.0
		_refresh_buttons()
		_snd.play_sfx("ui_click")
		return
	_init_armed = false
	_init_timer = 0.0
	var ok := ProgressCache.reset_all()
	# v4：初始化同时把桌面布置恢复原样（小物回原位、天气回默认）
	for id in _movable.keys():
		var sid := String(id)
		if _prop_spawn.has(sid):
			var sp: Vector3 = _prop_spawn[sid]
			_place_prop(sid, sp.x, sp.z, false, false)
	# r15：垃圾桶已不在 _movable 里，初始化时单独把倒出来的垃圾收回去
	_trash_reset_instant()
	# r16：初始化同时恢复窗帘 / 台灯 / 抽屉等互动状态，并重新随机一次天气
	_reset_interactions()
	_set_curtain_state(CURTAIN_STATE_OPEN, true, true)
	_lamp_set_on(false)
	_randomize_weather(true)
	_set_clock_follow_real(true)   # r19：初始化同时把挂钟恢复为跟随现实时间
	_init_done_flash = true
	_init_timer = 1.8
	_refresh_buttons()
	_snd.play_sfx("ui_init")
	if not ok:
		_cache_note.text = "初始化未完全成功：部分进度 / 存档 / 缓存文件无法删除，请检查 %s 的写入权限" % ProgressCache.base_dir().replace("/", "\\")


func _style_resolution_popup() -> void:
	# OptionButton 本体复用全屏按钮的像素描边样式；下拉菜单单独配色
	if _res_opt == null or _fs_btn == null:
		return
	for st in ["normal", "hover", "pressed", "focus", "disabled"]:
		var sb := _fs_btn.get_theme_stylebox(st)
		if sb != null:
			_res_opt.add_theme_stylebox_override(st, sb)
	for c in ["font_color", "font_hover_color", "font_focus_color", "font_pressed_color", "font_hover_pressed_color", "font_disabled_color",
			"icon_normal_color", "icon_hover_color", "icon_focus_color", "icon_pressed_color", "icon_hover_pressed_color", "icon_disabled_color"]:
		_res_opt.add_theme_color_override(c, _fs_btn.get_theme_color(c))
	var font: Font = _fs_btn.get_theme_font("font")
	_res_opt.add_theme_font_override("font", font)
	_res_opt.add_theme_font_size_override("font_size", 21)
	_res_opt.add_theme_constant_override("arrow_margin", 12)
	# 自带像素下拉箭头（墨色）+ 像素勾选框（玫红实心 / 灰粉空心）
	var arrow_rows := ["##......##", ".##....##.", "..##..##..", "...####...", "....##...."]
	_res_opt.add_theme_icon_override("arrow", _px_icon(arrow_rows, C_INK))
	var radio_on := ["..........", ".########.", ".########.", ".########.", ".########.", ".########.", ".########.", ".########.", ".########.", ".........."]
	var radio_off := ["..........", ".########.", ".#......#.", ".#......#.", ".#......#.", ".#......#.", ".#......#.", ".#......#.", ".########.", ".........."]

	var pop := _res_opt.get_popup()
	if pop == null:
		return
	pop.add_theme_icon_override("radio_checked", _px_icon(radio_on, Color("#C2427E")))
	pop.add_theme_icon_override("radio_unchecked", _px_icon(radio_off, Color("#C7B5C0")))
	pop.add_theme_constant_override("icon_max_width", 10)
	pop.add_theme_font_override("font", font)
	pop.add_theme_font_size_override("font_size", 20)
	pop.add_theme_color_override("font_color", C_INK)
	pop.add_theme_color_override("font_hover_color", C_CREAM)
	pop.add_theme_color_override("font_focus_color", C_CREAM)
	pop.add_theme_color_override("font_pressed_color", C_CREAM)
	pop.add_theme_color_override("font_disabled_color", Color("#B9ACB4"))
	pop.add_theme_color_override("font_accelerator_color", Color("#9A8C98"))

	var bg := StyleBoxFlat.new()
	bg.bg_color = Color("#FAF1E2")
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

	var hl := StyleBoxFlat.new()
	hl.bg_color = C_INK
	hl.set_corner_radius_all(0)
	hl.content_margin_left = 10
	hl.content_margin_right = 10
	hl.content_margin_top = 7
	hl.content_margin_bottom = 7
	pop.add_theme_stylebox_override("hover", hl)

	var sep := StyleBoxLine.new()
	sep.color = Color("#E6D6C2")
	sep.thickness = 2
	pop.add_theme_stylebox_override("separator", sep)
	pop.add_theme_constant_override("v_separation", 8)
	pop.add_theme_constant_override("h_separation", 10)
	pop.add_theme_constant_override("item_start_padding", 10)
	pop.add_theme_constant_override("item_end_padding", 10)
	pop.about_to_popup.connect(_nudge_res_popup)


func _nudge_res_popup() -> void:
	# 下拉菜单与按钮之间留 6px 缝，避免两道墨边贴在一起
	var pop := _res_opt.get_popup()
	if pop != null:
		pop.position = pop.position + Vector2i(0, 6)


func _px_icon(rows: Array, color: Color) -> ImageTexture:
	# 把字符画（# 为实心）转成像素小图标
	var w := 1
	for r in rows:
		w = maxi(w, String(r).length())
	var h: int = rows.size()
	var img := Image.create_empty(w, h, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	for y in h:
		var row := String(rows[y])
		for x in row.length():
			if row[x] == "#":
				img.set_pixel(x, y, color)
	return ImageTexture.create_from_image(img)


# =====================================================================
# 入场
# =====================================================================
func _play_intro() -> void:
	_intro_done = false
	_fade.modulate = Color(1, 1, 1, 1)
	_btn_settings.modulate.a = 0.0
	var tw := create_tween()
	tw.set_parallel(true)
	tw.tween_property(_fade, "modulate:a", 0.0, 0.55).set_delay(0.10).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tw.tween_property(_btn_settings, "modulate:a", 1.0, 0.35).set_delay(0.55)
	tw.set_parallel(false)
	tw.tween_callback(_on_intro_done)


func _skip_intro() -> void:
	_fade.modulate.a = 0.0
	_btn_settings.modulate.a = 1.0
	_on_intro_done()


func _on_intro_done() -> void:
	_intro_done = true
	_hint_wait = HINT_FIRST
	_hint_hold = 0.0
	_hint_alpha = 0.0
	_hint_target = 0.0
	_hint_text_idx = -1
	if _hint_text != null:
		_hint_text.text = HINT_TEXTS[0]
	_apply_hint()
	_refresh_hit_rects()


# =====================================================================
# 每帧
# =====================================================================
func _process(delta: float) -> void:
	_clock += delta
	_tv_flash = maxf(0.0, _tv_flash - delta * 1.6)
	_poll_preload()
	_update_idle_camera(delta)
	_update_curtain(delta)
	_tick_lamp(delta)
	_update_power_button(delta)
	if not _in_chapter and not _starting:
		_refresh_hit_rects()
		if _can_interact():
			if _dragging_id == "":
				if _hover_auto_enabled():
					_tick_hover_auto(delta)
				if not _arg_hover_hold and (_hover_id != "" or _has_mouse_motion):
					_update_hover(_mouse_pos)
				elif _arg_hover_hold and _hover_id != "":
					_refresh_debug_hover()
		_tick_press(delta)
		if _dragging_id != "":
			_update_drag()
	_update_screen()
	_update_window_light(delta)
	_update_clock_3d()
	_tick_clock_panel()
	_tick_weather_audio(delta)
	_refresh_weather_note()
	if not _test_manual_hint:
		_tick_hint(delta)
	if _init_timer > 0.0:
		_init_timer -= delta
		if _init_timer <= 0.0:
			_init_armed = false
			_init_done_flash = false
			_refresh_buttons()
	if _glitching and _cam != null:
		# 花屏时相机轻微抖动（像信号干扰）
		_cam.position = _cam_home_pos + Vector3(sin(_clock * 71.0) * 0.016, sin(_clock * 53.0 + 1.3) * 0.012, 0.0)
		_cam.size = _cam_home_size * (1.0 + 0.006 * sin(_clock * 89.0))
	if _enter_stage == "push" and not _enter_freeze_hold and _cam != null:
		# 推镜：固定 ENTER_PUSH_TIME 秒走完，进度 t 按非线性三次缓入缓出曲线映射到相机位置 / 正交 size
		_push_t = minf(_push_t + delta / ENTER_PUSH_TIME, 1.0)
		_apply_push(_ease_in_out_cubic(_push_t))


func _update_idle_camera(delta: float) -> void:
	## 待机镜头微视差：鼠标在书桌上移动时，正交相机最多偏移 ±0.055 / ±0.03 世界单位（约 ±9 / ±5 像素）
	## 另有「聚焦偏移」：拉开抽屉时相机轻轻下移 / 拉远，把整只抽屉和里面的东西框进画面（_cam_focus_*）
	if _cam == null or _enter_stage != "" or _starting or _in_chapter or _glitching:
		return
	var want := _look if (_intro_done and not _modal.visible and _dragging_id == "") else Vector2.ZERO
	_look_now = _look_now.lerp(want, 1.0 - pow(0.0012, delta))
	if _look_now.length_squared() < 0.0000001:
		_look_now = Vector2.ZERO
	var k := 1.0 - pow(0.0035, delta)
	_cam_focus_now = _cam_focus_now.lerp(_cam_focus_target, k)
	if _cam_focus_now.distance_squared_to(_cam_focus_target) < 0.000002:
		_cam_focus_now = _cam_focus_target
	if _cam_focus_now.length_squared() < 0.000002:
		_cam_focus_now = Vector3.ZERO
	_cam.position = _cam_home_pos + Vector3(_look_now.x * 0.055 + _cam_focus_now.x, -_look_now.y * 0.030 + _cam_focus_now.y, 0.0)
	_cam.size = _cam_home_size + _cam_focus_now.z


func _update_window_light(delta: float = 0.016) -> void:
	## r15：窗外光 / 室内主光 / 辅光 / 轮廓光 / 环境光 随「天气 + 现实时间」联动
	## 白天保持原来的天气配色；入夜整体压暗偏冷蓝、留给电视光当主角；晨昏染一层暖橙；闪电瞬时提亮
	if _window_light == null:
		return
	var fl := 0.0
	if _weather_show != null and is_instance_valid(_weather_show):
		fl = clampf(float(_weather_show.get("flash")), 0.0, 1.0)
		var rtm: Variant = _weather_show.call("real_time_meta") if _weather_show.has_method("real_time_meta") else null
		if rtm is Dictionary:
			_wk_day_k = float((rtm as Dictionary).get("day_k", 1.0))
			_wk_tw = float((rtm as Dictionary).get("tw", 0.0))
			_wk_night_w = float((rtm as Dictionary).get("night_w", 0.0))
			_wk_dl = float((rtm as Dictionary).get("dl", 1.0))
	var day_k := _wk_day_k
	var tw := _wk_tw
	var night_w := _wk_night_w
	var dl := _wk_dl
	var k := 1.0 - pow(0.004, maxf(0.001, delta))
	# —— 窗外光：天气基准色 → 入夜冷蓝压暗 → 晨昏暖橙；再平滑一点避免切天气 / 切时刻时跳变 ——
	var wcol := _wl_col.lerp(Color("#8FA8F0"), clampf(night_w * 0.78, 0.0, 0.85))
	wcol = wcol.lerp(Color("#FFB27A"), clampf(tw * 0.42, 0.0, 0.6))
	# r16：按连续日光权重 dl 压暗（不是 day_k 阶梯），并叠加台灯暖光余辉
	var w_e := _wl_energy * lerpf(0.42, 1.0, dl) * (1.0 + tw * 0.12) + 0.05 * _lamp_glow
	_wk_wcol = _wk_wcol.lerp(wcol, k)
	_wk_we = lerpf(_wk_we, w_e, k)
	_window_light.light_color = _wk_wcol.lerp(Color("#FFFFFF"), fl * 0.85)
	_window_light.light_energy = _wk_we * (1.0 + fl * 2.6)
	if not _wk_ready:
		return
	# —— 室内灯：白天原样不改；深夜压暗偏冷；晨昏加一点暖；台灯亮时环境光掺暖 ——
	if _wk_key != null:
		var kc := _wk_base_key_col.lerp(Color("#9AA9EC"), clampf(night_w * 0.62, 0.0, 0.8))
		kc = kc.lerp(Color("#FFC58E"), clampf(tw * 0.55, 0.0, 0.7))
		_wk_key.light_color = kc
		_wk_key.light_energy = _wk_base_key_e * lerpf(0.30, 1.0, dl) * (1.0 + tw * 0.06)
	if _wk_fill != null:
		var fc := _wk_base_fill_col.lerp(Color("#8FA2E6"), clampf(night_w * 0.55, 0.0, 0.8))
		fc = fc.lerp(Color("#FFB99A"), clampf(tw * 0.35, 0.0, 0.5))
		_wk_fill.light_color = fc
		_wk_fill.light_energy = _wk_base_fill_e * lerpf(0.42, 1.0, dl)
	if _wk_rim != null:
		# 轮廓光夜里变成一点月光：偏冷、微微补亮
		_wk_rim.light_color = _wk_base_rim_col.lerp(Color("#BFD2FF"), clampf(night_w * 0.85, 0.0, 0.9))
		_wk_rim.light_energy = _wk_base_rim_e * lerpf(0.75, 1.0, dl) + night_w * 0.07
	if _wk_env != null:
		var ac := _wk_base_amb_col.lerp(Color("#6F80C4"), clampf(night_w * 0.58, 0.0, 0.8))
		ac = ac.lerp(Color("#FFB88C"), clampf(tw * 0.32, 0.0, 0.5))
		var ae := _wk_base_amb_e * lerpf(0.30, 1.0, dl)
		if _lamp_glow > 0.001:
			ac = ac.lerp(Color("#FFC88E"), clampf(_lamp_glow * 0.30, 0.0, 0.3))
			ae += 0.04 * _lamp_glow
		_wk_env.ambient_light_color = ac
		_wk_env.ambient_light_energy = ae
		var bgk := clampf(night_w * 0.9 + (1.0 - dl) * 0.28, 0.0, 0.95)
		_wk_env.background_color = _wk_base_bg.lerp(Color("#232C4E"), bgk)


func _update_screen() -> void:
	if _glow == null or _screen_mat == null:
		return
	var st: Dictionary = _tv_show.current_state()
	var id := String(st.id)
	var col: Color = _tv_show.get_glow()
	var flick := 0.88 + 0.08 * sin(_clock * 11.0) + 0.04 * sin(_clock * 29.0 + 1.3)
	var e := 0.62
	if id == "boot":
		var bt := clampf(float(st.t) / float(st.dur), 0.0, 1.0)
		e = lerpf(0.03, 0.62, bt * bt)
	elif id == "static":
		e = 0.54 + 0.20 * (0.5 + 0.5 * sin(_clock * 41.0))
	elif id == "glitch":
		# 花屏：电视光颜色在粉 / 青 / 暖白之间乱跳，能量抖动
		var g1 := 0.5 + 0.5 * sin(_clock * 47.0)
		var g2 := 0.5 + 0.5 * sin(_clock * 31.0 + 1.7)
		col = Color("#FFE1F0").lerp(Color("#BFE9FF"), g1).lerp(Color("#FFF7D6"), g2 * 0.45)
		e = 0.36 + 0.44 * g1 * g2
	elif id == "black":
		col = Color("#3A3350")
		e = 0.015
	# 手动换台 / 拨天线：短暂亮一下（_tv_flash 衰减）
	if _tv_flash > 0.0 and id != "black" and id != "glitch":
		e += _tv_flash * (0.35 + 0.20 * sin(_clock * 43.0))
	# 画面模式（暖光 / 冷调）：给电视光和画面一起染色
	var tint: Color = PIC_TINTS[clampi(_tv_pic_mode, 0, PIC_TINTS.size() - 1)]
	if _tv_pic_mode != 0:
		col = Color(clampf(col.r * tint.r, 0.0, 1.0), clampf(col.g * tint.g, 0.0, 1.0), clampf(col.b * tint.b, 0.0, 1.0))
	_glow.light_color = col
	_glow.light_energy = maxf(0.0, e * flick)
	var b := 0.95 + 0.05 * sin(_clock * 23.0)
	if id == "glitch":
		b = 0.86 + 0.16 * (0.5 + 0.5 * sin(_clock * 57.0))
	elif id == "black":
		b = 0.55
	# r16：电源灯换成 3D 电源按钮（颜色 / 按压回弹由 _update_power_button 每帧更新）
	_screen_mat.albedo_color = Color(b * tint.r, b * tint.g, b * tint.b, 1.0)


func _tick_hint(delta: float) -> void:
	if _hint_mode == "show":
		_hint_target = 1.0
	elif _hint_mode == "hide":
		_hint_target = 0.0
	else:
		var active := _hint_enabled and _intro_done and not _starting and not _modal.visible and not _in_chapter and _hover_id == ""
		if not active:
			_hint_target = 0.0
			_hint_hold = 0.0
			_hint_wait = maxf(_hint_wait, HINT_FIRST * 0.8)
		elif _hint_hold > 0.0:
			_hint_hold -= delta
			_hint_target = 1.0
			if _hint_hold <= 0.0:
				_hint_wait = HINT_GAP
		else:
			_hint_wait -= delta
			_hint_target = 0.0
			if _hint_wait <= 0.0:
				_advance_hint_text()
				_hint_hold = HINT_SHOW
				_hint_target = 1.0
	_hint_alpha = move_toward(_hint_alpha, _hint_target, delta / HINT_FADE)
	_apply_hint()


func _advance_hint_text() -> void:
	_hint_text_idx = (_hint_text_idx + 1) % HINT_TEXTS.size()
	if _hint_text != null:
		_hint_text.text = HINT_TEXTS[_hint_text_idx]


func _apply_hint() -> void:
	if _hint == null:
		return
	var a := clampf(_hint_alpha, 0.0, 1.0)
	var vis := a > 0.01
	_hint.visible = vis
	_hint.modulate = Color(1, 1, 1, a)
	if vis and _hint_icon != null:
		var pulse := 0.92 + 0.10 * (0.5 + 0.5 * sin(_clock * 5.4))
		_hint_icon.scale = Vector2(pulse, pulse)


# =====================================================================
# 输入：悬停 / 点击物件 / 点击空白处开始 / 键盘
# =====================================================================
func _gui_input(event: InputEvent) -> void:
	if _arg_selftest and not (_test_allow_mouse and _test_synth):
		return
	if event is InputEventMouseMotion:
		var mm := event as InputEventMouseMotion
		_mouse_pos = mm.position
		_mouse_move_acc += mm.relative.length()
		if _mouse_move_acc >= 3.0:
			_has_mouse_motion = true
		if size.x > 0.0 and size.y > 0.0:
			_look = Vector2(
				clampf((_mouse_pos.x / size.x - 0.5) * 2.0, -1.0, 1.0),
				clampf((_mouse_pos.y / size.y - 0.5) * 2.0, -1.0, 1.0)
			)
		# 截图模式不跟随真实鼠标，避免启动瞬间的鼠标事件覆盖 --hover / 默认画面
		if _has_mouse_motion and _arg_capture == "":
			_refresh_hit_rects()
			_update_hover(_mouse_pos)
	elif event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT:
			if mb.pressed:
				if _can_interact():
					_refresh_hit_rects()
					var tid := _hit_test(mb.position)
					if tid != "":
						if _movable.has(tid):
							# 可移动的小物：先按住，松手时短按=普通点击，按住够久=拿起来拖动
							_press_id = tid
							_press_pos = mb.position
							_press_t = _clock
							_mouse_pos = mb.position
							accept_event()
							return
						_trigger_target(tid, mb.position)
						accept_event()
						return
				if _weather_open:
					_close_weather_panel()
					accept_event()
					return
				if _clock_open:
					_close_clock_panel()
					accept_event()
					return
				_on_any_click()
				accept_event()
			else:
				if _dragging_id != "":
					_finish_drag(mb.position)
					accept_event()
					return
				if _press_id != "":
					var pid := _press_id
					_press_id = ""
					if _overlay != null:
						_overlay.call("clear_hold")
					_trigger_target(pid, mb.position)
					accept_event()
					return
		elif mb.pressed and mb.button_index == MOUSE_BUTTON_RIGHT:
			if _weather_open:
				_close_weather_panel()
				accept_event()
				return
			if _clock_open:
				_close_clock_panel()
				accept_event()
				return
			if _can_interact():
				_refresh_hit_rects()
				var tid := _hit_test(mb.position)
				if _is_tv_channel_target(tid):
					_trigger_tv_channel(-1, mb.position)
					accept_event()
		elif mb.pressed and (mb.button_index == MOUSE_BUTTON_WHEEL_UP or mb.button_index == MOUSE_BUTTON_WHEEL_DOWN):
			if _can_interact():
				_refresh_hit_rects()
				var tid := _hit_test(mb.position)
				if _is_tv_channel_target(tid):
					var dir := -1 if mb.button_index == MOUSE_BUTTON_WHEEL_UP else 1
					_trigger_tv_channel(dir, mb.position)
					accept_event()


func _on_any_click() -> void:
	if _in_chapter:
		return   # 内容层（第一章）自己接收点击并发出 back_requested
	if _starting or _modal.visible or not _intro_done or _paper_open or _weather_open or _clock_open:
		return
	_start_game()


func _unhandled_key_input(event: InputEvent) -> void:
	if not (event is InputEventKey):
		return
	var ke := event as InputEventKey
	if not ke.pressed or ke.echo:
		return
	match ke.keycode:
		KEY_ESCAPE:
			if _in_chapter:
				return   # 内容层自己处理按键返回
			if _paper_open:
				_close_paper()
			elif _weather_open:
				_close_weather_panel()
			elif _clock_open:
				_close_clock_panel()
			elif _modal.visible:
				_close_settings()
			elif _intro_done and not _starting:
				_open_settings()
			get_viewport().set_input_as_handled()
		KEY_ENTER, KEY_KP_ENTER, KEY_SPACE:
			if _in_chapter or _modal.visible or _clock_open:
				return
			if _paper_open:
				_close_paper()
				get_viewport().set_input_as_handled()
				return
			if _weather_open:
				get_viewport().set_input_as_handled()
				return
			if _intro_done and not _starting:
				_start_game()
			get_viewport().set_input_as_handled()
		KEY_LEFT, KEY_RIGHT:
			if _in_chapter or _modal.visible or not _intro_done or _starting or _paper_open or _weather_open or _clock_open:
				return
			_refresh_hit_rects()
			_trigger_tv_channel(-1 if ke.keycode == KEY_LEFT else 1)
			get_viewport().set_input_as_handled()


# =====================================================================
# 点击开始：电视花屏（0.38s）→ 黑屏（0.22s）→ 相机推向黑屏（1.15s，非线性三次缓入缓出）
# → 演出遮罩缓出淡开（0.35s）露出 3D 试玩场。固定时长（约 2.1s，比 4s 短一半），不随帧率变化
# =====================================================================
func _ease_in_out_cubic(x: float) -> float:
	# 非线性曲线：0→0.5 段按 4x³ 慢起加速，0.5→1 段按 1-(-2x+2)³/2 减速慢收
	var t := clampf(x, 0.0, 1.0)
	if t < 0.5:
		return 4.0 * t * t * t
	var u := -2.0 * t + 2.0
	return 1.0 - (u * u * u) * 0.5


func _push_target() -> Dictionary:
	# 推镜终点：相机到「屏幕中心沿相机 forward 前移 PUSH_DIST」的位置，正交 size 收到让黑屏铺满视口（留 6% 余量）
	var fwd := -_cam.global_transform.basis.z.normalized()
	var vs := Vector2(_tv_view.size) if _tv_view != null else Vector2(1280, 720)
	var aspect := 16.0 / 9.0
	if vs.y > 8.0 and vs.x > 8.0:
		aspect = vs.x / vs.y
	var pos := _screen.global_position - fwd * PUSH_DIST
	var sz := minf(1.485 * 0.94, 1.98 * 0.94 / maxf(aspect, 0.2))
	return {"pos": pos, "size": sz}


func _apply_push(k: float) -> void:
	if _cam == null:
		return
	_cam.position = _push_from_pos.lerp(_push_to_pos, k)
	_cam.size = lerpf(_push_from_size, _push_to_size, k)


func _start_game() -> void:
	if _starting or not _intro_done or _modal.visible or _in_chapter:
		return
	_starting = true
	_enter_freeze_hold = false
	_btn_settings.release_focus()
	# 关掉悬停高亮与所有桌面互动，镜头回正，电视确保处于开机状态（待机时点空白也能正常花屏）
	_reset_interactions()
	_look = Vector2.ZERO
	_look_now = Vector2.ZERO
	_cam.position = _cam_home_pos
	_cam.size = _cam_home_size
	_tv_show.set_power(true, false)
	# 设置按钮淡出
	_fade_title_ui(false)

	# 0) 直接取已预加载好的内容；后台线程还没读完就等它读完（只等真正的加载时间，没有多余空等）
	var scene := _ensure_content_loaded()

	# 1) 花屏（固定 0.38s）：电视乱跳
	_enter_stage = "glitch"
	_glitching = true
	_tv_show.force("glitch", 0.0, true)   # 电视节目.gd 内会播 tv_glitch 并压低雪花底噪
	_snd.stop_music(0.55)                # 主界面配乐在花屏噪声里淡出
	await get_tree().create_timer(ENTER_GLITCH_TIME).timeout
	if _arg_enter_freeze == "glitch":
		return   # 调试定格：花屏

	# 2) r16：去掉「黑屏 0.22s」过渡——花屏结束后电视保持花屏，相机直接推向花屏（1.15s，非线性三次缓入缓出）
	_glitching = false
	_cam.position = _cam_home_pos
	_cam.size = _cam_home_size
	_snd.play_sfx("enter_riser")         # 上升气流 + 低频蓄势；1.15 s 后的落地暖咚正好接试玩场淡开
	var tgt := _push_target()
	_push_from_pos = _cam_home_pos
	_push_from_size = _cam_home_size
	_push_to_pos = Vector3(tgt.pos)
	_push_to_size = float(tgt.size)
	_push_t = 0.0
	_enter_stage = "push"
	while _push_t < 1.0:
		if _arg_enter_freeze == "push" and _push_t >= PUSH_FREEZE_T:
			_apply_push(_ease_in_out_cubic(PUSH_FREEZE_T))
			_enter_freeze_hold = true
			return   # 调试定格：推镜中段
		await get_tree().process_frame
	_apply_push(1.0)

	# 4) 演出遮罩保持全黑盖住切换瞬间，再缓慢出淡开（0.35s）露出 3D 试玩场
	_enter_stage = "reveal"
	await _reveal_content(scene)
	_starting = false
	_enter_stage = ""
	_hint_wait = HINT_FIRST
	_hint_hold = 0.0


func _fade_title_ui(show_ui: bool) -> void:
	# 标题界面的附属元素（设置按钮 / 浮尘）随进入演出淡出，回到书桌时淡回
	if _ui_tween != null and _ui_tween.is_valid():
		_ui_tween.kill()
	_ui_tween = create_tween()
	_ui_tween.set_parallel(true)
	if show_ui:
		_ui_tween.tween_property(_btn_settings, "modulate:a", 1.0, 0.30)
		if _particles != null:
			_ui_tween.tween_property(_particles, "modulate:a", 1.0, 0.50)
	else:
		_ui_tween.tween_property(_btn_settings, "modulate:a", 0.0, 0.25)
		if _particles != null:
			_ui_tween.tween_property(_particles, "modulate:a", 0.0, 0.45).set_delay(0.55)


func _set_title_layers_visible(v: bool) -> void:
	# 3D 试玩场用根视口的 3D 世界渲染；标题界面的 2D 叠层（电视画面/暗角/浮尘/设置按钮等）必须整体藏起来，
	# 只留最上面的 演出遮罩 做淡入淡出
	for ln in _title_layers:
		if ln != null:
			ln.visible = v


func _reveal_content(scene: PackedScene = null) -> void:
	if scene == null:
		scene = _ensure_content_loaded()
	if scene == null or not scene.can_instantiate():
		push_error("[启动页] 内容场景无法加载：" + CONTENT_SCENE_PATH)
		_cam.position = _cam_home_pos
		_cam_home_size = _cam_fit_size()
		_cam.size = _cam_home_size
		_fade.modulate = Color(1, 1, 1, 0)
		_tv_show.restart()
		_snd.play_music("title", 0.8)
		_fade_title_ui(true)
		_in_chapter = false
		return
	# 遮罩先保持全不透明（黑屏正好铺满视口）→ 换层 → 实例化试玩场 → 遮罩缓出淡开露出试玩场
	_fade.modulate = Color(1, 1, 1, 1)
	_fade_title_ui(true)
	_set_title_layers_visible(false)
	var inst: Variant = scene.instantiate()
	inst.name = "内容层"
	add_child(inst)
	move_child(inst, _fade.get_index())   # 压在 演出遮罩 之下
	ProgressCache.record_entry(CONTENT_ID)
	inst.connect("back_requested", _return_to_title)
	_content = inst
	_in_chapter = true
	if _content_tween != null and _content_tween.is_valid():
		_content_tween.kill()
	_content_tween = create_tween()
	_content_tween.tween_property(_fade, "modulate:a", 0.0, ENTER_REVEAL_TIME).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	await _content_tween.finished
	_fade.modulate = Color(1, 1, 1, 0)
	_content_tween = null


func _return_to_title() -> void:
	if _starting or not _in_chapter:
		return
	_starting = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	# 先把 演出遮罩 淡到纯黑（盖住 3D 画面），再释放试玩场、换回书桌
	var tw := create_tween()
	tw.tween_property(_fade, "modulate:a", 1.0, 0.24).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
	await tw.finished
	if _content != null:
		_content.queue_free()
		_content = null
	_in_chapter = false
	# 试玩场 Esc → 设置里可能改过全屏 / 分辨率：回到书桌时重新读一遍 user://settings.cfg
	if _persist_enabled:
		_load_settings()
		_refresh_buttons()

	# 恢复标题界面层；电视重播开机动画，遮罩淡开（相机直接复位到书桌原位）
	_set_title_layers_visible(true)
	_fade_title_ui(true)
	_tv_show.restart()                   # 电视开机动画 + tv_boot
	_snd.play_music("title", 1.0)        # 配乐「桌边」淡回（试玩场在 _exit_tree 里已 leave_field）
	_reset_interactions()
	_hover_dismissed = false
	_hover_idle_t = 0.0
	_hover_lost_t = 0.0
	_hover_anchor_pos = get_local_mouse_position()
	_glitching = false
	_enter_stage = ""
	_enter_freeze_hold = false
	_push_t = 0.0
	_cam.position = _cam_home_pos
	_cam_home_size = _cam_fit_size()
	_cam.size = _cam_home_size
	var ft := create_tween()
	ft.tween_property(_fade, "modulate:a", 0.0, 0.32).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	await ft.finished
	_fade.modulate = Color(1, 1, 1, 0)
	_hint_wait = HINT_FIRST
	_hint_hold = 0.0
	_hint_alpha = 0.0
	_hint_target = 0.0
	_hint_text_idx = -1
	if _hint_text != null:
		_hint_text.text = HINT_TEXTS[0]
	_apply_hint()
	_refresh_hit_rects()
	_starting = false


# =====================================================================
# 设置面板
# =====================================================================
func _open_settings() -> void:
	if _modal.visible or _starting or _in_chapter or not _intro_done:
		return
	_init_armed = false
	_init_done_flash = false
	_init_timer = 0.0
	_clear_hover()
	_close_weather_panel()
	_modal.visible = true
	_modal.modulate = Color(1, 1, 1, 0)
	_snd.play_sfx("ui_open")
	_relayout()
	_panel.pivot_offset = _panel.size * 0.5
	_panel.scale = _panel_scale * 0.94
	_refresh_buttons()
	var tw := create_tween()
	tw.set_parallel(true)
	tw.tween_property(_modal, "modulate:a", 1.0, 0.16)
	tw.tween_property(_panel, "scale", _panel_scale, 0.22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_fs_btn.grab_focus.call_deferred()


func _close_settings() -> void:
	if not _modal.visible:
		return
	_modal.visible = false
	_init_armed = false
	_init_done_flash = false
	_init_timer = 0.0
	_refresh_buttons()
	_snd.play_sfx("ui_close")
	if _intro_done and not _in_chapter:
		_btn_settings.grab_focus()


func _on_exit_pressed() -> void:
	if _starting:
		return
	_starting = true
	_modal.visible = false
	_snd.play_sfx("ui_close")
	var tw := create_tween()
	tw.tween_property(_fade, "modulate:a", 1.0, 0.35).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
	await tw.finished
	get_tree().quit()


# =====================================================================
# 桌面互动（v3）：悬停命中 3D 物件 → 浮层角标/提示；点击 / 右键 / 滚轮 → 电视与桌面小物动效
# =====================================================================
func _setup_interactions() -> void:
	if _overlay == null:
		push_warning("[启动页] 缺少「互动浮层」，桌面互动不可用")
	if _knob_l != null:
		_knob_l_home = _knob_l.rotation
	if _knob_r != null:
		_knob_r_home = _knob_r.rotation
	# r16：旧的平面「电源灯」「铭条」「铭牌」贴片已在 _setup_scene_3d_r16 里隐藏；这里改用 3D 电源按钮的材质
	_led_mat = null

	# 可动小物的基准变换；每次点击前全部复位，避免连点叠加变形
	_reg_prop("milk", [SCENE + "/草莓牛奶"])
	_reg_prop("pencil", [SCENE + "/铅笔"])
	_reg_prop("pot", [SCENE + "/小盆栽", SCENE + "/小盆栽/花", SCENE + "/小盆栽/花心"])
	_reg_prop("book", [
		SCENE + "/书堆", SCENE + "/书堆/书_蓝_封", SCENE + "/书堆/书_蓝_页",
		SCENE + "/书堆/书_粉_封", SCENE + "/书堆/书_粉_页", SCENE + "/书堆/书_米_封", SCENE + "/书堆/书_米_页",
	])
	_reg_prop("mug", [SCENE + "/马克杯"])
	_reg_prop("paper", [SCENE + "/稿纸堆", SCENE + "/稿纸堆/纸_3", SCENE + "/稿纸堆/纸_4", SCENE + "/稿纸堆/顶页"])
	_reg_prop("cup", [SCENE + "/笔筒", SCENE + "/笔筒/铅笔_玫", SCENE + "/笔筒/铅笔_黄", SCENE + "/笔筒/铅笔_绿"])
	for i in 3:
		# 抽屉只登记抽屉本体：拉出后整只抽屉（含托盘里的东西）一起滑出来
		_reg_prop("drawer_%d" % (i + 1), [DESK + "/抽屉_%d" % (i + 1)])
		_drawer_open["drawer_%d" % (i + 1)] = false
		_drawer_home["drawer_%d" % (i + 1)] = (_prop_home["drawer_%d" % (i + 1)][0] as Dictionary)["pos"]
	_reg_prop("trash_bin", [SCENE + "/垃圾桶"])
	_reg_prop("antenna", [TV_SCENE + "/天线_左", TV_SCENE + "/天线_右"])

	# 可以长按拿起来拖动的物件（基准位置另存一份，重置桌面时用）；r15：落地垃圾桶不再跟着在桌面上拖动
	_movable = {
		"milk": true, "pencil": true, "pot": true, "book": true, "mug": true,
		"paper": true, "cup": true,
	}
	for mid in _movable.keys():
		_prop_spawn[mid] = (_prop_home[mid][0] as Dictionary)["pos"]
	# 垃圾桶里的小东西：记录初始隐藏位置/朝向（倒出来时从这里抛出去）
	for tid in TRASH_IDS:
		var tn := get_node_or_null(SCENE + "/垃圾物品/" + String(TRASH_NODES[tid])) as Node3D
		if tn != null:
			_trash_land[tid] = {"pos": tn.position, "rot": tn.rotation, "scale": tn.scale}

	# 命中优先级：桌面小物（靠前的压住后景）→ 电视细分目标 → 电视机身 → 三个抽屉
	_add_target("milk", "草莓牛奶", "点一下 · 咕嘟咕嘟", Color("#E0476F"), "milk", [SCENE + "/草莓牛奶"], 5.0)
	_add_target("pencil", "铅笔", "点一下 · 转一圈", Color("#C99A2E"), "pencil", [SCENE + "/铅笔"], 8.0)
	_add_target("pot", "小盆栽", "戳一下 · 会开花", Color("#4E9670"), "pot", [SCENE + "/小盆栽"], 6.0)
	_add_target("book", "书堆", "点一下 · 抖一抖", Color("#C2427E"), "book", [SCENE + "/书堆"], 6.0)
	_add_target("mug", "马克杯", "点一下 · 冒热气", Color("#D9578E"), "mug", [SCENE + "/马克杯"], 6.0)
	_add_target("paper", "稿纸堆", "点一下 · 翻一页", Color("#B27A55"), "paper", [SCENE + "/稿纸堆"], 6.0)
	_add_target("cup", "笔筒", "摇一摇 · 啵！", Color("#5B86B3"), "cup", [SCENE + "/笔筒"], 5.0)
	# 垃圾桶与倒出来的小东西：排在电视 / 抽屉之前 —— 东西落在桌面靠前的位置，否则会被整排抽屉面板的大命中框抢走
	# （它们在桶里时是隐藏的，命中框为空，不影响其它物件）
	for tid in TRASH_IDS:
		var tnode := SCENE + "/垃圾物品/" + String(TRASH_NODES[tid])
		if tid.begins_with("trash_paper"):
			var pi := int(tid.substr(12)) - 1
			_add_target(tid, "纸团 %d" % (pi + 1), "点一下 · 展开看看写了什么", Color("#D9C7A0"), "unfold", [tnode], 8.0)
		elif tid == "trash_cap":
			_add_target(tid, "汽水瓶盖", "点一下 · 捡起来", Color("#E0B24C"), "pick", [tnode], 6.0)
		else:
			_add_target(tid, "半块橡皮", "点一下 · 捡起来", Color("#E48AA4"), "pick", [tnode], 6.0)
	_add_target("trash_bin", "垃圾桶", "倒一倒 · 看看里面有什么", Color("#5B86B3"), "trash", [SCENE + "/垃圾桶"], 5.0)
	_add_target("tv_antenna", "兔耳天线", "拨一下 · 调信号", Color("#C2427E"), "tv_antenna", [
		TV_SCENE + "/天线座", TV_SCENE + "/天线_左", TV_SCENE + "/天线_右",
	], 8.0)
	_add_target("tv_knob_l", "画面模式", "标准 → 暖光 → 冷调", Color("#C2427E"), "tv_picture", [TV_SCENE + "/旋钮_左"], 10.0, true)
	_add_target("tv_knob_r", "换台", "点一下下一台 · 右键上一台", Color("#C2427E"), "tv_next", [TV_SCENE + "/旋钮_右"], 10.0, true)
	_add_target("tv_power", "电视开关", "点一下：待机 / 开机", Color("#C2427E"), "tv_power", [
		TV_SCENE + "/3D电源按钮",
	], 8.0, true)
	_add_target("tv_screen", "换台", "左键下一台 · 右键上一台 · 滚轮也行", Color("#C2427E"), "tv_next", [TV_SCENE + "/屏幕"], 0.0)
	var tv_body_roots: Array[String] = [
		TV_SCENE + "/机身", TV_SCENE + "/顶盖", TV_SCENE + "/底饰条", TV_SCENE + "/前面板", TV_SCENE + "/屏幕框",
		TV_SCENE + "/屏幕", TV_SCENE + "/铭牌", TV_SCENE + "/旋钮面板", TV_SCENE + "/左脚", TV_SCENE + "/右脚",
	]
	for i in 5:
		tv_body_roots.append(TV_SCENE + "/喇叭槽_%d" % (i + 1))
	_add_target("tv_body", "换台", "左键下一台 · 右键上一台", Color("#C2427E"), "tv_next", tv_body_roots, 0.0)
	for i in 3:
		_add_target("drawer_%d" % (i + 1), "抽屉", "拉一下 · 看看里面", Color("#A56A4E"), "drawer", [
			DESK + "/抽屉_%d/面板组" % (i + 1),
		], 4.0)
	# r16：窗户 → 拉上 / 拉开窗帘（3D 布帘）；天气改为每次启动随机，不再有天气面板
	_add_target("window", "窗户", "点一下 · 拉上 / 拉开窗帘", Color("#7FA7C9"), "curtain", [
		SCENE + "/窗户/玻璃",
	], 4.0)
	_add_target("lamp", "台灯", "拉一下拉绳 · 开灯 / 关灯", Color("#E0A040"), "lamp", [
		SCENE + "/台灯/灯罩", SCENE + "/台灯/拉绳组",
	], 6.0, true)
	# r19：墙上挂钟 → 打开时间设置面板（改时间 / 跟随现实时间）
	_add_target("clock", "挂钟", "点一下 · 改时间 / 跟随现实时间", Color("#C2427E"), "clock", [
		SCENE + "/挂钟",
	], 4.0)
	_interact_inited = true


func _reg_prop(id: String, paths: Array) -> void:
	var arr: Array = []
	var homes: Array = []
	for p in paths:
		var n := get_node_or_null(String(p)) as Node3D
		if n == null:
			push_warning("[启动页] 互动节点缺失：" + String(p))
			continue
		arr.append(n)
		homes.append({"pos": n.position, "rot": n.rotation, "scale": n.scale})
	_prop_nodes[id] = arr
	_prop_home[id] = homes
	_prop_tweens[id] = []


func _collect_meshes(node: Node, out: Array) -> void:
	if node is MeshInstance3D:
		out.append(node)
	for ch in node.get_children():
		_collect_meshes(ch, out)


func _add_target(id: String, label: String, sub: String, accent: Color, action: String, roots: Array, pad: float, side_right: bool = false) -> void:
	var meshes: Array = []
	for rp in roots:
		var n := get_node_or_null(String(rp))
		if n == null:
			push_warning("[启动页] 命中节点缺失：" + String(rp))
			continue
		_collect_meshes(n, meshes)
	_target_defs[id] = {"label": label, "sub": sub, "accent": accent, "action": action, "pad": pad, "side_right": side_right}
	_hit_meshes[id] = meshes
	_target_order.append(id)


func _interact_ready() -> bool:
	return _interact_inited and _cam != null and is_instance_valid(_cam)


func _can_interact() -> bool:
	return _interact_ready() and _intro_done and not _starting and not _modal.visible and not _in_chapter and not _weather_open and not _paper_open and not _clock_open


func _refresh_hit_rects() -> void:
	if not _interact_ready():
		return
	for id in _target_order:
		_hit_rects[id] = _rect_for_target(id)
		if id == _hover_id:
			_hover_rect = _hit_rects[id]


func _rect_for_target(id: String) -> Rect2:
	var meshes: Array = _hit_meshes.get(id, [])
	if meshes.is_empty():
		return Rect2()
	var x0 := 1.0e9
	var y0 := 1.0e9
	var x1 := -1.0e9
	var y1 := -1.0e9
	var any := false
	for m in meshes:
		var mi := m as MeshInstance3D
		if mi == null or not is_instance_valid(mi) or not mi.is_visible_in_tree():
			continue
		var ab := mi.get_aabb()
		var xf := mi.global_transform
		for ci in 8:
			var wp: Vector3 = xf * ab.get_endpoint(ci)
			var sp: Vector2 = _cam.unproject_position(wp)
			if not is_finite(sp.x) or not is_finite(sp.y):
				continue
			x0 = minf(x0, sp.x)
			y0 = minf(y0, sp.y)
			x1 = maxf(x1, sp.x)
			y1 = maxf(y1, sp.y)
			any = true
	if not any:
		return Rect2()
	var pad := float((_target_defs[id] as Dictionary).get("pad", 0.0))
	return Rect2(x0 - pad, y0 - pad, (x1 - x0) + pad * 2.0, (y1 - y0) + pad * 2.0)


func _hit_test(pos: Vector2) -> String:
	if not _interact_ready():
		return ""
	# 提示条浮在抽屉前面且不接收鼠标：点到提示条时按「点空白处」处理（直接开始），不要误触抽屉
	if _hint != null and _hint.visible and _hint.modulate.a > 0.25 and _hint.get_global_rect().has_point(pos):
		return ""
	if _hit_rects.size() != _target_order.size():
		_refresh_hit_rects()
	for id in _target_order:
		var r: Rect2 = _hit_rects.get(id, Rect2())
		if r.size.x > 0.0 and r.has_point(pos):
			return id
	return ""


func _hover_info(id: String) -> Dictionary:
	var d: Dictionary = _target_defs[id]
	var label := String(d.get("label", ""))
	var sub := String(d.get("sub", ""))
	var accent: Color = d.get("accent", Color("#C2427E"))
	var action := String(d.get("action", ""))
	var side_right: bool = bool(d.get("side_right", false))
	if not _tv_show.is_powered():
		if action == "tv_next":
			label = "打开电视"
			sub = "点一下开机 · 开机后可换台"
		elif action == "tv_picture":
			sub = "先开电视，再调画面"
	# v4：抽屉 / 垃圾桶 / 窗户 的提示随状态变化
	if action == "drawer" and bool(_drawer_open.get(id, false)):
		label = "抽屉 · 开着"
		sub = "再点一下 · 推回去"
	elif action == "trash":
		if _trash_open:
			label = "垃圾桶 · 空啦"
			sub = "再点一下 · 把东西收回去" if _trash_gone.size() < TRASH_IDS.size() else "东西都被你捡走了，再点一下收桶"
		else:
			label = "垃圾桶"
			sub = "点一下 · 把里面的东西倒出来"
	elif action == "curtain":
		# r19：窗户标签带上当前天气名 + 现实时刻 + 窗帘状态；副标题提示下一次点击变到哪一档
		var wname2 := _weather_id
		if _weather_show != null and is_instance_valid(_weather_show):
			var meta2: Dictionary = _weather_show.call("current_meta") as Dictionary
			wname2 = String(meta2.get("name", _weather_id))
		var rtm2 := _weather_clock_meta()
		var ph2 := String(rtm2.get("phase", ""))
		var clk2 := String(rtm2.get("clock", ""))
		var cstate_txt := ""
		var cnext_txt := "点一下 · 拉到一半"
		if _curtain_state == CURTAIN_STATE_HALF:
			cstate_txt = " · 半拉帘"
			cnext_txt = "点一下 · 全部拉上"
		elif _curtain_state == CURTAIN_STATE_CLOSED:
			cstate_txt = " · 已拉上"
			cnext_txt = "点一下 · 拉开窗帘"
		label = "窗户 · " + wname2 + cstate_txt
		var now2 := ("此刻 %s %s · " % [ph2, clk2]) if (ph2 != "" and clk2 != "") else ""
		sub = now2 + cnext_txt
	elif action == "clock":
		# r19：挂钟悬停 —— 显示当前时刻 + 是否跟随现实时间
		var rtm3 := _weather_clock_meta()
		var clk3 := String(rtm3.get("clock", ""))
		label = "挂钟" + ((" · " + clk3) if clk3 != "" else "")
		sub = "跟随现实时间 · 点一下改时间" if _clock_following_real() else "手动时间 · 点一下改时间 / 跟随现实"
	return {"label": label, "sub": sub, "accent": accent, "side_right": side_right}


func _clear_hover() -> void:
	_hover_id = ""
	_hover_rect = Rect2()
	_hover_info_key = ""
	_hover_idle_t = 0.0
	_hover_lost_t = 0.0
	if _overlay != null and _overlay.has_method("clear_hover"):
		_overlay.call("clear_hover")
	mouse_default_cursor_shape = Control.CURSOR_ARROW


## r16：悬停标签自动收起的开关（截图 / 自检 / --hover 调试时保持旧行为，不自动收）
func _hover_auto_enabled() -> bool:
	return _arg_capture == "" and not _arg_selftest and not _arg_hover_hold and _arg_hover == "" and _arg_poke == ""


## r16：悬停标签自动收起（对照 Unity HoverOverlay）——
## · 鼠标移动 > 3px：重新命中并重置计时；
## · 鼠标停着不动：持续校验命中，离开命中区 > 0.6s 收起；
## · 停在物件上不动 > 2.2s 自动淡出；之后必须再移动 > 3px 才会重新出现；
## · 鼠标移出窗口视作离开；窗口失焦由 _notification 立即收起。
func _tick_hover_auto(delta: float) -> void:
	var mp := get_local_mouse_position()
	_mouse_pos = mp
	var vs := get_viewport_rect().size
	var inside := mp.x >= 0.0 and mp.y >= 0.0 and mp.x <= vs.x and mp.y <= vs.y
	if not inside:
		if _pointer_inside:
			_pointer_inside = false
			_hover_dismissed = false
			_clear_hover()
			if _overlay != null and _overlay.has_method("clear_hover_now"):
				_overlay.call("clear_hover_now")
		_hover_anchor_pos = mp
		return
	_pointer_inside = true
	if _hover_dismissed:
		if mp.distance_squared_to(_hover_dismiss_pos) >= HOVER_MOVE_EPS * HOVER_MOVE_EPS:
			_hover_dismissed = false
			_hover_anchor_pos = mp
			_update_hover(mp)
			if _hover_id != "":
				_hover_idle_t = 0.0
				_hover_lost_t = 0.0
		return
	if mp.distance_squared_to(_hover_anchor_pos) >= HOVER_MOVE_EPS * HOVER_MOVE_EPS:
		_hover_anchor_pos = mp
		_update_hover(mp)
		if _hover_id != "":
			_hover_idle_t = 0.0
			_hover_lost_t = 0.0
		return
	if _hover_id == "":
		return
	var hr: Rect2 = _hit_rects.get(_hover_id, Rect2())
	var still_on := hr.size.x > 0.0 and hr.has_point(mp)
	if (not still_on) or _btn_settings != null and _btn_settings.visible and _btn_settings.get_global_rect().has_point(mp):
		_hover_lost_t += delta
		if _hover_lost_t >= HOVER_LOST_GRACE:
			_clear_hover()
	else:
		_hover_lost_t = 0.0
		_hover_idle_t += delta
		if _hover_idle_t >= HOVER_IDLE_HIDE:
			_hover_dismissed = true
			_hover_dismiss_pos = mp
			_clear_hover()


func _notification(what: int) -> void:
	# r16：窗口失焦（切到别的程序）→ 立刻收起悬停标签，不等 0.18s 淡出
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_WM_WINDOW_FOCUS_OUT:
		_hover_dismissed = false
		if _hover_id != "":
			_clear_hover()
		if _overlay != null and _overlay.has_method("clear_hover_now"):
			_overlay.call("clear_hover_now")


func _refresh_debug_hover() -> void:
	if _hover_id == "" or not _hit_rects.has(_hover_id):
		return
	_hover_rect = _hit_rects[_hover_id]
	var info := _hover_info(_hover_id)
	_hover_info_key = String(info.label) + "|" + String(info.sub)
	if _overlay != null:
		_overlay.call("set_hover", _hover_rect, info.label, info.sub, info.accent, bool(info.get("side_right", false)))


func _update_hover(pos: Vector2) -> void:
	if not _can_interact():
		if _hover_id != "":
			_clear_hover()
		return
	var id := _hit_test(pos)
	if _btn_settings != null and _btn_settings.visible and _btn_settings.get_global_rect().has_point(pos):
		id = ""
	if id == "":
		if _hover_id != "":
			_clear_hover()
		elif mouse_default_cursor_shape != Control.CURSOR_ARROW:
			mouse_default_cursor_shape = Control.CURSOR_ARROW
		return
	_hover_id = id
	_hover_rect = _hit_rects.get(id, Rect2())
	var info := _hover_info(id)
	_hover_info_key = String(info.label) + "|" + String(info.sub)
	if _overlay != null:
		_overlay.call("set_hover", _hover_rect, info.label, info.sub, info.accent, bool(info.get("side_right", false)))
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND


func _is_tv_channel_target(id: String) -> bool:
	return id != "" and _target_defs.has(id) and String((_target_defs[id] as Dictionary).get("action", "")) == "tv_next"


func _trigger_target(id: String, screen_pos: Vector2 = Vector2.ZERO) -> void:
	if not _target_defs.has(id):
		return
	var action := String((_target_defs[id] as Dictionary).get("action", ""))
	match action:
		"tv_next":
			_trigger_tv_channel(1, screen_pos)
		"tv_picture":
			_trigger_tv_picture(screen_pos)
		"tv_power":
			_trigger_tv_power(screen_pos)
		"tv_antenna":
			_trigger_antenna(screen_pos)
		"milk":
			_fx_milk(screen_pos)
		"mug":
			_fx_mug(screen_pos)
		"paper":
			_fx_paper(screen_pos)
		"cup":
			_fx_cup(screen_pos)
		"book":
			_fx_book(screen_pos)
		"pencil":
			_fx_pencil(screen_pos)
		"pot":
			_fx_pot(screen_pos)
		"drawer":
			_fx_drawer(id, screen_pos)
		"trash":
			_trash_click(screen_pos)
		"unfold":
			_unfold_paper(id, screen_pos)
		"pick":
			_pick_trash(id, screen_pos)
		"curtain":
			_cycle_curtain()
		"lamp":
			_trigger_lamp(screen_pos)
		"clock":
			_open_clock_panel(screen_pos)
	if _arg_hover_hold and _hover_id == id:
		_refresh_debug_hover()
	elif _hover_id == id and _can_interact():
		_update_hover(_mouse_pos)
		# r16：点完物品后标签只再停约 0.9 秒就自动淡出（鼠标再明显移动才会重新出现）
		if _hover_id != "":
			_hover_idle_t = HOVER_IDLE_HIDE - HOVER_CLICK_LINGER
			_hover_lost_t = 0.0
			_hover_anchor_pos = _mouse_pos
			_hover_dismissed = false


func _mk_fx_tween() -> Tween:
	var tw := create_tween()
	_fx_tweens.append(tw)
	return tw


func _kill_fx_tweens() -> void:
	for tw in _fx_tweens:
		if tw != null and tw.is_valid():
			tw.kill()
	_fx_tweens.clear()
	_screen_tween = null


func _mk_tween(id: String) -> Tween:
	var tw := create_tween()
	var tlist: Array = _prop_tweens.get(id, [])
	tlist.append(tw)
	_prop_tweens[id] = tlist
	return tw


func _hprop(id: String, idx: int, key: String) -> Variant:
	return ((_prop_home[id] as Array)[idx] as Dictionary)[key]


func _pnode(rel_path: String) -> Node3D:
	return get_node_or_null(SCENE + "/" + rel_path) as Node3D


func _reset_prop_nodes(id: String) -> void:
	var nodes: Array = _prop_nodes.get(id, [])
	var homes: Array = _prop_home.get(id, [])
	for i in nodes.size():
		var n := nodes[i] as Node3D
		if n == null or not is_instance_valid(n):
			continue
		var h: Dictionary = homes[i]
		n.position = h["pos"]
		n.rotation = h["rot"]
		n.scale = h["scale"]


func _clear_prop(id: String) -> void:
	var tlist: Array = _prop_tweens.get(id, [])
	for tw in tlist:
		if tw != null and tw.is_valid():
			tw.kill()
	tlist.clear()
	_prop_tweens[id] = tlist
	_reset_prop_nodes(id)


func _reset_interactions() -> void:
	## 进入 / 返回 / 自检后：清空浮层、停止所有物件与旋钮补间、恢复基准姿态与画面模式
	_clear_hover()
	for id in _prop_tweens.keys():
		_clear_prop(String(id))
	_kill_fx_tweens()
	if _knob_l != null:
		_knob_l.rotation = _knob_l_home
	if _knob_r != null:
		_knob_r.rotation = _knob_r_home
	if _screen != null:
		_screen.scale = Vector3.ONE
	_tv_knob_l_steps = 0
	_tv_knob_r_steps = 0
	_tv_pic_mode = 0
	_tv_flash = 0.0
	_look = Vector2.ZERO
	_look_now = Vector2.ZERO
	_has_mouse_motion = false
	_mouse_move_acc = 0.0
	_hover_dismissed = false
	_hover_idle_t = 0.0
	_hover_lost_t = 0.0
	if _overlay != null and _overlay.has_method("clear_all"):
		_overlay.call("clear_all")
	# v4：收起长按 / 拖动、抽屉、相机聚焦、垃圾桶、纸张与天气面板
	_cancel_press()
	_dragging_id = ""
	mouse_default_cursor_shape = Control.CURSOR_ARROW
	_reset_drawers_instant()
	_trash_reset_instant()
	_paper_origin_tid = ""
	_paper_open = false
	if _paper_layer != null and is_instance_valid(_paper_layer) and _paper_layer.has_method("close_instant"):
		_paper_layer.call("close_instant")
	_close_weather_panel()
	_close_clock_panel(true)


func _next_callout(id: String, texts: Array) -> String:
	var i := int(_callout_idx.get(id, -1)) + 1
	i = i % texts.size()
	_callout_idx[id] = i
	return String(texts[i])


func _say(target_id: String, click_pos: Vector2, text: String, accent: Color, burst_amount: int = 10) -> void:
	if _overlay == null:
		return
	var r: Rect2 = _hit_rects.get(target_id, Rect2())
	var anchor := Vector2(r.get_center().x, r.position.y) if r.size.x > 0.0 else click_pos
	_overlay.call("callout", anchor, text, accent)
	if burst_amount > 0:
		_overlay.call("burst", click_pos, accent, burst_amount, 1.0)


# ---- 电视：换台 / 画面模式 / 待机 / 天线 ----
func _trigger_tv_channel(dir: int, click_pos: Vector2 = Vector2.ZERO) -> void:
	## screen_pos 为空（键盘 ←→）时，把粒子迸发位置放在右旋钮中心
	_switch_tv_channel(dir, click_pos)


func _switch_tv_channel(dir: int, click_pos: Vector2 = Vector2.ZERO) -> void:
	if not _tv_show.is_powered():
		_set_tv_power(true, click_pos)
		return
	var ch: Dictionary = _tv_show.switch_channel(dir)
	if ch.is_empty():
		return
	_tv_knob_r_steps += dir
	if _knob_r != null:
		var target_rot := _knob_r_home
		target_rot.z = _knob_r_home.z - float(_tv_knob_r_steps) * PI / 3.0
		var kt := _mk_fx_tween()
		kt.tween_property(_knob_r, "rotation", target_rot, 0.28).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	if _screen != null:
		if _screen_tween != null and _screen_tween.is_valid():
			_screen_tween.kill()
		_screen.scale = Vector3.ONE
		_screen_tween = _mk_fx_tween()
		_screen_tween.tween_property(_screen, "scale", Vector3(1.032, 1.026, 1.0), 0.08).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
		_screen_tween.tween_property(_screen, "scale", Vector3.ONE, 0.26).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_tv_flash = 0.38
	if _overlay != null:
		var p := click_pos
		if p.length_squared() < 0.01:
			p = (_hit_rects.get("tv_knob_r", Rect2()) as Rect2).get_center()
		_overlay.call("burst", p, Color("#C2427E"), 10, 0.9)


func _trigger_tv_power(click_pos: Vector2 = Vector2.ZERO) -> void:
	_set_tv_power(not _tv_show.is_powered(), click_pos)


func _set_tv_power(on: bool, click_pos: Vector2 = Vector2.ZERO) -> void:
	_snd.play_sfx("tv_knob")             # 电源键「嗒」；开关机长音由 电视节目.gd 播（tv_boot / tv_off）
	_tv_show.set_power(on, true)
	_tv_flash = 0.24 if on else 0.0
	var p := click_pos
	if p.length_squared() < 0.01:
		p = (_hit_rects.get("tv_power", Rect2()) as Rect2).get_center()
	if _overlay != null:
		_overlay.call("burst", p, Color("#FF7FB0") if on else Color("#7C6B85"), 9, 0.9)
	_say("tv_power", p, "开机！" if on else "待机", Color("#C2427E") if on else Color("#6A5E76"), 0)


func _trigger_tv_picture(click_pos: Vector2 = Vector2.ZERO) -> void:
	if not _tv_show.is_powered():
		_set_tv_power(true, click_pos)
		return
	_tv_pic_mode = (_tv_pic_mode + 1) % PIC_TINTS.size()
	_tv_knob_l_steps += 1
	_snd.play_sfx("tv_knob")
	if _knob_l != null:
		var target_rot := _knob_l_home
		target_rot.z = _knob_l_home.z - float(_tv_knob_l_steps) * PI / 2.0
		var kt := _mk_fx_tween()
		kt.tween_property(_knob_l, "rotation", target_rot, 0.24).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_tv_flash = 0.16
	_say("tv_knob_l", click_pos, "画面 · " + PIC_NAMES[_tv_pic_mode], Color("#C2427E"), 8)


func _trigger_antenna(click_pos: Vector2 = Vector2.ZERO) -> void:
	_clear_prop("antenna")
	var arr: Array = _prop_nodes.get("antenna", [])
	var signs := [1.0, -1.0]
	for i in arr.size():
		var n := arr[i] as Node3D
		if n == null:
			continue
		var hr: Vector3 = _hprop("antenna", i, "rot")
		var tw := _mk_tween("antenna")
		tw.tween_property(n, "rotation", hr + Vector3(0.0, 0.0, signs[i] * 0.32), 0.08).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		tw.tween_property(n, "rotation", hr - Vector3(0.0, 0.0, signs[i] * 0.20), 0.11).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
		tw.tween_property(n, "rotation", hr + Vector3(0.0, 0.0, signs[i] * 0.08), 0.12).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
		tw.tween_property(n, "rotation", hr, 0.20).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	if _tv_show.is_powered():
		_tv_show.signal_burst(0.42)       # 内部会播 tv_signal 并让雪花摇摆
		_tv_flash = 0.24
		_say("tv_antenna", click_pos, _next_callout("antenna", ["沙沙——信号+1", "有了有了！", "再拨一下试试"]), Color("#C2427E"), 10)
	else:
		_snd.play_sfx("tv_knob", 0.86, -4.0)   # 待机时只有天线根部的轻响
		_say("tv_antenna", click_pos, "晃了晃", Color("#6A5E76"), 6)


# ---- 桌面小物 ----
func _fx_milk(click_pos: Vector2) -> void:
	_clear_prop("milk")
	var n := _pnode("草莓牛奶")
	if n == null:
		return
	_snd.play_sfx("fx_milk")
	var hp: Vector3 = _hprop("milk", 0, "pos")
	var hr: Vector3 = _hprop("milk", 0, "rot")
	var hs: Vector3 = _hprop("milk", 0, "scale")
	var ty := _mk_tween("milk")
	ty.tween_property(n, "position", hp + Vector3(0.0, 0.42, 0.02), 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	ty.tween_property(n, "position", hp, 0.34).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
	var tr := _mk_tween("milk")
	tr.tween_property(n, "rotation", hr + Vector3(0.10, 0.62, -0.22), 0.16).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tr.tween_property(n, "rotation", hr, 0.34).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	var ts := _mk_tween("milk")
	ts.tween_property(n, "scale", Vector3(hs.x * 1.12, hs.y * 0.84, hs.z * 1.12), 0.06)
	ts.tween_property(n, "scale", hs, 0.28).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
	_say("milk", click_pos, _next_callout("milk", ["咕嘟咕嘟！", "草莓牛奶！", "再喝一口"]), Color("#E0476F"), 12)


func _fx_mug(click_pos: Vector2) -> void:
	_clear_prop("mug")
	var n := _pnode("马克杯")
	if n == null:
		return
	_snd.play_sfx("fx_mug")
	var hp: Vector3 = _hprop("mug", 0, "pos")
	var hr: Vector3 = _hprop("mug", 0, "rot")
	var hs: Vector3 = _hprop("mug", 0, "scale")
	var ty := _mk_tween("mug")
	ty.tween_property(n, "position", hp + Vector3(0.0, 0.19, 0.0), 0.11).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	ty.tween_property(n, "position", hp, 0.30).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
	var tr := _mk_tween("mug")
	tr.tween_property(n, "rotation", hr + Vector3(0.08, 0.14, -0.26), 0.11).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tr.tween_property(n, "rotation", hr, 0.32).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	var ts := _mk_tween("mug")
	ts.tween_property(n, "scale", Vector3(hs.x * 1.07, hs.y * 0.90, hs.z * 1.07), 0.05)
	ts.tween_property(n, "scale", hs, 0.28).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
	if _steam != null and _steam.has_method("burst"):
		_steam.call("burst")
	_say("mug", click_pos, _next_callout("mug", ["呼——暖乎乎的", "小心烫！", "再来一口热茶"]), Color("#D9578E"), 11)


func _fx_paper(click_pos: Vector2) -> void:
	_clear_prop("paper")
	var root := _pnode("稿纸堆")
	var p3 := _pnode("稿纸堆/纸_3")
	var p4 := _pnode("稿纸堆/纸_4")
	var top := _pnode("稿纸堆/顶页")
	if root == null or p3 == null or p4 == null or top == null:
		return
	_snd.play_sfx("fx_paper")
	var hr0: Vector3 = _hprop("paper", 0, "rot")
	var twr := _mk_tween("paper")
	twr.tween_property(root, "rotation", hr0 + Vector3(0.0, 0.0, deg_to_rad(-3.2)), 0.10).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	twr.tween_property(root, "rotation", hr0, 0.32).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	# 顶页（纸_4 + 顶页格线）一起掀起、侧翻，再落回
	for idx in [2, 3]:
		var n: Node3D = p4 if int(idx) == 2 else top
		var hp: Vector3 = _hprop("paper", int(idx), "pos")
		var hr: Vector3 = _hprop("paper", int(idx), "rot")
		var tp := _mk_tween("paper")
		tp.tween_interval(0.02)
		tp.tween_property(n, "position", hp + Vector3(0.02, 0.24, 0.05), 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		tp.tween_property(n, "position", hp, 0.32).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
		var tr := _mk_tween("paper")
		tr.tween_interval(0.02)
		tr.tween_property(n, "rotation", hr + Vector3(deg_to_rad(-34.0), deg_to_rad(22.0), deg_to_rad(3.0)), 0.16).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
		tr.tween_property(n, "rotation", hr, 0.32).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	# 纸_3 探个头
	var hp3: Vector3 = _hprop("paper", 1, "pos")
	var hr3: Vector3 = _hprop("paper", 1, "rot")
	var tp3 := _mk_tween("paper")
	tp3.tween_interval(0.04)
	tp3.tween_property(p3, "position", hp3 + Vector3(-0.02, 0.10, -0.02), 0.14).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tp3.tween_property(p3, "position", hp3, 0.30).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
	var tr3 := _mk_tween("paper")
	tr3.tween_interval(0.04)
	tr3.tween_property(p3, "rotation", hr3 + Vector3(deg_to_rad(-8.0), deg_to_rad(-16.0), 0.0), 0.14).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tr3.tween_property(p3, "rotation", hr3, 0.30).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_say("paper", click_pos, _next_callout("paper", ["哗啦——翻一页", "下一页写着……", "再翻一张"]), Color("#B27A55"), 10)


func _fx_cup(click_pos: Vector2) -> void:
	_clear_prop("cup")
	var root := _pnode("笔筒")
	if root == null:
		return
	_snd.play_sfx("fx_cup")
	var hr0: Vector3 = _hprop("cup", 0, "rot")
	var twr := _mk_tween("cup")
	twr.tween_property(root, "rotation", hr0 + Vector3(0.02, 0.0, deg_to_rad(-6.0)), 0.08).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	twr.tween_property(root, "rotation", hr0 + Vector3(-0.01, 0.0, deg_to_rad(4.0)), 0.10).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	twr.tween_property(root, "rotation", hr0, 0.22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	var arr: Array = _prop_nodes.get("cup", [])
	var lifts := [0.26, 0.35, 0.20]
	var delays := [0.02, 0.06, 0.10]
	var tilts := [-0.22, 0.16, -0.12]
	for i in 3:
		if i + 1 >= arr.size():
			continue
		var n := arr[i + 1] as Node3D
		if n == null:
			continue
		var hp: Vector3 = _hprop("cup", i + 1, "pos")
		var hr: Vector3 = _hprop("cup", i + 1, "rot")
		var tp := _mk_tween("cup")
		tp.tween_interval(float(delays[i]))
		tp.tween_property(n, "position", hp + Vector3(0.0, float(lifts[i]), 0.0), 0.15).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		tp.tween_property(n, "position", hp, 0.30).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
		var tr := _mk_tween("cup")
		tr.tween_interval(float(delays[i]))
		tr.tween_property(n, "rotation", hr + Vector3(0.0, 0.0, float(tilts[i])), 0.15).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
		tr.tween_property(n, "rotation", hr, 0.30).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_say("cup", click_pos, _next_callout("cup", ["啵！三支铅笔", "跳、跳、跳！", "铅笔体操时间"]), Color("#5B86B3"), 12)


func _fx_book(click_pos: Vector2) -> void:
	_clear_prop("book")
	var root := _pnode("书堆")
	if root == null:
		return
	_snd.play_sfx("fx_book")
	var hr0: Vector3 = _hprop("book", 0, "rot")
	var twr := _mk_tween("book")
	twr.tween_property(root, "rotation", hr0 + Vector3(0.0, 0.0, deg_to_rad(2.4)), 0.08).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	twr.tween_property(root, "rotation", hr0, 0.30).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	var arr: Array = _prop_nodes.get("book", [])
	# [封 idx, 页 idx, 抬起高度, yaw 偏移, roll 偏移, 延迟]
	var groups := [
		[1, 2, 0.07, 0.10, 0.04, 0.00],
		[3, 4, 0.15, -0.16, -0.05, 0.05],
		[5, 6, 0.28, 0.26, 0.06, 0.10],
	]
	for g in groups:
		var delay := float(g[5])
		var lift := float(g[2])
		var dyaw := float(g[3])
		var droll := float(g[4])
		for k in 2:
			var idx := int(g[k])
			if idx >= arr.size():
				continue
			var n := arr[idx] as Node3D
			if n == null:
				continue
			var hp: Vector3 = _hprop("book", idx, "pos")
			var hr: Vector3 = _hprop("book", idx, "rot")
			var tp := _mk_tween("book")
			tp.tween_interval(delay)
			tp.tween_property(n, "position", hp + Vector3(0.0, lift, 0.0), 0.14).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
			tp.tween_property(n, "position", hp, 0.30).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
			var tr := _mk_tween("book")
			tr.tween_interval(delay)
			tr.tween_property(n, "rotation", hr + Vector3(0.0, dyaw, droll), 0.14).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
			tr.tween_property(n, "rotation", hr, 0.30).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_say("book", click_pos, _next_callout("book", ["咚、咚、咚", "书页抖了抖", "最上面是哪本？"]), Color("#C2427E"), 12)


func _fx_pencil(click_pos: Vector2) -> void:
	_clear_prop("pencil")
	var n := _pnode("铅笔")
	if n == null:
		return
	_snd.play_sfx("fx_pencil")
	var hp: Vector3 = _hprop("pencil", 0, "pos")
	var hr: Vector3 = _hprop("pencil", 0, "rot")
	var tp := _mk_tween("pencil")
	tp.tween_property(n, "position", hp + Vector3(0.0, 0.26, 0.02), 0.14).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tp.tween_property(n, "position", hp, 0.28).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
	var tr := _mk_tween("pencil")
	tr.tween_property(n, "rotation", hr + Vector3(TAU, 0.0, 0.0), 0.44).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	_say("pencil", click_pos, _next_callout("pencil", ["转一圈！", "翻个身", "铅笔杂技"]), Color("#C99A2E"), 10)


func _fx_pot(click_pos: Vector2) -> void:
	_clear_prop("pot")
	var root := _pnode("小盆栽")
	if root == null:
		return
	_snd.play_sfx("fx_pot")
	var hr0: Vector3 = _hprop("pot", 0, "rot")
	var hs0: Vector3 = _hprop("pot", 0, "scale")
	var ts := _mk_tween("pot")
	ts.tween_property(root, "scale", Vector3(hs0.x * 1.16, hs0.y * 0.80, hs0.z * 1.16), 0.07).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	ts.tween_property(root, "scale", Vector3(hs0.x * 0.90, hs0.y * 1.18, hs0.z * 0.90), 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	ts.tween_property(root, "scale", hs0, 0.38).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
	var tr := _mk_tween("pot")
	tr.tween_property(root, "rotation", hr0 + Vector3(0.0, 0.0, -0.10), 0.07).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tr.tween_property(root, "rotation", hr0 + Vector3(0.0, 0.0, 0.08), 0.11).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tr.tween_property(root, "rotation", hr0, 0.26).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	var arr: Array = _prop_nodes.get("pot", [])
	for idx in [1, 2]:
		if idx >= arr.size():
			continue
		var n := arr[idx] as Node3D
		if n == null:
			continue
		var hs: Vector3 = _hprop("pot", idx, "scale")
		var tf := _mk_tween("pot")
		tf.tween_interval(0.02)
		tf.tween_property(n, "scale", hs * 2.1, 0.20).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		tf.tween_interval(0.55)
		tf.tween_property(n, "scale", hs, 0.36).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	_say("pot", click_pos, _next_callout("pot", ["小花开啦！", "别戳，痒！", "再戳就长高啦"]), Color("#4E9670"), 12)


func _fx_drawer(id: String, click_pos: Vector2) -> void:
	_toggle_drawer(id, click_pos)


## 抽屉：点一下真的拉出来（整只抽屉带托盘和里面的东西一起滑出并前倾），再点一下推回去。
## 可以同时拉开多只；镜头会轻轻偏向最近拉开的那只。
func _toggle_drawer(id: String, click_pos: Vector2 = Vector2.ZERO) -> void:
	if not _drawer_home.has(id):
		return
	var darr: Array = _prop_nodes.get(id, [])
	if darr.is_empty() or not (darr[0] is Node3D):
		return
	var n := darr[0] as Node3D
	var base: Vector3 = _drawer_home[id]
	var opening := not bool(_drawer_open.get(id, false))
	_drawer_open[id] = opening
	# 只清掉这只抽屉自己的补间，其他抽屉不受影响
	var tl: Array = _prop_tweens.get(id, [])
	for tw in tl:
		if tw != null and tw.is_valid():
			tw.kill()
	tl.clear()
	_prop_tweens[id] = tl
	_snd.call("set_stage_prop_pos", "fx_drawer", n.global_position)
	_snd.play_sfx("fx_drawer")
	var tp := _mk_tween(id)
	var tr := _mk_tween(id)
	var say_pos := click_pos
	if say_pos == Vector2.ZERO:
		say_pos = _cam.unproject_position(n.global_position)
	if opening:
		var to_p := base + Vector3(0.0, 0.035, DRAWER_SLIDE)
		var to_r := Vector3(deg_to_rad(DRAWER_TILT), 0.0, 0.0)
		tp.tween_property(n, "position", to_p, 0.38).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		tr.tween_property(n, "rotation", to_r, 0.38).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
		_say(id, say_pos, _next_callout("drawer", ["拉开啦，看看里面", "抽屉里藏着不少东西", "咦，这格放的是这些"]), Color("#A56A4E"), 10)
	else:
		tp.tween_property(n, "position", base, 0.24).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
		tr.tween_property(n, "rotation", Vector3.ZERO, 0.24).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
		_say(id, say_pos, _next_callout("drawer_close", ["咔哒，推回去了", "收好"]), Color("#A56A4E"), 6)
	_update_drawer_focus(id if opening else "")


func _update_drawer_focus(prefer_id: String = "") -> void:
	## 最近拉开的抽屉决定镜头聚焦；它被推回去后落到还开着的抽屉上；全关上了就回正
	if prefer_id != "" and bool(_drawer_open.get(prefer_id, false)):
		_drawer_focus_id = prefer_id
	elif _drawer_focus_id != "" and bool(_drawer_open.get(_drawer_focus_id, false)):
		pass
	else:
		_drawer_focus_id = ""
		for i in 3:
			var did := "drawer_%d" % (i + 1)
			if bool(_drawer_open.get(did, false)):
				_drawer_focus_id = did
	if _drawer_focus_id == "":
		_cam_focus_target = Vector3.ZERO
		return
	var idx := int(_drawer_focus_id.substr(7)) - 1
	var dx := float(idx - 1) * 3.0
	# 16:9 下最多只偏移 ±0.5 世界单位，再大就会露出墙面左边缘外的背景
	var fx := clampf(dx * 0.17, -0.5, 0.5)
	_cam_focus_target = Vector3(fx, -0.58, 0.5)


## 抽屉被重置（进入游戏 / 初始化）时立即回到关闭状态，不走动画
func _reset_drawers_instant() -> void:
	for i in 3:
		var did := "drawer_%d" % (i + 1)
		_drawer_open[did] = false
		var darr: Array = _prop_nodes.get(did, [])
		if not darr.is_empty() and darr[0] is Node3D and _drawer_home.has(did):
			var n := darr[0] as Node3D
			n.position = _drawer_home[did]
			n.rotation = Vector3.ZERO
	_drawer_focus_id = ""
	_cam_focus_target = Vector3.ZERO
	_cam_focus_now = Vector3.ZERO
	if _cam != null and is_instance_valid(_cam):
		_cam.position = _cam_home_pos
		_cam.size = _cam_home_size


# =====================================================================
# 长按拖动：按住桌面小物 0.42 秒拿起 → 拖到想要的位置 → 松手放下并存盘
# 短按（不到 0.42 秒就松手）仍然走原来的点击动效
# =====================================================================
func _tick_press(delta: float) -> void:
	if _dragging_id != "":
		if not _can_interact():
			_finish_drag(_mouse_pos)
		return
	if _press_id == "":
		return
	if not _can_interact():
		_cancel_press()
		return
	if _clock - _press_t < HOLD_DRAG_TIME:
		var pr := clampf((_clock - _press_t) / HOLD_DRAG_TIME, 0.0, 1.0)
		if _overlay != null and _hit_rects.has(_press_id):
			_overlay.call("set_hold", _hit_rects[_press_id], pr)
		return
	_begin_drag(_press_id)


func _cancel_press() -> void:
	_press_id = ""
	if _overlay != null:
		_overlay.call("clear_hold")


func _mouse_to_plane(screen_pos: Vector2, plane_y: float) -> Vector3:
	## 屏幕坐标 → 水平面 y = plane_y 上的世界坐标（正交 / 透视相机通用）
	if _cam == null:
		return Vector3.ZERO
	var ro: Vector3 = _cam.project_ray_origin(screen_pos)
	var rd: Vector3 = _cam.project_ray_normal(screen_pos)
	if absf(rd.y) < 0.0001:
		return Vector3.ZERO
	var t := (plane_y - ro.y) / rd.y
	return ro + rd * t


func _begin_drag(id: String) -> void:
	_press_id = ""
	if _overlay != null:
		_overlay.call("clear_hold")
	if not _movable.has(id):
		return
	var nodes: Array = _prop_nodes.get(id, [])
	if nodes.is_empty() or not (nodes[0] is Node3D):
		return
	var root := nodes[0] as Node3D
	_clear_prop(id)
	var hp: Vector3 = _hprop(id, 0, "pos")
	var hs: Vector3 = _hprop(id, 0, "scale")
	_drag_plane_y = hp.y
	var hitp := _mouse_to_plane(_mouse_pos, _drag_plane_y)
	_drag_grab = Vector2(hitp.x - hp.x, hitp.z - hp.z)
	_dragging_id = id
	_clear_hover()
	mouse_default_cursor_shape = Control.CURSOR_DRAG
	_snd.play_sfx("ui_click")
	# 拿起来：抬高一点、放大一点
	var tp := _mk_tween(id)
	tp.set_parallel(true)
	tp.tween_property(root, "position", hp + Vector3(0.0, DRAG_LIFT, 0.0), 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tp.tween_property(root, "rotation", Vector3.ZERO, 0.12).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tp.tween_property(root, "scale", hs * 1.08, 0.12).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)


func _update_drag() -> void:
	if _dragging_id == "":
		return
	var nodes: Array = _prop_nodes.get(_dragging_id, [])
	if nodes.is_empty() or not (nodes[0] is Node3D):
		return
	var root := nodes[0] as Node3D
	var p := _mouse_to_plane(_mouse_pos, _drag_plane_y)
	var flat := _clamp_desk_pos(_dragging_id, p.x - _drag_grab.x, p.z - _drag_grab.y)
	var cur := root.position
	root.position = Vector3(flat.x, cur.y, flat.y)


func _clamp_desk_pos(id: String, x: float, z: float) -> Vector2:
	## 限制在桌面范围内；电视前方留一块空地，别把东西放到电视机身里
	x = clampf(x, DESK_X_MIN, DESK_X_MAX)
	z = clampf(z, DESK_Z_MIN, DESK_Z_MAX)
	if absf(x) < TV_KEEP_OUT_X and z < TV_KEEP_OUT_Z:
		z = TV_KEEP_OUT_Z
	return Vector2(x, z)


func _finish_drag(screen_pos: Vector2 = Vector2.ZERO) -> void:
	var id := _dragging_id
	_dragging_id = ""
	if id == "" or not _movable.has(id):
		return
	if _press_id == id:
		_press_id = ""
	mouse_default_cursor_shape = Control.CURSOR_ARROW
	var nodes: Array = _prop_nodes.get(id, [])
	if nodes.is_empty() or not (nodes[0] is Node3D):
		return
	_clear_prop(id)
	var at := screen_pos if screen_pos != Vector2.ZERO else _mouse_pos
	var p := _mouse_to_plane(at, _drag_plane_y)
	var flat := _clamp_desk_pos(id, p.x - _drag_grab.x, p.z - _drag_grab.y)
	_place_prop(id, flat.x, flat.y, true, true)


func _place_prop(id: String, x: float, z: float, animated: bool = true, save: bool = true, announce: bool = false) -> void:
	## 把可拖动物件放到桌面 (x, z)：更新它的基准位置（之后点击动效围绕新位置），可选动画与存盘
	if not _movable.has(id):
		return
	var nodes: Array = _prop_nodes.get(id, [])
	if nodes.is_empty() or not (nodes[0] is Node3D):
		return
	var root := nodes[0] as Node3D
	var h0: Dictionary = (_prop_home[id] as Array)[0]
	var spawn: Vector3 = _prop_spawn.get(id, h0["pos"])
	var rest_y: float = spawn.y
	var hr: Vector3 = h0["rot"]
	var hs: Vector3 = h0["scale"]
	h0["pos"] = Vector3(x, rest_y, z)
	if animated:
		var tp := _mk_tween(id)
		tp.tween_property(root, "position", Vector3(x, rest_y, z), 0.20).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
		var ts := _mk_tween(id)
		ts.tween_property(root, "scale", hs * 1.06, 0.07).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
		ts.tween_property(root, "scale", hs, 0.20).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		var tr := _mk_tween(id)
		tr.tween_property(root, "rotation", hr, 0.18).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	else:
		root.position = Vector3(x, rest_y, z)
		root.scale = hs
		root.rotation = hr
	_refresh_hit_rects()
	if save:
		_save_desk_layout()
	if announce:
		var info: Dictionary = _target_defs.get(id, {})
		var lbl := String(info.get("label", "小物"))
		_say(id, _cam.unproject_position(root.global_position), _next_callout("placed", ["%s 放这儿啦", "嗯，%s 的新位置不错"]).replace("%s", lbl), Color("#C2427E"), 8)


func _save_desk_layout() -> void:
	## 只存被移动过的物件位置 + 窗帘三态（r16：天气不再保存，每次启动随机；r19：加钟表时间模式）
	var props := {}
	for id in _movable.keys():
		var h0: Dictionary = (_prop_home[id] as Array)[0]
		var v: Vector3 = h0["pos"]
		var sv: Vector3 = _prop_spawn.get(id, v)
		if absf(v.x - sv.x) > 0.002 or absf(v.z - sv.z) > 0.002:
			props[String(id)] = [snappedf(v.x, 0.001), snappedf(v.z, 0.001)]
	var payload := {
		"props": props,
		"curtain": 1 if _curtain_state == CURTAIN_STATE_CLOSED else 0,
		"curtain_state": _curtain_state,
	}
	# r19：钟表时间模式（跟随现实 / 手动）；--realtime 截图钉时模式不落盘
	var tm := _weather_time_mode()
	if tm != "override" and _weather_show != null and is_instance_valid(_weather_show):
		payload["time_mode"] = "manual" if tm == "manual" else "real"
		payload["time_h"] = snappedf(float(_weather_show.get("manual_hour")) if _weather_show.get("manual_hour") != null else 12.0, 0.0001)
	ProgressCache.save_desk_layout(payload)


func _load_desk_layout() -> void:
	var data: Dictionary = ProgressCache.load_desk_layout()
	var props: Variant = data.get("props", {})
	if props is Dictionary:
		for id in (props as Dictionary).keys():
			var sid := String(id)
			if not _movable.has(sid):
				continue
			var arr_v: Variant = (props as Dictionary)[id]
			if not (arr_v is Array) or (arr_v as Array).size() < 2:
				continue
			var arr: Array = arr_v
			var flat := _clamp_desk_pos(sid, float(arr[0]), float(arr[1]))
			_place_prop(sid, flat.x, flat.y, false, false)
	# r19：窗帘三态（0 全开 / 1 半拉 / 2 全关）；旧存档只有 curtain 0/1 时退回按它换算
	var cs := int(data.get("curtain_state", -1))
	if cs < 0 or cs > 2:
		cs = CURTAIN_STATE_CLOSED if float(data.get("curtain", 0.0)) >= 0.5 else CURTAIN_STATE_OPEN
	_set_curtain_state(cs, true, false, false)
	# r19：钟表时间模式（跟随现实 / 手动）；命令行 --realtime 钉时时不读存档
	if _arg_realtime < 0.0 and _weather_show != null and is_instance_valid(_weather_show):
		var tm_saved := String(data.get("time_mode", "real"))
		if tm_saved == "manual" and _weather_show.has_method("set_manual_time"):
			_weather_show.call("set_manual_time", float(data.get("time_h", 12.0)))
		elif _weather_show.has_method("follow_real_time"):
			_weather_show.call("follow_real_time")
		_update_clock_3d()
		_refresh_clock_panel(true)


# =====================================================================
# 垃圾桶：点桶 → 把里面的东西倒出来；点纸团 → 展开阅读；点瓶盖 / 橡皮 → 捡走；再点桶 → 收回
# =====================================================================
func _trash_item_node(tid: String) -> Node3D:
	if not TRASH_NODES.has(tid):
		return null
	return get_node_or_null(SCENE + "/垃圾物品/" + String(TRASH_NODES[tid])) as Node3D


func _trash_click(click_pos: Vector2) -> void:
	if _trash_busy:
		return
	if not _trash_open:
		_trash_pour_out(click_pos)
	else:
		_trash_gather_back(click_pos)


func _trash_pour_out(click_pos: Vector2) -> void:
	_trash_open = true
	_trash_busy = true
	_trash_op_seq += 1
	var seq := _trash_op_seq
	_trash_gone.clear()
	_clear_prop("trash_bin")
	var bin := _pnode("垃圾桶")
	var bin_home: Vector3 = _hprop("trash_bin", 0, "pos")
	var bin_rot: Vector3 = _hprop("trash_bin", 0, "rot")
	_snd.call("set_stage_prop_pos", "fx_cup", bin.global_position)
	_snd.play_sfx("fx_cup")
	# 桶身一歪，像被晃了一下
	if bin != null:
		var tb := _mk_tween("trash_bin")
		tb.tween_property(bin, "rotation", bin_rot + Vector3(0.0, 0.0, deg_to_rad(-13.0)), 0.10).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
		tb.tween_property(bin, "rotation", bin_rot + Vector3(0.0, 0.0, deg_to_rad(4.0)), 0.12).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
		tb.tween_property(bin, "rotation", bin_rot, 0.22).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	# 桶口（r15：落地大桶，桶口在桶底往上约 1.15 处）：桶沿略偏右前一点
	var mouth := Vector3(bin_home.x + 0.10, bin_home.y + 1.12, bin_home.z + 0.14)
	var rng := RandomNumberGenerator.new()
	rng.seed = 20261222
	for i in TRASH_IDS.size():
		var tid: String = TRASH_IDS[i]
		var n := _trash_item_node(tid)
		var ld: Dictionary = _trash_land.get(tid, {})
		if n == null or not ld.has("pos"):
			continue
		var tw0: Tween = _trash_tweens.get(tid, null)
		if tw0 != null and tw0.is_valid():
			tw0.kill()
		var land_p: Vector3 = ld["pos"]
		var land_r: Vector3 = ld["rot"]
		var land_s: Vector3 = ld["scale"]
		n.visible = true
		n.position = mouth + Vector3(rng.randf_range(-0.05, 0.05), 0.0, rng.randf_range(-0.04, 0.04))
		n.rotation = Vector3(rng.randf_range(-1.2, 1.2), rng.randf_range(-1.2, 1.2), rng.randf_range(-1.2, 1.2))
		n.scale = land_s * 0.55
		var tw := create_tween()
		_trash_tweens[tid] = tw
		var delay := 0.07 + float(i) * 0.06
		var mid_p := mouth.lerp(land_p, 0.55) + Vector3(0.0, 0.20, 0.20)
		tw.tween_interval(delay)
		tw.tween_property(n, "position", mid_p, 0.16).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
		tw.parallel().tween_property(n, "scale", land_s * 1.06, 0.16)
		tw.tween_property(n, "position", land_p, 0.20).set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
		tw.parallel().tween_property(n, "rotation", land_r, 0.20).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
		tw.parallel().tween_property(n, "scale", land_s, 0.20)
		tw.tween_callback(_on_trash_item_landed.bind(tid))
	_say("trash_bin", click_pos, _next_callout("trash_pour", ["哗啦——都倒出来了", "看看里面都写了什么", "三个纸团、一个瓶盖、半块橡皮"]), Color("#5B86B3"), 14)
	get_tree().create_timer(0.80, false).timeout.connect(func() -> void:
		if seq == _trash_op_seq:
			_trash_busy = false
	)


func _on_trash_item_landed(tid: String) -> void:
	_trash_tweens.erase(tid)
	_refresh_hit_rects()


func _trash_gather_back(click_pos: Vector2) -> void:
	_trash_open = false
	_trash_busy = true
	_trash_op_seq += 1
	var seq := _trash_op_seq
	_clear_prop("trash_bin")
	var bin := _pnode("垃圾桶")
	var bin_home: Vector3 = _hprop("trash_bin", 0, "pos")
	var bin_rot: Vector3 = _hprop("trash_bin", 0, "rot")
	_snd.call("set_stage_prop_pos", "fx_cup", bin.global_position)
	_snd.play_sfx("fx_cup")
	# r15：落地大桶的桶口高度（桶底往上约 1.08，略低于桶沿）
	var mouth := Vector3(bin_home.x, bin_home.y + 1.08, bin_home.z)
	if bin != null:
		var tb := _mk_tween("trash_bin")
		tb.tween_property(bin, "rotation", bin_rot + Vector3(0.0, 0.0, deg_to_rad(9.0)), 0.10).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
		tb.tween_property(bin, "rotation", bin_rot, 0.24).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	for i in TRASH_IDS.size():
		var tid: String = TRASH_IDS[i]
		var tw0: Tween = _trash_tweens.get(tid, null)
		if tw0 != null and tw0.is_valid():
			tw0.kill()
		_trash_tweens.erase(tid)
		var n := _trash_item_node(tid)
		if n == null:
			continue
		if bool(_trash_gone.get(tid, false)) or not n.visible:
			_hide_trash_item(tid)
			continue
		var delay := 0.04 + float(i) * 0.045
		var p0 := n.position
		var s0 := n.scale
		var tw := create_tween()
		_trash_tweens[tid] = tw
		var mid_p := p0.lerp(mouth, 0.5) + Vector3(0.0, 0.26, 0.0)
		tw.tween_interval(delay)
		tw.tween_property(n, "position", mid_p, 0.13).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
		tw.parallel().tween_property(n, "scale", s0 * 0.55, 0.13)
		tw.tween_property(n, "position", mouth, 0.12).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
		tw.parallel().tween_property(n, "scale", Vector3.ZERO, 0.12)
		tw.tween_callback(_on_trash_item_back.bind(tid))
	_trash_gone.clear()
	_say("trash_bin", click_pos, _next_callout("trash_gather", ["哗啦——都收回桶里了", "收好了，下次再倒"]), Color("#5B86B3"), 8)
	get_tree().create_timer(0.82, false).timeout.connect(func() -> void:
		if seq == _trash_op_seq:
			_trash_busy = false
	)


func _on_trash_item_back(tid: String) -> void:
	_hide_trash_item(tid)
	_trash_tweens.erase(tid)


func _hide_trash_item(tid: String) -> void:
	## 把垃圾物件收回初始状态：回落到它的落点、几何归位、隐藏
	var n := _trash_item_node(tid)
	var ld: Dictionary = _trash_land.get(tid, {})
	if n != null and ld.has("pos"):
		n.position = ld["pos"]
		n.rotation = ld["rot"]
		n.scale = ld["scale"]
		n.visible = false


func _unfold_paper(tid: String, click_pos: Vector2) -> void:
	if not _trash_open or bool(_trash_gone.get(tid, false)):
		return
	var idx := int(tid.substr(12)) - 1
	var n := _trash_item_node(tid)
	var tw0: Tween = _trash_tweens.get(tid, null)
	if tw0 != null and tw0.is_valid():
		tw0.kill()
	_trash_tweens.erase(tid)
	if n != null:
		var ld: Dictionary = _trash_land.get(tid, {})
		if ld.has("pos"):
			n.position = (ld["pos"] as Vector3) + Vector3(0.0, 0.015, 0.0)
			n.rotation = ld["rot"]
			n.scale = ld["scale"]
		n.visible = false
	_paper_origin_tid = tid
	_clear_hover()
	_open_paper(idx)


func _pick_trash(tid: String, click_pos: Vector2) -> void:
	if not _trash_open or bool(_trash_gone.get(tid, false)):
		return
	var n := _trash_item_node(tid)
	if n == null or not n.visible:
		return
	if _trash_busy:
		return
	_trash_gone[tid] = true
	var ld: Dictionary = _trash_land.get(tid, {})
	var land_p: Vector3 = ld.get("pos", n.position)
	var land_r: Vector3 = ld.get("rot", Vector3.ZERO)
	var land_s: Vector3 = ld.get("scale", Vector3.ONE)
	var tw0: Tween = _trash_tweens.get(tid, null)
	if tw0 != null and tw0.is_valid():
		tw0.kill()
	var t := create_tween()
	_trash_tweens[tid] = t
	t.tween_property(n, "position", land_p + Vector3(0.0, 0.30, 0.0), 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	t.parallel().tween_property(n, "scale", land_s * 1.18, 0.16)
	t.parallel().tween_property(n, "rotation", land_r + Vector3(0.0, 0.9, 0.5), 0.16)
	t.tween_property(n, "position", land_p + Vector3(0.0, 0.56, -0.12), 0.20).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
	t.parallel().tween_property(n, "scale", Vector3.ZERO, 0.20).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	t.tween_callback(_on_trash_item_picked.bind(tid))
	_snd.play_sfx("fx_pencil")
	var accent := Color("#E0B24C") if tid == "trash_cap" else Color("#E48AA4")
	var texts: Array = TRASH_PICK_TEXT.get(tid, ["捡起来啦"])
	_say(tid, click_pos, _next_callout(tid, texts), accent, 12)
	_refresh_hit_rects()


func _on_trash_item_picked(tid: String) -> void:
	_hide_trash_item(tid)
	_trash_tweens.erase(tid)
	_refresh_hit_rects()


func _trash_reset_instant() -> void:
	## 立刻收起垃圾桶：停掉所有小补间、东西收回、清空「已捡走」记录
	_trash_op_seq += 1
	_trash_open = false
	_trash_busy = false
	_trash_gone.clear()
	for tid in _trash_tweens.keys():
		var tw: Tween = _trash_tweens[tid]
		if tw != null and tw.is_valid():
			tw.kill()
	_trash_tweens.clear()
	for tid in TRASH_IDS:
		_hide_trash_item(tid)


# =====================================================================
# 纸张阅读：纸团点开 → 全屏展开一张纸（稿纸 / 便签 / 审稿单）→ 点一下或 Esc 合上
# =====================================================================
func _setup_paper_layer() -> void:
	if _paper_layer == null:
		_paper_layer = get_node_or_null("纸张阅读") as Control
	if _paper_layer == null:
		var ps := load("res://场景/启动页/纸张阅读.gd") as Script
		if ps != null:
			_paper_layer = Control.new()
			_paper_layer.name = "纸张阅读"
			_paper_layer.set_script(ps)
			add_child(_paper_layer)
	if _paper_layer == null:
		push_warning("[启动页] 缺少「纸张阅读」浮层，纸团展开不可用")
		return
	_paper_layer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_paper_layer.mouse_filter = Control.MOUSE_FILTER_STOP
	_paper_layer.visible = false
	var cb := Callable(self, "_on_paper_closed")
	if not _paper_layer.is_connected("closed", cb):
		_paper_layer.connect("closed", cb)


func _open_paper(idx: int) -> void:
	if _paper_layer == null or _paper_open:
		return
	_paper_open = true
	_clear_hover()
	if _overlay != null:
		_overlay.call("clear_all")
	_paper_layer.call("open_paper", idx)
	_snd.play_sfx("fx_paper")


func _close_paper() -> void:
	if not _paper_open or _paper_layer == null:
		return
	_paper_open = false
	_paper_layer.call("close_paper")
	_snd.play_sfx("fx_paper")


func _on_paper_closed() -> void:
	## 纸张合上（动画结束）：被展开的那只纸团重新出现在原处
	var tid := _paper_origin_tid
	_paper_origin_tid = ""
	if tid != "" and _trash_open and not bool(_trash_gone.get(tid, false)):
		var n := _trash_item_node(tid)
		var ld: Dictionary = _trash_land.get(tid, {})
		if n != null and ld.has("pos"):
			n.position = ld["pos"]
			n.rotation = ld["rot"]
			n.scale = ld["scale"]
			n.visible = true
	_refresh_hit_rects()


# =====================================================================
# 窗户与天气：玻璃贴天气视口画面 + 窗外光随天气变色 + 天气面板（四季 13 种）
# =====================================================================
func _setup_weather() -> void:
	_weather_show = get_node_or_null("三维容器/三维视口/天气视口/窗外天气") as Control
	_window_light = get_node_or_null("三维容器/三维视口/窗外光") as OmniLight3D
	var glass := get_node_or_null("三维容器/三维视口/场景/窗户/玻璃") as MeshInstance3D
	if glass != null:
		if glass.material_override is StandardMaterial3D:
			_glass_mat = (glass.material_override as StandardMaterial3D).duplicate() as StandardMaterial3D
		else:
			_glass_mat = StandardMaterial3D.new()
			_glass_mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			_glass_mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
			_glass_mat.cull_mode = BaseMaterial3D.CULL_DISABLED
		glass.material_override = _glass_mat
		var wvp := get_node_or_null("三维容器/三维视口/天气视口") as SubViewport
		if wvp != null:
			wvp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
			_glass_mat.albedo_texture = wvp.get_texture()
			_glass_mat.albedo_color = Color("#FFFFFF")
			_glass_mat.emission_enabled = false
	if _weather_show == null:
		push_warning("[启动页] 缺少「天气视口/窗外天气」，窗户天气不可用")
	# r15：记下室内灯 / 环境光的原始配色，用来做「跟随现实时间」的昼夜联动
	_wk_key = get_node_or_null("三维容器/三维视口/主光") as DirectionalLight3D
	_wk_fill = get_node_or_null("三维容器/三维视口/辅光") as DirectionalLight3D
	_wk_rim = get_node_or_null("三维容器/三维视口/轮廓光") as DirectionalLight3D
	var we := get_node_or_null("三维容器/三维视口/世界环境") as WorldEnvironment
	_wk_env = we.environment if we != null else null
	if _wk_key != null:
		_wk_base_key_col = _wk_key.light_color
		_wk_base_key_e = _wk_key.light_energy
	if _wk_fill != null:
		_wk_base_fill_col = _wk_fill.light_color
		_wk_base_fill_e = _wk_fill.light_energy
	if _wk_rim != null:
		_wk_base_rim_col = _wk_rim.light_color
		_wk_base_rim_e = _wk_rim.light_energy
	if _wk_env != null:
		_wk_base_amb_col = _wk_env.ambient_light_color
		_wk_base_amb_e = _wk_env.ambient_light_energy
		_wk_base_bg = _wk_env.background_color
	_wk_ready = _wk_key != null and _wk_env != null
	# r16：天气面板停用（天气每次启动随机；_build_weather_panel 代码保留但不再调用）
	# _build_weather_panel()
	_apply_weather(_weather_id, false, false)
	_wk_wcol = _wl_col
	_wk_we = _wl_energy
	# 截图 / 自检：--realtime=HH:MM 把窗外时钟钉在某个时刻
	if _arg_realtime >= 0.0 and _weather_show != null and is_instance_valid(_weather_show) and _weather_show.has_method("set_clock_override"):
		_weather_show.call("set_clock_override", _arg_realtime)
	_refresh_weather_note()


func _sb_box(bg: Color, border: Color, bw: int, radius: int, pad_h: int = 0, pad_v: int = 0, shadow_col: Color = Color(0, 0, 0, 0), shadow_off: Vector2 = Vector2.ZERO) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(bw)
	sb.set_corner_radius_all(radius)
	sb.content_margin_left = pad_h
	sb.content_margin_right = pad_h
	sb.content_margin_top = pad_v
	sb.content_margin_bottom = pad_v
	if shadow_col.a > 0.0:
		sb.shadow_color = shadow_col
		sb.shadow_offset = shadow_off
		sb.shadow_size = 0
	return sb


func _build_weather_panel() -> void:
	## 奶油底 + 墨边的像素小面板，挂在窗户右下角；按 春 / 夏 / 秋 / 冬 四行列出 13 种天气
	if _weather_panel != null:
		return
	var ui_root := get_node_or_null("界面") as Control
	if ui_root == null:
		return
	var font_ui := SystemFont.new()
	(font_ui as SystemFont).font_names = PackedStringArray(["Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC"])
	var font_b := SystemFont.new()
	(font_b as SystemFont).font_names = PackedStringArray(["Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC"])
	(font_b as SystemFont).font_weight = 700

	var panel := PanelContainer.new()
	panel.name = "天气面板"
	panel.mouse_filter = Control.MOUSE_FILTER_STOP
	var pst := _sb_box(Color("#FBF0DA"), C_INK, 3, 2, 16, 12, Color(0.76, 0.26, 0.49, 0.92), Vector2(5, 5))
	panel.add_theme_stylebox_override("panel", pst)
	panel.custom_minimum_size = Vector2(352, 0)

	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 8)
	panel.add_child(vb)

	# 标题行：窗外天气 + 关闭按钮
	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", 8)
	vb.add_child(hb)
	var title := Label.new()
	title.text = "窗外天气"
	title.add_theme_font_override("font", font_b)
	title.add_theme_font_size_override("font_size", 20)
	title.add_theme_color_override("font_color", C_INK)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hb.add_child(title)
	var btn_close := Button.new()
	btn_close.text = "×"
	btn_close.focus_mode = Control.FOCUS_NONE
	btn_close.custom_minimum_size = Vector2(30, 28)
	btn_close.add_theme_font_override("font", font_b)
	btn_close.add_theme_font_size_override("font_size", 18)
	for st in ["normal", "hover", "pressed", "focus"]:
		var c := C_CREAM if st == "normal" else (Color("#F7DCE6") if st == "hover" else Color("#F2A9C4"))
		btn_close.add_theme_stylebox_override(st, _sb_box(c, C_INK, 2, 2, 0, 0))
	btn_close.add_theme_color_override("font_color", C_INK)
	btn_close.add_theme_color_override("font_hover_color", C_INK)
	btn_close.add_theme_color_override("font_pressed_color", C_INK)
	btn_close.pressed.connect(_close_weather_panel)
	hb.add_child(btn_close)

	var sub := Label.new()
	sub.text = "点一种天气立刻变天；窗外昼夜跟随现实时间"
	sub.add_theme_font_override("font", font_ui)
	sub.add_theme_font_size_override("font_size", 12)
	sub.add_theme_color_override("font_color", Color("#7A6E7C"))
	vb.add_child(sub)

	# 四季 × 天气按钮
	var seasons: Array = []
	if _weather_show != null and is_instance_valid(_weather_show):
		var so: Variant = _weather_show.get("SEASON_ORDER")
		if so is Array:
			seasons = so
	if seasons.is_empty():
		seasons = [{"label": "春", "ids": ["spring_sun"]}]
	var sb_n := _sb_box(C_CREAM, C_INK, 2, 2)
	var sb_h := _sb_box(Color("#F7DCE6"), C_INK, 2, 2)
	var sb_p := _sb_box(C_ROSE, C_INK, 2, 2)
	for s in seasons:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 6)
		vb.add_child(row)
		var sl := Label.new()
		sl.text = String(s.get("label", ""))
		sl.custom_minimum_size = Vector2(26, 28)
		sl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		sl.add_theme_font_override("font", font_b)
		sl.add_theme_font_size_override("font_size", 15)
		sl.add_theme_color_override("font_color", C_ROSE if String(s.get("label", "")) in ["春", "夏"] else Color("#B5652A") if String(s.get("label", "")) == "秋" else Color("#4B7EA6"))
		row.add_child(sl)
		for wid in (s.get("ids", []) as Array):
			var id := String(wid)
			var meta: Dictionary = {}
			if _weather_show != null and is_instance_valid(_weather_show):
				var all_w: Variant = _weather_show.get("WEATHERS")
				if all_w is Dictionary:
					meta = (all_w as Dictionary).get(id, {})
			var b := Button.new()
			b.text = String(meta.get("name", id))
			b.toggle_mode = true
			b.focus_mode = Control.FOCUS_NONE
			b.add_theme_font_override("font", font_ui)
			b.add_theme_font_size_override("font_size", 13)
			b.add_theme_stylebox_override("normal", sb_n)
			b.add_theme_stylebox_override("hover", sb_h)
			b.add_theme_stylebox_override("pressed", sb_p)
			b.add_theme_stylebox_override("focus", sb_n)
			b.add_theme_color_override("font_color", C_INK)
			b.add_theme_color_override("font_hover_color", C_INK)
			b.add_theme_color_override("font_pressed_color", C_CREAM)
			b.add_theme_color_override("font_hover_pressed_color", C_CREAM)
			b.pressed.connect(_on_weather_btn.bind(id))
			row.add_child(b)
			_weather_btns[id] = b

	# 底部：现在窗外 + 换一换
	var foot := HBoxContainer.new()
	foot.add_theme_constant_override("separation", 8)
	vb.add_child(foot)
	_weather_note = Label.new()
	_weather_note.text = "此刻窗外："
	_weather_note.add_theme_font_override("font", font_b)
	_weather_note.add_theme_font_size_override("font_size", 13)
	_weather_note.add_theme_color_override("font_color", C_INK)
	_weather_note.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	foot.add_child(_weather_note)
	var btn_rand := Button.new()
	btn_rand.text = "换一换"
	btn_rand.focus_mode = Control.FOCUS_NONE
	btn_rand.add_theme_font_override("font", font_ui)
	btn_rand.add_theme_font_size_override("font_size", 13)
	btn_rand.add_theme_stylebox_override("normal", _sb_box(Color("#FFE08A"), C_INK, 2, 2))
	btn_rand.add_theme_stylebox_override("hover", _sb_box(Color("#FFEBA8"), C_INK, 2, 2))
	btn_rand.add_theme_stylebox_override("pressed", _sb_box(Color("#F2C75C"), C_INK, 2, 2))
	btn_rand.add_theme_color_override("font_color", C_INK)
	btn_rand.add_theme_color_override("font_hover_color", C_INK)
	btn_rand.add_theme_color_override("font_pressed_color", C_INK)
	btn_rand.pressed.connect(_on_weather_random)
	foot.add_child(btn_rand)

	ui_root.add_child(panel)
	panel.visible = false
	panel.z_index = 20
	_weather_panel = panel
	# 面板挂在「界面」下面（随 界面 一起在进入游戏时隐藏），不要再塞进 _title_layers，否则回来时会被错误地显示出来


func _weather_ids() -> Array:
	var ids: Array = []
	if _weather_show != null and is_instance_valid(_weather_show):
		var so: Variant = _weather_show.get("SEASON_ORDER")
		if so is Array:
			for s in (so as Array):
				for wid in (s.get("ids", []) as Array):
					ids.append(String(wid))
	return ids


func _on_weather_btn(id: String) -> void:
	_apply_weather(id, true, true)


func _on_weather_random() -> void:
	var ids := _weather_ids()
	if ids.is_empty():
		return
	ids.erase(_weather_id)
	if ids.is_empty():
		return
	var pick := String(ids[randi() % ids.size()])
	_apply_weather(pick, true, true)


func _apply_weather(id: String, save: bool = true, sound: bool = true) -> void:
	if _weather_show == null or not is_instance_valid(_weather_show) or not _weather_show.has_method("set_weather"):
		return
	_weather_show.call("set_weather", id)
	var meta: Dictionary = _weather_show.call("current_meta") as Dictionary
	_weather_id = String(_weather_show.get("weather_id"))
	var lcol := Color(String(meta.get("lcol", "#FFE3B0")))
	var lenergy := float(meta.get("lenergy", 0.44))
	_wl_col = lcol
	_wl_energy = lenergy
	# 窗外光实际颜色 / 亮度由 _update_window_light 按「天气 + 现实时间」平滑写入
	_refresh_weather_note()
	_sync_weather_buttons()
	_refresh_hit_rects()
	if sound:
		_snd.play_sfx("ui_toggle")
	if save:
		_save_desk_layout()


func _weather_clock_meta() -> Dictionary:
	## 窗外天气脚本给出的现实时刻派生数据：hour / clock / phase / day_k / tw / night_w ...
	if _weather_show != null and is_instance_valid(_weather_show) and _weather_show.has_method("real_time_meta"):
		var rtm: Variant = _weather_show.call("real_time_meta")
		if rtm is Dictionary:
			return rtm
	return {}


func _weather_note_text() -> String:
	## 面板底部那行：此刻窗外：黄昏 18:25 · 冬 · 飘雪（没有时刻数据时退回旧格式）
	var meta: Dictionary = {}
	if _weather_show != null and is_instance_valid(_weather_show) and _weather_show.has_method("current_meta"):
		meta = _weather_show.call("current_meta") as Dictionary
	var sname := _weather_season_label(int(meta.get("season", 0)))
	var wname := String(meta.get("name", _weather_id))
	var rtm := _weather_clock_meta()
	var phase := String(rtm.get("phase", ""))
	var clock := String(rtm.get("clock", ""))
	if phase != "" and clock != "":
		return "此刻窗外：%s %s · %s · %s" % [phase, clock, sname, wname]
	return "此刻窗外：%s · %s" % [sname, wname]


func _refresh_weather_note() -> void:
	## 每到新的一分钟 / 切天气时刷新面板底部文案（文字没变就不动）
	if _weather_note == null:
		return
	var nt := _weather_note_text()
	if nt != _weather_note.text:
		_weather_note.text = nt


func _weather_season_label(season: int) -> String:
	var names := ["春", "夏", "秋", "冬"]
	if _weather_show != null and is_instance_valid(_weather_show):
		var so: Variant = _weather_show.get("SEASON_ORDER")
		if so is Array and (so as Array).size() == 4:
			names = []
			for s in (so as Array):
				names.append(String(s.get("label", "")))
	return names[clampi(season, 0, names.size() - 1)]


func _sync_weather_buttons() -> void:
	for wid in _weather_btns.keys():
		var b: Button = _weather_btns[wid]
		if b != null and is_instance_valid(b):
			b.set_pressed_no_signal(String(wid) == _weather_id)


func _position_weather_panel() -> void:
	if _weather_panel == null or _cam == null:
		return
	_weather_panel.reset_size()
	var ps := _weather_panel.size
	# 锚在窗户右下角外侧一点：用 3D 世界点投到屏幕上
	var vp_sz := Vector2(_cam.get_viewport().size)
	var k := Vector2(size.x / maxf(1.0, vp_sz.x), size.y / maxf(1.0, vp_sz.y))
	var anchor := _cam.unproject_position(Vector3(-1.50, 0.70, -1.45)) * k + Vector2(14.0, 10.0)
	anchor.x = clampf(anchor.x, 12.0, maxf(12.0, size.x - ps.x - 12.0))
	anchor.y = clampf(anchor.y, 12.0, maxf(12.0, size.y - ps.y - 12.0))
	_weather_panel.position = anchor.round()


func _open_weather_panel() -> void:
	if _weather_panel == null or _weather_open:
		return
	_clear_hover()
	_weather_open = true
	_sync_weather_buttons()
	_position_weather_panel()
	_weather_panel.visible = true
	_weather_panel.modulate = Color(1, 1, 1, 0)
	var tw := create_tween()
	tw.tween_property(_weather_panel, "modulate:a", 1.0, 0.14)
	_snd.play_sfx("ui_open")


func _close_weather_panel() -> void:
	if not _weather_open:
		return
	_weather_open = false
	if _weather_panel != null:
		_weather_panel.visible = false
	_snd.play_sfx("ui_close")


func _toggle_weather_panel() -> void:
	if _weather_open:
		_close_weather_panel()
	else:
		_open_weather_panel()


# =====================================================================
# r16：3D 窗帘 / 3D 台灯 / 3D 电源按钮 / 3D 铭牌 / 天气每次启动随机
# （对照 Unity r16：Curtain3D / Lamp3D / PowerButton3D / MutePlaque3D；Godot 前脸朝 +Z，Unity z 取反）
# =====================================================================
const CURTAIN_GAP_L := -4.05
const CURTAIN_GAP_R := -1.79
const CURTAIN_PANEL_W := 1.13
const CURTAIN_YC := 1.82
const CURTAIN_H := 2.30
const CURTAIN_Z := -1.385
const CURTAIN_OPEN_L := -4.25
const CURTAIN_OPEN_R := -1.59


func _mk_matte_mat(c: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = 1.0
	m.metallic = 0.0
	m.metallic_specular = 0.0
	return m


func _mk_box(parent: Node3D, node_name: String, pos: Vector3, size: Vector3, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.name = node_name
	var bm := BoxMesh.new()
	bm.size = size
	mi.mesh = bm
	if mat != null:
		mi.material_override = mat
	mi.position = pos
	parent.add_child(mi)
	return mi


func _clone_scene_mat(path: String, fallback: Color) -> StandardMaterial3D:
	var n := get_node_or_null(path) as MeshInstance3D
	if n != null and n.material_override is StandardMaterial3D:
		return (n.material_override as StandardMaterial3D).duplicate() as StandardMaterial3D
	return _mk_matte_mat(fallback)


func _setup_scene_3d_r16() -> void:
	_build_curtain3d()
	_build_power_button3d()
	_build_plaque3d()
	_build_lamp3d()
	_build_clock3d()          # r19：墙上挂钟（指针随场景时间走动）


# ---------------- 3D 窗帘：两片 6 褶布帘，从两侧收拢 → 向中间展开盖住玻璃 ----------------
func _build_curtain3d() -> void:
	var scene := get_node_or_null(SCENE) as Node3D
	if scene == null:
		return
	var light_mat := _clone_scene_mat(SCENE + "/窗户/帘_左_亮", Color(0.97, 0.75, 0.83))
	var dark_mat := _clone_scene_mat(SCENE + "/窗户/帘_左_折1", Color(0.91, 0.58, 0.71))
	var top_mat := _clone_scene_mat(SCENE + "/窗户/帘_左_顶", Color(0.89, 0.50, 0.66))
	var root := Node3D.new()
	root.name = "窗帘_可开合"
	scene.add_child(root)
	# 帘杆：接在两侧原有 帘_顶 之间（略内缩，避免与原有顶条共面）
	_mk_box(root, "帘杆", Vector3(-2.92, 3.005, -1.403), Vector3(2.22, 0.09, 0.094), top_mat)
	var sides := [["帘_开合_左", 1.0], ["帘_开合_右", -1.0]]
	for side in sides:
		var panel := Node3D.new()
		panel.name = String(side[0])
		root.add_child(panel)
		var dir := float(side[1])
		var n_seg := 6
		var pw := CURTAIN_PANEL_W / float(n_seg)
		# 6 条竖向褶皱：亮 / 暗交替、前后错开 0.035（0.04 厚度相邻彼此重叠 0.005，不漏缝）
		for i in n_seg:
			var front: bool = (i % 2 == 0)
			var zoff := 0.0 if front else -0.035
			_mk_box(panel, "褶_%d" % (i + 1), Vector3(dir * (float(i) + 0.5) * pw, CURTAIN_YC, zoff),
				Vector3(pw + 0.008, CURTAIN_H, 0.04), light_mat if front else dark_mat)
		# 底边压条（和侧边帘子的束带 / 顶条同色）
		_mk_box(panel, "底边", Vector3(dir * CURTAIN_PANEL_W * 0.5, CURTAIN_YC - CURTAIN_H * 0.5 + 0.055, 0.005),
			Vector3(CURTAIN_PANEL_W, 0.10, 0.045), top_mat)
		if dir > 0.0:
			_curtain3d_left = panel
		else:
			_curtain3d_right = panel
	_curtain_state = 0
	_curtain_now = 0.0
	_curtain_target = 0.0
	_apply_curtain_3d()


func _apply_curtain_3d() -> void:
	if _curtain3d_left == null or _curtain3d_right == null:
		return
	var a := smoothstep(0.0, 1.0, _curtain_now)
	var sx := lerpf(0.10, 1.0, a)
	_curtain3d_left.position = Vector3(lerpf(CURTAIN_OPEN_L, CURTAIN_GAP_L, a), 0.0, CURTAIN_Z)
	_curtain3d_left.scale = Vector3(sx, 1.0, 1.0)
	_curtain3d_right.position = Vector3(lerpf(CURTAIN_OPEN_R, CURTAIN_GAP_R, a), 0.0, CURTAIN_Z)
	_curtain3d_right.scale = Vector3(sx, 1.0, 1.0)


func _update_curtain(delta: float) -> void:
	if absf(_curtain_now - _curtain_target) <= 0.0001:
		return
	_curtain_now = move_toward(_curtain_now, _curtain_target, delta / 0.42)
	_apply_curtain_3d()
	_apply_curtain_visual()


## r17：窗外风景是画在 3D 玻璃贴图上的，两片帘布就在玻璃前面 —— 关帘时由帘布自然把风景盖住，
## 不再按 Unity 的 wxGroup.alpha 曲线提前把玻璃淡透明（否则帘子还没合拢风景就先没了）
func _apply_curtain_visual() -> void:
	if _glass_mat != null:
		_glass_mat.transparency = BaseMaterial3D.TRANSPARENCY_DISABLED
		_glass_mat.albedo_color = Color(1.0, 1.0, 1.0, 1.0)


## r17：窗外声音 —— 雨 / 风 / 雪循环的强度由当前天气决定（SoundManager 平滑淡入淡出）；
## 闪电每次新落雷（窗外天气.gd strike_count 增加）后延迟一小会儿随机播一声雷；
## 窗帘合上时整体闷下去（隔着布），进试玩场 / 开场花屏推镜时淡出
func _tick_weather_audio(delta: float) -> void:
	if _snd == null or _weather_show == null or not is_instance_valid(_weather_show):
		return
	var m: Dictionary = _weather_show.call("current_meta")
	var wt := String(m.get("type", "none"))
	var rain := 0.0
	var snow := 0.0
	match wt:
		"drizzle":
			rain = 0.34
		"rain":
			rain = 0.62
		"heavy_rain":
			rain = 0.90
		"typhoon_rain":
			rain = 1.0
		"sleet":
			rain = 0.30
			snow = 0.22
		"hail":
			rain = 0.55
			snow = 0.10
		"snow":
			snow = 0.60
		"blizzard":
			snow = 0.90
	var wind := 0.10 + 0.90 * clampf((float(m.get("wind", 8.0)) - 6.0) / 230.0, 0.0, 1.0)
	var on_stage := 1.0 if (not _in_chapter and not _starting and not _glitching and _enter_stage == "") else 0.0
	var muff := lerpf(1.0, 0.38, smoothstep(0.0, 1.0, _curtain_now))
	var k := on_stage * muff
	_snd.call("set_stage_weather_ambience", rain * k, wind * k, snow * k)
	# 闪电 → 延迟一小会儿打雷
	var sc_v: Variant = _weather_show.get("strike_count")
	var sc := int(sc_v) if sc_v != null else 0
	if sc > _last_strike_count:
		if on_stage > 0.5:
			_thunder_pending = randf_range(0.22, 0.85)
			_thunder_variant = randi() % 3 + 1
	_last_strike_count = sc
	if _thunder_pending > 0.0:
		_thunder_pending -= delta
		if _thunder_pending <= 0.0:
			_thunder_pending = 0.0
			var p := randf_range(0.92, 1.06)
			var db := linear_to_db(maxf(0.05, lerpf(1.0, 0.45, smoothstep(0.0, 1.0, _curtain_now))))
			_snd.call("play_sfx", "weather_thunder_%d" % _thunder_variant, p, db)


func _curtain_state_label(state: int) -> String:
	match state:
		CURTAIN_STATE_HALF:
			return "半拉帘"
		CURTAIN_STATE_CLOSED:
			return "全关"
	return "全开"


## r19：窗帘三态 —— 0 全开（完全收拢）/ 1 半拉（左右各合一半，中间留一道帘缝）/ 2 全关
func _set_curtain_state(state: int, instant: bool = false, save: bool = false, sound: bool = true) -> void:
	_curtain_state = clampi(state, 0, 2)
	_curtain_target = 0.0
	if _curtain_state == CURTAIN_STATE_HALF:
		_curtain_target = CURTAIN_HALF_T
	elif _curtain_state == CURTAIN_STATE_CLOSED:
		_curtain_target = 1.0
	if instant:
		_curtain_now = _curtain_target
		_apply_curtain_3d()
		_apply_curtain_visual()
	if save:
		_save_desk_layout()
	_refresh_hit_rects()
	if not instant and sound and _snd != null:
		# r17：拉帘子换成一串布料摩擦 + 挂环轻碰的滑帘声（拉开略高、半拉居中、合上略低）
		var pitch := 1.05
		if _curtain_state == CURTAIN_STATE_HALF:
			pitch = 1.0
		elif _curtain_state == CURTAIN_STATE_CLOSED:
			pitch = 0.96
		_snd.play_sfx("curtain_slide", pitch)


func _set_curtain_closed(closed: bool, instant: bool = false, save: bool = false) -> void:
	## 兼容旧调用：true = 全关（2），false = 全开（0）
	_set_curtain_state(CURTAIN_STATE_CLOSED if closed else CURTAIN_STATE_OPEN, instant, save)


func _cycle_curtain() -> void:
	## r19：点一下窗户：全开 → 半拉 → 全关 → 全开
	_set_curtain_state((_curtain_state + 1) % 3, false, true)


# ---------------- r19：3D 挂钟（墙上积木挂钟，指针跟着场景时间走） ----------------
func _build_clock3d() -> void:
	var scene := get_node_or_null(SCENE) as Node3D
	if scene == null:
		return
	var old := scene.get_node_or_null("挂钟")
	if old != null:
		scene.remove_child(old)
		old.queue_free()
	var root := Node3D.new()
	root.name = "挂钟"
	root.position = CLOCK_POS
	scene.add_child(root)
	_clock3d = root
	var ink := _mk_matte_mat(Color(0.23, 0.20, 0.27))
	var cream := _mk_matte_mat(Color(1.00, 0.96, 0.91))
	var rose := _mk_matte_mat(Color(0.76, 0.26, 0.49))
	var rose_l := _mk_matte_mat(Color(0.95, 0.66, 0.77))
	var yellow := _mk_matte_mat(Color(1.0, 0.88, 0.54))
	# 挂扣（顶端小积木）
	_mk_box(root, "挂扣", Vector3(0.0, 0.535, -0.055), Vector3(0.10, 0.09, 0.05), ink)
	_mk_box(root, "挂扣心", Vector3(0.0, 0.535, -0.028), Vector3(0.045, 0.045, 0.02), rose_l)
	# 外壳 / 表圈 / 表盘：三层矩形积木（像素风方钟）
	_mk_box(root, "外壳", Vector3(0.0, 0.0, -0.045), Vector3(0.96, 0.96, 0.09), ink)
	_mk_box(root, "表圈", Vector3(0.0, 0.0, 0.005), Vector3(0.84, 0.84, 0.03), rose)
	_mk_box(root, "表盘", Vector3(0.0, 0.0, 0.020), Vector3(0.74, 0.74, 0.02), cream)
	# 四个角的奶白小铆钉（像素点缀）
	for sx in [-1.0, 1.0]:
		for sy in [-1.0, 1.0]:
			_mk_box(root, "角钉_%s%s" % ["L" if sx < 0.0 else "R", "T" if sy > 0.0 else "B"],
				Vector3(sx * 0.415, sy * 0.415, 0.004), Vector3(0.07, 0.07, 0.022), cream)
	# 12 颗刻度：12/3/6/9 用墨色粗刻度，其余玫粉细刻度；长边沿半径方向
	var tick_r := 0.292
	for i in 12:
		var ang := float(i) / 12.0 * TAU
		var major: bool = (i % 3 == 0)
		var tick := _mk_box(root, "刻度_%02d" % (i if i > 0 else 12),
			Vector3(sin(ang) * tick_r, cos(ang) * tick_r, 0.040),
			Vector3(0.052, 0.086, 0.02) if major else Vector3(0.036, 0.056, 0.02),
			ink if major else rose_l)
		tick.rotation.z = -ang
	# 指针：时针（墨）/ 分针（玫）/ 秒针（奶黄 + 墨尖）；枢轴在表盘中心，绕 Z 轴顺时针转
	_clock_hour_pivot = Node3D.new()
	_clock_hour_pivot.name = "时针组"
	_clock_hour_pivot.position = Vector3(0.0, 0.0, 0.056)
	root.add_child(_clock_hour_pivot)
	_mk_box(_clock_hour_pivot, "时针", Vector3(0.0, 0.058, 0.0), Vector3(0.062, 0.25, 0.018), ink)
	_clock_min_pivot = Node3D.new()
	_clock_min_pivot.name = "分针组"
	_clock_min_pivot.position = Vector3(0.0, 0.0, 0.070)
	root.add_child(_clock_min_pivot)
	_mk_box(_clock_min_pivot, "分针", Vector3(0.0, 0.088, 0.0), Vector3(0.046, 0.345, 0.018), rose)
	_clock_sec_pivot = Node3D.new()
	_clock_sec_pivot.name = "秒针组"
	_clock_sec_pivot.position = Vector3(0.0, 0.0, 0.084)
	root.add_child(_clock_sec_pivot)
	_mk_box(_clock_sec_pivot, "秒针", Vector3(0.0, 0.105, 0.0), Vector3(0.024, 0.40, 0.012), yellow)
	_mk_box(_clock_sec_pivot, "秒针尖", Vector3(0.0, 0.285, 0.004), Vector3(0.036, 0.055, 0.014), ink)
	_mk_box(_clock_sec_pivot, "秒针尾", Vector3(0.0, -0.080, 0.002), Vector3(0.050, 0.055, 0.014), yellow)
	# 中心针帽
	_mk_box(root, "针帽", Vector3(0.0, 0.0, 0.100), Vector3(0.09, 0.09, 0.026), rose)
	_mk_box(root, "针帽心", Vector3(0.0, 0.0, 0.118), Vector3(0.04, 0.04, 0.012), cream)
	# 底部状态灯：跟随现实 = 柔绿 / 手动时间 = 暖黄
	_clock_led_mat = _mk_matte_mat(CLOCK_COL_REAL)
	_mk_box(root, "状态灯", Vector3(0.0, -0.405, 0.022), Vector3(0.10, 0.05, 0.02), _clock_led_mat)
	_update_clock_3d()


func _update_clock_3d() -> void:
	if _clock3d == null or _clock_hour_pivot == null or _clock_min_pivot == null or _clock_sec_pivot == null:
		return
	var rtm := _weather_clock_meta()
	var hour_f := float(rtm.get("hour", 12.0))
	var total_s := fposmod(hour_f, 24.0) * 3600.0
	var sec_f := fposmod(total_s, 60.0)
	var min_f := fposmod(total_s / 60.0, 60.0)
	var hr_f := fposmod(total_s / 3600.0, 12.0)
	_clock_hour_pivot.rotation.z = -hr_f / 12.0 * TAU
	_clock_min_pivot.rotation.z = -min_f / 60.0 * TAU
	_clock_sec_pivot.rotation.z = -sec_f / 60.0 * TAU
	if _clock_led_mat != null:
		_clock_led_mat.albedo_color = CLOCK_COL_REAL if _clock_following_real() else CLOCK_COL_MANUAL


# ---------------- r19：时钟模式 / 调时 / 时间设置面板 ----------------
func _weather_time_mode() -> String:
	if _weather_show != null and is_instance_valid(_weather_show) and _weather_show.has_method("time_mode"):
		var tm: Variant = _weather_show.call("time_mode")
		if tm is String:
			return String(tm)
	return "real"


func _clock_following_real() -> bool:
	return _weather_time_mode() == "real"


func _clock_now_hours() -> float:
	return float(_weather_clock_meta().get("hour", 12.0))


func _set_clock_manual(hours: float, save: bool = true) -> void:
	if _weather_show != null and is_instance_valid(_weather_show) and _weather_show.has_method("set_manual_time"):
		_weather_show.call("set_manual_time", fposmod(hours, 24.0))
	_update_clock_3d()
	_refresh_clock_panel(true)
	_refresh_hit_rects()
	if save:
		_save_desk_layout()


func _set_clock_follow_real(save: bool = true) -> void:
	if _weather_show != null and is_instance_valid(_weather_show) and _weather_show.has_method("follow_real_time"):
		_weather_show.call("follow_real_time")
	_update_clock_3d()
	_refresh_clock_panel(true)
	_refresh_hit_rects()
	if save:
		_save_desk_layout()


func _adjust_clock(dh: float, dm: float) -> void:
	## 调时：从当前显示的时刻（四舍五入到分钟）加减；若原本跟随现实，则先切到手动再改
	var base_min := int(round(_clock_now_hours() * 60.0))
	var ns := int(fposmod(float(base_min) + dh * 60.0 + dm, 1440.0))
	_set_clock_manual(float(ns) / 60.0)
	if _snd != null:
		_snd.play_sfx("ui_click", 1.0, -4.0)


func _clock_preset(preset_hours: float) -> void:
	_set_clock_manual(preset_hours)
	if _snd != null:
		_snd.play_sfx("ui_click", 1.0, -4.0)


func _mk_clock_btn(txt: String, font: Font, cb: Callable, min_sz: Vector2 = Vector2(0, 34), font_size: int = 14) -> Button:
	var b := Button.new()
	b.text = txt
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = min_sz
	b.add_theme_font_override("font", font)
	b.add_theme_font_size_override("font_size", font_size)
	b.add_theme_stylebox_override("normal", _sb_box(C_CREAM, C_INK, 2, 2))
	b.add_theme_stylebox_override("hover", _sb_box(Color("#F7DCE6"), C_INK, 2, 2))
	b.add_theme_stylebox_override("pressed", _sb_box(Color("#F2A9C4"), C_INK, 2, 2))
	b.add_theme_stylebox_override("focus", _sb_box(C_CREAM, C_INK, 2, 2))
	b.add_theme_color_override("font_color", C_INK)
	b.add_theme_color_override("font_hover_color", C_INK)
	b.add_theme_color_override("font_pressed_color", C_INK)
	if cb.is_valid():
		b.pressed.connect(cb)
	return b


func _setup_clock_panel() -> void:
	## 奶油底 + 墨边的像素小面板，挂在挂钟下方；大字显示当前时刻，可 ±时 / ±分 / 快选 / 跟随现实时间开关
	if _clock_panel != null:
		return
	var ui_root := get_node_or_null("界面") as Control
	if ui_root == null:
		return
	var font_ui := SystemFont.new()
	(font_ui as SystemFont).font_names = PackedStringArray(["Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC"])
	var font_b := SystemFont.new()
	(font_b as SystemFont).font_names = PackedStringArray(["Microsoft YaHei UI", "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC"])
	(font_b as SystemFont).font_weight = 700

	var panel := PanelContainer.new()
	panel.name = "挂钟面板"
	panel.mouse_filter = Control.MOUSE_FILTER_STOP
	panel.add_theme_stylebox_override("panel", _sb_box(Color("#FBF0DA"), C_INK, 3, 2, 16, 12, Color(0.76, 0.26, 0.49, 0.92), Vector2(5, 5)))
	panel.custom_minimum_size = Vector2(372, 0)

	var vb := VBoxContainer.new()
	vb.add_theme_constant_override("separation", 8)
	panel.add_child(vb)

	# 标题行：挂钟 · 时间设置 + 关闭按钮
	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", 8)
	vb.add_child(hb)
	var title := Label.new()
	title.text = "挂钟 · 时间设置"
	title.add_theme_font_override("font", font_b)
	title.add_theme_font_size_override("font_size", 20)
	title.add_theme_color_override("font_color", C_INK)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hb.add_child(title)
	var btn_close := _mk_clock_btn("×", font_b, Callable(self, "_close_clock_panel"), Vector2(30, 28), 18)
	hb.add_child(btn_close)

	# 大时刻显示
	var disp := PanelContainer.new()
	disp.add_theme_stylebox_override("panel", _sb_box(Color("#FFF6E8"), C_INK, 2, 2, 10, 8))
	vb.add_child(disp)
	var dvb := VBoxContainer.new()
	dvb.add_theme_constant_override("separation", 0)
	disp.add_child(dvb)
	_clock_ui_time = Label.new()
	_clock_ui_time.text = "12:00"
	_clock_ui_time.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_clock_ui_time.add_theme_font_override("font", font_b)
	_clock_ui_time.add_theme_font_size_override("font_size", 44)
	_clock_ui_time.add_theme_color_override("font_color", C_INK)
	dvb.add_child(_clock_ui_time)
	_clock_ui_mode = Label.new()
	_clock_ui_mode.text = "跟随现实时间"
	_clock_ui_mode.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_clock_ui_mode.add_theme_font_override("font", font_ui)
	_clock_ui_mode.add_theme_font_size_override("font_size", 13)
	_clock_ui_mode.add_theme_color_override("font_color", Color("#4E8C5C"))
	dvb.add_child(_clock_ui_mode)

	# 时：− 1 时 / 时 / + 1 时
	var row_h := HBoxContainer.new()
	row_h.add_theme_constant_override("separation", 6)
	vb.add_child(row_h)
	var lbl_h := Label.new()
	lbl_h.text = "时"
	lbl_h.custom_minimum_size = Vector2(26, 36)
	lbl_h.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl_h.add_theme_font_override("font", font_b)
	lbl_h.add_theme_font_size_override("font_size", 16)
	lbl_h.add_theme_color_override("font_color", C_ROSE)
	row_h.add_child(lbl_h)
	row_h.add_child(_mk_clock_btn("− 1 时", font_ui, _adjust_clock.bind(-1.0, 0.0), Vector2(92, 36)))
	_clock_ui_h = Label.new()
	_clock_ui_h.text = "12"
	_clock_ui_h.custom_minimum_size = Vector2(60, 36)
	_clock_ui_h.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_clock_ui_h.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_clock_ui_h.add_theme_font_override("font", font_b)
	_clock_ui_h.add_theme_font_size_override("font_size", 28)
	_clock_ui_h.add_theme_color_override("font_color", C_INK)
	row_h.add_child(_clock_ui_h)
	row_h.add_child(_mk_clock_btn("+ 1 时", font_ui, _adjust_clock.bind(1.0, 0.0), Vector2(92, 36)))

	# 分：− 5 分 / 分 / + 5 分；下一行 − 1 分 / + 1 分（微调）
	var row_m := HBoxContainer.new()
	row_m.add_theme_constant_override("separation", 6)
	vb.add_child(row_m)
	var lbl_m := Label.new()
	lbl_m.text = "分"
	lbl_m.custom_minimum_size = Vector2(26, 36)
	lbl_m.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl_m.add_theme_font_override("font", font_b)
	lbl_m.add_theme_font_size_override("font_size", 16)
	lbl_m.add_theme_color_override("font_color", C_ROSE)
	row_m.add_child(lbl_m)
	row_m.add_child(_mk_clock_btn("− 5 分", font_ui, _adjust_clock.bind(0.0, -5.0), Vector2(92, 36)))
	_clock_ui_m = Label.new()
	_clock_ui_m.text = "00"
	_clock_ui_m.custom_minimum_size = Vector2(60, 36)
	_clock_ui_m.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_clock_ui_m.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_clock_ui_m.add_theme_font_override("font", font_b)
	_clock_ui_m.add_theme_font_size_override("font_size", 28)
	_clock_ui_m.add_theme_color_override("font_color", C_INK)
	row_m.add_child(_clock_ui_m)
	row_m.add_child(_mk_clock_btn("+ 5 分", font_ui, _adjust_clock.bind(0.0, 5.0), Vector2(92, 36)))
	var row_m1 := HBoxContainer.new()
	row_m1.add_theme_constant_override("separation", 6)
	vb.add_child(row_m1)
	var sp_m1 := Control.new()
	sp_m1.custom_minimum_size = Vector2(26, 1)
	sp_m1.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row_m1.add_child(sp_m1)
	row_m1.add_child(_mk_clock_btn("− 1 分", font_ui, _adjust_clock.bind(0.0, -1.0), Vector2(92, 30), 13))
	var sp_m2 := Control.new()
	sp_m2.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sp_m2.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row_m1.add_child(sp_m2)
	row_m1.add_child(_mk_clock_btn("+ 1 分", font_ui, _adjust_clock.bind(0.0, 1.0), Vector2(92, 30), 13))

	# 快选：清晨 / 正午 / 黄昏 / 夜晚
	var row_p := HBoxContainer.new()
	row_p.add_theme_constant_override("separation", 4)
	vb.add_child(row_p)
	var lbl_p := Label.new()
	lbl_p.text = "快选"
	lbl_p.custom_minimum_size = Vector2(30, 30)
	lbl_p.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl_p.add_theme_font_override("font", font_ui)
	lbl_p.add_theme_font_size_override("font_size", 12)
	lbl_p.add_theme_color_override("font_color", Color("#7A6E7C"))
	row_p.add_child(lbl_p)
	var presets := [["清晨", 6, 30], ["正午", 12, 0], ["黄昏", 18, 15], ["夜晚", 22, 0]]
	for pre in presets:
		var ph := int(pre[1])
		var pm := int(pre[2])
		var pb := _mk_clock_btn("%s %02d:%02d" % [String(pre[0]), ph, pm], font_ui, _clock_preset.bind(float(ph) + float(pm) / 60.0), Vector2(0, 30), 12)
		pb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row_p.add_child(pb)

	# 跟随现实时间开关
	_clock_ui_follow = Button.new()
	_clock_ui_follow.text = "跟随现实时间：开"
	_clock_ui_follow.toggle_mode = true
	_clock_ui_follow.focus_mode = Control.FOCUS_NONE
	_clock_ui_follow.custom_minimum_size = Vector2(0, 40)
	_clock_ui_follow.add_theme_font_override("font", font_b)
	_clock_ui_follow.add_theme_font_size_override("font_size", 15)
	_clock_ui_follow.add_theme_stylebox_override("normal", _sb_box(Color("#FFE08A"), C_INK, 2, 2, 10, 6))
	_clock_ui_follow.add_theme_stylebox_override("hover", _sb_box(Color("#FFEBA8"), C_INK, 2, 2, 10, 6))
	_clock_ui_follow.add_theme_stylebox_override("pressed", _sb_box(C_ROSE, C_INK, 2, 2, 10, 6))
	_clock_ui_follow.add_theme_stylebox_override("hover_pressed", _sb_box(Color("#D4558F"), C_INK, 2, 2, 10, 6))
	_clock_ui_follow.add_theme_stylebox_override("focus", _sb_box(Color("#FFE08A"), C_INK, 2, 2, 10, 6))
	_clock_ui_follow.add_theme_color_override("font_color", C_INK)
	_clock_ui_follow.add_theme_color_override("font_hover_color", C_INK)
	_clock_ui_follow.add_theme_color_override("font_pressed_color", C_CREAM)
	_clock_ui_follow.add_theme_color_override("font_hover_pressed_color", C_CREAM)
	_clock_ui_follow.toggled.connect(_on_clock_follow_toggled)
	vb.add_child(_clock_ui_follow)

	var foot := Label.new()
	foot.text = "打开开关：挂钟与窗外昼夜同步电脑时钟；关掉后停在当前时刻，可用上面按钮手动拨时间。\n手动调时后，窗外天空、室内灯光和挂钟指针会一起变化，重开游戏也会记住。"
	foot.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	# 自动换行的 Label 在 PanelContainer 里必须给定宽度，否则最小高度会按 0 宽换行算成整屏高
	foot.custom_minimum_size = Vector2(336, 0)
	foot.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	foot.add_theme_font_override("font", font_ui)
	foot.add_theme_font_size_override("font_size", 12)
	foot.add_theme_color_override("font_color", Color("#7A6E7C"))
	vb.add_child(foot)

	ui_root.add_child(panel)
	panel.visible = false
	panel.z_index = 20
	_clock_panel = panel
	_refresh_clock_panel(true)


func _position_clock_panel() -> void:
	if _clock_panel == null or _cam == null:
		return
	_clock_panel.reset_size()
	var ps := _clock_panel.size
	var vp_sz := Vector2(_cam.get_viewport().size)
	var k := Vector2(size.x / maxf(1.0, vp_sz.x), size.y / maxf(1.0, vp_sz.y))
	var anchor := _cam.unproject_position(CLOCK_POS + Vector3(0.0, -0.60, 0.08)) * k
	var x := anchor.x - ps.x * 0.5
	x = clampf(x, 12.0, maxf(12.0, size.x - ps.x - 12.0))
	var y := anchor.y + 6.0
	if y + ps.y > size.y - 12.0:
		y = anchor.y - ps.y - 118.0
	y = clampf(y, 12.0, maxf(12.0, size.y - ps.y - 12.0))
	_clock_panel.position = Vector2(round(x), round(y))


func _open_clock_panel(_click_pos: Vector2 = Vector2.ZERO) -> void:
	if _clock_panel == null or _clock_open or _in_chapter or _starting or _modal.visible or _paper_open or _weather_open:
		return
	_clear_hover()
	_clock_open = true
	_refresh_clock_panel(true)
	_position_clock_panel()
	_clock_panel.visible = true
	_clock_panel.modulate = Color(1, 1, 1, 0)
	var tw := create_tween()
	tw.tween_property(_clock_panel, "modulate:a", 1.0, 0.14)
	if _snd != null:
		_snd.play_sfx("ui_open")


func _close_clock_panel(silent: bool = false) -> void:
	if not _clock_open:
		return
	_clock_open = false
	if _clock_panel != null:
		_clock_panel.visible = false
	if not silent and _snd != null:
		_snd.play_sfx("ui_close")


func _on_clock_follow_toggled(pressed: bool) -> void:
	if pressed:
		_set_clock_follow_real(true)
		if _snd != null:
			_snd.play_sfx("ui_toggle")
	else:
		# 关掉「跟随现实」：停在当前显示时刻，切到手动模式，随后可用按钮拨时间
		_set_clock_manual(_clock_now_hours(), true)
		if _snd != null:
			_snd.play_sfx("ui_toggle")
	_refresh_clock_panel(true)


func _tick_clock_panel() -> void:
	if _clock_open:
		_refresh_clock_panel(false)


func _refresh_clock_panel(force: bool = false) -> void:
	if _clock_panel == null:
		return
	var rtm := _weather_clock_meta()
	var clk := String(rtm.get("clock", "--:--"))
	var hh := int(rtm.get("hh", 0))
	var mm := int(rtm.get("mm", 0))
	var phase := String(rtm.get("phase", ""))
	var mode := _weather_time_mode()
	var following := mode == "real"
	var key := "%s|%d|%d|%s" % [clk, hh, mm, mode]
	if not force and key == _clock_ui_key:
		return
	_clock_ui_key = key
	if _clock_ui_time != null:
		_clock_ui_time.text = clk
	if _clock_ui_mode != null:
		var mtitle := "跟随现实时间（电脑时钟）" if following else "手动时间"
		_clock_ui_mode.text = ("%s · %s" % [mtitle, phase]) if phase != "" else mtitle
		_clock_ui_mode.add_theme_color_override("font_color", Color("#4E8C5C") if following else Color("#B5652A"))
	if _clock_ui_h != null:
		_clock_ui_h.text = "%02d" % hh
	if _clock_ui_m != null:
		_clock_ui_m.text = "%02d" % mm
	if _clock_ui_follow != null:
		_clock_ui_follow.set_pressed_no_signal(following)
		_clock_ui_follow.text = "跟随现实时间：开" if following else "跟随现实时间：关（手动调时）"


# ---------------- 3D 电源按钮：深墨底座 → 玫粉按钮面 → 奶白方块电源符号 ----------------
func _build_power_button3d() -> void:
	if _tv_root == null:
		return
	# 旧的两块占位贴片停用，只保留位置参考
	for old_name in ["电源灯", "铭条"]:
		var old := _tv_root.get_node_or_null(String(old_name)) as MeshInstance3D
		if old != null:
			old.visible = false
	var root := Node3D.new()
	root.name = "3D电源按钮"
	root.position = Vector3(1.21, 0.77, 0.445)
	_tv_root.add_child(root)
	_pbtn_root = root
	var bezel := _mk_matte_mat(Color(0.36, 0.31, 0.39))
	_pbtn_face_mat = _mk_matte_mat(Color(0.95, 0.66, 0.77))
	_pbtn_sym_mat = _mk_matte_mat(Color(1.00, 0.96, 0.91))
	# 底座（深墨紫，嵌进旋钮面板）
	_mk_box(root, "底座", Vector3.ZERO, Vector3(0.46, 0.42, 0.07), bezel)
	# 按钮面（玫粉，凸出底座 0.022）
	_mk_box(root, "按钮面", Vector3(0.0, 0.0, 0.022), Vector3(0.36, 0.32, 0.07), _pbtn_face_mat)
	# 方块电源符号：开口方环（左竖 + 右竖 + 下横）+ 顶部中间竖条
	var sym := Node3D.new()
	sym.name = "符号"
	sym.position = Vector3(0.0, 0.0, 0.040)
	root.add_child(sym)
	_mk_box(sym, "环_左", Vector3(-0.084, -0.002, 0.0), Vector3(0.042, 0.170, 0.05), _pbtn_sym_mat)
	_mk_box(sym, "环_右", Vector3(0.084, -0.002, 0.0), Vector3(0.042, 0.170, 0.05), _pbtn_sym_mat)
	_mk_box(sym, "环_下", Vector3(0.0, -0.066, 0.0), Vector3(0.210, 0.042, 0.05), _pbtn_sym_mat)
	_mk_box(sym, "竖条", Vector3(0.0, 0.058, 0.0), Vector3(0.042, 0.115, 0.05), _pbtn_sym_mat)
	_pbtn_press = 0.0
	_pbtn_on = not (_tv_show != null and _tv_show.is_powered())
	_refresh_power_button(false)


func _refresh_power_button(animate: bool = true) -> void:
	if _pbtn_face_mat == null:
		return
	var on: bool = _tv_show.is_powered() if _tv_show != null else true
	if _pbtn_on != on:
		_pbtn_on = on
		if animate:
			_pbtn_press = 1.0
	if on:
		_pbtn_face_mat.albedo_color = Color(0.95, 0.66, 0.77)
		_pbtn_sym_mat.albedo_color = Color(1.00, 0.96, 0.91)
	else:
		_pbtn_face_mat.albedo_color = Color(0.50, 0.45, 0.58)
		_pbtn_sym_mat.albedo_color = Color(0.68, 0.64, 0.74)


func _update_power_button(delta: float) -> void:
	if _pbtn_root == null:
		return
	_refresh_power_button(true)
	if _pbtn_press > 0.0:
		_pbtn_press = maxf(0.0, _pbtn_press - delta / 0.24)
		var s := 1.0 + 0.07 * sin(_pbtn_press * PI)
		_pbtn_root.scale = Vector3(s, s, 1.0)
	elif _pbtn_root.scale != Vector3.ONE:
		_pbtn_root.scale = Vector3.ONE


# ---------------- 3D 铭牌：Blender 导出的 GLB（底板 + 凸起的像素方块字） ----------------
func _build_plaque3d() -> void:
	if _tv_root == null:
		return
	var old_plaque := _tv_root.get_node_or_null("铭牌") as MeshInstance3D
	if old_plaque != null:
		old_plaque.visible = false   # 旧的贴图 Quad 停用，保留节点作位置 / 命中参考
	var ps: PackedScene = load("res://模型/MUTE铭牌.glb") as PackedScene
	if ps == null:
		push_warning("[启动页] 缺少 res://模型/MUTE铭牌.glb")
		return
	var inst := ps.instantiate() as Node3D
	if inst == null:
		return
	inst.name = "3D铭牌"
	_tv_root.add_child(inst)
	# 贴在机身前面板上：底板厚 0.03，字块再凸出约 0.014；glTF 导入后正面朝 +Z（相机一侧），无需旋转，字序仍从左到右
	inst.position = Vector3(-1.01, 0.385, 0.426)
	inst.rotation = Vector3.ZERO
	inst.scale = Vector3.ONE
	# 用场景同款哑光材质覆盖 GLB 自带材质：玫粉字 + 深墨描边 + 奶白底板
	var cream := _mk_matte_mat(Color(1.00, 0.96, 0.91))
	var rose := _mk_matte_mat(Color(0.76, 0.26, 0.49))
	var ink := _mk_matte_mat(Color(0.23, 0.20, 0.27))
	_apply_plaque_mats(inst, rose, ink, cream)
	_plaque3d = inst


func _apply_plaque_mats(node: Node, rose: Material, ink: Material, cream: Material) -> void:
	if node is MeshInstance3D:
		var mi := node as MeshInstance3D
		var nm := String(mi.name).to_lower()
		if mi.mesh != null:
			for si in mi.mesh.get_surface_count():
				var m := mi.mesh.surface_get_material(si)
				if m != null:
					nm += "|" + String(m.resource_name).to_lower()
		var is_text := String(mi.name).contains("字") or nm.contains("mute")
		var is_frame := String(mi.name).contains("边框") or nm.contains("边框")
		mi.material_override = rose if is_text else (ink if is_frame else cream)
	for ch in node.get_children():
		_apply_plaque_mats(ch, rose, ink, cream)


# ---------------- 3D 台灯：底座 + 灯杆 + 玫粉灯罩 + 发光灯泡 + 可拉动的拉绳 ----------------
func _build_lamp3d() -> void:
	var scene := get_node_or_null(SCENE) as Node3D
	if scene == null:
		return
	var root := Node3D.new()
	root.name = "台灯"
	root.position = Vector3(3.22, 0.0, -0.30)
	scene.add_child(root)
	_lamp_root = root
	var ink := _mk_matte_mat(Color(0.23, 0.20, 0.27))
	var cream := _mk_matte_mat(Color(1.00, 0.96, 0.91))
	var rose := _mk_matte_mat(Color(0.76, 0.26, 0.49))
	var rose_l := _mk_matte_mat(Color(0.95, 0.66, 0.77))
	_lamp_bulb_mat = _mk_matte_mat(Color(0.82, 0.78, 0.72))
	_lamp_bulb_mat.emission_enabled = true
	_lamp_bulb_mat.emission = Color(0.0, 0.0, 0.0)
	_lamp_bulb_mat.emission_energy_multiplier = 0.0
	# 底座
	_mk_box(root, "底座", Vector3(0.0, 0.038, -0.02), Vector3(0.46, 0.075, 0.34), ink)
	_mk_box(root, "底座面", Vector3(0.0, 0.086, -0.02), Vector3(0.34, 0.022, 0.24), rose)
	# 灯杆 + 关节
	_mk_box(root, "灯杆", Vector3(0.0, 0.47, -0.10), Vector3(0.06, 0.76, 0.06), ink)
	_mk_box(root, "关节", Vector3(0.0, 0.87, -0.10), Vector3(0.11, 0.11, 0.11), rose)
	# 灯罩 + 奶白下沿 + 灯泡
	_mk_box(root, "灯罩", Vector3(0.0, 1.04, 0.04), Vector3(0.52, 0.26, 0.38), rose)
	_mk_box(root, "灯罩沿", Vector3(0.0, 0.905, 0.04), Vector3(0.56, 0.055, 0.42), cream)
	_mk_box(root, "灯泡", Vector3(0.0, 0.845, 0.04), Vector3(0.20, 0.10, 0.20), _lamp_bulb_mat)
	# 拉绳组（挂在灯罩右前方）
	var cord := Node3D.new()
	cord.name = "拉绳组"
	_lamp_cord_base = Vector3(0.17, 0.878, 0.255)
	cord.position = _lamp_cord_base
	root.add_child(cord)
	_lamp_cord = cord
	_mk_box(cord, "拉绳", Vector3(0.0, -0.18, 0.0), Vector3(0.022, 0.36, 0.022), ink)
	_mk_box(cord, "拉绳珠", Vector3(0.0, -0.41, 0.0), Vector3(0.08, 0.10, 0.08), rose_l)
	# 暖色点光源
	var lg := OmniLight3D.new()
	lg.name = "台灯光"
	lg.position = Vector3(0.0, 0.80, 0.10)
	lg.light_color = Color(1.0, 0.78, 0.52)
	lg.omni_range = 5.2
	lg.light_energy = 0.0
	lg.shadow_enabled = false
	root.add_child(lg)
	_lamp_light = lg
	_lamp_on = false
	_lamp_pull_t = 1.0
	_lamp_glow = 0.0
	_lamp_apply_bulb()


func _lamp_apply_bulb() -> void:
	if _lamp_bulb_mat == null:
		return
	_lamp_bulb_mat.albedo_color = Color(0.82, 0.78, 0.72).lerp(Color(1.0, 0.88, 0.58), _lamp_glow)
	_lamp_bulb_mat.emission = Color(1.0, 0.72, 0.34)
	_lamp_bulb_mat.emission_energy_multiplier = 1.6 * _lamp_glow


func _lamp_set_on(on: bool) -> void:
	_lamp_on = on
	_lamp_pull_t = 1.0
	_lamp_glow = 1.0 if on else 0.0
	if _lamp_light != null:
		_lamp_light.light_energy = 1.25 if on else 0.0
	if _lamp_cord != null:
		_lamp_cord.position = _lamp_cord_base
	_lamp_apply_bulb()


func _trigger_lamp(click_pos: Vector2 = Vector2.ZERO) -> void:
	if _lamp_root == null:
		return
	_lamp_on = not _lamp_on
	_lamp_pull_t = 0.0
	_snd.play_sfx("ui_toggle")
	var p := click_pos
	if p.length_squared() < 0.01 and _cam != null:
		p = _cam.unproject_position(_lamp_root.global_position + Vector3(0.0, 0.6, 0.0))
	if _overlay != null:
		_overlay.call("burst", p, Color("#FFD27A") if _lamp_on else Color("#8A7A6A"), 9, 0.9)
	_say("lamp", p, "灯亮啦，暖乎乎的" if _lamp_on else "灯关了", Color("#D99A3A") if _lamp_on else Color("#7A6A5A"), 0)


func _tick_lamp(delta: float) -> void:
	if _lamp_cord != null and _lamp_pull_t < 1.0:
		_lamp_pull_t = minf(1.0, _lamp_pull_t + delta / 0.36)
		var off := -0.075 * sin(_lamp_pull_t * PI)
		_lamp_cord.position = _lamp_cord_base + Vector3(0.0, off, 0.0)
	var target := 1.0 if _lamp_on else 0.0
	if absf(_lamp_glow - target) > 0.0005:
		_lamp_glow = move_toward(_lamp_glow, target, delta * 4.5)
		if _lamp_light != null:
			_lamp_light.light_energy = 1.25 * _lamp_glow
		_lamp_apply_bulb()


# ---------------- 天气：每次启动随机取一种（原 13 种，按 SEASON_ORDER 的顺序池） ----------------
func _randomize_weather(with_toggle_sound: bool = false) -> void:
	var pool: Array[String] = []
	if _weather_show != null and is_instance_valid(_weather_show):
		var so: Variant = _weather_show.get("SEASON_ORDER")
		if so is Array:
			for row in (so as Array):
				var ids: Variant = (row as Dictionary).get("ids", [])
				if ids is Array:
					for wid in (ids as Array):
						pool.append(String(wid))
	if pool.is_empty():
		pool = [
			"spring_sun", "spring_drizzle", "spring_rain",
			"summer_sun", "summer_thunder", "summer_typhoon", "summer_hail",
			"autumn_sun", "autumn_wind", "autumn_rain",
			"winter_snow", "winter_blizzard", "winter_sleet",
		]
	var pick: String = pool[randi() % pool.size()]
	if pool.size() > 1 and pick == _weather_id:
		pick = pool[(pool.find(pick) + 1 + randi() % (pool.size() - 1)) % pool.size()]
	_apply_weather(pick, false, false)
	if with_toggle_sound and _snd != null:
		_snd.play_sfx("ui_toggle")


# =====================================================================
# 命令行 / 截图模式
# =====================================================================
func _parse_args() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--capture="):
			_arg_capture = a.substr(10)
		elif a.begins_with("--delay="):
			_arg_delay = int(a.substr(8))
		elif a.begins_with("--tv="):
			_arg_tv = a.substr(5)
		elif a.begins_with("--hint="):
			_arg_hint = a.substr(7)
		elif a == "--modal=settings":
			_arg_modal = true
		elif a == "--popup-res":
			_arg_popup_res = true
		elif a.begins_with("--enter-freeze="):
			_arg_enter_freeze = a.substr(15)
		elif a == "--start-now":
			_arg_start = true
		elif a == "--no-intro":
			_arg_no_intro = true
		elif a == "--with-intro":
			_arg_with_intro = true
		elif a == "--windowed":
			_arg_windowed = true
		elif a == "--fullscreen":
			_arg_fullscreen = true
		elif a == "--isolated":
			_arg_isolated = true
		elif a == "--selftest":
			_arg_selftest = true
		elif a.begins_with("--hover="):
			_arg_hover = a.substr(8)
		elif a.begins_with("--poke="):
			_arg_poke = a.substr(7)
		# v4 截图调试参数
		elif a.begins_with("--weather="):
			_arg_weather_set = a.substr(10)
		elif a.begins_with("--realtime="):
			# r15：--realtime=HH:MM（或 --realtime=18.25）把窗外时钟钉在某个现实时刻，截图 / 自检用
			var hs := a.substr(11).replace("：", ":")
			var hp := hs.split(":")
			var hh_f := float(hp[0]) if hp.size() > 0 and hp[0] != "" else 12.0
			var mm_f := float(hp[1]) if hp.size() > 1 else 0.0
			_arg_realtime = fposmod(hh_f + mm_f / 60.0, 24.0)
		elif a.begins_with("--drag="):
			_arg_drag = a.substr(7)
		elif a.begins_with("--drawer="):
			# 支持 --drawer=2 或 --drawer=1,3 或 --drawer=13（可以同时拉开多只）
			var ds := a.substr(9)
			for ch in ds:
				if ch >= "1" and ch <= "3":
					_arg_drawer = _arg_drawer | (1 << (int(ch) - 1))
		elif a == "--trash=open":
			_arg_trash_open = true
		elif a.begins_with("--paper="):
			_arg_paper = int(a.substr(8))
		elif a.begins_with("--weather-panel"):
			_arg_weather_panel = 1
		elif a == "--curtain=closed":
			_arg_curtain_closed = true
		elif a == "--curtain=half":
			_arg_curtain_half = true
		elif a == "--clock-panel":
			_arg_clock_panel = true
		elif a.begins_with("--flash="):
			_arg_flash = float(a.substr(8))
		elif a == "--lamp=on":
			_arg_lamp_on = true


func _capture_flow() -> void:
	await get_tree().process_frame
	await get_tree().process_frame
	_relayout()
	if _arg_tv != "":
		var seg := _arg_tv
		var tt := 0.0
		var at := _arg_tv.find("@")
		if at >= 0:
			seg = _arg_tv.substr(0, at)
			tt = float(_arg_tv.substr(at + 1))
		_tv_show.force(seg, tt, false)
	if _arg_hint == "show":
		_hint_mode = "show"
		_hint_target = 1.0
	elif _arg_hint == "hide":
		_hint_mode = "hide"
		_hint_alpha = 0.0
		_hint_target = 0.0
		_apply_hint()
	_refresh_hit_rects()
	if _arg_hover != "":
		_apply_debug_hover(_arg_hover)
	else:
		_arg_hover_hold = true
		_clear_hover()
	if _arg_poke != "":
		var pp := _arg_poke.split("@")
		var pid := pp[0]
		var pms := int(pp[1]) if pp.size() > 1 else 0
		_capture_poke.call_deferred(pid, pms)
	# v4 截图调试：天气 / 拖动落位 / 抽屉 / 垃圾桶倒出 / 纸张 / 天气面板
	if _arg_weather_set != "":
		_apply_weather(_arg_weather_set, false, false)
	if _arg_drag != "":
		_capture_drag_apply(_arg_drag)
	if _arg_drawer > 0:
		for i in 3:
			if (_arg_drawer & (1 << i)) != 0:
				_toggle_drawer("drawer_%d" % (i + 1), Vector2(120.0 + 40.0 * i, 640.0))
	if _arg_trash_open:
		_capture_trash_open()
	if _arg_paper > 0:
		_open_paper(_arg_paper - 1)
	if _arg_weather_panel >= 0:
		_open_weather_panel.call_deferred()
	if _arg_curtain_closed:
		_set_curtain_state(CURTAIN_STATE_CLOSED, true, false, false)
		_apply_curtain_visual()
	elif _arg_curtain_half:
		# r17：截图用 —— 窗帘半拉（r19 起也是游戏内三态之一）；风景在帘缝里仍然可见
		_set_curtain_state(CURTAIN_STATE_HALF, true, false, false)
		_apply_curtain_visual()
	if _arg_clock_panel:
		_open_clock_panel()
	if _arg_flash >= 0.0 and _weather_show != null and is_instance_valid(_weather_show):
		_weather_show.set("debug_flash", _arg_flash)
	if _arg_lamp_on:
		_lamp_set_on(true)
	if _arg_modal:
		_open_settings()
	if _arg_popup_res:
		await get_tree().process_frame
		await get_tree().process_frame
		_res_opt.show_popup()
	if _arg_start:
		_start_game()
	await get_tree().create_timer(float(_arg_delay) / 1000.0).timeout
	await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var img := get_viewport().get_texture().get_image()
	var err := img.save_png(_arg_capture)
	print("[启动页] capture saved: ", _arg_capture, " err=", err, " size=", img.get_size(),
		" mode=", DisplayServer.window_get_mode(), " win=", DisplayServer.window_get_size(),
		" cam=", snappedf(_cam.size, 0.001), " tv=", _tv_show.current_state().id, " in_chapter=", _in_chapter)
	get_tree().quit()


func _apply_debug_hover(id: String) -> void:
	## 截图调试：--hover=<id>，等入场结束后由 _capture_flow 调用
	if not _target_defs.has(id):
		push_warning("[启动页] --hover 未知目标：" + id)
		return
	_arg_hover_hold = true
	_refresh_hit_rects()
	if not _hit_rects.has(id):
		return
	_hover_id = id
	_hover_rect = _hit_rects[id]
	var info := _hover_info(id)
	_hover_info_key = String(info.label) + "|" + String(info.sub)
	if _overlay != null:
		_overlay.call("set_hover", _hover_rect, info.label, info.sub, info.accent, bool(info.get("side_right", false)))
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND


func _capture_drag_apply(spec: String) -> void:
	## --drag=<id>:<dx>,<dz>：把物件从原始位置平移 (dx, dz) 世界单位（不写盘）
	var parts := spec.split(":")
	if parts.size() < 2:
		return
	var id := parts[0]
	if not _prop_spawn.has(id):
		push_warning("[启动页] --drag 未知物件：" + id)
		return
	var d := parts[1].split(",")
	var dx := float(d[0]) if d.size() > 0 else 0.0
	var dz := float(d[1]) if d.size() > 1 else 0.0
	var sp: Vector3 = _prop_spawn[id]
	var flat := _clamp_desk_pos(id, sp.x + dx, sp.z + dz)
	_place_prop(id, flat.x, flat.y, false, false)


func _capture_trash_open() -> void:
	## --trash=open：跳过动画，直接把垃圾桶里的东西摊在落点上
	_trash_open = true
	_trash_busy = false
	_trash_gone.clear()
	for tid in TRASH_IDS:
		var n := _trash_item_node(tid)
		var ld: Dictionary = _trash_land.get(tid, {})
		if n != null and ld.has("pos"):
			n.position = ld["pos"]
			n.rotation = ld["rot"]
			n.scale = ld["scale"]
			n.visible = true
	_refresh_hit_rects()


func _capture_poke(pid: String, wait_ms: int) -> void:
	## 截图调试：--poke=<id>@<ms>，在截图前 wait_ms 毫秒触发一次互动
	if wait_ms > 0:
		await get_tree().create_timer(float(wait_ms) / 1000.0).timeout
	_arg_hover_hold = true
	_refresh_hit_rects()
	if _hit_rects.has(pid):
		_trigger_target(pid, (_hit_rects[pid] as Rect2).get_center())
		print("[启动页] capture poke: ", pid, " @", wait_ms, "ms")
	else:
		push_warning("[启动页] --poke 未知目标：" + pid)


# =====================================================================
# 自检（--selftest；缓存用 C:\Program Files\Mute\_selftest 沙盒，不碰真实进度）
# =====================================================================
func _selftest() -> void:
	await get_tree().process_frame
	await get_tree().process_frame
	_test_manual_hint = true
	var ok := true

	# 0) 基本结构 + 后台动态加载内容（启动瞬间已发起，优先读缓存；首次从 res:// 读并写入缓存）
	var waited := 0
	while not _content_loaded and waited < 400:
		await get_tree().process_frame
		waited += 1
	var cdir := ProgressCache.base_dir()
	var cached_file := ProgressCache.content_cache_path(CONTENT_ID)
	print("[selftest] ready: size=", size, " mode=", DisplayServer.window_get_mode(), " win=", DisplayServer.window_get_size(),
		" cam=", snappedf(_cam.size, 0.001), " intro_done=", _intro_done, " tv=", _tv_show != null,
		" screen_tex=", _screen_mat.albedo_texture != null, " glow=", _glow != null,
		" screen_tex_size=", _tv_show.get_viewport().get_texture().get_size())
	ok = ok and size.x >= 1279.0 and size.y >= 719.0 and _intro_done and _tv_show != null and _screen_mat.albedo_texture != null
	ok = ok and _cam.size >= 4.49
	print("[selftest] cache: dir=", cdir, " fallback=", ProgressCache.is_fallback(), " frames_waited=", waited,
		" loaded=", _content_loaded, " from_cache=", _content_from_cache, " cache_written=", _content_cache_written,
		" cache_file=", FileAccess.file_exists(cached_file),
		" meta_fresh=", ProgressCache.content_cache_fresh(CONTENT_ID, CONTENT_VERSION, CONTENT_SCENE_PATH))
	ok = ok and cdir == ProgressCache.CACHE_DIR + "/_selftest"
	ok = ok and _content_loaded and _content_scene != null and _content_cache_written and FileAccess.file_exists(cached_file)
	ok = ok and ProgressCache.content_cache_fresh(CONTENT_ID, CONTENT_VERSION, CONTENT_SCENE_PATH)

	# 1) 旧菜单 / 标语 / 班级牌 / 内嵌章节层已不存在（章节卡已拆成独立场景 第一章.tscn）
	print("[selftest] legacy: 菜单=", get_node_or_null("界面/菜单") != null, " 标题区=", get_node_or_null("界面/标题区") != null,
		" 角色容器=", get_node_or_null("角色容器") != null, " 界面/章节层=", get_node_or_null("界面/章节层") != null)
	ok = ok and get_node_or_null("界面/菜单") == null and get_node_or_null("界面/标题区") == null
	ok = ok and get_node_or_null("角色容器") == null and get_node_or_null("界面/章节层") == null

	# 2) 设置按钮在右上角
	var sp := _btn_settings.position
	print("[selftest] settings btn pos=", sp, " size=", _btn_settings.size, " text=", _btn_settings.text, " visible=", _btn_settings.visible)
	ok = ok and sp.x > 1060.0 and sp.y < 90.0 and _btn_settings.visible

	# 3) 电视节目循环 + 花屏 / 黑屏两个过场态
	var cycle: float = _tv_show.cycle_length()
	var names: Array[String] = []
	for sg in _tv_show.SEGS:
		names.append(String(sg.id))
	print("[selftest] tv segs=", names, " cycle=", snappedf(cycle, 0.01), "s")
	ok = ok and names[0] == "title" and names.has("news") and names.has("weather") and names.has("ad") and names.has("anime") and names.has("bars") and cycle > 70.0 and cycle < 82.0
	# r16：各时段时长按 Unity r16 加长（片头 4.2s / 新闻 9s / 天气 6.5s / … / 信号测试 4.2s），总周期约 76.4s
	for nid in ["music", "docu", "cook", "sport", "shop"]:
		ok = ok and names.has(nid)
	print("[selftest] tv new segs: ", names.has("music"), names.has("docu"), names.has("cook"), names.has("sport"), names.has("shop"))
	_tv_show.clear_force()
	_tv_show.skip_boot()
	_tv_show._t = 0.0
	var st0: Dictionary = _tv_show.current_state()
	_tv_show._t = cycle - 0.04
	var st1: Dictionary = _tv_show.current_state()
	_tv_show._t = 0.04
	var st2: Dictionary = _tv_show.current_state()
	print("[selftest] tv loop: t=0 → ", st0.id, " | cycle-0.04 → ", st1.id, " | 0.04 → ", st2.id)
	ok = ok and st0.id == "title" and st1.id == "static" and st2.id == "title"
	var glow_title: Color = _tv_show.get_glow()
	_tv_show.force("news", 1.2, false)
	var stn: Dictionary = _tv_show.current_state()
	var glow_news: Color = _tv_show.get_glow()
	print("[selftest] tv force news@1.2 → ", stn.id, " t=", stn.t, " glow title=", glow_title, " news=", glow_news)
	ok = ok and stn.id == "news" and absf(float(stn.t) - 1.2) < 0.001 and glow_news != glow_title
	_tv_show.force("glitch", 0.15, false)
	var stg: Dictionary = _tv_show.current_state()
	var glow_glitch: Color = _tv_show.get_glow()
	_tv_show.force("black", 0.0, false)
	var stb: Dictionary = _tv_show.current_state()
	var glow_black: Color = _tv_show.get_glow()
	print("[selftest] tv extra states: glitch=", stg.id, " glow=", glow_glitch, " | black=", stb.id, " glow=", glow_black)
	ok = ok and stg.id == "glitch" and stb.id == "black" and glow_glitch != glow_black
	_tv_show.clear_force()
	_tv_show.restart()

	# 4) 提示周期：等待 → 显示 SHOW 秒 → 隐藏 GAP 秒 → 再次显示
	_reset_interactions()
	_hint_mode = "auto"
	_hint_wait = HINT_FIRST
	_hint_hold = 0.0
	_hint_alpha = 0.0
	_hint_target = 0.0
	_apply_hint()
	_tick_hint(0.05)
	var v_wait := _hint.visible
	_tick_hint(HINT_FIRST)
	_tick_hint(0.30)
	var v_show := _hint.visible and _hint.modulate.a > 0.95
	_tick_hint(HINT_SHOW - 0.6)
	var v_hold := _hint.modulate.a > 0.95
	_tick_hint(0.80)
	_tick_hint(0.30)
	var v_after := _hint.visible
	_tick_hint(0.05)
	_tick_hint(HINT_GAP - 0.25)
	_tick_hint(0.05)
	_tick_hint(0.05)
	var v_again := _hint.modulate.a > 0.5
	print("[selftest] hint cycle: wait→", v_wait, " show→", v_show, " hold→", v_hold, " after→", v_after, " again→", v_again,
		"  (first=", HINT_FIRST, "s show=", HINT_SHOW, "s gap=", HINT_GAP, "s)")
	ok = ok and not v_wait and v_show and v_hold and not v_after and v_again

	# 4b) 桌面互动（v3）：命中测试 / 电视换台 / 待机开关 / 画面模式 / 天线 / 七件小物 + 三个抽屉 / 真实输入路由
	_hint_mode = "hide"
	_hint_alpha = 0.0
	_hint_target = 0.0
	_apply_hint()
	_tv_show.clear_force()
	_tv_show.restart()
	_tv_show.skip_boot()
	_tv_show._t = 0.0
	_refresh_hit_rects()
	var hit_screen := _hit_test((_hit_rects["tv_screen"] as Rect2).get_center())
	var hit_kl := _hit_test((_hit_rects["tv_knob_l"] as Rect2).get_center())
	var hit_kr := _hit_test((_hit_rects["tv_knob_r"] as Rect2).get_center())
	var hit_pw := _hit_test((_hit_rects["tv_power"] as Rect2).get_center())
	var hit_ant := _hit_test((_hit_rects["tv_antenna"] as Rect2).get_center())
	var hit_milk := _hit_test((_hit_rects["milk"] as Rect2).get_center())
	var hit_pot := _hit_test((_hit_rects["pot"] as Rect2).get_center())
	var hit_dr2 := _hit_test((_hit_rects["drawer_2"] as Rect2).get_center())
	print("[selftest] interact hits: screen=", hit_screen, " knob_l=", hit_kl, " knob_r=", hit_kr, " power=", hit_pw,
		" antenna=", hit_ant, " milk=", hit_milk, " pot=", hit_pot, " drawer2=", hit_dr2)
	ok = ok and hit_screen == "tv_screen" and hit_kl == "tv_knob_l" and hit_kr == "tv_knob_r" and hit_pw == "tv_power"
	ok = ok and hit_ant == "tv_antenna" and hit_milk == "milk" and hit_pot == "pot" and hit_dr2 == "drawer_2"

	# 电视换台：右旋钮下一台 → 右键上一台 → 屏幕下一台 → 再下一台到天气预报；每步都有 0.24s 雪花过场 + 频道 OSD
	var ch0 := String(_tv_show.current_state().id)
	_trigger_target("tv_knob_r", (_hit_rects["tv_knob_r"] as Rect2).get_center())
	var ch1 := String(_tv_show.current_state().id)
	var osd1: Dictionary = _tv_show._osd_channel.duplicate()
	var sw1 := float(_tv_show._switch_t) > 0.0
	_trigger_tv_channel(-1)
	var ch_prev := String(_tv_show.current_state().id)
	_trigger_target("tv_screen", (_hit_rects["tv_screen"] as Rect2).get_center())
	var ch2 := String(_tv_show.current_state().id)
	_trigger_target("tv_knob_r", (_hit_rects["tv_knob_r"] as Rect2).get_center())
	var ch3 := String(_tv_show.current_state().id)
	var osd3: Dictionary = _tv_show._osd_channel.duplicate()
	var knob_r_moved := false
	for i in 20:
		await get_tree().process_frame
		if _knob_r.rotation.z != _knob_r_home.z:
			knob_r_moved = true
			break
	print("[selftest] tv switch: ", ch0, " → ", ch1, " (CH ", osd1.get("num", "--"), " ", osd1.get("name", ""), " 静态=", sw1, ") → 上一台 ",
		ch_prev, " → 屏幕 ", ch2, " → 下一台 ", ch3, " (CH ", osd3.get("num", "--"), " ", osd3.get("name", ""), ") 旋钮动=", knob_r_moved)
	ok = ok and ch0 == "title" and ch1 == "news" and ch_prev == "title" and ch2 == "news" and ch3 == "weather"
	ok = ok and String(osd1.get("num", "")) == "01" and String(osd1.get("name", "")) == "未刊新闻"
	ok = ok and String(osd3.get("num", "")) == "02" and sw1 and knob_r_moved

	# 电源：电源灯待机 / 开机；待机时悬停换台目标会提示「打开电视」，点它先开机
	_tv_show.restart()
	_tv_show.skip_boot()
	var pw0: bool = _tv_show.is_powered()
	_trigger_target("tv_power", (_hit_rects["tv_power"] as Rect2).get_center())
	var pw1: bool = _tv_show.is_powered()
	var off_id := String(_tv_show.current_state().id)
	var off_info := _hover_info("tv_screen")
	_trigger_target("tv_power", (_hit_rects["tv_power"] as Rect2).get_center())
	var pw2: bool = _tv_show.is_powered()
	var boot1 := String(_tv_show.current_state().id)
	_tv_show.set_power(false, false)
	var pw3: bool = _tv_show.is_powered()
	_trigger_target("tv_screen", (_hit_rects["tv_screen"] as Rect2).get_center())
	var pw4: bool = _tv_show.is_powered()
	var boot2 := String(_tv_show.current_state().id)
	print("[selftest] tv power: ", pw0, " → ", pw1, " (state=", off_id, ", hover=", off_info.get("label", ""), ") → ", pw2, " (", boot1, ") → 待机点屏幕 → ", pw4, " (", boot2, ")")
	ok = ok and pw0 and not pw1 and off_id == "black" and String(off_info.get("label", "")) == "打开电视"
	ok = ok and pw2 and boot1 == "boot" and not pw3 and pw4 and boot2 == "boot"

	# 画面模式：左旋钮 标准 → 暖光 → 冷调 → 标准
	_tv_show.skip_boot()
	var pm0 := _tv_pic_mode
	_trigger_target("tv_knob_l", (_hit_rects["tv_knob_l"] as Rect2).get_center())
	var pm1 := _tv_pic_mode
	_trigger_target("tv_knob_l", (_hit_rects["tv_knob_l"] as Rect2).get_center())
	var pm2 := _tv_pic_mode
	_trigger_target("tv_knob_l", (_hit_rects["tv_knob_l"] as Rect2).get_center())
	var pm3 := _tv_pic_mode
	var knob_l_moved := false
	for i in 20:
		await get_tree().process_frame
		if _knob_l.rotation.z != _knob_l_home.z:
			knob_l_moved = true
			break
	print("[selftest] tv picture: ", pm0, " → ", pm1, " (", PIC_NAMES[pm1], ") → ", pm2, " (", PIC_NAMES[pm2], ") → ", pm3, " (", PIC_NAMES[pm3], ") 旋钮动=", knob_l_moved)
	ok = ok and pm0 == 0 and pm1 == 1 and pm2 == 2 and pm3 == 0 and knob_l_moved

	# r18：频道节目音循环（换台跟着换）
	_tv_show.skip_boot()
	_tv_show._t = 0.0
	await get_tree().create_timer(0.30).timeout
	var r18_id := String(_tv_show.current_state().id)
	var r18_key := String(_snd.call("tv_program_current"))
	var r18_ps: Dictionary = _snd.call("tv_program_state")
	var r18_prog_ok: bool = r18_key == "tv_prog_" + r18_id and bool(r18_ps.get("playing", false)) and bool(r18_ps.get("three_d", false))
	_trigger_tv_channel(1)
	await get_tree().create_timer(0.40).timeout
	var r18_id2 := String(_tv_show.current_state().id)
	var r18_key2 := String(_snd.call("tv_program_current"))
	var r18_prog_follow: bool = r18_id2 != r18_id and r18_key2 == "tv_prog_" + r18_id2
	print("[selftest] r18 tv program bed: ", r18_id, "→", r18_key, " (playing=", r18_ps.get("playing"), " 3d=", r18_ps.get("three_d"), " vol_db=", snappedf(float(r18_ps.get("volume_db", -80.0)), 0.01), ") → 换台 ",
		r18_id2, "→", r18_key2)
	ok = ok and r18_prog_ok and r18_prog_follow

	# 七件小物 + 三个抽屉 + 天线：全部触发一次，0.11s 后检查各自在动；再全部复位
	_reset_interactions()
	_tv_show.restart()
	_tv_show.skip_boot()
	_tv_show._t = 0.0
	_refresh_hit_rects()
	var milk_home: Vector3 = _hprop("milk", 0, "pos")
	var mug_home: Vector3 = _hprop("mug", 0, "pos")
	var paper4_home: Vector3 = _hprop("paper", 2, "pos")
	var cup_y_home: Vector3 = _hprop("cup", 2, "pos")
	var book_b_home: Vector3 = _hprop("book", 1, "pos")
	var pencil_home: Vector3 = _hprop("pencil", 0, "pos")
	var drawer_home: Vector3 = _hprop("drawer_2", 0, "pos")
	var ant_home: Vector3 = _hprop("antenna", 0, "rot")
	for pid in ["milk", "mug", "paper", "cup", "book", "pencil", "pot", "drawer_1", "drawer_2", "drawer_3", "tv_antenna"]:
		_trigger_target(pid, (_hit_rects[pid] as Rect2).get_center())
	await get_tree().create_timer(0.11).timeout
	var milk_up := _pnode("草莓牛奶").position.y - milk_home.y
	var mug_up := _pnode("马克杯").position.y - mug_home.y
	var paper_up := _pnode("稿纸堆/纸_4").position.y - paper4_home.y
	var cup_up := _pnode("笔筒/铅笔_黄").position.y - cup_y_home.y
	var book_up := _pnode("书堆/书_蓝_封").position.y - book_b_home.y
	var pencil_up := _pnode("铅笔").position.y - pencil_home.y
	var flower_sx := _pnode("小盆栽/花").scale.x
	var drawer_dz := _pnode("书桌/抽屉_2").position.z - drawer_home.z
	var ant_dz := absf(_pnode("电视/天线_左").rotation.z - ant_home.z)
	var signal_on := float(_tv_show._signal_t) > 0.0
	var n_callouts := int(_overlay.call("callout_count"))
	var n_particles := int(_overlay.call("particle_count"))
	print("[selftest] props: milk↑", snappedf(milk_up, 0.01), " mug↑", snappedf(mug_up, 0.01), " paper↑", snappedf(paper_up, 0.01),
		" cup↑", snappedf(cup_up, 0.01), " book↑", snappedf(book_up, 0.01), " pencil↑", snappedf(pencil_up, 0.01),
		" flower×", snappedf(flower_sx, 0.01), " drawer→", snappedf(drawer_dz, 0.01), " antennaΔ", snappedf(ant_dz, 0.01),
		" signal=", signal_on, " callouts=", n_callouts, " particles=", n_particles)
	ok = ok and milk_up > 0.05 and mug_up > 0.03 and paper_up > 0.03 and cup_up > 0.02 and book_up > 0.015
	ok = ok and pencil_up > 0.05 and flower_sx > 1.08 and drawer_dz > 0.04 and ant_dz > 0.02 and signal_on
	ok = ok and n_callouts >= 6 and n_particles > 20
	_reset_interactions()
	_tv_show.restart()
	_tv_show.skip_boot()
	_tv_show.clear_force()
	var reset_ok := _pnode("草莓牛奶").position.distance_to(milk_home) < 0.001 and _pnode("小盆栽/花").scale.distance_to(Vector3.ONE) < 0.001
	reset_ok = reset_ok and _pnode("书桌/抽屉_2").position.distance_to(drawer_home) < 0.001
	reset_ok = reset_ok and _pnode("电视/天线_左").rotation.distance_to(ant_home) < 0.001
	reset_ok = reset_ok and _pnode("电视/旋钮_右").rotation.distance_to(_knob_r_home) < 0.001 and _screen.scale.distance_to(Vector3.ONE) < 0.001
	reset_ok = reset_ok and int(_overlay.call("callout_count")) == 0 and not bool(_overlay.call("hover_visible"))
	print("[selftest] interact reset: ", reset_ok, "  callouts=", int(_overlay.call("callout_count")))
	ok = ok and reset_ok

	# 真实输入路由：push_input 鼠标移动到牛奶 → 悬停命中；左键按下 → 只触发牛奶动画，不会进入游戏
	_refresh_hit_rects()
	_test_allow_mouse = true
	var c_milk: Vector2 = (_hit_rects["milk"] as Rect2).get_center()
	var ev_mm := InputEventMouseMotion.new()
	ev_mm.position = c_milk
	ev_mm.global_position = c_milk
	ev_mm.relative = Vector2(14.0, 0.0)
	_test_synth = true
	get_viewport().push_input(ev_mm, true)
	_test_synth = false
	_test_allow_mouse = false
	await get_tree().create_timer(0.07).timeout
	var input_hover_ok := _hover_id == "milk" and bool(_overlay.call("hover_visible"))
	var hover_at_check := _hover_id
	var milk_y0 := _pnode("草莓牛奶").position.y
	var ev_dn := InputEventMouseButton.new()
	ev_dn.button_index = MOUSE_BUTTON_LEFT
	ev_dn.button_mask = MOUSE_BUTTON_MASK_LEFT
	ev_dn.pressed = true
	ev_dn.position = c_milk
	ev_dn.global_position = c_milk
	var ev_up := InputEventMouseButton.new()
	ev_up.button_index = MOUSE_BUTTON_LEFT
	ev_up.pressed = false
	ev_up.position = c_milk
	ev_up.global_position = c_milk
	_test_allow_mouse = true
	_test_synth = true
	get_viewport().push_input(ev_dn, true)
	get_viewport().push_input(ev_up, true)
	_test_synth = false
	_test_allow_mouse = false
	await get_tree().create_timer(0.08).timeout
	var input_click_ok := _pnode("草莓牛奶").position.y > milk_y0 + 0.02 and not _starting and not _in_chapter
	print("[selftest] input route: hover_at_check=", hover_at_check, " hover_ok=", input_hover_ok, " click_milk↑=", snappedf(_pnode("草莓牛奶").position.y - milk_y0, 0.01), " not_started=", not _starting and not _in_chapter)
	ok = ok and input_hover_ok and input_click_ok
	_reset_interactions()
	_tv_show.restart()
	_tv_show.skip_boot()
	_tv_show.clear_force()

	# ===== 4c) v4 桌面扩展：更多频道 / 抽屉可拉开 / 长按拖动 / 垃圾桶 + 纸张展开 / 窗户与天气 =====
	_reset_interactions()
	_tv_show.restart()
	_tv_show.skip_boot()
	_tv_show.clear_force()
	var desk_file := ProgressCache.desk_layout_path()
	if FileAccess.file_exists(desk_file):
		DirAccess.remove_absolute(desk_file)
	_refresh_hit_rects()
	var ok4c := true

	# (1) 电视频道：手动换台能绕完 11 个台，其中 5 个是新频道
	_tv_show.restart()
	_tv_show.skip_boot()
	_tv_show._t = 0.0
	var ch_seen: Array = []
	for i in 11:
		var cc: Dictionary = _tv_show.switch_channel(1)
		ch_seen.append(String(cc.get("name", "")))
	var ch_new_ok := ch_seen.has("未刊音乐") and ch_seen.has("山海纪行") and ch_seen.has("深夜食堂") and ch_seen.has("校园体育") and ch_seen.has("电视购物")
	print("[selftest] v4 tv channels(", _tv_show.CHANNEL_SEQ.size(), "): ", ch_seen)
	ok4c = ok4c and _tv_show.CHANNEL_SEQ.size() == 11 and ch_new_ok
	_tv_show.restart()
	_tv_show.skip_boot()
	_tv_show.clear_force()

	# (2) 抽屉：拉出 → 整只抽屉滑出 + 前倾 + 托盘内容一起出来 + 相机聚焦；可同时开多只；再点收回
	_reset_interactions()
	_refresh_hit_rects()
	var d2 := _pnode("书桌/抽屉_2")
	var d2_home: Vector3 = _drawer_home["drawer_2"]
	var d2_meshes := d2.find_children("*", "MeshInstance3D", true, false).size() if d2 != null else 0
	var home_cam_size := _cam_home_size
	var dr_hit := ""
	if _hit_rects.has("drawer_2"):
		dr_hit = _hit_test((_hit_rects["drawer_2"] as Rect2).get_center())
	_toggle_drawer("drawer_2", Vector2(640.0, 650.0))
	await get_tree().create_timer(0.62).timeout
	var d2_slide := d2.position.z - d2_home.z
	var d2_tilt := rad_to_deg(d2.rotation.x)
	var cam_focus_open := _cam_focus_target
	var cam_zoom_open := _cam.size - home_cam_size
	var hover_open := _hover_info("drawer_2")
	_toggle_drawer("drawer_1", Vector2(300.0, 650.0))
	await get_tree().create_timer(0.62).timeout
	var both_open := bool(_drawer_open["drawer_1"]) and bool(_drawer_open["drawer_2"])
	var focus_left := _cam_focus_target.x
	var d1_slide := _pnode("书桌/抽屉_1").position.z - (_drawer_home["drawer_1"] as Vector3).z
	var d2_stays := absf((_pnode("书桌/抽屉_2").position.z - d2_home.z) - d2_slide) < 0.01
	_toggle_drawer("drawer_1")
	_toggle_drawer("drawer_2")
	await get_tree().create_timer(0.42).timeout
	var focus_closed := _drawer_focus_id == "" and _cam_focus_target.length() < 0.0001
	var d2_back := _pnode("书桌/抽屉_2").position.distance_to(d2_home) < 0.001
	_reset_interactions()
	await get_tree().process_frame
	print("[selftest] v4 drawer: hit=", dr_hit, " slide=", snappedf(d2_slide, 0.01), " tilt=", snappedf(d2_tilt, 1.0), " meshes=", d2_meshes,
		" focus=", cam_focus_open, " zoom=", snappedf(cam_zoom_open, 0.01), " hover=", hover_open.get("label", ""),
		" both=", both_open, " d1_slide=", snappedf(d1_slide, 0.01), " focus_left=", snappedf(focus_left, 0.01), " d2_stays=", d2_stays,
		" focus_closed=", focus_closed, " back=", d2_back)
	ok4c = ok4c and dr_hit == "drawer_2" and d2_slide > 0.7 and d2_tilt > 10.0 and d2_meshes >= 16
	ok4c = ok4c and cam_focus_open.y < -0.4 and cam_focus_open.z > 0.3 and cam_zoom_open > 0.2
	ok4c = ok4c and String(hover_open.get("label", "")) == "抽屉 · 开着"
	ok4c = ok4c and both_open and d1_slide > 0.7 and focus_left < -0.35 and d2_stays and focus_closed and d2_back

	# (3) 长按拖动：按下 0.24s 只有进度环不触发点击；按住 0.42s 后拿起；移动跟随；松手落位并写盘；短按仍走普通点击
	_reset_interactions()
	_tv_show.restart()
	_tv_show.skip_boot()
	_tv_show.clear_force()
	_refresh_hit_rects()
	_test_allow_mouse = true
	var milk_spawn: Vector3 = _prop_spawn["milk"]
	var milk_n := _pnode("草莓牛奶")
	var c_milk2: Vector2 = (_hit_rects["milk"] as Rect2).get_center()
	var ev_d2 := InputEventMouseButton.new()
	ev_d2.button_index = MOUSE_BUTTON_LEFT
	ev_d2.button_mask = MOUSE_BUTTON_MASK_LEFT
	ev_d2.pressed = true
	ev_d2.position = c_milk2
	ev_d2.global_position = c_milk2
	_test_synth = true
	get_viewport().push_input(ev_d2, true)
	_test_synth = false
	await get_tree().create_timer(0.24).timeout
	var press_ok := _press_id == "milk" and _dragging_id == ""
	var hold_ring := _overlay != null and bool(_overlay.get("_hold_on"))
	var milk_still := milk_n.position.distance_to(milk_spawn) < 0.001
	await get_tree().create_timer(0.30).timeout
	var picked := _dragging_id == "milk"
	var ring_gone := _overlay == null or not bool(_overlay.get("_hold_on"))
	var lift := milk_n.position.y - milk_spawn.y
	var target_mouse := c_milk2 + Vector2(110.0, 34.0)
	var ev_dm := InputEventMouseMotion.new()
	ev_dm.position = target_mouse
	ev_dm.global_position = target_mouse
	ev_dm.relative = Vector2(110.0, 34.0)
	ev_dm.button_mask = MOUSE_BUTTON_MASK_LEFT
	_test_synth = true
	get_viewport().push_input(ev_dm, true)
	_test_synth = false
	await get_tree().process_frame
	await get_tree().process_frame
	var dragged_world := milk_n.position
	var drag_moved := Vector2(dragged_world.x - milk_spawn.x, dragged_world.z - milk_spawn.z).length()
	var ev_up2 := InputEventMouseButton.new()
	ev_up2.button_index = MOUSE_BUTTON_LEFT
	ev_up2.pressed = false
	ev_up2.position = target_mouse
	ev_up2.global_position = target_mouse
	_test_synth = true
	get_viewport().push_input(ev_up2, true)
	_test_synth = false
	_test_allow_mouse = false
	await get_tree().create_timer(0.42).timeout
	var milk_new_home: Vector3 = _hprop("milk", 0, "pos")
	var dropped_ok := _dragging_id == "" and Vector2(milk_new_home.x - milk_spawn.x, milk_new_home.z - milk_spawn.z).length() > 0.25
	var node_at_home := milk_n.position.distance_to(milk_new_home) < 0.02
	var saved: Dictionary = ProgressCache.load_desk_layout()
	var saved_props: Dictionary = saved.get("props", {})
	var saved_milk: Array = []
	if saved_props.get("milk", null) is Array:
		saved_milk = saved_props.get("milk")
	var saved_ok := saved_milk.size() == 2 and absf(float(saved_milk[0]) - milk_new_home.x) < 0.01 and absf(float(saved_milk[1]) - milk_new_home.z) < 0.01
	var c_milk3: Vector2 = (_hit_rects["milk"] as Rect2).get_center()
	var y_before_tap := milk_n.position.y
	var tap_d := InputEventMouseButton.new()
	tap_d.button_index = MOUSE_BUTTON_LEFT
	tap_d.pressed = true
	tap_d.position = c_milk3
	tap_d.global_position = c_milk3
	var tap_u := InputEventMouseButton.new()
	tap_u.button_index = MOUSE_BUTTON_LEFT
	tap_u.pressed = false
	tap_u.position = c_milk3
	tap_u.global_position = c_milk3
	_test_allow_mouse = true
	_test_synth = true
	get_viewport().push_input(tap_d, true)
	get_viewport().push_input(tap_u, true)
	_test_synth = false
	_test_allow_mouse = false
	await get_tree().create_timer(0.09).timeout
	var tap_ok := milk_n.position.y > y_before_tap + 0.02 and _dragging_id == ""
	print("[selftest] v4 drag: press=", press_ok, " ring=", hold_ring, " still=", milk_still, " picked=", picked, " lift=", snappedf(lift, 0.01),
		" ring_gone=", ring_gone, " moved=", snappedf(drag_moved, 0.01), " new_home=", milk_new_home, " dropped=", dropped_ok,
		" at_home=", node_at_home, " saved=", saved_milk, " tap_ok=", tap_ok)
	ok4c = ok4c and press_ok and hold_ring and milk_still and picked and lift > 0.08 and ring_gone
	ok4c = ok4c and drag_moved > 0.2 and dropped_ok and node_at_home and saved_ok and tap_ok
	# 复原：清掉补间，把牛奶放回原始位置并写盘 → 布置记录里不再有 milk
	_clear_prop("milk")
	_place_prop("milk", milk_spawn.x, milk_spawn.z, false, true)
	await get_tree().process_frame
	var restored_layout: Dictionary = ProgressCache.load_desk_layout()
	var layout_clean := (restored_layout.get("props", {}) as Dictionary).is_empty()
	ok4c = ok4c and layout_clean

	# (4) 垃圾桶：倒出 → 纸团点开阅读 → 合上纸团回来 → 捡起瓶盖消失 → 再点桶收回
	_reset_interactions()
	_tv_show.restart()
	_tv_show.skip_boot()
	_tv_show.clear_force()
	_refresh_hit_rects()
	var tb_rect: Rect2 = _hit_rects.get("trash_bin", Rect2())
	var tb_hit := ""
	if tb_rect.size.x > 0.0:
		tb_hit = _hit_test(tb_rect.get_center())
	var trash_hidden0 := 0
	for tid in TRASH_IDS:
		var tn := _trash_item_node(tid)
		if tn == null or not tn.visible:
			trash_hidden0 += 1
	var trash_targets_ready := _target_order.has("trash_bin") and _target_order.has("trash_paper_1") and _target_order.has("trash_cap") and _target_order.has("trash_eraser")
	_trigger_target("trash_bin", tb_rect.get_center())
	await get_tree().create_timer(0.95).timeout
	var trash_vis := 0
	for tid in TRASH_IDS:
		var tn2 := _trash_item_node(tid)
		if tn2 != null and tn2.visible:
			trash_vis += 1
	_refresh_hit_rects()
	var p1_rect: Rect2 = _hit_rects.get("trash_paper_1", Rect2())
	var p1_center := p1_rect.get_center()
	var p1_hit := p1_rect.size.x > 0.0 and _hit_test(p1_center) == "trash_paper_1"
	var cap_rect: Rect2 = _hit_rects.get("trash_cap", Rect2())
	var cap_hit := cap_rect.size.x > 0.0 and _hit_test(cap_rect.get_center()) == "trash_cap"
	var er_rect: Rect2 = _hit_rects.get("trash_eraser", Rect2())
	var er_what0 := "<none>"
	if er_rect.size.x > 0.0:
		er_what0 = _hit_test(er_rect.get_center())
	var er_hit := er_rect.size.x > 0.0 and er_what0 == "trash_eraser"
	_trigger_target("trash_paper_1", p1_center)
	await get_tree().create_timer(0.36).timeout
	var paper_open1 := _paper_open and _paper_layer != null and _paper_layer.visible and bool(_paper_layer.get("paper_open"))
	var paper_anim1 := float(_paper_layer.get("_anim")) if _paper_layer != null else 0.0
	var ball_hidden_while_reading := _trash_item_node("trash_paper_1") != null and not _trash_item_node("trash_paper_1").visible
	var can_interact_while_paper := _can_interact()
	_close_paper()
	await get_tree().create_timer(0.45).timeout
	var paper_closed1 := not _paper_open and _paper_layer != null and not _paper_layer.visible
	var ball_back := _trash_item_node("trash_paper_1") != null and _trash_item_node("trash_paper_1").visible
	_refresh_hit_rects()
	cap_rect = _hit_rects.get("trash_cap", Rect2())
	_trigger_target("trash_cap", cap_rect.get_center())
	var cap_gone_flag := bool(_trash_gone.get("trash_cap", false))
	await get_tree().create_timer(0.48).timeout
	var cap_hidden := _trash_item_node("trash_cap") != null and not _trash_item_node("trash_cap").visible
	tb_rect = _hit_rects.get("trash_bin", Rect2())
	_trigger_target("trash_bin", tb_rect.get_center())
	await get_tree().create_timer(0.95).timeout
	var all_hidden_again := true
	for tid in TRASH_IDS:
		var tn3 := _trash_item_node(tid)
		if tn3 != null and tn3.visible:
			all_hidden_again = false
	var gather_ok := not _trash_open and _trash_gone.is_empty() and all_hidden_again and not _trash_busy
	print("[selftest] v4 trash: hit=", tb_hit, " hidden0=", trash_hidden0, " targets=", trash_targets_ready, " vis=", trash_vis,
		" paper1_hit=", p1_hit, " cap_hit=", cap_hit, " eraser_hit=", er_hit, " er_what0=", er_what0,
		" paper=", paper_open1, " anim=", snappedf(paper_anim1, 0.01), " ball_hidden=", ball_hidden_while_reading, " can_interact=", can_interact_while_paper,
		" closed=", paper_closed1, " ball_back=", ball_back, " cap_gone=", cap_gone_flag, "/", cap_hidden, " gather=", gather_ok)
	ok4c = ok4c and tb_hit == "trash_bin" and trash_hidden0 == 5 and trash_targets_ready and trash_vis == 5
	ok4c = ok4c and p1_hit and cap_hit and er_hit
	ok4c = ok4c and paper_open1 and paper_anim1 > 0.95 and ball_hidden_while_reading and not can_interact_while_paper
	ok4c = ok4c and paper_closed1 and ball_back and cap_gone_flag and cap_hidden and gather_ok

	# (5) 窗户与天气：13 种天气 / 玻璃贴天气视口 / 窗外光随天气变化 / 点窗户开面板 → 选台风 → 换一换 → 飘雪 → Esc 只关面板
	_reset_interactions()
	_refresh_hit_rects()
	var win_rect: Rect2 = _hit_rects.get("window", Rect2())
	var win_hit := ""
	if win_rect.size.x > 0.0:
		win_hit = _hit_test(win_rect.get_center())
	var weather_count := 0
	var seasons_n := 0
	if _weather_show != null and is_instance_valid(_weather_show):
		var allw: Variant = _weather_show.get("WEATHERS")
		if allw is Dictionary:
			weather_count = (allw as Dictionary).size()
		var so: Variant = _weather_show.get("SEASON_ORDER")
		if so is Array:
			seasons_n = (so as Array).size()
	var glass_ok := _glass_mat != null and _glass_mat.albedo_texture != null
	var glass_is_viewport := _glass_mat != null and _glass_mat.albedo_texture is ViewportTexture
	# r16：天气每次启动随机 —— 先钉回默认晴天作基准；r19：从窗帘全开开始测三态
	_set_curtain_state(CURTAIN_STATE_OPEN, true, true)
	_apply_weather(WEATHER_DEFAULT, true, false)
	await get_tree().create_timer(0.45).timeout
	var w0 := _weather_id
	var e0 := _wl_energy
	_trigger_target("window", win_rect.get_center())
	await get_tree().process_frame
	# r19：点一下窗户 → 半拉帘（0.55 ≈ 50%～60% 合拢，中间留一道帘缝）；不再弹天气面板
	var panel_open := _weather_open and _weather_panel != null and _weather_panel.visible
	var curtain_state_half := _curtain_state
	var curtain_target_half := _curtain_target
	var can_after_click := _can_interact()
	var saved_c_half := int(ProgressCache.load_desk_layout().get("curtain_state", -1))
	var saved_c_half_legacy := int(ProgressCache.load_desk_layout().get("curtain", -1))
	_apply_weather("summer_typhoon", true, false)
	await get_tree().create_timer(0.42).timeout
	var w1 := _weather_id
	var meta1: Dictionary = {}
	if _weather_show != null and is_instance_valid(_weather_show):
		meta1 = _weather_show.call("current_meta") as Dictionary
	var e1 := _wl_energy
	var saved_w := String(ProgressCache.load_desk_layout().get("weather", "none"))
	_randomize_weather(false)
	await get_tree().process_frame
	var w_rand := _weather_id
	var rand_ok := w_rand != w1 and w_rand != ""
	_apply_weather("winter_snow", true, false)
	await get_tree().create_timer(0.42).timeout
	var e2 := _wl_energy
	var w_snow := _weather_id
	var light_ok := _window_light != null
	# r19：再点一下 → 全关（1.0，curtain_state=2 / curtain=1）；第三下 → 全开（0.0，curtain_state=0 / curtain=0）
	_trigger_target("window", win_rect.get_center())
	await get_tree().process_frame
	var curtain_state_closed := _curtain_state
	var curtain_target_closed := _curtain_target
	var saved_c_closed := int(ProgressCache.load_desk_layout().get("curtain_state", -1))
	var saved_c_closed_legacy := int(ProgressCache.load_desk_layout().get("curtain", -1))
	_trigger_target("window", win_rect.get_center())
	await get_tree().process_frame
	var curtain_state_open := _curtain_state
	var curtain_target_open := _curtain_target
	var saved_c_open := int(ProgressCache.load_desk_layout().get("curtain_state", -1))
	var saved_c_open_legacy := int(ProgressCache.load_desk_layout().get("curtain", -1))
	# r19：三态的悬停文案（半拉 → 标签带「半拉帘」、副标题提示「全部拉上」；全关 → 标签带「已拉上」、副标题提示「拉开窗帘」）
	_set_curtain_state(CURTAIN_STATE_HALF, true, false)
	_hover_id = "window"
	var hov_c_half := _hover_info("window")
	var curtain_hover_half := String(hov_c_half.get("label", "")) + "|" + String(hov_c_half.get("sub", ""))
	_clear_hover()
	_set_curtain_state(CURTAIN_STATE_CLOSED, true, true)
	_hover_id = "window"
	var hov_c_closed := _hover_info("window")
	var curtain_hover_closed := String(hov_c_closed.get("label", "")) + "|" + String(hov_c_closed.get("sub", ""))
	_clear_hover()
	var modal_hidden := not _modal.visible
	_apply_weather(WEATHER_DEFAULT, true, false)
	await get_tree().process_frame
	var w_back := _weather_id
	_reset_interactions()
	_set_curtain_closed(false, true, true)
	print("[selftest] v4 weather: hit=", win_hit, " kinds=", weather_count, " seasons=", seasons_n, " glass=", glass_ok, "/", glass_is_viewport,
		" w0=", w0, " e0=", snappedf(e0, 0.01), " panel=", panel_open,
		" curtain3=", curtain_state_half, "/", snappedf(curtain_target_half, 0.01), "→", curtain_state_closed, "/", snappedf(curtain_target_closed, 0.01), "→", curtain_state_open, "/", snappedf(curtain_target_open, 0.01),
		" can=", can_after_click, " saved_c=", saved_c_half, "/", saved_c_half_legacy, "→", saved_c_closed, "/", saved_c_closed_legacy, "→", saved_c_open, "/", saved_c_open_legacy,
		" hover_half=", curtain_hover_half, " hover_closed=", curtain_hover_closed,
		" pick=", w1, " e1=", snappedf(e1, 0.01), " note=", String(meta1.get("name", "")), " saved_w=", saved_w,
		" rand=", w_rand, "/", rand_ok, " snow=", w_snow, " e2=", snappedf(e2, 0.01), " light=", light_ok, " modal=", modal_hidden,
		" back=", w_back)
	ok4c = ok4c and win_hit == "window" and weather_count == 13 and seasons_n == 4 and glass_ok and glass_is_viewport
	ok4c = ok4c and w0 == "spring_sun" and not panel_open and can_after_click
	ok4c = ok4c and curtain_state_half == CURTAIN_STATE_HALF and absf(curtain_target_half - CURTAIN_HALF_T) < 0.01 and saved_c_half == 1 and saved_c_half_legacy == 0
	ok4c = ok4c and curtain_state_closed == CURTAIN_STATE_CLOSED and curtain_target_closed > 0.99 and saved_c_closed == 2 and saved_c_closed_legacy == 1
	ok4c = ok4c and curtain_state_open == CURTAIN_STATE_OPEN and curtain_target_open < 0.01 and saved_c_open == 0 and saved_c_open_legacy == 0
	ok4c = ok4c and curtain_hover_half.contains("半拉帘") and curtain_hover_half.contains("全部拉上") and curtain_hover_closed.contains("已拉上") and curtain_hover_closed.contains("拉开窗帘")
	ok4c = ok4c and w1 == "summer_typhoon" and String(meta1.get("name", "")) == "刮台风" and e1 < e0 - 0.1 and saved_w == "none"
	ok4c = ok4c and rand_ok and w_snow == "winter_snow" and e2 > e1 + 0.1 and light_ok and modal_hidden and w_back == "spring_sun"
	ok = ok and ok4c
	print("[selftest] v4 section 4c: ", "PASS" if ok4c else "FAIL")

	# (4d) r15：窗外风景跟随现实时间——默认跟随系统时钟；12:00 最亮 / 22:00 入夜压暗 / 18:09 黄昏；面板与悬停文案带时刻
	var ok4d := true
	if _weather_show != null and is_instance_valid(_weather_show) and _weather_show.has_method("set_clock_override") and _weather_show.has_method("real_time_meta"):
		_set_clock_follow_real(false)   # r19：先确保在跟随现实时间模式再测
		await get_tree().process_frame
		var sys_td := Time.get_time_dict_from_system()
		var sys_h := float(int(sys_td["hour"])) + float(int(sys_td["minute"])) / 60.0
		var rt_real: Dictionary = _weather_show.call("real_time_meta") as Dictionary
		var real_sync := rt_real.has("hour") and absf(float(rt_real.get("hour", -99.0)) - sys_h) < 0.05 and String(rt_real.get("clock", "")) != ""
		# 正午 12:00
		_weather_show.call("set_clock_override", 12.0)
		await get_tree().process_frame
		await get_tree().process_frame
		var rt_noon: Dictionary = _weather_show.call("real_time_meta") as Dictionary
		_refresh_weather_note()
		var note_noon := _weather_note.text if _weather_note != null else ""
		_hover_id = "window"
		var hov_noon := _hover_info("window")
		_clear_hover()
		var main_e_noon := _wk_key.light_energy if _wk_key != null else 0.0
		var amb_e_noon := _wk_env.ambient_light_energy if _wk_env != null else 0.0
		var win_e_noon := _window_light.light_energy if _window_light != null else 0.0
		# 深夜 22:00（等 0.4s 让窗外光的平滑过渡跟上）
		_weather_show.call("set_clock_override", 22.0)
		await get_tree().create_timer(0.4).timeout
		var rt_night: Dictionary = _weather_show.call("real_time_meta") as Dictionary
		_refresh_weather_note()
		var note_night := _weather_note.text if _weather_note != null else ""
		_hover_id = "window"
		var hov_night := _hover_info("window")
		_clear_hover()
		var main_e_night := _wk_key.light_energy if _wk_key != null else 0.0
		var amb_e_night := _wk_env.ambient_light_energy if _wk_env != null else 0.0
		var win_e_night := _window_light.light_energy if _window_light != null else 0.0
		var win_col_night := _window_light.light_color if _window_light != null else Color.BLACK
		# 黄昏 18:15
		_weather_show.call("set_clock_override", 18.25)
		await get_tree().process_frame
		await get_tree().process_frame
		var rt_dusk: Dictionary = _weather_show.call("real_time_meta") as Dictionary
		_hover_id = "window"
		var hov_dusk := _hover_info("window")
		_clear_hover()
		# 恢复：回到系统时钟
		_weather_show.call("clear_clock_override")
		await get_tree().process_frame
		var rt_back: Dictionary = _weather_show.call("real_time_meta") as Dictionary
		var noon_ok := absf(float(rt_noon.get("day_k", 0.0)) - 1.0) < 0.01 and float(rt_noon.get("night_w", 1.0)) < 0.01 and String(rt_noon.get("clock", "")) == "12:00" and String(rt_noon.get("phase", "")) == "正午"
		var night_ok := float(rt_night.get("night_w", 0.0)) > 0.9 and float(rt_night.get("day_k", 1.0)) < 0.01 and String(rt_night.get("clock", "")) == "22:00" and String(rt_night.get("phase", "")) == "夜晚" and bool(rt_night.get("is_night", false))
		var dusk_ok := float(rt_dusk.get("tw", 0.0)) > 0.6 and String(rt_dusk.get("phase", "")) == "黄昏" and String(rt_dusk.get("clock", "")) == "18:15"
		var lights_ok := main_e_noon > 0.55 and main_e_night < main_e_noon - 0.2 and amb_e_night < amb_e_noon - 0.05 and win_e_night < win_e_noon - 0.02 and win_col_night.b > win_col_night.r + 0.10
		var sub_noon := String(hov_noon.get("sub", ""))
		var sub_night := String(hov_night.get("sub", ""))
		var sub_dusk := String(hov_dusk.get("sub", ""))
		# r16：没有天气面板文案了 —— 时刻改由窗户悬停副标题「此刻 正午 12:00 · 点一下 · 拉上窗帘」承载
		var notes_ok := sub_noon.contains("12:00") and sub_noon.contains("正午") and sub_night.contains("22:00") and sub_night.contains("夜晚") and sub_dusk.contains("黄昏") and sub_dusk.contains("18:15") and sub_dusk.contains("点一下")
		var back_ok := absf(float(rt_back.get("hour", -99.0)) - sys_h) < 0.05
		ok4d = real_sync and noon_ok and night_ok and dusk_ok and lights_ok and notes_ok and back_ok
		print("[selftest] v4 realtime: sync=", real_sync, " noon=", String(rt_noon.get("clock", "")), "/", String(rt_noon.get("phase", "")), "/", snappedf(float(rt_noon.get("day_k", 0.0)), 0.01), "/", snappedf(float(rt_noon.get("night_w", 0.0)), 0.01),
			" night=", String(rt_night.get("clock", "")), "/", String(rt_night.get("phase", "")), "/", snappedf(float(rt_night.get("night_w", 0.0)), 0.01), "/", snappedf(float(rt_night.get("day_k", 0.0)), 0.01),
			" dusk=", String(rt_dusk.get("phase", "")), "/", snappedf(float(rt_dusk.get("tw", 0.0)), 0.01),
			" main_e=", snappedf(main_e_noon, 0.01), "->", snappedf(main_e_night, 0.01), " amb_e=", snappedf(amb_e_noon, 0.01), "->", snappedf(amb_e_night, 0.01),
			" win_e=", snappedf(win_e_noon, 0.01), "->", snappedf(win_e_night, 0.01), " win_col_night=", win_col_night.to_html(false),
			" note_noon=", note_noon, " note_night=", note_night, " hover_dusk=", String(hov_dusk.get("sub", "")), " back=", snappedf(float(rt_back.get("hour", -1.0)), 0.01), "/", snappedf(sys_h, 0.01))
	else:
		ok4d = false
		print("[selftest] v4 realtime: 缺少窗外天气脚本的时钟接口")
	ok = ok and ok4d
	print("[selftest] v4 section 4d: ", "PASS" if ok4d else "FAIL")

	# (4e) r19：挂钟 —— 3D 挂钟可命中 / 点开时间面板 / 手动调时（18:15 黄昏）窗口与指针同步 / 手动时间继续走 /
	#      ±时 ±分 生效 / 跟随现实时间回到系统时钟 / 存档记住模式
	var ok4e := true
	if _clock3d != null and _clock_panel != null and _weather_show != null and is_instance_valid(_weather_show) and _weather_show.has_method("set_manual_time") and _weather_show.has_method("follow_real_time"):
		_set_clock_follow_real(false)
		await get_tree().process_frame
		_refresh_hit_rects()
		var clk_rect: Rect2 = _hit_rects.get("clock", Rect2())
		var clk_hit := ""
		if clk_rect.size.x > 0.0:
			clk_hit = _hit_test(clk_rect.get_center())
		var mode0 := _weather_time_mode()
		# 点挂钟 → 打开时间面板（打开期间其余互动被挡住）
		_trigger_target("clock", clk_rect.get_center())
		await get_tree().process_frame
		var panel_vis := _clock_open and _clock_panel.visible
		var can_while_clock := _can_interact()
		# 快选 → 黄昏 18:15（切手动时间）
		_clock_preset(18.25)
		await get_tree().process_frame
		var rt_dusk_manual: Dictionary = _weather_show.call("real_time_meta") as Dictionary
		var mode_dusk := _weather_time_mode()
		var ui_time := _clock_ui_time.text if _clock_ui_time != null else ""
		var ui_mode := _clock_ui_mode.text if _clock_ui_mode != null else ""
		var hour_rot := _clock_hour_pivot.rotation.z if _clock_hour_pivot != null else 0.0
		var want_hour_rot := -fposmod(18.25, 12.0) / 12.0 * TAU
		var hand_ok := absf(fposmod(hour_rot - want_hour_rot + PI, TAU) - PI) < 0.03
		_hover_id = "clock"
		var hov_clock := _hover_info("clock")
		_clear_hover()
		var saved_tm := String(ProgressCache.load_desk_layout().get("time_mode", "none"))
		var saved_th := float(ProgressCache.load_desk_layout().get("time_h", -1.0))
		# 手动时间照常往前走：等 0.5s，时刻约增加 0.5/3600 小时
		var h_before := float((_weather_show.call("real_time_meta") as Dictionary).get("hour", 0.0))
		await get_tree().create_timer(0.5).timeout
		var rt_adv: Dictionary = _weather_show.call("real_time_meta") as Dictionary
		var h_after := float(rt_adv.get("hour", 0.0))
		var advance_ok := h_after > h_before + 0.00007 and h_after < h_before + 0.00045
		# +1 时 → 约 19:15；−5 分 → 约 19:10
		_adjust_clock(1.0, 0.0)
		await get_tree().process_frame
		var clk_plus: Dictionary = _weather_show.call("real_time_meta") as Dictionary
		var plus_ok := absf(float(clk_plus.get("hour", 0.0)) - 19.25) < 0.01
		_adjust_clock(0.0, -5.0)
		await get_tree().process_frame
		var clk_minus: Dictionary = _weather_show.call("real_time_meta") as Dictionary
		var minus_ok := absf(float(clk_minus.get("hour", 0.0)) - (19.25 - 5.0 / 60.0)) < 0.01
		# 跟随现实：切回系统时钟并存档为 real
		_set_clock_follow_real(true)
		await get_tree().process_frame
		var rt_follow: Dictionary = _weather_show.call("real_time_meta") as Dictionary
		var follow_mode := _weather_time_mode()
		var saved_tm_real := String(ProgressCache.load_desk_layout().get("time_mode", "none"))
		var sys_td2 := Time.get_time_dict_from_system()
		var sys_h2 := float(int(sys_td2["hour"])) + float(int(sys_td2["minute"])) / 60.0
		var follow_ok := follow_mode == "real" and absf(float(rt_follow.get("hour", -99.0)) - sys_h2) < 0.05 and saved_tm_real == "real"
		# 再点一次挂钟 → 面板已开就不再重复打开；关掉面板后恢复互动
		_close_clock_panel()
		await get_tree().process_frame
		var panel_closed := not _clock_open and not _clock_panel.visible and _can_interact()
		ok4e = clk_hit == "clock" and clk_rect.size.x > 0.0 and mode0 == "real" and panel_vis and not can_while_clock
		ok4e = ok4e and mode_dusk == "manual" and String(rt_dusk_manual.get("clock", "")) == "18:15" and String(rt_dusk_manual.get("phase", "")) == "黄昏"
		ok4e = ok4e and ui_time == "18:15" and ui_mode.contains("手动时间") and hand_ok and advance_ok and plus_ok and minus_ok
		ok4e = ok4e and String(hov_clock.get("label", "")).contains("18:15") and String(hov_clock.get("sub", "")).contains("手动时间")
		ok4e = ok4e and saved_tm == "manual" and absf(saved_th - 18.25) < 0.02 and follow_ok and panel_closed
		print("[selftest] r19 clock: hit=", clk_hit, " rect=", snappedf(clk_rect.size.x, 0.1), "x", snappedf(clk_rect.size.y, 0.1), " panel=", panel_vis, " can_blocked=", not can_while_clock,
			" mode0=", mode0, " dusk=", String(rt_dusk_manual.get("clock", "")), "/", String(rt_dusk_manual.get("phase", "")), "/", mode_dusk,
			" ui=", ui_time, "|", ui_mode, " hand=", hand_ok, " advance=", snappedf(h_after - h_before, 0.00001), "/", advance_ok,
			" +1h=", String(clk_plus.get("clock", "")), "/", plus_ok, " -5m=", String(clk_minus.get("clock", "")), "/", minus_ok,
			" saved=", saved_tm, "@", snappedf(saved_th, 0.01), " follow=", follow_mode, "/", follow_ok, " hover=", String(hov_clock.get("label", "")), "|", String(hov_clock.get("sub", "")), " closed=", panel_closed)
	else:
		ok4e = false
		print("[selftest] r19 clock: 缺少挂钟 3D / 面板 / 时钟接口")
	_reset_interactions()
	_set_clock_follow_real(true)
	ok = ok and ok4e
	print("[selftest] v4 section 4e: ", "PASS" if ok4e else "FAIL")

	# 5) 点击开始：花屏（0.38s）→ 黑屏（0.22s）→ 相机推向黑屏（1.15s，非线性三次缓入缓出）→ 遮罩缓出淡开（0.35s）露出 3D 试玩场
	#    固定时长约 2.1s（比原来的 4s 短一半），不随帧率变化；第 1 次进入，记进度
	_hint_mode = "hide"
	_hint_alpha = 0.0
	_hint_target = 0.0
	_apply_hint()
	var home_size := _cam.size
	var home_pos := _cam_home_pos
	var push_tgt: Dictionary = _push_target()
	var push_size: float = float(push_tgt.size)
	var t_enter0 := Time.get_ticks_msec()
	_start_game()
	var saw_glitch := false
	var saw_black := false
	var saw_push := false
	var enter_frames := 0
	var max_move := 0.0
	var max_curve_dev := 0.0
	var curve_err := 0.0
	var guard := 0
	while (not _in_chapter or _starting) and guard < 900:
		var sid := String(_tv_show.current_state().id)
		if sid == "glitch":
			saw_glitch = true
		elif sid == "black":
			saw_black = true
		if _enter_stage == "push" and _push_t > 0.02 and _push_t < 0.98:
			saw_push = true
			var k_exp := _ease_in_out_cubic(_push_t)
			max_curve_dev = maxf(max_curve_dev, absf(k_exp - _push_t))
			curve_err = maxf(curve_err, absf(_cam.size - lerpf(home_size, push_size, k_exp)))
		await get_tree().process_frame
		guard += 1
		enter_frames += 1
		max_move = maxf(max_move, _cam.position.distance_to(home_pos))
	var enter_ms := Time.get_ticks_msec() - t_enter0
	var content: Node3D = _content
	var entry1: Dictionary = ProgressCache.load_progress().get("entries", {}).get(CONTENT_ID, {})
	var player: CharacterBody3D = null
	var cam_node: Camera3D = null
	var pause_layer: CanvasLayer = null
	var no_hud := false
	if content != null:
		player = content.get_node_or_null("路人") as CharacterBody3D
		cam_node = content.get_node_or_null("相机") as Camera3D
		pause_layer = content.get_node_or_null("暂停层") as CanvasLayer
		no_hud = content.get_node_or_null("界面") == null
	var pause_hidden := pause_layer != null and not pause_layer.visible
	var title_hidden := not _btn_settings.is_visible_in_tree()
	# 地板已删除、改用四面空气墙（看不见的 StaticBody3D 边界墙）围住活动范围
	var floor_removed := content != null and content.get_node_or_null("黑平面") == null
	var air_node: Node = content.get_node_or_null("空气墙") if content != null else null
	var air_walls := 0
	if air_node != null:
		for ch in air_node.get_children():
			if ch is StaticBody3D and ch.get_child_count() > 0 and ch.get_child(0) is CollisionShape3D and (ch.get_child(0) as CollisionShape3D).shape is BoxShape3D:
				air_walls += 1
	print("[selftest] enter1: glitch=", saw_glitch, " black=", saw_black, " push=", saw_push, " ms=", enter_ms, " frames=", enter_frames,
		" curve_dev=", snappedf(max_curve_dev, 0.001), " curve_err=", snappedf(curve_err, 0.01), " cam_moved=", snappedf(max_move, 0.01),
		" cam_end=", snappedf(_cam.size, 0.001), " push_size=", snappedf(push_size, 0.001),
		" in_chapter=", _in_chapter, " content=", content != null, " starting=", _starting,
		" fade=", snappedf(_fade.modulate.a, 0.001), " title_hidden=", title_hidden, " player=", player != null, " cam3d=", cam_node != null,
		" cam_current=", cam_node.current if cam_node != null else false, " no_hud=", no_hud, " pause_hidden=", pause_hidden,
		" floor_removed=", floor_removed, " air_walls=", air_walls, " count=", entry1.get("count", -1),
		" progress_file=", FileAccess.file_exists(ProgressCache.progress_path()))
	# r16：黑屏 0.22s 段已去掉 —— 花屏 (0.38s) 后电视保持花屏直接推镜 (1.15s) → 遮罩淡开 (0.35s)
	ok = ok and saw_glitch and saw_push
	ok = ok and enter_ms >= 1500 and enter_ms <= 4200   # 固定约 1.9s（0.38+1.15+0.35）
	ok = ok and max_curve_dev > 0.08 and curve_err < 0.08   # 推镜走非线性曲线，不是匀速直线
	ok = ok and max_move > 1.0 and absf(_cam.size - push_size) < 0.05
	ok = ok and _in_chapter and content != null and not _starting
	ok = ok and content != null and content.get_parent() == self and _fade.modulate.a < 0.05 and title_hidden
	ok = ok and player != null and cam_node != null and cam_node.current and no_hud and pause_hidden
	ok = ok and floor_removed and air_walls == 4
	ok = ok and int(entry1.get("count", -1)) == 1 and FileAccess.file_exists(ProgressCache.progress_path())
	ok = ok and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED

	# 5a) 提灯：体素提灯模型挂在右手骨骼 hand.R 的 BoneAttachment3D 上，靠重力竖直，灯光在灯芯里（不是头顶）
	if player != null and content != null:
		var lantern: Node3D = player.get("_lantern") as Node3D
		await get_tree().process_frame
		await get_tree().process_frame
		var l_parent: Node = lantern.get_parent() if lantern != null else null
		var l_attach := l_parent is BoneAttachment3D
		var l_bone := String((l_parent as BoneAttachment3D).bone_name) if l_attach else "<none>"
		var l_upright := false
		var l_y := 0.0
		var l_parts := 0
		var l_hand_fwd := 0.0
		var l_light: OmniLight3D = null
		if lantern != null and lantern.is_inside_tree():
			var lr := lantern.global_rotation
			l_upright = absf(lr.x) < 0.05 and absf(lr.z) < 0.05 and absf(lr.y) < 0.05
			l_y = lantern.global_position.y - player.global_position.y
			l_parts = lantern.find_children("*", "MeshInstance3D", true, false).size()
			l_light = lantern.get_node_or_null("灯光") as OmniLight3D
			var l_skel := player.find_child("Skeleton3D", true, false) as Skeleton3D
			if l_skel != null:
				var hi := l_skel.find_bone("hand.R")
				if hi >= 0:
					var hand_w := l_skel.global_transform * l_skel.get_bone_global_pose(hi).origin
					var fwd := player.global_transform.basis.z.normalized()
					l_hand_fwd = (hand_w - player.global_position).dot(fwd)
		print("[selftest] lantern: attached=", l_attach, " bone=", l_bone, " upright=", l_upright, " height=", snappedf(l_y, 0.01),
			" hand_fwd=", snappedf(l_hand_fwd, 0.01),
			" parts=", l_parts, " light=", l_light != null, " light_local_y=", snappedf(l_light.position.y, 0.01) if l_light != null else 0.0,
			" head_lamp=", content.get_node_or_null("路人/提灯") == null)
		ok = ok and lantern != null and l_attach and l_bone == "hand.R" and l_upright
		ok = ok and l_hand_fwd > 0.35 and l_hand_fwd < 0.95   # 提灯的手伸在身前，不是垂在体侧
		ok = ok and l_parts >= 12 and l_light != null and l_light.position.distance_to(Vector3(0.0, -0.256, 0.0)) < 0.01
		ok = ok and l_y > 0.35 and l_y < 1.45 and content.get_node_or_null("路人/提灯") == null
	else:
		ok = false

	# 5b) 自由移动：W 前进（-Z）走 NPC_Walk、相机跟随；Shift+W 奔跑 NPC_Run；D 右移并转身；Space 跳跃
	if player != null and cam_node != null:
		var anim_player: AnimationPlayer = player.get_node("模型/AnimationPlayer")
		var p0 := player.global_position
		var cam0 := cam_node.global_position
		var anim0 := String(anim_player.current_animation)
		Input.action_press("move_forward")
		await get_tree().create_timer(0.22).timeout
		var anim_walk := String(anim_player.current_animation)
		await get_tree().create_timer(0.42).timeout
		Input.action_release("move_forward")
		var p1 := player.global_position
		var cam1 := cam_node.global_position
		var cam_follow := cam1.distance_to(cam0)
		var cam_dist := cam1.distance_to(p1)
		var face_fwd := player.global_transform.basis.z.normalized()   # 模型正面 = 本地 +Z
		# 奔跑
		Input.action_press("move_run")
		Input.action_press("move_forward")
		await get_tree().create_timer(0.30).timeout
		var anim_run := String(anim_player.current_animation)
		# 再跑 0.24 秒：累计位移越过奔跑步幅（约 1.95 m），触发至少一步奔跑脚步音效
		await get_tree().create_timer(0.24).timeout
		var sp_run := Vector2(player.velocity.x, player.velocity.z).length()
		Input.action_release("move_run")
		Input.action_release("move_forward")
		await get_tree().create_timer(0.25).timeout
		# 右移并转身
		var p2 := player.global_position
		Input.action_press("move_right")
		await get_tree().create_timer(0.35).timeout
		Input.action_release("move_right")
		var p3 := player.global_position
		await get_tree().create_timer(0.30).timeout
		var anim_idle := String(anim_player.current_animation)
		# 跳跃
		var y0 := player.global_position.y
		var max_y := y0
		Input.action_press("move_jump")
		for i in 20:
			await get_tree().physics_frame
			if i == 2:
				Input.action_release("move_jump")
			max_y = maxf(max_y, player.global_position.y)
		Input.action_release("move_jump")
		var jguard := 0
		while not player.is_on_floor() and jguard < 240:
			await get_tree().physics_frame
			jguard += 1
			max_y = maxf(max_y, player.global_position.y)
		print("[selftest] move: dz=", snappedf(p1.z - p0.z, 0.01), " dx=", snappedf(p1.x - p0.x, 0.01),
			" cam_follow=", snappedf(cam_follow, 0.01), " cam_dist=", snappedf(cam_dist, 0.01),
			" face=(", snappedf(face_fwd.x, 0.01), ",", snappedf(face_fwd.z, 0.01), ")",
			" anim=", anim0, "/", anim_walk, "/", anim_run, "/", anim_idle, " sp_run=", snappedf(sp_run, 0.01),
			" right_dx=", snappedf(p3.x - p2.x, 0.01), " jump_max=", snappedf(max_y - y0, 0.01), " on_floor=", player.is_on_floor())
		ok = ok and anim0 == "NPC_Idle" and anim_walk == "NPC_Walk" and anim_run == "NPC_Run"
		ok = ok and (p1.z - p0.z) < -0.9 and absf(p1.x - p0.x) < 0.25
		ok = ok and cam_follow > 0.8 and cam_dist > 4.4 and cam_dist < 5.8
		ok = ok and face_fwd.z < -0.9
		ok = ok and sp_run > 4.0
		ok = ok and (p3.x - p2.x) > 0.45
		ok = ok and anim_idle == "NPC_Idle" and (max_y - y0) > 0.4 and player.is_on_floor()
	else:
		ok = false

	# 5c) Esc 暂停界面：Esc 打开（冻结路人 / 放开鼠标 / 焦点在「继续游戏」/ 顺手自动保存）；菜单里按 W 不会走动；再按 Esc 关闭恢复
	var esc_ev := InputEventKey.new()
	esc_ev.keycode = KEY_ESCAPE
	esc_ev.pressed = true
	if content != null and player != null:
		content.call("_unhandled_input", esc_ev)
		await get_tree().process_frame
		await get_tree().process_frame
		var layer_e: CanvasLayer = content.get_node("暂停层") as CanvasLayer
		var p_before := player.global_position
		Input.action_press("move_forward")
		await get_tree().create_timer(0.30).timeout
		Input.action_release("move_forward")
		var moved_frozen := player.global_position.distance_to(p_before)
		var m_open := bool(content.call("is_menu_open"))
		var f_btn := get_viewport().gui_get_focus_owner()
		var f_name := String(f_btn.name) if f_btn != null else "<null>"
		var note: Label = content.get_node("暂停层/暂停菜单/居中/面板/内容/保存说明") as Label
		var save_d: Dictionary = ProgressCache.read_save(CONTENT_ID)
		var sv_pos: Array = save_d.get("pos", []) if save_d.get("pos", null) is Array else []
		var saved_near := false
		if sv_pos.size() == 3:
			saved_near = Vector3(float(sv_pos[0]), float(sv_pos[1]), float(sv_pos[2])).distance_to(player.global_position) < 0.05
		print("[selftest] esc menu: open=", m_open, " layer=", layer_e.visible, " in_chapter=", _in_chapter, " frozen=", player.get("frozen"),
			" mouse=", Input.mouse_mode, " focus=", f_name, " note=", note.text, " save_file=", ProgressCache.has_save(CONTENT_ID),
			" saved_pos=", saved_near, " moved_in_menu=", snappedf(moved_frozen, 0.001))
		ok = ok and m_open and layer_e.visible and _in_chapter and content != null and bool(player.get("frozen"))
		ok = ok and Input.mouse_mode == Input.MOUSE_MODE_VISIBLE and f_name == "继续按钮"
		ok = ok and note.text.begins_with("进度已自动保存 · ") and ProgressCache.has_save(CONTENT_ID) and saved_near and moved_frozen < 0.05
		var p_set: Button = content.get_node_or_null("暂停层/暂停菜单/居中/面板/内容/设置按钮") as Button
		var p_old_back: Node = content.get_node_or_null("暂停层/暂停菜单/居中/面板/内容/返回登录按钮")
		print("[selftest] pause buttons: settings_present=", p_set != null, " settings_text=", p_set.text if p_set != null else "<null>", " old_back_gone=", p_old_back == null)
		ok = ok and p_set != null and p_set.text == "设置" and p_old_back == null
		content.call("_unhandled_input", esc_ev)
		await get_tree().process_frame
		await get_tree().process_frame
		var m_closed := not bool(content.call("is_menu_open"))
		print("[selftest] esc resume: open=", not m_closed, " layer=", layer_e.visible, " frozen=", player.get("frozen"), " mouse=", Input.mouse_mode)
		ok = ok and m_closed and not layer_e.visible and not bool(player.get("frozen")) and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED
	else:
		ok = false

	# 6) Esc 界面 → 点「退出游戏」弹出退出确认（返回登录界面 / 退出到桌面 / 取消）→ 点「取消」回主面板，
	#    再点「退出游戏」→「返回登录界面」：存档 → 淡黑 → 释放 3D → 恢复登录界面 / 相机复位 / 电视重播开机（进度与存档保留）
	var back_text := ""
	var exit_open_seen := false
	var exit_opts := ""
	var cancel_ok := false
	if content != null:
		content.call("_unhandled_input", esc_ev)
		await get_tree().process_frame
		await get_tree().process_frame
		var quit_btn: Button = content.get_node_or_null("暂停层/暂停菜单/居中/面板/内容/退出游戏按钮") as Button
		if quit_btn != null:
			quit_btn.pressed.emit()
			await get_tree().process_frame
			await get_tree().process_frame
			var exit_page: Control = content.get_node_or_null("暂停层/退出确认") as Control
			exit_open_seen = exit_page != null and exit_page.visible and bool(content.call("is_exit_dialog_open")) and not content.get_node("暂停层/暂停菜单").visible
			var d_back: Button = content.get_node_or_null("暂停层/退出确认/居中/面板/内容/返回登录按钮") as Button
			var d_desk: Button = content.get_node_or_null("暂停层/退出确认/居中/面板/内容/退出桌面按钮") as Button
			var d_cancel: Button = content.get_node_or_null("暂停层/退出确认/居中/面板/内容/取消按钮") as Button
			if d_back != null and d_desk != null and d_cancel != null:
				exit_opts = "%s / %s / %s" % [d_back.text, d_desk.text, d_cancel.text]
				back_text = d_back.text
				# 先点取消 → 回到暂停主面板（仍暂停、仍在试玩场）
				d_cancel.pressed.emit()
				await get_tree().process_frame
				await get_tree().process_frame
				cancel_ok = bool(content.call("is_menu_open")) and not bool(content.call("is_exit_dialog_open")) and not exit_page.visible and content.get_node("暂停层/暂停菜单").visible and _in_chapter
				# 再点退出游戏 → 返回登录界面
				quit_btn.pressed.emit()
				await get_tree().process_frame
				await get_tree().process_frame
				d_back.pressed.emit()
		else:
			content.call("request_back")
	print("[selftest] exit dialog: open=", exit_open_seen, " options=", exit_opts, " cancel_back=", cancel_ok, " back btn=", back_text)
	ok = ok and exit_open_seen and exit_opts == "返回登录界面 / 退出到桌面 / 取消" and cancel_ok and back_text == "返回登录界面"
	guard = 0
	while (_in_chapter or _starting) and guard < 600:
		await get_tree().process_frame
		guard += 1
	var layers_back := _btn_settings.is_visible_in_tree()
	print("[selftest] back: in_chapter=", _in_chapter, " starting=", _starting, " content=", _content != null,
		" cam_size=", snappedf(_cam.size, 0.001), " cam_back=", _cam.position.distance_to(home_pos) < 0.01,
		" tv=", _tv_show.current_state().id, " title_back=", layers_back, " fade=", snappedf(_fade.modulate.a, 0.001),
		" mouse=", Input.mouse_mode, " count=", ProgressCache.load_progress().get("entries", {}).get(CONTENT_ID, {}).get("count", -1),
		" save_file=", ProgressCache.has_save(CONTENT_ID))
	ok = ok and not _in_chapter and not _starting and _content == null
	ok = ok and absf(_cam.size - home_size) < 0.05 and _cam.position.distance_to(home_pos) < 0.01
	ok = ok and String(_tv_show.current_state().id) in ["boot", "title"]
	ok = ok and layers_back and _fade.modulate.a < 0.05 and Input.mouse_mode == Input.MOUSE_MODE_VISIBLE
	ok = ok and int(ProgressCache.load_progress().get("entries", {}).get(CONTENT_ID, {}).get("count", -1)) == 1
	ok = ok and ProgressCache.has_save(CONTENT_ID)

	# 7) 再进一次：进度 +1（第 2 次进入）；自动存档把路人放回上次离开的位置；
	#    Esc 只打开暂停界面（不返回登录界面），点「继续游戏」关掉继续玩，点「返回登录界面」才走
	_start_game()
	guard = 0
	while (not _in_chapter or _starting) and guard < 600:
		await get_tree().process_frame
		guard += 1
	var entry2: Dictionary = ProgressCache.load_progress().get("entries", {}).get(CONTENT_ID, {})
	var save_before: Dictionary = ProgressCache.read_save(CONTENT_ID)
	var sp_arr: Array = save_before.get("pos", []) if save_before.get("pos", null) is Array else []
	var saved_pos := Vector3(999.0, 999.0, 999.0)
	if sp_arr.size() == 3:
		saved_pos = Vector3(float(sp_arr[0]), float(sp_arr[1]), float(sp_arr[2]))
	var player2: CharacterBody3D = null
	if _content != null:
		player2 = _content.get_node_or_null("路人") as CharacterBody3D
	var restored_dx := player2.global_position.distance_to(saved_pos) if player2 != null else 999.0
	print("[selftest] enter2: content=", _content != null, " count=", entry2.get("count", -1), " first_seen=", entry2.get("first_seen", ""),
		" title_hidden=", not _btn_settings.is_visible_in_tree(), " saved_pos=", saved_pos, " restored_err=", snappedf(restored_dx, 0.001))
	ok = ok and _in_chapter and not _starting and _content != null
	ok = ok and int(entry2.get("count", -1)) == 2 and not _btn_settings.is_visible_in_tree()
	ok = ok and player2 != null and restored_dx < 0.05 and absf(saved_pos.z) > 0.5
	if _content != null and player2 != null:
		var layer2: CanvasLayer = _content.get_node("暂停层") as CanvasLayer
		_content.call("_unhandled_input", esc_ev)
		await get_tree().process_frame
		await get_tree().process_frame
		var o1 := bool(_content.call("is_menu_open"))
		var stay := _in_chapter and _content != null and layer2.visible and bool(player2.get("frozen")) and Input.mouse_mode == Input.MOUSE_MODE_VISIBLE
		var snd_f: Node = get_node_or_null("/root/Sound")
		var duck_open: bool = snd_f != null and bool(snd_f.call("is_field_ducked")) and String(snd_f.get("current_music")) == "field" and bool(snd_f.call("field_active"))
		print("[selftest] esc menu2: open=", o1, " in_chapter=", _in_chapter, " layer=", layer2.visible, " frozen=", player2.get("frozen"), " mouse=", Input.mouse_mode, " duck_field=", duck_open)
		ok = ok and o1 and stay and duck_open
		# —— r13：3D 定位 / 多射线软遮挡 + 干湿交叉淡化（趁试玩场还在、相机还在时验证）——
		if snd_f != null:
			var spd: Dictionary = snd_f.call("spatial_state")
			var cam3: Camera3D = get_viewport().get_camera_3d()
			var air_pts: Array = spd.get("air_points", [])
			var lp: Vector3 = spd.get("lantern_pos", Vector3.ZERO)
			var ln: Vector3 = spd.get("lantern_node_pos", Vector3.ZERO)
			var follow_d := lp.distance_to(ln + Vector3(0.0, -0.14, 0.0))
			var spatial_ok: bool = int(spd.get("pool3d", 0)) == 16 and int(spd.get("air_sources", 0)) == 6 and int(spd.get("air_playing", 0)) == 6 \
				and bool(spd.get("lantern_playing", false)) and bool(spd.get("lantern_has_node", false)) \
				and follow_d < 0.02 and int(spd.get("exclude_count", 0)) == 1 and air_pts.size() == 6 \
				and int(spd.get("occ_rays", 0)) == 5
			# 遮挡：相机 → 雾柱 01（世界坐标 (-6.5, 1.4, -6)，柱身 0.8×2.8×0.8 的碰撞体）→ 柱后再 1.2 m
			# 多射线：柱后中心打满（≥0.6）；柱影边缘应出现 0<f<1 的部分遮挡；前方开点为 0
			var r13_pillar := Vector3(-6.5, 1.4, -6.0)
			var r13_occ_probe_ok := false
			var r13_open_probe_ok := false
			var r13_partial_ok := false
			var r13_edge_f := 0.0
			var r13_voice_ok := false
			var r13_soft_ok := false
			if cam3 != null:
				var cp3 := cam3.global_position
				var dir3 := (r13_pillar - cp3).normalized()
				var r13_behind := r13_pillar + dir3 * 1.2
				var r13_open_pt := cp3 + dir3 * 0.6
				var r13_bf: float = float(snd_f.call("probe_occlusion", cp3, r13_behind))
				var r13_of: float = float(snd_f.call("probe_occlusion", cp3, r13_open_pt))
				r13_occ_probe_ok = r13_bf >= 0.6
				r13_open_probe_ok = r13_of == 0.0
				var r13_right := dir3.cross(Vector3.UP).normalized()
				for st_i in 12:
					var r13_side := 0.30 + 0.06 * float(st_i)
					var r13_f: float = float(snd_f.call("probe_occlusion", cp3, r13_behind + r13_right * r13_side))
					if r13_f > 0.0 and r13_f < 1.0:
						r13_partial_ok = true
						r13_edge_f = r13_f
						break
				if r13_occ_probe_ok and r13_open_probe_ok:
					# 用 1.15 s 的 fx_mug 做遮挡测试，保证 0.42 s 后还在播
					snd_f.call("play_sfx_3d", "fx_mug", r13_behind)
					await get_tree().physics_frame
					await get_tree().process_frame
					await get_tree().physics_frame
					await get_tree().process_frame
					var r13_v1: Dictionary = snd_f.call("debug_last_voice3d")
					var r13_r1: bool = float(r13_v1.get("occ_target", 0.0)) >= 0.6 and String(r13_v1.get("bus", "")) == "音效" and String(r13_v1.get("wet_bus", "")) == "音效·遮挡"
					# 软过渡：刚播放时遮挡度还在爬升（0 < occ_now < occ_target），不是一步到位硬切
					var r13_occ_mid := float(r13_v1.get("occ_now", 0.0))
					var r13_ramp_ok: bool = r13_occ_mid > 0.0 and r13_occ_mid < float(r13_v1.get("occ_target", 0.0))
					await get_tree().create_timer(0.42).timeout
					var r13_v1b: Dictionary = snd_f.call("debug_last_voice3d")
					var r13_occ_end := float(r13_v1b.get("occ_now", 0.0))
					var r13_dry_g := float(r13_v1b.get("dry_gain", 1.0))
					var r13_wet_g := float(r13_v1b.get("wet_gain", 0.0))
					var r13_wet_db := float(r13_v1b.get("wet_db", -80.0))
					var r13_dry_db := float(r13_v1b.get("dry_db", 0.0))
					var r13_fade_ok: bool = r13_occ_end > 0.85 and r13_dry_g < 0.25 and r13_wet_g > 0.95 and r13_wet_db > -30.0 and r13_dry_db < -10.0
					snd_f.call("play_sfx_3d", "fx_milk", r13_open_pt)
					await get_tree().physics_frame
					await get_tree().process_frame
					var r13_v2: Dictionary = snd_f.call("debug_last_voice3d")
					var r13_r2: bool = float(r13_v2.get("occ_target", 1.0)) == 0.0 and String(r13_v2.get("bus", "")) == "音效" and not bool(r13_v2.get("occ", true))
					r13_voice_ok = r13_r1 and r13_r2
					r13_soft_ok = r13_ramp_ok and r13_fade_ok
					print("[selftest] occlusion detail: behind_f=", r13_bf, " open_f=", r13_of, " partial=", r13_partial_ok, " edge_f=", r13_edge_f,
						" ramp=", snappedf(r13_occ_mid, 0.001), "→", snappedf(r13_occ_end, 0.001), " dry_gain=", snappedf(r13_dry_g, 0.001), " wet_gain=", snappedf(r13_wet_g, 0.001),
						" dry_db=", snappedf(r13_dry_db, 0.01), " wet_db=", snappedf(r13_wet_db, 0.01), " ramp_ok=", r13_ramp_ok, " fade_ok=", r13_fade_ok)
			print("[selftest] sound 3d: pool3d=", spd.get("pool3d"), " air=", spd.get("air_playing"), "/", spd.get("air_sources"),
				" lantern=", spd.get("lantern_playing"), " follow_d=", snappedf(follow_d, 0.001), " exclude=", spd.get("exclude_count"),
				" rays=", spd.get("occ_rays"), " occ_probe=", r13_occ_probe_ok, " open_probe=", r13_open_probe_ok, " partial_probe=", r13_partial_ok,
				" voice_route=", r13_voice_ok, " soft=", r13_soft_ok, " occluded_now=", spd.get("occluded_now"))
			ok = ok and spatial_ok and r13_occ_probe_ok and r13_open_probe_ok and r13_partial_ok and r13_voice_ok and r13_soft_ok
		else:
			ok = false
		# Esc →「设置」：设置页打开，全屏开关 / 4 档分辨率 / 返回；关全屏 → 窗口、再开 → 全屏，分辨率选择恢复 0；Esc 返回主面板
		var set_btn2: Button = _content.get_node_or_null("暂停层/暂停菜单/居中/面板/内容/设置按钮") as Button
		if set_btn2 != null:
			set_btn2.pressed.emit()
			await get_tree().process_frame
			await get_tree().process_frame
			var set_page: Control = _content.get_node_or_null("暂停层/设置页") as Control
			var s_fs: Button = _content.get_node_or_null("暂停层/设置页/居中/面板/内容/全屏按钮") as Button
			var s_res: OptionButton = _content.get_node_or_null("暂停层/设置页/居中/面板/内容/分辨率选择") as OptionButton
			var s_back: Button = _content.get_node_or_null("暂停层/设置页/居中/面板/内容/返回按钮") as Button
			var s_note: Label = _content.get_node_or_null("暂停层/设置页/居中/面板/内容/说明") as Label
			var s_mus: HSlider = _content.get_node_or_null("暂停层/设置页/居中/面板/内容/音乐行/音乐滑条") as HSlider
			var s_amb: HSlider = _content.get_node_or_null("暂停层/设置页/居中/面板/内容/环境行/环境滑条") as HSlider
			var s_sfx: HSlider = _content.get_node_or_null("暂停层/设置页/居中/面板/内容/音效行/音效滑条") as HSlider
			var r13_s_tv: HSlider = _content.get_node_or_null("暂停层/设置页/居中/面板/内容/电视底噪行/电视底噪滑条") as HSlider
			var r13_s_ui: HSlider = _content.get_node_or_null("暂停层/设置页/居中/面板/内容/界面行/界面滑条") as HSlider
			var s_mus_v: Label = _content.get_node_or_null("暂停层/设置页/居中/面板/内容/音乐行/音乐数值") as Label
			var s_amb_v: Label = _content.get_node_or_null("暂停层/设置页/居中/面板/内容/环境行/环境数值") as Label
			var s_sfx_v: Label = _content.get_node_or_null("暂停层/设置页/居中/面板/内容/音效行/音效数值") as Label
			var r13_s_tv_v: Label = _content.get_node_or_null("暂停层/设置页/居中/面板/内容/电视底噪行/电视底噪数值") as Label
			var r13_s_ui_v: Label = _content.get_node_or_null("暂停层/设置页/居中/面板/内容/界面行/界面数值") as Label
			var r13_s_panel: Control = _content.get_node_or_null("暂停层/设置页/居中/面板") as Control
			var r13_s_page_full: bool = r13_s_panel != null and set_page != null and r13_s_panel.size.distance_to(set_page.size) < 1.0 and r13_s_panel.size.x >= 1000.0 and r13_s_panel.size.y >= 650.0
			var s_music_seq: Array[String] = []
			var s_amb_seq: Array[String] = []
			var s_sfx_seq: Array[String] = []
			var r13_s_tv_seq: Array[String] = []
			var r13_s_ui_seq: Array[String] = []
			var s_mute_ok := true
			# r13：五条独立滑条（音乐 / 环境 / 音效 / 电视底噪 / 界面，0~1 连续）：拖动值 → 右侧百分比 + 对应总线音量即时变化（0 = 静音）
			if s_mus != null and s_amb != null and s_sfx != null and r13_s_tv != null and r13_s_ui != null and s_mus_v != null and s_amb_v != null and s_sfx_v != null and r13_s_tv_v != null and r13_s_ui_v != null:
				var mus_idx := AudioServer.get_bus_index("音乐")
				var amb_idx := AudioServer.get_bus_index("环境")
				var sfx_idx := AudioServer.get_bus_index("音效")
				var r13_tv_idx := AudioServer.get_bus_index("电视底噪")
				var r13_ui_idx := AudioServer.get_bus_index("界面")
				s_music_seq.append(s_mus_v.text)
				s_amb_seq.append(s_amb_v.text)
				s_sfx_seq.append(s_sfx_v.text)
				r13_s_tv_seq.append(r13_s_tv_v.text)
				r13_s_ui_seq.append(r13_s_ui_v.text)
				s_mus.value = 0.25
				await get_tree().process_frame
				s_music_seq.append(s_mus_v.text)
				s_mute_ok = s_mute_ok and not AudioServer.is_bus_mute(mus_idx) and absf(AudioServer.get_bus_volume_db(mus_idx) - linear_to_db(0.25)) < 0.05
				s_mus.value = 0.0
				await get_tree().process_frame
				s_music_seq.append(s_mus_v.text)
				s_mute_ok = s_mute_ok and AudioServer.is_bus_mute(mus_idx)
				s_mus.value = 0.9
				await get_tree().process_frame
				s_music_seq.append(s_mus_v.text)
				s_mute_ok = s_mute_ok and not AudioServer.is_bus_mute(mus_idx) and absf(AudioServer.get_bus_volume_db(mus_idx) - linear_to_db(0.9)) < 0.05
				s_mus.value = 0.6
				await get_tree().process_frame
				s_music_seq.append(s_mus_v.text)
				s_amb.value = 0.37
				await get_tree().process_frame
				s_amb_seq.append(s_amb_v.text)
				s_mute_ok = s_mute_ok and not AudioServer.is_bus_mute(amb_idx) and absf(AudioServer.get_bus_volume_db(amb_idx) - linear_to_db(0.37)) < 0.05
				s_amb.value = 0.0
				await get_tree().process_frame
				s_amb_seq.append(s_amb_v.text)
				s_mute_ok = s_mute_ok and AudioServer.is_bus_mute(amb_idx)
				s_amb.value = 0.55
				await get_tree().process_frame
				s_amb_seq.append(s_amb_v.text)
				s_mute_ok = s_mute_ok and not AudioServer.is_bus_mute(amb_idx) and absf(AudioServer.get_bus_volume_db(amb_idx) - linear_to_db(0.55)) < 0.05
				s_amb.value = 0.8
				await get_tree().process_frame
				s_amb_seq.append(s_amb_v.text)
				s_sfx.value = 0.0
				await get_tree().process_frame
				s_sfx_seq.append(s_sfx_v.text)
				s_mute_ok = s_mute_ok and AudioServer.is_bus_mute(sfx_idx)
				s_sfx.value = 0.3
				await get_tree().process_frame
				s_sfx_seq.append(s_sfx_v.text)
				s_mute_ok = s_mute_ok and not AudioServer.is_bus_mute(sfx_idx) and absf(AudioServer.get_bus_volume_db(sfx_idx) - linear_to_db(0.3)) < 0.05
				s_sfx.value = 0.77
				await get_tree().process_frame
				s_sfx_seq.append(s_sfx_v.text)
				s_mute_ok = s_mute_ok and absf(AudioServer.get_bus_volume_db(sfx_idx) - linear_to_db(0.77)) < 0.05
				s_sfx.value = 1.0
				await get_tree().process_frame
				s_sfx_seq.append(s_sfx_v.text)
				r13_s_tv.value = 0.5
				await get_tree().process_frame
				r13_s_tv_seq.append(r13_s_tv_v.text)
				s_mute_ok = s_mute_ok and not AudioServer.is_bus_mute(r13_tv_idx) and absf(AudioServer.get_bus_volume_db(r13_tv_idx) - linear_to_db(0.5)) < 0.05
				r13_s_tv.value = 0.0
				await get_tree().process_frame
				r13_s_tv_seq.append(r13_s_tv_v.text)
				s_mute_ok = s_mute_ok and AudioServer.is_bus_mute(r13_tv_idx)
				r13_s_tv.value = 0.65
				await get_tree().process_frame
				r13_s_tv_seq.append(r13_s_tv_v.text)
				s_mute_ok = s_mute_ok and not AudioServer.is_bus_mute(r13_tv_idx) and absf(AudioServer.get_bus_volume_db(r13_tv_idx) - linear_to_db(0.65)) < 0.05
				r13_s_tv.value = 0.7
				await get_tree().process_frame
				r13_s_tv_seq.append(r13_s_tv_v.text)
				r13_s_ui.value = 0.6
				await get_tree().process_frame
				r13_s_ui_seq.append(r13_s_ui_v.text)
				s_mute_ok = s_mute_ok and not AudioServer.is_bus_mute(r13_ui_idx) and absf(AudioServer.get_bus_volume_db(r13_ui_idx) - linear_to_db(0.6)) < 0.05
				r13_s_ui.value = 0.0
				await get_tree().process_frame
				r13_s_ui_seq.append(r13_s_ui_v.text)
				s_mute_ok = s_mute_ok and AudioServer.is_bus_mute(r13_ui_idx)
				r13_s_ui.value = 0.45
				await get_tree().process_frame
				r13_s_ui_seq.append(r13_s_ui_v.text)
				s_mute_ok = s_mute_ok and not AudioServer.is_bus_mute(r13_ui_idx) and absf(AudioServer.get_bus_volume_db(r13_ui_idx) - linear_to_db(0.45)) < 0.05
				r13_s_ui.value = 0.8
				await get_tree().process_frame
				r13_s_ui_seq.append(r13_s_ui_v.text)
			var s_audio_ok: bool = s_mus != null and s_amb != null and s_sfx != null and r13_s_tv != null and r13_s_ui != null \
				and s_mus_v != null and s_amb_v != null and s_sfx_v != null and r13_s_tv_v != null and r13_s_ui_v != null \
				and ",".join(s_music_seq) == "60%,25%,关,90%,60%" \
				and ",".join(s_amb_seq) == "80%,37%,关,55%,80%" \
				and ",".join(s_sfx_seq) == "100%,关,30%,77%,100%" \
				and ",".join(r13_s_tv_seq) == "70%,50%,关,65%,70%" \
				and ",".join(r13_s_ui_seq) == "80%,60%,关,45%,80%" and s_mute_ok
			var s_open := set_page != null and set_page.visible and bool(_content.call("is_settings_open")) and s_fs != null and s_res != null and s_back != null
			var s_fs_text := s_fs.text if s_fs != null else "<null>"
			var s_res_count := s_res.item_count if s_res != null else -1
			var s_res_text := s_res.get_item_text(2) if s_res != null and s_res.item_count > 2 else "<none>"
			var s_note_text := s_note.text if s_note != null else ""
			var s_focus := String((get_viewport().gui_get_focus_owner() as Node).name) if get_viewport().gui_get_focus_owner() != null else "<null>"
			var fs_off_ok := false
			var fs_on_ok := false
			var res_win_text := ""
			if s_open:
				s_fs.pressed.emit()
				await get_tree().process_frame
				await get_tree().process_frame
				await get_tree().process_frame
				fs_off_ok = DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_WINDOWED and s_fs.text == "全屏：关" and DisplayServer.window_get_size() == Vector2i(1280, 720)
				# 窗口模式下切 1600×900，再切回 1280×720
				_content.call("_on_resolution_selected", 1)
				await get_tree().process_frame
				await get_tree().process_frame
				res_win_text = s_note.text
				_content.call("_on_resolution_selected", 0)
				await get_tree().process_frame
				s_fs.pressed.emit()
				await get_tree().process_frame
				await get_tree().process_frame
				await get_tree().process_frame
				fs_on_ok = DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN and s_fs.text == "全屏：开"
			print("[selftest] esc settings page: open=", s_open, " focus=", s_focus, " fs=", s_fs_text, " res_count=", s_res_count, " res2=", s_res_text,
				" note=", s_note_text, " fs_off=", fs_off_ok, " res_note=", res_win_text, " fs_on=", fs_on_ok,
				" audio_seq=", ",".join(s_music_seq), " | ", ",".join(s_amb_seq), " | ", ",".join(s_sfx_seq), " | ", ",".join(r13_s_tv_seq), " | ", ",".join(r13_s_ui_seq),
				" mute_ok=", s_mute_ok, " page_full=", r13_s_page_full, " page_size=", r13_s_panel.size if r13_s_panel != null else Vector2.ZERO)
			ok = ok and s_audio_ok and r13_s_page_full
			ok = ok and s_open and s_focus == "全屏按钮" and s_fs_text == "全屏：开" and s_res_count == 4 and s_res_text == "1920 × 1080"
			ok = ok and s_note_text.contains("全屏") and fs_off_ok and res_win_text.contains("1600 × 900") and fs_on_ok
			# Esc 先退回暂停主面板（不关菜单）
			_content.call("_unhandled_input", esc_ev)
			await get_tree().process_frame
			await get_tree().process_frame
			var esc_back_ok: bool = bool(_content.call("is_menu_open")) and not bool(_content.call("is_settings_open")) and _content.get_node("暂停层/暂停菜单").visible and not set_page.visible
			print("[selftest] esc settings back: menu=", bool(_content.call("is_menu_open")), " page_hidden=", not set_page.visible, " main=", _content.get_node("暂停层/暂停菜单").visible)
			ok = ok and esc_back_ok
			# 再进设置点「返回」
			set_btn2.pressed.emit()
			await get_tree().process_frame
			s_back.pressed.emit()
			await get_tree().process_frame
			ok = ok and bool(_content.call("is_menu_open")) and not bool(_content.call("is_settings_open")) and _content.get_node("暂停层/暂停菜单").visible
		else:
			ok = false
		var resume_btn: Button = _content.get_node("暂停层/暂停菜单/居中/面板/内容/继续按钮") as Button
		resume_btn.pressed.emit()
		await get_tree().process_frame
		await get_tree().process_frame
		var o2 := bool(_content.call("is_menu_open"))
		var duck_closed: bool = snd_f != null and not bool(snd_f.call("is_field_ducked"))
		print("[selftest] resume btn: open=", o2, " layer=", layer2.visible, " in_chapter=", _in_chapter, " frozen=", player2.get("frozen"), " mouse=", Input.mouse_mode, " unduck=", duck_closed)
		ok = ok and not o2 and not layer2.visible and _in_chapter and not bool(player2.get("frozen")) and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and duck_closed
		_content.call("_unhandled_input", esc_ev)
		await get_tree().process_frame
		await get_tree().process_frame
		var quit_btn2: Button = _content.get_node("暂停层/暂停菜单/居中/面板/内容/退出游戏按钮") as Button
		quit_btn2.pressed.emit()
		await get_tree().process_frame
		await get_tree().process_frame
		var back_btn2: Button = _content.get_node("暂停层/退出确认/居中/面板/内容/返回登录按钮") as Button
		back_btn2.pressed.emit()
	else:
		ok = false
	guard = 0
	while (_in_chapter or _starting) and guard < 600:
		await get_tree().process_frame
		guard += 1
	print("[selftest] esc back: in_chapter=", _in_chapter, " starting=", _starting, " content=", _content != null,
		" title_back=", _btn_settings.is_visible_in_tree(), " mouse=", Input.mouse_mode)
	ok = ok and not _in_chapter and not _starting and _content == null and _btn_settings.is_visible_in_tree()
	ok = ok and Input.mouse_mode == Input.MOUSE_MODE_VISIBLE

	# 8) 设置面板：默认全屏、分辨率 4 项、提示条开、初始化游戏按钮；焦点在全屏按钮
	_hint_mode = "auto"
	_hint_wait = HINT_FIRST
	_hint_hold = 0.0
	_hint_alpha = 0.0
	_hint_target = 0.0
	_apply_hint()
	_open_settings()
	await get_tree().process_frame
	await get_tree().process_frame
	_tick_hint(0.5)
	var f_modal := get_viewport().gui_get_focus_owner()
	var res_sel := "<none>"
	if _res_opt.selected >= 0:
		res_sel = _res_opt.get_item_text(_res_opt.selected)
	print("[selftest] settings open: modal=", _modal.visible, " mode=", DisplayServer.window_get_mode(),
		" panel=", _panel.position, _panel.size, " fs_btn=", _fs_btn.text, " res_count=", _res_opt.item_count, " res=", res_sel,
		" hint_btn=", _hint_btn.text, " init_btn=", _init_btn.text, " focus=", f_modal.name if f_modal != null else "<null>",
		" hint.visible=", _hint.visible, " cache_note=", _cache_note.text.split("\n")[0])
	ok = ok and _modal.visible and f_modal != null and String(f_modal.name) == "全屏按钮" and not _hint.visible
	ok = ok and _pref_fullscreen and _fs_btn.text.contains("开") and _hint_btn.text.contains("开") and _init_btn.text == "初始化游戏"
	var r13_vp_size: Vector2 = get_viewport_rect().size
	var r13_fit_k: float = minf(r13_vp_size.x / 1280.0, r13_vp_size.y / 720.0)
	var r13_panel_full_ok: bool = _panel.size == Vector2(1280, 720) \
		and absf((_panel.position.x + _panel.size.x * 0.5) - r13_vp_size.x * 0.5) < 1.0 \
		and absf((_panel.position.y + _panel.size.y * 0.5) - r13_vp_size.y * 0.5) < 1.0 \
		and absf(_panel_scale.x - r13_fit_k) < 0.001 and absf(_panel.size.x * r13_fit_k - r13_vp_size.x) < 1.0 \
		and absf(_panel.scale.x - _panel.scale.y) < 0.001 and _panel.scale.x >= r13_fit_k * 0.93
	ok = ok and _res_opt.selected == 0 and r13_panel_full_ok and _cache_note.text.contains("_selftest")
	ok = ok and _music_slider != null and _amb_slider != null and _sfx_slider != null and _tv_slider != null and _ui_slider != null
	ok = ok and _music_value != null and _amb_value != null and _sfx_value != null and _tv_value != null and _ui_value != null
	ok = ok and absf(_music_slider.value - 0.6) < 0.001 and absf(_amb_slider.value - 0.8) < 0.001 and absf(_sfx_slider.value - 1.0) < 0.001
	ok = ok and absf(_tv_slider.value - 0.7) < 0.001 and absf(_ui_slider.value - 0.8) < 0.001
	ok = ok and _music_value.text == "60%" and _amb_value.text == "80%" and _sfx_value.text == "100%" and _tv_value.text == "70%" and _ui_value.text == "80%"
	ok = ok and _res_opt.item_count == 4 and _res_opt.get_item_text(0) == "1280 × 720" and _res_opt.get_item_text(2) == "1920 × 1080" and _res_opt.get_item_text(3) == "2560 × 1440"

	# 音量滑条（启动页全屏设置面板）：五路拖动值 → 右侧百分比 + 对应总线音量（连续值，不是档位）即时变化，再恢复默认
	if _music_slider != null and _amb_slider != null and _sfx_slider != null and _tv_slider != null and _ui_slider != null and _snd != null:
		_music_slider.value = 0.42
		_amb_slider.value = 0.51
		_sfx_slider.value = 0.65
		_tv_slider.value = 0.53
		_ui_slider.value = 0.47
		await get_tree().process_frame
		var li_m := AudioServer.get_bus_index("音乐")
		var li_a := AudioServer.get_bus_index("环境")
		var li_s := AudioServer.get_bus_index("音效")
		var li_t := AudioServer.get_bus_index("电视底噪")
		var li_u := AudioServer.get_bus_index("界面")
		var slider_ok: bool = _music_value.text == "42%" and _amb_value.text == "51%" and _sfx_value.text == "65%" and _tv_value.text == "53%" and _ui_value.text == "47%" \
			and absf(AudioServer.get_bus_volume_db(li_m) - linear_to_db(0.42)) < 0.05 \
			and absf(AudioServer.get_bus_volume_db(li_a) - linear_to_db(0.51)) < 0.05 \
			and absf(AudioServer.get_bus_volume_db(li_s) - linear_to_db(0.65)) < 0.05 \
			and absf(AudioServer.get_bus_volume_db(li_t) - linear_to_db(0.53)) < 0.05 \
			and absf(AudioServer.get_bus_volume_db(li_u) - linear_to_db(0.47)) < 0.05 \
			and absf(float(_snd.music_vol) - 0.42) < 0.001 and absf(float(_snd.amb_vol) - 0.51) < 0.001 and absf(float(_snd.sfx_vol) - 0.65) < 0.001 \
			and absf(float(_snd.tv_vol) - 0.53) < 0.001 and absf(float(_snd.ui_vol) - 0.47) < 0.001
		print("[selftest] volume sliders: labels=", _music_value.text, "/", _amb_value.text, "/", _sfx_value.text, "/", _tv_value.text, "/", _ui_value.text,
			" bus_db=", snappedf(AudioServer.get_bus_volume_db(li_m), 0.01), "/", snappedf(AudioServer.get_bus_volume_db(li_a), 0.01), "/", snappedf(AudioServer.get_bus_volume_db(li_s), 0.01),
			"/", snappedf(AudioServer.get_bus_volume_db(li_t), 0.01), "/", snappedf(AudioServer.get_bus_volume_db(li_u), 0.01),
			" vals=", snappedf(float(_snd.music_vol), 0.001), "/", snappedf(float(_snd.amb_vol), 0.001), "/", snappedf(float(_snd.sfx_vol), 0.001),
			"/", snappedf(float(_snd.tv_vol), 0.001), "/", snappedf(float(_snd.ui_vol), 0.001), " full=", r13_panel_full_ok, " ok=", slider_ok)
		ok = ok and slider_ok
		_music_slider.value = 0.6
		_amb_slider.value = 0.8
		_sfx_slider.value = 1.0
		_tv_slider.value = 0.7
		_ui_slider.value = 0.8
		await get_tree().process_frame
		ok = ok and _music_value.text == "60%" and _amb_value.text == "80%" and _sfx_value.text == "100%" and _tv_value.text == "70%" and _ui_value.text == "80%" \
			and absf(float(_snd.music_vol) - 0.6) < 0.001 and absf(float(_snd.amb_vol) - 0.8) < 0.001 and absf(float(_snd.sfx_vol) - 1.0) < 0.001 \
			and absf(float(_snd.tv_vol) - 0.7) < 0.001 and absf(float(_snd.ui_vol) - 0.8) < 0.001
	else:
		ok = false

	# —— r13 舞台 3D：电视底噪 / 电视节目音 / 桌面小物 / 界面音全部走书桌 3D 视口世界里的 AudioStreamPlayer3D ——
	if _snd != null:
		var r13_stg: Dictionary = _snd.call("spatial_state")
		var r13_cam_front := _cam.global_position - _cam.global_transform.basis.z.normalized() * 0.8
		var r13_tv_pos: Vector3 = _screen.global_position + Vector3(0.0, 0.0, 0.10)
		var r13_milk_node := _pnode("草莓牛奶")
		var r13_milk_pos := r13_milk_node.global_position if r13_milk_node != null else Vector3(999.0, 999.0, 999.0)
		# 1) 电视底噪：强制电视进入雪花段，等底噪渐起后检查 3D 声源在屏幕位置、走「电视底噪」总线
		_tv_show.force("static", 0.0, false)
		for r13_k in 6:
			await get_tree().process_frame
		var r13_stg2: Dictionary = _snd.call("spatial_state")
		var r13_static_pos: Vector3 = r13_stg2.get("stage_tv_static_pos", Vector3.ZERO)
		var r13_static_ok: bool = bool(r13_stg2.get("stage_tv_static_playing", false)) and String(r13_stg2.get("stage_tv_static_bus", "")) == "电视底噪" and r13_static_pos.distance_to(r13_tv_pos) < 0.02
		# 2) 电视音效：play_sfx("tv_knob") 落到电视位置的 3D 声源（总线「音效」）
		var r13_tv_cnt0 := int(r13_stg.get("stage_tv_count", 0))
		_snd.call("play_sfx", "tv_knob")
		await get_tree().process_frame
		var r13_last_tv: Dictionary = _snd.call("debug_last_stage_voice")
		var r13_tv3_ok: bool = int((_snd.call("spatial_state") as Dictionary).get("stage_tv_count", 0)) == r13_tv_cnt0 + 1 and String(r13_last_tv.get("key", "")) == "tv_knob" \
			and String(r13_last_tv.get("bus", "")) == "音效" and (r13_last_tv.get("pos", Vector3.ZERO) as Vector3).distance_to(r13_tv_pos) < 0.02
		# 3) 桌面小物：play_sfx("fx_milk") 落在草莓牛奶模型位置
		var r13_fx_cnt0 := int(r13_stg.get("stage_fx_count", 0))
		_snd.call("play_sfx", "fx_milk")
		await get_tree().process_frame
		var r13_last_fx: Dictionary = _snd.call("debug_last_stage_voice")
		var r13_fx3_ok: bool = int((_snd.call("spatial_state") as Dictionary).get("stage_fx_count", 0)) == r13_fx_cnt0 + 1 and String(r13_last_fx.get("key", "")) == "fx_milk" \
			and String(r13_last_fx.get("bus", "")) == "音效" and (r13_last_fx.get("pos", Vector3.ZERO) as Vector3).distance_to(r13_milk_pos) < 0.02
		# 4) 界面音：play_sfx("ui_click") 落在当前相机正前方 0.8 m 的 3D 声源，走「界面」总线
		var r13_ui_cnt0 := int(r13_stg.get("stage_ui_count", 0))
		_snd.call("play_sfx", "ui_click")
		await get_tree().process_frame
		var r13_last_ui: Dictionary = _snd.call("debug_last_stage_voice")
		var r13_ui3_ok: bool = int((_snd.call("spatial_state") as Dictionary).get("stage_ui_count", 0)) == r13_ui_cnt0 + 1 and String(r13_last_ui.get("key", "")) == "ui_click" \
			and String(r13_last_ui.get("bus", "")) == "界面" and (r13_last_ui.get("pos", Vector3.ZERO) as Vector3).distance_to(r13_cam_front) < 0.03
		_snd.call("tv_silence")
		_tv_show.restart()
		await get_tree().process_frame
		await get_tree().process_frame
		print("[selftest] stage 3d: active=", r13_stg.get("stage_active"), " pool=", r13_stg.get("stage_pool"), " tv_static=", r13_static_ok, " tv_sfx=", r13_tv3_ok,
			" fx=", r13_fx3_ok, " ui=", r13_ui3_ok, " tv_pos_d=", snappedf(r13_static_pos.distance_to(r13_tv_pos), 0.001), " tv_bus=", r13_stg2.get("stage_tv_static_bus"),
			" last_bus=", r13_last_ui.get("bus"), " ui_front_d=", snappedf((r13_last_ui.get("pos", Vector3.ZERO) as Vector3).distance_to(r13_cam_front), 0.001))
		ok = ok and bool(r13_stg.get("stage_active", false)) and int(r13_stg.get("stage_pool", 0)) == 12 and r13_static_ok and r13_tv3_ok and r13_fx3_ok and r13_ui3_ok
	else:
		ok = false

	# 全屏切换：默认全屏 → 关闭全屏（窗口 1280×720）→ 窗口下换 1920×1080 → 再开全屏
	var mode_default := DisplayServer.window_get_mode()
	ok = ok and mode_default == DisplayServer.WINDOW_MODE_FULLSCREEN
	_on_fullscreen_toggled()
	await get_tree().process_frame
	await get_tree().process_frame
	await get_tree().process_frame
	var mode_win := DisplayServer.window_get_mode()
	var win_size := DisplayServer.window_get_size()
	print("[selftest] fullscreen off: mode=", mode_win, " size=", win_size, " btn=", _fs_btn.text, " note=", _note.text, " root=", size)
	ok = ok and mode_win == DisplayServer.WINDOW_MODE_WINDOWED and _fs_btn.text.contains("关") and win_size == RESOLUTIONS[0]
	ok = ok and _note.text.contains("1280 × 720")

	_res_opt.select(2)
	_on_resolution_selected(2)
	await get_tree().process_frame
	await get_tree().process_frame
	await get_tree().process_frame
	var size_1080 := DisplayServer.window_get_size()
	print("[selftest] resolution 1920×1080: size=", size_1080, " pref_idx=", _pref_res_idx, " note=", _note.text)
	ok = ok and _pref_res_idx == 2 and size_1080 == RESOLUTIONS[2] and _note.text.contains("1920 × 1080")

	_on_fullscreen_toggled()
	await get_tree().process_frame
	await get_tree().process_frame
	await get_tree().process_frame
	var mode_fs := DisplayServer.window_get_mode()
	print("[selftest] fullscreen on: mode=", mode_fs, " btn=", _fs_btn.text, " root=", size, " cam=", snappedf(_cam.size, 0.001), " note=", _note.text)
	ok = ok and mode_fs == DisplayServer.WINDOW_MODE_FULLSCREEN and _fs_btn.text.contains("开") and _note.text.contains("全屏")

	var esc := InputEventKey.new()
	esc.keycode = KEY_ESCAPE
	esc.pressed = true
	_unhandled_key_input(esc)
	await get_tree().process_frame
	var f_after := get_viewport().gui_get_focus_owner()
	print("[selftest] esc close: modal=", _modal.visible, " focus=", f_after.name if f_after != null else "<null>")
	ok = ok and not _modal.visible and f_after != null and String(f_after.name) == "设置按钮"

	# 复原偏好：分辨率改回 1280×720 → 关全屏（窗口 1280×720）→ 开全屏
	_res_opt.select(0)
	_on_resolution_selected(0)
	await get_tree().process_frame
	_on_fullscreen_toggled()
	await get_tree().process_frame
	await get_tree().process_frame
	await get_tree().process_frame
	var win_size2 := DisplayServer.window_get_size()
	var mode_win2 := DisplayServer.window_get_mode()
	print("[selftest] restore window: mode=", mode_win2, " size=", win_size2, " root=", size)
	ok = ok and mode_win2 == DisplayServer.WINDOW_MODE_WINDOWED and win_size2 == RESOLUTIONS[0]
	_on_fullscreen_toggled()
	await get_tree().process_frame
	await get_tree().process_frame
	await get_tree().process_frame
	print("[selftest] restore fullscreen: mode=", DisplayServer.window_get_mode(), " btn=", _fs_btn.text, " root=", size, " cam=", snappedf(_cam.size, 0.001))
	ok = ok and DisplayServer.window_get_mode() == DisplayServer.WINDOW_MODE_FULLSCREEN and _fs_btn.text.contains("开")

	# 9) 提示条开关：关 → 不再自动弹出；开 → 恢复周期
	_hint_mode = "auto"
	_hint_enabled = true
	_hint_wait = HINT_FIRST
	_hint_hold = 0.0
	_hint_alpha = 0.0
	_hint_target = 0.0
	_apply_hint()
	_on_hint_toggled()
	_tick_hint(HINT_FIRST + 0.4)
	_tick_hint(0.40)
	var hint_off := (not _hint.visible) and _hint_btn.text.contains("关")
	_on_hint_toggled()
	_hint_wait = HINT_FIRST
	_tick_hint(HINT_FIRST + 0.05)
	_tick_hint(0.40)
	var hint_on := _hint.visible and _hint.modulate.a > 0.95 and _hint_btn.text.contains("开")
	print("[selftest] hint toggle: off→", hint_off, " on→", hint_on, " btn=", _hint_btn.text)
	ok = ok and hint_off and hint_on
	_hint_mode = "hide"
	_hint_alpha = 0.0
	_hint_target = 0.0
	_apply_hint()

	# 10) 初始化游戏：第一次按 → 「再按一次确认」不清数据；第二次按 → 清空进度 + 内容缓存，文本短暂显示「已初始化」
	_open_settings()
	await get_tree().process_frame
	await get_tree().process_frame
	_on_init_pressed()
	var armed_text := _init_btn.text
	var progress_still := FileAccess.file_exists(ProgressCache.progress_path())
	var cache_still := FileAccess.file_exists(ProgressCache.content_cache_path(CONTENT_ID))
	var save_still := ProgressCache.has_save(CONTENT_ID)
	_on_init_pressed()
	var done_text := _init_btn.text
	var progress_gone := not FileAccess.file_exists(ProgressCache.progress_path())
	var cache_gone := not FileAccess.file_exists(ProgressCache.content_cache_path(CONTENT_ID))
	var save_gone := not ProgressCache.has_save(CONTENT_ID) and not DirAccess.dir_exists_absolute(ProgressCache.save_dir())
	var entries_after: Dictionary = ProgressCache.load_progress().get("entries", {})
	_init_timer = 0.05
	await get_tree().create_timer(0.20).timeout
	var restored_text := _init_btn.text
	print("[selftest] init: armed=\"", armed_text, "\" progress_kept=", progress_still, " cache_kept=", cache_still, " save_kept=", save_still,
		" done=\"", done_text, "\" progress_gone=", progress_gone, " cache_gone=", cache_gone, " save_gone=", save_gone,
		" entries=", entries_after, " restored=\"", restored_text, "\"")
	ok = ok and armed_text == "再按一次确认" and progress_still and cache_still and save_still
	ok = ok and done_text == "已初始化" and progress_gone and cache_gone and save_gone and entries_after.is_empty() and restored_text == "初始化游戏"
	_close_settings()
	await get_tree().process_frame

	# 11) 初始化后再进：又是第 1 次（进度被清空后重新记录 count=1，试玩场照常可玩）
	_start_game()
	guard = 0
	while (not _in_chapter or _starting) and guard < 600:
		await get_tree().process_frame
		guard += 1
	var player3: CharacterBody3D = null
	if _content != null:
		player3 = _content.get_node_or_null("路人") as CharacterBody3D
	var count3 := int(ProgressCache.load_progress().get("entries", {}).get(CONTENT_ID, {}).get("count", -1))
	var pos3 := player3.global_position if player3 != null else Vector3(999, 999, 999)
	var at_origin := player3 != null and absf(pos3.x) < 0.01 and absf(pos3.z) < 0.01
	print("[selftest] enter after init: content=", _content != null, " player=", player3 != null, " count=", count3,
		" pos=", pos3, " at_origin=", at_origin, " fade=", snappedf(_fade.modulate.a, 0.001))
	ok = ok and _in_chapter and not _starting and _content != null and player3 != null and count3 == 1 and _fade.modulate.a < 0.05 and at_origin
	if _content != null:
		_content.call("request_back")
	guard = 0
	while (_in_chapter or _starting) and guard < 600:
		await get_tree().process_frame
		guard += 1

	# 12) 模拟下一次启动：缓存被初始化清掉后，重新从 res:// 读并重建缓存
	_content_loaded = false
	_begin_content_preload()
	guard = 0
	while not _content_loaded and guard < 400:
		await get_tree().process_frame
		guard += 1
	print("[selftest] cache rebuild after init: loaded=", _content_loaded, " from_cache=", _content_from_cache,
		" written=", _content_cache_written, " cache_file=", FileAccess.file_exists(ProgressCache.content_cache_path(CONTENT_ID)))
	ok = ok and _content_loaded and not _content_from_cache and _content_cache_written and FileAccess.file_exists(ProgressCache.content_cache_path(CONTENT_ID))

	# 12b) 声音：总控加载 / 标题配乐与试玩场配乐切换 / 界面与电视音效计数 / 三路总线 + 遮挡支路 / 一次性音效与 3D 脚步
	var snd: Node = get_node_or_null("/root/Sound")
	var snd_ok := snd != null
	if snd != null:
		var st: Dictionary = snd.call("debug_state")
		var counts: Dictionary = snd.get("play_counts")
		var c_boot := int(counts.get("tv_boot", 0))
		var c_title := int(counts.get("bgm_title", 0))
		var c_field := int(counts.get("bgm_field", 0))
		var c_open := int(counts.get("ui_open", 0))
		var c_close := int(counts.get("ui_close", 0))
		var c_click := int(counts.get("ui_click", 0))
		var c_toggle := int(counts.get("ui_toggle", 0))
		var c_init := int(counts.get("ui_init", 0))
		var c_walk := int(counts.get("step_walk_1", 0)) + int(counts.get("step_walk_2", 0)) + int(counts.get("step_walk_3", 0)) + int(counts.get("step_walk_4", 0))
		var c_run := int(counts.get("step_run_1", 0)) + int(counts.get("step_run_2", 0)) + int(counts.get("step_run_3", 0)) + int(counts.get("step_run_4", 0))
		var c_jump := int(counts.get("jump", 0))
		var c_land := int(counts.get("land", 0))
		var motion_sfx_ok: bool = c_walk >= 1 and c_run >= 1 and c_jump >= 1 and c_land >= 1
		var loaded_ok: bool = int(st.get("sfx_loaded", 0)) >= 41 and int(st.get("loops_loaded", 0)) >= 8 and (st.get("missing", []) as Array).is_empty()
		# 若声音总控的 SFX_KEYS 又加了新键（例如 r18 的频道片头音 / 音量提示音），按实际常量表长度核对，避免硬编码数字过期
		var snd_cmap: Dictionary = {}
		if snd.get_script() != null:
			snd_cmap = (snd.get_script() as Script).get_script_constant_map()
		if snd_cmap.has("SFX_KEYS"):
			loaded_ok = loaded_ok and int(st.get("sfx_loaded", 0)) == (snd_cmap["SFX_KEYS"] as Array).size()
		var title_music_ok: bool = String(st.get("music", "")) == "title" and bool(st.get("music_playing", false)) and c_title >= 2
		var field_ok: bool = c_field >= 1
		var ui_ok: bool = c_open >= 1 and c_close >= 1 and c_click >= 1 and c_toggle >= 1 and c_init >= 1
		var tv_ok: bool = c_boot >= 1
		var vols_ok: bool = absf(float(st.get("music_vol", -1.0)) - 0.6) < 0.001 and absf(float(st.get("amb_vol", -1.0)) - 0.8) < 0.001 and absf(float(st.get("sfx_vol", -1.0)) - 1.0) < 0.001 \
			and absf(float(st.get("tv_vol", -1.0)) - 0.7) < 0.001 and absf(float(st.get("ui_vol", -1.0)) - 0.8) < 0.001
		var not_ducked: bool = not bool(st.get("ducked", true)) and not bool(snd.call("field_active"))
		# —— 五路独立总线 + 两条遮挡支路（各挂低通，送回对应总线）——
		var buses_ok: bool = AudioServer.get_bus_index("音乐") >= 0 and AudioServer.get_bus_index("环境") >= 0 and AudioServer.get_bus_index("音效") >= 0 \
			and AudioServer.get_bus_index("电视底噪") >= 0 and AudioServer.get_bus_index("界面") >= 0
		var occ_bus_ok := true
		for bn in ["环境·遮挡", "音效·遮挡"]:
			var bi := AudioServer.get_bus_index(bn)
			var has_lp := false
			if bi >= 0:
				for ei in AudioServer.get_bus_effect_count(bi):
					if AudioServer.get_bus_effect(bi, ei) is AudioEffectLowPassFilter:
						has_lp = true
			var want_send := "环境" if bn.begins_with("环境") else "音效"
			occ_bus_ok = occ_bus_ok and bi >= 0 and has_lp and String(AudioServer.get_bus_send(bi)) == want_send
		# 桌面小物 fx_milk：启动页标题态下应落到书桌舞台 3D 声源（草莓牛奶模型位置），计入次数
		var before_milk := int(snd.call("count", "fx_milk"))
		var milk_ok: bool = bool(snd.call("play_sfx", "fx_milk")) and int(snd.call("count", "fx_milk")) == before_milk + 1 and String(snd.get("last_played")) == "fx_milk"
		var r13_milk_stage: Dictionary = snd.call("debug_last_stage_voice")
		var r13_milk_node := _pnode("草莓牛奶")
		milk_ok = milk_ok and String(r13_milk_stage.get("key", "")) == "fx_milk" and String(r13_milk_stage.get("bus", "")) == "音效" \
			and r13_milk_node != null and (r13_milk_stage.get("pos", Vector3(999, 999, 999)) as Vector3).distance_to(r13_milk_node.global_position) < 0.02
		milk_ok = milk_ok and bool(_snd_music_is_title())
		var r13_spf: Dictionary = snd.call("spatial_state")
		var r13_stage_ok: bool = bool(r13_spf.get("stage_active", false)) and int(r13_spf.get("stage_pool", 0)) == 12 and int(r13_spf.get("occ_rays", 0)) == 5 \
			and String(r13_spf.get("stage_tv_static_bus", "")) == "电视底噪" and _screen != null \
			and (r13_spf.get("stage_tv_static_pos", Vector3.ZERO) as Vector3).distance_to(_screen.global_position + Vector3(0.0, 0.0, 0.10)) < 0.02
		# r17：窗外天气环境声（雨 / 风 / 雪循环 + 拉帘声 + 雷声素材）
		var wst: Dictionary = snd.call("stage_weather_state")
		var c_curtain := int(counts.get("curtain_slide", 0))
		var weather_audio_ok: bool = int(wst.get("playing", 0)) >= 1 and float(wst.get("wind_target", 0.0)) > 0.05 \
			and int(wst.get("loops", 0)) == 3 and c_curtain >= 1
		snd.call("reset_play_counts")
		var step_pos := Vector3(1.0, 0.05, 2.0)
		snd.call("play_step_3d", true, step_pos)
		var steps_sum := 0
		for k in ["step_walk_1", "step_walk_2", "step_walk_3", "step_walk_4", "step_run_1", "step_run_2", "step_run_3", "step_run_4"]:
			steps_sum += int(snd.call("count", k))
		var lv: Dictionary = snd.call("debug_last_voice3d")
		var lv_pos: Vector3 = lv.get("pos", Vector3.ZERO)
		var steps_ok: bool = steps_sum == 1 and String(lv.get("key", "")).begins_with("step_run_") and lv_pos.distance_to(step_pos) < 0.01 and String(lv.get("bus", "")) == "音效" and String(lv.get("wet_bus", "")) == "音效·遮挡"
		snd.call("reset_play_counts")
		snd.call("play_music", "title", 0.1)   # 同一首配乐重复调用应直接返回，不重复计数
		var same_music_ok: bool = int(snd.call("count", "bgm_title")) == 0
		var st_after: Dictionary = snd.call("debug_state")
		print("[selftest] sound: node=", snd != null, " loaded=", st.get("sfx_loaded"), "/", st.get("loops_loaded"), " missing=", st.get("missing"),
			" music=", st.get("music"), " playing=", st.get("music_playing"), " vols=", st.get("music_vol"), "/", st.get("amb_vol"), "/", st.get("sfx_vol"), "/", st.get("tv_vol"), "/", st.get("ui_vol"),
			" loaded_ok=", loaded_ok, " title_music=", title_music_ok, " title_count=", c_title, " field_count=", c_field, " tv_boot=", c_boot,
			" ui(open/close/click/toggle/init)=", [c_open, c_close, c_click, c_toggle, c_init],
			" motion(walk/run/jump/land)=", [c_walk, c_run, c_jump, c_land],
			" milk_ok=", milk_ok, " steps3d_ok=", steps_ok, " same_music=", same_music_ok,
			" vols_after=", st_after.get("music_vol"), "/", st_after.get("amb_vol"), "/", st_after.get("sfx_vol"), "/", st_after.get("tv_vol"), "/", st_after.get("ui_vol"),
			" buses=", buses_ok, " occ_bus=", occ_bus_ok, " stage=", r13_stage_ok, " weather_audio=", weather_audio_ok, " wst=", wst, " curtain_sfx=", c_curtain, " step3d=", [lv.get("key"), lv.get("bus"), lv.get("wet_bus")])
		vols_ok = vols_ok and absf(float(st_after.get("music_vol", -1.0)) - 0.6) < 0.001 and absf(float(st_after.get("amb_vol", -1.0)) - 0.8) < 0.001 and absf(float(st_after.get("sfx_vol", -1.0)) - 1.0) < 0.001 \
			and absf(float(st_after.get("tv_vol", -1.0)) - 0.7) < 0.001 and absf(float(st_after.get("ui_vol", -1.0)) - 0.8) < 0.001
		snd_ok = loaded_ok and title_music_ok and field_ok and ui_ok and tv_ok and vols_ok and not_ducked and milk_ok and steps_ok and same_music_ok and motion_sfx_ok and buses_ok and occ_bus_ok and r13_stage_ok and weather_audio_ok
	ok = ok and snd_ok

	# 13) 弹窗按钮文案
	print("[selftest] modal buttons: ", _fs_btn.text, " / ", _res_opt.get_item_text(_res_opt.selected), " / ", _hint_btn.text, " / ", _init_btn.text, " / ", _exit_btn.text, " / ", _back_btn.text)
	ok = ok and _exit_btn.text == "退出游戏" and _back_btn.text == "返回" and _init_btn.text == "初始化游戏"

	# 14) 清理自检沙盒（C:\Program Files\Mute\_selftest），不碰真实进度
	ProgressCache.reset_all()
	if DirAccess.dir_exists_absolute(ProgressCache.base_dir()):
		DirAccess.remove_absolute(ProgressCache.base_dir())
	print("[selftest] sandbox cleaned: dir_exists=", DirAccess.dir_exists_absolute(ProgressCache.base_dir()))
	ok = ok and not DirAccess.dir_exists_absolute(ProgressCache.base_dir())

	print("[selftest] RESULT ", "PASS" if ok else "FAIL")
	get_tree().quit(0 if ok else 1)