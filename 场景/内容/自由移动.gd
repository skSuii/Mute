extends CharacterBody3D
## Mute · 路人通模自由移动控制器（挂在 路人 CharacterBody3D 上）
## ------------------------------------------------------------------
## · WASD / 方向键：相对相机朝向移动；Shift：奔跑；Space：跳跃；鼠标：绕角色转视角（第三人称环绕相机）
## · 动作在运行时注册到 InputMap（不写 project.godot）：move_forward / move_back / move_left / move_right / move_run / move_jump
## · 模型 `模型` 是 res://角色/路人/exports/npc_base.glb（NPC_Idle / NPC_Walk / NPC_Run），glb 里动作未设循环，这里补成循环
## · 风格统一：运行时把路人所有网格换成和启动页一致的哑光暖纸灰材质（去高光）
## · 提灯：`$提灯` 是体素提灯模型（在 试玩场.tscn 里烘焙），运行时挂到右手骨骼 hand.R 的 BoneAttachment3D 上；
##   右臂（upper_arm.R / forearm.R / hand.R）从动画轨道里摘出来后摆成「提灯向前伸出」的固定姿势：
##   上臂斜向前下、前臂向前上抬、手在身前握灯，提灯靠重力竖直垂在身前下方（不再挂在身体侧面的手下）；
##   每帧把提灯世界旋转归零，灯光在灯芯里而不是头顶
## · 相机 `../相机` 不是子节点：玩家转身不影响镜头，镜头由 _cam_yaw / _cam_pitch 环绕
## · frozen（Esc 暂停界面打开时由 试玩场.gd 调 set_frozen(true)）：停下脚步、忽略输入与鼠标转视角
## · get_state() / apply_state(...)：给 试玩场.gd 的自动存档读写位置 / 朝向 / 视角
## · 脚步与跳跃音效（音频/声音.gd 自动加载 Sound，动态取用 /root/Sound；r12 起全部走 3D 定位声源）：
##   - 行走 / 奔跑按「累计水平位移 ≥ 步幅」触发一步：行走步幅 STEP_STRIDE_WALK、奔跑 STEP_STRIDE_RUN，
##     由 _snd.play_step_3d(run, 脚底世界坐标) 随机挑 step_walk_1..4 / step_run_1..4 并微调音高
##   - 起跳在角色胸口高度播 jump；空中下落着地（落地前竖直速度 < LAND_MIN_FALL）在脚底播 land
##   - 3D 定位 / 遮挡：_ready 把玩家自身 RID 交给 _snd.set_occlusion_exclude()（相机→声源的遮挡射线不撞自己），
##     把提灯节点交给 _snd.set_lantern_node()（提灯火焰 3D 声源每帧跟着灯身）
##   - frozen（暂停）时不触发任何脚步，并把步幅累计清零
## ------------------------------------------------------------------

const WALK_SPEED := 2.6
const RUN_SPEED := 5.4
const GROUND_ACCEL := 18.0
const AIR_ACCEL := 5.0
const GRAVITY := 24.0
const JUMP_VELOCITY := 7.2
const TURN_SPEED := 12.0
const CAM_DIST := 4.6
const CAM_TARGET_H := 1.38
const CAM_PITCH_MIN := -0.08
const CAM_PITCH_MAX := 0.98
const MOUSE_SENS_X := 0.0026
const MOUSE_SENS_Y := 0.0022
const LANTERN_BONE := "hand.R"        # 提灯挂在右手骨骼上
const LANTERN_GRIP := 0.15            # 提梁握点沿手骨前方（指向指尖）偏移
# 提灯右臂的固定姿势方向（骨架空间：+Y 上、+Z 是角色正面）：上臂向前下、前臂向前上、手在身前
const HOLD_UPPER_DIR := Vector3(-0.40, -0.28, 1.0)
const HOLD_FORE_DIR := Vector3(-0.15, 0.55, 1.0)
const HOLD_HAND_DIR := Vector3(-0.08, 0.35, 1.0)
const NPC_TINT := Color("#CFC4B4")    # 路人的哑光暖纸灰（和启动页体素同一套平涂语言）
const STEP_STRIDE_WALK := 1.42        # 行走时每迈一步累计的水平位移（米）
const STEP_STRIDE_RUN := 1.95         # 奔跑时每迈一步累计的水平位移（米）
const LAND_MIN_FALL := 3.5            # 落地竖直速度小于这个值（轻踩台阶）就不播落地声

