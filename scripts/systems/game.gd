extends Node
## Autoload "Game": state global, save/load JSON, input map, lokalisasi, haptic,
## time-scale (hit-stop / slow-mo) dan perpindahan scene.

const SAVE_PATH := "user://save.json"
const SAVE_VERSION := 1

var save_data: Dictionary = {}
var levels: Array = []            # dari data/levels/index.json
var characters: Array = []        # dari data/characters.json
var current_level_index := 0
var last_result: Dictionary = {}  # hasil level terakhir (untuk layar victory)

var char_meta: Dictionary = {}    # assets/sprites/characters.json
var fx_meta: Dictionary = {}
var ui_meta: Dictionary = {}
var props_meta: Dictionary = {}
var tiles_meta: Dictionary = {}

var tex_chars: Texture2D
var tex_fx: Texture2D
var tex_ui: Texture2D
var tex_props: Texture2D
var tex_tiles: Texture2D
var tex_glow: Texture2D
var font: Font

var autotest := false             # dijalankan dengan argumen "--autotest"

var _timescale_tween: Tween


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	autotest = "--autotest" in OS.get_cmdline_user_args()
	_setup_input()
	_load_meta()
	_load_strings()
	load_game()
	TranslationServer.set_locale(get_setting("locale", _default_locale()))
	get_tree().root.size_changed.connect(_on_root_resized)
	_apply_scaling()


# ---------------------------------------------------------------- data & aset
static func read_json(path: String) -> Variant:
	var txt := FileAccess.get_file_as_string(path)
	if txt.is_empty():
		push_error("Gagal membaca %s" % path)
		return null
	return JSON.parse_string(txt)


func _load_meta() -> void:
	char_meta = read_json("res://assets/sprites/characters.json")
	fx_meta = read_json("res://assets/sprites/fx.json")
	ui_meta = read_json("res://assets/sprites/ui.json")
	props_meta = read_json("res://assets/sprites/props.json")
	tiles_meta = read_json("res://assets/sprites/tiles.json")
	tex_chars = load("res://assets/sprites/characters.png")
	tex_fx = load("res://assets/sprites/fx.png")
	tex_ui = load("res://assets/sprites/ui.png")
	tex_props = load("res://assets/sprites/props.png")
	tex_tiles = load("res://assets/sprites/tiles.png")
	tex_glow = load("res://assets/sprites/glow.png")
	font = load("res://assets/fonts/pixel.fnt")
	if font is FontFile:
		# font bitmap 8px boleh dipakai di ukuran 16/24/32 dengan skala bilangan bulat (tetap tajam)
		(font as FontFile).fixed_size_scale_mode = TextServer.FIXED_SIZE_SCALE_INTEGER_ONLY
	levels = read_json("res://data/levels/index.json")["levels"]
	characters = read_json("res://data/characters.json")["characters"]


func fx_rect(name: String) -> Rect2:
	var r: Array = fx_meta[name]
	return Rect2(r[0], r[1], r[2], r[3])


func ui_rect(name: String) -> Rect2:
	var r: Array = ui_meta[name]
	return Rect2(r[0], r[1], r[2], r[3])


## AtlasTexture dari atlas UI (dipakai TextureRect / tombol).
func ui_tex(name: String) -> AtlasTexture:
	var t := AtlasTexture.new()
	t.atlas = tex_ui
	t.region = ui_rect(name)
	return t


func _load_strings() -> void:
	var data: Dictionary = read_json("res://data/strings.json")
	for locale in ["en", "id"]:
		var tr_res := Translation.new()
		tr_res.locale = locale
		for key in data:
			tr_res.add_message(key, data[key].get(locale, data[key]["en"]))
		TranslationServer.add_translation(tr_res)


func _default_locale() -> String:
	return "id" if OS.get_locale_language() == "id" else "en"


# ---------------------------------------------------------------- input
func _setup_input() -> void:
	var map := {
		"move_left": [KEY_A, KEY_LEFT], "move_right": [KEY_D, KEY_RIGHT],
		"move_up": [KEY_W, KEY_UP], "move_down": [KEY_S, KEY_DOWN],
		"attack": [KEY_J, KEY_SPACE], "interact": [KEY_K, KEY_E],
		"sprint": [KEY_SHIFT, KEY_L], "pause": [KEY_ESCAPE, KEY_P],
	}
	for action in map:
		if not InputMap.has_action(action):
			InputMap.add_action(action)
		for key in map[action]:
			var ev := InputEventKey.new()
			ev.physical_keycode = key
			InputMap.action_add_event(action, ev)


