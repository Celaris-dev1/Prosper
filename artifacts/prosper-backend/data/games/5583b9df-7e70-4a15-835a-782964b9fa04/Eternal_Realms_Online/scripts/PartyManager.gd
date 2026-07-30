extends Node

class_name PartyManager

signal on_create_party(player: Player)
signal on_join_party(player: Player, party_id: String)
signal on_leave_party(player: Player, party_id: String)

func initialize():
	print("PartyManager initialized")

func update(delta):
	pass

func handle_create_party(player: Player):
	if player == null:
		return
	
	var party_id = str(player.get_instance_id())
	var party_data = {
		"Players": {player.get_instance_id(): true},
		"XP": 0,
		"Quests": {}
	}
	DataManager.set_party_data(party_id, party_data)
	
	on_create_party.emit(player)

func handle_join_party(player: Player, party_id: String):
	if player == null or party_id.is_empty():
		return
	
	var party_data = DataManager.get_party_data(party_id)
	if party_data:
		party_data.Players[player.get_instance_id()] = true
		DataManager.set_party_data(party_id, party_data)
	
	on_join_party.emit(player, party_id)

func handle_leave_party(player: Player, party_id: String):
	if player == null or party_id.is_empty():
		return
	
	var party_data = DataManager.get_party_data(party_id)
	if party_data:
		party_data.Players.erase(player.get_instance_id())
		DataManager.set_party_data(party_id, party_data)
	
	on_leave_party.emit(player, party_id)