const ARM_HOLD_TRACKS := [":upper_arm.R", ":forearm.R", ":hand.R"]

@onready var _model: Node3D = $模型
@onready var _anim: AnimationPlayer = $模型/AnimationPlayer
@onready var _cam: Camera3D = $"../相机"

var _cam_yaw := 0.0
var _cam_pitch := 0.26
var _lantern: Node3D
var frozen := false
var alt_mode := false   # r16：按住 Alt 放开鼠标时不移动 / 不转视角 / 不跳跃（由 试玩场.gd 设置）
var _snd = null   # 声音总控（/root/Sound）
var _step_dist := 0.0   # 距离下一步的音效还差多少米


func set_frozen(v: bool) -> void:
	frozen = v
	if frozen:
		velocity = Vector3.ZERO
		if _anim != null and _anim.has_animation("NPC_Idle"):
			_anim.play("NPC_Idle", 0.1)
			_anim.speed_scale = 1.0


## 自动存档用：位置 / 朝向 / 相机偏航与俯仰
func get_state() -> Dictionary:
	return {
		"pos": [global_position.x, global_position.y, global_position.z],
		"rot": rotation.y,
		"cam_yaw": _cam_yaw,
		"cam_pitch": _cam_pitch,
	}


func apply_state(pos: Vector3, rot: float, yaw: float, pitch: float) -> void:
	global_position = pos
	rotation.y = rot
	_cam_yaw = yaw
	_cam_pitch = clampf(pitch, CAM_PITCH_MIN, CAM_PITCH_MAX)
	velocity = Vector3.ZERO
	_update_camera()


func _ready() -> void:
	_register_actions()
	_setup_anim()
	_setup_style()
	_setup_lantern()
	_snd = get_node_or_null("/root/Sound")
	if _snd != null:
		_snd.call("set_occlusion_exclude", get_rid())
		if _lantern != null:
			_snd.call("set_lantern_node", _lantern)
	rotation.y = PI   # 初始背对相机，面向 -Z 的夜色深处
	_update_camera()
	_update_lantern()
	if _anim != null:
		_anim.play("NPC_Idle")


func _exit_tree() -> void:
	# 离场（返回登录界面 / 退出）：交还遮挡排除与提灯节点，避免声音总控攥着已释放的节点
	if _snd != null:
		_snd.call("clear_occlusion_exclude")
		if _lantern != null:
			_snd.call("clear_lantern_node", _lantern)


func _setup_style() -> void:
	# 路人通模是灰 PBR 材质，换成哑光暖纸灰（和启动页体素同款：无高光、粗糙度 1）
	if _model == null:
		return
	var m := StandardMaterial3D.new()
	m.albedo_color = NPC_TINT
	m.roughness = 1.0
	m.metallic = 0.0
	m.metallic_specular = 0.0
	m.specular_mode = BaseMaterial3D.SPECULAR_DISABLED
	for n in _model.find_children("*", "MeshInstance3D", true, false):
		(n as MeshInstance3D).material_override = m


func _setup_lantern() -> void:
	var raw: Node = get_node_or_null("提灯")
	if raw == null or not (raw is Node3D) or _model == null:
		return
	var lantern := raw as Node3D
	var skel := _find_skeleton(_model)
	if skel == null:
		return
	var idx := skel.find_bone(LANTERN_BONE)
	if idx < 0:
		return
	var attach := BoneAttachment3D.new()
	attach.name = "提灯挂点"
	skel.add_child(attach)
	attach.bone_name = LANTERN_BONE
	attach.bone_idx = idx
	lantern.reparent(attach, false)
	# 提梁握点挂在手指一侧；灯身（局部 -Y 方向）自然垂在手下
	lantern.position = Vector3(0.0, LANTERN_GRIP, 0.0)
	lantern.rotation = Vector3.ZERO
	_lantern = lantern
	_pose_lantern_arm(skel)


