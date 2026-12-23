class_name Level
extends Node2D
## Level director: merakit level dari data JSON (tile, prop, trap, NPC), memegang
## state dunia (mayat, darah, alert, deskripsi saksi), skor, dan alur menang/kalah.
## Level baru cukup dibuat sebagai file JSON di data/levels/ tanpa kode baru.

const INTERACT_RANGE := 14.0
const BODY_RANGE := 18.0
const MULTI_WINDOW := 1.5
const ROLE_SCRIPTS := {
	"trap_speaker": preload("res://scripts/traps/speaker_trap.gd"),
	"trap_stove": preload("res://scripts/traps/stove_trap.gd"),
	"trap_poison": preload("res://scripts/traps/poison_trap.gd"),
	"container": preload("res://scripts/traps/body_container.gd"),
	"wardrobe": preload("res://scripts/traps/wardrobe.gd"),
	"phone": preload("res://scripts/traps/phone.gd"),
}

var data: Dictionary
var grid := GridWorld.new()
var tilemap: TileMapLayer
var entities: Node2D
var camera: Camera2D
var player: Player
var npc_manager: NPCManager
var police: PoliceDispatcher
var fire: FireGrid
var fx: FX
var hud: Node

var interactables: Array[Interactable] = []
var poison_traps: Array[Interactable] = []
var phone: Interactable = null
var bodies: Array[NPC] = []
var blood_spots := PackedVector2Array()
var slots: Array = []
var flee_points: Array[Vector2] = []
var exit_points: Array[Vector2] = []
var fire_source: Node = null

var alert := 0
var description := 0.0
var reported := false
var points := 0
var kills := 0
var total_targets := 0
var elapsed := 0.0
var finished := false
var _chasers: Dictionary = {}
var _multi: Dictionary = {}        # source_id -> [count, time_left, pos]
var _vignette: TextureRect
var _bright: ColorRect
var _shake := 0.0
var _shake_t := 0.0
var _glows: Array = []             # [sprite, base_alpha, pulse_speed]
var _tmp: Array = []
var stats := {"clean": 0, "witnessed": 0, "accident": 0, "hidden": 0, "multi": 0}


func _ready() -> void:
	var def: Dictionary = Game.current_level_def()
	data = Game.read_json(def["file"])
	_build_world()
	_spawn_actors()
	_build_systems()
	Events.kill_committed.connect(_on_kill_committed)
	Events.body_hidden.connect(_on_body_hidden)
	Events.player_caught.connect(_on_player_caught)
	Events.screen_shake.connect(_on_shake)
	Audio.start_music(data.get("music", "music_party"))
	Events.kills_changed.emit(kills, total_targets)
	Events.score_changed.emit(points)
	Events.alert_changed.emit(alert)
	if Game.autotest:
		var bot := preload("res://scripts/tests/autotest.gd").new()
		bot.level = self
		add_child(bot)


