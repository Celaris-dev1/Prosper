--[[
	PlatformerHUD.lua
	Constructs the HUD using Design Spec Palette and Layout.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage:FindFirstChild("Modules"):FindFirstChild("Config"))

local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")

-- Design Spec Colors
local cPrimary = Config.Colors.Primary
local cSecondary = Config.Colors.Secondary
local cSurface = Config.Colors.Surface
local cHudBg = Config.Colors.HudBg
local cHudText = Config.Colors.HudText
local cDanger = Config.Colors.Danger
local cSuccess = Config.Colors.Success

-- Helper to create Label
local function CreateLabel(text, size, pos, parent, font, align)
	local label = Instance.new("TextLabel")
	label.Text = text
	label.Size = size
	label.Position = pos
	label.BackgroundTransparency = 1
	label.TextColor3 = cHudText
	label.Font = font
	label.TextSize = 18
	label.TextXAlignment = align
	label.Parent = parent
	return label
end

-- Helper to create Frame
local function CreateFrame(size, pos, parent, bgTransparency, borderColor)
	local frame = Instance.new("Frame")
	frame.Size = size
	frame.Position = pos
	frame.BackgroundColor3 = cSurface
	frame.BackgroundTransparency = bgTransparency
	frame.BorderSizePixel = 0
	frame.Parent = parent
	return frame
end

-- Main ScreenGui
local screenGui = Instance.new("ScreenGui")
screenGui.Name = "PlatformerHUD"
screenGui.ResetOnSpawn = false
screenGui.Parent = playerGui

-- Top Bar Container
local topBar = CreateFrame(UDim2.new(1, 0, 0, 60), UDim2.new(0, 0, 0, 0), screenGui, 0.4, Color3.new(1,1,1))
topBar.BackgroundTransparency = 0.6
topBar.BackgroundColor3 = cHudBg

-- Top Left: Health
local healthLabel = CreateLabel("Lives: 3", UDim2.new(0, 150, 0, 30), UDim2.new(0, 10, 0, 10), topBar, Enum.Font.Arial, Enum.TextXAlignment.Left)
healthLabel.TextColor3 = cDanger

-- Top Center: Level
local levelLabel = CreateLabel("Level: 1", UDim2.new(0, 150, 0, 30), UDim2.new(0.5, -75, 0, 10), topBar, Enum.Font.ArialBold, Enum.TextXAlignment.Center)
levelLabel.TextColor3 = cPrimary

-- Top Right: Score
local scoreLabel = CreateLabel("Coins: 0", UDim2.new(0, 150, 0, 30), UDim2.new(1, -160, 0, 10), topBar, Enum.Font.Arial, Enum.TextXAlignment.Right)
scoreLabel.TextColor3 = cSecondary

-- Bottom Center: Actions
local actionContainer = CreateFrame(UDim2.new(0, 200, 0, 50), UDim2.new(0.5, -100, 1, -70), screenGui, 0.4, Color3.new(1,1,1))
actionContainer.BackgroundTransparency = 0.6
actionContainer.BackgroundColor3 = cHudBg

local actionLabel = CreateLabel("SPACE: Jump | SHIFT: Dash", UDim2.new(1, 0, 0, 30), UDim2.new(0, 0, 0, 10), actionContainer, Enum.Font.Arial, Enum.TextXAlignment.Center)
actionLabel.TextColor3 = cHudText

-- Bottom Right: Minimap Placeholder
local minimapContainer = CreateFrame(UDim2.new(0, 150, 0, 150), UDim2.new(1, -160, 1, -160), screenGui, 0.4, Color3.new(1,1,1))
minimapContainer.BackgroundTransparency = 0.6
minimapContainer.BackgroundColor3 = cHudBg

local minimapLabel = CreateLabel("Map", UDim2.new(1, 0, 1, 0), UDim2.new(0, 0, 0, 0), minimapContainer, Enum.Font.Arial, Enum.TextXAlignment.Center)
minimapLabel.TextColor3 = cHudText

-- Update Loop (Simulated Data Updates)
while true do
	task.wait(1)
	-- In a real game, update labels based on server events
	-- Example: scoreLabel.Text = "Coins: " .. currentCoins
end