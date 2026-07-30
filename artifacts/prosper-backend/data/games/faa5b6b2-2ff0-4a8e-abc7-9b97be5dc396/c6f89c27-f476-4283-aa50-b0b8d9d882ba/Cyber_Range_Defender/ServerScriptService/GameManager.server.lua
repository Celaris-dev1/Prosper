local ReplicatedStorage = game:GetService("ReplicatedStorage")
local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Modules.Config)
local PlayerData = require(ReplicatedStorage.Modules.PlayerData)
local DataManager = require(ReplicatedStorage.ServerScriptService.DataManager)
local LeaderboardManager = require(ReplicatedStorage.ServerScriptService.LeaderboardManager)

local function spawnWave()
    task.wait(Config.waveSpawnDelay)
    for _ = 1, Config.waveSize do
        local enemy = Instance.new("Model")
        enemy.Name = "Enemy"
        enemy.Parent = game.Workspace.Enemies
        local enemyAI = require(game.ServerScriptService.EnemyAI).new(enemy)
        enemyAI:start()
    end
end

local function updateGameState()
    task.wait(Config.waveInterval)
    spawnWave()
end

local function onPlayerJoin(player)
    local playerData = PlayerData.new(player)
    DataManager:savePlayerData(playerData)
end

local function onPlayerLeave(player)
    local playerData = DataManager:loadPlayerData(player.UserId)
    if playerData then
        DataManager:deletePlayerData(player.UserId)
    end
end

local function onPlayerRemoving(player)
    local playerData = DataManager:loadPlayerData(player.UserId)
    if playerData then
        DataManager:deletePlayerData(player.UserId)
    end
end

local function onBindToClose()
    DataManager:saveAllData()
end

local function onGameStart()
    spawnWave()
    while true do
        updateGameState()
    end
end

game.Players.PlayerAdded:Connect(onPlayerJoin)
game.Players.PlayerRemoving:Connect(onPlayerLeave)
game.Players.PlayerRemoving:Connect(onPlayerRemoving)
game:GetService("BindableEvent"):Get("BindToClose"):Connect(onBindToClose)
game:GetService("BindableEvent"):Get("GameStarted"):Connect(onGameStart)