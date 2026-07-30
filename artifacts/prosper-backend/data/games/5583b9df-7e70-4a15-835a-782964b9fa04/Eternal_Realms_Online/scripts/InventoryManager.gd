extends Node

class_name InventoryManager

signal on_pickup_item(player: Player, item_id: String)
signal on_drop_item(player: Player, item_id: String)
signal on_equip_item(player: Player, item_id: String)

func initialize():
	print("InventoryManager initialized")

func update(delta):
	pass

func handle_pickup_item(player: Player, item_id: String):
	if player == null or item_id.is_empty():
		return
	
	var player_data = DataManager.get_player_data(player.get_instance_id())
	if player_data:
		player_data.Inventory[item_id] = true
		DataManager.set_player_data(player.get_instance_id(), player_data)
	
	on_pickup_item.emit(player, item_id)

func handle_drop_item(player: Player, item_id: String):
	if player == null or item_id.is_empty():
		return
	
	var player_data = DataManager.get_player_data(player.get_instance_id())
	if player_data:
		player_data.Inventory.erase(item_id)
		DataManager.set_player_data(player.get_instance_id(), player_data)
	
	on_drop_item.emit(player, item_id)

func handle_equip_item(player: Player, item_id: String):
	if player == null or item_id.is_empty():
		return
	
	var player_data = DataManager.get_player_data(player.get_instance_id())
	if player_data:
		player_data.Equipment[item_id] = true
		DataManager.set_player_data(player.get_instance_id(), player_data)
	
	on_equip_item.emit(player, item_id)