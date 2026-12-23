class_name FireGrid
extends Node2D
## Api yang menyebar antar tile di dalam satu ruangan.
## - ignite(cell): mulai api. Tiap SPREAD_TIME detik api merambat ke 4 tetangga
##   yang berupa lantai dan berada di ruangan yang sama (pintu = batas).
## - Tile terbakar BURN_TIME detik lalu padam meninggalkan bekas gosong.
## - Aktor yang berdiri di tile terbakar mati (NPC) / tertangkap (pemain).
## Sprite api di-pool; tidak ada alokasi node saat api menyebar.

const SPREAD_TIME := 0.6
const BURN_TIME := 9.0
const MAX_FLAMES := 160

var level: Node
var _cells: Dictionary = {}          # Vector2i -> [time_left, spread_t, sprite_idx]
var _burned: Dictionary = {}         # tile yang sudah pernah terbakar (tidak menyala lagi)
var _flames: Array[Sprite2D] = []
var _glows: Array[Sprite2D] = []     # cahaya oranye per api (ruangan jadi oranye seperti referensi)
var _free: Array[int] = []
var _anim_t := 0.0
var _kill_t := 0.0
var _frames: Array[Rect2] = []
var _tint: Sprite2D                  # glow oranye ruangan
var _buf: Array = []
var _to_ignite: Array[Vector2i] = []


var _add_mat := CanvasItemMaterial.new()


func _ready() -> void:
	_add_mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	for f in 4:
		_frames.append(Game.fx_rect("fire_%d" % f))
	for i in MAX_FLAMES:
		var s := Sprite2D.new()
		s.texture = Game.tex_fx
		s.region_enabled = true
		s.centered = false
		s.offset = Vector2(-8, -20)
		s.visible = false
		s.z_index = 30
		add_child(s)
		_flames.append(s)
		var gl := Sprite2D.new()
		gl.texture = Game.tex_glow
		gl.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		gl.material = _add_mat
		gl.modulate = Color(1.0, 0.45, 0.12, 0.28)
		gl.scale = Vector2(0.55, 0.55)
		gl.visible = false
		gl.z_index = 21
		add_child(gl)
		_glows.append(gl)
		_free.append(MAX_FLAMES - 1 - i)


func is_active() -> bool:
	return not _cells.is_empty()


func is_burning(c: Vector2i) -> bool:
	return _cells.has(c)


func ignite(c: Vector2i, exact := false) -> void:
	var g: GridWorld = level.grid
	if not exact:
		c = g.nearest_free(c, 2)
	if _cells.has(c) or _burned.has(c) or _free.is_empty():
		return
	if not g.floor_ok[c.y * g.w + c.x]:
		return
	var idx: int = _free.pop_back()
	var s := _flames[idx]
	s.position = GridWorld.to_world(c) + Vector2(0, 8)
	s.visible = true
	s.region_rect = _frames[randi() % 4]
	_glows[idx].position = s.position + Vector2(0, -6)
	_glows[idx].visible = true
	_cells[c] = [BURN_TIME + randf() * 2.0, SPREAD_TIME, idx]
	_burned[c] = true
	g.set_burning(c, true)
	if _cells.size() == 1:
		Audio.set_loop("fire_loop", true, -4.0)


func _process(delta: float) -> void:
	if _cells.is_empty():
		return
	var g: GridWorld = level.grid
	_anim_t += delta * 10.0
	var frame_shift := int(_anim_t)
	_to_ignite.clear()
	var to_remove: Array[Vector2i] = []
	for c: Vector2i in _cells:
		var data: Array = _cells[c]
		data[0] -= delta
		data[1] -= delta
		var s := _flames[data[2]]
		s.region_rect = _frames[(frame_shift + c.x + c.y) % 4]
		_glows[data[2]].modulate.a = 0.22 + 0.08 * sin(_anim_t * 0.7 + c.x)
		if data[1] <= 0.0 and data[0] > 2.0:
			data[1] = 99.0   # hanya menyebar sekali
			var r := g.room_of(c)
			for d in [Vector2i.RIGHT, Vector2i.LEFT, Vector2i.DOWN, Vector2i.UP]:
				var n: Vector2i = c + d
				if g.room_of(n) == r and r != -1 and not _burned.has(n):
					_to_ignite.append(n)
		if data[0] <= 0.0:
			to_remove.append(c)
	for c in to_remove:
		var data: Array = _cells[c]
		_flames[data[2]].visible = false
		_glows[data[2]].visible = false
		_free.append(data[2])
		_cells.erase(c)
		g.set_burning(c, false)
		level.fx.add_decal("scorch_%d" % (randi() % 2), GridWorld.to_world(c))
	for n in _to_ignite:
		_ignite_spread(n)
	if _cells.is_empty():
		Audio.set_loop("fire_loop", false)
	# cek korban 5x per detik
	_kill_t -= delta
	if _kill_t <= 0.0:
		_kill_t = 0.2
		_burn_actors()


func _ignite_spread(c: Vector2i) -> void:
	var g: GridWorld = level.grid
	if _cells.has(c) or _burned.has(c) or _free.is_empty():
		return
	var i := c.y * g.w + c.x
	if not g.floor_ok[i]:
		return
	# tile berisi furniture solid tetap bisa terbakar (sofa dsb), tapi bukan dinding
	if g.char_at(c) == "#":
		return
	ignite(c, true)


func _burn_actors() -> void:
	for n in level.npc_manager.npcs:
		if not n.dead and _cells.has(GridWorld.to_cell(n.position)):
			level.trap_kill(n, "fire", null)
	var pl: Node2D = level.player
	if pl and not pl.caught and _cells.has(GridWorld.to_cell(pl.position)):
		pl.get_caught("fire")


## Posisi api terdekat yang terlihat dari pos (Vector2.INF jika tidak ada).
func visible_fire_near(pos: Vector2, radius: float) -> Vector2:
	if _cells.is_empty():
		return Vector2(INF, INF)
	var r2 := radius * radius
	var best := Vector2(INF, INF)
	var best_d := INF
	for c: Vector2i in _cells:
		var p := GridWorld.to_world(c)
		var d := p.distance_squared_to(pos)
		if d < r2 and d < best_d and level.grid.has_los(pos, p):
			best_d = d
			best = p
	return best
