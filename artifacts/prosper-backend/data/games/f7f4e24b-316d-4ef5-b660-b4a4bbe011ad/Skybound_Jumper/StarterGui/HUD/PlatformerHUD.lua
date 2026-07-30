--[=[
	@class PlatformerHUD
	Constructs the Heads-Up Display using the Design Spec Palette.
]=]

local Players = game:GetService("Players")
local StarterGui = game:GetService("StarterGui")
local LocalPlayer = Players.LocalPlayer

local Palette = {
	Primary = Color3.fromHex("#87CEEB"),
	Secondary = Color3.fromHex("#6495ED"),
	Background = Color3.fromHex("#ADD8E6"),
	Surface = Color3.fromHex("#FFFFFF"),
	Text = Color3.fromHex("#2C2C2C"),
	TextMuted = Color3.fromHex("#666666"),
	Danger = Color3.fromHex("#FF2244"),
	Success = Color3.fromHex("#32CD32"),
	HudBg = Color3.fromHex("#FFFFFF99"),
	HudText = Color3.fromHex("#1A1A1A"),
}

local function CreateButton(text: string, position: UDim2, size: UDim2)
	local btn = Instance.new("TextButton")
	btn.Text = text
	btn.BackgroundTransparency = 1
	btn.TextColor3 = Palette.HudText
	btn.Font = Enum.Font.Arial
	btn.TextSize = 18
	btn.Size = size
	btn.Position = position
	btn.Parent = StarterGui
	return btn
end

local function CreateLabel(text: string, position: UDim2, size: UDim2, align: Enum.HorizontalAlignment)
	local lbl = Instance.new("TextLabel")
	lbl.Text = text
	lbl.BackgroundTransparency = 1
	lbl.TextColor3 = Palette.HudText
	lbl.Font = Enum.Font.Arial
	lbl.TextSize = 18
	lbl.Size = size
	lbl.Position = position
	lbl.TextXAlignment = align
	lbl.Parent = StarterGui
	return lbl
end

local function CreateContainer(title: string, position: UDim2, size: UDim2)
	local frame = Instance.new("Frame")
	frame.BackgroundColor3 = Palette.HudBg
	frame.BorderSizePixel = 2
	frame.BorderColor3 = Palette.Primary
	frame.Size = size
	frame.Position = position
	frame.Parent = StarterGui
	return frame
end

local function InitHUD()
	local screenGui = Instance.new("ScreenGui")
	screenGui.Name = "SkyboundHUD"
	screenGui.ResetOnSpawn = false
	screenGui.Parent = LocalPlayer:WaitForChild("PlayerGui")

	-- Top Left: Health / Lives
	local livesContainer = CreateContainer("Lives", UDim2.new(0.02, 0, 0.02, 0), UDim2.new(0.2, 0, 0.1, 0))
	local livesLabel = CreateLabel("❤️ 3", UDim2.new(0, 10, 0, 5), UDim2.new(1, -20, 1, -10), Enum.HorizontalAlignment.Left)
	livesLabel.Parent = livesContainer

	-- Top Center: Level / Timer
	local timerContainer = CreateContainer("Timer", UDim2.new(0.4, 0, 0.02, 0), UDim2.new(0.2, 0, 0.1, 0))
	local timerLabel = CreateLabel("00:00", UDim2.new(0.5, 0, 0, 5), UDim2.new(1, -20, 1, -10), Enum.HorizontalAlignment.Center)
	timerLabel.Parent = timerContainer

	-- Top Right: Score / Collectibles
	local scoreContainer = CreateContainer("Score", UDim2.new(0.8, 0, 0.02, 0), UDim2.new(0.2, 0, 0.1, 0))
	local scoreLabel = CreateLabel("⭐ 0", UDim2.new(0.5, 0, 0, 5), UDim2.new(1, -20, 1, -10), Enum.HorizontalAlignment.Right)
	scoreLabel.Parent = scoreContainer

	-- Bottom Center: Actions
	local actionContainer = CreateContainer("Actions", UDim2.new(0.3, 0, 0.8, 0), UDim2.new(0.4, 0, 0.15, 0))
	actionContainer.AnchorPoint = Vector2.new(0.5, 1)
	actionContainer.Position = UDim2.new(0.5, 0, 0.8, 0)
	
	local actionPrompt = CreateLabel("[SPACE] Jump | [SHIFT] Dash", UDim2.new(0.5, 0, 0.5, 0), UDim2.new(1, -20, 1, -10), Enum.HorizontalAlignment.Center)
	actionPrompt.Parent = actionContainer

	-- Bottom Right: Minimap Placeholder
	local minimapContainer = CreateContainer("Minimap", UDim2.new(0.8, 0, 0.8, 0), UDim2.new(0.2, 0, 0.2, 0))
	minimapContainer.AnchorPoint = Vector2.new(1, 1)
	minimapContainer.Position = UDim2.new(0.8, 0, 0.8, 0)
	
	local mapLabel = CreateLabel("Map", UDim2.new(0.5, 0, 0.5, 0), UDim2.new(1, -20, 1, -10), Enum.HorizontalAlignment.Center)
	mapLabel.Parent = minimapContainer

	-- Style adjustments
	for _, child in ipairs(screenGui:GetChildren()) do
		if child:IsA("Frame") or child:IsA("TextLabel") or child:IsA("TextButton") then
			child.CornerRadius = UDim.new(0, 8)
		end
	end
end

InitHUD()