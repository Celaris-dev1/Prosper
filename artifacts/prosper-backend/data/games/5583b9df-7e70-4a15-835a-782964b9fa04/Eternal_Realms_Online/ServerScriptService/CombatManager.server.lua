-- @file CombatManager.server.lua
-- @brief Hit detection, damage, death, respawn

local CombatManager = {}
CombatManager.__index = CombatManager

function CombatManager:new()
    local instance = setmetatable({}, CombatManager)
    return instance
end

function CombatManager:OnHit(attacker: Player, defender: Player, damage: number)
    -- Handle hit detection and damage
    local defenderData = DataStoreService:GetPlayerData(defender.UserId)
    defenderData.XP += damage
    DataStoreService:SetPlayerData(defender.UserId, defenderData)
end

function CombatManager:OnDeath(player: Player)
    -- Handle death and respawn
    local playerData = DataStoreService:GetPlayerData(player.UserId)
    playerData.Level += 1
    DataStoreService:SetPlayerData(player.UserId, playerData)
end

local combatManager = CombatManager:new()

-- Connect to RemoteEvents
game.ReplicatedStorage.Remotes.RPGEvents.OnHit:Connect(combatManager.OnHit)
game.ReplicatedStorage.Remotes.RPGEvents.OnDeath:Connect(combatManager.OnDeath)