class_name SpeakerTrap
extends Interactable
## Speaker disabotase -> korsleting 3 detik (percikan) -> meledak radius 2.5 tile.

const FUSE := 3.0
const RADIUS := 40.0

var _fuse := 0.0
var _spark_t := 0.0


func context_for(player: Node) -> Dictionary:
	if trap_state != TrapState.READY or player.carrying != null:
		return {}
	return {"action": "sabotage", "label": "CTX_SABOTAGE", "duration": 2.0}


func complete_action(_player: Node) -> void:
	trap_state = TrapState.ARMED
	_fuse = FUSE
	set_prop("speaker_broken")
	Audio.play("zap", center())


func _process(delta: float) -> void:
	if trap_state != TrapState.ARMED:
		return
	_fuse -= delta
	_spark_t -= delta
	if _spark_t <= 0.0:
		_spark_t = 0.25
		level.fx.spark_burst(center() + Vector2(randf_range(-5, 5), -8), 5)
		Audio.play("tick", center(), -4.0)
	if _fuse <= 0.0:
		trap_state = TrapState.USED
		level.explode(center() + Vector2(0, 8), RADIUS, self)
