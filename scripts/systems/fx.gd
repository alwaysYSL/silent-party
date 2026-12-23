class_name FX
extends Node2D
## Efek visual dengan pooling:
##  - decal (darah, gosong) disimpan di array dan digambar sekali lewat _draw();
##    redraw hanya saat ada decal baru (bukan tiap frame). Ring buffer MAX_DECALS.
##  - partikel darah: array paralel (posisi/kecepatan/umur), digambar di overlay.
##  - animasi sekali jalan (ledakan, asap): pool Sprite2D.
##  - popup teks poin: pool Label.

const MAX_DECALS := 600
const MAX_PARTICLES := 256
const SPRITE_POOL := 24
const POPUP_POOL := 10

var _decal_pos := PackedVector2Array()
var _decal_rect: Array[Rect2] = []
var _decal_next := 0
var _decal_count := 0

var _p_pos := PackedVector2Array()
var _p_vel := PackedVector2Array()
var _p_life := PackedFloat32Array()
var _p_col := PackedColorArray()
var _p_alive := 0
var _overlay: Node2D

var _sprites: Array[Sprite2D] = []
var _sprite_anim: Array = []      # per sprite: [frames(Array[Rect2]), fps, t]
var _popups: Array[Label] = []
var _popup_next := 0


func _ready() -> void:
	z_index = -1   # decal di bawah karakter/prop
	_decal_pos.resize(MAX_DECALS)
	_decal_rect.resize(MAX_DECALS)
	_p_pos.resize(MAX_PARTICLES)
	_p_vel.resize(MAX_PARTICLES)
	_p_life.resize(MAX_PARTICLES)
	_p_col.resize(MAX_PARTICLES)
	_overlay = Node2D.new()
	_overlay.z_index = 50
	_overlay.draw.connect(_draw_particles)
	get_parent().add_child.call_deferred(_overlay)
	for i in SPRITE_POOL:
		var s := Sprite2D.new()
		s.texture = Game.tex_fx
		s.region_enabled = true
		s.visible = false
		s.z_index = 40
		_sprites.append(s)
		_sprite_anim.append(null)
		get_parent().add_child.call_deferred(s)
	for i in POPUP_POOL:
		var l := Label.new()
		l.add_theme_font_override("font", Game.font)
		l.add_theme_font_size_override("font_size", 8)
		l.add_theme_constant_override("outline_size", 2)
		l.add_theme_color_override("font_outline_color", Color(0.07, 0.05, 0.12))
		l.visible = false
		l.z_index = 60
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.size = Vector2(120, 10)
		_popups.append(l)
		get_parent().add_child.call_deferred(l)
	Events.popup.connect(popup)


# ---------------------------------------------------------------- decal
func add_decal(name: String, pos: Vector2) -> void:
	var r := Game.fx_rect(name)
	_decal_pos[_decal_next] = pos - r.size * 0.5
	_decal_rect[_decal_next] = r
	_decal_next = (_decal_next + 1) % MAX_DECALS
	_decal_count = mini(_decal_count + 1, MAX_DECALS)
	queue_redraw()


func _draw() -> void:
	var tex := Game.tex_fx
	for i in _decal_count:
		var r: Rect2 = _decal_rect[i]
		draw_texture_rect_region(tex, Rect2(_decal_pos[i], r.size), r)


# ---------------------------------------------------------------- partikel
func blood_burst(pos: Vector2, dir: Vector2, count := 14) -> void:
	for i in count:
		if _p_alive >= MAX_PARTICLES:
			return
		var k := _p_alive
		_p_pos[k] = pos
		var v := (dir * randf_range(30, 90)).rotated(randf_range(-0.9, 0.9))
		v.y -= randf_range(20, 60)
		_p_vel[k] = v
		_p_life[k] = randf_range(0.35, 0.7)
		_p_col[k] = Color(0.6 + randf() * 0.2, 0.03, 0.08)
		_p_alive += 1


func spark_burst(pos: Vector2, count := 12, color := Color(1, 0.8, 0.3)) -> void:
	for i in count:
		if _p_alive >= MAX_PARTICLES:
			return
		var k := _p_alive
		_p_pos[k] = pos
		_p_vel[k] = Vector2.from_angle(randf() * TAU) * randf_range(30, 110)
		_p_life[k] = randf_range(0.2, 0.5)
		_p_col[k] = color
		_p_alive += 1


func _process(delta: float) -> void:
	# partikel: gravitasi + umur; swap-remove supaya array tetap padat
	if _p_alive > 0:
		var i := 0
		while i < _p_alive:
			_p_life[i] -= delta
			if _p_life[i] <= 0.0:
				_p_alive -= 1
				_p_pos[i] = _p_pos[_p_alive]
				_p_vel[i] = _p_vel[_p_alive]
				_p_life[i] = _p_life[_p_alive]
				_p_col[i] = _p_col[_p_alive]
				continue
			var v := _p_vel[i]
			v.y += 260.0 * delta
			_p_vel[i] = v
			_p_pos[i] += v * delta
			i += 1
		_overlay.queue_redraw()
	# sprite animasi
	for s_i in SPRITE_POOL:
		var a = _sprite_anim[s_i]
		if a == null:
			continue
		a[2] += delta * a[1]
		var f := int(a[2])
		var frames: Array = a[0]
		if f >= frames.size():
			_sprites[s_i].visible = false
			_sprite_anim[s_i] = null
		else:
			_sprites[s_i].region_rect = frames[f]


func _draw_particles() -> void:
	for i in _p_alive:
		_overlay.draw_rect(Rect2(_p_pos[i], Vector2(2, 2)), _p_col[i])


# ---------------------------------------------------------------- animasi sekali jalan
func play_anim(prefix: String, frame_count: int, pos: Vector2, fps := 14.0, scale_k := 1.0) -> void:
	for s_i in SPRITE_POOL:
		if _sprite_anim[s_i] == null:
			var frames: Array = []
			for f in frame_count:
				frames.append(Game.fx_rect("%s_%d" % [prefix, f]))
			_sprite_anim[s_i] = [frames, fps, 0.0]
			var s := _sprites[s_i]
			s.position = pos
			s.scale = Vector2(scale_k, scale_k)
			s.region_rect = frames[0]
			s.visible = true
			return


func explosion(pos: Vector2) -> void:
	play_anim("explosion", 6, pos, 14.0, 1.4)
	spark_burst(pos, 24, Color(1, 0.7, 0.2))
	for i in 3:
		play_anim("smoke", 4, pos + Vector2(randf_range(-16, 16), randf_range(-12, 8)), 6.0, 1.5)
	add_decal("scorch_%d" % (randi() % 2), pos)
	add_decal("scorch_%d" % (randi() % 2), pos + Vector2(10, 4))
	add_decal("scorch_%d" % (randi() % 2), pos + Vector2(-9, -3))
	Events.screen_shake.emit(4.0, 0.4)


func smoke(pos: Vector2) -> void:
	play_anim("smoke", 4, pos, 5.0)


# ---------------------------------------------------------------- popup
func popup(text: String, pos: Vector2, color: Color) -> void:
	var l := _popups[_popup_next]
	_popup_next = (_popup_next + 1) % POPUP_POOL
	l.text = text
	l.position = pos - Vector2(60, 28)
	l.modulate = color
	l.visible = true
	var tw := l.create_tween()
	tw.tween_property(l, "position:y", l.position.y - 16.0, 0.9)
	tw.parallel().tween_property(l, "modulate:a", 0.0, 0.9).set_delay(0.4)
	tw.tween_callback(l.hide)
