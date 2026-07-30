extends Node

signal quest_complete(player: Player, quest_id: String)
signal quest_update(player: Player, quest_id: String, progress: int)
signal quest_accepted(player: Player, quest_id: String)

var active_quests: Dictionary = {}

type QuestState = {
	id: String,
	status: String,
	progress: int,
	objectives: Dictionary
}

func validate_objective(completed_count: int, required_count: int) -> bool:
	return completed_count >= required_count

func update_quest_progress(player: Player, quest_id: String, objective_key: String, amount: int):
	var state = active_quests.get(player.user_id)
	if state == null or state.id != quest_id: return
	
	state.progress += amount
	if state.progress >= 100:
		state.status = "completed"
		quest_complete.emit(player, quest_id)
	else:
		quest_update.emit(player, quest_id, state.progress)

func accept_quest(player: Player, quest_id: String):
	active_quests[player.user_id] = {
		id = quest_id,
		status = "active",
		progress = 0,
		objectives = {}
	}
	quest_accepted.emit(player, quest_id)

func claim_reward(player: Player, quest_id: String):
	var state = active_quests.get(player.user_id)
	if state == null or state.status != "completed": return
	
	print("%s claimed reward for %s" % [player.name, quest_id])
	active_quests.erase(player.user_id)