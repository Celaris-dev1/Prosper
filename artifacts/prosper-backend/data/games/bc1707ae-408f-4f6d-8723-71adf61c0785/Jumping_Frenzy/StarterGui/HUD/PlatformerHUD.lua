--!strict
--[[
	HUD Interface Implementation
	Applies Design Spec Palette and Layout
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Modules.Config)

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")

-- Create ScreenGui
local screenGui = Instance.new("ScreenGui")
screenGui.Name = "PlatformerHUD"
screenGui.ResetOnSpawn = false
screenGui.Parent = playerGui

-- Helper to create Label
local function CreateLabel(text, size, pos, parent, color, font)
	local label = Instance.new("TextLabel")
	label.Text = text
	label.Size = size
	label.Position = pos
	label.BackgroundTransparency = 1
	label.TextColor3 = color
	label.TextSize = Config.FontSizes.Hud
	label.Font = Enum.Font[font]
	label.Parent = parent
	return label
end

-- Helper to create Frame
local function CreateFrame(size, pos, parent, color)
	local frame = Instance.new("Frame")
	frame.Size = size
	frame.Position = pos
	frame.BackgroundColor3 = color
	frame.BorderSizePixel = 0
	frame.Parent = parent
	return frame
end

-- --- Layout Construction ---

-- Top Bar Container
local topBar = CreateFrame(UDim2.new(1, 0, 0, 60), UDim2.new(0, 0, 0, 0), screenGui, Config.Colors.HudBg)

-- Top Left: Lives
local livesContainer = CreateFrame(UDim2.new(0, 150, 0, 40), UDim2.new(0, 10, 0, 10), topBar, Config.Colors.Surface)
livesContainer.CornerRadius = UDim.new(0, 5)
local livesLabel = CreateLabel("LIVES: 3", UDim2.new(1, 0, 1, 0), UDim2.new(0, 5, 0, 5), livesContainer, Config.Colors.Text, Config.Fonts.Primary)

-- Top Center: Level
local levelLabel = CreateLabel("LEVEL 1", UDim2.new(0, 200, 0, 40), UDim2.new(0.5, -100, 0, 10), topBar, Config.Colors.Primary, Config.Fonts.Primary)
levelLabel.TextSize = Config.FontSizes.Title

-- Top Right: Score
local scoreContainer = CreateFrame(UDim2.new(0, 150, 0, 40), UDim2.new(1, -160, 0, 10), topBar, Config.Colors.Surface)
scoreContainer.CornerRadius = UDim.new(0, 5)
local scoreLabel = CreateLabel("SCORE: 0", UDim2.new(1, 0, 1, 0), UDim2.new(0, 5, 0, 5), scoreContainer, Config.Colors.Text, Config.Fonts.Primary)

-- Bottom Center: Actions
local actionContainer = CreateFrame(UDim2.new(0, 300, 0, 60), UDim2.new(0.5, -150, 1, -70), screenGui, Config.Colors.HudBg)
actionContainer.CornerRadius = UDim.new(0, 10)
local actionLabel = CreateLabel("JUMP: SPACE | DASH: SHIFT", UDim2.new(1, 0, 1, 0), UDim2.new(0, 10, 0, 10), actionContainer, Config.Colors.TextMuted, Config.Fonts.Mono)

-- Bottom Right: Minimap Placeholder
local minimapContainer = CreateFrame(UDim2.new(0, 150, 0, 150), UDim2.new(1, -160, 1, -160), screenGui, Config.Colors.HudBg)
minimapContainer.CornerRadius = UDim.new(0, 10)
local minimapLabel = CreateLabel("MAP", UDim2.new(1, 0, 1, 0), UDim2.new(0, 5, 0, 5), minimapContainer, Config.Colors.Text, Config.Fonts.Primary)

-- Update Loop (Mock DataSync)
while true do
	task.wait(1)
	-- In a real game, sync these values from Server via Remote
	-- scoreLabel.Text = "SCORE: " .. tostring(currentScore)
end