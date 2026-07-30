extends Node

class_name Config

static var stats_formulas: Dictionary = {
	"Strength": 1.2,
	"Agility": 1.5,
	"Intelligence": 1.8
}

static var xp_table: Dictionary = {
	1: 100,
	2: 200,
	3: 300,
	4: 400,
	5: 500
}

static var item_definitions: Dictionary = {
	"Sword": {
		"Damage": 10,
		"Rarity": "Common"
	},
	"Shield": {
		"Defense": 5,
		"Rarity": "Uncommon"
	},
	"HealthPotion": {
		"Healing": 20,
		"Rarity": "Rare"
	},
	"ManaPotion": {
		"ManaRestoration": 10,
		"Rarity": "Uncommon"
	}
}

static func get_stats_formulas() -> Dictionary:
	return stats_formulas

static func get_xp_table() -> Dictionary:
	return xp_table

static func get_item_definitions() -> Dictionary:
	return item_definitions