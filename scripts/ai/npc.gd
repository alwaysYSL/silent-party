class_name NPC
extends Actor
## NPC dengan state machine + sistem awareness (suspicion).
##
## Alur state tamu:
##   IDLE (aktivitas pesta) -> SUSPICIOUS "?" (awareness >= 30)
##   -> INVESTIGATE "!" kuning (>= 60) -> PANIC "!" merah (100 / lihat pembunuhan)
##   -> REPORT (lari ke telepon) atau FLEE (kabur)
## Bouncer & polisi memakai PATROL/SEARCH -> ENGAGE (mengejar pemain).
##
## Pembagian kerja per frame:
##   update_frame(delta)  - gerak + animasi (setiap frame, murah)
##   think(dt)            - persepsi + keputusan (dipanggil NPCManager ~10 Hz, bergiliran)

enum Kind { GUEST, STAFF, PARTY_ANIMAL, BOUNCER, POLICE }
enum S { IDLE, SUSPICIOUS, INVESTIGATE, PANIC, REPORT, FLEE, ENGAGE, SEARCH, POISONED, DEAD, ARRIVING }

const SIGHT_RANGE := 112.0                    # 7 tile
const SIGHT_COS := 0.64                       # cos(50 deg) -> cone 100 derajat
const NEAR_SENSE := 18.0                      # jarak "merasakan" tanpa melihat
const CATCH_DIST := 10.0
const TH_SUSPICIOUS := 30.0
const TH_INVESTIGATE := 60.0
const MEMORY_TIME := 10.0

const ACTIVITY_WEIGHTS := {
	Kind.GUEST: {"dance": 3.0, "drink": 2.0, "punch": 1.0, "talk": 3.0, "sit": 2.0, "toilet": 0.6, "smoke": 1.2},
	Kind.PARTY_ANIMAL: {"dance": 5.0, "drink": 3.0, "punch": 2.0, "talk": 1.0, "sit": 0.5, "toilet": 0.5, "smoke": 0.5},
}

var kind: int = Kind.GUEST
var state: int = S.IDLE
var awareness := 0.0
var stimulus_pos := Vector2.ZERO
var murder_evidence := false
var saw_player := false
var state_time := 0.0
var counts_as_target := true
var think_accum := 0.0

# gerak
var path := PackedVector2Array()
var path_i := 0
var moving := false
var speed := 40.0
var _repath_t := 0.0

# aktivitas
var slot: Dictionary = {}
var slot_cell := Vector2i(-1, -1)
var activity_time := 0.0
var activity_kind := ""
var _glance_t := 0.0
var home_pos := Vector2.ZERO
var home_anim := ""
var patrol: Array = []
var patrol_i := 0
var _idle_wait := 0.0

# kejar
var lost_sight_t := 0.0
var last_seen := Vector2.ZERO
var _phase := 0
var poison_t := 0.0
var _emote_t := randf_range(2.0, 10.0)   # ikon suasana pesta (not, obrolan, hati)
var _emote_on := 0.0

# data mayat (NPC yang mati menjadi mayat)
var death_cause := ""
var murder := false
var is_hidden := false
var carried := false
var discovered := false
var secured := false


func setup(p_kind: int, p_variant: String, p_level: Node) -> void:
	kind = p_kind
	variant_id = p_variant
	level = p_level
	counts_as_target = kind in [Kind.GUEST, Kind.STAFF, Kind.PARTY_ANIMAL]
	match kind:
		Kind.BOUNCER:
			speed = 40.0
		Kind.POLICE:
			speed = 50.0
		_:
			speed = randf_range(36.0, 44.0)
	_glance_t = randf_range(1.0, 4.0)


# =============================================================================
# FRAME UPDATE (gerak + animasi)
# =============================================================================
func update_frame(delta: float, on_screen: bool) -> void:
	if dead:
		return
	state_time += delta
	if moving:
		_follow_path(delta)
	elif state == S.ENGAGE:
		pass
	if on_screen:
		tick_anim(delta)


