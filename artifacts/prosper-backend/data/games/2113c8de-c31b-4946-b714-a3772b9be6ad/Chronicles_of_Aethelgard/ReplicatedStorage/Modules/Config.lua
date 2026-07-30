-- @module Config
-- @description Stats formulas, XP table, item definitions

local Config = {}

Config.XP_TABLE = {
    [1] = 100,
    [2] = 200,
    [3] = 300,
    [4] = 400,
    [5] = 500,
    [6] = 600,
    [7] = 700,
    [8] = 800,
    [9] = 900,
    [10] = 1000
}

Config.STATS_FORMULAS = {
    ["Health"] = function(level: number) return level * 10 end,
    ["Mana"] = function(level: number) return level * 5 end,
    ["Stamina"] = function(level: number) return level * 10 end
}

Config.ITEM_DEFINITIONS = {
    ["Sword"] = {
        ["Name"] = "Sword",
        ["Description"] = "A basic sword",
        ["Damage"] = 10
    },
    ["Shield"] = {
        ["Name"] = "Shield",
        ["Description"] = "A basic shield",
        ["Defense"] = 10
    }
}

return Config