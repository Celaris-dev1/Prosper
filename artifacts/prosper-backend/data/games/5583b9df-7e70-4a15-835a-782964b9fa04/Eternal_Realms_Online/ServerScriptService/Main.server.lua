-- @file Main.server.lua
-- @brief Game initialization, manager orchestration, BindToClose handler

local GameManager = require(script.GameManager)
local SaveManager = require(script.SaveManager)
local DataStoreService = game:GetService("DataStoreService")

local function onPlayerRemoving(player: Player)
    -- Save player data on PlayerRemoving
    SaveManager:SavePlayerData(player)
end

local function onBindToClose()
    -- Save player data on BindToClose
    SaveManager:SavePlayerData(game.Players.LocalPlayer)
end

game.Players.PlayerRemoving:Connect(onPlayerRemoving)
game:GetService("BindableEvent"):Get("BindToClose"):Connect(onBindToClose)

-- Initialize game managers
GameManager:Initialize()

-- Run game loop
while task.wait() do
    -- Update game state
    GameManager:Update()
end