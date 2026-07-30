local ReplicatedStorage = game:GetService("ReplicatedStorage")
local DataStore = require(ReplicatedStorage:WaitForChild("DataManager"))
local Config = require(ReplicatedStorage:WaitForChild("Config"))

local StageManager = {}
StageManager.__index = StageManager

function StageManager:new()
    local instance = setmetatable({}, StageManager)
    instance.stages = {}
    instance.currentStage = 1
    return instance
end

function StageManager:loadStage(player)
    local stageData = DataStore:GetStage(player.UserId)
    if stageData then
        self.currentStage = stageData.stage
    else
        self.currentStage = 1
    end
end

function StageManager:updateStage(player)
    local stageData = DataStore:GetStage(player.UserId)
    if stageData then
        stageData.stage = self.currentStage + 1
        DataStore:SaveStage(stageData)
    else
        local stageData = {
            player = player.UserId,
            stage = self.currentStage + 1
        }
        DataStore:SaveStage(stageData)
    end
end

function StageManager:completeStage(player)
    self:updateStage(player)
    self.currentStage = self.currentStage + 1
end

function StageManager:getStage(player)
    return self.currentStage
end

return StageManager