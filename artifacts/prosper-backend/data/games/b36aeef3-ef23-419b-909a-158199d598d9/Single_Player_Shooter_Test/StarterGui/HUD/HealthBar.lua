--[=[
	@module HealthBar
	@description Health bar, wave counter, score UI (Top Left).
]=]

local Players = game:GetService("Players")
local StarterGui = game:GetService("StarterGui")
local Config = require(script.Parent.Parent.Parent.ReplicatedStorage.Modules.Config)

local player = Players.LocalPlayer
local character = player.Character or player.CharacterAdded:Wait()
local humanoid = character:WaitForChild("Humanoid")

local screenGui = StarterGui:WaitForChild("ShooterHUD")

local healthContainer = Instance.new("Frame")
healthContainer.Name = "HealthContainer"
healthContainer.Size = UDim2.new(0, 200, 0, 30)
healthContainer.Position = UDim2.new(0, 10, 0, 10)
healthContainer.BackgroundColor3 = Config.UI.SurfaceColor
healthContainer.BorderSizePixel = 0
healthContainer.Parent = screenGui

local healthBg = Instance.new("Frame")
healthBg.Name = "HealthBg"
healthBg.Size = UDim2.new(1, -10, 1, 0)
healthBg.Position = UDim2.new(0, 5, 0, 0)
healthBg.BackgroundColor3 = Config.UI.HUDBackground
healthBg.BorderSizePixel = 0
healthBg.Parent = healthContainer

local healthFill = Instance.new("Frame")
healthFill.Name = "HealthFill"
healthFill.Size = UDim2.new(1, 0, 1, 0)
healthFill.BackgroundColor3 = Config.UI.SuccessColor
healthFill.BorderSizePixel = 0
healthFill.Parent = healthBg

local healthText = Instance.new("TextLabel")
healthText.Name = "HealthText"
healthText.Size = UDim2.new(1, 0, 1, 0)
healthText.BackgroundTransparency = 1
healthText.Text = tostring(humanoid.MaxHealth)
healthText.TextColor3 = Config.UI.HUDText
healthText.TextSize = Config.UI.FontSizeHud
healthText.Font = Config.UI.Font
healthText.Parent = healthContainer

humanoid.HealthChanged:Connect(function(currentHealth)
	local percent = currentHealth / humanoid.MaxHealth
	healthFill.Size = UDim2.new(percent, 0, 1, 0)
	healthText.Text = tostring(math.ceil(currentHealth)) .. "/" .. tostring(humanoid.MaxHealth)
	
	if percent < 0.3 then
		healthFill.BackgroundColor3 = Config.UI.DangerColor
	else
		healthFill.BackgroundColor3 = Config.UI.SuccessColor
	end
end)

print("HealthBar Initialized")