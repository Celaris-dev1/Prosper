--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Modules.Config)

local player = Players.LocalPlayer
local character = player.Character or player.CharacterAdded:Wait()
local humanoid = character:WaitForChild("Humanoid")

local screenGui = game:GetService("StarterGui"):FindFirstChild("ArenaHUD")
if not screenGui then return end

-- Design Spec Colors
local PRIMARY_COLOR = Color3.fromRGB(0, 153, 204)
local DANGER_COLOR = Color3.fromRGB(255, 55, 55)
local SUCCESS_COLOR = Color3.fromRGB(51, 204, 51)
local HUD_BG = Color3.fromRGB(0, 0, 0)
local HUD_ALPHA = 0.53

-- Create Health Bar Container
local healthContainer = Instance.new("Frame")
healthContainer.Name = "HealthBar"
healthContainer.Size = UDim2.new(0, 200, 0, 30)
healthContainer.Position = UDim2.new(0, 20, 0, 20) -- Top Left
healthContainer.BackgroundColor3 = HUD_BG
healthContainer.BackgroundTransparency = 1 - HUD_ALPHA
healthContainer.BorderSizePixel = 0
healthContainer.Parent = screenGui

-- Background Fill
local bgFill = Instance.new("Frame")
bgFill.Name = "Background"
bgFill.Size = UDim2.new(1, 0, 1, 0)
bgFill.BackgroundColor3 = DANGER_COLOR
bgFill.BorderSizePixel = 0
bgFill.Parent = healthContainer

-- Current Health Fill
local healthFill = Instance.new("Frame")
healthFill.Name = "Fill"
healthFill.Size = UDim2.new(1, 0, 1, 0)
healthFill.BackgroundColor3 = SUCCESS_COLOR
healthFill.BorderSizePixel = 0
healthFill.Parent = healthContainer

-- Label
local label = Instance.new("TextLabel")
label.Name = "Label"
label.Size = UDim2.new(1, 0, 1, 0)
label.BackgroundTransparency = 1
label.Text = "HP"
label.TextColor3 = Color3.fromRGB(255, 255, 255)
label.TextSize = Config.HUD_FONT_SIZE
label.Font = Enum.Font.Arial
label.Parent = healthContainer

-- Update Loop
humanoid.HealthChanged:Connect(function(current, max)
	if max <= 0 then return end
	
	local percent = math.clamp(current / max, 0, 1)
	healthFill.Size = UDim2.new(percent, 0, 1, 0)
	
	if percent < 0.3 then
		healthFill.BackgroundColor3 = DANGER_COLOR
	elseif percent < 0.6 then
		healthFill.BackgroundColor3 = PRIMARY_COLOR
	else
		healthFill.BackgroundColor3 = SUCCESS_COLOR
	end
end)