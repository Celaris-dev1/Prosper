local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ObbyEvents = require(ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("ObbyEvents"))
local Config = require(ReplicatedStorage:WaitForChild("Modules"):WaitForChild("Config"))
local Camera = game.Workspace.CurrentCamera
local Player = game.Players.LocalPlayer
local Character = Player.Character
local Humanoid = Character:WaitForChild("Humanoid")
local CheckpointManager = require(game.ServerScriptService.CheckpointManager)

local function updateCheckpoint()
    local checkpoint = CheckpointManager:loadCheckpoint(Player)
    ObbyEvents:FireCheckpoint(Player, checkpoint)
end

local function updateStage()
    local stage = game.ServerScriptService.StageManager:getStage(Player)
    ObbyEvents:FireStage(Player, stage)
end

local function reset()
    ObbyEvents:FireReset(Player)
end

local function onCheckpoint()
    CheckpointManager:saveCheckpoint(Player, game.Workspace.CurrentCheckpoint.Value)
    updateCheckpoint()
end

local function onStageComplete()
    game.ServerScriptService.StageManager:completeStage(Player)
    updateStage()
end

local function onReset()
    reset()
end

Player.CharacterAdded:Connect(function(character)
    character:WaitForChild("Humanoid").Died:Connect(function()
        onCheckpoint()
    end)
    character:WaitForChild("Humanoid").GetPropertyChangedSignal("Health"):Connect(function()
        if character:WaitForChild("Humanoid").Health <= 0 then
            onCheckpoint()
        end
    end)
    character:WaitForChild("Humanoid").GetPropertyChangedSignal("State"):Connect(function()
        if character:WaitForChild("Humanoid").State == Enum.HumanoidStateType.Dead then
            onCheckpoint()
        end
    end)
end)

game.Workspace.CurrentCheckpoint.ValueChanged:Connect(onCheckpoint)
game.Workspace.StageComplete.ValueChanged:Connect(onStageComplete)
ObbyEvents.checkpointEvent.OnClientEvent:Connect(onCheckpoint)
ObbyEvents.stageEvent.OnClientEvent:Connect(updateStage)
ObbyEvents.resetEvent.OnClientEvent:Connect(onReset)