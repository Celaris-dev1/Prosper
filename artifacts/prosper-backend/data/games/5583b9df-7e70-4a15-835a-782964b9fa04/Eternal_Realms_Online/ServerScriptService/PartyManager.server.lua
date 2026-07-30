-- @file PartyManager.server.lua
-- @brief Party formation, shared XP, group quests

local PartyManager = {}
PartyManager.__index = PartyManager

function PartyManager:new()
    local instance = setmetatable({}, PartyManager)
    return instance
end

function PartyManager:CreateParty(player: Player)
    -- Handle party creation
    local party = {}
    party.Players = {}
    party.XP = 0
    party.Quests = {}
    DataStoreService:SetPartyData(player.UserId, party)
end

function PartyManager:JoinParty(player: Player, partyId: string)
    -- Handle party join
    local party = DataStoreService:GetPartyData(partyId)
    party.Players[player.UserId] = true
    DataStoreService:SetPartyData(partyId, party)
end

function PartyManager:LeaveParty(player: Player, partyId: string)
    -- Handle party leave
    local party = DataStoreService:GetPartyData(partyId)
    party.Players[player.UserId] = nil
    DataStoreService:SetPartyData(partyId, party)
end

local partyManager = PartyManager:new()

-- Connect to RemoteEvents
game.ReplicatedStorage.Remotes.MPEvents.OnCreateParty:Connect(partyManager.CreateParty)
game.ReplicatedStorage.Remotes.MPEvents.OnJoinParty:Connect(partyManager.JoinParty)
game.ReplicatedStorage.Remotes.MPEvents.OnLeaveParty:Connect(partyManager.LeaveParty)