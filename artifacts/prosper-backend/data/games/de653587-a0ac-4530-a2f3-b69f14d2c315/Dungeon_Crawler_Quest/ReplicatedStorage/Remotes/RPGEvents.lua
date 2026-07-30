local RemoteEvents = {}

RemoteEvents.__index = RemoteEvents

function RemoteEvents.new()
    local instance = setmetatable({}, RemoteEvents)
    return instance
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

    remoteEvents.PlayerAttack.OnClientEvent:Connect(function(player, target)
        local character = player.Character
        if character then
            local humanoid = character:FindFirstChild("Humanoid")
            if humanoid then
                local attackDamage = 10 -- default attack damage
                local targetCharacter = target.Character
                if targetCharacter then
                    local targetHumanoid = targetCharacter:FindFirstChild("Humanoid")
                    if targetHumanoid then
                        targetHumanoid.Health = targetHumanoid.Health - attackDamage
                        if targetHumanoid.Health <= 0 then
                            target.Character = nil
                            target.CharacterAdded:Wait()
                        end
                    end
                end
            end
        end
    end)

    remoteEvents.PlayerSkill.OnClientEvent:Connect(function(player, skillName, target)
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
    end)

    remoteEvents.QuestComplete.OnClientEvent:Connect(function(questName)
        local quest = game.ReplicatedStorage.Quests:FindFirstChild(questName)
        if quest then
            local reward = quest:FindFirstChild("Reward")
            if reward then
                local player = game.Players.LocalPlayer
                local inventory = player.Character:FindFirstChild("Inventory")
                if inventory then
                    for _, item in pairs(reward:GetChildren()) do
                        if item:IsA("Model") then
                            local itemInstance = item:Clone()
                            itemInstance.Parent = inventory
                        end
                    end
                end
            end
        end
    end)

    remoteEvents.QuestStart.OnClientEvent:Connect(function(questName)
        local quest = game.ReplicatedStorage.Quests:FindFirstChild(questName)
        if quest then
            local player = game.Players.LocalPlayer
            local inventory = player.Character:FindFirstChild("Inventory")
            if inventory then
                for _, item in pairs(quest:FindFirstChild("Reward"):GetChildren()) do
                    if item:IsA("Model") then
                        local itemInstance = item:Clone()
                        itemInstance.Parent = inventory
                    end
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