local ItemCatalog = {}

ItemCatalog.__index = ItemCatalog

function ItemCatalog.new()
    local instance = setmetatable({}, ItemCatalog)
    return instance
end

local function getItemDefinitions()
    local items = {}
    items.Weapon = {
        Name = "Sword",
        Damage = 10,
        Rarity = "Common"
    }
    items.Armor = {
        Name = "Leather Armor",
        Defense = 5,
        Rarity = "Common"
    }
    items.Consumable = {
        Name = "Health Potion",
        Effect = "Heal 10 HP",
        Rarity = "Common"
    }
    return items
end

local function init()
    local items = getItemDefinitions()
    return items
end

local items = init()