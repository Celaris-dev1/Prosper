--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local player = Players.LocalPlayer
local Gui = player:WaitForChild("PlayerGui")
local StatsScreen = Instance.new("ScreenGui")
StatsScreen.Name = "StatsDisplay"
StatsScreen.ResetOnSpawn = false
StatsScreen.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
StatsScreen.Parent = Gui

local Config = require(ReplicatedStorage:WaitForChild("Modules"):WaitForChild("Config"))
local P = Config.Palette

local function createBar(parent: Frame, name: string, color: Color3, x, y, w, h)
	local frame = Instance.new("Frame")
	frame.Name = name
	frame.Size = UDim2.new(0, w, 0, h)
	frame.Position = UDim2.new(0, x, 0, y)
	frame.BackgroundColor3 = P.Surface
	frame.BorderSizePixel = 0
	
	local bar = Instance.new("Frame")
	bar.Name = "Fill"
	bar.Size = UDim2.new(1, 0, 1, 0)
	bar.BackgroundColor3 = color
	bar.Parent = frame
	
	frame.Parent = parent
	return frame, bar
end

local container = Instance.new("Frame")
container.Name = "Container"
container.Size = UDim2.new(0, 300, 0, 100)
container.Position = UDim2.new(0, 10, 0, 10)
container.BackgroundTransparency = 1
container.Parent = StatsScreen

local hpFrame, hpBar = createBar(container, "HP", P.Success, 0, 0, 280, 20)
local shieldFrame, shieldBar = createBar(container, "Shield", P.Primary, 0, 25, 280, 20)
local energyFrame, energyBar = createBar(container, "Energy", P.Secondary, 0, 50, 280, 20)

hpFrame.Visible = true
shieldFrame.Visible = true
energyFrame.Visible = true

function updateBars(hpVal, maxHp, shieldVal, maxShield, energyVal, maxEnergy)
	hpBar.Size = UDim2.new(math.clamp(hpVal/maxHp, 0, 1), 0, 1, 0)
	shieldBar.Size = UDim2.new(math.clamp(shieldVal/maxShield, 0, 1), 0, 1, 0)
	energyBar.Size = UDim2.new(math.clamp(energyVal/maxEnergy, 0, 1), 0, 1, 0)
end

print("StatsDisplay initialized.")