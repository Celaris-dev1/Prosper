-- @module LocalMain
-- @description Client combat input, camera, dialogue

local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local Camera = game.Workspace.CurrentCamera

local function onInputBegan(input: InputObject)
    -- Handle input
    if input.KeyCode == Enum.KeyCode.E then
        -- Cast spell
        ReplicatedStorage:WaitForChild("CombatManager"):CastSpell(Players.LocalPlayer)
    elseif input.KeyCode == Enum.KeyCode.Q then
        -- Use item
        ReplicatedStorage:WaitForChild("InventoryManager"):UseItem(Players.LocalPlayer)
    end
end

UserInputService.InputBegan:Connect(onInputBegan)

-- Start the game loop
task.spawn(function()
    while true do
        task.wait()
    end
end)