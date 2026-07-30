class_name ItemCatalogResource extends Resource

@export var items: Dictionary = {
	"Plasma_Cannon": {
		id = "Plasma_Cannon",
		name = "Plasma Cannon",
		type = "Weapon",
		damage = 50,
		cost = 1000
	},
	"Shield_Protocol": {
		id = "Shield_Protocol",
		name = "Shield Protocol",
		type = "Module",
		effect = "ShieldBoost",
		value = 20,
		cost = 500
	},
	"Medkit": {
		id = "Medkit",
		name = "Emergency Medkit",
		type = "Consumable",
		effect = "Heal",
		value = 50,
		cost = 100
	}
}