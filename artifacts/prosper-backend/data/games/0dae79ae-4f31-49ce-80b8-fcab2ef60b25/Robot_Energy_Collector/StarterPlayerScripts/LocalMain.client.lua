local ReplicatedStorage = game:GetService("ReplicatedStorage")
local PlatformerEvents = require(ReplicatedStorage.Remotes.PlatformerEvents)
local Config = require(ReplicatedStorage.Config)

local LocalMain = {}

LocalMain.CharacterAdded = function(character)
    local humanoid = character:WaitForChild("Humanoid")
    local player = game.Players.LocalPlayer
    local level = Config.GetCurrentLevel()
    local collectables = Config.GetCollectables()
    local deaths = Config.GetDeaths()

    PlatformerEvents.LevelComplete:FireServer(level.Name, collectables, deaths)
    PlatformerEvents.CollectableCollected:FireServer(collectables)
    PlatformerEvents.Death:FireServer(deaths)
end

LocalMain.OnPlayerRemoving = function(player)
    -- Save level progress
    local level = Config.GetCurrentLevel()
    local collectables = Config.GetCollectables()
    local deaths = Config.GetDeaths()
    Config.SaveLevelProgress(level.Name, collectables, deaths)
end

return LocalMain