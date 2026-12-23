extends Control
## Menu utama: judul, PLAY (level select), CHARACTERS, SETTINGS.
## Latar: barisan tamu yang berjoget (pakai sprite atlas yang sama dengan game).

var _page: Control
var _dancers: Array[Actor] = []


func _ready() -> void:
	theme = UIKit.theme()
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var bg := ColorRect.new()
	bg.color = Color(0.06, 0.04, 0.1)
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	_spawn_dancers()
	Game.view_resized.connect(_place_dancers)
	Audio.start_music("music_party")
	Audio.set_loop("crowd_loop", false)
	show_main()
	if Game.autotest and "--ui" in OS.get_cmdline_user_args():
		_ui_test.call_deferred()


## Tes headless: setiap halaman menu harus muat di viewport 480x270.
func _ui_test() -> void:
	var fails := 0
	# 1) skala layar: harus penuh (tanpa bingkai hitam) & skala bulat untuk berbagai HP
	for win in [Vector2(2400, 1080), Vector2(2400, 1008), Vector2(2340, 1080), Vector2(1600, 720),
			Vector2(3200, 1440), Vector2(2960, 1340), Vector2(1920, 1080), Vector2(1280, 720)]:
		var v: Dictionary = Game.compute_view(win)
		var covered: Vector2 = Vector2(v["size"]) * v["scale"]
		var ok_fill: bool = covered.x >= win.x and covered.y >= win.y and covered.x - win.x < v["scale"] and covered.y - win.y < v["scale"]
		var ok_h: bool = v["size"].y >= Game.MIN_VIEW_H
		print(("  [OK]   " if ok_fill and ok_h else "  [FAIL] ") + "layar %s -> skala %dx, area %s" % [str(win), v["scale"], str(v["size"])])
		if not (ok_fill and ok_h):
			fails += 1
	# 2) menu muat di area terkecil (16:9 dengan tinggi minimum)
	var vs := Vector2(Game.MIN_VIEW_H * 16.0 / 9.0, Game.MIN_VIEW_H)
	for page in ["show_main", "show_levels", "show_characters", "show_settings"]:
		call(page)
		await get_tree().process_frame
		var box: Control = _page.get_child(0).get_child(0)
		var need := box.get_combined_minimum_size()
		var ok := need.x <= vs.x and need.y <= vs.y
		print(("  [OK]   " if ok else "  [FAIL] ") + "%s butuh %s, layar %s" % [page, str(need), str(vs)])
		if not ok:
			fails += 1
	print("UITEST %s" % ("PASS" if fails == 0 else "FAIL"))
	get_tree().quit(0 if fails == 0 else 1)


func _spawn_dancers() -> void:
	var holder := Node2D.new()
	add_child(holder)
	var ids: Array = Game.char_meta["guest_ids"].duplicate()
	ids.shuffle()
	for i in 14:
		var a := Actor.new()
		a.variant_id = ids[i % ids.size()] if i != 7 else "player"
		a.scale = Vector2(2, 2)
		holder.add_child(a)
		a.play_anim("dance" if i != 7 else "walk_down", randf_range(5.0, 7.0))
		if i == 7:
			a.stop_anim()
		_dancers.append(a)
	_place_dancers()


func _place_dancers() -> void:
	var vs := Game.view_size()
	for i in _dancers.size():
		_dancers[i].position = Vector2(30 + i * (vs.x - 60) / 13.0, vs.y - 8)


func _process(delta: float) -> void:
	for a in _dancers:
		a.tick_anim(delta)


func _set_page(p: Control) -> void:
	if _page:
		_page.queue_free()
	_page = p
	add_child(p)


func _page_root() -> Control:
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	return root


func show_main() -> void:
	var root := _page_root()
	var box := VBoxContainer.new()
	box.alignment = BoxContainer.ALIGNMENT_CENTER
	var title := UIKit.label("SILENT PARTY", 48, UIKit.PINK, 6)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(title)
	var sub := UIKit.label(tr("TAGLINE"), 8, UIKit.CYAN, 1)
	sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(sub)
	box.add_child(Control.new())
	box.add_child(UIKit.button(tr("PLAY"), show_levels, 180))
	box.add_child(UIKit.button(tr("CHARACTERS"), show_characters, 180))
	box.add_child(UIKit.button(tr("SETTINGS"), show_settings, 180))
	var info := UIKit.label("%s: %d" % [tr("TOTAL_STARS"), Game.total_stars()], 8, UIKit.YELLOW, 1)
	info.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(info)
	UIKit.centered(root, box)
	_set_page(root)


