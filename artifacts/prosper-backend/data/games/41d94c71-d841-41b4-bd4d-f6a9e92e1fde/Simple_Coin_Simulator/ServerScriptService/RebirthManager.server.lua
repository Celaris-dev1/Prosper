-- Rebirth progression system
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SimEvents = require(ReplicatedStorage.Remotes.SimEvents)

local RebirthManager = {}
RebirthManager.__index = RebirthManager

function RebirthManager.new(player)
    local self = setmetatable({}, RebirthManager)
    self.player = player
    self.dataManager = require(script.Parent.DataManager).new(player)
    return self
end

function RebirthManager:canRebirth()
    local config = require(ReplicatedStorage.Modules.Config)
    local currentCoins = self.dataManager:getCoins()
    local requiredCoins = config.REBIRTH.requiredCoins
    
    -- Scale requirement with rebirths
    local scaledRequirement = requiredCoins * (1 + (self.dataManager:getTotalRebirths() * 0.5))
    
    return currentCoins >= scaledRequirement
end

function RebirthManager:getRebirthRequirement()
    local config = require(ReplicatedStorage.Modules.Config)
    local requiredCoins = config.REBIRTH.requiredCoins
    local currentRebirths = self.dataManager:getTotalRebirths()
    
    local scaledRequirement = requiredCoins * (1 + (currentRebirths * 0.5))
    return scaledRequirement
end

function RebirthManager:rebirth()
    if not self:canRebirth() then
        return false, "Not enough coins for rebirth"
    end
    
    -- Reset progress but keep multiplier
    self.dataManager:resetForRebirth()
    self.dataManager:incrementRebirths()
    
    -- Give bonus coins based on rebirths
    local bonusCoins = self.dataManager:getTotalRebirths() * 1000
    self.dataManager:addCoins(bonusCoins)
    
    return true, "Rebirth successful! Multiplier increased."
end

function RebirthManager:getMultiplier()
    return self.dataManager:getRebirthMultiplier()
end

function RebirthManager:getProgress()
    local currentCoins = self.dataManager:getCoins()
    local requirement = self:getRebirthRequirement()
    
    local progress = math.min(1, currentCoins / requirement)
    return progress, requirement
end

function RebirthManager:getNextRequirement()
    return self:getRebirthRequirement()
end

return RebirthManager