local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local function onGameStart(player)
    local event = game.ReplicatedStorage.Remotes.GameEvents:Wait()
    event:FireClient(player)
end

local function onPlayerJoin(player)
    local event = game.ReplicatedStorage.Remotes.GameEvents:Wait()
    event:FireClient(player)
end

local function onPlayerLeave(player)
    local event = game.ReplicatedStorage.Remotes.GameEvents:Wait()
    event:FireClient(player)
end

game.Players.PlayerAdded:Connect(onPlayerJoin)
game.Players.PlayerRemoving:Connect(onPlayerLeave)
game:GetService("BindableEvent"):Get("GameStarted"):Connect(onGameStart)