local Config = {}

Config.__index = Config

function Config.new()
    local instance = setmetatable({}, Config)
    return instance
end

local function getStatsFormulas()
    local formulas = {}
    formulas.LevelUp = function(level, xp)
        return level + 1, xp + 100
    end
    formulas.XPToLevel = function(xp)
        return math.floor(xp / 100) + 1
    end
    return formulas
end

local function getXPTable()
    local table = {}
    for i = 1, 100 do
        table[i] = i * 100
    end
    return table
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
    local statsFormulas = getStatsFormulas()
    local xptable = getXPTable()
    local items = getItemDefinitions()
    return statsFormulas, xptable, items
end

local statsFormulas, xptable, items = init()