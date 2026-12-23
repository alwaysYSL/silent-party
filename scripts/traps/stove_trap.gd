class_name StoveTrap
extends Interactable
## Kompor: buka gas -> 3 detik bocor (asap) -> api menyala dan menyebar di ruangan.

const LEAK := 3.0

var _leak := 0.0
var _smoke_t := 0.0


func context_for(player: Node) -> Dictionary:
	if trap_state != TrapState.READY or player.carrying != null:
		return {}
	return {"action": "gas", "label": "CTX_GAS", "duration": 1.5}


func complete_action(_player: Node) -> void:
	trap_state = TrapState.ARMED
	_leak = LEAK
	set_prop("stove_on")


func _process(delta: float) -> void:
	if trap_state != TrapState.ARMED:
		return
	_leak -= delta
	_smoke_t -= delta
	if _smoke_t <= 0.0:
		_smoke_t = 0.4
		level.fx.smoke(center() + Vector2(randf_range(-4, 4), -10))
	if _leak <= 0.0:
		trap_state = TrapState.USED
		Audio.play("explosion", center(), -8.0)
		Events.trap_triggered.emit(self, center())
		Events.noise.emit(center(), 120.0, 30.0, "explosion")
		level.fx.spark_burst(center(), 16, Color(1, 0.5, 0.1))
		level.fire.ignite(GridWorld.to_cell(use_pos))
		level.fire_source = self
