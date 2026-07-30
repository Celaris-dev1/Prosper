-- @file LocalMain.client.lua
-- @brief Client combat input, camera, dialogue

local LocalMain = {}
LocalMain.__index = LocalMain

function LocalMain:new()
    local instance = setmetatable({}, LocalMain)
    return instance
end

function LocalMain:OnInputBegan(input: InputEvent)
    -- Handle client input
    if input.KeyCode == Enum.KeyCode.E then
        -- Cast spell
        local player = game.Players.LocalPlayer
        local character = player.Character
        local spell = character:FindFirstChild("Spell")
        if spell then
            spell:FireServer()
        end
    elseif input.KeyCode == Enum.KeyCode.Q then
        -- Attack
        local player = game.Players.LocalPlayer
        local character = player.Character
        local sword = character:FindFirstChild("Sword")
        if sword then
            sword:FireServer()
        end
    end
end

function LocalMain:OnCameraChanged(camera: Camera)
    -- Handle camera change
    local player = game.Players.LocalPlayer
    local character = player.Character
    local head = character:FindFirstChild("Head")
    if head then
        head.CFrame = camera.CFrame
    end
end

function LocalMain:OnDialogueStarted(dialogue: Dialogue)
    -- Handle dialogue start
    local player = game.Players.LocalPlayer
    local character = player.Character
    local head = character:FindFirstChild("Head")
    if head then
        head.CFrame = dialogue.CFrame
    end
end

local localMain = LocalMain:new()

-- Connect to events
game:GetService("UserInputService").InputBegan:Connect(localMain.OnInputBegan)
game:GetService("RunService").RenderStepped:Connect(function()
    localMain:OnCameraChanged(game.Workspace.CurrentCamera)
end)
game.ReplicatedStorage.Remotes.RPGEvents.OnDialogue:Connect(localMain.OnDialogueStarted)