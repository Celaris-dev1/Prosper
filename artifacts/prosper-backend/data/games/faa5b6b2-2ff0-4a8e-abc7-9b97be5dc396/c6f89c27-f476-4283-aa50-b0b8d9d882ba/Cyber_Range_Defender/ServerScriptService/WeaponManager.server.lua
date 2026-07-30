local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Modules.Config)

local function onHit(hit)
    if hit.Parent:FindFirstChild("Humanoid") then
        local playerData = DataManager:loadPlayerData(hit.Parent.Owner.UserId)
        if playerData then
            playerData.kills = playerData.kills + 1
            DataManager:savePlayerData(playerData)
        end
        hit.Parent.Humanoid:TakeDamage(Config.playerDamage)
    end
end

game.Workspace:WaitForChild("ShootingRange"):GetDescendants():Connect(onHit)