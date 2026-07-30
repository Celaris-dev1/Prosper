local DataStoreService = game:GetService("DataStoreService")
local Config = require(script.Config)

local DataManager = {}

DataManager.DataStore = DataStoreService:GetDataStore("RobotEnergyCollector")

DataManager:GetLevel = function(playerId)
    local level = DataManager.DataStore:GetAsync("Level_" .. playerId)
    if level then
        return level
    else
        return 1
    end
end

DataManager:SetLevel = function(playerId, level)
    DataManager.DataStore:SetAsync("Level_" .. playerId, level)
end

DataManager:GetCollectables = function(playerId)
    local collectables = DataManager.DataStore:GetAsync("Collectables_" .. playerId)
    if collectables then
        return collectables
    else
        return 0
    end
end

DataManager:SetCollectables = function(playerId, collectables)
    DataManager.DataStore:SetAsync("Collectables_" .. playerId, collectables)
end

DataManager:GetDeaths = function(playerId)
    local deaths = DataManager.DataStore:GetAsync("Deaths_" .. playerId)
    if deaths then
        return deaths
    else
        return 0
    end
end

DataManager:SetDeaths = function(playerId, deaths)
    DataManager.DataStore:SetAsync("Deaths_" .. playerId, deaths)
end

return DataManager