--!strict
--[[
	Neon Leap Adventure - HUD Interface
	Implements Design Spec palette and layout.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Remotes = require(ReplicatedStorage.Remotes.PlatformerEvents)
local Config = require(ReplicatedStorage.Modules.Config)

local player = Players.LocalPlayer
local screenGui = Instance.new("ScreenGui")
screenGui.Name = "PlatformerHUD"
screenGui.ResetOnSpawn = false
screenGui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
screenGui.Parent = player:WaitForChild("PlayerGui")

-- Helper to create labels
local function CreateLabel(text: string, position: UDim2, size: UDim2, color: Color3, font: string)
	local label = Instance.new("TextLabel")
	label.Text = text
	label.BackgroundTransparency = 1
	label.TextColor3 = color
	label.Font = Enum.Font[font]
	label.TextSize = Config.UI.SizeHud
	label.Position = position
	label.Size = size
	label.TextXAlignment = Enum.TextXAlignment.Left
	label.TextYAlignment = Enum.TextYAlignment.Top
	label.Parent = screenGui
	return label
end

-- Background Panel
local bgPanel = Instance.new("Frame")
bgPanel.Name = "BG_Panel"
bgPanel.BackgroundColor3 = Config.Colors.HudBg
bgPanel.BackgroundTransparency = Config.UI.HudTransparency
bgPanel.BorderSizePixel = 0
bgPanel.Position = UDim2.new(0, 0, 0, 0)
bgPanel.Size = UDim2.new(1, 0, 1, 0)
bgPanel.Parent = screenGui

-- Top Left: Health (Lives)
local healthLabel = CreateLabel("Lives: " .. tostring(lives), UDim2.new(0.02, 0, 0.02, 0), UDim2.new(0.2, 0, 0.1, 0), Config.Colors.Success, "JetBrains Mono")

-- Top Right: Score (Collectibles)
local scoreLabel = CreateLabel("Score: " .. tostring(collectibles), UDim2.new(0.98, 0, 0.02, 0), UDim2.new(0.2, 0, 0.1, 0), Config.Colors.Primary, "JetBrains Mono")

-- Top Center: Level Timer
local timerLabel = CreateLabel("Time: " .. tostring(math.ceil(timeLeft)), UDim2.new(0.5, 0, 0.02, 0), UDim2.new(0.3, 0, 0.1, 0), Config.Colors.Secondary, "JetBrains Mono")
timerLabel.TextXAlignment = Enum.TextXAlignment.Center

-- Bottom Center: Actions
local actionLabel = CreateLabel("SPACE: Jump | RMB: Dash", UDim2.new(0.5, 0, 0.9, 0), UDim2.new(0.4, 0, 0.1, 0), Config.Colors.TextMuted, "Segoe UI")
actionLabel.TextXAlignment = Enum.TextXAlignment.Center

-- Bottom Right: Minimap Placeholder
local minimap = Instance.new("Frame")
minimap.Name = "Minimap"
minimap.BackgroundColor3 = Config.Colors.Surface
minimap.BackgroundTransparency = 0.3
minimap.Position = UDim2.new(0.9, -100, 0.9, -100)
minimap.Size = UDim2.new(0, 100, 0, 100)
minimap.BorderSizePixel = 0
minimap.Parent = screenGui

-- Update Functions
local function UpdateUI()
	healthLabel.Text = "Lives: " .. tostring(lives)
	scoreLabel.Text = "Score: " .. tostring(collectibles)
	timerLabel.Text = "Time: " .. tostring(math.ceil(timeLeft))
end

-- Initial Values
lives = player:GetAttribute("Lives") or 3
collectibles = player:GetAttribute("Collectibles") or 0

-- Listen for Attribute Changes
player:GetAttributeChangedSignal("Lives"):Connect(UpdateUI)
player:GetAttributeChangedSignal("Collectibles"):Connect(UpdateUI)

-- Remote Listeners
Remotes.UpdateTimer.OnClientEvent:Connect(function(t)
	timeLeft = t
	UpdateUI()
end)

Remotes.PlayerDied.OnClientEvent:Connect(function(l)
	lives = l
	UpdateUI()
end)

print("HUD Initialized.")