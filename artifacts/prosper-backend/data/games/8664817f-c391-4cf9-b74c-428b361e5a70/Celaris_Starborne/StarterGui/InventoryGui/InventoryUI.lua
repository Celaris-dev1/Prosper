--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ContextActionService = game:GetService("ContextActionService")

local player = Players.LocalPlayer
local Gui = player:WaitForChild("PlayerGui")
local Config = require(ReplicatedStorage:WaitForChild("Modules"):WaitForChild("Config"))
local P = Config.Palette

local InventoryScreen = Instance.new("ScreenGui")
InventoryScreen.Name = "InventoryUI"
InventoryScreen.ResetOnSpawn = false
InventoryScreen.Parent = Gui

local MainFrame = Instance.new("Frame")
MainFrame.Name = "MainFrame"
MainFrame.Size = UDim2.new(0, 600, 0, 400)
MainFrame.Position = UDim2.new(0.5, -300, 0.5, -200)
MainFrame.AnchorPoint = Vector2.new(0.5, 0.5)
MainFrame.BackgroundColor3 = P.Surface
MainFrame.BorderSizePixel = 0
MainFrame.Parent = InventoryScreen

local TitleLabel = Instance.new("TextLabel")
TitleLabel.Name = "Title"
TitleLabel.Size = UDim2.new(1, 0, 0, 40)
TitleLabel.BackgroundTransparency = 1
TitleLabel.Text = "Inventory Management"
TitleLabel.TextColor3 = P.Text
TitleLabel.Font = Enum.Font.Arial
TitleLabel.TextSize = 16
TitleLabel.Parent = MainFrame

local Grid = Instance.new("ScrollingFrame")
Grid.Name = "Grid"
Grid.Size = UDim2.new(1, -20, 1, -60)
Grid.Position = UDim2.new(0, 10, 0, 50)
Grid.BackgroundColor3 = P.Background
Grid.BorderSizePixel = 0
Grid.CanvasSize = UDim2.new(0, 0, 0, 0)
Grid.ScrollBarThickness = 8
Grid.Parent = MainFrame

print("InventoryUI initialized.")