local ScreenGui = Instance.new("ScreenGui")
ScreenGui.Name = "HUD_Crosshair"
ScreenGui.ResetOnSpawn = false
ScreenGui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
ScreenGui.Parent = game:GetService("StarterGui")

local crosshair = Instance.new("Frame")
crosshair.Name = "Crosshair"
crosshair.Size = UDim2.new(0, 20, 0, 20)
crosshair.Position = UDim2.new(0.5, -10, 0.5, -10)
crosshair.BackgroundColor3 = Config.COLORS.primary
crosshair.BorderSizePixel = 0
crosshair.Parent = ScreenGui

local centerDot = Instance.new("Frame")
centerDot.Name = "CenterDot"
centerDot.Size = UDim2.new(0, 4, 0, 4)
centerDot.Position = UDim2.new(0.5, -2, 0.5, -2)
centerDot.BackgroundColor3 = Config.COLORS.danger
centerDot.BorderSizePixel = 0
centerDot.Parent = crosshair

return ScreenGui