func _current_speed() -> float:
	match state:
		S.PANIC, S.REPORT, S.FLEE:
			return 88.0
		S.ENGAGE:
			return 82.0 if kind == Kind.POLICE else 78.0
		S.INVESTIGATE:
			return speed * 1.1
	return speed


func _follow_path(delta: float) -> void:
	if path_i >= path.size():
		moving = false
		_on_arrive()
		return
	var target := path[path_i]
	var to := target - position
	var step := _current_speed() * delta
	if to.length_squared() <= step * step:
		position = target
		path_i += 1
		if path_i >= path.size():
			moving = false
			animate_walk(false)
			_on_arrive()
			return
	else:
		var dir := to.normalized()
		position += dir * step
		face_dir(dir)
	var running := state in [S.PANIC, S.REPORT, S.FLEE, S.ENGAGE]
	animate_walk(true, 12.0 if running else 8.0)


func go_to(p: Vector2) -> bool:
	path = level.grid.find_path(position, p)
	path_i = 0
	# titik pertama = tile kita sendiri; lewati supaya tidak "mundur" dulu
	if path.size() > 1:
		path_i = 1
	moving = path.size() > 0
	return moving


func stop_moving() -> void:
	moving = false
	path.clear()
	path_i = 0


# =============================================================================
# THINK (persepsi + keputusan) ~10 Hz
# =============================================================================
func think(dt: float) -> void:
	if dead:
		return
	match kind:
		Kind.BOUNCER, Kind.POLICE:
			_think_guard(dt)
		_:
			_think_civilian(dt)


func alert_mult() -> float:
	return 1.0 + 0.15 * float(level.alert)


## Apakah titik p terlihat oleh NPC ini (cone + jarak + LOS grid).
func can_see(p: Vector2, sight_range := SIGHT_RANGE) -> bool:
	var d := p - position
	var dsq := d.length_squared()
	if dsq > sight_range * sight_range:
		return false
	if dsq > NEAR_SENSE * NEAR_SENSE:
		if facing.dot(d / sqrt(dsq)) < SIGHT_COS:
			return false
	return level.grid.has_los(position, p)


func can_see_player() -> bool:
	var pl: Node2D = level.player
	if pl == null or pl.caught:
		return false
	var r: float = SIGHT_RANGE * pl.sight_mult
	if not can_see(pl.position, r):
		return false
	return not level.npc_manager.crowd_blocks(position, pl.position, self)


# ---------------------------------------------------------------- tamu / staff
func _think_civilian(dt: float) -> void:
	var calm_state := state in [S.IDLE, S.SUSPICIOUS, S.INVESTIGATE]
	if calm_state:
		_perceive_civilian(dt)
	match state:
		S.IDLE:
			awareness = maxf(0.0, awareness - 10.0 * dt)
			if awareness >= TH_SUSPICIOUS:
				_enter(S.SUSPICIOUS)
			else:
				_idle_behavior(dt)
				_update_emote(dt)
		S.SUSPICIOUS:
			awareness = maxf(0.0, awareness - 6.0 * dt)
			face_dir(stimulus_pos - position)
			animate_walk(false)
			if awareness >= TH_INVESTIGATE and kind != Kind.PARTY_ANIMAL:
				_enter(S.INVESTIGATE)
			elif state_time > 2.5 and awareness < TH_SUSPICIOUS:
				_enter(S.IDLE)
		S.INVESTIGATE:
			if _phase == 0 and not moving:
				_phase = 1
				state_time = 0.0
			if _phase == 1:
				# lihat sekeliling
				_glance_t -= dt
				if _glance_t <= 0.0:
					_glance_t = 0.8
					face_dir(Vector2.from_angle(randf() * TAU))
					animate_walk(false)
				if state_time > 3.0:
					_give_up_investigation()
			elif state_time > MEMORY_TIME:
				_give_up_investigation()
		S.PANIC:
			if state_time > 0.7:
				if murder_evidence and kind != Kind.PARTY_ANIMAL:
					_enter(S.REPORT)
				else:
					_enter(S.FLEE)
		S.REPORT:
			_think_report(dt)
		S.FLEE:
			if not moving:
				if _phase == 0:
					_phase = 1
					state_time = 0.0
					play_anim("panic", 6.0)
				elif state_time > 5.0:
					murder_evidence = false
					saw_player = false
					awareness = 0.0
					_enter(S.IDLE)
		S.POISONED:
			poison_t -= dt
			if poison_t <= 0.0:
				die("poison")


