-- @file StatsDisplay.lua
-- @brief Health, XP bar, level UI

local StatsDisplay = {}
StatsDisplay.__index = StatsDisplay

function StatsDisplay:new()
    local instance = setmetatable({}, StatsDisplay)
    return instance
end

function StatsDisplay:DrawStats(player: Player)
    -- Draw player stats
    local character = player.Character
    local health = character:FindFirstChild("Health")
    local xpBar = character:FindFirstChild("XPBar")
    local level = character:FindFirstChild("Level")
    local statsDisplay = Instance.new("ScreenGui")
    statsDisplay.Name = "StatsDisplay"
    statsDisplay.Parent = player.PlayerGui
    local healthText = Instance.new("TextLabel")
    healthText.Name = "HealthText"
    healthText.Text = "Health: " .. health.Value
    healthText.Font = Enum.Font.SourceSans
    healthText.FontSize = Enum.FontSize.Size24
    healthText.TextColor3 = Color3.new(1, 1, 1)
    healthText.BackgroundTransparency = 1
    healthText.Parent = statsDisplay
    local xpBarText = Instance.new("TextLabel")
    xpBarText.Name = "XPBarText"
    xpBarText.Text = "XP: " .. xpBar.Value
    xpBarText.Font = Enum.Font.SourceSans
    xpBarText.FontSize = Enum.FontSize.Size24
    xpBarText.TextColor3 = Color3.new(1, 1, 1)
    xpBarText.BackgroundTransparency = 1
    xpBarText.Parent = statsDisplay
    local levelText = Instance.new("TextLabel")
    levelText.Name = "LevelText"
    levelText.Text = "Level: " .. level.Value
    levelText.Font = Enum.Font.SourceSans
    levelText.FontSize = Enum.FontSize.Size24
    levelText.TextColor3 = Color3.new(1, 1, 1)
    levelText.BackgroundTransparency = 1
    levelText.Parent = statsDisplay
end

local statsDisplay = StatsDisplay:new()

-- Connect to events
game.Players.PlayerAdded:Connect(function(player)
    statsDisplay:DrawStats(player)
end)