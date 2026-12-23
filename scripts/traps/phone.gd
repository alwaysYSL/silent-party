class_name PhoneInteractable
extends Interactable
## Telepon rumah: tujuan NPC yang ingin melapor. Pemain bisa memutus kabelnya;
## setelah itu pelapor harus lari keluar rumah (lebih lama -> peluang dihentikan).


func context_for(player: Node) -> Dictionary:
	if disabled or player.carrying != null:
		return {}
	return {"action": "cut", "label": "CTX_CUT_PHONE", "duration": 1.5}


func complete_action(player: Node) -> void:
	disabled = true
	sprite.modulate = Color(0.45, 0.45, 0.5)
	Audio.play("zap", center(), -6.0)
	Events.popup.emit(tr("POP_PHONE_CUT"), player.position, Color(1, 0.8, 0.3))
