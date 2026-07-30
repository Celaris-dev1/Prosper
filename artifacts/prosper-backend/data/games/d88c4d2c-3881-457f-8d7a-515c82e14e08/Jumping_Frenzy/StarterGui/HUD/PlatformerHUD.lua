--!strict
--[[
	PlatformerHUD.lua
	Manages the Heads-Up Display based on Design Spec.
]]

local Players = game:GetService("Players")
local Config = require(game.ReplicatedStorage.Modules.Config)

local HUD = {}

local function CreateScreenGui(parent: Instance): ScreenGui
	local gui = Instance.new("ScreenGui")
	gui.Name = "PlatformerHUD"
	gui.ResetOnSpawn = false
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.Parent = parent
	return gui
end

local function CreateTextLabel(text: string, position: UDim2, size: UDim2, font: string, color: Color3): TextLabel
	local label = Instance.new("TextLabel")
	label.Text = text
	label.Size = size
	label.Position = position
	label.Font = Enum.Font[font]
	label.TextColor3 = color
	label.TextSize = 18
	label.BackgroundTransparency = 1
	label.Parent = parent
	return label
end

local function CreateButton(label: string, position: UDim2, size: UDim2, color: Color3): TextButton
	local btn = Instance.new("TextButton")
	btn.Text = label
	btn.Size = size
	btn.Position = position
	btn.BackgroundColor3 = color
	btn.TextColor3 = Config.ColorPalette.HudText
	btn.Font = Enum.Font.Semibold
	btn.TextSize = 18
	btn.Parent = parent
	return btn
end

function HUD.Create(player: Player)
	local screenGui = CreateScreenGui(player:WaitForChild("PlayerGui"))
	
	-- Top Left: Health
	CreateTextLabel("Lives: " .. tostring(Config.MaxLives), 
		UDim2.new(0.02, 0, 0.02, 0), 
		UDim2.new(0.2, 0, 0.1, 0), 
		"Segoe UI", 
		Config.ColorPalette.Success, 
		screenGui)
	
	-- Top Center: Level
	CreateTextLabel("Level 1", 
		UDim2.new(0.5, 0, 0.02, 0), 
		UDim2.new(0.3, 0, 0.1, 0), 
		"Segoe UI", 
		Config.ColorPalette.Primary, 
		screenGui)
	
	-- Top Right: Score
	CreateTextLabel("Score: 0", 
		UDim2.new(0.98, 0, 0.02, 0), 
		UDim2.new(0.2, 0, 0.1, 0), 
		"Segoe UI", 
		Config.ColorPalette.Secondary, 
		screenGui)
	
	-- Bottom Center: Actions
	CreateButton("JUMP", 
		UDim2.new(0.5, -50, 0.9, 0), 
		UDim2.new(0.2, 0, 0.1, 0), 
		Config.ColorPalette.Primary, 
		screenGui)
		
	CreateButton("DASH", 
		UDim2.new(0.5, 50, 0.9, 0), 
		UDim2.new(0.2, 0, 0.1, 0), 
		Config.ColorPalette.Secondary, 
		screenGui)
	
	-- Bottom Right: Minimap Placeholder
	local minimap = Instance.new("Frame")
	minimap.Name = "Minimap"
	minimap.Size = UDim2.new(0.2, 0, 0.2, 0)
	minimap.Position = UDim2.new(0.8, 0, 0.8, 0)
	minimap.BackgroundColor3 = Config.ColorPalette.HudBg
	minimap.BackgroundTransparency = 0.5
	minimap.BorderSizePixel = 0
	minimap.Parent = screenGui
	
	local mmBorder = Instance.new("Frame")
	mmBorder.Size = UDim2.new(1, 0, 1, 0)
	mmBorder.BorderSizePixel = 2
	mmBorder.BorderColor3 = Config.ColorPalette.Primary
	mmBorder.BackgroundTransparency = 1
	mmBorder.Parent = minimap
	
	-- Background Overlay for readability
	local bgOverlay = Instance.new("Frame")
	bgOverlay.Size = UDim2.new(1, 0, 1, 0)
	bgOverlay.BackgroundColor3 = Config.ColorPalette.HudBg
	bgOverlay.BackgroundTransparency = 0.8
	bgOverlay.Parent = screenGui
	
	-- Title
	CreateTextLabel("Jumping Frenzy", 
		UDim2.new(0.5, 0, 0.05, 0), 
		UDim2.new(0.5, 0, 0.1, 0), 
		"Segoe UI", 
		Config.ColorPalette.Text, 
		screenGui)
end

return HUD