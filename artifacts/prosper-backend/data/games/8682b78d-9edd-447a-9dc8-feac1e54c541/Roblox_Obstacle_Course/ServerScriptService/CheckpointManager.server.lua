-- ServerScriptService/CheckpointManager.server.lua

-- Import required modules
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local DataStore = require(ReplicatedStorage:WaitForChild("DataManager"))

-- Define the CheckpointManager class
local CheckpointManager = {}
CheckpointManager.__index = CheckpointManager

-- Initialize the CheckpointManager instance
local instance = setmetatable({}, CheckpointManager)

-- Function to save a checkpoint
function instance:SaveCheckpoint(player, checkpoint)
    -- Get the player's data store
    local dataStore = DataStore:GetPlayerDataStore(player.UserId)
    
    -- Save the checkpoint to the data store
    dataStore:SetAsync("checkpoint", checkpoint)
end

-- Function to load a checkpoint
function instance:LoadCheckpoint(player)
    -- Get the player's data store
    local dataStore = DataStore:GetPlayerDataStore(player.UserId)
    
    -- Load the checkpoint from the data store
    local checkpoint = dataStore:GetAsync("checkpoint")
    
    -- Return the loaded checkpoint
    return checkpoint
end

-- Function to respawn a player to the last checkpoint
function instance:RespawnPlayer(player)
    -- Load the player's last checkpoint
    local checkpoint = self:LoadCheckpoint(player)
    
    -- If a checkpoint was loaded, respawn the player to it
    if checkpoint then
        -- Get the player's character
        local character = player.Character
        
        -- Teleport the player to the checkpoint
        character.HumanoidRootPart.CFrame = checkpoint.CFrame
    end
end

-- Return the CheckpointManager instance
return instance