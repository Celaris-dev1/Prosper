local CombatManager = {}

CombatManager.__index = CombatManager

function CombatManager.new()
    local instance = setmetatable({}, CombatManager)
    return instance
end

local function isPlayerAlive(player)
    return player.Character and player.Character:FindFirstChild("Humanoid") and player.Character:FindFirstChild("Humanoid").Health > 0
end

local function isPlayerDead(player)
    return not isPlayerAlive(player)
end

local function handlePlayerDeath(player)
    local character = player.Character
    if character then
        local humanoid = character:FindFirstChild("Humanoid")
        if humanoid then
            humanoid.Health = 0
            humanoid.Died:Wait()
            local respawnTime = 5 -- seconds
            task.wait(respawnTime)
            player.Character = nil
            player.CharacterAdded:Wait()
        end
    end
end

local function handlePlayerDamage(player, damage)
    local character = player.Character
    if character then
        local humanoid = character:FindFirstChild("Humanoid")
        if humanoid then
            humanoid.Health = humanoid.Health - damage
            if humanoid.Health <= 0 then
                handlePlayerDeath(player)
            end
        end
    end
end

local function handlePlayerHealing(player, amount)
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
end

local function handlePlayerAttack(player, target)
    local character = player.Character
    if character then
        local humanoid = character:FindFirstChild("Humanoid")
        if humanoid then
            local attackDamage = 10 -- default attack damage
            handlePlayerDamage(target, attackDamage)
        end
    end
end

local function handlePlayerSkill(player, skillName, target)
    local character = player.Character
    if character then
        local humanoid = character:FindFirstChild("Humanoid")
        if humanoid then
            local skill = require(game.ReplicatedStorage.Modules.Skills)[skillName]
            if skill then
                skill:Cast(player, target)
            end
        end
    end
end

local function handleRemoteEvents(remoteEvents)
    remoteEvents.PlayerDamage.OnServerEvent:Connect(function(player, damage)
        handlePlayerDamage(player, damage)
    end)

    remoteEvents.PlayerHealing.OnServerEvent:Connect(function(player, amount)
        handlePlayerHealing(player, amount)
    end)

    remoteEvents.PlayerAttack.OnServerEvent:Connect(function(player, target)
        handlePlayerAttack(player, target)
    end)

    remoteEvents.PlayerSkill.OnServerEvent:Connect(function(player, skillName, target)
        handlePlayerSkill(player, skillName, target)
    end)
end

local function init()
    local remoteEvents = game.ReplicatedStorage.Remotes.RPGEvents
    handleRemoteEvents(remoteEvents)
end

init()