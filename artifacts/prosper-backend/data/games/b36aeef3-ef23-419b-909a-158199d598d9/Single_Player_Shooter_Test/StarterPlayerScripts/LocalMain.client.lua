--[=[
	@module LocalMain
	@description Client init, input handling, camera setup.
]=]

local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local StarterGui = game:GetService("StarterGui")
local Remotes = require(ReplicatedStorage.Remotes.GameEvents)
local Config = require(ReplicatedStorage.Modules.Config)

local player = Players.LocalPlayer
local camera = workspace.CurrentCamera
local character = player.Character or player.CharacterAdded:Wait()
local humanoid = character:WaitForChild("Humanoid")

-- UI References (Created dynamically to ensure spec compliance)
local screenGui = Instance.new("ScreenGui")
screenGui.Name = "ShooterHUD"
screenGui.ResetOnSpawn = false
screenGui.Parent = StarterGui

-- Score/Wave UI (Top Right/Center)
local scoreFrame = Instance.new("Frame")
scoreFrame.Name = "ScoreFrame"
scoreFrame.Size = UDim2.new(0, 200, 0, 50)
scoreFrame.Position = UDim2.new(1, -210, 0, 10)
scoreFrame.BackgroundColor3 = Config.UI.HUDBackground
scoreFrame.BorderSizePixel = 0
scoreFrame.Parent = screenGui

local scoreLabel = Instance.new("TextLabel")
scoreLabel.Name = "ScoreLabel"
scoreLabel.Size = UDim2.new(1, 0, 1, 0)
scoreLabel.BackgroundTransparency = 1
scoreLabel.Text = "Score: 0"
scoreLabel.TextColor3 = Config.UI.HUDText
scoreLabel.TextSize = Config.UI.FontSizeHud
scoreLabel.Font = Config.UI.Font
scoreLabel.Parent = scoreFrame

local waveLabel = Instance.new("TextLabel")
waveLabel.Name = "WaveLabel"
waveLabel.Size = UDim2.new(1, 0, 1, 0)
waveLabel.BackgroundTransparency = 1
waveLabel.Text = "Wave: 1"
waveLabel.TextColor3 = Config.UI.HUDText
waveLabel.TextSize = Config.UI.FontSizeHud
waveLabel.Font = Config.UI.Font
waveLabel.Parent = scoreFrame

-- Crosshair (Center)
local crosshair = Instance.new("Frame")
crosshair.Name = "Crosshair"
crosshair.Size = UDim2.new(0, 20, 0, 20)
crosshair.Position = UDim2.new(0.5, -10, 0.5, -10)
crosshair.BackgroundColor3 = Config.UI.PrimaryColor
crosshair.Visible = true
crosshair.Parent = screenGui

-- Input Handling
local isShooting = false

UserInputService.InputBegan:Connect(function(input, processed)
	if processed then return end
	
	if input.UserInputType == Enum.UserInputType.MouseButton1 then
		isShooting = true
	elseif input.UserInputType == Enum.UserInputType.Keyboard and input.KeyCode == Enum.KeyCode.R then
		-- Reload logic placeholder
	end
end)

UserInputService.InputEnded:Connect(function(input, processed)
	if processed then return end
	
	if input.UserInputType == Enum.UserInputType.MouseButton1 then
		isShooting = false
	end
end)

RunService.RenderStepped:Connect(function()
	if isShooting then
		Remotes.Shoot:FireServer(camera.CFrame.Position, camera.CFrame.LookVector)
		crosshair.Size = UDim2.new(0, 25, 0, 25)
		crosshair.BackgroundColor3 = Config.UI.SecondaryColor
	else
		crosshair.Size = UDim2.new(0, 20, 0, 20)
		crosshair.BackgroundColor3 = Config.UI.PrimaryColor
	end
end)

-- Listen for UI Updates
Remotes.UpdateUI.OnClientEvent:Connect(function(data)
	scoreLabel.Text = "Score: " .. tostring(data.Score)
	waveLabel.Text = "Wave: " .. tostring(data.WaveReached)
end)

Remotes.GameStart.OnClientEvent:Connect(function()
	print("Game Started")
end)

Remotes.GameEnd.OnClientEvent:Connect(function()
	print("Game Over")
end)

-- Initial Data Load
local initialData = Remotes.GetPlayerData:InvokeServer()
scoreLabel.Text = "Score: " .. tostring(initialData.Score)
waveLabel.Text = "Wave: " .. tostring(initialData.WaveReached)

print("Client Initialized")