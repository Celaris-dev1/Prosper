--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GameEvents = require(ReplicatedStorage.Remotes.GameEvents)
local Config = require(ReplicatedStorage.Modules.Config)

local screenGui = game:GetService("StarterGui"):FindFirstChild("ArenaHUD")
if not screenGui then return end

-- Design Spec Colors
local SURFACE_COLOR = Color3.fromRGB(42, 45, 52)
local TEXT_COLOR = Color3.fromRGB(255, 255, 255)
local TEXT_MUTED = Color3.fromRGB(122, 132, 143)
local HUD_BG = Color3.fromRGB(0, 0, 0)
local HUD_ALPHA = 0.53

-- Create Leaderboard Panel
local panel = Instance.new("Frame")
panel.Name = "LeaderboardPanel"
panel.Size = UDim2.new(0, 250, 0, 300)
panel.Position = UDim2.new(1, -270, 0, 20) -- Top Right
panel.BackgroundColor3 = SURFACE_COLOR
panel.BackgroundTransparency = 0.1
panel.BorderSizePixel = 0
panel.Parent = screenGui

-- Header
local header = Instance.new("TextLabel")
header.Name = "Header"
header.Size = UDim2.new(1, 0, 0, 40)
header.BackgroundTransparency = 1
header.Text = "TOP PLAYERS"
header.TextColor3 = HUD_TEXT_COLOR
header.TextSize = 24
header.Font = Enum.Font.ArialBold
header.Parent = panel

-- Scrollable Area
local scroll = Instance.new("ScrollingFrame")
scroll.Name = "List"
scroll.Size = UDim2.new(1, -20, 1, -60)
scroll.Position = UDim2.new(0, 10, 0, 50)
scroll.BackgroundTransparency = 1
scroll.CanvasSize = UDim2.new(0, 0, 0, 0)
scroll.ScrollBarThickness = 4
scroll.Parent = panel

-- Function to update list
local function updateLeaderboard()
	scroll:ClearChildren()
	
	-- Simulate fetching data (In production use RemoteFunction)
	-- For scaffold, we show placeholder
	local placeholder = Instance.new("TextLabel")
	placeholder.Size = UDim2.new(1, 0, 0, 30)
	placeholder.BackgroundTransparency = 1
	placeholder.Text = "Loading Scores..."
	placeholder.TextColor3 = TEXT_MUTED
	placeholder.TextSize = 16
	placeholder.Font = Enum.Font.Arial
	placeholder.Parent = scroll
	
	-- Mock Data
	for i = 1, 5 do
		local row = Instance.new("TextLabel")
		row.Size = UDim2.new(1, 0, 0, 30)
		row.BackgroundTransparency = 1
		row.Text = "Player " .. i .. ": " .. tostring(i * 1000)
		row.TextColor3 = TEXT_COLOR
		row.TextSize = 16
		row.Font = Enum.Font.Arial
		row.Parent = scroll
	end
end

updateLeaderboard()
```