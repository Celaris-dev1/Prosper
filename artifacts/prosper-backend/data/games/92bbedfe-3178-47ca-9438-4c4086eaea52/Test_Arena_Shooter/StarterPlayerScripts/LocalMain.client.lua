--!strict
local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GameEvents = require(ReplicatedStorage.Remotes.GameEvents)
local Config = require(ReplicatedStorage.Modules.Config)

local player = Players.LocalPlayer
local character = player.Character or player.CharacterAdded:Wait()
local camera = workspace.CurrentCamera

-- Create Root ScreenGui
local screenGui = Instance.new("ScreenGui")
screenGui.Name = "ArenaHUD"
screenGui.ResetOnSpawn = true
screenGui.Parent = game:GetService("StarterGui")

-- Connect Events
GameEvents.RoundStarted.OnClientEvent:Connect(function(wave)
	print("Wave Started: " .. tostring(wave))
end)

GameEvents.ScoreUpdate.OnClientEvent:Connect(function(name, score)
	print(name .. " Score: " .. tostring(score))
end)

GameEvents.GameOver.OnClientEvent:Connect(function(finalScore)
	print("Game Over! Score: " .. tostring(finalScore))
end)

-- Input Handling
local firing = false
local lastFireTime = 0

UserInputService.InputBegan:Connect(function(input, gameProcessed)
	if gameProcessed then return end
	
	if input.KeyCode == Enum.KeyCode.MouseButton1 then
		firing = true
	end
end)

UserInputService.InputEnded:Connect(function(input, gameProcessed)
	if input.KeyCode == Enum.KeyCode.MouseButton1 then
		firing = false
	end
end)

-- Shooting Logic
RunService.RenderStepped:Connect(function()
	if firing and not firing then return end -- Simplified debounce
	
	local currentTime = tick()
	if firing and currentTime - lastFireTime >= Config.WEAPON_COOLDOWN then
		lastFireTime = currentTime
		
		-- Fire weapon locally (visuals)
		-- Server validation happens via RemoteEvent in production
		-- For this scaffold, we assume client predicts
	end
end)

print("Client Initialized")