class_name PoliceDispatcher
extends Node2D
## Eskalasi polisi:
##   report_filed -> ETA = max(10, 25 - 3*alert) detik (tampil di HUD)
##   -> mobil polisi masuk dari kiri jalan dengan lampu berkedip + sirene
##   -> 2 polisi turun, masuk lewat pintu depan, menyisir lokasi laporan.
## Laporan berikutnya mengarahkan polisi terdekat ke lokasi baru.

const COPS_PER_UNIT := 2

var level: Node
var eta := -1.0
var present := false
var cops: Array[NPC] = []
var _pending_pos := Vector2.ZERO
var _car: Sprite2D
var _flash_t := 0.0
var _siren_t := 0.0


func _ready() -> void:
	Events.report_filed.connect(_on_report)


func _on_report(pos: Vector2, saw_player: bool) -> void:
	if saw_player:
		level.set_description(level.description + 0.35)
	level.raise_alert(1)
	level.reported = true
	_pending_pos = pos
	if present:
		_redirect(pos)
		return
	if eta < 0.0:
		eta = maxf(10.0, 25.0 - 3.0 * level.alert)
		Events.police_dispatched.emit(eta)
		Events.feed.emit(tr("FEED_CALLED"))


func _process(delta: float) -> void:
	if eta >= 0.0:
		eta -= delta
		if eta <= 0.0:
			eta = -1.0
			_arrive()
	if _car:
		_flash_t -= delta
		if _flash_t <= 0.0:
			_flash_t = 0.25
			var flash: bool = _car.get_meta("flash", false)
			_car.set_meta("flash", not flash)
			var r: Array = Game.props_meta["police_car_flash" if not flash else "police_car"]["rect"]
			_car.region_rect = Rect2(r[0], r[1], r[2], r[3])
	if _siren_t > 0.0:
		_siren_t -= delta
		if _siren_t <= 0.0:
			Audio.set_loop("siren_loop", false)


func eta_left() -> float:
	return eta


func _arrive() -> void:
	present = true
	var cfg: Dictionary = level.data["police"]
	var y: float = cfg["car_y"] * GridWorld.TILE + GridWorld.TILE * 0.5
	var stop_x: float = cfg["car_stop_x"] * GridWorld.TILE
	_car = Sprite2D.new()
	_car.texture = Game.tex_props
	_car.region_enabled = true
	var r: Array = Game.props_meta["police_car"]["rect"]
	_car.region_rect = Rect2(r[0], r[1], r[2], r[3])
	_car.position = Vector2(-80, y)
	_car.z_index = 5
	level.entities.add_child(_car)
	Audio.set_loop("siren_loop", true, -6.0)
	_siren_t = 8.0
	var tw := create_tween()
	tw.tween_property(_car, "position:x", stop_x, 2.2).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUAD)
	tw.tween_callback(_spawn_cops)
	Events.police_arrived.emit()
	Events.feed.emit(tr("FEED_POLICE"))


func _spawn_cops() -> void:
	var entry: Array = level.data["police"]["entry"]
	var entry_pos := GridWorld.tile_pos(entry[0], entry[1])
	for i in COPS_PER_UNIT:
		var cop: NPC = level.spawn_npc(NPC.Kind.POLICE, "police", _car.position + Vector2(-8 + i * 16, -10))
		cop.stimulus_pos = _pending_pos
		cops.append(cop)
		cop.go_to(entry_pos + Vector2(i * 10 - 5, 0))
		cop._enter(NPC.S.ARRIVING)
		cop.go_to(entry_pos + Vector2(i * 10 - 5, 0))


func _redirect(pos: Vector2) -> void:
	var best: NPC = null
	var best_d := INF
	for c in cops:
		if c.dead or c.state == NPC.S.ENGAGE:
			continue
		var d := c.position.distance_to(pos)
		if d < best_d:
			best_d = d
			best = c
	if best:
		best.stimulus_pos = pos
		best._enter(NPC.S.SEARCH)
		best.go_to(pos)