# =============================================================================
# BUILD
# =============================================================================
func _build_world() -> void:
	var tdefs: Dictionary = Game.tiles_meta["defs"]
	grid.setup(data["map"], tdefs)

	var bg := CanvasModulate.new()
	bg.color = Color(0.92, 0.9, 1.0)
	add_child(bg)

	# --- tilemap dari atlas tiles.png (TileSet dibuat di kode, tanpa editor) ---
	var per_row: int = Game.tiles_meta["per_row"]
	var anim_frames := {}          # index tile pertama -> jumlah frame (lantai dansa)
	var skip := {}
	for ch in tdefs:
		var n: int = int(tdefs[ch].get("anim", 0))
		if n > 1:
			var first: int = tdefs[ch]["variants"][0]
			if first % per_row + n <= per_row:   # frame harus satu baris di atlas
				anim_frames[first] = n
				for k in range(1, n):
					skip[first + k] = true
	var ts := TileSet.new()
	ts.tile_size = Vector2i(16, 16)
	var src := TileSetAtlasSource.new()
	src.texture = Game.tex_tiles
	src.texture_region_size = Vector2i(16, 16)
	for i in int(Game.tiles_meta["count"]):
		if skip.has(i):
			continue
		var ac := Vector2i(i % per_row, i / per_row)
		src.create_tile(ac)
		if anim_frames.has(i):
			src.set_tile_animation_frames_count(ac, anim_frames[i])
			for f in anim_frames[i]:
				src.set_tile_animation_frame_duration(ac, f, 0.45)
	ts.add_source(src, 0)
	tilemap = TileMapLayer.new()
	tilemap.tile_set = ts
	tilemap.z_index = -10
	add_child(tilemap)
	var ao_layer := TileMapLayer.new()
	ao_layer.tile_set = ts
	ao_layer.z_index = -8
	add_child(ao_layer)
	var ao: Dictionary = Game.tiles_meta["ao"]
	for y in grid.h:
		for x in grid.w:
			var c := Vector2i(x, y)
			var ch := grid.char_at(c)
			var idx: int
			if ch in WALL_CHARS:
				idx = _wall_tile(c)
			else:
				var d: Dictionary = tdefs.get(ch, tdefs[" "])
				var variants: Array = d["variants"]
				idx = variants[(x * 7 + y * 13) % variants.size()]
			tilemap.set_cell(c, 0, Vector2i(idx % per_row, idx / per_row))
			var ak := _ao_key(c, tdefs)
			if ak != "":
				var ai: int = ao[ak]
				ao_layer.set_cell(c, 0, Vector2i(ai % per_row, ai / per_row))

	fx = FX.new()
	add_child(fx)

	entities = Node2D.new()
	entities.y_sort_enabled = true
	add_child(entities)

	# --- prop & interactable ---
	for p in data["props"]:
		var pname: String = p[0]
		var cell := Vector2i(int(p[1]), int(p[2]))
		var role: String = p[3] if p.size() > 3 else ""
		var meta: Dictionary = Game.props_meta[pname]
		var layer: String = meta.get("layer", "")
		if layer == "":
			for fy in maxi(1, meta["fh"]):
				for fx_i in maxi(1, meta["fw"]):
					grid.block(cell + Vector2i(fx_i, fy), meta["solid"], meta["occlude"])
		if role != "":
			var it: Interactable = ROLE_SCRIPTS[role].new()
			entities.add_child(it)
			it.setup(self, pname, cell)
			interactables.append(it)
			if role == "phone":
				phone = it
			elif role == "trap_poison":
				poison_traps.append(it)
		else:
			var s := Sprite2D.new()
			s.texture = Game.tex_props
			s.region_enabled = true
			var r: Array = meta["rect"]
			s.region_rect = Rect2(r[0], r[1], r[2], r[3])
			s.centered = false
			var fw: int = maxi(1, meta["fw"])
			var fh: int = maxi(1, meta["fh"])
			match layer:
				"floor":
					# karpet/keset: digambar di atas lantai, di bawah semua aktor
					s.position = Vector2(cell) * 16.0
					s.z_index = -9
					add_child(s)
				"wall":
					# dekor di muka dinding
					s.offset = Vector2(-r[2] * 0.5, -r[3])
					s.position = Vector2((cell.x + fw * 0.5) * 16.0, (cell.y + 1) * 16.0 - 2.0)
					s.z_index = -7
					add_child(s)
				_:
					var pad: float = meta.get("shadow_pad", 0)
					s.offset = Vector2(-(r[2] - pad) * 0.5, -(r[3] - pad))
					s.position = Vector2((cell.x + fw * 0.5) * 16.0, (cell.y + fh) * 16.0)
					entities.add_child(s)
	# interactable dibuat sebelum semua prop diblok; hitung ulang posisi berdiri
	for it in interactables:
		var front := Vector2i(it.footprint.position.x + it.footprint.size.x / 2, it.footprint.end.y)
		it.use_pos = GridWorld.to_world(grid.nearest_free(front, 2))
	grid.compute_rooms()

	_scatter_litter()

	# --- slot aktivitas ---
	for s in data["slots"]:
		var cells: Array[Vector2i] = []
		if s.has("rect"):
			var rc: Array = s["rect"]
			for y in range(rc[1], rc[3] + 1):
				for x in range(rc[0], rc[2] + 1):
					cells.append(Vector2i(x, y))
		else:
			for c in s["cells"]:
				cells.append(Vector2i(c[0], c[1]))
		var center := Vector2.ZERO
		for c in cells:
			center += GridWorld.to_world(c)
		center /= cells.size()
		slots.append({
			"kind": s["kind"], "cells": cells, "dur": s["dur"], "center": center,
			"cap": int(s["cap"]) if s.has("rect") else cells.size(), "used": 0, "taken": {},
		})
	for fp in data["flee_points"]:
		flee_points.append(GridWorld.tile_pos(fp[0], fp[1]))
	for ep in data["exit_cells"]:
		exit_points.append(GridWorld.tile_pos(ep[0], ep[1]))

	# --- glow neon (blend add) ---
	var mat := CanvasItemMaterial.new()
	mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	for gdef in data.get("glows", []):
		var g := Sprite2D.new()
		g.texture = Game.tex_glow
		g.material = mat
		g.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		var col: Array = gdef["color"]
		var alpha: float = gdef.get("alpha", 0.45)
		g.modulate = Color(col[0], col[1], col[2], alpha)
		var sc: float = gdef["scale"]
		g.scale = Vector2(sc * float(gdef.get("sx", 1.0)), sc * float(gdef.get("sy", 1.0)))
		g.position = GridWorld.tile_pos(gdef["pos"][0], gdef["pos"][1])
		g.z_index = 20
		add_child(g)
		_glows.append([g, alpha, float(gdef.get("pulse", 0))])
	# vignette layar (gelap di tepi, seperti referensi)
	var vl := CanvasLayer.new()
	vl.layer = 1
	add_child(vl)
	# kecerahan (shader membaca layar) - hanya aktif jika pengaturan != 100%
	_bright = ColorRect.new()
	_bright.set_anchors_preset(Control.PRESET_FULL_RECT)
	_bright.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var sm := ShaderMaterial.new()
	sm.shader = load("res://assets/shaders/brightness.gdshader")
	_bright.material = sm
	vl.add_child(_bright)
	var vr := TextureRect.new()
	_vignette = vr
	vr.texture = load("res://assets/sprites/vignette.png")
	vr.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	vr.set_anchors_preset(Control.PRESET_FULL_RECT)
	vr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	vr.stretch_mode = TextureRect.STRETCH_SCALE
	vr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	vl.add_child(vr)


