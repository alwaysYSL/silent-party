class_name Player
extends Actor
## Pemain: gerak 8 arah (analog), sprint dengan stamina, kill melee dengan aim-assist,
## seret mayat, aksi kontekstual (sabotase / sembunyikan mayat / ganti baju).

const SPRINT_SPEED := 104.0
const ATTACK_RANGE := 20.0          # 1.25 tile
const ATTACK_COS := 0.5             # +-60 derajat dari arah hadap
const INTERACT_RANGE := 20.0
const DRAG_TRAIL_STEP := 10.0

var input_move := Vector2.ZERO      # diisi TouchControls / keyboard
var want_sprint := false

var stats: Dictionary = {}
var stamina := 3.0
var stamina_max := 3.0
var attack_cd := 0.0
var attack_cooldown := 1.2
var drag_mult := 0.7
var work_mult := 1.0
var sight_mult := 1.0               # dikali jarak pandang NPC terhadap pemain
var disguises_left := 2

var carrying: NPC = null
var working := false                # sedang sabotase / aksi mencurigakan
var caught := false
var _work_t := 0.0
var _work_dur := 0.0
var _work_target: Node = null
var _work_action := ""
var _stab_t := 0.0
var _drag_dist := 0.0
var _context: Dictionary = {}       # {"target", "action", "label"}
var _ctx_t := 0.0
var _witness_buf: Array = []


func apply_character(def: Dictionary) -> void:
	stats = def.get("stats", {})
	stamina_max = float(stats.get("stamina", 3.0))
	stamina = stamina_max
	attack_cooldown = float(stats.get("attack_cooldown", 1.2))
	drag_mult = float(stats.get("drag_mult", 0.7))
	work_mult = float(stats.get("work_mult", 1.0))
	sight_mult = float(stats.get("sight_mult", 1.0))
	disguises_left = int(stats.get("disguises", 2))
	variant_id = def.get("variant", "player")


func _physics_process(delta: float) -> void:
	if caught:
		return
	attack_cd = maxf(0.0, attack_cd - delta)
	if _stab_t > 0.0:
		_stab_t -= delta
		if _stab_t <= 0.0:
			animate_walk(false)
	if working:
		_update_work(delta)
	else:
		_update_move(delta)
	_ctx_t -= delta
	if _ctx_t <= 0.0:
		_ctx_t = 0.1
		_refresh_context()
	tick_anim(delta)


func _update_move(delta: float) -> void:
	var dir := input_move
	if dir.length() > 1.0:
		dir = dir.normalized()
	var moving := dir.length_squared() > 0.01
	var sprinting := want_sprint and moving and stamina > 0.05 and carrying == null
	var spd := WALK_SPEED
	if sprinting:
		spd = SPRINT_SPEED
		stamina = maxf(0.0, stamina - delta)
	else:
		# regen penuh dalam ~2 detik (tidak regen saat tombol sprint ditahan tanpa stamina)
		if not (want_sprint and moving):
			stamina = minf(stamina_max, stamina + delta * stamina_max * 0.5)
	if carrying != null:
		spd *= drag_mult
	if moving:
		var before := position
		position = level.grid.move(position, dir * spd * delta)
		face_dir(dir)
		if _stab_t <= 0.0:
			animate_walk(true, 12.0 if sprinting else 8.0)
		if carrying != null:
			_drag_body(position.distance_to(before))
	elif _stab_t <= 0.0:
		animate_walk(false)
	Events.stamina_changed.emit(stamina / stamina_max)


func _drag_body(moved: float) -> void:
	# mayat mengikuti di belakang pemain
	carrying.position = position - facing * 10.0 + Vector2(0, 2)
	if stats.get("no_drag_blood", false):
		return
	_drag_dist += moved
	if _drag_dist >= DRAG_TRAIL_STEP and carrying.murder:
		_drag_dist = 0.0
		level.fx.add_decal("drip_%d" % (randi() % 2), carrying.position)


# ---------------------------------------------------------------- attack
func try_attack() -> void:
	if caught or working or attack_cd > 0.0 or carrying != null:
		return
	attack_cd = attack_cooldown
	var target := _find_attack_target()
	_play_stab()
	if target == null:
		Audio.play("stab", position, -6.0)
		return
	if target.kind == NPC.Kind.POLICE:
		# polisi tidak bisa ditusuk: langsung dikejar
		target.on_witness_murder(position)
		return
	if target.kind == NPC.Kind.BOUNCER and not stats.get("kill_bouncer", false):
		var to_player := (position - target.position).normalized()
		if target.facing.dot(to_player) > 0.2 or target.state == NPC.S.ENGAGE:
			# bouncer melihat serangan: tangkis dan kejar
			target.on_witness_murder(position)
			return
	_kill(target)


