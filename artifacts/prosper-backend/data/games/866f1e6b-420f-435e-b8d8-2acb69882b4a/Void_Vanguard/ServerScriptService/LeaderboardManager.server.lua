local LeaderboardManager = {}
local DataStoreService = game:GetService("DataStoreService")

local TopScoresStore = DataStoreService:GetOrderedDataStore("VoidVanguard_TopScores")

function LeaderboardManager.UpdateLeaderboard()
	-- Fetch top 10 scores
	local success, data = pcall(function()
		return TopScoresStore:GetSortedAsync(10, true)
	end)
	
	if success then
		local leaderboard = {}
		for i = 1, 10 do
			local entry = data:GetCurrentPage()[i]
			if entry then
				table.insert(leaderboard, {
					UserId = entry.Key,
					Score = entry.Value
				})
			end
		end
		
		-- Fire event to update client UI
		local ReplicatedStorage = game:GetService("ReplicatedStorage")
		local remote = ReplicatedStorage:FindFirstChild("GameEvents")
		if remote then
			remote:FireAllClients("LeaderboardUpdated", leaderboard)
		end
	end
end

function LeaderboardManager.AddScore(userId, score)
	local success, err = pcall(function()
		TopScoresStore:Increment(tostring(userId), score)
	end)
	if not success then
		warn("Failed to update leaderboard:", err)
	end
end

return LeaderboardManager