# ---------------------------------------------------------------- save / load
func _default_save() -> Dictionary:
	return {
		"version": SAVE_VERSION,
		"settings": default_settings(),
		"levels": {},             # id -> {best_score, stars, ghost}
		"selected_character": "drifter",
		"total_kills": 0,
	}


func load_game() -> void:
	save_data = _default_save()
	if FileAccess.file_exists(SAVE_PATH):
		var parsed: Variant = read_json(SAVE_PATH)
		if parsed is Dictionary:
			# merge supaya key baru tetap ada di save lama
			for k in parsed:
				if save_data.has(k) and save_data[k] is Dictionary and parsed[k] is Dictionary:
					save_data[k].merge(parsed[k], true)
				else:
					save_data[k] = parsed[k]


## Tulis atomik: tulis ke file sementara lalu rename, supaya save tidak korup
## kalau aplikasi mati di tengah penulisan.
func save_game() -> void:
	var tmp := SAVE_PATH + ".tmp"
	var f := FileAccess.open(tmp, FileAccess.WRITE)
	if f == null:
		push_error("Gagal menulis save: %s" % FileAccess.get_open_error())
		return
	f.store_string(JSON.stringify(save_data, "\t"))
	f.close()
	DirAccess.rename_absolute(ProjectSettings.globalize_path(tmp), ProjectSettings.globalize_path(SAVE_PATH))


signal settings_changed(key: String)


## Nilai bawaan semua pengaturan (juga dipakai tombol RESET).
func default_settings() -> Dictionary:
	return {
		"locale": _default_locale(), "vibration": true, "music": 0.8, "sfx": 1.0,
		"zoom": 0.0,          # 0 = otomatis, selain itu ukuran 1 pixel dunia di layar (mis. 4.0 = 4x)
		"ui_scale": 1.0,      # ukuran tombol & joystick
		"btn_alpha": 1.0,     # transparansi tombol
		"joy_fixed": false,   # joystick tetap di tempat / mengikuti jari
		"brightness": 1.0,    # kecerahan (gamma)
		"vignette": 1.0,      # bayangan tepi layar
		"show_fps": false,
	}


func reset_settings() -> void:
	var loc: String = get_setting("locale", _default_locale())
	save_data["settings"] = default_settings()
	save_data["settings"]["locale"] = loc
	save_game()
	for k in save_data["settings"]:
		settings_changed.emit(k)


func get_setting(key: String, default: Variant = null) -> Variant:
	return save_data["settings"].get(key, default)


func set_setting(key: String, value: Variant) -> void:
	save_data["settings"][key] = value
	if key == "locale":
		TranslationServer.set_locale(value)
	save_game()
	settings_changed.emit(key)


func level_record(id: String) -> Dictionary:
	return save_data["levels"].get(id, {"best_score": 0, "stars": 0, "ghost": false})


func total_stars() -> int:
	var n := 0
	for id in save_data["levels"]:
		n += int(save_data["levels"][id].get("stars", 0))
	return n


func is_level_unlocked(index: int) -> bool:
	if index == 0:
		return true
	var prev: Dictionary = level_record(levels[index - 1]["id"])
	return int(prev["stars"]) > 0


func record_result(id: String, score: int, stars: int, ghost: bool, kills: int) -> bool:
	var rec := level_record(id)
	var new_best := score > int(rec["best_score"])
	rec["best_score"] = max(int(rec["best_score"]), score)
	rec["stars"] = max(int(rec["stars"]), stars)
	rec["ghost"] = bool(rec["ghost"]) or ghost
	save_data["levels"][id] = rec
	save_data["total_kills"] = int(save_data["total_kills"]) + kills
	save_game()
	return new_best


func character_def(id: String) -> Dictionary:
	for c in characters:
		if c["id"] == id:
			return c
	return characters[0]


func selected_character() -> Dictionary:
	var c := character_def(save_data.get("selected_character", "drifter"))
	if total_stars() < int(c.get("unlock_stars", 0)):
		return characters[0]
	return c


