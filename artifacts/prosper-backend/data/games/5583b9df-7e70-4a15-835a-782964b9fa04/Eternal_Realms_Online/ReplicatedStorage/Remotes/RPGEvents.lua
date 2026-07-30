-- @file RPGEvents.lua
-- @brief RemoteEvents for combat, quests, inventory

local RemoteEvents = {}
RemoteEvents.__index = RemoteEvents

function RemoteEvents:new()
    local instance = setmetatable({}, RemoteEvents)
    return instance
end

function RemoteEvents:OnHit(player: Player, attacker: Player, damage: number)
    -- Emit OnHit event
    game.ReplicatedStorage.Remotes.RPGEvents.OnHit:FireServer(player, attacker, damage)
end

function RemoteEvents:OnDeath(player: Player)
    -- Emit OnDeath event
    game.ReplicatedStorage.Remotes.RPGEvents.OnDeath:FireServer(player)
end

function RemoteEvents:OnQuestComplete(player: Player, questId: string)
    -- Emit OnQuestComplete event
    game.ReplicatedStorage.Remotes.RPGEvents.OnQuestComplete:FireServer(player, questId)
end

function RemoteEvents:OnQuestStart(player: Player, questId: string)
    -- Emit OnQuestStart event
    game.ReplicatedStorage.Remotes.RPGEvents.OnQuestStart:FireServer(player, questId)
end

function RemoteEvents:OnPickupItem(player: Player, itemId: string)
    -- Emit OnPickupItem event
    game.ReplicatedStorage.Remotes.RPGEvents.OnPickupItem:FireServer(player, itemId)
end

function RemoteEvents:OnDropItem(player: Player, itemId: string)
    -- Emit OnDropItem event
    game.ReplicatedStorage.Remotes.RPGEvents.OnDropItem:FireServer(player, itemId)
end

function RemoteEvents:OnEquipItem(player: Player, itemId: string)
    -- Emit OnEquipItem event
    game.ReplicatedStorage.Remotes.RPGEvents.OnEquipItem:FireServer(player, itemId)
end

local remoteEvents = RemoteEvents:new()

-- Connect to RemoteEvents
game.ReplicatedStorage.Remotes.RPGEvents.OnHit:Connect(remoteEvents.OnHit)
game.ReplicatedStorage.Remotes.RPGEvents.OnDeath:Connect(remoteEvents.OnDeath)
game.ReplicatedStorage.Remotes.RPGEvents.OnQuestComplete:Connect(remoteEvents.OnQuestComplete)
game.ReplicatedStorage.Remotes.RPGEvents.OnQuestStart:Connect(remoteEvents.OnQuestStart)
game.ReplicatedStorage.Remotes.RPGEvents.OnPickupItem:Connect(remoteEvents.OnPickupItem)
game.ReplicatedStorage.Remotes.RPGEvents.OnDropItem:Connect(remoteEvents.OnDropItem)
game.ReplicatedStorage.Remotes.RPGEvents.OnEquipItem:Connect(remoteEvents.OnEquipItem)