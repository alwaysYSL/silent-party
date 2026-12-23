class_name Actor
extends Node2D
## Basis semua karakter (pemain, tamu, bouncer, polisi).
## Posisi node = titik kaki. Sprite diambil dari atlas characters.png lewat region,
## jadi satu tekstur dipakai semua karakter (1 draw batch, tanpa alokasi per frame).

const WALK_SPEED := 64.0   # px/detik = 4 tile/detik

var variant_id := "guest_00"
var facing := Vector2.DOWN
var anim := "walk_down"
var anim_fps := 8.0
var anim_playing := false
var anim_loop := true
var _anim_t := 0.0
var _anim_frame := 0
var _variant_origin := Vector2.ZERO

var body: Sprite2D
var shadow: Sprite2D
var icon: Sprite2D

var dead := false
var level: Node            # referensi Level (diset saat spawn)


func _init() -> void:
	shadow = Sprite2D.new()
	shadow.centered = true
	shadow.position = Vector2(0, -1)
	add_child(shadow)
	body = Sprite2D.new()
	body.centered = false
	body.offset = Vector2(-16, -30)
	body.region_enabled = true
	add_child(body)
	icon = Sprite2D.new()
	icon.position = Vector2(0, -36)
	icon.visible = false
	add_child(icon)


func _ready() -> void:
	body.texture = Game.tex_chars
	shadow.texture = Game.tex_fx
	shadow.region_enabled = true
	shadow.region_rect = Game.fx_rect("shadow")
	icon.texture = Game.tex_fx
	icon.region_enabled = true
	set_variant(variant_id)


func set_variant(id: String) -> void:
	variant_id = id
	var v: Array = Game.char_meta["variants"].get(id, Game.char_meta["variants"]["guest_00"])
	_variant_origin = Vector2(v[0], v[1])
	_apply_frame()


func play_anim(name: String, fps := 8.0, loop := true) -> void:
	if anim == name and anim_playing:
		return
	anim = name
	anim_fps = fps
	anim_loop = loop
	anim_playing = true
	_anim_t = 0.0
	_anim_frame = 0
	_apply_frame()


func stop_anim(name := "") -> void:
	if name != "":
		anim = name
	anim_playing = false
	_anim_frame = 0
	_apply_frame()


## Panggil tiap frame dari manager.
func tick_anim(delta: float) -> void:
	if not anim_playing:
		return
	_anim_t += delta * anim_fps
	if _anim_t >= 1.0:
		_anim_t -= 1.0
		var count: int = Game.char_meta["anims"][anim][2]
		_anim_frame += 1
		if _anim_frame >= count:
			_anim_frame = 0 if anim_loop else count - 1
		_apply_frame()


func _apply_frame() -> void:
	if body == null:
		return
	var a: Array = Game.char_meta["anims"].get(anim, Game.char_meta["anims"]["walk_down"])
	var cell: float = Game.char_meta["cell"]
	body.region_rect = Rect2(_variant_origin + Vector2((a[1] + _anim_frame) * cell, a[0] * cell), Vector2(cell, cell))


## Pilih animasi jalan dari arah gerak + set flip.
func face_dir(dir: Vector2) -> void:
	if dir.length_squared() < 0.0001:
		return
	facing = dir.normalized()


## Sprite hanya punya 2 arah: setengah menghadap (3/4, wajah ke kanan) dan belakang.
## Gerak ke kiri = flip horizontal. Flip hanya diubah jika ada komponen x yang jelas
## supaya tidak berkedip saat berjalan lurus ke atas/bawah.
func walk_anim_name() -> String:
	if absf(facing.x) > 0.3:
		body.flip_h = facing.x < 0
	if absf(facing.x) > absf(facing.y) * 1.1:
		return "walk_side"
	return "walk_down" if facing.y >= 0 else "walk_up"


func animate_walk(moving: bool, fps := 8.0) -> void:
	var n := walk_anim_name()
	if moving:
		play_anim(n, fps)
	else:
		if anim != n or anim_playing:
			anim = n
			stop_anim()


func show_icon(name: String) -> void:
	if name == "":
		icon.visible = false
		return
	icon.region_rect = Game.fx_rect(name)
	icon.visible = true
