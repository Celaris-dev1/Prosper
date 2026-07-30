local Config = {}
Config.__index = Config

function Config:new()
    local instance = setmetatable({}, Config)
    instance.stageCount = 10
    instance.respawnDelay = 5
    instance.timeLimit = 60
    return instance
end

return Config