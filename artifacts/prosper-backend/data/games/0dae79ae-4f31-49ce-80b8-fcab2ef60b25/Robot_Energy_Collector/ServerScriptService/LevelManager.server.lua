local ReplicatedStorage = game:GetService("ReplicatedStorage")
local DataManager = require(ReplicatedStorage.DataManager)
local Config = require(ReplicatedStorage.Config)

local LevelManager = {}

LevelManager.Levels = {
    {
        Name = "Level 1",
        Description = "Collect energy cells in a futuristic city.",
        Collectables = 10,
        Deaths = 0,
        Timer = 60
    },
    {
        Name = "Level 2",
        Description = "Navigate through a neon-lit laboratory.",
        Collectables = 15,
        Deaths = 0,
        Timer = 90
    },
    {
        Name = "Level 3",
        Description = "Explore a high-tech factory.",
        Collectables = 20,
        Deaths = 0,
        Timer = 120
    }
}

LevelManager.GetCurrentLevel = function()
    local player = game.Players.LocalPlayer
    local level = DataManager:GetLevel(player.UserId)
    return LevelManager.Levels[level]
end

LevelManager.LoadLevel = function(player)
    local level = LevelManager.GetCurrentLevel()
    local levelScript = game.ServerScriptService:FindFirstChild(level.Name)
    if levelScript then
        levelScript:Clone().Parent = game.Workspace
    end
end

LevelManager.SaveLevel = function(player)
    local level = LevelManager.GetCurrentLevel()
    DataManager:SetLevel(player.UserId, level.Name)
end

LevelManager.OnPlayerRemoving = function(player)
    LevelManager.SaveLevel(player)
end

return LevelManager