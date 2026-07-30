local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local function updateLeaderboard()
    local leaderboard = game.ReplicatedStorage.ServerScriptService.LeaderboardManager:loadLeaderboard()
    local leaderboardUI = game.Players.LocalPlayer.PlayerGui.LeaderboardUI
    for i, player in pairs(leaderboard) do
        local entry = leaderboardUI.Frame.List[i]
        entry.Text = player.Key .. ": " .. player.Value
    end
end

local function onPlayerJoin(player)
    updateLeaderboard()
end

local function onPlayerLeave(player)
    player.PlayerGui.LeaderboardUI:Destroy()
end

game.Players.PlayerAdded:Connect(onPlayerJoin)
game.Players.PlayerRemoving:Connect(onPlayerLeave)

local function onScoreChanged()
    updateLeaderboard()
end

game.ReplicatedStorage.ServerScriptService.LeaderboardManager:loadLeaderboard():Connect(onScoreChanged)
```