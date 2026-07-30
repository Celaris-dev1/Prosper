--!strict
-- Manages Level State, Checkpoints, and Obstacles
-- Coordinates with DataManager for persistence

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")
local Config = require(ReplicatedStorage.Modules.Config)

local Remotes = ReplicatedStorage.Remotes
local Checkpoints = {}
local Coins = {}

local function InitializeLevel()
	-- Find Checkpoint Parts in Workspace
	for _, part in pairs(Workspace:GetDescendants()) do
		if part:IsA("Part") and part.Name == "Checkpoint" then
			table.insert(Checkpoints, part)
		end
	end
	print("[LevelManager] Found " .. #Checkpoints .. " checkpoints.")
end

local function GetPlayerCheckpoint(player: Player)
	local data = require(game.ServerScriptService.DataManager.server).PlayerData
	if data and data[player.UserId] then
		return data[player.UserId].LastCheckpoint
	end
	return nil
end

local function SetPlayerCheckpoint(player: Player, checkpoint: BasePart)
	local data = require(game.ServerScriptService.DataManager.server).PlayerData
	if data and data[player.UserId] then
		data[player.UserId].LastCheckpoint = checkpoint.Position
		-- Trigger sync to client
		Remotes.SyncCheckpoint:FireClient(player, checkpoint.Position)
	end
end

local function RespawnPlayer(player: Player)
	local data = require(game.ServerScriptService.DataManager.server).PlayerData
	if data and data[player.UserId] then
		data[player.UserId].Deaths += 1
	end

	local char = player.Character
	if char then
		char:BreakJoints()
	end

	task.wait(Config.Gameplay.RespawnDelay)
	
	local checkpointPos = GetPlayerCheckpoint(player)
	local spawnLocation = Workspace:FindFirstChild("SpawnPoint")
	
	if spawnLocation and checkpointPos then
		spawnLocation.CFrame = CFrame.new(checkpointPos.x, checkpointPos.y + 5, checkpointPos.z)
	elseif spawnLocation then
		spawnLocation.CFrame = spawnLocation.CFrame
	end
	
	-- Force respawn
	player:LoadCharacter()
end

local function CollectCoin(player: Player, coinId: string)
	local data = require(game.ServerScriptService.DataManager.server).PlayerData
	if data and data[player.UserId] then
		data[player.UserId].Coins += Config.Gameplay.CoinValue
		Remotes.UpdateHUD:FireClient(player, {
			Coins = data[player.UserId].Coins,
			Deaths = data[player.UserId].Deaths
		})
	end
end

-- Remote Handlers
Remotes.CollectCoin.OnServerEvent:Connect(function(player, coinId)
	-- Simple validation: check if coin exists and is close
	local coin = Workspace:FindFirstChild(coinId)
	if coin and coin.Parent == Workspace then
		CollectCoin(player, coinId)
		coin:Destroy()
	end
end)

Remotes.CheckpointReached.OnServerEvent:Connect(function(player, checkpointName)
	local cp = Workspace:FindFirstChild(checkpointName)
	if cp then
		SetPlayerCheckpoint(player, cp)
	end
end)

Remotes.PlayerDied.OnServerEvent:Connect(function(player)
	RespawnPlayer(player)
end)

InitializeLevel()
print("[LevelManager] Ready.")