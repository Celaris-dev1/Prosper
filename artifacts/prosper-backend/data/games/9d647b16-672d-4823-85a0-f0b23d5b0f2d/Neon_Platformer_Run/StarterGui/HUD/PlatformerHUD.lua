--!strict
--[[
	HUD Interface for Neon Platformer Run
	Applies Design Spec Palette and Layout.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Remotes = require(ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("PlatformerEvents"))
local Config = require(ReplicatedStorage:WaitForChild("Modules"):WaitForChild("Config"))

local player = Players.LocalPlayer
local screenGui = Instance.new("ScreenGui")
screenGui.Name = "PlatformerHUD"
screenGui.ResetOnSpawn = false
screenGui.Parent = player:WaitForChild("PlayerGui")

-- Helper to create Label
local function CreateLabel(text: string, size: UDim2, position: UDim2, color: Color3, font: Enum.Font): TextLabel
	local label = Instance.new("TextLabel")
	label.Text = text
	label.Size = size
	label.Position = position
	label.BackgroundTransparency = 1
	label.TextColor3 = color
	label.TextSize = Config.HUD.FontSizeHud
	label.Font = font
	label.TextXAlignment = Enum.TextXAlignment.Left
	label.TextYAlignment = Enum.TextYAlignment.Top
	label.Parent = screenGui
	return label
end

-- Helper to create Frame
local function CreateFrame(size: UDim2, position: UDim2, color: Color3): Frame
	local frame = Instance.new("Frame")
	frame.Size = size
	frame.Position = position
	frame.BackgroundColor3 = color
	frame.BackgroundTransparency = 0.5
	frame.BorderSizePixel = 0
	frame.Parent = screenGui
	return frame
end

-- --- Layout Construction ---

-- Top Left: Health (Lives)
local healthFrame = CreateFrame(UDim2.new(0, 150, 0, 40), Config.HUD.TopLeftOffset, Config.Colors.Surface)
healthFrame.LayoutOrder = 1
local healthLabel = CreateLabel("LIVES: 3", UDim2.new(1, 0, 1, 0), UDim2.new(0, 10, 0, 10), Config.Colors.Success, Config.Fonts.Primary)
healthLabel.Parent = healthFrame

-- Top Center: Level Name
local levelLabel = CreateLabel("NEON RUN", UDim2.new(0, 200, 0, 40), Config.HUD.TopCenterOffset, Config.Colors.Primary, Config.Fonts.Mono)
levelLabel.TextXAlignment = Enum.TextXAlignment.Center
levelLabel.TextYAlignment = Enum.TextYAlignment.Center
levelLabel.TextSize = Config.HUD.FontSizeTitle

-- Top Right: Score
local scoreFrame = CreateFrame(UDim2.new(0, 150, 0, 40), Config.HUD.TopRightOffset, Config.Colors.Surface)
scoreFrame.LayoutOrder = 3
local scoreLabel = CreateLabel("SCORE: 0", UDim2.new(1, 0, 1, 0), UDim2.new(0, 10, 0, 10), Config.Colors.Secondary, Config.Fonts.Primary)
scoreLabel.Parent = scoreFrame

-- Bottom Center: Actions
local actionFrame = CreateFrame(UDim2.new(0, 200, 0, 60), Config.HUD.BottomCenterOffset, Config.Colors.HudBg)
actionFrame.LayoutOrder = 5
local actionLabel = CreateLabel("SPACE: JUMP | SHIFT: DASH", UDim2.new(1, 0, 1, 0), UDim2.new(0, 0, 0, 10), Config.Colors.TextMuted, Config.Fonts.Mono)
actionLabel.TextXAlignment = Enum.TextXAlignment.Center
actionLabel.TextYAlignment = Enum.TextYAlignment.Top
actionLabel.Parent = actionFrame

-- Bottom Right: Minimap Placeholder
local minimapFrame = CreateFrame(UDim2.new(0, 100, 0, 100), Config.HUD.BottomRightOffset, Config.Colors.Surface)
minimapFrame.LayoutOrder = 7
local minimapLabel = CreateLabel("MAP", UDim2.new(1, 0, 1, 0), UDim2.new(0, 0, 0, 10), Config.Colors.Text, Config.Fonts.Mono)
minimapLabel.TextXAlignment = Enum.TextXAlignment.Center
minimapLabel.TextYAlignment = Enum.TextYAlignment.Center
minimapLabel.Parent = minimapFrame

-- --- Dynamic Updates ---

Remotes.UpdateUI.OnClientEvent:Connect(function(data)
	if data.type == "score" then
		scoreLabel.Text = string.format("SCORE: %d", data.value)
	elseif data.type == "lives" then
		healthLabel.Text = string.format("LIVES: %d", data.value)
		if data.value <= 0 then
			healthLabel.TextColor3 = Config.Colors.Danger
		else
			healthLabel.TextColor3 = Config.Colors.Success
		end
	end
end)

print("HUD Initialized")