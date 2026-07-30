local LocalMain = {}

LocalMain.__index = LocalMain

function LocalMain.new()
    local instance = setmetatable({}, LocalMain)
    return instance
end

local function handlePlayerInput(input)
    local player = game.Players.LocalPlayer
    local character = player.Character
    if character then
        local humanoid = character:FindFirstChild("Humanoid")
        if humanoid then
            if input.KeyCode == Enum.KeyCode.W then
                humanoid.WalkSpeed = 16
            elseif input.KeyCode == Enum.KeyCode.S then
                humanoid.WalkSpeed = 16
            elseif input.KeyCode == Enum.KeyCode.A then
                humanoid.WalkSpeed = 16
            elseif input.KeyCode == Enum.KeyCode.D then
                humanoid.WalkSpeed = 16
            elseif input.KeyCode == Enum.KeyCode.Space then
                humanoid.JumpPower = 50
            end
        end
    end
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
end

local function init()
    local remoteEvents = game.ReplicatedStorage.Remotes.RPGEvents
    handleRemoteEvents(remoteEvents)
end

init()

game:GetService("UserInputService").InputBegan:Connect(handlePlayerInput)