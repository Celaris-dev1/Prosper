--!strict
--[[
	Remote Event Definitions for Platformer Communication
	Server Authority Pattern
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Path = "Remotes"

-- Ensure directory exists
local RemotesFolder = ReplicatedStorage:FindFirstChild(Path)
if not RemotesFolder then
	RemotesFolder = Instance.new("Folder")
	RemotesFolder.Name = Path
	RemotesFolder.Parent = ReplicatedStorage
end

local Events = {}

-- Define Remote Events
local function CreateRemote(name: string): RemoteEvent
	local remote = Instance.new("RemoteEvent")
	remote.Name = name
	remote.Parent = RemotesFolder
	return remote
end

Events.JumpRequest = CreateRemote("JumpRequest")
Events.DashRequest = CreateRemote("DashRequest")
Events.CollectItem = CreateRemote("CollectItem")
Events.LevelComplete = CreateRemote("LevelComplete")
Events.PlayerDeath = CreateRemote("PlayerDeath")
Events.Respawn = CreateRemote("Respawn")

return Events