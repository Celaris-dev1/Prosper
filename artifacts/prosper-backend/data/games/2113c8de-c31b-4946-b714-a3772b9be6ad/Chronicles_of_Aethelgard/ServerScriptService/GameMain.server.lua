-- @module GameMain
-- @description Game initialization, manager orchestration, event binding

local Players = game:GetService("Players")
local DataStoreService = game:GetService("DataStoreService")
local PathfindingService = game:GetService("PathfindingService")
local CollectionService = game:GetService("CollectionService")
local Teams = game:GetService("Teams")
local VirtualUser = game:GetService("VirtualUser")

local GameManager = require(script:WaitForChild("GameManager"))
local SaveManager = require(script:WaitForChild("SaveManager"))

local function onPlayerAdded(player: Player)
    local character = player.Character
    if character then
        local humanoid = character:WaitForChild("Humanoid")
        if humanoid then
            humanoid.HealthChanged:Connect(function(oldHealth, newHealth)
                -- Update player health in DataStore
                SaveManager:UpdatePlayerHealth(player.UserId, newHealth)
            end)
        end
    end
end

local function onPlayerRemoving(player: Player)
    -- Save player data when they leave the game
    SaveManager:SavePlayerData(player.UserId)
end

local function onBindToClose()
    -- Save all player data when the game closes
    for _, player in pairs(Players:GetPlayers()) do
        SaveManager:SavePlayerData(player.UserId)
    end
end

GameManager:Init()
SaveManager:Init()

-- Bind events
Players.PlayerAdded:Connect(onPlayerAdded)
Players.PlayerRemoving:Connect(onPlayerRemoving)
game:GetService("RunService").RenderStepped:Connect(onBindToClose)

-- Start the game loop
task.spawn(function()
    while true do
        task.wait()
    end
end)