--[=[
	@module LeaderboardManager
	@description Manages the OrderedDataStore for top scores.
]=]

local DataStoreService = game:GetService("DataStoreService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Remotes = require(ReplicatedStorage.Remotes.GameEvents)

local LeaderboardStore = DataStoreService:GetOrderedDataStore("Shooter_Leaderboard_v1")

local function GetTopScores(limit: number): table
	local success, result = pcall(function()
		return LeaderboardStore:GetSortedAsync(true, limit)
	end)

	if success and result then
		local scores = {}
		while true do
			local page = result:GetPage()
			if not page or #page == 0 then break end
			for _, entry in ipairs(page) do
				table.insert(scores, {
					UserId = entry.Key,
					Score = entry.Value,
				})
			end
			result:AdvanceToNextPageAsync()
		end
		return scores
	end

	return {}
end

Remotes.GetPlayerData.OnServerInvoke = function(player)
	local DataManager = require(script.Parent.DataManager)
	local data = DataManager.GetCachedData(player.UserId)
	return data or { Score = 0, Kills = 0, WaveReached = 1, BestWave = 1 }
end

return {
	GetTopScores = GetTopScores,
}