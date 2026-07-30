-- DataStore management for saving/loading player data
local DataStoreService = game:GetService("DataStoreService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SimEvents = require(ReplicatedStorage.Remotes.SimEvents)

local DataManager = {}
DataManager.__index = DataManager

-- Initialize DataStores
local CoinsStore = DataStoreService:GetDataStore("SimpleCoin_Simulator_Coins")
local MetaStore = DataStoreService:GetDataStore("SimpleCoin_Simulator_Meta")

function DataManager.new(player)
    local self = setmetatable({}, DataManager)
    self.player = player
    self.data = {
        coins = 0,
        totalCoinsEarned = 0,
        rebirths = 0,
        rebirthMultiplier = 1.0,
        upgrades = {},
        pets = {},
        equippedPet = nil,
        petSlots = 1,
        lastSaveTime = os.time(),
        vipActive = false
    }
    return self
end

function DataManager:loadData()
    local success, result = pcall(function()
        local coinsData = CoinsStore:GetAsync(self.player.UserId)
        local metaData = MetaStore:GetAsync(self.player.UserId)
        
        if coinsData then
            self.data.coins = coinsData.coins or 0
            self.data.totalCoinsEarned = coinsData.totalCoinsEarned or 0
        end
        
        if metaData then
            self.data.rebirths = metaData.rebirths or 0
            self.data.rebirthMultiplier = metaData.rebirthMultiplier or 1.0
            self.data.upgrades = metaData.upgrades or {}
            self.data.pets = metaData.pets or {}
            self.data.equippedPet = metaData.equippedPet or nil
            self.data.petSlots = metaData.petSlots or 1
            self.data.vipActive = metaData.vipActive or false
        end
    end)
    
    if not success then
        warn("Failed to load data for player " .. self.player.Name .. ": " .. tostring(result))
    end
    
    return self.data
end

function DataManager:saveData()
    local success, result = pcall(function()
        local coinsData = {
            coins = self.data.coins,
            totalCoinsEarned = self.data.totalCoinsEarned
        }
        
        local metaData = {
            rebirths = self.data.rebirths,
            rebirthMultiplier = self.data.rebirthMultiplier,
            upgrades = self.data.upgrades,
            pets = self.data.pets,
            equippedPet = self.data.equippedPet,
            petSlots = self.data.petSlots,
            vipActive = self.data.vipActive
        }
        
        CoinsStore:SetAsync(self.player.UserId, coinsData)
        MetaStore:SetAsync(self.player.UserId, metaData)
    end)
    
    if not success then
        warn("Failed to save data for player " .. self.player.Name .. ": " .. tostring(result))
    end
    
    self.data.lastSaveTime = os.time()
end

function DataManager:addCoins(amount)
    self.data.coins = self.data.coins + amount
    self.data.totalCoinsEarned = self.data.totalCoinsEarned + amount
    return self.data.coins
end

function DataManager:getCoins()
    return self.data.coins
end

function DataManager:spendCoins(amount)
    if self.data.coins >= amount then
        self.data.coins = self.data.coins - amount
        return true
    end
    return false
end

function DataManager:hasEnoughCoins(amount)
    return self.data.coins >= amount
end

function DataManager:setVip(active)
    self.data.vipActive = active
end

function DataManager:getVipStatus()
    return self.data.vipActive
end

function DataManager:getRebirthMultiplier()
    return self.data.rebirthMultiplier
end

function DataManager:getTotalRebirths()
    return self.data.rebirths
end

function DataManager:incrementRebirths()
    self.data.rebirths = self.data.rebirths + 1
    self.data.rebirthMultiplier = self.data.rebirthMultiplier + 0.5
end

function DataManager:resetForRebirth()
    local penalty = 0.1
    self.data.coins = math.floor(self.data.coins * (1 - penalty))
    self.data.upgrades = {}
    self.data.pets = {}
    self.data.equippedPet = nil
    self.data.petSlots = 1
end

function DataManager:getUpgrades()
    return self.data.upgrades
end

function DataManager:addUpgrade(upgradeId, level)
    self.data.upgrades[upgradeId] = level or 1
end

function DataManager:getUpgradeLevel(upgradeId)
    return self.data.upgrades[upgradeId] or 0
end

function DataManager:getPets()
    return self.data.pets
end

function DataManager:addPet(petId)
    if not self.data.pets[petId] then
        self.data.pets[petId] = 1
    else
        self.data.pets[petId] = self.data.pets[petId] + 1
    end
end

function DataManager:equipPet(petId)
    if self.data.pets[petId] and self.data.pets[petId] > 0 then
        self.data.equippedPet = petId
        return true
    end
    return false
end

function DataManager:getEquippedPet()
    return self.data.equippedPet
end

function DataManager:getPetSlots()
    return self.data.petSlots
end

function DataManager:addPetSlot()
    self.data.petSlots = self.data.petSlots + 1
end

function DataManager:calculateMultiplier()
    local baseMultiplier = 1.0
    local petMultiplier = 1.0
    
    if self.data.equippedPet then
        local petDef = require(game.ReplicatedStorage.Modules.PetCatalog).PET_DEFINITIONS[self.data.equippedPet]
        if petDef then
            petMultiplier = petMultiplier * petDef.multiplier
        end
    end
    
    local upgradeMultiplier = 1.0
    local autoCollectorLevel = self.data.upgrades["AutoCollector"] or 0
    upgradeMultiplier = upgradeMultiplier + (autoCollectorLevel * 0.1)
    
    local finalMultiplier = baseMultiplier * petMultiplier * upgradeMultiplier
    
    if self.data.vipActive then
        finalMultiplier = finalMultiplier * 2
    end
    
    return finalMultiplier
end

-- Save on player leaving
Players.PlayerRemoving:Connect(function(player)
    local dm = DataManager.new(player)
    dm:loadData()
    dm:saveData()
end)

-- Save periodically on close
game:BindToClose(function()
    for _, player in ipairs(Players:GetPlayers()) do
        local dm = DataManager.new(player)
        dm:loadData()
        dm:saveData()
    end
end)

return DataManager