const WALL_CHARS := ["#", "O"]


## Sampah pesta (gelas, kaleng, botol, piring, konfeti) sebagai decal lantai.
## Posisi deterministik dari seed level, supaya tampilan sama di setiap retry.
func _scatter_litter() -> void:
	var cfg: Dictionary = data.get("litter", {})
	if cfg.is_empty():
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = int(cfg.get("seed", 1))
	var names: Array = []
	for k in Game.fx_meta:
		if String(k).begins_with("litter_") and k != "litter_confetti":
			names.append(k)
	names.sort()
	var tdefs: Dictionary = Game.tiles_meta["defs"]
	var count: int = int(cfg.get("count", 0))
	var confetti: int = int(cfg.get("dance_confetti", 0))
	var placed := 0
	var conf_placed := 0
	var tries := 0
	while (placed < count or conf_placed < confetti) and tries < (count + confetti) * 30:
		tries += 1
		var c := Vector2i(rng.randi_range(1, grid.w - 2), rng.randi_range(1, grid.h - 2))
		var ch := grid.char_at(c)
		if grid.is_solid(c) or ch == "D":
			continue
		var p := GridWorld.to_world(c) + Vector2(rng.randf_range(-6, 6), rng.randf_range(-6, 6))
		if ch == "x":
			if conf_placed < confetti:
				fx.add_decal("litter_confetti", p)
				conf_placed += 1
			continue
		if placed >= count:
			continue
		var outdoor: bool = tdefs.get(ch, tdefs[" "]).get("outdoor", false)
		if outdoor and (rng.randf() > 0.12 or ch in ["=", "-", "c"]):
			continue
		fx.add_decal(names[rng.randi() % names.size()], p)
		placed += 1


func _is_open(c: Vector2i) -> bool:
	var ch := grid.char_at(c)
	return not (ch in WALL_CHARS) and ch != " "


