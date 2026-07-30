--[=[
	@module Crosshair
	@description Dynamic crosshair UI (Center).
]=]

local StarterGui = game:GetService("StarterGui")
local Config = require(script.Parent.Parent.Parent.ReplicatedStorage.Modules.Config)

local screenGui = StarterGui:WaitForChild("ShooterHUD")

local crosshair = screenGui:FindFirstChild("Crosshair")
if not crosshair then
	crosshair = Instance.new("Frame")
	crosshair.Name = "Crosshair"
	crosshair.Size = UDim2.new(0, 20, 0, 20)
	crosshair.Position = UDim2.new(0.5, -10, 0.5, -10)
	crosshair.BackgroundColor3 = Config.UI.PrimaryColor
	crosshair.Visible = true
	crosshair.Parent = screenGui
end

-- Visual feedback for accuracy could go here
-- Currently managed in LocalMain for performance

print("Crosshair Initialized")