--!strict
local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Modules.Config)

local player = Players.LocalPlayer
local screenGui = game:GetService("StarterGui"):FindFirstChild("ArenaHUD")
if not screenGui then return end

-- Design Spec Colors
local HUD_TEXT_COLOR = Color3.fromRGB(0, 255, 255)

-- Create Crosshair
local crosshair = Instance.new("Frame")
crosshair.Name = "Crosshair"
crosshair.Size = UDim2.new(0, 10, 0, 10)
crosshair.Position = UDim2.new(0.5, -5, 0.5, -5)
crosshair.BackgroundColor3 = HUD_TEXT_COLOR
crosshair.BorderSizePixel = 0
crosshair.Visible = true
crosshair.Parent = screenGui

-- Dynamic resizing based on accuracy (simulated)
local mouse = player:GetMouse()

UserInputService.InputChanged:Connect(function(input)
	if input.UserInputType == Enum.UserInputType.MouseMovement then
		-- Could adjust crosshair size based on movement speed
	end
end)

-- Keep visible
while true do
	crosshair.Visible = true
	task.wait()
end