extends Node
## Autoload "Audio": SFX dengan pool player (tanpa alokasi saat main), musik dua layer
## (party / tense) yang di-crossfade, dan loop ambient (crowd, sirene, api).

const SFX_NAMES := [
	"stab", "splat", "scream_1", "scream_2", "scream_3", "explosion", "alert", "question",
	"ui_click", "ui_back", "tick", "sabotage", "gulp", "thud", "zap", "phone", "caught",
	"victory", "gameover", "multikill", "door",
]
const LOOP_NAMES := ["fire_loop", "siren_loop", "crowd_loop"]
const POOL_SIZE := 14
const HEAR_RADIUS := 420.0   # px, di luar ini SFX posisional tidak terdengar

var _streams: Dictionary = {}
var _pool: Array[AudioStreamPlayer] = []
var _pool_next := 0
var _music_a: AudioStreamPlayer   # layer party
var _music_b: AudioStreamPlayer   # layer tense
var _loops: Dictionary = {}
var _tense := false
var _music_tween: Tween
var listener_pos := Vector2.ZERO  # diset kamera tiap frame


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_setup_buses()
	for n in SFX_NAMES:
		_streams[n] = load("res://assets/audio/%s.wav" % n)
	for i in POOL_SIZE:
		var p := AudioStreamPlayer.new()
		p.bus = "SFX"
		add_child(p)
		_pool.append(p)
	_music_a = _make_player("Music")
	_music_b = _make_player("Music")
	for n in LOOP_NAMES:
		var p := _make_player("SFX")
		p.stream = load("res://assets/audio/%s.wav" % n)
		p.volume_db = -80
		_loops[n] = p
	apply_volumes()


func _make_player(bus: String) -> AudioStreamPlayer:
	var p := AudioStreamPlayer.new()
	p.bus = bus
	add_child(p)
	return p


func _setup_buses() -> void:
	for bus_name in ["Music", "SFX"]:
		if AudioServer.get_bus_index(bus_name) == -1:
			AudioServer.add_bus()
			var idx := AudioServer.bus_count - 1
			AudioServer.set_bus_name(idx, bus_name)
			AudioServer.set_bus_send(idx, "Master")


func apply_volumes() -> void:
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index("Music"), linear_to_db(maxf(0.001, Game.get_setting("music", 0.8))))
	AudioServer.set_bus_volume_db(AudioServer.get_bus_index("SFX"), linear_to_db(maxf(0.001, Game.get_setting("sfx", 1.0))))


## Mainkan SFX. Jika pos diberikan, volume diredam sesuai jarak ke kamera.
func play(sfx: String, pos: Variant = null, volume_db := 0.0, pitch_var := 0.06) -> void:
	var stream: AudioStream = _streams.get(sfx)
	if stream == null:
		return
	var vol := volume_db
	if pos is Vector2:
		var d := (pos as Vector2).distance_to(listener_pos)
		if d > HEAR_RADIUS:
			return
		vol += linear_to_db(clampf(1.0 - d / HEAR_RADIUS, 0.05, 1.0))
	var p := _pool[_pool_next]
	_pool_next = (_pool_next + 1) % POOL_SIZE
	p.stream = stream
	p.volume_db = vol
	p.pitch_scale = 1.0 + randf_range(-pitch_var, pitch_var)
	p.play()


func play_scream(pos: Vector2) -> void:
	play("scream_%d" % randi_range(1, 3), pos, -3.0, 0.12)


# ---------------------------------------------------------------- musik
func start_music(track := "music_party") -> void:
	_music_a.stream = load("res://assets/audio/%s.wav" % track)
	_music_b.stream = load("res://assets/audio/music_tense.wav")
	_music_a.volume_db = 0
	_music_b.volume_db = -80
	_music_a.play()
	_music_b.play()   # mulai bersamaan supaya ketukan sinkron
	_tense = false
	set_loop("crowd_loop", true, -10.0)


func stop_music() -> void:
	_music_a.stop()
	_music_b.stop()
	for n in _loops:
		_loops[n].stop()


func set_tension(tense: bool) -> void:
	if tense == _tense:
		return
	_tense = tense
	if _music_tween:
		_music_tween.kill()
	_music_tween = create_tween().set_parallel(true)
	_music_tween.tween_property(_music_a, "volume_db", -80.0 if tense else 0.0, 1.2)
	_music_tween.tween_property(_music_b, "volume_db", 0.0 if tense else -80.0, 1.2)


func set_loop(loop_name: String, on: bool, volume_db := -6.0) -> void:
	var p: AudioStreamPlayer = _loops.get(loop_name)
	if p == null:
		return
	if on:
		p.volume_db = volume_db
		if not p.playing:
			p.play()
	elif p.playing:
		p.stop()
