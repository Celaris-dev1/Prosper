-- LeaderboardUI script
-- Top scores display panel

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Modules.Config)

local leaderboard = script.Parent
local leaderboardText = leaderboard.TextLabel

-- Set up leaderboard display
leaderboardText.Text = "Leaderboard: " .. Config.score
```