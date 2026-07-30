--[=[
	@module PlatformerHUD
	Constructs the Neon-themed HUD based on Design Spec.
]=]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Modules.Config)
local PlatformerEvents = require(ReplicatedStorage.Remotes.PlatformerEvents)

local player = Players.LocalPlayer
local screenGui = Instance.new("ScreenGui")
screenGui.Name = "PlatformerHUD"
screenGui.ResetOnSpawn = false
screenGui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
screenGui.Parent = player:WaitForChild("PlayerGui")

-- Helper to create styled label
local function CreateLabel(parent: Instance, text: string, xScale: number, yScale: number, sizeX: number, sizeY: number, font: string, fontSize: number, textColor: Color3, bgTransparency: number?): TextLabel
	local label = Instance.new("TextLabel")
	label.Text = text
	label.Size = UDim2.new(sizeX, 0, sizeY, 0)
	label.Position = UDim2.new(xScale, 0, yScale, 0)
	label.Font = Enum.Font[font]
	label.TextSize = fontSize
	label.TextColor3 = textColor
	label.BackgroundTransparency = bgTransparency or 1
	label.TextStrokeTransparency = 0
	label.Parent = parent
	return label
end

-- Background Panel
local bgPanel = Instance.new("Frame")
bgPanel.Name = "BG_Panel"
bgPanel.Size = UDim2.new(1, 0, 1, 0)
bgPanel.BackgroundColor3 = Config.UI.HudBg
bgPanel.BackgroundTransparency = 0.5
bgPanel.BorderSizePixel = 0
bgPanel.Parent = screenGui

-- Top Left: Health / Lives
local healthLabel = CreateLabel(screenGui, "Lives: 3", 0.02, 0.02, 0.2, 0.05, "Arial", Config.UI.FontSizeHud, Config.UI.Success, 1)

-- Top Right: Score
local scoreLabel = CreateLabel(screenGui, "Score: 0", 0.98, 0.02, 0.2, 0.05, "JetBrains Mono", Config.UI.FontSizeHud, Config.UI.Primary, 1)

-- Top Center: Level
local levelLabel = CreateLabel(screenGui, "Level: 1", 0.5, 0.02, 0.2, 0.05, "Arial", Config.UI.FontSizeTitle, Config.UI.Secondary, 1)
levelLabel.AnchorPoint = Vector2.new(0.5, 0)
levelLabel.Position = UDim2.new(0.5, 0, 0.02, 0)

-- Bottom Center: Actions
local actionPrompt = CreateLabel(screenGui, "[SPACE] Jump | [SHIFT] Dash", 0.5, 0.9, 0.4, 0.05, "Arial", Config.UI.FontSizeHud, Config.UI.TextMuted, 1)
actionPrompt.AnchorPoint = Vector2.new(0.5, 1)
actionPrompt.Position = UDim2.new(0.5, 0, 0.9, 0)

-- Bottom Right: Minimap Placeholder
local minimap = Instance.new("Frame")
minimap.Name = "Minimap"
minimap.Size = UDim2.new(0.2, 0, 0.2, 0)
minimap.Position = UDim2.new(0.8, 0, 0.8, 0)
minimap.BackgroundColor3 = Config.UI.Surface
minimap.BorderSizePixel = 0
minimap.Parent = screenGui

-- Border for Minimap
local border = Instance.new("Frame")
border.Size = UDim2.new(1, 0, 1, 0)
border.BackgroundColor3 = Config.UI.Primary
border.BackgroundTransparency = 0.5
border.BorderSizePixel = 0
border.Parent = minimap

-- Subscribe to events
PlatformerEvents.Get("UpdateScore").OnClientEvent:Connect(function(score)
	scoreLabel.Text = "Score: " .. tostring(score)
end)

PlatformerEvents.Get("LevelUp").OnClientEvent:Connect(function(level)
	levelLabel.Text = "Level: " .. tostring(level)
end)

-- Dynamic update loop for lives/death could be added here