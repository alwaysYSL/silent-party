class_name TouchControls
extends Control
## Kontrol sentuh multi-touch:
##  - Joystick analog "floating" di separuh kiri layar (muncul di titik sentuh pertama).
##  - Tombol kanan: ATTACK (besar), AKSI kontekstual (label berubah), SPRINT (tahan).
## Keyboard (WASD/J/K/Shift) tetap berfungsi untuk testing di desktop.
## Semua digambar manual di _draw() dari atlas ui.png (1 node, tanpa Control per tombol).

const JOY_RADIUS := 34.0
const DEAD_ZONE := 0.15

var player: Player
var _joy_index := -1
var _joy_center := Vector2.ZERO
var _joy_vec := Vector2.ZERO
var _buttons: Array = []   # [{id, center, radius, icon, index, down}]
var _ctx_label := ""
var _ctx_enabled := false
var _ctx_progress := -1.0
var _stamina := 1.0
var _cd := 0.0
var _margins := {"left": 0.0, "top": 0.0, "right": 0.0, "bottom": 0.0}


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_buttons = [
		{"id": "attack", "radius": 30.0, "tex": "btn_a", "icon": "ic_knife", "scale": 2.0, "index": -1, "down": false, "center": Vector2.ZERO},
		{"id": "interact", "radius": 24.0, "tex": "btn_i", "icon": "ic_hand", "scale": 2.0, "index": -1, "down": false, "center": Vector2.ZERO},
		{"id": "sprint", "radius": 20.0, "tex": "btn_s", "icon": "ic_run", "scale": 2.0, "index": -1, "down": false, "center": Vector2.ZERO},
	]
	Events.context_changed.connect(_on_context)
	Events.stamina_changed.connect(func(v): _stamina = v)
	Game.view_resized.connect(_layout)
	_layout()


func _layout() -> void:
	_margins = Game.safe_margins()
	var vs := Game.view_size()
	var right: float = vs.x - 12.0 - _margins["right"]
	var bottom: float = vs.y - 12.0 - _margins["bottom"]
	_buttons[0]["center"] = Vector2(right - 32, bottom - 32)
	_buttons[1]["center"] = Vector2(right - 100, bottom - 24)
	_buttons[2]["center"] = Vector2(right - 28, bottom - 104)
	queue_redraw()


func _default_joy_pos() -> Vector2:
	var vs := Game.view_size()
	return Vector2(60 + _margins["left"], vs.y - 60 - _margins["bottom"])


func _input(event: InputEvent) -> void:
	if get_tree().paused or player == null:
		return
	if event is InputEventScreenTouch:
		var e := event as InputEventScreenTouch
		if e.pressed:
			var b: Variant = _button_at(e.position)
			if b != null:
				b["index"] = e.index
				b["down"] = true
				_on_button(b["id"], true)
			elif e.position.x < Game.view_size().x * 0.5 and _joy_index == -1:
				_joy_index = e.index
				_joy_center = e.position
				_joy_vec = Vector2.ZERO
		else:
			if e.index == _joy_index:
				_joy_index = -1
				_joy_vec = Vector2.ZERO
			for b in _buttons:
				if b["index"] == e.index:
					b["index"] = -1
					b["down"] = false
					_on_button(b["id"], false)
		queue_redraw()
	elif event is InputEventScreenDrag:
		var d := event as InputEventScreenDrag
		if d.index == _joy_index:
			var v := (d.position - _joy_center) / JOY_RADIUS
			if v.length() > 1.0:
				# joystick ikut tergeser jika jari keluar lingkaran (lebih nyaman)
				_joy_center = d.position - v.normalized() * JOY_RADIUS
				v = v.normalized()
			_joy_vec = v
			queue_redraw()


func _button_at(p: Vector2) -> Variant:
	for b in _buttons:
		if p.distance_to(b["center"]) <= b["radius"] + 8.0:
			return b
	return null


func _on_button(id: String, down: bool) -> void:
	match id:
		"attack":
			if down:
				player.try_attack()
		"interact":
			if down:
				player.try_interact()
				Game.vibrate(10)
		"sprint":
			player.want_sprint = down


