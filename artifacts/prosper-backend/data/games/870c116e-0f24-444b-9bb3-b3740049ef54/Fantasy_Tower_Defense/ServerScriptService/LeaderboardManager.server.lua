-- LeaderboardManager server script
-- OrderedDataStore for top scores leaderboard

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Modules.Config)

local function saveLeaderboard()
    -- Save leaderboard
    local leaderboard = {}
    for _, player in pairs(game.Players:GetPlayers()) do
        -- Get player score
        local score = player.leaderstats.Score.Value
        -- Add to leaderboard
        table.insert(leaderboard, {player.Name, score})
    end
    -- Save to OrderedDataStore
    game:GetService("DataStoreService"):SetAsync("leaderboard", leaderboard)
end

local function loadLeaderboard()
    -- Load leaderboard from OrderedDataStore
    local leaderboard = game:GetService("DataStoreService"):GetAsync("leaderboard")
    -- Return leaderboard
    return leaderboard
end

-- Load leaderboard on server start
local leaderboard = loadLeaderboard()

-- RemoteEvent for client to request leaderboard
local gameEvents = game:GetService("ReplicatedStorage"):WaitForChild("Remotes"):WaitForChild("GameEvents")
gameEvents.OnServerEvent:Connect(function(player)
    -- Return leaderboard
    return leaderboard
end)