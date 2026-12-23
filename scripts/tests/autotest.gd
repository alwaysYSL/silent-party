extends Node
## Bot uji otomatis (headless). Dijalankan dengan:
##   godot --headless --fixed-fps 60 -- --autotest            (skenario utama + victory)
##   godot --headless --fixed-fps 60 -- --autotest --chase    (skenario dikejar polisi)
## Menulis hasil ke stdout dan keluar dengan kode 0 (lulus) / 1 (gagal).

var level: Node
var _fails := 0
var _events := {"report": 0, "police": 0, "multikill": 0, "caught": "", "completed": 0, "discovered": 0}


func _ready() -> void:
	Events.report_filed.connect(func(_p, _s): _events["report"] += 1)
	Events.police_arrived.connect(func(): _events["police"] += 1)
	Events.multikill.connect(func(_n, _p): _events["multikill"] += 1)
	Events.player_caught.connect(func(r):
		_events["caught"] = r
		print("  (pemain tertangkap: %s)" % r))
	Events.level_completed.connect(func(): _events["completed"] += 1)
	Events.body_discovered.connect(func(_b, _by): _events["discovered"] += 1)
	if "--chase" in OS.get_cmdline_user_args():
		_run_chase.call_deferred()
	else:
		_run_main.call_deferred()


func check(cond: bool, msg: String) -> void:
	print(("  [OK]   " if cond else "  [FAIL] ") + msg)
	if not cond:
		_fails += 1


func wait(t: float) -> void:
	await get_tree().create_timer(t, false).timeout


func wait_until(cond: Callable, timeout: float) -> bool:
	var t := 0.0
	while t < timeout:
		if cond.call():
			return true
		await get_tree().process_frame
		t += get_process_delta_time()
	return cond.call()


func guests() -> Array:
	var out := []
	for n in level.npc_manager.npcs:
		if not n.dead and n.kind == NPC.Kind.GUEST:
			out.append(n)
	return out


func put(actor: Node2D, tx: float, ty: float) -> void:
	actor.position = GridWorld.tile_pos(tx, ty)
	if actor is NPC:
		actor.stop_moving()


## Pindahkan NPC lain yang dekat a ke lantai dansa supaya tidak jadi saksi tak terduga.
func _clear_area(a: NPC, radius: float) -> void:
	for n in level.npc_manager.npcs:
		if n != a and not n.dead and n.position.distance_to(a.position) < radius:
			put(n, 16, 7)


## Konten UI muat di viewport.
func fits(c: Control) -> bool:
	var need := c.get_combined_minimum_size()
	var vs := Vector2(Game.MIN_VIEW_H * 16.0 / 9.0, Game.MIN_VIEW_H)
	if need.x > vs.x or need.y > vs.y:
		print("    butuh %s > layar %s" % [str(need), str(vs)])
		return false
	return true


func _finish() -> void:
	print("AUTOTEST %s (%d gagal)" % ["PASS" if _fails == 0 else "FAIL", _fails])
	get_tree().quit(0 if _fails == 0 else 1)


