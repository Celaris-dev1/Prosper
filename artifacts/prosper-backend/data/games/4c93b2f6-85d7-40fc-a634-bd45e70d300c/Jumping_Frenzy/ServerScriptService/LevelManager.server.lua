--[[
	LevelManager.server.lua
	Manages level state, checkpoints, and respawn logic.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Events = require(ReplicatedStorage:FindFirstChild("Remotes"):FindFirstChild("PlatformerEvents"))
local DataManager = require(script.Parent:FindFirstChild("DataManager"))

local LEVEL_CONFIG = {
	CurrentLevel = 1,
	Checkpoints = {},
	Obstacles = {}
}

local function RespawnPlayer(player)
	local character = player.Character
	if not character then return end
	
	local humanoidRootPart = character:FindFirstChild("HumanoidRootPart")
	if not humanoidRootPart then return end
	
	-- Reset position to spawn point (Assuming SpawnLocation exists in Workspace)
	local spawnLocation = workspace:FindFirstChild("SpawnLocation")
	if spawnLocation then
		humanoidRootPart.CFrame = spawnLocation.CFrame
	else
		-- Fallback to origin
		humanoidRootPart.CFrame = CFrame.new(0, 10, 0)
	end
	
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.Health = 100
	end
	
	Events.Respawn:FireClient(player)
end

local function HandleDeath(player)
	local data = DataManager.GetCache()[player.UserId]
	if data then
		data.Deaths = (data.Deaths or 0) + 1
		DataManager.Save(player)
	end
	
	RespawnPlayer(player)
end

local function HandleCollect(player, itemValue)
	local data = DataManager.GetCache()[player.UserId]
	if data then
		data.Coins = (data.Coins or 0) + itemValue
		DataManager.Save(player)
	end
end

local function HandleLevelComplete(player)
	local data = DataManager.GetCache()[player.UserId]
	if data then
		data.Level = (data.Level or 1) + 1
		DataManager.Save(player)
	end
	-- Notify client visually or proceed to next level logic
	Events.LevelComplete:FireClient(player)
end

-- Event Connections
Events.PlayerDie.OnServerEvent:Connect(HandleDeath)
Events.CollectItem.OnServerEvent:Connect(HandleCollect)
Events.LevelComplete.OnServerEvent:Connect(HandleLevelComplete)

-- Initial Setup
for _, player in ipairs(Players:GetPlayers()) do
	RespawnPlayer(player)
end

return LEVEL_CONFIG