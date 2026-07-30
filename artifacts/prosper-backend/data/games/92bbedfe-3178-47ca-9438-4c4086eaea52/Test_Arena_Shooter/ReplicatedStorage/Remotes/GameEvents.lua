--!strict
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GameEvents = {}

local function createRemote(name: string)
	local remote = Instance.new("RemoteEvent")
	remote.Name = name
	remote.Parent = ReplicatedStorage
	return remote
end

local function createFunction(name: string)
	local func = Instance.new("RemoteFunction")
	func.Name = name
	func.Parent = ReplicatedStorage
	return func
end

GameEvents.RoundStarted = createRemote("RoundStarted")
GameEvents.ScoreUpdate = createRemote("ScoreUpdate")
GameEvents.GameOver = createRemote("GameOver")
GameEvents.GetLeaderboard = createFunction("GetLeaderboard")
GameEvents.RequestSave = createFunction("RequestSave")

return GameEvents