class_name TouchControls
extends Control
## Kontrol sentuh multi-touch:
##  - Joystick analog di separuh kiri layar: "bebas" (muncul di titik sentuh) atau
##    "tetap" (selalu di pojok kiri bawah) - pengaturan SET_JOYSTICK.
##  - Tombol kanan: SERANG (besar), AKSI kontekstual (label berubah), SPRINT (tahan).
## Ukuran (ui_scale) dan transparansi (btn_alpha) diatur pemain di Pengaturan.
## Keyboard (WASD/J/K/Shift) tetap berfungsi untuk testing di desktop.
## Semua digambar manual di _draw() (1 node, tanpa Control per tombol).

const BASE_JOY_RADIUS := 34.0
const DEAD_ZONE := 0.15

var player: Player
var _joy_index := -1
var _joy_center := Vector2.ZERO
var _joy_vec := Vector2.ZERO
var _buttons: Array = []   # [{id, base_radius, radius, icon, index, down, center}]
var _ctx_label := ""
var _ctx_enabled := false
var _ctx_progress := -1.0
var _stamina := 1.0
var _cd := 0.0
var _margins := {"left": 0.0, "top": 0.0, "right": 0.0, "bottom": 0.0}
var _k := 1.0              # skala ukuran tombol
var _alpha := 1.0
var _joy_fixed := false


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_buttons = [
		{"id": "attack", "base_radius": 30.0, "icon": "ic_knife", "index": -1, "down": false},
		{"id": "interact", "base_radius": 24.0, "icon": "ic_hand", "index": -1, "down": false},
		{"id": "sprint", "base_radius": 20.0, "icon": "ic_run", "index": -1, "down": false},
	]
	Events.context_changed.connect(_on_context)
	Events.stamina_changed.connect(func(v): _stamina = v)
	Game.view_resized.connect(_layout)
	Game.settings_changed.connect(func(_k_name): _layout())
	_layout()


func _joy_radius() -> float:
	return BASE_JOY_RADIUS * _k


func _layout() -> void:
	_k = float(Game.get_setting("ui_scale", 1.0))
	_alpha = float(Game.get_setting("btn_alpha", 1.0))
	_joy_fixed = bool(Game.get_setting("joy_fixed", false))
	_margins = Game.safe_margins()
	for b in _buttons:
		b["radius"] = b["base_radius"] * _k
	var vs := Game.view_size()
	var right: float = vs.x - 10.0 - _margins["right"]
	var bottom: float = vs.y - 10.0 - _margins["bottom"]
	var ra: float = _buttons[0]["radius"]
	var ri: float = _buttons[1]["radius"]
	var rs: float = _buttons[2]["radius"]
	var gap := 10.0 * _k
	_buttons[0]["center"] = Vector2(right - ra, bottom - ra)
	_buttons[1]["center"] = Vector2(right - 2.0 * ra - gap - ri, bottom - ri)
	_buttons[2]["center"] = Vector2(right - ra + (ra - rs) * 0.3, bottom - 2.0 * ra - gap - rs)
	queue_redraw()


func _default_joy_pos() -> Vector2:
	var vs := Game.view_size()
	var r := _joy_radius() + 22.0 * _k
	return Vector2(r + 4.0 + _margins["left"], vs.y - r - 4.0 - _margins["bottom"])


func _input(event: InputEvent) -> void:
	if get_tree().paused or player == null or not visible:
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
				_joy_center = _default_joy_pos() if _joy_fixed else e.position
				_joy_vec = Vector2.ZERO
				if _joy_fixed:
					_update_joy(e.position)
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
			_update_joy(d.position)


func _update_joy(p: Vector2) -> void:
	var jr := _joy_radius()
	var v := (p - _joy_center) / jr
	if v.length() > 1.0:
		if not _joy_fixed:
			# joystick ikut tergeser jika jari keluar lingkaran (mode bebas)
			_joy_center = p - v.normalized() * jr
		v = v.normalized()
	_joy_vec = v
	queue_redraw()


func _button_at(p: Vector2) -> Variant:
	for b in _buttons:
		if p.distance_to(b["center"]) <= b["radius"] + 8.0 * _k:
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
	var kb := Input.get_vector("move_left", "move_right", "move_up", "move_down")
	var v := _joy_vec
	if v.length() < DEAD_ZONE:
		v = Vector2.ZERO
	else:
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


func _ring(c: Vector2, r: float, fill: Color, line: Color, width: float) -> void:
	draw_circle(c, r, fill, true, -1.0, false)
	draw_arc(c, r - width * 0.5, 0.0, TAU, maxi(24, int(r * 1.5)), line, width, false)


func _icon(name: String, c: Vector2, scale_k: float, mod: Color) -> void:
	var ir := Game.ui_rect(name)
	var isz := (ir.size * scale_k).round()
	draw_texture_rect_region(Game.tex_ui, Rect2((c - isz * 0.5).round(), isz), ir, mod)


func _draw() -> void:
	var a := _alpha
	# joystick
	var jr := _joy_radius()
	var jc := _joy_center if _joy_index != -1 else _default_joy_pos()
	var ja := (1.0 if _joy_index != -1 else 0.5) * a
	_ring(jc, jr, Color(1, 1, 1, 0.1 * ja), Color(1, 1, 1, 0.5 * ja), 3.0)
	var kp := jc + _joy_vec * jr
	_ring(kp, 15.0 * _k, Color(1.0, 0.25, 0.63, 0.6 * ja), Color(1, 1, 1, 0.85 * ja), 3.0)
	# tombol
	var icon_k := maxf(1.0, roundf(2.0 * _k))
	for b in _buttons:
		var c: Vector2 = b["center"]
		var r: float = b["radius"]
		var dim := 0.4 if (b["id"] == "interact" and not _ctx_enabled) else 1.0
		var fill := Color(1.0, 0.25, 0.63, 0.65 * a) if b["down"] else Color(0.08, 0.06, 0.13, 0.6 * a * dim)
		_ring(c, r, fill, Color(1, 1, 1, 0.75 * a * dim), 2.0)
		_icon(b["icon"], c, icon_k, Color(1, 1, 1, a * dim))
		if b["id"] == "attack" and _cd > 0.0:
			draw_arc(c, r - 4.0, -PI * 0.5, -PI * 0.5 + TAU * _cd, 32, Color(1, 1, 1, 0.6 * a), 3.0)
		if b["id"] == "sprint":
			draw_arc(c, r + 2.0, -PI * 0.5, -PI * 0.5 + TAU * _stamina, 24, Color(UIKit.CYAN, a), 2.0)
	# label aksi kontekstual di atas tombol aksi
	var ib: Dictionary = _buttons[1]
	var ic: Vector2 = ib["center"]
	var text := tr(_ctx_label) if _ctx_label != "" else tr("CTX_USE")
	var font := Game.font
	var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x
	var lp := Vector2(ic.x - w * 0.5, ic.y - ib["radius"] - 6.0)
	draw_rect(Rect2(lp - Vector2(3, 8), Vector2(w + 6, 11)), Color(UIKit.DARK, (0.75 if _ctx_enabled else 0.3) * a))
	draw_string(font, lp, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color(1, 1, 1, (1.0 if _ctx_enabled else 0.4) * a))
	if _ctx_progress >= 0.0:
		var bar := Rect2(ic + Vector2(-22, ib["radius"] + 3.0), Vector2(44, 4))
		draw_rect(bar, Color(UIKit.DARK, 0.9))
		draw_rect(Rect2(bar.position, Vector2(bar.size.x * clampf(_ctx_progress, 0, 1), bar.size.y)), UIKit.PINK)
