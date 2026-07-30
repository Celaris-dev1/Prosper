local DataStore = game:GetService("DataStoreService"):GetDataStore("SimpleObstacleCourseData")
local Config = require(script.Config)

local DataManager = {}
DataManager.__index = DataManager

function DataManager:new()
    local instance = setmetatable({}, DataManager)
    return instance
end

function DataManager:SaveCheckpoint(checkpointData)
    DataStore:SetAsync("checkpoint_" .. checkpointData.player, checkpointData)
end

function DataManager:GetCheckpoint(player)
    local checkpointData = DataStore:GetAsync("checkpoint_" .. player)
    return checkpointData
end

function DataManager:SaveStage(stageData)
    DataStore:SetAsync("stage_" .. stageData.player, stageData)
end

function DataManager:GetStage(player)
    local stageData = DataStore:GetAsync("stage_" .. player)
    return stageData
end

return DataManager