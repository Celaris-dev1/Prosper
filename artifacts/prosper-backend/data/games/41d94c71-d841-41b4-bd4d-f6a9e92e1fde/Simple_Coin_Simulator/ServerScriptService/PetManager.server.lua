-- Pet management system
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SimEvents = require(ReplicatedStorage.Remotes.SimEvents)
local PetCatalog = require(ReplicatedStorage.Modules.PetCatalog)

local PetManager = {}
PetManager.__index = PetManager

function PetManager.new(player)
    local self = setmetatable({}, PetManager)
    self.player = player
    self.dataManager = require(script.Parent.DataManager).new(player)
    return self
end

function PetManager:unlockPet(petId)
    local petData = PetCatalog.PET_DEFINITIONS[petId]
    if not petData then
        return false, "Invalid pet"
    end
    
    local hasPet = self.dataManager:getPets()[petId]
    if hasPet and hasPet > 0 then
        return false, "Already owned"
    end
    
    if self.dataManager:spendCoins(petData.cost) then
        self.dataManager:addPet(petId)
        return true, "Pet unlocked successfully"
    end
    
    return false, "Not enough coins"
end

function PetManager:buyEgg(eggType)
    local eggData = PetCatalog.EGG_TYPES[eggType]
    if not eggData then
        return false, "Invalid egg type"
    end
    
    if not self.dataManager:spendCoins(eggData.cost) then
        return false, "Not enough coins"
    end
    
    -- Roll for pet based on drop rates
    local roll = math.random(1, 100)
    local cumulative = 0
    local selectedPet = nil
    
    for petId, rate in pairs(eggData.dropRates) do
        cumulative = cumulative + rate * 100
        if roll <= cumulative then
            selectedPet = petId
            break
        end
    end
    
    if not selectedPet then
        selectedPet = eggData.possiblePets[1]
    end
    
    self.dataManager:addPet(selectedPet)
    return true, selectedPet
end

function PetManager:equipPet(petId)
    local petData = PetCatalog.PET_DEFINITIONS[petId]
    if not petData then
        return false, "Invalid pet"
    end
    
    local pets = self.dataManager:getPets()
    if not pets[petId] or pets[petId] <= 0 then
        return false, "Pet not owned"
    end
    
    if self.dataManager:equipPet(petId) then
        return true, "Pet equipped successfully"
    end
    
    return false, "Failed to equip pet"
end

function PetManager:getAvailablePets()
    local available = {}
    for petId, petData in pairs(PetCatalog.PET_DEFINITIONS) do
        local owned = self.dataManager:getPets()[petId] or 0
        table.insert(available, {
            id = petId,
            name = petData.name,
            rarity = petData.rarity,
            multiplier = petData.multiplier,
            cost = petData.cost,
            owned = owned > 0,
            equipped = self.dataManager:getEquippedPet() == petId
        })
    end
    return available
end

function PetManager:getOwnedPets()
    local owned = {}
    for petId, count in pairs(self.dataManager:getPets()) do
        if count > 0 then
            local petData = PetCatalog.PET_DEFINITIONS[petId]
            table.insert(owned, {
                id = petId,
                name = petData.name,
                rarity = petData.rarity,
                multiplier = petData.multiplier,
                count = count,
                equipped = self.dataManager:getEquippedPet() == petId
            })
        end
    end
    return owned
end

function PetManager:getMultiplier()
    return self.dataManager:calculateMultiplier()
end

function PetManager:getAuraColor()
    local equippedPet = self.dataManager:getEquippedPet()
    if not equippedPet then
        return Color3.fromRGB(255, 255, 255)
    end
    
    local petData = PetCatalog.PET_DEFINITIONS[equippedPet]
    if not petData then
        return Color3.fromRGB(255, 255, 255)
    end
    
    local rarityData = PetCatalog.PET_RARITIES[petData.rarity]
    return rarityData.auraColor
end

function PetManager:canAffordPet(petId)
    local petData = PetCatalog.PET_DEFINITIONS[petId]
    if not petData then
        return false
    end
    return self.dataManager:hasEnoughCoins(petData.cost)
end

function PetManager:canBuyEgg(eggType)
    local eggData = PetCatalog.EGG_TYPES[eggType]
    if not eggData then
        return false
    end
    return self.dataManager:hasEnoughCoins(eggData.cost)
end

return PetManager