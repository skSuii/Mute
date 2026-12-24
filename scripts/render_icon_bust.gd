extends SceneTree

const OUT := "C:/Users/14853/Documents/Mute/图标/xiyi_bust_1536.png"

func _init() -> void:
	_run.call_deferred()

func _run() -> void:
	await process_frame
	var vp := SubViewport.new()
	vp.size = Vector2i(1536, 1536)
	vp.transparent_bg = true
	vp.own_world_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.msaa_3d = Viewport.MSAA_4X
	root.add_child(vp)

	var scene: PackedScene = load("res://角色/思艺/exports/protagonist.glb")
	var inst := scene.instantiate()
	var anchor := Node3D.new()
	anchor.rotation_degrees = Vector3(0, 16, 0)
	vp.add_child(anchor)
	anchor.add_child(inst)

	var we := WorldEnvironment.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_CLEAR_COLOR
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("#FFF8F2")
	env.ambient_light_energy = 0.60
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	we.environment = env
	vp.add_child(we)

	var key := DirectionalLight3D.new()
	key.rotation_degrees = Vector3(-42, -30, 0)
	key.light_color = Color("#FFF7EE")
	key.light_energy = 0.52
	key.shadow_enabled = false
	vp.add_child(key)
	var fill := DirectionalLight3D.new()
	fill.rotation_degrees = Vector3(-8, 48, 0)
	fill.light_color = Color("#FFDCE8")
	fill.light_energy = 0.14
	vp.add_child(fill)
	var rim := DirectionalLight3D.new()
	rim.rotation_degrees = Vector3(-22, 162, 0)
	rim.light_color = Color(1, 1, 1)
	rim.light_energy = 0.10
	vp.add_child(rim)

	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = 1.18
	cam.position = Vector3(0, 1.61, 4.0)
	cam.rotation_degrees = Vector3(-2.0, 0, 0)
	cam.current = true
	vp.add_child(cam)

	var ap: AnimationPlayer = inst.find_child("AnimationPlayer", true, false)
	if ap != null:
		ap.play("Idle")
		ap.seek(0.0, true)

	await process_frame
	await process_frame
	# 统计 AABB（含锚点旋转）
	var total := AABB()
	var first := true
	for mi in inst.find_children("*", "MeshInstance3D", true, false):
		var box: AABB = mi.global_transform * mi.get_aabb()
		if first:
			total = box
			first = false
		else:
			total = total.merge(box)
	print("[icon_render] aabb pos=", total.position, " size=", total.size, " end=", total.end)
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var img := vp.get_texture().get_image()
	img.save_png(OUT)
	print("[icon_render] saved ", OUT, " ", img.get_size())
	quit()