## Autotile dinding: mask tetangga terbuka (1=N 2=E 4=S 8=W). Jika selatan terbuka,
## pakai tile "muka dinding" (interior/eksterior, jendela untuk 'O' di fasad).
func _wall_tile(c: Vector2i) -> int:
	var mask := 0
	if _is_open(c + Vector2i.UP): mask |= 1
	if _is_open(c + Vector2i.RIGHT): mask |= 2
	if _is_open(c + Vector2i.DOWN): mask |= 4
	if _is_open(c + Vector2i.LEFT): mask |= 8
	if mask & 4:
		var below: Dictionary = Game.tiles_meta["defs"].get(grid.char_at(c + Vector2i.DOWN), {})
		var outdoor: bool = below.get("outdoor", false)
		if grid.char_at(c) == "O" and outdoor:
			return Game.tiles_meta["wall_window"]
		var faces: Array = Game.tiles_meta["wall_face_out" if outdoor else "wall_face_in"]
		return faces[mask & ~4]
	return Game.tiles_meta["wall_top"][mask]


## Bayangan ambient di lantai dalam ruangan yang menempel dinding.
func _ao_key(c: Vector2i, tdefs: Dictionary) -> String:
	var ch := grid.char_at(c)
	if ch in WALL_CHARS:
		return ""
	var d: Dictionary = tdefs.get(ch, tdefs[" "])
	if d["outdoor"] or d["solid"]:
		return ""
	var k := ""
	if grid.char_at(c + Vector2i.UP) in WALL_CHARS: k += "n"
	if grid.char_at(c + Vector2i.LEFT) in WALL_CHARS: k += "w"
	if grid.char_at(c + Vector2i.RIGHT) in WALL_CHARS: k += "e"
	return k if Game.tiles_meta["ao"].has(k) else ""


func _spawn_actors() -> void:
	player = Player.new()
	player.level = self
	player.apply_character(Game.selected_character())
	var sp: Array = data["player_spawn"]
	player.position = GridWorld.tile_pos(sp[0], sp[1])
	entities.add_child(player)

	npc_manager = NPCManager.new()
	npc_manager.level = self
	add_child(npc_manager)

	var guest_ids: Array = Game.char_meta["guest_ids"].duplicate()
	guest_ids.shuffle()
	var gi := 0
	for entry in data["npcs"]:
		var kind_name: String = entry["kind"]
		var count: int = int(entry.get("count", 1))
		for i in count:
			var kind: int = NPC.Kind.GUEST
			var variant: String = entry.get("variant", "")
			match kind_name:
				"guest":
					kind = NPC.Kind.GUEST
				"party_animal":
					kind = NPC.Kind.PARTY_ANIMAL
					variant = "party_animal"
				"dj", "bartender":
					kind = NPC.Kind.STAFF
				"bouncer":
					kind = NPC.Kind.BOUNCER
			if variant == "":
				variant = guest_ids[gi % guest_ids.size()]
				gi += 1
			var pos: Vector2
			if entry.has("pos"):
				pos = GridWorld.tile_pos(entry["pos"][0], entry["pos"][1])
			elif entry.has("patrol"):
				pos = GridWorld.tile_pos(entry["patrol"][0][0], entry["patrol"][0][1])
			else:
				pos = random_floor_pos(true)
			var n := spawn_npc(kind, variant, pos)
			if kind == NPC.Kind.STAFF:
				n.home_pos = pos
				n.home_anim = "dance" if kind_name == "dj" else "idle"
			if entry.has("patrol"):
				for pt in entry["patrol"]:
					n.patrol.append(GridWorld.tile_pos(pt[0], pt[1]))
	for n in npc_manager.npcs:
		if n.counts_as_target:
			total_targets += 1


func spawn_npc(kind: int, variant: String, pos: Vector2) -> NPC:
	var n := NPC.new()
	n.setup(kind, variant, self)
	n.position = pos
	entities.add_child(n)
	npc_manager.add(n)
	return n


