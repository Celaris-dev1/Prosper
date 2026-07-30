local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")

local function onInputBegan(input)
    if input.KeyCode == Enum.KeyCode.FireServer then
        local event = game.ReplicatedStorage.Remotes.GameEvents:FireServer()
        event:Wait()
    end
end

UserInputService.InputBegan:Connect(onInputBegan)

local function onGameStart()
    local event = game.ReplicatedStorage.Remotes.GameEvents:Wait()
    event:FireClient(game.Players.LocalPlayer)
end

game:GetService("BindableEvent"):Get("GameStarted"):Connect(onGameStart)