func _update_emote(dt: float) -> void:
	if _emote_on > 0.0:
		_emote_on -= dt
		if _emote_on <= 0.0:
			show_icon("")
	_emote_t -= dt
	if _emote_t > 0.0 or moving:
		return
	_emote_t = randf_range(6.0, 16.0)
	var ic := ""
	match activity_kind:
		"dance":
			ic = "icon_note"
		"talk":
			ic = "icon_chat"
		"drink", "punch":
			ic = "icon_heart"
	if kind == Kind.STAFF and home_anim == "dance":
		ic = "icon_note"
	if ic != "":
		show_icon(ic)
		_emote_on = 1.4


func _perceive_civilian(dt: float) -> void:
	var drunk := kind == Kind.PARTY_ANIMAL
	var pl: Node2D = level.player
	# 1) pemain melakukan hal mencurigakan
	if pl and (pl.carrying != null or pl.working) and can_see_player():
		if pl.carrying != null:
			if not drunk:
				on_witness_murder(pl.position)
				return
		else:
			awareness += 140.0 * dt * alert_mult() * (0.4 if drunk else 1.0)
			stimulus_pos = pl.position
			saw_player = true
			if awareness >= 100.0:
				murder_evidence = true
				_enter(S.PANIC)
				return
	if drunk:
		return
	# 2) mayat
	for b in level.bodies:
		if b.is_hidden or b.carried or b.secured:
			continue
		if can_see(b.position, SIGHT_RANGE * 0.85):
			stimulus_pos = b.position
			awareness = 100.0
			if not b.discovered:
				b.discovered = true
				Events.body_discovered.emit(b, self)
			murder_evidence = b.murder and not level.police_present()
			_enter(S.PANIC)
			return
	# 3) api
	var fire_p: Vector2 = level.fire.visible_fire_near(position, 80.0)
	if fire_p.x < INF:
		stimulus_pos = fire_p
		murder_evidence = false
		_enter(S.PANIC)
		return
	# 4) darah di lantai -> curiga, investigasi
	if awareness < 75.0:
		for s in level.blood_spots:
			if can_see(s, 64.0):
				awareness = minf(75.0, awareness + 50.0 * dt * alert_mult())
				stimulus_pos = s
				break


func _give_up_investigation() -> void:
	awareness = 0.0
	level.raise_alert(1)
	_enter(S.IDLE)


func _think_report(dt: float) -> void:
	var phone: Node = level.phone
	var phone_ok: bool = phone != null and not phone.disabled
	if _phase == 0:
		# menuju telepon (atau pintu keluar jika telepon rusak)
		if not moving:
			if phone_ok and position.distance_to(phone.use_pos) < 12.0:
				_phase = 1
				state_time = 0.0
				face_dir(phone.position - position)
				animate_walk(false)
				Audio.play("phone", position, -4.0)
			elif not phone_ok and _near_exit():
				_phase = 1
				state_time = 0.0
			else:
				_repath_t -= dt
				if _repath_t <= 0.0:
					_repath_t = 1.0
					go_to(phone.use_pos if phone_ok else level.nearest_exit(position))
		elif not phone_ok and _target_is_phone:
			_target_is_phone = false
			go_to(level.nearest_exit(position))
	elif _phase == 1:
		if phone_ok or _near_exit():
			if state_time > 3.0:
				Events.report_filed.emit(stimulus_pos, saw_player)
				murder_evidence = false
				_enter(S.FLEE)
		else:
			_phase = 0


