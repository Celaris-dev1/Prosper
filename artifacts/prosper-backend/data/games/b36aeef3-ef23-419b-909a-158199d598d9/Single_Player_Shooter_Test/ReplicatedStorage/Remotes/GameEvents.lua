--[=[
	@module GameEvents
	@description Centralized RemoteEvent definitions for client-server communication.
]=]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage:WaitForChild("Modules"):WaitForChild("Config"))

local Remotes = ReplicatedStorage:FindFirstChild("Remotes")
if not Remotes then
	Remotes = Instance.new("Folder")
	Remotes.Name = "Remotes"
	Remotes.Parent = ReplicatedStorage
end

local GameEvents = {}

-- Define RemoteEvents
local ShootEvent = Instance.new("RemoteEvent")
ShootEvent.Name = "Shoot"
ShootEvent.Parent = Remotes

local DamageEvent = Instance.new("RemoteEvent")
DamageEvent.Name = "Damage"
DamageEvent.Parent = Remotes

local UpdateUIEvent = Instance.new("RemoteEvent")
UpdateUIEvent.Name = "UpdateUI"
UpdateUIEvent.Parent = Remotes

local GameStartEvent = Instance.new("RemoteEvent")
GameStartEvent.Name = "GameStart"
GameStartEvent.Parent = Remotes

local GameEndEvent = Instance.new("RemoteEvent")
GameEndEvent.Name = "GameEnd"
GameEndEvent.Parent = Remotes

-- Define RemoteFunctions
local GetPlayerDataFunc = Instance.new("RemoteFunction")
GetPlayerDataFunc.Name = "GetPlayerData"
GetPlayerDataFunc.Parent = Remotes

return {
	Shoot = ShootEvent,
	Damage = DamageEvent,
	UpdateUI = UpdateUIEvent,
	GameStart = GameStartEvent,
	GameEnd = GameEndEvent,
	GetPlayerData = GetPlayerDataFunc,
}