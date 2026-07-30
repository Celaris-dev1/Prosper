-- Configuration module for Realm Walker Chronicles
local Config = {}

-- Stats formulas
Config.StatsFormulas = {
    ["Strength"] = function(level)
        return level * 2
    end,
    ["Agility"] = function(level)
        return level * 3
    end,
    ["Intelligence"] = function(level)
        return level * 4
    end,
}

-- XP table
Config.XPTable = {
    [1] = 100,
    [2] = 200,
    [3] = 300,
    [4] = 400,
    [5] = 500,
}

-- Item definitions constants
Config.ItemDefinitions = {
    ["Sword"] = {
        ["Name"] = "Sword",
        ["Description"] = "A basic sword.",
        ["Stats"] = {
            ["Strength"] = 10,
            ["Agility"] = 5,
            ["Intelligence"] = 0,
        },
    },
    ["Shield"] = {
        ["Name"] = "Shield",
        ["Description"] = "A basic shield.",
        ["Stats"] = {
            ["Strength"] = 5,
            ["Agility"] = 10,
            ["Intelligence"] = 0,
        },
    },
}

return Config