extends CanvasLayer
## HUD in-game: POINTS / KILLS (kiri atas), status alert & polisi, kill feed,
## teks besar (MULTI-KILL), tombol pause, overlay pause / game over / victory.

var level: Node
var controls: TouchControls

var _points_val: Label
var _kills_val: Label
var _alert_pips: Array[ColorRect] = []
var _police_icon: TextureRect
var _police_label: Label
var _wanted_box: HBoxContainer
var _wanted_label: Label
var _feed: VBoxContainer
var _big: Label
var _flash: ColorRect
var _overlay: Control
var _pause_btn: TextureButton
var _top_left: VBoxContainer
var _fps: Label
var _fps_t := 0.0
var _siren_t := 0.0
var _chase := false


func _ready() -> void:
	layer = 10
	process_mode = Node.PROCESS_MODE_ALWAYS
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.theme = UIKit.theme()
	add_child(root)

	_flash = ColorRect.new()
	_flash.set_anchors_preset(Control.PRESET_FULL_RECT)
	_flash.color = Color(1, 0, 0.1, 0)
	_flash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(_flash)

	controls = TouchControls.new()
	controls.player = level.player
	root.add_child(controls)

	# --- kiri atas: POINTS / KILLS ---
	_top_left = VBoxContainer.new()
	_top_left.add_theme_constant_override("separation", 1)
	root.add_child(_top_left)
	var row1 := HBoxContainer.new()
	row1.add_theme_constant_override("separation", 0)
	row1.add_child(UIKit.label("POINTS:", 16, UIKit.PURPLE, 2))
	_points_val = UIKit.label("0000", 16, Color.WHITE, 2)
	row1.add_child(_points_val)
	_top_left.add_child(row1)
	var row2 := HBoxContainer.new()
	row2.add_theme_constant_override("separation", 0)
	row2.add_child(UIKit.label("  KILLS:", 16, UIKit.PINK, 2))
	_kills_val = UIKit.label("00/00", 16, Color.WHITE, 2)
	row2.add_child(_kills_val)
	_top_left.add_child(row2)
	# alert pips + status polisi
	var row3 := HBoxContainer.new()
	row3.add_theme_constant_override("separation", 2)
	row3.add_child(UIKit.label("ALERT", 8, Color(0.8, 0.8, 0.9), 1))
	for i in 5:
		var pip := ColorRect.new()
		pip.custom_minimum_size = Vector2(6, 6)
		pip.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		pip.color = Color(0.25, 0.22, 0.32)
		row3.add_child(pip)
		_alert_pips.append(pip)
	_police_icon = UIKit.icon("ic_siren")
	_police_icon.visible = false
	row3.add_child(_police_icon)
	_police_label = UIKit.label("", 8, Color(1, 0.4, 0.45), 1)
	row3.add_child(_police_label)
	_top_left.add_child(row3)
	_wanted_box = HBoxContainer.new()
	_wanted_box.add_child(UIKit.icon("ic_eye"))
	_wanted_label = UIKit.label("", 8, UIKit.YELLOW, 1)
	_wanted_box.add_child(_wanted_label)
	_wanted_box.visible = false
	_top_left.add_child(_wanted_box)

	# --- kill feed ---
	_feed = VBoxContainer.new()
	_feed.add_theme_constant_override("separation", 1)
	_feed.alignment = BoxContainer.ALIGNMENT_BEGIN
	root.add_child(_feed)

	# --- teks besar tengah ---
	_big = UIKit.label("", 32, UIKit.YELLOW, 4)
	_big.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_big.set_anchors_preset(Control.PRESET_CENTER_TOP)
	_big.modulate.a = 0.0
	root.add_child(_big)

	# --- pause ---
	_pause_btn = TextureButton.new()
	_pause_btn.texture_normal = Game.ui_tex("btn_small")
	_pause_btn.pressed.connect(func(): set_paused(true))
	var pi := TextureRect.new()
	pi.texture = Game.ui_tex("ic_pause")
	pi.position = Vector2(11, 9)
	pi.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_pause_btn.add_child(pi)
	root.add_child(_pause_btn)

	_fps = UIKit.label("", 8, Color(0.6, 1, 0.6), 1)
	root.add_child(_fps)
	Game.settings_changed.connect(func(_k): _fps.visible = Game.get_setting("show_fps", false))
	_fps.visible = Game.get_setting("show_fps", false)

	Events.score_changed.connect(_on_score)
	Events.kills_changed.connect(_on_kills)
	Events.alert_changed.connect(_on_alert)
	Events.police_dispatched.connect(func(_e): _police_icon.visible = true)
	Events.police_arrived.connect(_on_police_arrived)
	Events.chase_changed.connect(_on_chase)
	Events.feed.connect(_push_feed)
	Events.multikill.connect(func(n, _p): big_text("MULTI-KILL x%d" % n, UIKit.YELLOW))
	Game.view_resized.connect(_layout)
	_layout()


