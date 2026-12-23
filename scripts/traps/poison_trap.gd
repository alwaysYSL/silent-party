class_name PoisonTrap
extends Interactable
## Mangkuk punch diracun: 2 tamu berikutnya yang minum di slot "punch" mati beberapa
## detik kemudian (dianggap kecelakaan, bukan pembunuhan).

var doses := 0


func context_for(player: Node) -> Dictionary:
	if trap_state != TrapState.READY or player.carrying != null:
		return {}
	return {"action": "poison", "label": "CTX_POISON", "duration": 1.0}


func complete_action(_player: Node) -> void:
	trap_state = TrapState.ARMED
	doses = 2
	set_prop("punch_bowl_poison")


## Dipanggil level saat NPC selesai minum di dekat mangkuk ini.
func on_drink(npc: Node, delay: float) -> void:
	if trap_state != TrapState.ARMED or doses <= 0:
		return
	doses -= 1
	Audio.play("gulp", npc.position)
	npc.poison(delay)
	npc.set_meta("trap_source", self)
	if doses == 0:
		trap_state = TrapState.USED
		set_prop("punch_bowl")
