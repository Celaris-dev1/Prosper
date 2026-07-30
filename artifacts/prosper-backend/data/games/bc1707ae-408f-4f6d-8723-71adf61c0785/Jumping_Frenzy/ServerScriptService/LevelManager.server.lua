--!strict
--[[
	Level Management and Checkpoint Logic
	Server-side authority for player state
]]

local Players = game:GetService("Players")
local Remotes = require(game.ReplicatedStorage.Remotes.PlatformerEvents)
local Config = require(game.ReplicatedStorage.Modules.Config)

local LevelManager = {}
LevelManager.CurrentLevel = "Level_1"
LevelManager.Checkpoints = {}

function LevelManager:InitializeCheckpoints()
	-- Define checkpoint locations (Position)
	self.Checkpoints = {
		{ Position = Vector3.new(0, 10, 0), Active = false },
		{ Position = Vector3.new(50, 20, 0), Active = false },
		{ Position = Vector3.new(100, 30, 0), Active = false },
	}
end

function LevelManager:OnPlayerSpawn(player: Player)
	-- Reset player stats on spawn
	local dataMgr = player:GetAttribute("DataManager")
	if dataMgr then
		dataMgr:ResetLives()
	end
	
	-- Teleport to start position
	local startPos = workspace.SpawnPoint
	if startPos then
		player.Character:SetPrimaryPartCFrame(startPos.CFrame)
	end
end

function LevelManager:HandleDeath(player: Player)
	local dataMgr = player:GetAttribute("DataManager")
	if dataMgr then
		dataMgr:DecrementLives()
	end
	
	if dataMgr.Data.Lives <= 0 then
		-- Hard reset or game over logic
		print("Game Over for " .. player.Name)
		-- Could trigger a full reset here
	else
		-- Respawn at last checkpoint
		local lastCheckpoint = self:GetLastActiveCheckpoint(player)
		if lastCheckpoint then
			player.Character:SetPrimaryPartCFrame(lastCheckpoint.Position)
		else
			self:OnPlayerSpawn(player)
		end
	end
end

function LevelManager:GetLastActiveCheckpoint(player: Player)
	-- Simplified logic: return first checkpoint for scaffolding
	-- In production, store last checkpoint index per player
	return self.Checkpoints[1]
end

function LevelManager:TriggerLevelComplete(player: Player)
	local dataMgr = player:GetAttribute("DataManager")
	if dataMgr then
		dataMgr:MarkLevelComplete()
		dataMgr:AddScore(Config.TimeBonusPerSecond * 10)
	end
	
	Remotes.LevelComplete:FireClient(player)
end

-- Remote Event Handlers
Remotes.JumpRequest.OnServerEvent:Connect(function(player)
	-- Validate jump logic server-side if needed
	-- Currently trusting client for basic movement, validating death
end)

Remotes.CollectItem.OnServerEvent:Connect(function(player, itemValue)
	local dataMgr = player:GetAttribute("DataManager")
	if dataMgr then
		dataMgr:AddScore(itemValue)
	end
end)

Remotes.PlayerDeath.OnServerEvent:Connect(function(player)
	LevelManager:HandleDeath(player)
end)

-- Initialize
LevelManager:InitializeCheckpoints()

return LevelManager