# ---------------------------------------------------------------- feel
func vibrate(ms: int) -> void:
	if get_setting("vibration", true) and OS.has_feature("mobile"):
		Input.vibrate_handheld(ms)


## Hit-stop singkat (detik nyata).
func hitstop(duration := 0.06) -> void:
	if autotest:
		return
	Engine.time_scale = 0.05
	await get_tree().create_timer(duration, true, false, true).timeout
	if Engine.time_scale < 0.1:
		Engine.time_scale = 1.0


## Slow-motion lalu kembali normal.
func slowmo(scale := 0.3, duration := 1.0) -> void:
	if autotest:
		return
	if _timescale_tween:
		_timescale_tween.kill()
	Engine.time_scale = scale
	_timescale_tween = create_tween().set_ignore_time_scale(true)
	_timescale_tween.tween_interval(duration)
	_timescale_tween.tween_property(Engine, "time_scale", 1.0, 0.25)


func reset_timescale() -> void:
	if _timescale_tween:
		_timescale_tween.kill()
	Engine.time_scale = 1.0


# ---------------------------------------------------------------- scene
func goto_menu() -> void:
	reset_timescale()
	get_tree().paused = false
	get_tree().change_scene_to_file("res://scenes/main_menu.tscn")


func start_level(index: int) -> void:
	reset_timescale()
	get_tree().paused = false
	current_level_index = clampi(index, 0, levels.size() - 1)
	get_tree().change_scene_to_file("res://scenes/level.tscn")


func restart_level() -> void:
	start_level(current_level_index)


func current_level_def() -> Dictionary:
	return levels[current_level_index]


## Ukuran viewport logis (640x360 di-expand sesuai rasio layar).
func view_size() -> Vector2:
	return get_tree().root.get_visible_rect().size


signal view_resized()


func _on_root_resized() -> void:
	_apply_scaling()
	view_resized.emit()


const MIN_VIEW_H := 250.0   # tinggi area game minimum (px dunia); menu dirancang muat di sini


## Pilih skala bilangan bulat terbesar yang tetap memberi tinggi >= MIN_VIEW_H, lalu set
## ukuran viewport = layar / skala. Hasil: pixel art tetap tajam (skala bulat) DAN layar
## selalu penuh tanpa bingkai hitam, berapa pun resolusi/area aman HP-nya.
static func compute_view(win: Vector2) -> Dictionary:
	var s := maxi(1, floori(win.y / MIN_VIEW_H))
	return {"scale": s, "size": Vector2i(ceili(win.x / s), ceili(win.y / s))}


var ui_scale := 1          # skala bulat UI saat ini (pixel layar per pixel UI)


## Faktor zoom Camera2D supaya 1 pixel dunia = `zoom` pixel layar (pengaturan ZOOM).
## Mode canvas_items: UI tetap di ui_scale, dunia bisa di-zoom bebas tanpa mengubah UI.
func world_zoom() -> float:
	var z: float = float(get_setting("zoom", 0.0))
	if z <= 0.0:
		return 1.0
	return z / float(ui_scale)


func _apply_scaling() -> void:
	var win := Vector2(DisplayServer.window_get_size())
	if win.x <= 0 or win.y <= 0:
		return
	var v := compute_view(win)
	ui_scale = v["scale"]
	var root := get_tree().root
	if root.content_scale_size == v["size"]:
		return
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_CANVAS_ITEMS
	root.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_EXPAND
	root.content_scale_stretch = Window.CONTENT_SCALE_STRETCH_FRACTIONAL
	root.content_scale_size = v["size"]


## Safe area (notch / punch-hole) dalam koordinat viewport.
func safe_margins() -> Dictionary:
	var out := {"left": 0.0, "top": 0.0, "right": 0.0, "bottom": 0.0}
	if not OS.has_feature("mobile"):
		return out
	var win := Vector2(DisplayServer.window_get_size())
	var safe := DisplayServer.get_display_safe_area()
	if win.x <= 0 or safe.size.x <= 0:
		return out
	var k := view_size().x / win.x
	out["left"] = safe.position.x * k
	out["top"] = safe.position.y * k
	out["right"] = (win.x - safe.end.x) * k
	out["bottom"] = (win.y - safe.end.y) * k
	return out
