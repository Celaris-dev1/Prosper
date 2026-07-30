-- @file MPEvents.lua
-- @brief RemoteEvents for party, trade, guild

local RemoteEvents = {}
RemoteEvents.__index = RemoteEvents

function RemoteEvents:new()
    local instance = setmetatable({}, RemoteEvents)
    return instance
end

function RemoteEvents:OnCreateParty(player: Player)
    -- Emit OnCreateParty event
    game.ReplicatedStorage.Remotes.MPEvents.OnCreateParty:FireServer(player)
end

function RemoteEvents:OnJoinParty(player: Player, partyId: string)
    -- Emit OnJoinParty event
    game.ReplicatedStorage.Remotes.MPEvents.OnJoinParty:FireServer(player, partyId)
end

function RemoteEvents:OnLeaveParty(player: Player, partyId: string)
    -- Emit OnLeaveParty event
    game.ReplicatedStorage.Remotes.MPEvents.OnLeaveParty:FireServer(player, partyId)
end

function RemoteEvents:OnStartTrade(player1: Player, player2: Player)
    -- Emit OnStartTrade event
    game.ReplicatedStorage.Remotes.MPEvents.OnStartTrade:FireServer(player1, player2)
end

function RemoteEvents:OnOfferItem(tradeId: string, itemId: string)
    -- Emit OnOfferItem event
    game.ReplicatedStorage.Remotes.MPEvents.OnOfferItem:FireServer(tradeId, itemId)
end

function RemoteEvents:OnAcceptTrade(tradeId: string)
    -- Emit OnAcceptTrade event
    game.ReplicatedStorage.Remotes.MPEvents.OnAcceptTrade:FireServer(tradeId)
end

local remoteEvents = RemoteEvents:new()

-- Connect to RemoteEvents
game.ReplicatedStorage.Remotes.MPEvents.OnCreateParty:Connect(remoteEvents.OnCreateParty)
game.ReplicatedStorage.Remotes.MPEvents.OnJoinParty:Connect(remoteEvents.OnJoinParty)
game.ReplicatedStorage.Remotes.MPEvents.OnLeaveParty:Connect(remoteEvents.OnLeaveParty)
game.ReplicatedStorage.Remotes.MPEvents.OnStartTrade:Connect(remoteEvents.OnStartTrade)
game.ReplicatedStorage.Remotes.MPEvents.OnOfferItem:Connect(remoteEvents.OnOfferItem)
game.ReplicatedStorage.Remotes.MPEvents.OnAcceptTrade:Connect(remoteEvents.OnAcceptTrade)