-- GameManager server script
-- Round loop, wave spawning, game state machine

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Modules.Config)
local DataManager = require(ReplicatedStorage.ServerScriptService.DataManager)
local EnemyAI = require(ReplicatedStorage.ServerScriptService.EnemyAI)
local WeaponManager = require(ReplicatedStorage.ServerScriptService.WeaponManager)

local function startRound()
    -- Reset game state
    DataManager:resetGameState()
    -- Spawn enemies
    EnemyAI:spawnEnemies(Config.waveSize)
    -- Start timer
    task.wait(Config.roundDuration)
    -- End round
    DataManager:endRound()
end

local function startGame()
    -- Start first round
    startRound()
    -- Set up round loop
    while true do
        -- Wait for round to end
        task.wait(Config.roundDuration)
        -- Start next round
        startRound()
    end
end

-- Start game on server start
startGame()

-- RemoteEvent for client to request next round
local gameEvents = game:GetService("ReplicatedStorage"):WaitForChild("Remotes"):WaitForChild("GameEvents")
gameEvents.OnServerEvent:Connect(function(player)
    -- Start next round
    startRound()
end)

-- RemoteEvent for client to request game state
gameEvents.OnServerEvent:Connect(function(player)
    -- Return game state
    return DataManager:getGameState()
end)