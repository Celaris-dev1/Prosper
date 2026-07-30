--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local player = Players.LocalPlayer
local Gui = player:WaitForChild("PlayerGui")
local Config = require(ReplicatedStorage:WaitForChild("Modules"):WaitForChild("Config"))
local P = Config.Palette

local PartyScreen = Instance.new("ScreenGui")
PartyScreen.Name = "PartyUI"
PartyScreen.ResetOnSpawn = false
PartyScreen.Parent = Gui

local MainFrame = Instance.new("Frame")
MainFrame.Name = "MainFrame"
MainFrame.Size = UDim2.new(0, 200, 0, 300)
MainFrame.Position = UDim2.new(0, 10, 0, 10)
MainFrame.BackgroundColor3 = P.HUD_BG
MainFrame.BorderSizePixel = 0
MainFrame.Parent = PartyScreen

local TitleLabel = Instance.new("TextLabel")
TitleLabel.Name = "Title"
TitleLabel.Size = UDim2.new(1, 0, 0, 30)
TitleLabel.BackgroundTransparency = 1
TitleLabel.Text = "Party Members"
TitleLabel.TextColor3 = P.Text
TitleLabel.Font = Enum.Font.Arial
TitleLabel.TextSize = 16
TitleLabel.Parent = MainFrame

local MemberList = Instance.new("ScrollingFrame")
MemberList.Name = "MemberList"
MemberList.Size = UDim2.new(1, -10, 1, -40)
MemberList.Position = UDim2.new(0, 5, 0, 35)
MemberList.BackgroundColor3 = P.Surface
MemberList.BorderSizePixel = 0
MemberList.Parent = MainFrame

print("PartyUI initialized.")