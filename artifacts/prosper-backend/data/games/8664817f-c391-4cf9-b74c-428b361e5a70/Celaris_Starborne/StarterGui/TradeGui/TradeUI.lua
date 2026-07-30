--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local player = Players.LocalPlayer
local Gui = player:WaitForChild("PlayerGui")
local Config = require(ReplicatedStorage:WaitForChild("Modules"):WaitForChild("Config"))
local P = Config.Palette

local TradeScreen = Instance.new("ScreenGui")
TradeScreen.Name = "TradeUI"
TradeScreen.ResetOnSpawn = false
TradeScreen.Parent = Gui

local MainFrame = Instance.new("Frame")
MainFrame.Name = "MainFrame"
MainFrame.Size = UDim2.new(0, 500, 0, 350)
MainFrame.Position = UDim2.new(0.5, -250, 0.5, -175)
MainFrame.AnchorPoint = Vector2.new(0.5, 0.5)
MainFrame.BackgroundColor3 = P.Surface
MainFrame.BorderSizePixel = 0
MainFrame.Parent = TradeScreen

local TitleLabel = Instance.new("TextLabel")
TitleLabel.Name = "Title"
TitleLabel.Size = UDim2.new(1, 0, 0, 40)
TitleLabel.BackgroundTransparency = 1
TitleLabel.Text = "Trade Window"
TitleLabel.TextColor3 = P.Text
TitleLabel.Font = Enum.Font.Arial
TitleLabel.TextSize = 16
TitleLabel.Parent = MainFrame

local OfferBox = Instance.new("Frame")
OfferBox.Name = "OfferBox"
OfferBox.Size = UDim2.new(0.4, -10, 1, -50)
OfferBox.Position = UDim2.new(0, 10, 0, 50)
OfferBox.BackgroundColor3 = P.Background
OfferBox.BorderSizePixel = 0
OfferBox.Parent = MainFrame

local AcceptButton = Instance.new("TextButton")
AcceptButton.Name = "Accept"
AcceptButton.Size = UDim2.new(0, 100, 0, 30)
AcceptButton.Position = UDim2.new(0.5, -50, 1, -40)
AcceptButton.BackgroundColor3 = P.Success
AcceptButton.Text = "Accept"
AcceptButton.TextColor3 = P.Text
AcceptButton.Parent = MainFrame

print("TradeUI initialized.")
```