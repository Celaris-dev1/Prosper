extends Node

signal item_added(player: Player, item_id: String, quantity: int)
signal item_removed(player: Player, item_id: String, quantity: int)
signal module_equipped(player: Player, slot: int, item_id: String)
signal error_message(player: Player, message: String)

const MAX_INVENTORY_SIZE = 20

var item_catalog: Dictionary = {}

func initialize_item_catalog(catalog: Dictionary):
	item_catalog = catalog

func add_item(player: Player, item_id: String, quantity: int) -> bool:
	var inventory = player.get_attribute("Inventory") as Dictionary or {}
	
	if inventory.size() + quantity > MAX_INVENTORY_SIZE:
		error_message.emit(player, "Inventory Full")
		return false
	
	inventory[item_id] = inventory.get(item_id, 0) + quantity
	player.set_attribute("Inventory", inventory)
	
	item_added.emit(player, item_id, quantity)
	return true

func remove_item(player: Player, item_id: String, quantity: int) -> bool:
	var inventory = player.get_attribute("Inventory") as Dictionary or {}
	
	if not inventory.has(item_id) or inventory[item_id] < quantity:
		error_message.emit(player, "Insufficient Items")
		return false
	
	inventory[item_id] -= quantity
	if inventory[item_id] <= 0:
		inventory.erase(item_id)
	player.set_attribute("Inventory", inventory)
	
	item_removed.emit(player, item_id, quantity)
	return true

func equip_module(player: Player, slot: int, item_id: String):
	var item_def = item_catalog.get(item_id)
	if item_def == null or item_def.type != "Module": return
	
	module_equipped.emit(player, slot, item_id)