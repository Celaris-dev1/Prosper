--!strict
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage:WaitForChild("Modules"):WaitForChild("Config"))

type ShipClass = {
	Name: string,
	Type: string,
	BaseStats: {[string]: number},
	UnlockCondition: string
}

local ShipClasses: {[string]: ShipClass} = {
	["Scout"] = {
		Name = "Scout",
		Type = "Kinetic",
		BaseStats = {Speed = 100, Shield = 50, Armor = 20},
		UnlockCondition = "Level 1"
	},
	["Frigate"] = {
		Name = "Frigate",
		Type = "Energy",
		BaseStats = {Speed = 80, Shield = 100, Armor = 50},
		UnlockCondition = "Level 5"
	},
	["Cruiser"] = {
		Name = "Cruiser",
		Type = "Armor",
		BaseStats = {Speed = 60, Shield = 200, Armor = 150},
		UnlockCondition = "Level 10"
	}
	-- Add remaining 3 classes per summary
}

local function getShipStats(classId: string): {[string]: number}
	local ship = ShipClasses[classId]
	if not ship then return {} end
	return ship.BaseStats
end

local function unlockShip(player: Player, classId: string)
	-- Check level requirement
	-- Update player attributes
	print(player.Name .. " unlocked " .. ShipClasses[classId].Name)
end

return {
	ShipClasses = ShipClasses,
	GetStats = getShipStats,
	Unlock = unlockShip
}