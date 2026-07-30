local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Modules.Config)
local PlayerData = require(ReplicatedStorage.Modules.PlayerData)

local function new(enemy)
    local enemyAI = {}
    enemyAI.enemy = enemy
    enemyAI.player = nil
    enemyAI.speed = Config.enemySpeed
    enemyAI.damage = Config.enemyDamage

    local function targetPlayer()
        local players = game.Players:GetPlayers()
        for _, player in pairs(players) do
            if player.Character and player.Character:FindFirstChild("Humanoid") then
                enemyAI.player = player
                break
            end
        end
    end

    local function moveAndAttack()
        if enemyAI.player then
            local direction = (enemyAI.player.Character.HumanoidRootPart.Position - enemyAI.enemy.HumanoidRootPart.Position).Unit
            enemyAI.enemy.HumanoidRootPart.CFrame = enemyAI.enemy.HumanoidRootPart.CFrame + direction * enemyAI.speed
            if enemyAI.enemy.HumanoidRootPart.Position - enemyAI.player.Character.HumanoidRootPart.Position < Config.attackRange then
                local hit = game.Workspace:FindPartInRayWithIgnoreList(enemyAI.enemy.HumanoidRootPart.Position, (enemyAI.player.Character.HumanoidRootPart.Position - enemyAI.enemy.HumanoidRootPart.Position).Unit, {enemyAI.enemy})
                if hit then
                    local playerData = DataManager:loadPlayerData(enemyAI.player.UserId)
                    if playerData then
                        playerData.kills = playerData.kills + 1
                        DataManager:savePlayerData(playerData)
                    end
                    enemyAI.player.Character.Humanoid:TakeDamage(enemyAI.damage)
                end
            end
        end
    end

    local function start()
        targetPlayer()
        while true do
            moveAndAttack()
            task.wait(Config.enemyInterval)
        end
    end

    return {
        new = new,
        start = start,
        enemy = enemyAI.enemy,
        player = enemyAI.player,
        speed = enemyAI.speed,
        damage = enemyAI.damage
    }
end

return {
    new = new
}