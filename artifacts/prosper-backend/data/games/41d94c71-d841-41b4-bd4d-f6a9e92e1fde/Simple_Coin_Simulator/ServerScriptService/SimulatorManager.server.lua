-- Core simulation manager - main game loop
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local SimEvents = require(ReplicatedStorage.Remotes.SimEvents)
local Config = require(ReplicatedStorage.Modules.Config)

local SimulatorManager = {}
SimulatorManager.__index = SimulatorManager

-- Store active managers per player
local playerManagers = {}

function SimulatorManager.new(player)
    local self = setmetatable({}, SimulatorManager)
    self.player = player
    self.dataManager = require(script.Parent.DataManager).new(player)
    self.petManager = require(script.Parent.PetManager).new(player)
    self.rebirthManager = require(script.Parent.RebirthManager).new(player)
    self.coinRate = Config.COIN_RATE
    self.running = true
    return self
end

function SimulatorManager:startSimulation()
    -- Start coin collection loop
    task.spawn(function()
        while self.running do
            task.wait(1)
            self:collectCoins()
        end
    end)
end

function SimulatorManager:collectCoins()
    local multiplier = self.petManager:getMultiplier()
    local coinsCollected = self.coinRate * multiplier
    
    self.dataManager:addCoins(coinsCollected)
    self:updateClient()
end

function SimulatorManager:updateClient()
    local data = self.dataManager:getData()
    SimEvents.CoinUpdate:FireClient(self.player, {
        coins = data.coins,
        totalCoins = data.totalCoinsEarned,
        rebirths = data.rebirths,
        multiplier = self.petManager:getMultiplier()
    })
end

function SimulatorManager:purchaseUpgrade(upgradeId)
    local upgrades = Config.UPGRADES[upgradeId]
    if not upgrades then
        return false, "Invalid upgrade"
    end
    
    local currentLevel = self.dataManager:getUpgradeLevel(upgradeId)
    local cost = upgrades.baseCost * math.pow(upgrades.costMultiplier, currentLevel)
    
    if not self.dataManager:spendCoins(cost) then
        return false, "Not enough coins"
    end
    
    self.dataManager:addUpgrade(upgradeId, currentLevel + 1)
    
    -- Apply upgrade effects
    if upgradeId == "AutoCollector" then
        self.coinRate = self.coinRate + upgrades.coinRateBonus
    elseif upgradeId == "PetSlot" then
        self.dataManager:addPetSlot()
    end
    
    return true, "Upgrade purchased!"
end

function SimulatorManager:checkVIP()
    -- Check for game pass ownership
    local MarketplaceService = game:GetService("MarketplaceService")
    local gamePassId = 123456789 -- Replace with actual Game Pass ID
    
    local hasPass = MarketplaceService:UserOwnsGamePassAsync(self.player.UserId, gamePassId)
    self.dataManager:setVip(hasPass)
    
    return hasPass
end

function SimulatorManager:getData()
    return {
        coins = self.dataManager:getCoins(),
        totalCoins = self.dataManager:getCoins(),
        rebirths = self.dataManager:getTotalRebirths(),
        rebirthMultiplier = self.dataManager:getRebirthMultiplier(),
        multiplier = self.petManager:getMultiplier(),
        upgrades = self.dataManager:getUpgrades(),
        pets = self.dataManager:getPets(),
        equippedPet = self.dataManager:getEquippedPet(),
        petSlots = self.dataManager:getPetSlots(),
        vipActive = self.dataManager:getVipStatus()
    }
end

function SimulatorManager:stopSimulation()
    self.running = false
    self.dataManager:saveData()
end

-- Player joining
Players.PlayerAdded:Connect(function(player)
    local simMgr = SimulatorManager.new(player)
    playerManagers[player] = simMgr
    
    -- Load data
    simMgr.dataManager:loadData()
    
    -- Start simulation
    simMgr:startSimulation()
    
    -- Initial update
    simMgr:updateClient()
    
    -- Check VIP
    simMgr:checkVIP()
    
    print(player.Name .. " joined simulator")
end)

-- Player leaving
Players.PlayerRemoving:Connect(function(player)
    if playerManagers[player] then
        playerManagers[player]:stopSimulation()
        playerManagers[player] = nil
        print(player.Name .. " left simulator")
    end
end)

-- Periodic save
task.spawn(function()
    while true do
        task.wait(60) -- Save every minute
        for player, simMgr in pairs(playerManagers) do
            simMgr.dataManager:saveData()
        end
    end
end)

return SimulatorManager