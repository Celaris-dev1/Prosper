extends Node

class_name QuestManager

signal on_quest_complete(player: Player, quest_id: String)
signal on_quest_start(player: Player, quest_id: String)

func initialize():
	print("QuestManager initialized")

func update(delta):
	pass

func handle_quest_complete(player: Player, quest_id: String):
	if player == null or quest_id.is_empty():
		return
	
	var player_data = DataManager.get_player_data(player.get_instance_id())
	if player_data:
		player_data.XP += 100
		player_data.Quests[quest_id] = true
		DataManager.set_player_data(player.get_instance_id(), player_data)
	
	on_quest_complete.emit(player, quest_id)

func handle_quest_start(player: Player, quest_id: String):
	if player == null or quest_id.is_empty():
		return
	
	var player_data = DataManager.get_player_data(player.get_instance_id())
	if player_data:
		player_data.Quests[quest_id] = true
		DataManager.set_player_data(player.get_instance_id(), player_data)
	
	on_quest_start.emit(player, quest_id)