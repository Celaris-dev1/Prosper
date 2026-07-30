extends Node

class_name CombatManager

signal on_hit(attacker: Player, defender: Player, damage: float)
signal on_death(player: Player)

func initialize():
	print("CombatManager initialized")

func update(delta):
	pass

func handle_hit(attacker: Player, defender: Player, damage: float):
	if attacker == null or defender == null:
		return
	
	var defender_data = DataManager.get_player_data(defender.get_instance_id())
	if defender_data:
		defender_data.XP += damage
		DataManager.set_player_data(defender.get_instance_id(), defender_data)
	
	on_hit.emit(attacker, defender, damage)

func handle_death(player: Player):
	if player == null:
		return
	
	var player_data = DataManager.get_player_data(player.get_instance_id())
	if player_data:
		player_data.Level += 1
		DataManager.set_player_data(player.get_instance_id(), player_data)
	
	on_death.emit(player)