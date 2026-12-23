class_name GridWorld
extends RefCounted
## Representasi grid level: tile solid (tidak bisa dilewati), tile occlude (menghalangi
## pandangan), ID ruangan (untuk penyebaran api), pathfinding AStarGrid2D dan
## raycast line-of-sight (DDA). Semua query di sini murni dan tanpa alokasi besar.

const TILE := 16

var w := 0
var h := 0
var chars: PackedStringArray = []      # karakter map per baris
var solid := PackedByteArray()
var occlude := PackedByteArray()
var floor_ok := PackedByteArray()      # bisa terbakar / diinjak
var room := PackedInt32Array()
var astar := AStarGrid2D.new()


func setup(rows: Array, tile_defs: Dictionary) -> void:
	h = rows.size()
	w = String(rows[0]).length()
	solid.resize(w * h)
	occlude.resize(w * h)
	floor_ok.resize(w * h)
	room.resize(w * h)
	chars.resize(h)
	for y in h:
		var row: String = rows[y]
		chars[y] = row
		for x in w:
			var ch := row[x] if x < row.length() else " "
			var d: Dictionary = tile_defs.get(ch, tile_defs[" "])
			var i := y * w + x
			solid[i] = 1 if d["solid"] else 0
			occlude[i] = 1 if d["occlude"] else 0
			floor_ok[i] = 1 if d["floor"] else 0
	astar.region = Rect2i(0, 0, w, h)
	astar.cell_size = Vector2(TILE, TILE)
	astar.offset = Vector2(TILE * 0.5, TILE * 0.5)
	astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	astar.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.update()
	for y in h:
		for x in w:
			if solid[y * w + x]:
				astar.set_point_solid(Vector2i(x, y), true)


func char_at(c: Vector2i) -> String:
	if not in_bounds(c):
		return " "
	return chars[c.y][c.x]


## Tandai tile sebagai solid/occlude (dipakai prop furniture).
func block(c: Vector2i, is_solid: bool, is_occluder: bool) -> void:
	if not in_bounds(c):
		return
	var i := c.y * w + c.x
	if is_solid:
		solid[i] = 1
		astar.set_point_solid(c, true)
	if is_occluder:
		occlude[i] = 1


## Flood-fill ID ruangan. Pintu ('D') dan tile non-floor menjadi batas ruangan.
func compute_rooms() -> void:
	room.fill(-1)
	var next_id := 0
	var stack: Array[Vector2i] = []
	for y in h:
		for x in w:
			var i := y * w + x
			if room[i] != -1 or not floor_ok[i] or chars[y][x] == "D":
				continue
			stack.append(Vector2i(x, y))
			room[i] = next_id
			while not stack.is_empty():
				var c: Vector2i = stack.pop_back()
				for d in [Vector2i.RIGHT, Vector2i.LEFT, Vector2i.DOWN, Vector2i.UP]:
					var n: Vector2i = c + d
					if not in_bounds(n):
						continue
					var ni := n.y * w + n.x
					if room[ni] == -1 and floor_ok[ni] and chars[n.y][n.x] != "D":
						room[ni] = next_id
						stack.append(n)
			next_id += 1


func in_bounds(c: Vector2i) -> bool:
	return c.x >= 0 and c.y >= 0 and c.x < w and c.y < h


func is_solid(c: Vector2i) -> bool:
	return not in_bounds(c) or solid[c.y * w + c.x] == 1


func is_occluder(c: Vector2i) -> bool:
	return not in_bounds(c) or occlude[c.y * w + c.x] == 1


func room_of(c: Vector2i) -> int:
	return room[c.y * w + c.x] if in_bounds(c) else -1


static func to_cell(p: Vector2) -> Vector2i:
	return Vector2i(floori(p.x / TILE), floori(p.y / TILE))


static func to_world(c: Vector2i) -> Vector2:
	return Vector2(c.x * TILE + TILE * 0.5, c.y * TILE + TILE * 0.5)


static func tile_pos(tx: float, ty: float) -> Vector2:
	## Koordinat tile (boleh pecahan) -> posisi dunia di tengah tile.
	return Vector2(tx * TILE + TILE * 0.5, ty * TILE + TILE * 0.5)


## Line of sight dari a ke b. True jika tidak ada tile occluder di antaranya.
## Algoritma DDA (Amanatides & Woo) - hanya mengunjungi tile yang dilewati garis.
func has_los(a: Vector2, b: Vector2) -> bool:
	var c := to_cell(a)
	var end := to_cell(b)
	if c == end:
		return true
	var d := b - a
	var step_x := 1 if d.x > 0 else -1
	var step_y := 1 if d.y > 0 else -1
	var t_delta_x := INF if d.x == 0 else absf(TILE / d.x)
	var t_delta_y := INF if d.y == 0 else absf(TILE / d.y)
	var next_x := (c.x + (1 if step_x > 0 else 0)) * TILE
	var next_y := (c.y + (1 if step_y > 0 else 0)) * TILE
	var t_max_x := INF if d.x == 0 else (next_x - a.x) / d.x
	var t_max_y := INF if d.y == 0 else (next_y - a.y) / d.y
	var guard := 0
	while c != end and guard < 128:
		guard += 1
		if t_max_x < t_max_y:
			c.x += step_x
			t_max_x += t_delta_x
		else:
			c.y += step_y
			t_max_y += t_delta_y
		if c == end:
			return true
		if is_occluder(c):
			return false
	return true


## Cari tile bebas terdekat (spiral kecil) jika target solid.
func nearest_free(c: Vector2i, max_r := 4) -> Vector2i:
	if not is_solid(c):
		return c
	for r in range(1, max_r + 1):
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if absi(dx) != r and absi(dy) != r:
					continue
				var n := c + Vector2i(dx, dy)
				if not is_solid(n):
					return n
	return c


## Path dalam koordinat dunia. Mengembalikan array kosong jika tidak ada jalan.
func find_path(from: Vector2, to: Vector2) -> PackedVector2Array:
	var a := nearest_free(to_cell(from))
	var b := nearest_free(to_cell(to))
	if a == b:
		return PackedVector2Array([to_world(b)])
	return astar.get_point_path(a, b, true)


## Gerak dengan tabrakan terhadap tile solid (sumbu terpisah = bisa "meluncur" di dinding).
## Kotak tabrakan di kaki: lebar 2*rx, tinggi 2*ry.
func move(pos: Vector2, delta: Vector2, rx := 4.0, ry := 3.0) -> Vector2:
	var p := pos
	if delta.x != 0.0:
		var nx := p.x + delta.x
		if not _box_hits(Vector2(nx, p.y), rx, ry):
			p.x = nx
	if delta.y != 0.0:
		var ny := p.y + delta.y
		if not _box_hits(Vector2(p.x, ny), rx, ry):
			p.y = ny
	return p


func _box_hits(p: Vector2, rx: float, ry: float) -> bool:
	return is_solid(to_cell(p + Vector2(-rx, -ry))) or is_solid(to_cell(p + Vector2(rx, -ry))) \
		or is_solid(to_cell(p + Vector2(-rx, ry))) or is_solid(to_cell(p + Vector2(rx, ry)))


func set_burning(c: Vector2i, burning: bool) -> void:
	## Tile terbakar dihindari pathfinding NPC (kecuali tile itu memang solid).
	if not in_bounds(c) or solid[c.y * w + c.x] == 1:
		return
	astar.set_point_solid(c, burning)
