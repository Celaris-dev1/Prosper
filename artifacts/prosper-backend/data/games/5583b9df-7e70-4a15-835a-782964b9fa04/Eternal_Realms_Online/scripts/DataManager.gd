extends Node

class_name DataManager

var data_store: Dictionary = {}

func initialize():
	data_store.clear()
	print("DataManager initialized")

func get_player_data(player_id: int) -> Dictionary:
	if not data_store.has(player_id):
		data_store[player_id] = {
			"Level": 1,
			"XP": 0,
			"Inventory": {},
			"Quests": {},
			"Equipment": {}
		}
	return data_store[player_id]

func set_player_data(player_id: int, data: Dictionary):
	data_store[player_id] = data

func get_party_data(party_id: String) -> Dictionary:
	if not data_store.has(party_id):
		data_store[party_id] = {
			"Players": {},
			"XP": 0,
			"Quests": {}
		}
	return data_store[party_id]

func set_party_data(party_id: String, data: Dictionary):
	data_store[party_id] = data

func get_trade_data(trade_id: String) -> Dictionary:
	if not data_store.has(trade_id):
		data_store[trade_id] = {
			"Player1": 0,
			"Player2": 0,
			"Items": {}
		}
	return data_store[trade_id]

func set_trade_data(trade_id: String, data: Dictionary):
	if data == null:
		data_store.erase(trade_id)
	else:
		data_store[trade_id] = data