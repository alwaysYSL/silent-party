class_name BodyContainer
extends Interactable
## Lemari / tong sampah untuk menyembunyikan mayat. Kapasitas terbatas.

var capacity := 3
var stored := 0
var _closed_prop := ""


func setup(p_level: Node, p_prop: String, cell: Vector2i) -> void:
	super.setup(p_level, p_prop, cell)
	_closed_prop = p_prop


func context_for(player: Node) -> Dictionary:
	if player.carrying == null:
		return {}
	if stored >= capacity:
		return {"action": "full", "label": "CTX_FULL", "duration": 0.0, "blocked": true}
	return {"action": "hide", "label": "CTX_HIDE", "duration": 0.6}


func complete_action(player: Node) -> void:
	var b: Node = player.carrying
	if b == null:
		return
	player.carrying = null
	b.carried = false
	b.is_hidden = true
	b.visible = false
	stored += 1
	Events.body_hidden.emit(b)
	Audio.play("door", center())
	var open_name := _closed_prop + "_open"
	if Game.props_meta.has(open_name):
		set_prop(open_name)
		get_tree().create_timer(0.6).timeout.connect(set_prop.bind(_closed_prop))
