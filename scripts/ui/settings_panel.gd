class_name SettingsPanel
extends VBoxContainer
## Panel pengaturan (dipakai di menu utama dan menu Pause). Setiap perubahan langsung
## disimpan dan diterapkan lewat Game.settings_changed, jadi efeknya terlihat seketika
## saat dibuka dari Pause.

const ZOOM_STEPS := [0.0, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 7.0, 8.0]

## Definisi baris. kind: num (angka -/+), zoom, bool, locale
const ITEMS := [
	{"key": "zoom", "label": "SET_ZOOM", "kind": "zoom"},
	{"key": "ui_scale", "label": "SET_UI_SCALE", "kind": "num", "min": 0.6, "max": 1.6, "step": 0.1},
	{"key": "btn_alpha", "label": "SET_BTN_ALPHA", "kind": "num", "min": 0.2, "max": 1.0, "step": 0.1},
	{"key": "joy_fixed", "label": "SET_JOYSTICK", "kind": "bool", "on": "JOY_FIXED", "off": "JOY_FLOAT"},
	{"key": "brightness", "label": "SET_BRIGHTNESS", "kind": "num", "min": 0.6, "max": 1.8, "step": 0.1},
	{"key": "vignette", "label": "SET_VIGNETTE", "kind": "num", "min": 0.0, "max": 1.0, "step": 0.25},
	{"key": "music", "label": "MUSIC", "kind": "num", "min": 0.0, "max": 1.0, "step": 0.1},
	{"key": "sfx", "label": "SFX", "kind": "num", "min": 0.0, "max": 1.0, "step": 0.1},
	{"key": "vibration", "label": "VIBRATION", "kind": "bool", "on": "ON", "off": "OFF"},
	{"key": "show_fps", "label": "SET_FPS", "kind": "bool", "on": "ON", "off": "OFF"},
	{"key": "locale", "label": "LANGUAGE", "kind": "locale"},
]

var on_back: Callable
var _values := {}     # key -> Label / Button yang menampilkan nilai


func _init(back_cb: Callable) -> void:
	on_back = back_cb


func _ready() -> void:
	add_theme_constant_override("separation", 4)
	_build()
	Game.settings_changed.connect(_on_changed)


func _build() -> void:
	for c in get_children():
		c.queue_free()
	_values.clear()
	var title := UIKit.label(tr("SETTINGS"), 16, UIKit.PINK, 2)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	add_child(title)
	var cols := HBoxContainer.new()
	cols.add_theme_constant_override("separation", 14)
	cols.alignment = BoxContainer.ALIGNMENT_CENTER
	add_child(cols)
	var half := ceili(ITEMS.size() / 2.0)
	var col: VBoxContainer
	for i in ITEMS.size():
		if i % half == 0:
			col = VBoxContainer.new()
			col.add_theme_constant_override("separation", 3)
			cols.add_child(col)
		col.add_child(_row(ITEMS[i]))
	var bottom := HBoxContainer.new()
	bottom.alignment = BoxContainer.ALIGNMENT_CENTER
	bottom.add_child(UIKit.button(tr("SET_RESET"), Game.reset_settings, 100))
	bottom.add_child(UIKit.button(tr("BACK"), on_back, 100))
	add_child(bottom)


func _small_button(text: String, cb: Callable, w := 22.0) -> Button:
	var b := UIKit.button(text, cb, w)
	b.add_theme_font_size_override("font_size", 8)
	b.custom_minimum_size = Vector2(w, 22)
	return b


func _row(it: Dictionary) -> Control:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 2)
	var name_l := UIKit.label(tr(it["label"]), 8, Color(0.85, 0.8, 1.0), 1)
	name_l.custom_minimum_size = Vector2(80, 0)
	name_l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(name_l)
	var key: String = it["key"]
	match it["kind"]:
		"num", "zoom":
			row.add_child(_small_button("-", _step.bind(it, -1)))
			var v := UIKit.label("", 8, Color.WHITE, 1)
			v.custom_minimum_size = Vector2(56, 0)
			v.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
			v.size_flags_vertical = Control.SIZE_SHRINK_CENTER
			row.add_child(v)
			row.add_child(_small_button("+", _step.bind(it, 1)))
			_values[key] = v
		_:
			var b := _small_button("", _toggle.bind(it), 104)
			row.add_child(b)
			_values[key] = b
	_refresh(key)
	return row


func _text_for(it: Dictionary) -> String:
	var v: Variant = Game.get_setting(it["key"])
	match it["kind"]:
		"zoom":
			if float(v) <= 0.0:
				return "%s %dx" % [tr("AUTO"), Game.ui_scale]
			return "%.1fx" % float(v)
		"num":
			return "%d%%" % roundi(float(v) * 100.0)
		"bool":
			return tr(it["on"] if v else it["off"])
		"locale":
			return "ENGLISH" if v == "en" else "INDONESIA"
	return str(v)


func _refresh(key: String) -> void:
	if not _values.has(key):
		return
	for it in ITEMS:
		if it["key"] == key:
			_values[key].text = _text_for(it)


func _step(it: Dictionary, dir: int) -> void:
	var key: String = it["key"]
	if it["kind"] == "zoom":
		var cur: float = float(Game.get_setting(key, 0.0))
		var idx := 0
		for i in ZOOM_STEPS.size():
			if absf(ZOOM_STEPS[i] - cur) < 0.01:
				idx = i
		idx = clampi(idx + dir, 0, ZOOM_STEPS.size() - 1)
		Game.set_setting(key, ZOOM_STEPS[idx])
		return
	var nv: float = float(Game.get_setting(key, 1.0)) + it["step"] * dir
	Game.set_setting(key, snappedf(clampf(nv, it["min"], it["max"]), 0.01))


func _toggle(it: Dictionary) -> void:
	var key: String = it["key"]
	if it["kind"] == "locale":
		Game.set_setting(key, "id" if Game.get_setting(key, "en") == "en" else "en")
	else:
		Game.set_setting(key, not Game.get_setting(key, false))
		if key == "vibration":
			Game.vibrate(40)


func _on_changed(key: String) -> void:
	if key == "locale":
		_build.call_deferred()
		return
	if key in ["music", "sfx"]:
		Audio.apply_volumes()
	_refresh(key)