func _process(_delta: float) -> void:
	if player == null:
		return
	# gabungkan joystick + keyboard
	var kb := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	var v := _joy_vec
	if v.length() < DEAD_ZONE:
		v = Vector2.ZERO
	else:
		# remap dead zone supaya respons halus dari 0
		v = v.normalized() * inverse_lerp(DEAD_ZONE, 1.0, minf(v.length(), 1.0))
	player.input_move = kb if kb != Vector2.ZERO else v
	if _buttons[2]["index"] == -1:
		player.want_sprint = Input.is_action_pressed("sprint")
	if Input.is_action_just_pressed("attack"):
		player.try_attack()
	if Input.is_action_just_pressed("interact"):
		player.try_interact()
	var cd := player.attack_cd / maxf(player.attack_cooldown, 0.01)
	if absf(cd - _cd) > 0.02 or (cd == 0.0 and _cd != 0.0):
		_cd = cd
		queue_redraw()


func _on_context(label_key: String, enabled: bool, progress: float) -> void:
	if label_key == _ctx_label and enabled == _ctx_enabled and absf(progress - _ctx_progress) < 0.01:
		return
	_ctx_label = label_key
	_ctx_enabled = enabled
	_ctx_progress = progress
	queue_redraw()


func _draw() -> void:
	var tex := Game.tex_ui
	# joystick
	var jc := _joy_center if _joy_index != -1 else _default_joy_pos()
	var alpha := 1.0 if _joy_index != -1 else 0.45
	var base_r := Game.ui_rect("joy_base")
	draw_texture_rect_region(tex, Rect2(jc - base_r.size * 0.5, base_r.size), base_r, Color(1, 1, 1, alpha))
	var knob_r := Game.ui_rect("joy_knob")
	var kp := jc + _joy_vec * JOY_RADIUS
	draw_texture_rect_region(tex, Rect2(kp - knob_r.size * 0.5, knob_r.size), knob_r, Color(1, 1, 1, alpha))
	# tombol
	for b in _buttons:
		var r := Game.ui_rect(b["tex"] + ("_down" if b["down"] else ""))
		var size: Vector2 = r.size
		var c: Vector2 = b["center"]
		var mod := Color.WHITE
		if b["id"] == "interact" and not _ctx_enabled:
			mod = Color(1, 1, 1, 0.4)
		draw_texture_rect_region(tex, Rect2(c - size * 0.5, size), r, mod)
		var ir := Game.ui_rect(b["icon"])
		var isz: Vector2 = ir.size * b["scale"]
		draw_texture_rect_region(tex, Rect2((c - isz * 0.5).round(), isz), ir, mod)
		if b["id"] == "attack" and _cd > 0.0:
			draw_arc(c, b["radius"] - 3.0, -PI * 0.5, -PI * 0.5 + TAU * _cd, 24, Color(1, 1, 1, 0.6), 3.0)
		if b["id"] == "sprint":
			draw_arc(c, b["radius"] + 2.0, -PI * 0.5, -PI * 0.5 + TAU * _stamina, 20, UIKit.CYAN, 2.0)
	# label aksi kontekstual di atas tombol interact
	var ic: Vector2 = _buttons[1]["center"]
	var text := tr(_ctx_label) if _ctx_label != "" else tr("CTX_USE")
	var font := Game.font
	var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
	var lp := Vector2(ic.x - w * 0.5, ic.y - 32)
	draw_rect(Rect2(lp - Vector2(3, 8), Vector2(w + 6, 11)), Color(UIKit.DARK, 0.75 if _ctx_enabled else 0.3))
	draw_string(font, lp, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(1, 1, 1, 1.0 if _ctx_enabled else 0.4))
	if _ctx_progress >= 0.0:
		var bar := Rect2(ic + Vector2(-22, 27), Vector2(44, 4))
		draw_rect(bar, Color(UIKit.DARK, 0.9))
		draw_rect(Rect2(bar.position, Vector2(bar.size.x * clampf(_ctx_progress, 0, 1), bar.size.y)), UIKit.PINK)