func _run_main() -> void:
	print("== AUTOTEST: skenario utama ==")
	var pl: Player = level.player
	await wait(2.0)
	check(level.npc_manager.npcs.size() == 21, "21 NPC di-spawn (20 target + bouncer): %d" % level.npc_manager.npcs.size())
	check(level.total_targets == 20, "target kill = 20: %d" % level.total_targets)
	var moving := 0
	for n in level.npc_manager.npcs:
		if n.moving or n.activity_kind != "":
			moving += 1
	check(moving >= 14, "NPC menjalankan aktivitas pesta: %d" % moving)

	# --- 0) pengaturan: zoom, kecerahan, panel di menu Pause ---
	Game.set_setting("zoom", 6.0)
	check(absf(level.camera.zoom.x - 6.0 / Game.ui_scale) < 0.01, "zoom 6x diterapkan ke kamera: %.2f" % level.camera.zoom.x)
	Game.set_setting("zoom", 0.0)
	var vs: Vector2 = Game.view_size()
	var min_z := maxf(1.0, maxf(vs.x / (level.grid.w * 16.0), vs.y / (level.grid.h * 16.0)))
	check(absf(level.camera.zoom.x - min_z) < 0.01, "zoom AUTO kembali (%.2f, batas peta %.2f)" % [level.camera.zoom.x, min_z])
	Game.set_setting("brightness", 1.4)
	check(level._bright.visible, "filter kecerahan aktif saat 140%")
	Game.set_setting("brightness", 1.0)
	Game.set_setting("vignette", 0.5)
	check(absf(level._vignette.modulate.a - 0.5) < 0.01, "bayangan tepi 50%")
	Game.set_setting("vignette", 1.0)
	level.hud.set_paused(true)
	level.hud.show_settings()
	await get_tree().process_frame
	await get_tree().process_frame
	check(fits(level.hud._overlay.get_child(1).get_child(0)), "panel pengaturan (Pause) muat di layar")
	level.hud.set_paused(false)
	Game.reset_settings()

	# --- 1) kill bersih tanpa saksi (taman kosong) ---
	var bouncer: NPC = null
	for n in level.npc_manager.npcs:
		if n.kind == NPC.Kind.BOUNCER:
			bouncer = n
	put(bouncer, 3, 12)          # pindahkan bouncer ke dapur supaya tidak mengganggu
	bouncer.patrol = [GridWorld.tile_pos(3, 12)]
	var g: Array = guests()
	var victim: NPC = g[0]
	put(victim, 44, 4)
	victim.face_dir(Vector2.UP)
	victim.activity_kind = "smoke"
	victim.activity_time = 99
	_clear_area(victim, 150.0)
	put(pl, 44, 5)
	pl.face_dir(Vector2.UP)
	await wait(0.1)
	var before_pts: int = level.points
	pl.try_attack()
	await wait(0.2)
	check(victim.dead, "tamu terbunuh oleh serangan melee")
	check(level.kills == 1, "KILLS = 1: %d" % level.kills)
	check(level.points - before_pts == 100, "kill bersih = +100 poin: %d" % (level.points - before_pts))

	# --- 2) drag & sembunyikan mayat ke tong sampah ---
	pl.try_interact()
	check(pl.carrying == victim, "mayat terangkat (DRAG BODY)")
	put(pl, 42.5, 21)
	await wait(0.15)
	var ctx: Dictionary = level.find_context(pl)
	check(ctx.get("label", "") == "CTX_HIDE", "konteks dekat tong sampah = HIDE BODY: %s" % ctx.get("label", ""))
	pl.try_interact()
	await wait(0.8)
	check(victim.is_hidden, "mayat tersembunyi di tong sampah")

	# --- 3) kill disaksikan -> panik -> lapor telepon -> polisi datang ---
	g = guests()
	var v2: NPC = g[0]
	var witness: NPC = g[1]
	put(v2, 30, 18)
	put(witness, 30, 15)
	witness.face_dir(Vector2.DOWN)
	witness.activity_kind = "talk"
	witness.activity_time = 99
	put(pl, 30, 19)
	pl.face_dir(Vector2.UP)
	await wait(0.05)
	before_pts = level.points
	pl.try_attack()
	await wait(0.1)
	check(v2.dead, "korban kedua terbunuh")
	check(level.points - before_pts == 25, "kill terlihat = +25 poin: %d" % (level.points - before_pts))
	check(witness.state == NPC.S.PANIC, "saksi PANIC: state=%d" % witness.state)
	put(pl, 43, 22)   # pemain menjauh
	var reported := await wait_until(func(): return _events["report"] > 0, 20.0)
	check(reported, "saksi menelepon polisi (report_filed)")
	check(level.police.eta >= 0.0 or level.police.present, "polisi dalam perjalanan (ETA %.1f)" % level.police.eta)
	# di rumah yang padat, NPC lain bisa menemukan mayat & melapor duluan (tanpa melihat pemain);
	# laporan saksi mata yang menaikkan deskripsi bisa datang beberapa detik kemudian
	await wait_until(func(): return level.description > 0.3, 15.0)
	check(level.description > 0.3, "deskripsi pemain naik: %.2f" % level.description)
	var arrived := await wait_until(func(): return level.police.present and level.police.cops.size() == 2, 40.0)
	check(arrived, "mobil polisi tiba & 2 polisi turun")

	# --- 4) ganti baju -> deskripsi reset ---
	put(pl, 26.5, 4)
	await wait(0.15)
	pl.try_interact()
	await wait(2.2)
	check(level.description == 0.0, "ganti baju di lemari mereset deskripsi")
	check(pl.variant_id.begins_with("player_disguise"), "sprite pemain berganti: %s" % pl.variant_id)

	# --- 5) trap speaker + multi-kill ---
	var speaker: Interactable = null
	var stove: Interactable = null
	var bowl: Interactable = null
	for it in level.interactables:
		if it is SpeakerTrap:
			speaker = it
		elif it is StoveTrap:
			stove = it
		elif it is PoisonTrap:
			bowl = it
	# singkirkan polisi supaya tidak mengganggu pengujian trap
	for c in level.police.cops:
		put(c, 44, 5)
		c.stimulus_pos = GridWorld.tile_pos(44, 5)
	pl.position = speaker.use_pos
	await wait(0.15)
	pl.try_interact()
	check(pl.working, "mulai sabotase speaker")
	await wait(2.2)
	check(speaker.trap_state == Interactable.TrapState.ARMED, "speaker ter-arm")
	put(pl, 12, 12)
	g = guests()
	for i in 2:
		put(g[i], 13 + 2 * i, 6)
		g[i].activity_kind = "dance"
		g[i].activity_time = 99
	var k_before: int = level.kills
	await wait(3.3)
	check(level.kills >= k_before + 2, "ledakan membunuh >= 2 tamu: %d" % (level.kills - k_before))
	await wait(1.8)
	check(_events["multikill"] >= 1, "bonus MULTI-KILL diberikan")

	# --- 6) trap kompor: api menyebar di dapur ---
	put(bouncer, 30, 17)
	bouncer.patrol = [GridWorld.tile_pos(30, 17)]
	pl.position = stove.use_pos
	await wait(0.15)
	pl.try_interact()
	await wait(1.7)
	check(stove.trap_state == Interactable.TrapState.ARMED, "gas kompor terbuka")
	put(pl, 20, 12)
	g = guests()
	var cook: NPC = g[0] if g.size() > 0 else null
	if cook:
		put(cook, 6, 12)
		cook.face_dir(Vector2.DOWN)
	await wait(3.2)
	check(level.fire.is_active(), "api menyala")
	await wait(6.0)
	var kitchen_cells := 0
	for c in level.fire._burned:
		if level.grid.room_of(c) == level.grid.room_of(Vector2i(5, 12)):
			kitchen_cells += 1
	check(kitchen_cells >= 20, "api menyebar di ruangan dapur: %d tile" % kitchen_cells)
	var leaked := false
	for c in level.fire._burned:
		if level.grid.room_of(c) != level.grid.room_of(Vector2i(5, 12)):
			leaked = true
	check(not leaked, "api tidak keluar dari ruangan dapur")
	if cook:
		check(cook.dead or cook.state == NPC.S.FLEE or cook.state == NPC.S.PANIC, "NPC di dapur terbakar/kabur")

	# --- 7) racun punch ---
	pl.position = bowl.use_pos
	await wait(0.15)
	pl.try_interact()
	await wait(1.2)
	check(bowl.trap_state == Interactable.TrapState.ARMED, "punch diracun")
	put(pl, 17, 18)
	g = guests()
	if g.size() > 0:
		var drinker: NPC = g[0]
		put(drinker, 24, 8)
		level.on_drink(drinker, Vector2i(24, 8))
		check(drinker.state == NPC.S.POISONED, "peminum keracunan")
		await wait(4.5)
		check(drinker.dead, "peminum mati karena racun")

	# --- 8) habisi semua target -> victory ---
	for n in level.npc_manager.npcs.duplicate():
		if not n.dead and n.counts_as_target:
			level.trap_kill(n, "explosion", self)
	var done := await wait_until(func(): return _events["completed"] > 0, 3.0)
	check(done, "level selesai saat semua target mati")
	await wait(2.5)
	check(Game.last_result.has("stars"), "hasil victory tersimpan: %s" % str(Game.last_result.get("total", -1)))
	check(Game.level_record("house")["stars"] >= 1, "progress tersimpan ke save.json")
	print("  skor akhir: ", Game.last_result)
	check(fits(level.hud._overlay.get_child(1).get_child(0)), "layar victory muat di area terkecil")
	_finish()


func _run_chase() -> void:
	print("== AUTOTEST: dikejar & ditangkap ==")
	var pl: Player = level.player
	await wait(1.0)
	var bouncer: NPC = null
	for n in level.npc_manager.npcs:
		if n.kind == NPC.Kind.BOUNCER:
			bouncer = n
	put(bouncer, 39, 10)
	bouncer.patrol = [GridWorld.tile_pos(39, 10)]
	bouncer.face_dir(Vector2.DOWN)
	# pemain membawa mayat di depan bouncer -> bouncer mengejar
	var g: Array = guests()
	var victim: NPC = g[0]
	put(victim, 39, 15)
	victim.die("melee")
	put(pl, 39, 14)
	pl.try_interact()
	check(pl.carrying == victim, "pemain membawa mayat")
	var chased := await wait_until(func(): return bouncer.state == NPC.S.ENGAGE, 2.0)
	check(chased, "bouncer melihat & mengejar (ENGAGE)")
	var caught := await wait_until(func(): return _events["caught"] != "", 5.0)
	check(caught, "pemain tertangkap: %s" % _events["caught"])
	await wait(2.0)
	_finish()
