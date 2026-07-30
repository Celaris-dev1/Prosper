--!strict
--[[
	Remote Event Manager for Neon Platformer Run
	Ensures consistent RemoteEvent creation and access.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage:WaitForChild("Modules"):WaitForChild("Config"))

local Remotes = {}

-- Helper to get or create RemoteEvent
local function GetOrCreateRemote(name: string): RemoteEvent
	local remote = ReplicatedStorage:FindFirstChild(name)
	if not remote then
		remote = Instance.new("RemoteEvent")
		remote.Name = name
		remote.Parent = ReplicatedStorage
	end
	return remote :: RemoteEvent
end

-- Define Events
Remotes.RequestJump = GetOrCreateRemote("RequestJump")
Remotes.RequestDash = GetOrCreateRemote("RequestDash")
Remotes.CollectItem = GetOrCreateRemote("CollectItem")
Remotes.CheckpointReached = GetOrCreateRemote("CheckpointReached")
Remotes.Respawn = GetOrCreateRemote("Respawn")
Remotes.UpdateUI = GetOrCreateRemote("UpdateUI")

-- Return the module table
return Remotes