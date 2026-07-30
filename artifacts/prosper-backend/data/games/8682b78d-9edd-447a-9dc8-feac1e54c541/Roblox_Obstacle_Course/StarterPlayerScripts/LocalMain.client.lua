-- StarterPlayerScripts/LocalMain.client.lua

-- Import required modules
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ObbyEvents = require(ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("ObbyEvents"))
local Config = require(ReplicatedStorage:WaitForChild("Modules"):WaitForChild("Config"))

-- Define the LocalMain class
local LocalMain = {}
LocalMain.__index = LocalMain

-- Initialize the LocalMain instance
local instance = setmetatable({}, LocalMain)

-- Function to handle user input
function instance:OnInputBegan(input)
    -- Get the input type
    local inputType = input.KeyCode
    
    -- Handle the input
    if inputType == Enum.KeyCode.Space then
        -- Teleport the player to the next checkpoint
        local checkpoint = ObbyEvents:LoadCheckpoint(game.Players.LocalPlayer)
        if checkpoint then
            game.Players.LocalPlayer.Character.HumanoidRootPart.CFrame = checkpoint.CFrame
        end
    end
end

-- Function to handle the game started event
function instance:OnGameStarted()
    -- Notify the server of the game started event
    local remoteEvent = game.ReplicatedStorage:WaitForChild("GameStartedEvent")
    remoteEvent:FireServer()
end

-- Function to handle the checkpoint event
function instance:OnCheckpoint(checkpoint)
    -- Notify the server of the checkpoint event
    local remoteEvent = game.ReplicatedStorage:WaitForChild("CheckpointEvent")
    remoteEvent:FireServer(checkpoint)
end

-- Function to handle the stage completion event
function instance:OnStageCompleted(stageIndex)
    -- Notify the server of the stage completion event
    local remoteEvent = game.ReplicatedStorage:WaitForChild("StageCompletedEvent")
    remoteEvent:FireServer(stageIndex)
end

-- Function to handle the stage event
function instance:OnStage(stageIndex)
    -- Notify the server of the stage event
    local remoteEvent = game.ReplicatedStorage:WaitForChild("StageEvent")
    remoteEvent:FireServer(stageIndex)
end

-- Return the LocalMain instance
return instance