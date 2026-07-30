local ReplicatedStorage = game:GetService("ReplicatedStorage")
local DataManager = require(ReplicatedStorage.DataManager)

local Config = {}

Config.Levels = {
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

Config.GetCurrentLevel = function()
    local player = game.Players.LocalPlayer
    local level = DataManager:GetLevel(player.UserId)
    return Config.Levels[level]
end

Config.GetCollectables = function()
    local player = game.Players.LocalPlayer
    local collectables = DataManager:GetCollectables(player.UserId)
    return collectables
end

Config.GetDeaths = function()
    local player = game.Players.LocalPlayer
    local deaths = DataManager:GetDeaths(player.UserId)
    return deaths
end

Config.ProcessReceipt = function(receipt)
    -- Implement ProcessReceipt logic here
end

return Config