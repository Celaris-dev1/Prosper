local ReplicatedStorage = game:GetService("ReplicatedStorage")
local DataStore = require(ReplicatedStorage:WaitForChild("DataManager"))
local Config = require(ReplicatedStorage:WaitForChild("Config"))

local CheckpointManager = {}
CheckpointManager.__index = CheckpointManager

function CheckpointManager:new()
    local instance = setmetatable({}, CheckpointManager)
    instance.checkpoints = {}
    return instance
end

function CheckpointManager:saveCheckpoint(player, checkpoint)
    local checkpointData = {
        player = player.UserId,
        checkpoint = checkpoint
    }
    DataStore:SaveCheckpoint(checkpointData)
end

function CheckpointManager:loadCheckpoint(player)
    local checkpointData = DataStore:GetCheckpoint(player.UserId)
    if checkpointData then
        return checkpointData.checkpoint
    else
        return 1
    end
end

function CheckpointManager:respawnPlayer(player)
    local checkpoint = self:loadCheckpoint(player)
    player.Character.HumanoidRootPart.CFrame = self.checkpoints[checkpoint]
end

return CheckpointManager