## 把右臂摆成「把提灯往前伸出去」的姿势：先从 Idle/Walk/Run 里摘掉右臂三条旋转轨道，
## 再按骨架空间的目标方向重设 upper_arm.R / forearm.R / hand.R 的局部旋转（左臂和腿的动画照旧）
func _pose_lantern_arm(skel: Skeleton3D) -> void:
	if _anim != null:
		for an in _anim.get_animation_list():
			var a := _anim.get_animation(an)
			if a == null:
				continue
			for t in range(a.get_track_count() - 1, -1, -1):
				var p := String(a.track_get_path(t))
				for suffix in ARM_HOLD_TRACKS:
					if p.ends_with(String(suffix)):
						a.remove_track(t)
						break
	# 按整条骨链逐个算：每一节的父级用的是上一节摆好后的新朝向，不能都拿 rest 当父级
	var shoulder := skel.find_bone("shoulder.R")
	var parent_basis: Basis = Basis.IDENTITY
	if shoulder >= 0:
		parent_basis = skel.get_bone_global_rest(shoulder).basis.orthonormalized()
	parent_basis = _aim_bone(skel, "upper_arm.R", parent_basis, HOLD_UPPER_DIR)
	parent_basis = _aim_bone(skel, "forearm.R", parent_basis, HOLD_FORE_DIR)
	_aim_bone(skel, "hand.R", parent_basis, HOLD_HAND_DIR)


## 让 bone 的骨骼轴（局部 +Y）在骨架空间指向 desired_dir；parent_global 是父骨新的骨架空间基，
## 返回该骨摆好后的骨架空间基（给下一节骨链用）
func _aim_bone(skel: Skeleton3D, bone_name: String, parent_global: Basis, desired_dir: Vector3) -> Basis:
	var bi := skel.find_bone(bone_name)
	if bi < 0:
		return parent_global
	var g_rest := skel.get_bone_global_rest(bi).basis.orthonormalized()
	var cur_dir: Vector3 = g_rest.y.normalized()
	var q := Quaternion(cur_dir, desired_dir.normalized())
	var new_global := (Basis(q) * g_rest).orthonormalized()
	var local_rot := (parent_global.inverse() * new_global).orthonormalized()
	skel.set_bone_pose_rotation(bi, local_rot.get_rotation_quaternion())
	return new_global


func _find_skeleton(n: Node) -> Skeleton3D:
	if n is Skeleton3D:
		return n as Skeleton3D
	for c in n.get_children():
		var r := _find_skeleton(c)
		if r != null:
			return r
	return null


func _register_actions() -> void:
	_action("move_forward", [KEY_W, KEY_UP])
	_action("move_back", [KEY_S, KEY_DOWN])
	_action("move_left", [KEY_A, KEY_LEFT])
	_action("move_right", [KEY_D, KEY_RIGHT])
	_action("move_run", [KEY_SHIFT])
	_action("move_jump", [KEY_SPACE])


func _action(action: StringName, keys: Array) -> void:
	if InputMap.has_action(action):
		return
	InputMap.add_action(action, 0.2)
	for k in keys:
		var ev := InputEventKey.new()
		ev.physical_keycode = int(k) as Key
		InputMap.action_add_event(action, ev)


func _setup_anim() -> void:
	if _anim == null:
		return
	for n in ["NPC_Idle", "NPC_Walk", "NPC_Run"]:
		if _anim.has_animation(n):
			var a := _anim.get_animation(n)
			if a != null:
				a.loop_mode = Animation.LOOP_LINEAR


func _unhandled_input(event: InputEvent) -> void:
	if frozen or alt_mode:
		return
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var mm := event as InputEventMouseMotion
		_cam_yaw -= mm.relative.x * MOUSE_SENS_X
		_cam_pitch = clampf(_cam_pitch + mm.relative.y * MOUSE_SENS_Y, CAM_PITCH_MIN, CAM_PITCH_MAX)


