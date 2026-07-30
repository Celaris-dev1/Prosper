--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local player = Players.LocalPlayer
local Gui = player:WaitForChild("PlayerGui")
local Config = require(ReplicatedStorage:WaitForChild("Modules"):WaitForChild("Config"))
local P = Config.Palette

local QuestScreen = Instance.new("ScreenGui")
QuestScreen.Name = "QuestUI"
QuestScreen.ResetOnSpawn = false
QuestScreen.Parent = Gui

local MainFrame = Instance.new("Frame")
MainFrame.Name = "MainFrame"
MainFrame.Size = UDim2.new(0, 400, 0, 300)
MainFrame.Position = UDim2.new(0.5, -200, 0.5, -150)
MainFrame.AnchorPoint = Vector2.new(0.5, 0.5)
MainFrame.BackgroundColor3 = P.HUD_BG
MainFrame.BorderSizePixel = 0
MainFrame.Parent = QuestScreen

local TitleLabel = Instance.new("TextLabel")
TitleLabel.Name = "Title"
TitleLabel.Size = UDim2.new(1, 0, 0, 40)
TitleLabel.BackgroundTransparency = 1
TitleLabel.Text = "Current Objective"
TitleLabel.TextColor3 = P.Text
TitleLabel.Font = Enum.Font.Arial
TitleLabel.TextSize = 16
TitleLabel.Parent = MainFrame

local ProgressBar = Instance.new("Frame")
ProgressBar.Name = "Progress"
ProgressBar.Size = UDim2.new(1, -20, 0, 20)
ProgressBar.Position = UDim2.new(0, 10, 0, 50)
ProgressBar.BackgroundColor3 = P.Primary
ProgressBar.BorderSizePixel = 0
ProgressBar.Parent = MainFrame

print("QuestUI initialized.")