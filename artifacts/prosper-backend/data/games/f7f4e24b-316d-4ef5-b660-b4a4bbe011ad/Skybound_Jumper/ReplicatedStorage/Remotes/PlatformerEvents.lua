--[=[
	@class PlatformerEvents
	Manages RemoteEvents for communication between Client and Server.
]=]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local PlatformerEvents = {}

-- Define Event Names
local EVENT_NAMES = {
	RequestDash = "RequestDash",
	RequestDoubleJump = "RequestDoubleJump",
	CollideCollectible = "CollideCollectible",
	TriggerCheckpoint = "TriggerCheckpoint",
	PlayerDied = "PlayerDied",
	GetGameState = "GetGameState",
	UpdateGameState = "UpdateGameState",
}

-- Create RemoteEvents
for eventName, _ in pairs(EVENT_NAMES) do
	local eventInstance = Instance.new("RemoteEvent")
	eventInstance.Name = eventName
	eventInstance.Parent = ReplicatedStorage
end

-- Helper to get an event
function PlatformerEvents.Get(eventName: string): RemoteEvent?
	return ReplicatedStorage:FindFirstChild(eventName) :: RemoteEvent?
end

return PlatformerEvents