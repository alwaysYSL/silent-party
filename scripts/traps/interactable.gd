class_name Interactable
extends Node2D
## Basis objek yang bisa dipakai pemain (trap, kontainer mayat, lemari baju, telepon).
## Subclass meng-override context_for() dan complete_action().
## Node ini juga yang menggambar sprite prop-nya (posisi = tengah bawah footprint).

enum TrapState { READY, ARMED, USED }

var level: Node
var prop_name := ""
var sprite: Sprite2D
var footprint := Rect2i()      # dalam tile
var use_pos := Vector2.ZERO    # posisi berdiri di depan objek
var disabled := false
var trap_state: int = TrapState.READY


func setup(p_level: Node, p_prop: String, cell: Vector2i) -> void:
	level = p_level
	prop_name = p_prop
	var meta: Dictionary = Game.props_meta[p_prop]
	footprint = Rect2i(cell, Vector2i(maxi(1, meta["fw"]), maxi(1, meta["fh"])))
	position = Vector2((footprint.position.x + footprint.size.x * 0.5) * GridWorld.TILE,
		(footprint.end.y) * GridWorld.TILE)
	var front := Vector2i(footprint.position.x + footprint.size.x / 2, footprint.end.y)
	use_pos = GridWorld.to_world(level.grid.nearest_free(front, 2))
	sprite = Sprite2D.new()
	sprite.texture = Game.tex_props
	sprite.region_enabled = true
	sprite.centered = false
	add_child(sprite)
	set_prop(p_prop)


func set_prop(p_prop: String) -> void:
	var r: Array = Game.props_meta[p_prop]["rect"]
	sprite.region_rect = Rect2(r[0], r[1], r[2], r[3])
	var pad: float = Game.props_meta[p_prop].get("shadow_pad", 0)
	sprite.offset = Vector2(-(r[2] - pad) * 0.5, -(r[3] - pad))


## Jarak dari titik p ke footprint objek (px).
func distance_to_point(p: Vector2) -> float:
	var rect := Rect2(Vector2(footprint.position) * GridWorld.TILE, Vector2(footprint.size) * GridWorld.TILE)
	var cx := clampf(p.x, rect.position.x, rect.end.x)
	var cy := clampf(p.y, rect.position.y, rect.end.y)
	return p.distance_to(Vector2(cx, cy))


func center() -> Vector2:
	return position + Vector2(0, -GridWorld.TILE * 0.5)


## Kembalikan {} jika tidak ada aksi; atau {"action","label","duration"}.
func context_for(_player: Node) -> Dictionary:
	return {}


func complete_action(_player: Node) -> void:
	pass
