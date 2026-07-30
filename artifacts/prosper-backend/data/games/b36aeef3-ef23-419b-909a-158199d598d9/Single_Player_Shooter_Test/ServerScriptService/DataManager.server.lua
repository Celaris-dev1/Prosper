--[=[
	@module DataManager
	@description Handles DataStore persistence for scores and stats.
]=]

local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local Config = require(script.Parent.Parent.ReplicatedStorage.Modules.Config)

local DataStore = DataStoreService:GetDataStore("Shooter_Scores_v1")
local LeaderboardStore = DataStoreService:GetOrderedDataStore("Shooter_Leaderboard_v1")

local SavedData = {} -- Cache for active sessions

local function LoadData(player: Player)
	local userId = player.UserId
	local success, data = pcall(function()
		return DataStore:GetAsync(userId)
	end)

	if success and data then
		SavedData[userId] = data
	else
		SavedData[userId] = {
			Score = 0,
			Kills = 0,
			WaveReached = 1,
			BestWave = 1,
		}
	end
end

local function SaveData(player: Player)
	local userId = player.UserId
	local data = SavedData[userId]

	if not data then return end

	local success, err = pcall(function()
		DataStore:SetAsync(userId, data)
	end)

	if not success then
		warn("Failed to save data for " .. player.Name .. ": " .. tostring(err))
	end
end

local function UpdateLeaderboard(player: Player)
	local userId = player.UserId
	local data = SavedData[userId]
	if not data then return end

	local success, err = pcall(function()
		LeaderboardStore:SetAsync(userId, data.Score)
	end)

	if not success then
		warn("Failed to update leaderboard for " .. player.Name .. ": " .. tostring(err))
	end
end

Players.PlayerAdded:Connect(function(player)
	LoadData(player)
end)

Players.PlayerRemoving:Connect(function(player)
	SaveData(player)
	UpdateLeaderboard(player)
end)

game:BindToClose(function()
	for _, player in ipairs(Players:GetPlayers()) do
		SaveData(player)
		UpdateLeaderboard(player)
	end
	print("All data saved on shutdown.")
end)

return {
	LoadData = LoadData,
	SaveData = SaveData,
	UpdateLeaderboard = UpdateLeaderboard,
	GetCachedData = function(userId: number)
		return SavedData[userId]
	end,
}