func _build_systems() -> void:
	fire = FireGrid.new()
	fire.level = self
	add_child(fire)
	police = PoliceDispatcher.new()
	police.level = self
	add_child(police)

	camera = Camera2D.new()
	camera.position_smoothing_enabled = true
	camera.position_smoothing_speed = 7.0
	camera.limit_left = 0
	camera.limit_top = 0
	camera.limit_right = grid.w * GridWorld.TILE
	camera.limit_bottom = grid.h * GridWorld.TILE
	camera.position = player.position
	add_child(camera)
	camera.make_current()
	camera.reset_smoothing.call_deferred()
	_apply_view_settings()
	Game.settings_changed.connect(func(_k): _apply_view_settings())
	Game.view_resized.connect(_apply_view_settings)

	hud = preload("res://scripts/ui/hud.gd").new()
	hud.level = self
	add_child(hud)


# =============================================================================
# LOOP
# =============================================================================
func _process(delta: float) -> void:
	if not finished:
		elapsed += delta
	camera.position = player.position + Vector2(0, -8)
	Audio.listener_pos = camera.get_screen_center_position()
	if _shake_t > 0.0:
		_shake_t -= delta
		camera.offset = Vector2(randf_range(-_shake, _shake), randf_range(-_shake, _shake))
		if _shake_t <= 0.0:
			camera.offset = Vector2.ZERO
	# multikill window
	if not _multi.is_empty():
		for key in _multi.keys():
			var m: Array = _multi[key]
			m[1] -= delta
			if m[1] <= 0.0:
				if m[0] >= 2:
					_award_multikill(m[0], m[2])
				_multi.erase(key)
	var t := Time.get_ticks_msec() / 1000.0
	for g in _glows:
		if g[2] > 0.0:
			g[0].modulate.a = g[1] * (0.7 + 0.3 * sin(t * g[2]))
	Audio.set_tension(not _chasers.is_empty() or police.eta >= 0.0)


## Terapkan pengaturan tampilan: zoom kamera, kecerahan, bayangan tepi.
func _apply_view_settings() -> void:
	var z := Game.world_zoom()
	# jangan zoom keluar melebihi ukuran peta (kamera tidak bisa menampilkan di luar batas)
	var vs := Game.view_size()
	var min_z := maxf(vs.x / float(grid.w * GridWorld.TILE), vs.y / float(grid.h * GridWorld.TILE))
	camera.zoom = Vector2.ONE * maxf(z, min_z)
	var b := float(Game.get_setting("brightness", 1.0))
	_bright.visible = absf(b - 1.0) > 0.01
	(_bright.material as ShaderMaterial).set_shader_parameter("brightness", b)
	_vignette.modulate.a = float(Game.get_setting("vignette", 1.0))


func _on_shake(strength: float, duration: float) -> void:
	_shake = strength
	_shake_t = duration


# =============================================================================
# QUERY UNTUK AI
# =============================================================================
func police_present() -> bool:
	return police.present


func raise_alert(n: int) -> void:
	var prev := alert
	alert = clampi(alert + n, 0, 5)
	if alert != prev:
		Events.alert_changed.emit(alert)


func set_description(v: float) -> void:
	description = clampf(v, 0.0, 1.0)
	if hud:
		hud.set_description(description)


func set_chasing(npc: Node, on: bool) -> void:
	var was := not _chasers.is_empty()
	if on:
		_chasers[npc] = true
	else:
		_chasers.erase(npc)
	var now := not _chasers.is_empty()
	if was != now:
		Events.chase_changed.emit(now)
		if now:
			Game.vibrate(40)


func nearest_exit(from: Vector2) -> Vector2:
	var best := exit_points[0]
	for e in exit_points:
		if e.distance_squared_to(from) < best.distance_squared_to(from):
			best = e
	return best


func flee_point_from(danger: Vector2) -> Vector2:
	# titik terjauh dari bahaya, dengan sedikit acak supaya tidak semua ke tempat sama
	var best := flee_points[0]
	var best_score := -INF
	for p in flee_points:
		var s := p.distance_to(danger) + randf_range(0, 120)
		if s > best_score:
			best_score = s
			best = p
	return best


func random_floor_pos(indoor_only := false) -> Vector2:
	for i in 200:
		var c := Vector2i(randi_range(1, grid.w - 2), randi_range(1, grid.h - 2))
		if grid.is_solid(c):
			continue
		var ch := grid.char_at(c)
		if indoor_only and ch in ['"', "_", "=", "-"]:
			continue
		if ch in ["=", "-"]:
			continue
		return GridWorld.to_world(c)
	return player.position