func _layout() -> void:
	var m := Game.safe_margins()
	var vs := Game.view_size()
	_top_left.position = Vector2(8 + m["left"], 4 + m["top"])
	_pause_btn.position = Vector2(vs.x - 38 - m["right"], 6 + m["top"])
	_fps.position = Vector2(vs.x - 40 - m["right"], 40 + m["top"])
	_feed.position = Vector2(vs.x - 210 - m["right"], 40 + m["top"])
	_feed.size = Vector2(200, 60)
	_big.position = Vector2(vs.x * 0.5 - 200, vs.y * 0.28)
	_big.size = Vector2(400, 40)


func _process(delta: float) -> void:
	if _fps.visible:
		_fps_t -= delta
		if _fps_t <= 0.0:
			_fps_t = 0.5
			_fps.text = "%d FPS" % Engine.get_frames_per_second()
	var eta: float = level.police.eta_left()
	if eta >= 0.0:
		_police_label.text = "%s %02d" % [tr("HUD_POLICE_ETA"), ceili(eta)]
	_siren_t += delta
	if _police_icon.visible:
		_police_icon.texture = Game.ui_tex("ic_siren" if fmod(_siren_t, 0.5) < 0.25 else "ic_siren_b")
	if _chase:
		_police_label.modulate.a = 0.5 + 0.5 * sin(_siren_t * 12.0)
	if Input.is_action_just_pressed("pause"):
		set_paused(not get_tree().paused)


func _on_score(p: int) -> void:
	_points_val.text = "%04d" % p
	var tw := _points_val.create_tween()
	_points_val.scale = Vector2(1.15, 1.15)
	tw.tween_property(_points_val, "scale", Vector2.ONE, 0.15)


func _on_kills(k: int, total: int) -> void:
	_kills_val.text = "%02d/%02d" % [k, total]


func _on_alert(a: int) -> void:
	for i in 5:
		_alert_pips[i].color = Color(1, 0.25 + 0.1 * i, 0.3) if i < a else Color(0.25, 0.22, 0.32)


func _on_police_arrived() -> void:
	_police_icon.visible = true
	_police_label.text = tr("HUD_POLICE_HERE")
	big_text(tr("BIG_POLICE"), Color(0.4, 0.6, 1))


func _on_chase(active: bool) -> void:
	_chase = active
	if active:
		_police_label.text = tr("HUD_CHASE")
		big_text(tr("BIG_RUN"), Color(1, 0.3, 0.35))
	else:
		_police_label.modulate.a = 1.0
		_police_label.text = tr("HUD_POLICE_HERE") if level.police.present else ""


func set_description(v: float) -> void:
	_wanted_box.visible = v > 0.0
	_wanted_label.text = "%s %d%%" % [tr("HUD_WANTED"), int(v * 100)]
	_wanted_label.add_theme_color_override("font_color", Color(1, 0.3, 0.3) if v >= 0.7 else UIKit.YELLOW)


func _push_feed(text: String) -> void:
	var l := UIKit.label(text, 8, Color.WHITE, 1)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	l.custom_minimum_size = Vector2(200, 0)
	_feed.add_child(l)
	if _feed.get_child_count() > 4:
		_feed.get_child(0).queue_free()
	var tw := l.create_tween()
	tw.tween_interval(3.0)
	tw.tween_property(l, "modulate:a", 0.0, 0.6)
	tw.tween_callback(l.queue_free)


func big_text(text: String, color: Color) -> void:
	_big.text = text
	_big.add_theme_color_override("font_color", color)
	_big.modulate.a = 1.0
	_big.scale = Vector2(1.0, 1.0)
	var tw := _big.create_tween().set_ignore_time_scale(true)
	tw.tween_interval(1.0)
	tw.tween_property(_big, "modulate:a", 0.0, 0.5)


func flash_red() -> void:
	_flash.color.a = 0.55
	var tw := _flash.create_tween().set_ignore_time_scale(true)
	tw.tween_property(_flash, "color:a", 0.0, 0.8)


# ---------------------------------------------------------------- overlays
func _clear_overlay() -> void:
	if _overlay:
		_overlay.queue_free()
		_overlay = null


