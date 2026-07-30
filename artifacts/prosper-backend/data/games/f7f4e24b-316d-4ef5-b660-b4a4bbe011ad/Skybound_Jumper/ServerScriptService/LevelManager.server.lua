--[=[
	@class LevelManager
	Manages game state, checkpoints, and collectibles.
]=]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local PlatformerEvents = require(ReplicatedStorage.Remotes.PlatformerEvents)
local Config = require(ReplicatedStorage.Modules.Config)

local GameState = {
	IsRunning = false,
	StartTime = 0,
	CurrentCheckpoint = "Start",
}

local ActivePlayers = {} -- Map UserId -> PlayerData

local function InitializePlayer(player: Player)
	ActivePlayers[player.UserId] = {
		Lives = 3,
		Collectibles = 0,
		IsDead = false,
		HasDoubleJumped = false,
		LastDash = 0,
	}
	
	-- Sync loaded data
	local loadedData = player:GetAttribute("CollectedItems")
	if loadedData then
		ActivePlayers[player.UserId].Collectibles = loadedData
	end
end

local function OnPlayerJoined(player: Player)
	InitializePlayer(player)
	GameState.IsRunning = true
	if GameState.StartTime == 0 then
		GameState.StartTime = tick()
	end
end

local function OnPlayerLeft(player: Player)
	ActivePlayers[player.UserId] = nil
end

Players.PlayerAdded:Connect(OnPlayerJoined)
Players.PlayerRemoving:Connect(OnPlayerLeft)

-- Remote Event Handlers
local function HandleRequestDash(player: Player, targetPos: Vector3?)
	local data = ActivePlayers[player.UserId]
	if not data or data.IsDead then return end

	local now = tick()
	if now - data.LastDash >= Config.DashCooldown then
		data.LastDash = now
		-- Trigger visual effect or movement logic via another system
		-- For now, just log success
		print(string.format("%s Dashed!", player.Name))
	end
end

local function HandleRequestDoubleJump(player: Player)
	local data = ActivePlayers[player.UserId]
	if not data or data.IsDead then return end
	
	-- Logic handled locally mostly, but server confirms state
	if data.HasDoubleJumped then
		data.HasDoubleJumped = false
	end
end

local function HandleCollideCollectible(player: Player, itemId: string)
	local data = ActivePlayers[player.UserId]
	if not data or data.IsDead then return end
	
	-- Prevent duplicate collection
	if data.CollectibleIds and data.CollectibleIds[itemId] then return end
	
	if not data.CollectibleIds then
		data.CollectibleIds = {}
	end
	
	data.CollectibleIds[itemId] = true
	data.Collectibles += 1
	player:SetAttribute("CollectedItems", data.Collectibles)
	
	-- Notify client
	local event = PlatformerEvents.Get("UpdateGameState")
	if event then
		event:FireClient(player, {
			Type = "Collectible",
			Value = data.Collectibles
		})
	end
end

local function HandleTriggerCheckpoint(player: Player, checkpointName: string)
	local data = ActivePlayers[player.UserId]
	if not data or data.IsDead then return end
	
	GameState.CurrentCheckpoint = checkpointName
	data.LastCheckpoint = checkpointName
	
	local event = PlatformerEvents.Get("UpdateGameState")
	if event then
		event:FireClient(player, {
			Type = "Checkpoint",
			Name = checkpointName
		})
	end
end

local function HandlePlayerDied(player: Player)
	local data = ActivePlayers[player.UserId]
	if not data then return end
	
	data.Lives -= 1
	data.Deaths += 1
	data.IsDead = true
	player:SetAttribute("Deaths", data.Deaths)
	
	if data.Lives <= 0 then
		-- Respawn at last checkpoint
		ResetPlayer(player)
	end
end

local function ResetPlayer(player: Player)
	local data = ActivePlayers[player.UserId]
	if data then
		data.IsDead = false
		data.HasDoubleJumped = false
		-- Teleport logic would go here
	end
end

-- Wire up Remote Events
for eventName, _ in pairs({
	RequestDash = true,
	RequestDoubleJump = true,
	CollideCollectible = true,
	TriggerCheckpoint = true,
	PlayerDied = true,
}) do
	local event = PlatformerEvents.Get(eventName)
	if event then
		event.OnServerEvent:Connect(function(player, ...)
			local args = {...}
			
			if eventName == "RequestDash" then
				HandleRequestDash(player, args[1])
			elseif eventName == "RequestDoubleJump" then
				HandleRequestDoubleJump(player)
			elseif eventName == "CollideCollectible" then
				HandleCollideCollectible(player, args[1])
			elseif eventName == "TriggerCheckpoint" then
				HandleTriggerCheckpoint(player, args[1])
			elseif eventName == "PlayerDied" then
				HandlePlayerDied(player)
			end
		end)
	end
end

return {
	GetState = function() return GameState end,
	GetPlayerState = function(id) return ActivePlayers[id] end,
}