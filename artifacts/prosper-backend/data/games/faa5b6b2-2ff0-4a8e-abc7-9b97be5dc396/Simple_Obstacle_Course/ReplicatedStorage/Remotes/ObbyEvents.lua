local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage:WaitForChild("Config"))

local ObbyEvents = {}
ObbyEvents.__index = ObbyEvents

function ObbyEvents:new()
    local instance = setmetatable({}, ObbyEvents)
    instance.checkpointEvent = Instance.new("RemoteEvent")
    instance.checkpointEvent.Name = "CheckpointEvent"
    instance.checkpointEvent.Parent = ReplicatedStorage
    instance.stageEvent = Instance.new("RemoteEvent")
    instance.stageEvent.Name = "StageEvent"
    instance.stageEvent.Parent = ReplicatedStorage
    instance.resetEvent = Instance.new("RemoteEvent")
    instance.resetEvent.Name = "ResetEvent"
    instance.resetEvent.Parent = ReplicatedStorage
    return instance
end

function ObbyEvents:FireCheckpoint(player, checkpoint)
    self.checkpointEvent:FireClient(player, checkpoint)
end

function ObbyEvents:FireStage(player, stage)
    self.stageEvent:FireClient(player, stage)
end

function ObbyEvents:FireReset(player)
    self.resetEvent:FireClient(player)
end

return ObbyEvents