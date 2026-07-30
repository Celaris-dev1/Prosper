-- EnemyAI server script
-- Enemy NPC movement, targeting, damage logic

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Modules.Config)
local DataManager = require(ReplicatedStorage.ServerScriptService.DataManager)
local WeaponManager = require(ReplicatedStorage.ServerScriptService.WeaponManager)

local function moveEnemies()
    -- Move all enemies
    for _, enemy in pairs(game.Workspace.Enemies:GetChildren()) do
        -- Move enemy
        enemy:moveAndSlide(Vector3.new(0, 0, Config.enemySpeed))
    end
end

local function targetEnemies()
    -- Target all enemies
    for _, enemy in pairs(game.Workspace.Enemies:GetChildren()) do
        -- Target enemy
        enemy:target(WeaponManager:getPlayer())
    end
end

local function damageEnemies()
    -- Damage all enemies
    for _, enemy in pairs(game.Workspace.Enemies:GetChildren()) do
        -- Damage enemy
        enemy:takeDamage(WeaponManager:getDamage())
    end
end

-- Move enemies every frame
while true do
    -- Move enemies
    moveEnemies()
    -- Target enemies
    targetEnemies()
    -- Damage enemies
    damageEnemies()
    -- Wait for frame
    task.wait()
end