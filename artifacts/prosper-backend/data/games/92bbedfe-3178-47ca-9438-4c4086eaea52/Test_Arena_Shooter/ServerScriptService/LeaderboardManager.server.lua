--!strict
local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")

local LeaderboardManager = {}

local LeaderboardStore = DataStoreService:GetOrderedDataStore("ArenaShooterLeaderboard")

function LeaderboardManager.getTopScores(limit: number): table
	local success, results = pcall(function()
		return LeaderboardStore:GetSortedAsync(true, limit)
	end)
	
	if not success then
		return {}
	end
	
	local scores = {}
	for i = 1, limit do
		local entry = results:GetCurrentPage()[i]
		if entry then
			table.insert(scores, {
				UserId = entry.Key,
				Score = entry.Value
			})
		end
	end
	return scores
end

function LeaderboardManager.updateLeaderboard(player: Player)
	local score = player:GetAttribute("Score") or 0
	local success, err = pcall(function()
		LeaderboardStore:SetAsync(tostring(player.UserId), score)
	end)
	
	if not success then
		warn("Failed to update leaderboard: " .. tostring(err))
	end
end

return LeaderboardManager