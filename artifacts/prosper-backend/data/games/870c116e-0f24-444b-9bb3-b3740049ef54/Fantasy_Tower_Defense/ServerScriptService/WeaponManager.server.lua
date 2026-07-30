-- WeaponManager server script
-- Server-side hit registration and damage application

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Modules.Config)
local DataManager = require(ReplicatedStorage.ServerScriptService.DataManager)

local function registerHit(player, enemy)
    -- Register hit
    DataManager:registerHit(player, enemy)
end

local function applyDamage(player, enemy)
    -- Apply damage
    enemy:takeDamage(Config.damage)
end

-- RemoteEvent for client to register hit
local gameEvents = game:GetService("ReplicatedStorage"):WaitForChild("Remotes"):WaitForChild("GameEvents")
gameEvents.OnServerEvent:Connect(function(player, enemy)
    -- Register hit
    registerHit(player, enemy)
    -- Apply damage
    applyDamage(player, enemy)
end)