var _target_is_phone := false


func _near_exit() -> bool:
	return position.distance_to(level.nearest_exit(position)) < 14.0


# ---------------------------------------------------------------- bouncer / polisi
func _think_guard(dt: float) -> void:
	var pl: Node2D = level.player
	if state != S.ENGAGE and state != S.ARRIVING and pl and not pl.caught:
		if can_see_player():
			var hostile: bool = pl.carrying != null or pl.working or level.description >= 0.7
			if hostile:
				_start_chase()
				return
		# mayat
		if state != S.INVESTIGATE:
			for b in level.bodies:
				if b.is_hidden or b.carried or b.secured:
					continue
				if can_see(b.position, SIGHT_RANGE):
					if not b.discovered:
						b.discovered = true
						Events.body_discovered.emit(b, self)
					stimulus_pos = b.position
					_enter(S.INVESTIGATE)
					return
	match state:
		S.IDLE:
			_patrol_behavior(dt)
		S.ARRIVING:
			if not moving:
				_enter(S.SEARCH)
		S.SEARCH:
			if not moving:
				_idle_wait -= dt
				animate_walk(false)
				if _idle_wait <= 0.0:
					_idle_wait = randf_range(1.5, 3.5)
					var c := GridWorld.to_cell(stimulus_pos) + Vector2i(randi_range(-6, 6), randi_range(-5, 5))
					go_to(GridWorld.to_world(level.grid.nearest_free(c)))
			if state_time > 30.0:
				stimulus_pos = level.random_floor_pos()
				state_time = 0.0
		S.INVESTIGATE:
			if not moving and _phase == 0:
				_phase = 1
				state_time = 0.0
				animate_walk(false)
			if _phase == 1 and state_time > 1.5:
				# amankan mayat terdekat
				for b in level.bodies:
					if not b.secured and not b.is_hidden and not b.carried and b.position.distance_to(position) < 24.0:
						level.secure_body(b)
						if kind == Kind.BOUNCER and b.murder:
							Events.report_filed.emit(b.position, false)
				_enter(S.SEARCH if kind == Kind.POLICE else S.IDLE)
		S.ENGAGE:
			_chase(dt)


func _start_chase() -> void:
	last_seen = level.player.position
	lost_sight_t = 0.0
	Audio.play("alert", position)
	_enter(S.ENGAGE)


func _chase(dt: float) -> void:
	var pl: Node2D = level.player
	if pl == null or pl.caught:
		stop_moving()
		return
	if can_see_player():
		last_seen = pl.position
		lost_sight_t = 0.0
	else:
		lost_sight_t += dt
	var limit := 6.0 if kind == Kind.POLICE else 5.0
	if lost_sight_t > limit:
		stimulus_pos = last_seen
		_enter(S.SEARCH if kind == Kind.POLICE else S.INVESTIGATE)
		return
	if position.distance_to(pl.position) < CATCH_DIST * 2.5 and lost_sight_t == 0.0:
		# jarak dekat: kejar langsung (steering) supaya tidak tertinggal oleh path tile
		stop_moving()
		return
	_repath_t -= dt
	if _repath_t <= 0.0 or not moving:
		_repath_t = 0.4
		go_to(last_seen)


## Dipanggil tiap frame oleh manager untuk NPC yang sedang mengejar (gerak halus + tangkap).
func chase_step(delta: float) -> void:
	var pl: Node2D = level.player
	if pl == null or pl.caught or dead:
		return
	var to: Vector2 = pl.position - position
	var d := to.length()
	if d < CATCH_DIST:
		pl.get_caught("police" if kind == Kind.POLICE else "bouncer")
		return
	if not moving and d < CATCH_DIST * 3.0:
		var dir := to / maxf(d, 0.001)
		position = level.grid.move(position, dir * _current_speed() * delta)
		face_dir(dir)
		animate_walk(true, 12.0)


