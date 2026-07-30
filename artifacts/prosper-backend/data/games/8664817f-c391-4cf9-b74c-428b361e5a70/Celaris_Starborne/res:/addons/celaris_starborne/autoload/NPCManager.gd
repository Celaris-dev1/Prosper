extends Node

signal dialogue_started(player: Player, dialogue: Array[String])

type NPCData = {
	name: String,
	dialogue: Array[String],
	location: Vector3
}

var npcs: Dictionary = {
	"StationMaster": {
		name = "Station Master",
		dialogue = ["Welcome to Celaris.", "The trade routes are open."],
		location = Vector3(0, 10, 0)
	}
}

func trigger_dialogue(player: Player, npc_name: String):
	var npc = npcs.get(npc_name)
	if npc != null:
		dialogue_started.emit(player, npc.dialogue)

func find_path(start: Vector3, goal: Vector3) -> bool:
	# Pathfinding logic would go here
	return true