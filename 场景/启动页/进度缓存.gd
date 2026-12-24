extends RefCounted
## Mute（未刊载）· 持久化进度、自动存档与内容缓存
## ------------------------------------------------------------------
## 默认根目录：C:\Program Files\Mute
##   progress.json        进入进度：{"version": 1, "entries": {"field": {count, first_seen, last_seen}}, ...}
##   cache/field.scn      内容场景（试玩场）的二进制缓存，下次启动直接读缓存
##   cache/field.json     缓存元数据（version / source / source_mtime / saved_at）
##   save/field.json      试玩场自动存档（pos [x,y,z] / rot / cam_yaw / cam_pitch / saved_at）
## 若根目录不可写（例如换了机器又没有该目录的写权限），自动退到 user://MuteCache，并可用
## is_fallback() 判断；「初始化游戏」会清空这三处的进度、存档与内容缓存。
##
## 全部为静态函数，启动页.gd / 试玩场.gd 里 `const ProgressCache := preload("res://场景/启动页/进度缓存.gd")` 后直接调用。

const CACHE_DIR := "C:/Program Files/Mute"
const PROGRESS_FILE := "progress.json"
const CACHE_SUBDIR := "cache"
const SAVE_SUBDIR := "save"
const DESK_FILE := "desk_layout.json"   # 书桌布置：小物拖动后的位置 + 窗外天气
const FALLBACK_DIR := "user://MuteCache"

static var _override_dir := ""
static var _resolved_dir := ""


static func set_base_dir_override(path: String) -> void:
	_override_dir = path
	_resolved_dir = ""


static func wanted_dir() -> String:
	return _override_dir if _override_dir != "" else CACHE_DIR


static func _dir_writable(d: String) -> bool:
	var err := DirAccess.make_dir_recursive_absolute(d)
	if err != OK and not DirAccess.dir_exists_absolute(d):
		return false
	var probe := d.path_join(".write_probe")
	var f := FileAccess.open(probe, FileAccess.WRITE)
	if f == null:
		return false
	f.store_string("ok")
	f.close()
	DirAccess.remove_absolute(probe)
	return true


static func base_dir() -> String:
	if _resolved_dir != "":
		return _resolved_dir
	var want := wanted_dir()
	if _dir_writable(want):
		_resolved_dir = want
	else:
		DirAccess.make_dir_recursive_absolute(FALLBACK_DIR)
		_resolved_dir = FALLBACK_DIR
	return _resolved_dir


static func is_fallback() -> bool:
	return base_dir() != wanted_dir()


static func progress_path() -> String:
	return base_dir().path_join(PROGRESS_FILE)


static func cache_dir() -> String:
	return base_dir().path_join(CACHE_SUBDIR)


static func content_cache_path(id: String) -> String:
	return cache_dir().path_join(id + ".scn")


static func content_meta_path(id: String) -> String:
	return cache_dir().path_join(id + ".json")


static func save_dir() -> String:
	return base_dir().path_join(SAVE_SUBDIR)


static func save_path(id: String) -> String:
	return save_dir().path_join(id + ".json")


# =====================================================================
# 书桌布置（小物位置 + 窗外天气）
# =====================================================================
static func desk_layout_path() -> String:
	return base_dir().path_join(DESK_FILE)


static func load_desk_layout() -> Dictionary:
	var p := desk_layout_path()
	if FileAccess.file_exists(p):
		var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(p))
		if data is Dictionary:
			return data
	return {}


static func save_desk_layout(data: Dictionary) -> bool:
	var f := FileAccess.open(desk_layout_path(), FileAccess.WRITE)
	if f == null:
		return false
	f.store_string(JSON.stringify(data, "  "))
	f.close()
	return true


# =====================================================================
# 进度
# =====================================================================
static func load_progress() -> Dictionary:
	var p := progress_path()
	if FileAccess.file_exists(p):
		var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(p))
		if data is Dictionary:
			var d: Dictionary = data
			if not (d.get("entries", null) is Dictionary):
				d["entries"] = {}
			return d
	return {"version": 1, "entries": {}}


static func save_progress(data: Dictionary) -> bool:
	var f := FileAccess.open(progress_path(), FileAccess.WRITE)
	if f == null:
		return false
	f.store_string(JSON.stringify(data, "  "))
	f.close()
	return true


