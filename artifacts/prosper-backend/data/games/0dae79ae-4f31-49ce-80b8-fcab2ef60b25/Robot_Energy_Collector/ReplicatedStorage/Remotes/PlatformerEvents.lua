local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Config)

local PlatformerEvents = {}

PlatformerEvents.LevelComplete = Instance.new("RemoteEvent")
PlatformerEvents.LevelComplete.Name = "LevelComplete"
PlatformerEvents.LevelComplete.Parent = ReplicatedStorage

PlatformerEvents.CollectableCollected = Instance.new("RemoteEvent")
PlatformerEvents.CollectableCollected.Name = "CollectableCollected"
PlatformerEvents.CollectableCollected.Parent = ReplicatedStorage

PlatformerEvents.Death = Instance.new("RemoteEvent")
PlatformerEvents.Death.Name = "Death"
PlatformerEvents.Death.Parent = ReplicatedStorage

PlatformerEvents.OnClientEvent = function(player, event, ...)
    if event == "LevelComplete" then
        local level = Config:GetCurrentLevel()
        local collectables = Config:GetCollectables()
        local deaths = Config:GetDeaths()
        PlatformerEvents.LevelComplete:FireAllClients(level, collectables, deaths)
    elseif event == "CollectableCollected" then
        local collectables = Config:GetCollectables()
        PlatformerEvents.CollectableCollected:FireAllClients(collectables)
    elseif event == "Death" then
        local deaths = Config:GetDeaths()
        PlatformerEvents.Death:FireAllClients(deaths)
    end
end

return PlatformerEvents