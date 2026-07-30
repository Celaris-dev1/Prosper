local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")

local function savePlayerData(playerData)
    local dataStore = DataStoreService:GetDataStore("PlayerData")
    dataStore:SetAsync(playerData.UserId, playerData)
end

local function loadPlayerData(playerId)
    local dataStore = DataStoreService:GetDataStore("PlayerData")
    local playerData = dataStore:GetAsync(playerId)
    return playerData
end

local function deletePlayerData(playerId)
    local dataStore = DataStoreService:GetDataStore("PlayerData")
    dataStore:DeleteAsync(playerId)
end

local function saveAllData()
    for _, player in pairs(Players:GetPlayers()) do
        local playerData = loadPlayerData(player.UserId)
        if playerData then
            savePlayerData(playerData)
        end
    end
end

return {
    savePlayerData = savePlayerData,
    loadPlayerData = loadPlayerData,
    deletePlayerData = deletePlayerData,
    saveAllData = saveAllData
}