-- @module StatsDisplay
-- @description Health, XP bar, level UI

local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local ScreenGui = game.StarterGui.ScreenGui

local function onPlayerAdded(player: Player)
    -- Create UI for player
    local statsDisplay = Instance.new("Frame")
    statsDisplay.Name = "StatsDisplay"
    statsDisplay.Parent = ScreenGui
    statsDisplay.Size = UDim2.new(0, 200, 0, 100)
    statsDisplay.Position = UDim2.new(0, 10, 0, 10)

    local healthBar = Instance.new("Frame")
    healthBar.Name = "HealthBar"
    healthBar.Parent = statsDisplay
    healthBar.Size = UDim2.new(0, 100, 0, 20)
    healthBar.Position = UDim2.new(0, 10, 0, 10)

    local xpBar = Instance.new("Frame")
    xpBar.Name = "XPBar"
    xpBar.Parent = statsDisplay
    xpBar.Size = UDim2.new(0, 100, 0, 20)
    xpBar.Position = UDim2.new(0, 10, 0, 40)

    local levelLabel = Instance.new("TextLabel")
    levelLabel.Name = "LevelLabel"
    levelLabel.Parent = statsDisplay
    levelLabel.Size = UDim2.new(0, 100, 0, 20)
    levelLabel.Position = UDim2.new(0, 10, 0, 70)
    levelLabel.Font = Enum.Font.SourceSans
    levelLabel.Text = "Level: 1"
    levelLabel.TextColor3 = Color3.new(1, 1, 1)
    levelLabel.BackgroundTransparency = 1

    local healthLabel = Instance.new("TextLabel")
    healthLabel.Name = "HealthLabel"
    healthLabel.Parent = statsDisplay
    healthLabel.Size = UDim2.new(0, 100, 0, 20)
    healthLabel.Position = UDim2.new(0, 10, 0, 90)
    healthLabel.Font = Enum.Font.SourceSans
    healthLabel.Text = "Health: 100"
    healthLabel.TextColor3 = Color3.new(1, 1, 1)
    healthLabel.BackgroundTransparency = 1

    local xpLabel = Instance.new("TextLabel")
    xpLabel.Name = "XPLabel"
    xpLabel.Parent = statsDisplay
    xpLabel.Size = UDim2.new(0, 100, 0, 20)
    xpLabel.Position = UDim2.new(0, 10, 0, 110)
    xpLabel.Font = Enum.Font.SourceSans
    xpLabel.Text = "XP: 0"
    xpLabel.TextColor3 = Color3.new(1, 1, 1)
    xpLabel.BackgroundTransparency = 1
end

Players.PlayerAdded:Connect(onPlayerAdded)

-- Start the game loop
task.spawn(function()
    while true do
        task.wait()
    end
end)