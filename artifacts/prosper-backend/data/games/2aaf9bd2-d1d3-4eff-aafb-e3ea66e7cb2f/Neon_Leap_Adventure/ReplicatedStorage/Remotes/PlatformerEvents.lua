--!strict
--[[
	Neon Leap Adventure - Remote Events Initialization
	Creates necessary RemoteEvents for client-server communication.
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RemotesFolder = ReplicatedStorage:FindFirstChild("Remotes")

if not RemotesFolder then
	RemotesFolder = Instance.new("Folder")
	RemotesFolder.Name = "Remotes"
	RemotesFolder.Parent = ReplicatedStorage
end

local Events = {
	CollectItem = Instance.new("RemoteEvent"),
	RequestCheckpoint = Instance.new("RemoteEvent"),
	PlayerDied = Instance.new("RemoteEvent"),
	UpdateTimer = Instance.new("RemoteEvent"),
	GameComplete = Instance.new("RemoteEvent"),
}

for _, event in pairs(Events) do
	event.Name = event.Name
	event.Parent = RemotesFolder
end

-- Expose events for other modules
return Events