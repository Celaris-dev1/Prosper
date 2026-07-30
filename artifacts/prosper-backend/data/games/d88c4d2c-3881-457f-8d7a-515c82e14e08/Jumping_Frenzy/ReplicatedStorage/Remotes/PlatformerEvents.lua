--!strict
--[[
	PlatformerEvents.lua
	Creates and manages RemoteEvents for client-server communication.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Path = "Remotes/PlatformerEvents"

local Events = {}

-- Helper to create RemoteEvent safely
local function CreateRemote(name: string): RemoteEvent
	local event = Instance.new("RemoteEvent")
	event.Name = name
	event.Parent = ReplicatedStorage
	return event
end

-- Define Events
Events.LevelComplete = CreateRemote("LevelComplete")
Events.CollectItem = CreateRemote("CollectItem")
Events.TakeDamage = CreateRemote("TakeDamage")
Events.ResetLevel = CreateRemote("ResetLevel")
Events.UpdateHUD = CreateRemote("UpdateHUD")

return Events