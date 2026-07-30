--!strict
--[[
	DataManager.server.lua
	Handles DataStore persistence for player progress.
]]

local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local Config = require(game.ReplicatedStorage.Modules.Config)

local DataManager = {}
local DataStores = {}

-- Initialize DataStores
local function InitDataStores()
	DataStores.PlayerProgress = DataStoreService:GetDataStore("PlayerProgress_v1")
	DataStores.GameStats = DataStoreService:GetDataStore("GameStats_v1")
end

-- Save Player Data
local function SavePlayerData(player: Player)
	local userId = player.UserId
	local success, err = pcall(function()
		DataStores.PlayerProgress:SetAsync(userId, {
			Lives = Config.MaxLives,
			Score = 0,
			LastPlayed = os.time()
		})
	end)
	if not success then
		warn("Failed to save data for " .. player.Name .. ": " .. tostring(err))
	end
end

-- Load Player Data
local function LoadPlayerData(player: Player)
	local userId = player.UserId
	local success, data = pcall(function()
		return DataStores.PlayerProgress:GetAsync(userId)
	end)
	
	if success and data then
		-- Apply loaded data (example: restore lives if needed)
		print("Loaded data for " .. player.Name)
	else
		-- Default data
		SavePlayerData(player)
	end
end

-- Cleanup on Player Leaving
Players.PlayerRemoving:Connect(function(player: Player)
	SavePlayerData(player)
end)

-- Cleanup on Server Shutdown
game:BindToClose(function()
	for _, player in ipairs(Players:GetPlayers()) do
		SavePlayerData(player)
	end
end)

-- Initialization
InitDataStores()

return DataManager