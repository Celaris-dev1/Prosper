-- ReplicatedStorage/Remotes/ObbyEvents.lua

-- Import required modules
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CheckpointManager = require(ReplicatedStorage:WaitForChild("CheckpointManager"))
local StageManager = require(ReplicatedStorage:WaitForChild("StageManager"))

-- Define the ObbyEvents class
local ObbyEvents = {}
ObbyEvents.__index = ObbyEvents

-- Initialize the ObbyEvents instance
local instance = setmetatable({}, ObbyEvents)

-- Function to handle a checkpoint event
function instance:OnCheckpoint(player, checkpoint)
    -- Save the checkpoint to the data store
    CheckpointManager:SaveCheckpoint(player, checkpoint)
    
    -- Notify the client of the checkpoint event
    local remoteEvent = game.ReplicatedStorage:WaitForChild("CheckpointEvent")
    remoteEvent:FireClient(player, checkpoint)
end

-- Function to handle a stage completion event
function instance:OnStageCompleted(player, stageIndex)
    -- Complete the stage
    StageManager:CompleteStage(player, stageIndex)
    
    -- Notify the client of the stage completion event
    local remoteEvent = game.ReplicatedStorage:WaitForChild("StageCompletedEvent")
    remoteEvent:FireClient(player, stageIndex)
end

-- Function to handle a stage event
function instance:OnStage(player, stageIndex)
    -- Notify the client of the stage event
    local remoteEvent = game.ReplicatedStorage:WaitForChild("StageEvent")
    remoteEvent:FireClient(player, stageIndex)
end

-- Return the ObbyEvents instance
return instance