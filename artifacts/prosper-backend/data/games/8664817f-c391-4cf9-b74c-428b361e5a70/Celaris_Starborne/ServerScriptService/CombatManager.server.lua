--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local CombatEvents = Remotes:WaitForChild("RPGEvents"):WaitForChild("Combat")
local Config = require(ReplicatedStorage:WaitForChild("Modules"):WaitForChild("Config"))

type DamageType = string
type ShipEntity = Model

local DamageTriad = {
	["Kinetic"] = { Weak = "Energy", Strong = "Armor" },
	["Energy"] = { Weak = "Armor", Strong = "Kinetic" },
	["Armor"] = { Weak = "Kinetic", Strong = "Energy" }
}

local function getDamageMultiplier(attackerType: DamageType, defenderType: DamageType): number
	local relation = DamageTriad[attackerType]
	if relation == nil then return 1.0 end
	
	if relation.Strong == defenderType then return 1.5 end
	if relation.Weak == defenderType then return 0.5 end
	return 1.0
end

local function calculateDamage(source: Player, target: Player, damage: number, type: DamageType): number
	local multiplier = getDamageMultiplier(type, target.Character:GetAttribute("ShipType")::string or "Kinetic")
	return damage * multiplier
end

local function handleHit(event: any, player: Player)
	local targetId = event.TargetId
	local damage = event.Damage
	local type = event.Type
	
	local target = Players:GetPlayerByUserId(targetId)
	if not target or not target.Character then return end
	
	local health = target.Character:FindFirstChild("Humanoid")
	if not health then return end
	
	local finalDamage = calculateDamage(player, target, damage, type)
	
	health:TakeDamage(finalDamage)
	
	CombatEvents.Hit:FireClient(target, finalDamage, type)
	
	if health.Health <= 0 then
		handleDeath(player, target)
	end
end

local function handleDeath(killer: Player?, victim: Player)
	victim.Character:Destroy()
	
	if killer then
		-- Reward XP/Kill logic could go here
	end
	
	-- Respawn logic
	task.spawn(function()
		task.wait(5)
		if Players:GetPlayerByUserId(victim.UserId) then
			Players:SetPlayerSpawned(victim)
		end
	end)
end

CombatEvents.OnServerEvent:Connect(handleHit)

print("CombatManager initialized.")