func slot_center(slot: Dictionary) -> Vector2:
	return slot.get("center", Vector2.ZERO)


func reserve_slot(npc: NPC, weights: Dictionary) -> Dictionary:
	var total := 0.0
	for s in slots:
		if s["used"] < s["cap"]:
			total += float(weights.get(s["kind"], 0.0))
	if total <= 0.0:
		return {}
	var r := randf() * total
	for s in slots:
		if s["used"] >= s["cap"]:
			continue
		r -= float(weights.get(s["kind"], 0.0))
		if r <= 0.0:
			var cells: Array = s["cells"]
			var start := randi() % cells.size()
			for k in cells.size():
				var c: Vector2i = cells[(start + k) % cells.size()]
				if not s["taken"].has(c):
					s["taken"][c] = npc
					s["used"] += 1
					return {"slot": s, "cell": c}
			return {}
	return {}


func release_slot(slot: Dictionary, cell: Vector2i) -> void:
	if slot["taken"].has(cell):
		slot["taken"].erase(cell)
		slot["used"] = maxi(0, slot["used"] - 1)


func on_drink(npc: NPC, cell: Vector2i) -> void:
	var p := GridWorld.to_world(cell)
	for t in poison_traps:
		if t.distance_to_point(p) < 24.0:
			var delay := float(Game.selected_character()["stats"].get("poison_delay", 4.0))
			t.on_drink(npc, delay)


func secure_body(b: NPC) -> void:
	b.secured = true
	b.body.region_rect = Rect2(_rect("body_bag"))
	b.body.texture = Game.tex_props
	b.body.offset = Vector2(-15, -8)
	b.body.modulate = Color.WHITE


func _rect(prop: String) -> Rect2:
	var r: Array = Game.props_meta[prop]["rect"]
	return Rect2(r[0], r[1], r[2], r[3])


# =============================================================================
# KONTEKS PEMAIN
# =============================================================================
func find_context(pl: Player) -> Dictionary:
	if pl.carrying != null:
		var best: Interactable = null
		var best_d := INTERACT_RANGE
		for it in interactables:
			if it is BodyContainer:
				var d := it.distance_to_point(pl.position)
				if d < best_d:
					best_d = d
					best = it
		if best:
			var ctx := best.context_for(pl)
			ctx["target"] = best
			return ctx
		return {"action": "drop", "label": "CTX_DROP"}
	var body_best: NPC = null
	var bd := BODY_RANGE
	for b in bodies:
		if b.is_hidden or b.carried or b.secured:
			continue
		var d := b.position.distance_to(pl.position)
		if d < bd:
			bd = d
			body_best = b
	if body_best:
		return {"action": "drag", "label": "CTX_DRAG", "target": body_best}
	var best_it: Interactable = null
	var best_ctx := {}
	var best_d2 := INTERACT_RANGE
	for it in interactables:
		var d := it.distance_to_point(pl.position)
		if d >= best_d2:
			continue
		var ctx := it.context_for(pl)
		if ctx.is_empty():
			continue
		best_d2 = d
		best_it = it
		best_ctx = ctx
	if best_it:
		best_ctx["target"] = best_it
	return best_ctx


# =============================================================================
# TRAP & KEMATIAN
# =============================================================================
func explode(pos: Vector2, radius: float, source: Node) -> void:
	fx.explosion(pos)
	Audio.play("explosion", pos)
	Game.vibrate(60)
	Events.trap_triggered.emit(source, pos)
	npc_manager.alive_in_radius(pos, radius, _tmp)
	for n in _tmp.duplicate():
		trap_kill(n, "explosion", source)
	if player.position.distance_to(pos) < radius * 0.8:
		player.get_caught("explosion")
	Events.noise.emit(pos, 200.0, 50.0, "explosion")


func trap_kill(n: NPC, cause: String, source: Node) -> void:
	if n.dead:
		return
	n.set_meta("trap_source", source if source else fire_source)
	n.die(cause)
	fx.blood_burst(n.position + Vector2(0, -6), Vector2.UP, 8)


