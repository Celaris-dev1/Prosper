--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Remotes = ReplicatedStorage:WaitForChild("Remotes")
local MPEvents = Remotes:WaitForChild("MPEvents"):WaitForChild("Party")

type PartyMember = {
	UserId: number,
	Name: string,
	HealthPercent: number
}

local Parties: {[number]: {LeaderId: number, Members: {PartyMember}}} = {}

local function createParty(leader: Player)
	Parties[leader.UserId] = {
		LeaderId = leader.UserId,
		Members = {{UserId = leader.UserId, Name = leader.Name, HealthPercent = 100}}
	}
	MPEvents.PartyCreated:FireClient(leader, leader.UserId)
end

local function joinParty(inviter: Player, invitee: Player)
	local party = Parties[inviter.UserId]
	if not party then return end
	
	table.insert(party.Members, {
		UserId = invitee.UserId,
		Name = invitee.Name,
		HealthPercent = 100
	})
	
	MPEvents.MemberJoined:FireClient(invitee, inviter.UserId)
	MPEvents.MemberListUpdated:FireAllClients(party)
end

local function leaveParty(player: Player)
	local party = Parties[player.UserId]
	if not party then return end
	
	-- Remove member
	for i, member in ipairs(party.Members) do
		if member.UserId == player.UserId then
			table.remove(party.Members, i)
			break
		end
	end
	
	if #party.Members == 0 then
		Parties[player.UserId] = nil
	else
		MPEvents.MemberLeft:FireAllClients(player.UserId)
	end
end

MPEvents.OnServerEvent:Connect(function(player, action, data)
	if action == "Create" then
		createParty(player)
	elseif action == "Invite" then
		local invitee = Players:GetPlayerByUserId(data.TargetId)
		if invitee then joinParty(player, invitee) end
	elseif action == "Leave" then
		leaveParty(player)
	end
end)

print("PartyManager initialized.")