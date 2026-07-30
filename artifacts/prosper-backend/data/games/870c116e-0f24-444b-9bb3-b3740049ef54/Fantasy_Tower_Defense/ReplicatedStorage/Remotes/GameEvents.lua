-- GameEvents remote script
-- RemoteEvent and RemoteFunction definitions

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Modules.Config)

local gameEvents = game:GetService("ReplicatedStorage"):WaitForChild("Remotes"):WaitForChild("GameEvents")

-- RemoteEvent for client to request next round
gameEvents.OnServerEvent:Connect(function(player)
    -- Start next round
    Config.wave = Config.wave + 1
end)

-- RemoteEvent for client to request game state
gameEvents.OnServerEvent:Connect(function(player)
    -- Return game state
    return Config
end)

-- RemoteEvent for client to register hit
gameEvents.OnServerEvent:Connect(function(player, enemy)
    -- Register hit
    Config.kills = Config.kills + 1
end)