func _find_attack_target() -> NPC:
	var best: NPC = null
	var best_d := INF
	for n in level.npc_manager.npcs:
		if n.dead:
			continue
		var d: Vector2 = n.position - position
		var dist := d.length()
		if dist > ATTACK_RANGE:
			continue
		var in_cone := dist < 10.0 or facing.dot(d / dist) >= ATTACK_COS
		if not in_cone:
			continue
		if dist < best_d:
			best_d = dist
			best = n
	return best


func _kill(target: NPC) -> void:
	face_dir(target.position - position)
	var pos := target.position
	level.npc_manager.witnesses(pos, target, _witness_buf)
	var witnessed := not _witness_buf.is_empty()
	target.die("melee")
	for w in _witness_buf:
		w.on_witness_murder(pos)
	Events.kill_committed.emit(target, "melee", pos, witnessed)
	Audio.play("stab", pos)
	Audio.play("splat", pos, -4.0)
	level.fx.blood_burst(pos + Vector2(0, -6), facing)
	level.fx.add_decal("blood_%d" % (randi() % 4), pos)
	level.blood_spots.append(pos)
	Events.noise.emit(pos, 40.0 * float(stats.get("noise_mult", 1.0)), 25.0, "kill")
	Game.vibrate(20)
	Game.hitstop(0.05)


func _play_stab() -> void:
	# 3 frame: ancang-ancang -> tusuk -> tarik (sprite 3/4, di-flip saat menghadap kiri)
	_stab_t = 0.26
	if absf(facing.x) > 0.3:
		body.flip_h = facing.x < 0
	anim = ""
	play_anim("stab", 12.0, false)


# ---------------------------------------------------------------- konteks
func _refresh_context() -> void:
	_context = level.find_context(self)
	if working:
		Events.context_changed.emit(_work_action, true, _work_t / maxf(_work_dur, 0.01))
	else:
		Events.context_changed.emit(_context.get("label", ""), not _context.is_empty(), -1.0)


func try_interact() -> void:
	if caught:
		return
	if working:
		cancel_work()
		return
	_refresh_context()
	if _context.is_empty() or _context.get("blocked", false):
		return
	var action: String = _context["action"]
	var target: Node = _context.get("target")
	match action:
		"drag":
			pick_up(target)
		"drop":
			drop_body()
		_:
			# aksi dengan durasi (sabotase, sembunyikan, ganti baju)
			start_work(target, action, float(_context.get("duration", 1.0)))


func pick_up(b: NPC) -> void:
	carrying = b
	b.carried = true
	Audio.play("thud", position, -8.0)


func drop_body() -> void:
	if carrying == null:
		return
	carrying.carried = false
	carrying.position = level.grid.move(position, -facing * 8.0)
	carrying = null
	Audio.play("thud", position, -6.0)


func start_work(target: Node, action: String, duration: float) -> void:
	working = true
	_work_target = target
	_work_action = _context.get("label", action)
	_work_dur = duration * work_mult
	_work_t = 0.0
	animate_walk(false)
	Audio.play("sabotage", position, -6.0)


func cancel_work() -> void:
	working = false
	_work_target = null
	_refresh_context()


func _update_work(delta: float) -> void:
	# bergerak membatalkan aksi
	if input_move.length_squared() > 0.25 or _work_target == null:
		cancel_work()
		return
	_work_t += delta
	if fmod(_work_t, 0.5) < delta:
		Audio.play("tick", position, -10.0)
	if _work_t >= _work_dur:
		working = false
		var t := _work_target
		_work_target = null
		t.complete_action(self)
		_refresh_context()


# ---------------------------------------------------------------- tertangkap
func get_caught(reason: String) -> void:
	if caught:
		return
	caught = true
	working = false
	if carrying != null:
		drop_body()
	play_anim("panic", 8.0)
	Game.vibrate(200)
	Events.player_caught.emit(reason)


func change_outfit() -> void:
	disguises_left -= 1
	var options := ["player_disguise_1", "player_disguise_2", "player_disguise_3"]
	var idx := (2 - disguises_left) % options.size()
	set_variant(options[maxi(idx, 0)])
