--!strict
-- Creates HUD Elements based on Design Spec
-- Palette: Primary #33CCFF, HUD_BG #00000088, Text #CCCCCC

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Modules.Config)

local player = Players.LocalPlayer
local screenGui = Instance.new("ScreenGui")
screenGui.Name = "PlatformerHUD"
screenGui.ResetOnSpawn = false
screenGui.Parent = player:WaitForChild("PlayerGui")

local palette = Config.UI.Palette

-- Helper to create frames
local function CreateFrame(parent, name, size, pos, color)
	local frame = Instance.new("Frame")
	frame.Name = name
	frame.Size = UDim2.new(size.X.Scale, size.X.Offset, size.Y.Scale, size.Y.Offset)
	frame.Position = UDim2.new(pos.X.Scale, pos.X.Offset, pos.Y.Scale, pos.Y.Offset)
	frame.BackgroundColor3 = color
	frame.BorderSizePixel = 0
	frame.Parent = parent
	return frame
end

local function CreateLabel(parent, name, text, size, pos, color, align)
	local label = Instance.new("TextLabel")
	label.Name = name
	label.Text = text
	label.Size = UDim2.new(size.X.Scale, size.X.Offset, size.Y.Scale, size.Y.Offset)
	label.Position = UDim2.new(pos.X.Scale, pos.X.Offset, pos.Y.Scale, pos.Y.Offset)
	label.BackgroundTransparency = 1
	label.TextColor3 = color
	label.TextSize = Config.UI.HUDFontSize
	label.Font = Enum.Font["Arial"]
	label.TextXAlignment = align
	label.TextYAlignment = Enum.TextYAlignment.Top
	label.Parent = parent
	return label
end

-- Background Overlay
local bgOverlay = CreateFrame(screenGui, "BGOverlay", UDim2.new(1, 0, 1, 0), UDim2.new(0, 0, 0, 0), palette.HUD_BG)
bgOverlay.BackgroundTransparency = 0.5

-- Top Left: Health / Lives
local healthContainer = CreateFrame(screenGui, "HealthContainer", UDim2.new(0.2, 0, 0.1, 0), UDim2.new(0, 10, 0, 10), palette.Surface)
local healthLabel = CreateLabel(healthContainer, "HealthText", "Lives: 3", UDim2.new(1, 0, 1, 0), UDim2.new(0, 5, 0, 5), palette.Text, Enum.TextXAlignment.Left)

-- Top Right: Score / Coins
local scoreContainer = CreateFrame(screenGui, "ScoreContainer", UDim2.new(0.2, 0, 0.1, 0), UDim2.new(1, -10, 0, 10), palette.Surface)
local scoreLabel = CreateLabel(scoreContainer, "ScoreText", "Coins: 0", UDim2.new(1, 0, 1, 0), UDim2.new(1, -5, 0, 5), palette.Text, Enum.TextXAlignment.Right)

-- Top Center: Level
local levelContainer = CreateFrame(screenGui, "LevelContainer", UDim2.new(0.3, 0, 0.1, 0), UDim2.new(0.35, 0, 0, 10), palette.Primary)
local levelLabel = CreateLabel(levelContainer, "LevelText", "Level 1", UDim2.new(1, 0, 1, 0), UDim2.new(0.5, 0, 0.5, 0), palette.Text, Enum.TextXAlignment.Center)

-- Bottom Center: Actions
local actionContainer = CreateFrame(screenGui, "ActionContainer", UDim2.new(0.3, 0, 0.15, 0), UDim2.new(0.35, 0, 1, -10), palette.HUD_BG)
actionContainer.BackgroundTransparency = 0.5
local actionLabel = CreateLabel(actionContainer, "ActionText", "SPACE to Jump", UDim2.new(1, 0, 1, 0), UDim2.new(0.5, 0, 0.5, 0), palette.TextMuted, Enum.TextXAlignment.Center)

-- Bottom Right: Minimap Placeholder
local minimapContainer = CreateFrame(screenGui, "MinimapContainer", UDim2.new(0.2, 0, 0.2, 0), UDim2.new(1, -10, 1, -10), palette.Surface)
minimapContainer.BackgroundTransparency = 0.5
local minimapLabel = CreateLabel(minimapContainer, "MinimapText", "Map", UDim2.new(1, 0, 1, 0), UDim2.new(0.5, 0, 0.5, 0), palette.Text, Enum.TextXAlignment.Center)

-- Remote Listeners
local Remotes = ReplicatedStorage.Remotes

Remotes.UpdateHUD.OnClientEvent:Connect(function(data)
	if data.Coins then
		scoreLabel.Text = "Coins: " .. tostring(data.Coins)
	end
	if data.Deaths then
		healthLabel.Text = "Lives: " .. tostring(Config.Gameplay.MaxLives - data.Deaths)
	end
end)

print("[HUD] Initialized.")