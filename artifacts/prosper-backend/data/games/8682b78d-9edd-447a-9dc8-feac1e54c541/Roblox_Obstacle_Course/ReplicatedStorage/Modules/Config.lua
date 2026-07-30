-- ReplicatedStorage/Modules/Config.lua

-- Define the config module
local config = {}

-- Set the stage count
config.stageCount = 10

-- Set the respawn delay
config.respawnDelay = 5

-- Set the time limits
config.timeLimits = {
    [1] = 60,
    [2] = 90,
    [3] = 120,
    [4] = 150,
    [5] = 180,
    [6] = 210,
    [7] = 240,
    [8] = 270,
    [9] = 300,
    [10] = 330
}

-- Return the config module
return config