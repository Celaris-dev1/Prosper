local DataManager = {}
local DataStoreService = game:GetService("DataStoreService")

local ScoresStore = DataStoreService:GetDataStore("VoidVanguard_Scores")
local LivesStore = DataStoreService:GetDataStore("VoidVanguard_Lives")

function DataManager.SaveScore(score)
	local success, err = pcall(function()
		ScoresStore:Increment("GlobalScore", score)
	end)
	if not success then
		warn("Failed to save global score:", err)
	end
end

function DataManager.LoadScore(userId)
	local success, data = pcall(function()
		return ScoresStore:GetAsync(tostring(userId))
	end)
	if success then
		return data or 0
	end
	return 0
end

function DataManager.DecrementLives(userId)
	local success, lives = pcall(function()
		return LivesStore:GetAsync(tostring(userId))
	end)
	
	if success then
		lives = lives or 3
		if lives > 0 then
			LivesStore:SetAsync(tostring(userId), lives - 1)
		else
			-- Handle Game Over state
		end
	end
end

function DataManager.SavePlayerData(player)
	local userId = tostring(player.UserId)
	local success, err = pcall(function()
		ScoresStore:SetAsync(userId, DataManager.LoadScore(userId))
	end)
	if not success then
		warn("Failed to save player data:", err)
	end
end

-- BindToClose handler
game:GetService("RunService").Heartbeat:Connect(function()
	-- Periodic save could go here
end)

game:GetService("RunService").RenderStepped:Connect(function()
	-- Not used for saving
end)

return DataManager