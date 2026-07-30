-- @file DataManager.server.lua
-- @brief DataStore: level, XP, inventory, quest states

local DataManager = {}
DataManager.__index = DataManager

function DataManager:new()
    local instance = setmetatable({}, DataManager)
    return instance
end

function DataManager:GetPlayerData(playerId: number)
    -- Get player data from DataStore
    local data = DataStoreService:GetPlayerData(playerId)
    if not data then
        data = {
            Level = 1,
            XP = 0,
            Inventory = {},
            Quests = {}
        }
        DataStoreService:SetPlayerData(playerId, data)
    end
    return data
end

function DataManager:SetPlayerData(playerId: number, data: table)
    -- Set player data in DataStore
    DataStoreService:SetPlayerData(playerId, data)
end

local dataManager = DataManager:new()

-- Connect to RemoteEvents
game.ReplicatedStorage.Remotes.RPGEvents.OnGetPlayerData:Connect(dataManager.GetPlayerData)
game.ReplicatedStorage.Remotes.RPGEvents.OnSetPlayerData:Connect(dataManager.SetPlayerData)