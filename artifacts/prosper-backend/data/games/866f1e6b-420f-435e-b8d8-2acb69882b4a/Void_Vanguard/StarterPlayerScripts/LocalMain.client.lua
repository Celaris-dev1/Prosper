local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local LocalPlayer = Players.LocalPlayer

local GameEvents = ReplicatedStorage:FindFirstChild("GameEvents")
local Config = require(ReplicatedStorage:FindFirstChild("Modules"):FindFirstChild("Config"))

local Camera = workspace.CurrentCamera

-- Input Handling
local mouse = {
	X = 0,
	Y = 0
}

UserInputService.InputChanged:Connect(function(input)
	if input.UserInputType == Enum.UserInputType.MouseMovement then
		mouse.X = input.Position.X
		mouse.Y = input.Position.Y
	end
end)

-- Camera Setup
Camera.FieldOfView = 75
Camera.CameraType = Enum.CameraType.Scriptable

-- Event Listeners
if GameEvents then
	GameEvents.RoundStarted.OnClientEvent:Connect(function(wave)
		print("Wave Started: " .. wave)
	end)
	
	GameEvents.RoundEnded.OnClientEvent:Connect(function(success, score)
		print("Round Ended. Success: " .. tostring(success) .. ", Score: " .. score)
	end)
	
	GameEvents.LeaderboardUpdated.OnClientEvent:Connect(function(data)
		print("Leaderboard Updated")
	end)
end

-- Main Loop
while true do
	task.wait(1)
	-- Heartbeat logic
end