func _back_button(cb: Callable) -> Button:
	var b := UIKit.button(tr("BACK"), cb, 100)
	return b


func show_levels() -> void:
	var root := _page_root()
	var box := VBoxContainer.new()
	var title := UIKit.label(tr("SELECT_LEVEL"), 16, UIKit.PINK, 2)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(title)
	for i in Game.levels.size():
		var def: Dictionary = Game.levels[i]
		var rec := Game.level_record(def["id"])
		var unlocked := Game.is_level_unlocked(i)
		var row := HBoxContainer.new()
		var btn := UIKit.button("%d. %s" % [i + 1, tr(def["name_key"])], func(): Game.start_level(i), 200)
		btn.disabled = not unlocked
		row.add_child(btn)
		for s in 3:
			row.add_child(UIKit.icon("star_on" if s < int(rec["stars"]) else "star_off"))
		row.add_child(UIKit.label("%s %d" % [tr("BEST"), int(rec["best_score"])], 8, Color.WHITE, 1))
		if not unlocked:
			row.add_child(UIKit.icon("ic_lock"))
		box.add_child(row)
	var soon := UIKit.label(tr("MORE_SOON"), 8, Color(0.6, 0.55, 0.7), 1)
	box.add_child(soon)
	box.add_child(_back_button(show_main))
	UIKit.centered(root, box)
	_set_page(root)


func show_characters() -> void:
	var root := _page_root()
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 3)
	var title := UIKit.label(tr("CHARACTERS"), 16, UIKit.PINK, 2)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(title)
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("v_separation", 1)
	var stars := Game.total_stars()
	var sel: String = Game.save_data.get("selected_character", "drifter")
	for c in Game.characters:
		var unlocked := stars >= int(c["unlock_stars"])
		var name_txt: String = tr(c["name_key"])
		if not unlocked:
			name_txt = "%s (%d*)" % [name_txt, int(c["unlock_stars"])]
		elif c["id"] == sel:
			name_txt = "> " + name_txt
		var b := UIKit.button(name_txt, _select_character.bind(String(c["id"])), 150)
		b.custom_minimum_size.y = 20
		b.disabled = not unlocked
		b.tooltip_text = tr(c["desc_key"])
		var cell := VBoxContainer.new()
		cell.add_theme_constant_override("separation", 0)
		cell.add_child(b)
		cell.add_child(UIKit.label(tr(c["desc_key"]), 8, Color(0.75, 0.7, 0.85)))
		grid.add_child(cell)
	box.add_child(grid)
	box.add_child(_back_button(show_main))
	UIKit.centered(root, box)
	_set_page(root)


func show_settings() -> void:
	var root := _page_root()
	var box := VBoxContainer.new()
	var title := UIKit.label(tr("SETTINGS"), 16, UIKit.PINK, 2)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(title)
	var loc: String = Game.get_setting("locale", "en")
	box.add_child(UIKit.button("%s: %s" % [tr("LANGUAGE"), "ENGLISH" if loc == "en" else "INDONESIA"], _toggle_locale, 240))
	var vib: bool = Game.get_setting("vibration", true)
	box.add_child(UIKit.button("%s: %s" % [tr("VIBRATION"), tr("ON") if vib else tr("OFF")], _toggle_vibration, 240))
	for key in ["music", "sfx"]:
		var v: float = Game.get_setting(key, 1.0)
		box.add_child(UIKit.button("%s: %d%%" % [tr(key.to_upper()), roundi(v * 100)], _cycle_volume.bind(key), 240))
	box.add_child(_back_button(show_main))
	UIKit.centered(root, box)
	_set_page(root)


func _select_character(id: String) -> void:
	Game.save_data["selected_character"] = id
	Game.save_game()
	show_characters()


func _toggle_locale() -> void:
	Game.set_setting("locale", "id" if Game.get_setting("locale", "en") == "en" else "en")
	show_settings()


func _toggle_vibration() -> void:
	Game.set_setting("vibration", not Game.get_setting("vibration", true))
	Game.vibrate(40)
	show_settings()


func _cycle_volume(key: String) -> void:
	var nv: float = float(Game.get_setting(key, 1.0)) + 0.2
	if nv > 1.01:
		nv = 0.0
	Game.set_setting(key, snappedf(nv, 0.2))
	Audio.apply_volumes()
	show_settings()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST:
		show_main()
