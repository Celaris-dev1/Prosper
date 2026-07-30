--!strict
--[[
	Neon Leap Adventure - Level Manager
	Handles game loop, checkpoints, collectibles, and timer.
]]

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Remotes = require(game.ReplicatedStorage.Remotes.PlatformerEvents)
local Config = require(game.ReplicatedStorage.Modules.Config)

local ActivePlayers: { Player } = {}
local Timers: { number } = {}
local Checkpoints: { Vector3 } = {}

local function InitializeLevel()
	-- Define checkpoint locations (Example)
	Checkpoints = {
		Vector3.new(0, 10, 0),
		Vector3.new(50, 20, 0),
		Vector3.new(100, 30, 0),
	}
	print("Level Initialized with " .. #Checkpoints .. " checkpoints.")
end

local function StartTimer(player: Player)
	Timers[player] = Config.TimeLimit
	RunService.Heartbeat:Connect(function(delta)
		if Timers[player] then
			Timers[player] -= delta
			if Timers[player] <= 0 then
				Timers[player] = nil
				HandleDeath(player)
			else
				Remotes.UpdateTimer:FireClient(player, Timers[player])
			end
		end
	end)
end

local function HandleDeath(player: Player)
	local lives = player:GetAttribute("Lives") or 3
	lives -= 1
	player:SetAttribute("Lives", lives)
	
	if lives <= 0 then
		-- Reset level logic
		player:SetAttribute("Collectibles", 0)
		player:SetAttribute("Lives", 3)
		Timers[player] = Config.TimeLimit
		-- Respawn at first checkpoint
		local char = player.Character
		if char then
			char.PrimaryPart.CFrame = CFrame.new(Checkpoints[1])
		end
	else
		-- Respawn at last known checkpoint
		local char = player.Character
		if char then
			char.PrimaryPart.CFrame = CFrame.new(Checkpoints[#Checkpoints])
		end
	end
	
	Remotes.PlayerDied:FireClient(player, lives)
end

local function ValidateCollectible(player: Player, item: Model)
	if not item:IsDescendantOf(workspace) then return false end
	if not item:GetAttribute("IsCollectible") then return false end
	
	item:Destroy()
	
	local current = player:GetAttribute("Collectibles") or 0
	player:SetAttribute("Collectibles", current + Config.CollectibleValue)
	Remotes.UpdateTimer:FireClient(player, Timers[player]) -- Refresh UI
	return true
end

-- Remote Event Handlers
Remotes.CollectItem.OnServerEvent:Connect(function(player, itemId)
	if not table.find(ActivePlayers, player) then return end
	local item = workspace:FindFirstChild(itemId)
	if item then
		ValidateCollectible(player, item)
	end
end)

Remotes.RequestCheckpoint.OnServerEvent:Connect(function(player)
	if not table.find(ActivePlayers, player) then return end
	-- Server validates checkpoint proximity here in full implementation
	-- For scaffolding, we trust the client trigger but enforce respawn logic
	local char = player.Character
	if char then
		char.PrimaryPart.CFrame = CFrame.new(Checkpoints[#Checkpoints])
	end
end)

Remotes.GameComplete.OnServerEvent:Connect(function(player)
	if not table.find(ActivePlayers, player) then return end
	Remotes.GameComplete:FireClient(player)
end)

-- Player Lifecycle
Players.PlayerAdded:Connect(function(player)
	table.insert(ActivePlayers, player)
	StartTimer(player)
	Remotes.UpdateTimer:FireClient(player, Config.TimeLimit)
end)

Players.PlayerRemoving:Connect(function(player)
	ActivePlayers = table.filter(ActivePlayers, function(p) return p ~= player end)
	Timers[player] = nil
end)

InitializeLevel()
print("LevelManager initialized.")