func set_paused(on: bool) -> void:
	if level.finished and on:
		return
	get_tree().paused = on
	_clear_overlay()
	controls.visible = not on
	if not on:
		return
	_overlay = UIKit.overlay(0.75)
	_overlay.theme = UIKit.theme()
	add_child(_overlay)
	var box := VBoxContainer.new()
	box.alignment = BoxContainer.ALIGNMENT_CENTER
	var title := UIKit.label(tr("PAUSED"), 32, UIKit.PINK, 4)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(title)
	box.add_child(UIKit.button(tr("RESUME"), func(): set_paused(false)))
	box.add_child(UIKit.button(tr("SETTINGS"), show_settings))
	box.add_child(UIKit.button(tr("RESTART"), Game.restart_level))
	box.add_child(UIKit.button(tr("MAIN_MENU"), Game.goto_menu))
	UIKit.centered(_overlay, box)


## Pengaturan dari Pause: latar dibuat tipis supaya efek zoom/kecerahan langsung terlihat.
func show_settings() -> void:
	_clear_overlay()
	_overlay = UIKit.overlay(0.35)
	_overlay.theme = UIKit.theme()
	add_child(_overlay)
	var panel := PanelContainer.new()
	panel.add_child(SettingsPanel.new(func(): set_paused(true)))
	UIKit.centered(_overlay, panel)


func show_game_over(reason: String) -> void:
	_clear_overlay()
	controls.visible = false
	_overlay = UIKit.overlay(0.7)
	_overlay.theme = UIKit.theme()
	add_child(_overlay)
	var box := VBoxContainer.new()
	var title := UIKit.label(tr("BUSTED"), 32, Color(1, 0.25, 0.3), 4)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(title)
	var why := UIKit.label(tr("REASON_" + reason.to_upper()), 16, Color(0.9, 0.85, 1), 2)
	why.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(why)
	var sc := UIKit.label("%s %04d   %s %02d/%02d" % [tr("HUD_POINTS"), level.points, tr("HUD_KILLS"), level.kills, level.total_targets], 8, Color.WHITE, 1)
	sc.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(sc)
	var retry := UIKit.button(tr("RETRY"), Game.restart_level)
	box.add_child(retry)
	box.add_child(UIKit.button(tr("MAIN_MENU"), Game.goto_menu))
	UIKit.centered(_overlay, box)


func show_victory(r: Dictionary) -> void:
	_clear_overlay()
	controls.visible = false
	_overlay = UIKit.overlay(0.75)
	_overlay.theme = UIKit.theme()
	add_child(_overlay)
	var box := VBoxContainer.new()
	var title := UIKit.label(tr("PARTY_OVER"), 32, UIKit.PINK, 4)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(title)
	var stars := HBoxContainer.new()
	stars.alignment = BoxContainer.ALIGNMENT_CENTER
	for i in 3:
		stars.add_child(UIKit.icon("star_on" if i < int(r["stars"]) else "star_off", 2.0))
	box.add_child(stars)
	var st: Dictionary = r["stats"]
	var lines := [
		["RES_CLEAN", st["clean"]], ["RES_WITNESSED", st["witnessed"]], ["RES_ACCIDENT", st["accident"]],
		["RES_HIDDEN", st["hidden"]], ["RES_MULTI", st["multi"]],
	]
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 24)
	for ln in lines:
		grid.add_child(UIKit.label(tr(ln[0]), 8, Color(0.85, 0.8, 1)))
		grid.add_child(UIKit.label(str(ln[1]), 8, Color.WHITE))
	grid.add_child(UIKit.label(tr("RES_KILL_POINTS"), 8, Color(0.85, 0.8, 1)))
	grid.add_child(UIKit.label(str(r["kill_points"]), 8, Color.WHITE))
	grid.add_child(UIKit.label(tr("RES_TIME_BONUS") + " (%ds)" % int(r["time"]), 8, Color(0.85, 0.8, 1)))
	grid.add_child(UIKit.label("+" + str(r["time_bonus"]), 8, Color.WHITE))
	grid.add_child(UIKit.label(tr("RES_GHOST"), 8, Color(0.85, 0.8, 1)))
	grid.add_child(UIKit.label("+" + str(r["ghost_bonus"]), 8, UIKit.CYAN if r["ghost"] else Color(0.5, 0.5, 0.55)))
	var gc := CenterContainer.new()
	gc.add_child(grid)
	box.add_child(gc)
	var total := UIKit.label("%s %d%s" % [tr("RES_TOTAL"), r["total"], ("  " + tr("NEW_BEST")) if r["new_best"] else ""], 16, UIKit.YELLOW, 2)
	total.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(total)
	var row := HBoxContainer.new()
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	var next_i := Game.current_level_index + 1
	if next_i < Game.levels.size():
		row.add_child(UIKit.button(tr("NEXT"), func(): Game.start_level(next_i), 100))
	row.add_child(UIKit.button(tr("RETRY"), Game.restart_level, 100))
	row.add_child(UIKit.button(tr("MAIN_MENU"), Game.goto_menu, 100))
	box.add_child(row)
	UIKit.centered(_overlay, box)
