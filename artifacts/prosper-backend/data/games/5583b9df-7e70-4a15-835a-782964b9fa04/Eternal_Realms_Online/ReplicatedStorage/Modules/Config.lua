-- @file Config.lua
-- @brief Stats formulas, XP table, item definitions

local Config = {}
Config.__index = Config

function Config:new()
    local instance = setmetatable({}, Config)
    return instance
end

function Config:GetStatsFormulas()
    -- Return stats formulas
    return {
        Strength = 1.2,
        Agility = 1.5,
        Intelligence = 1.8
    }
end

function Config:GetXPTable()
    -- Return XP table
    return {
        [1] = 100,
        [2] = 200,
        [3] = 300,
        [4] = 400,
        [5] = 500
    }
end

function Config:GetItemDefinitions()
    -- Return item definitions
    return {
        Sword = {
            Damage = 10,
            Rarity = "Common"
        },
        Shield = {
            Defense = 5,
            Rarity = "Uncommon"
        }
    }
end

local config = Config:new()

-- Return config
return config