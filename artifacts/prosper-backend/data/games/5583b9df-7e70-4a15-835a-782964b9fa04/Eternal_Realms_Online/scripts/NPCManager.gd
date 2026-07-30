extends Node

class_name NPCManager

signal on_dialogue(player: Player, npc_id: String)

func initialize():
	print("NPCManager initialized")

func update(delta):
	pass

func spawn_npc(npc_id: String, position: Vector3):
	var npc = Node3D.new()
	npc.name = npc_id
	npc.position = position
	get_tree().current_scene.add_child(npc)
	return npc

func handle_dialogue(player: Player, npc_id: String):
	if player == null or npc_id.is_empty():
		return
	
	var npc = get_node_or_null("/root/" + npc_id)
	if npc == null:
		npc = get_tree().current_scene.find_child(npc_id, false, false)
	
	if npc != null:
		var dialogue_text = npc.get_meta("dialogue_text", "Hello!")
		player.chat(dialogue_text)
	
	on_dialogue.emit(player, npc_id)