-- DataManager server script
-- DataStore persistence: scores, kills, wave progress

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Modules.Config)

local function saveGameState()
    -- Save game state
    local gameState = {
        score = Config.score,
        kills = Config.kills,
        wave = Config.wave
    }
    -- Save to DataStore
    game:GetService("DataStoreService"):SetAsync("gameState", gameState)
end

local function loadGameState()
    -- Load game state from DataStore
    local gameState = game:GetService("DataStoreService"):GetAsync("gameState")
    -- Return game state
    return gameState
end

local function resetGameState()
    -- Reset game state
    Config.score = 0
    Config.kills = 0
    Config.wave = 1
    -- Save game state
    saveGameState()
end

local function endRound()
    -- End round
    Config.wave = Config.wave + 1
    -- Save game state
    saveGameState()
end

local function registerHit(player, enemy)
    -- Register hit
    Config.kills = Config.kills + 1
    -- Save game state
    saveGameState()
end

-- Load game state on server start
local gameState = loadGameState()

-- RemoteEvent for client to request game state
local gameEvents = game:GetService("ReplicatedStorage"):WaitForChild("Remotes"):WaitForChild("GameEvents")
gameEvents.OnServerEvent:Connect(function(player)
    -- Return game state
    return gameState
end)