local StatsDisplay = {}

StatsDisplay.__index = StatsDisplay

function StatsDisplay.new()
    local instance = setmetatable({}, StatsDisplay)
    return instance
end

local function getStats(player)
    local character = player.Character
    if character then
        local humanoid = character:FindFirstChild("Humanoid")
        if humanoid then
            local level = humanoid.Level
            local xp = humanoid.XP
            local health = humanoid.Health
            local maxHealth = humanoid.MaxHealth
            return level, xp, health, maxHealth
        end
    end
end

local function updateStatsDisplay(player)
    local level, xp, health, maxHealth = getStats(player)
    local statsDisplay = game.StarterGui.HUD.StatsDisplay
    statsDisplay.Level.Text = "Level: " .. level
    statsDisplay.XP.Text = "XP: " .. xp
    statsDisplay.Health.Text = "Health: " .. health .. "/" .. maxHealth
end

local function handlePlayerAdded(player)
    updateStatsDisplay(player)
end

local function handleRemoteEvents(remoteEvents)
    remoteEvents.PlayerDamage.OnClientEvent:Connect(function(player, damage)
        local character = player.Character
        if character then
            local humanoid = character:FindFirstChild("Humanoid")
            if humanoid then
                humanoid.Health = humanoid.Health - damage
                if humanoid.Health <= 0 then
                    player.Character = nil
                    player.CharacterAdded:Wait()
                end
            end
        end
    end)

    remoteEvents.PlayerHealing.OnClientEvent:Connect(function(player, amount)
        local character = player.Character
        if character then
            local humanoid = character:FindFirstChild("Humanoid")
            if humanoid then
                humanoid.Health = humanoid.Health + amount
                if humanoid.Health > humanoid.MaxHealth then
                    humanoid.Health = humanoid.MaxHealth
                end
            end
        end
    end)
end

local function init()
    local remoteEvents = game.ReplicatedStorage.Remotes.RPGEvents
    handleRemoteEvents(remoteEvents)
end

init()

game.Players.PlayerAdded:Connect(handlePlayerAdded)