class_name Wardrobe
extends Interactable
## Lemari baju: ganti penyamaran -> deskripsi saksi di tangan polisi direset ke 0.


func context_for(player: Node) -> Dictionary:
	if player.carrying != null or player.disguises_left <= 0:
		return {}
	return {"action": "disguise", "label": "CTX_DISGUISE", "duration": 2.0}


func complete_action(player: Node) -> void:
	player.change_outfit()
	level.set_description(0.0)
	Audio.play("door", center())
	Events.popup.emit(tr("POP_DISGUISED"), player.position, Color(0.6, 1, 0.9))
