local ReplicatedStorage = game:GetService("ReplicatedStorage")

local PlayerData = {
    new = function(player)
        return {
            UserId = player.UserId,
            kills = 0,
            score = 0
        }
    end
}

return PlayerData