local ScreenGui = Instance.new("ScreenGui")
ScreenGui.Name = "HUD_HealthBar"
ScreenGui.ResetOnSpawn = false
ScreenGui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
ScreenGui.Parent = game:GetService("StarterGui")

-- Background
local bg = Instance.new("Frame")
bg.Name = "Background"
bg.Size = UDim2.new(0, 400, 0, 50)
bg.Position = UDim2.new(0, 10, 0, 10)
bg.BackgroundColor3 = Config.COLORS.hud_bg
bg.BackgroundTransparency = 0.5
bg.BorderSizePixel = 0
bg.Parent = ScreenGui

-- Lives Display (Top Left)
local livesLabel = Instance.new("TextLabel")
livesLabel.Name = "LivesDisplay"
livesLabel.Size = UDim2.new(0, 150, 0, 30)
livesLabel.Position = UDim2.new(0, 10, 0, 10)
livesLabel.BackgroundTransparency = 1
livesLabel.Text = "Lives: 3"
livesLabel.TextColor3 = Config.COLORS.text
livesLabel.TextSize = Config.UI.font_size_hud
livesLabel.Font = Enum.Font.Arial
livesLabel.Parent = ScreenGui

-- Wave Number (Top Center)
local waveLabel = Instance.new("TextLabel")
waveLabel.Name = "WaveNumber"
waveLabel.Size = UDim2.new(0, 100, 0, 30)
waveLabel.Position = UDim2.new(0.5, -50, 0, 10)
waveLabel.BackgroundTransparency = 1
waveLabel.Text = "Wave: 1"
waveLabel.TextColor3 = Config.COLORS.secondary
waveLabel.TextSize = Config.UI.font_size_hud
waveLabel.Font = Enum.Font.Arial
waveLabel.Parent = ScreenGui

-- Score (Top Right)
local scoreLabel = Instance.new("TextLabel")
scoreLabel.Name = "Score"
scoreLabel.Size = UDim2.new(0, 150, 0, 30)
waveLabel.Position = UDim2.new(1, -160, 0, 10)
scoreLabel.BackgroundTransparency = 1
scoreLabel.Text = "Score: 0"
scoreLabel.TextColor3 = Config.COLORS.text
scoreLabel.TextSize = Config.UI.font_size_hud
scoreLabel.Font = Enum.Font.Arial
scoreLabel.Parent = ScreenGui

return ScreenGui