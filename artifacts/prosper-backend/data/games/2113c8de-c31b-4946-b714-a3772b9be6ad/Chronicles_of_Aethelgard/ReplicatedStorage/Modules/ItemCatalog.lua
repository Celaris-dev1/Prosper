-- @module ItemCatalog
-- @description All item definitions: weapons, armor, consumables

local ItemCatalog = {}

ItemCatalog.ITEM_DEFINITIONS = {
    ["Sword"] = {
        ["Name"] = "Sword",
        ["Description"] = "A basic sword",
        ["Damage"] = 10
    },
    ["Shield"] = {
        ["Name"] = "Shield",
        ["Description"] = "A basic shield",
        ["Defense"] = 10
    },
    ["HealthPotion"] = {
        ["Name"] = "Health Potion",
        ["Description"] = "Restores 100 health",
        ["Healing"] = 100
    },
    ["ManaPotion"] = {
        ["Name"] = "Mana Potion",
        ["Description"] = "Restores 50 mana",
        ["Restoration"] = 50
    }
}

return ItemCatalog