func _patrol_behavior(dt: float) -> void:
	if moving or patrol.is_empty():
		return
	_idle_wait -= dt
	if _idle_wait > 0.0:
		return
	_idle_wait = randf_range(0.5, 2.0)
	patrol_i = (patrol_i + 1) % patrol.size()
	go_to(patrol[patrol_i])


# =============================================================================
# AKTIVITAS PESTA (IDLE)
# =============================================================================
func _idle_behavior(dt: float) -> void:
	if kind == Kind.STAFF:
		if moving:
			return
		if position.distance_to(home_pos) > 4.0:
			go_to(home_pos)
			return
		if home_anim == "dance":
			face_dir(Vector2.DOWN)
			play_anim("dance", 6.0)
		else:
			_glance(dt, true)
		return
	if moving:
		return
	if activity_kind == "":
		_choose_activity()
		return
	activity_time -= dt
	if activity_kind in ["talk", "smoke", "drink", "punch"]:
		_glance(dt, activity_kind != "talk")
	if activity_time <= 0.0:
		_finish_activity()


func _glance(dt: float, random_dir: bool) -> void:
	_glance_t -= dt
	if _glance_t > 0.0:
		return
	_glance_t = randf_range(2.0, 5.0)
	if random_dir:
		var dirs := [Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT, Vector2.UP, Vector2.DOWN]
		face_dir(dirs[randi() % dirs.size()])
	else:
		face_dir(level.slot_center(slot) - position + Vector2(randf_range(-8, 8), randf_range(-8, 8)))
	if activity_kind != "drink" and activity_kind != "punch":
		animate_walk(false)


func _choose_activity() -> void:
	var weights: Dictionary = ACTIVITY_WEIGHTS.get(kind, ACTIVITY_WEIGHTS[Kind.GUEST])
	var pick: Dictionary = level.reserve_slot(self, weights)
	if pick.is_empty():
		_idle_wait = 1.0
		return
	slot = pick["slot"]
	slot_cell = pick["cell"]
	activity_kind = slot["kind"]
	var dur: Array = slot["dur"]
	activity_time = randf_range(dur[0], dur[1])
	var dest := GridWorld.to_world(slot_cell)
	if not go_to(dest):
		_release_slot()


func _on_arrive() -> void:
	match state:
		S.IDLE:
			if kind == Kind.STAFF or activity_kind == "":
				return
			_start_activity_pose()
		S.INVESTIGATE, S.SEARCH, S.ARRIVING:
			animate_walk(false)


func _start_activity_pose() -> void:
	match activity_kind:
		"dance":
			face_dir(Vector2.DOWN)
			play_anim("dance", randf_range(5.0, 7.0))
		"drink", "punch":
			face_dir(Vector2.UP)
			play_anim("drink", 1.5)
		"sit", "toilet":
			face_dir(Vector2.DOWN)
			position.y = GridWorld.to_world(slot_cell).y + 5.0
			stop_anim("sit")
		"talk":
			face_dir(level.slot_center(slot) - position)
			animate_walk(false)
		_:
			animate_walk(false)


func _finish_activity() -> void:
	if activity_kind == "punch":
		level.on_drink(self, slot_cell)
	_release_slot()


func _release_slot() -> void:
	if not slot.is_empty():
		level.release_slot(slot, slot_cell)
	slot = {}
	slot_cell = Vector2i(-1, -1)
	activity_kind = ""


