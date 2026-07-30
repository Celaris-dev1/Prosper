--!strict
local Config = {
	DamageTriad = {
		Kinetic = { Weak = "Energy", Strong = "Armor" },
		Energy = { Weak = "Armor", Strong = "Kinetic" },
		Armor = { Weak = "Kinetic", Strong = "Energy" }
	},
	XPTable = {
		{ Level = 1, XP = 0 },
		{ Level = 2, XP = 100 },
		{ Level = 3, XP = 250 },
		{ Level = 4, XP = 500 },
		{ Level = 5, XP = 1000 }
	},
	Palette = {
		Primary = Color3.fromHex("#3498db"),
		Secondary = Color3.fromHex("#2ecc71"),
		Background = Color3.fromHex("#1a1d23"),
		Surface = Color3.fromHex("#2c3e50"),
		Text = Color3.fromHex("#ecf0f1"),
		TextMuted = Color3.fromHex("#95a5a6"),
		Danger = Color3.fromHex("#e74c3c"),
		Success = Color3.fromHex("#2ecc71"),
		HUD_BG = Color3.fromHex("#1a1d2399"),
		HUD_Text = Color3.fromHex("#ecf0f1")
	}
}

return Config