## 记录一次进入某段内容：返回 { seen_before, count, first_seen, last_seen, saved, dir, fallback }
static func record_entry(id: String) -> Dictionary:
	var data := load_progress()
	var entries: Dictionary = data["entries"]
	var prev: Dictionary = entries.get(id, {}) if entries.get(id, null) is Dictionary else {}
	var count := int(prev.get("count", 0)) + 1
	var seen_before := count > 1
	var now := Time.get_datetime_string_from_system(false, true)
	var entry := {
		"count": count,
		"first_seen": String(prev.get("first_seen", now)),
		"last_seen": now,
	}
	entries[id] = entry
	data["entries"] = entries
	data["version"] = 1
	data["updated"] = now
	var saved := save_progress(data)
	return {
		"id": id,
		"seen_before": seen_before,
		"count": count,
		"first_seen": entry["first_seen"],
		"last_seen": now,
		"saved": saved,
		"dir": base_dir(),
		"fallback": is_fallback(),
	}


# =====================================================================
# 内容场景缓存（二进制 PackedScene + 元数据）
# =====================================================================
static func read_content_meta(id: String) -> Dictionary:
	var p := content_meta_path(id)
	if not FileAccess.file_exists(p):
		return {}
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(p))
	return data if data is Dictionary else {}


## 缓存是否仍与源场景一致（版本号 + 源文件 mtime）
static func content_cache_fresh(id: String, version: String, source_path: String) -> bool:
	if not FileAccess.file_exists(content_cache_path(id)):
		return false
	var meta := read_content_meta(id)
	if meta.is_empty():
		return false
	if String(meta.get("version", "")) != version:
		return false
	if String(meta.get("source", "")) != source_path:
		return false
	var cur_mtime := FileAccess.get_modified_time(source_path)
	var meta_mtime := int(meta.get("source_mtime", -1))
	if cur_mtime > 0 and meta_mtime != cur_mtime:
		return false
	return true


static func write_content_cache(id: String, version: String, source_path: String, scene: PackedScene) -> bool:
	var cd := cache_dir()
	var err := DirAccess.make_dir_recursive_absolute(cd)
	if err != OK and not DirAccess.dir_exists_absolute(cd):
		return false
	var save_err := ResourceSaver.save(scene, content_cache_path(id))
	if save_err != OK:
		return false
	var meta := {
		"id": id,
		"version": version,
		"source": source_path,
		"source_mtime": FileAccess.get_modified_time(source_path),
		"saved_at": Time.get_datetime_string_from_system(false, true),
	}
	var f := FileAccess.open(content_meta_path(id), FileAccess.WRITE)
	if f == null:
		return false
	f.store_string(JSON.stringify(meta, "  "))
	f.close()
	return true


# =====================================================================
# 自动存档（试玩场：位置 / 朝向 / 相机视角）
# =====================================================================
static func read_save(id: String) -> Dictionary:
	var p := save_path(id)
	if not FileAccess.file_exists(p):
		return {}
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(p))
	return data if data is Dictionary else {}


## 写一次存档（自动补 saved_at）；返回 { saved, saved_at, path, dir, fallback }
static func write_save(id: String, data: Dictionary) -> Dictionary:
	var sd := save_dir()
	var err := DirAccess.make_dir_recursive_absolute(sd)
	var now := Time.get_datetime_string_from_system(false, true)
	var ok := false
	if err == OK or DirAccess.dir_exists_absolute(sd):
		var payload := data.duplicate(true)
		payload["version"] = 1
		payload["saved_at"] = now
		var f := FileAccess.open(save_path(id), FileAccess.WRITE)
		if f != null:
			f.store_string(JSON.stringify(payload, "  "))
			f.close()
			ok = true
	return {"saved": ok, "saved_at": now, "path": save_path(id), "dir": base_dir(), "fallback": is_fallback()}


static func has_save(id: String) -> bool:
	return FileAccess.file_exists(save_path(id))


# =====================================================================
# 清空（设置面板「初始化游戏」）
# =====================================================================
static func reset_all() -> bool:
	var ok := true
	var pp := progress_path()
	if FileAccess.file_exists(pp):
		if DirAccess.remove_absolute(pp) != OK:
			ok = false
	var dp := desk_layout_path()
	if FileAccess.file_exists(dp):
		if DirAccess.remove_absolute(dp) != OK:
			ok = false
	for d in [cache_dir(), save_dir()]:
		if DirAccess.dir_exists_absolute(d):
			var da := DirAccess.open(d)
			if da != null:
				da.list_dir_begin()
				var n := da.get_next()
				while n != "":
					if not da.current_is_dir():
						if da.remove(n) != OK:
							ok = false
					n = da.get_next()
				da.list_dir_end()
			if DirAccess.remove_absolute(d) != OK:
				ok = false
	_resolved_dir = ""
	return ok