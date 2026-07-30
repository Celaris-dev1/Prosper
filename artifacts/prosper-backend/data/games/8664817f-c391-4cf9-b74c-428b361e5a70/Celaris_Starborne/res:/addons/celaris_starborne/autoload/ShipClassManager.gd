extends Node

type ShipClass = {
	name: String,
	type: String,
	base_stats: Dictionary,
	unlock_condition: String
}

var ship_classes: Dictionary = {
	"Scout": {
		name = "Scout",
		type = "Kinetic",
		base_stats = {"Speed": 100, "Shield": 50, "Armor": 20},
		unlock_condition = "Level 1"
	},
	"Frigate": {
		name = "Frigate",
		type = "Energy",
		base_stats = {"Speed": 80, "Shield": 100, "Armor": 50},
		unlock_condition = "Level 5"
	},
	"Cruiser": {
		name = "Cruiser",
		type = "Armor",
		base_stats = {"Speed": 60, "Shield": 200, "Armor": 150},
		unlock_condition = "Level 10"
	}
}

func get_ship_stats(class_id: String) -> Dictionary:
	var ship = ship_classes.get(class_id)
	if ship == null: return {}
	return ship.base_stats

func unlock_ship(player: Player, class_id: String):
	var ship = ship_classes.get(class_id)
	if ship == null: return
	print("%s unlocked %s" % [player.name, ship.name])