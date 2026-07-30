--[=[
	@class PlatformerEvents
	Manages RemoteEvents for client-server communication.
]=]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Path = "Remotes"

local PlatformerEvents = {}

-- Define Remote Events
local EventNames = {
	Jump = "Jump",
	Dash = "Dash",
	CollectItem = "CollectItem",
	LevelComplete = "LevelComplete",
	CheckpointReached = "CheckpointReached",
	PlayerDeath = "PlayerDeath",
	RequestLevelData = "RequestLevelData"
}

for eventName, _ in pairs(EventNames) do
	local remote = Instance.new("RemoteEvent")
	remote.Name = eventName
	remote.Parent = ReplicatedStorage
end

function PlatformerEvents.Get(eventName: string): RemoteEvent?
	return ReplicatedStorage:FindFirstChild(eventName) :: RemoteEvent?
end

function PlatformerEvents.FireClient(player: Player, eventName: string, ...)
	local event = PlatformerEvents.Get(eventName)
	if event then
		event:FireClient(player, ...)
	end
end

function PlatformerEvents.FireAllClients(eventName: string, ...)
	local event = PlatformerEvents.Get(eventName)
	if event then
		event:FireAllClients(...)
	end
end

return PlatformerEvents