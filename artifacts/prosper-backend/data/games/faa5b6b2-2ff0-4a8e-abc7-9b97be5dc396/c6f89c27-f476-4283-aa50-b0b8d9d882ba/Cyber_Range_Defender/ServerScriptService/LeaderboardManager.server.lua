local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")

local function saveScore(playerId, score)
    local dataStore = DataStoreService:GetOrderedDataStore("Leaderboard")
    dataStore:SetAsync(playerId, score)
end

local function loadLeaderboard()
    local dataStore = DataStoreService:GetOrderedDataStore("Leaderboard")
    local leaderboard = dataStore:GetAll()
    return leaderboard
end

local function updateLeaderboard()
    local leaderboard = loadLeaderboard()
    table.sort(leaderboard, function(a, b) return a.Value > b.Value end)
    for i, player in pairs(leaderboard) do
        saveScore(player.Key, player.Value)
    end
end

return {
    saveScore = saveScore,
    loadLeaderboard = loadLeaderboard,
    updateLeaderboard = updateLeaderboard
}