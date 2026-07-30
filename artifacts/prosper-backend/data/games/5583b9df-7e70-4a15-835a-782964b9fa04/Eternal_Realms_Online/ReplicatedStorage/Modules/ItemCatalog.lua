-- @file ItemCatalog.lua
-- @brief All item definitions: weapons, armor, consumables

local ItemCatalog = {}
ItemCatalog.__index = ItemCatalog

function ItemCatalog:new()
    local instance = setmetatable({}, ItemCatalog)
    return instance
end

function ItemCatalog:GetItemDefinitions()
    -- Return item definitions
    return {
        Sword = {
            Damage = 10,
            Rarity = "Common"
        },
        Shield = {
            Defense = 5,
            Rarity = "Uncommon"
        },
        HealthPotion = {
            Healing = 20,
            Rarity = "Rare"
        },
        ManaPotion = {
            ManaRestoration = 10,
            Rarity = "Uncommon"
        }
    }
end

local itemCatalog = ItemCatalog:new()

-- Return item catalog
return itemCatalog