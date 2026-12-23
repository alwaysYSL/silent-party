class_name NPCManager
extends Node
## Scheduler AI: memanggil update_frame() semua NPC tiap frame (gerak/animasi murah),
## dan think() secara bergiliran (round-robin) sehingga tiap NPC berpikir ~10x/detik.
## Dengan 40 NPC hanya ~7 NPC yang menjalankan persepsi per frame.
##
## Query tetangga memakai brute-force atas array bertipe: untuk <= 50 aktor ini lebih
## murah daripada memelihara spatial hash (tidak ada alokasi, cache-friendly).

const THINK_HZ := 10.0
const CULL_MARGIN := 32.0

var level: Node
var npcs: Array[NPC] = []
var _rr := 0
var _view := Rect2()


func _ready() -> void:
	Events.noise.connect(_on_noise)


func add(npc: NPC) -> void:
	npcs.append(npc)


func _physics_process(delta: float) -> void:
	if npcs.is_empty():
		return
	var cam: Camera2D = level.camera
	var vs: Vector2 = Game.view_size()
	vs /= cam.zoom
	_view = Rect2(cam.get_screen_center_position() - vs * 0.5, vs).grow(CULL_MARGIN)
	for n in npcs:
		if n.dead:
			continue
		n.update_frame(delta, _view.has_point(n.position))
		n.think_accum += delta
		if n.state == NPC.S.ENGAGE:
			n.chase_step(delta)
	# round-robin think
	var count := npcs.size()
	var per_frame := ceili(count * THINK_HZ * delta)
	for i in per_frame:
		_rr = (_rr + 1) % count
		var n: NPC = npcs[_rr]
		if not n.dead:
			n.think(n.think_accum)
			n.think_accum = 0.0


## NPC yang melihat posisi pos (untuk saksi pembunuhan). Hasil diisi ke out (tanpa alokasi baru).
func witnesses(pos: Vector2, exclude: Node, out: Array) -> void:
	out.clear()
	for n in npcs:
		if n.dead or n == exclude or n.state == NPC.S.POISONED:
			continue
		if n.can_see(pos) and not crowd_blocks(n.position, pos, n, exclude):
			out.append(n)


## True jika >= 3 NPC berdiri di garis pandang a->b (kerumunan menghalangi).
func crowd_blocks(a: Vector2, b: Vector2, ex1: Node = null, ex2: Node = null) -> bool:
	var ab := b - a
	var len_sq := ab.length_squared()
	if len_sq < 1024.0:   # < 2 tile: selalu terlihat
		return false
	var hits := 0
	for n in npcs:
		if n.dead or n == ex1 or n == ex2:
			continue
		var t := (n.position - a).dot(ab) / len_sq
		if t <= 0.1 or t >= 0.9:
			continue
		var closest := a + ab * t
		if closest.distance_squared_to(n.position) < 25.0:
			hits += 1
			if hits >= 3:
				return true
	return false


func _on_noise(pos: Vector2, radius: float, amount: float, kind: String) -> void:
	for n in npcs:
		if not n.dead:
			n.on_noise(pos, radius, amount, kind)


func alive_in_radius(pos: Vector2, radius: float, out: Array) -> void:
	out.clear()
	var r2 := radius * radius
	for n in npcs:
		if not n.dead and n.position.distance_squared_to(pos) <= r2:
			out.append(n)
