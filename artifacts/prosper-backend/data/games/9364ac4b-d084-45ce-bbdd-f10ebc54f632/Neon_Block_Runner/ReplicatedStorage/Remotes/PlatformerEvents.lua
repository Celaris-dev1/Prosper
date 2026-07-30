--!strict
-- Initializes RemoteEvents for Platformer Mechanics
-- Ensures all necessary communication channels exist

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")

local FolderName = "Remotes"
local Folder = ReplicatedStorage:FindFirstChild(FolderName)

if not Folder then
	Folder = Instance.new("Folder")
	Folder.Name = FolderName
	Folder.Parent = ReplicatedStorage
end

local Events = {}

local function CreateRemote(name: string): RemoteEvent
	local existing = Folder:FindFirstChild(name)
	if existing then
		return existing
	end
	
	local newEvent = Instance.new("RemoteEvent")
	newEvent.Name = name
	newEvent.Parent = Folder
	return newEvent
end

-- Define Remote Events
Events.CollectCoin = CreateRemote("CollectCoin")
Events.RequestJump = CreateRemote("RequestJump")
Events.CheckpointReached = CreateRemote("CheckpointReached")
Events.LevelComplete = CreateRemote("LevelComplete")
Events.PlayerDied = CreateRemote("PlayerDied")
Events.UpdateHUD = CreateRemote("UpdateHUD")
Events.SyncCheckpoint = CreateRemote("SyncCheckpoint")

print("[PlatformerEvents] RemoteEvents initialized successfully.")