func _physics_process(delta: float) -> void:
	if frozen or alt_mode:
		# 暂停界面打开 / 按住 Alt 放开鼠标：刹停 + 落地，不响应移动 / 跳跃
		velocity.x = move_toward(velocity.x, 0.0, GROUND_ACCEL * delta)
		velocity.z = move_toward(velocity.z, 0.0, GROUND_ACCEL * delta)
		if not is_on_floor():
			velocity.y -= GRAVITY * delta
		move_and_slide()
		_step_dist = 0.0
		# 按住 Alt 只是原地刹停：动画要跟着切回待机（暂停界面时保持冻结不动）
		if alt_mode and not frozen and _anim != null:
			_update_anim(velocity)
		return
	var input := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var run := Input.is_action_pressed("move_run")
	var max_speed := RUN_SPEED if run else WALK_SPEED

	# 相对相机的移动方向：相机在 yaw 方向后方，镜头正前方 = (-sin yaw, 0, -cos yaw)
	var fwd := Vector3(-sin(_cam_yaw), 0.0, -cos(_cam_yaw))
	var right := Vector3(cos(_cam_yaw), 0.0, -sin(_cam_yaw))
	var dir := fwd * (-input.y) + right * input.x
	if dir.length_squared() > 1.0:
		dir = dir.normalized()

	var target := dir * max_speed
	var accel := GROUND_ACCEL if is_on_floor() else AIR_ACCEL
	velocity.x = move_toward(velocity.x, target.x, accel * delta)
	velocity.z = move_toward(velocity.z, target.z, accel * delta)

	var was_on_floor := is_on_floor()
	var fall_speed := velocity.y
	if not was_on_floor:
		velocity.y -= GRAVITY * delta
	elif Input.is_action_just_pressed("move_jump"):
		velocity.y = JUMP_VELOCITY
		_step_dist = 0.0
		if _snd != null:
			_snd.play_sfx_3d("jump", global_position + Vector3(0.0, 0.35, 0.0))

	move_and_slide()

	if is_on_floor():
		if not was_on_floor and fall_speed < -LAND_MIN_FALL and _snd != null:
			_snd.play_sfx_3d("land", global_position + Vector3(0.0, 0.05, 0.0))
		# 脚步：按累计水平位移迈步，走 / 跑各有步幅；停下时清零不积累
		var hsp := Vector2(velocity.x, velocity.z).length()
		if hsp > 0.4:
			var stride := STEP_STRIDE_WALK
			if run and hsp > (WALK_SPEED + RUN_SPEED) * 0.5:
				stride = STEP_STRIDE_RUN
			_step_dist += hsp * delta
			if _step_dist >= stride:
				_step_dist = fmod(_step_dist, stride)
				if _snd != null:
					_snd.play_step_3d(run and hsp > (WALK_SPEED + RUN_SPEED) * 0.5, global_position + Vector3(0.0, 0.06, 0.0))
		else:
			_step_dist = 0.0
	else:
		_step_dist = 0.0

	if dir.length_squared() > 0.01:
		var want_yaw := atan2(dir.x, dir.z)
		rotation.y = lerp_angle(rotation.y, want_yaw, 1.0 - exp(-TURN_SPEED * delta))

	_update_anim(velocity)


func _update_anim(vel: Vector3) -> void:
	if _anim == null:
		return
	var sp := Vector2(vel.x, vel.z).length()
	var want := "NPC_Idle"
	if not is_on_floor():
		want = "NPC_Walk" if sp > 0.6 else "NPC_Idle"
	elif sp > (WALK_SPEED + RUN_SPEED) * 0.5:
		want = "NPC_Run"
	elif sp > 0.25:
		want = "NPC_Walk"
	if _anim.current_animation != want:
		_anim.play(want, 0.12)
	if want == "NPC_Walk":
		_anim.speed_scale = clampf(sp / WALK_SPEED, 0.6, 1.45)
	elif want == "NPC_Run":
		_anim.speed_scale = clampf(sp / RUN_SPEED, 0.75, 1.25)
	else:
		_anim.speed_scale = 1.0


func _process(_delta: float) -> void:
	_update_camera()
	_update_lantern()


func _update_lantern() -> void:
	# 提灯靠重力自然垂下：握点跟着伸在前面的右手（BoneAttachment3D），朝向始终回到世界竖直
	if _lantern == null or not _lantern.is_inside_tree():
		return
	_lantern.global_rotation = Vector3.ZERO


func _update_camera() -> void:
	if _cam == null:
		return
	var target := global_position + Vector3(0.0, CAM_TARGET_H, 0.0)
	var cp := cos(_cam_pitch)
	var offset := Vector3(sin(_cam_yaw) * cp, sin(_cam_pitch), cos(_cam_yaw) * cp) * CAM_DIST
	var desired := target + offset
	desired.y = maxf(desired.y, 0.35)
	_cam.global_position = desired
	_cam.look_at(target + Vector3(0.0, 0.12, 0.0), Vector3.UP)