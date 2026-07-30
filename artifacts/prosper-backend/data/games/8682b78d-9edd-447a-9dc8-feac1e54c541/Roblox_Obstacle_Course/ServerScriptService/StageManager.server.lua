-- ServerScriptService/StageManager.server.lua

-- Import required modules
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CheckpointManager = require(ReplicatedStorage:WaitForChild("CheckpointManager"))
local DataStore = require(ReplicatedStorage:WaitForChild("DataManager"))

-- Define the StageManager class
local StageManager = {}
StageManager.__index = StageManager

-- Initialize the StageManager instance
local instance = setmetatable({}, StageManager)

-- Function to load a stage
function instance:LoadStage(stageIndex)
    -- Get the stage data from the data store
    local dataStore = DataStore:GetPlayerDataStore(1)
    local stageData = dataStore:GetAsync("stage_" .. stageIndex)
    
    -- Return the loaded stage data
    return stageData
end

-- Function to complete a stage
function instance:CompleteStage(player, stageIndex)
    -- Get the player's data store
    local dataStore = DataStore:GetPlayerDataStore(player.UserId)
    
    -- Save the stage completion to the data store
    dataStore:SetAsync("stage_completed_" .. stageIndex, true)
    
    -- Get the player's current stage
    local currentStage = dataStore:GetAsync("current_stage")
    
    -- If the player has completed the current stage, increment the stage index
    if currentStage == stageIndex then
        dataStore:SetAsync("current_stage", stageIndex + 1)
    end
end

-- Function to check if a stage has been completed
function instance:HasStageBeenCompleted(player, stageIndex)
    -- Get the player's data store
    local dataStore = DataStore:GetPlayerDataStore(player.UserId)
    
    -- Get the stage completion status from the data store
    local stageCompleted = dataStore:GetAsync("stage_completed_" .. stageIndex)
    
    -- Return the stage completion status
    return stageCompleted
end

-- Function to get the player's current stage
function instance:GetCurrentStage(player)
    -- Get the player's data store
    local dataStore = DataStore:GetPlayerDataStore(player.UserId)
    
    -- Get the current stage from the data store
    local currentStage = dataStore:GetAsync("current_stage")
    
    -- Return the current stage
    return currentStage
end

-- Return the StageManager instance
return instance