func on_npc_died(npc: NPC, cause: String) -> void:
	bodies.append(npc)
	npc.z_index = -2
	if npc.counts_as_target:
		kills += 1
		Events.kills_changed.emit(kills, total_targets)
	if cause != "melee":
		var src: Node = npc.get_meta("trap_source", null)
		var key := src.get_instance_id() if src else 0
		if _multi.has(key):
			_multi[key][0] += 1
		else:
			_multi[key] = [1, MULTI_WINDOW, npc.position]
		Events.kill_committed.emit(npc, cause, npc.position, false)
	if kills >= total_targets and not finished:
		_victory.call_deferred()


func _on_kill_committed(victim: Node, cause: String, pos: Vector2, witnessed: bool) -> void:
	var npc := victim as NPC
	var pts := 0
	var label := ""
	var col := Color(1, 1, 1)
	if cause == "melee":
		if witnessed:
			pts = 25
			label = tr("POP_WITNESSED")
			col = Color(1, 0.4, 0.4)
			stats["witnessed"] += 1
		else:
			pts = 100
			label = tr("POP_CLEAN")
			col = Color(1, 0.4, 0.8)
			stats["clean"] += 1
		if npc.kind == NPC.Kind.BOUNCER:
			pts += 200
	else:
		pts = 150
		label = tr("POP_ACCIDENT")
		col = Color(1, 0.75, 0.3)
		stats["accident"] += 1
		if npc.kind == NPC.Kind.POLICE:
			pts += 150
	add_points(pts)
	Events.popup.emit("+%d %s" % [pts, label], pos, col)
	Events.feed.emit("%s  +%d" % [label, pts])


func _award_multikill(count: int, pos: Vector2) -> void:
	var bonus := 100 * (count - 1)
	stats["multi"] += 1
	add_points(bonus)
	Audio.play("multikill")
	Events.multikill.emit(count, pos)
	Events.popup.emit("MULTI-KILL x%d  +%d" % [count, bonus], pos + Vector2(0, -12), Color(1, 0.9, 0.2))


func _on_body_hidden(_b: Node) -> void:
	stats["hidden"] += 1
	add_points(50)
	Events.popup.emit("+50 %s" % tr("POP_HIDDEN"), player.position, Color(0.6, 0.9, 1))


func add_points(p: int) -> void:
	points += p
	Events.score_changed.emit(points)


# =============================================================================
# AKHIR LEVEL
# =============================================================================
func _victory() -> void:
	if finished:
		return
	finished = true
	Events.level_completed.emit()
	Game.slowmo(0.3, 1.2)
	Game.vibrate(30)
	var ghost := not reported
	var par: float = float(data.get("par_time", 300))
	var time_bonus := int(maxf(0.0, par - elapsed) * 5.0)
	var ghost_bonus := 2000 if ghost else 0
	var kill_points := points
	var total := points + time_bonus + ghost_bonus
	var thresholds: Array = data.get("stars", [1500, 2600])
	# 1 bintang = selesai, 2 = skor >= ambang 1, 3 = skor >= ambang 2 atau ghost clear
	var stars := 1
	if total >= int(thresholds[0]):
		stars = 2
	if total >= int(thresholds[1]) or ghost:
		stars = 3
	var id: String = data["id"]
	var new_best := Game.record_result(id, total, stars, ghost, kills)
	Game.last_result = {
		"kill_points": kill_points, "time_bonus": time_bonus, "ghost_bonus": ghost_bonus,
		"total": total, "stars": stars, "ghost": ghost, "new_best": new_best, "time": elapsed,
		"stats": stats.duplicate(),
	}
	await get_tree().create_timer(1.6, true, false, true).timeout
	Audio.set_tension(false)
	Audio.play("victory")
	hud.show_victory(Game.last_result)


func _on_player_caught(reason: String) -> void:
	if finished:
		return
	finished = true
	Audio.play("caught")
	Events.screen_shake.emit(3.0, 0.3)
	Game.slowmo(0.25, 0.8)
	hud.flash_red()
	await get_tree().create_timer(1.3, true, false, true).timeout
	Audio.play("gameover")
	hud.show_game_over(reason)


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST or what == NOTIFICATION_APPLICATION_PAUSED:
		if hud and not finished:
			hud.set_paused(true)


func _exit_tree() -> void:
	Audio.stop_music()
	Audio.set_loop("siren_loop", false)
	Audio.set_loop("fire_loop", false)
