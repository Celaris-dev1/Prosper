--[[
	PlatformerEvents.lua
	ModuleScript to initialize and expose RemoteEvents for communication.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage:FindFirstChild("Modules"):FindFirstChild("Config"))

local Events = {}

-- Function to ensure RemoteEvents exist
local function ensureRemote(name)
	local remote = ReplicatedStorage:FindFirstChild(name)
	if not remote then
		remote = Instance.new("RemoteEvent")
		remote.Name = name
		remote.Parent = ReplicatedStorage
	end
	return remote
end

-- Initialize Remotes
Events.Jump = ensureRemote("JumpRequest")
Events.CollectItem = ensureRemote("CollectItem")
Events.PlayerDie = ensureRemote("PlayerDied")
Events.LevelComplete = ensureRemote("LevelComplete")
Events.Respawn = ensureRemote("Respawn")

-- Return the table of events
return Events