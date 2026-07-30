--!strict
local ItemCatalog = {
	Items = {
		["Plasma_Cannon"] = {
			Id = "Plasma_Cannon",
			Name = "Plasma Cannon",
			Type = "Weapon",
			Damage = 50,
			Cost = 1000
		},
		["Shield_Protocol"] = {
			Id = "Shield_Protocol",
			Name = "Shield Protocol",
			Type = "Module",
			Effect = "ShieldBoost",
			Value = 20,
			Cost = 500
		},
		["Medkit"] = {
			Id = "Medkit",
			Name = "Emergency Medkit",
			Type = "Consumable",
			Effect = "Heal",
			Value = 50,
			Cost = 100
		}
	}
}

return ItemCatalog