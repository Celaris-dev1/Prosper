extends Node

class_name SaveManager

var player_data_cache: Dictionary = {}

func initialize():
	player_data_cache.clear()
	print("SaveManager initialized")

func save_player_data(player: Player):
	if player == null:
		return
	
	var player_id = player.get_instance_id()
	var data = get_player_data(player_id)
	
	if data != null:
		player_data_cache[player_id] = data
		print("Player data saved for ID: ", player_id)

func get_player_data(player_id: int) -> Dictionary:
	if player_data_cache.has(player_id):
		return player_data_cache[player_id]
	
	return {
		"Level": 1,
		"XP": 0,
		"Inventory": {},
		"Quests": {},
		"Equipment": {}
	}

func set_player_data(player_id: int, data: Dictionary):
	player_data_cache[player_id] = data