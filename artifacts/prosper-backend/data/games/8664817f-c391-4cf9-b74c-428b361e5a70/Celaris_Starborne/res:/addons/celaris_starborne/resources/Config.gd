class_name ConfigResource extends Resource

@export var damage_triad: Dictionary = {
	"Kinetic": { Weak = "Energy", Strong = "Armor" },
	"Energy": { Weak = "Armor", Strong = "Kinetic" },
	"Armor": { Weak = "Kinetic", Strong = "Energy" }
}

@export var xp_table: Array[Dictionary] = [
	{ level = 1, xp = 0 },
	{ level = 2, xp = 100 },
	{ level = 3, xp = 250 },
	{ level = 4, xp = 500 },
	{ level = 5, xp = 1000 }
]

@export var palette: Dictionary = {
	Primary = Color("#3498db"),
	Secondary = Color("#2ecc71"),
	Background = Color("#1a1d23"),
	Surface = Color("#2c3e50"),
	Text = Color("#ecf0f1"),
	TextMuted = Color("#95a5a6"),
	Danger = Color("#e74c3c"),
	Success = Color("#2ecc71"),
	HUD_BG = Color("#1a1d2399"),
	HUD_Text = Color("#ecf0f1")
}