# =============================================================================
# EVENT DARI LUAR
# =============================================================================
func _enter(s: int) -> void:
	if dead:
		return
	var prev := state
	state = s
	state_time = 0.0
	_phase = 0
	if prev == S.ENGAGE and s != S.ENGAGE:
		level.set_chasing(self, false)
	if s != S.IDLE and not slot.is_empty():
		_release_slot()
	match s:
		S.IDLE:
			show_icon("")
			stop_moving()
			animate_walk(false)
			if kind == Kind.BOUNCER:
				_idle_wait = 0.5
		S.SUSPICIOUS:
			show_icon("icon_q")
			stop_moving()
			if prev == S.IDLE:
				Audio.play("question", position, -8.0)
		S.INVESTIGATE:
			show_icon("icon_ex_y")
			go_to(stimulus_pos)
		S.PANIC:
			show_icon("icon_ex_r")
			stop_moving()
			play_anim("panic", 8.0)
			Audio.play_scream(position)
			Events.noise.emit(position, 90.0, 45.0, "scream")
		S.REPORT:
			show_icon("icon_ex_r")
			var phone: Node = level.phone
			_target_is_phone = phone != null and not phone.disabled
			go_to(phone.use_pos if _target_is_phone else level.nearest_exit(position))
		S.FLEE:
			show_icon("icon_ex_r")
			go_to(level.flee_point_from(stimulus_pos))
		S.ENGAGE:
			show_icon("icon_ex_r")
			level.set_chasing(self, true)
			_repath_t = 0.0
		S.SEARCH:
			show_icon("icon_q" if kind == Kind.POLICE else "")
			_idle_wait = 0.0
		S.ARRIVING:
			show_icon("")
		S.POISONED:
			show_icon("icon_poison")
			stop_moving()
			play_anim("panic", 10.0)


func on_witness_murder(pos: Vector2) -> void:
	if dead:
		return
	stimulus_pos = pos
	awareness = 100.0
	saw_player = true
	if kind == Kind.BOUNCER or kind == Kind.POLICE:
		_start_chase()
		return
	if kind == Kind.PARTY_ANIMAL:
		murder_evidence = false
		if state not in [S.PANIC, S.FLEE]:
			_enter(S.PANIC)
		return
	murder_evidence = true
	if state not in [S.PANIC, S.REPORT]:
		_enter(S.PANIC)


func on_noise(pos: Vector2, radius: float, amount: float, kind_name: String) -> void:
	if dead or kind == Kind.PARTY_ANIMAL and kind_name != "explosion":
		return
	var d := position.distance_to(pos)
	if d > radius:
		return
	if kind == Kind.BOUNCER or kind == Kind.POLICE:
		if state == S.IDLE or state == S.SEARCH:
			stimulus_pos = pos
			_enter(S.INVESTIGATE)
		return
	if state not in [S.IDLE, S.SUSPICIOUS, S.INVESTIGATE]:
		return
	if kind_name == "explosion" and d < radius * 0.5:
		stimulus_pos = pos
		murder_evidence = false
		_enter(S.PANIC)
		return
	awareness += amount * (1.0 - d / radius) * alert_mult()
	if kind != Kind.STAFF or awareness >= TH_INVESTIGATE:
		stimulus_pos = pos


func poison(delay: float) -> void:
	if dead:
		return
	poison_t = delay
	_enter(S.POISONED)


## Bunuh NPC. cause: melee | explosion | fire | poison
func die(cause: String) -> void:
	if dead:
		return
	if state == S.ENGAGE:
		level.set_chasing(self, false)
	_release_slot()
	dead = true
	state = S.DEAD
	death_cause = cause
	murder = cause == "melee"
	stop_moving()
	show_icon("")
	anim = "dead"
	stop_anim()
	shadow.visible = false
	if cause == "fire" or cause == "explosion":
		body.modulate = Color(0.45, 0.4, 0.4)
	elif cause == "poison":
		body.modulate = Color(0.75, 1.0, 0.7)
	level.on_npc_died(self, cause)
