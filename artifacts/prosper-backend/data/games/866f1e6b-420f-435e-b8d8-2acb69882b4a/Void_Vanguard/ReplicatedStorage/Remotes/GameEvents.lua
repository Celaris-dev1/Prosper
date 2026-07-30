-- ModuleScript defining RemoteEvent and RemoteFunction instances
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GameEvents = {}

-- Create RemoteEvents if they don't exist
if not ReplicatedStorage:FindFirstChild("GameEvents") then
	local container = Instance.new("Folder")
	container.Name = "GameEvents"
	container.Parent = ReplicatedStorage
	
	-- Round Started
	local roundStarted = Instance.new("RemoteEvent")
	roundStarted.Name = "RoundStarted"
	roundStarted.Parent = container
	
	-- Round Ended
	local roundEnded = Instance.new("RemoteEvent")
	roundEnded.Name = "RoundEnded"
	roundEnded.Parent = container
	
	-- Leaderboard Updated
	local leaderboardUpdated = Instance.new("RemoteEvent")
	leaderboardUpdated.Name = "LeaderboardUpdated"
	leaderboardUpdated.Parent = container
	
	-- Damage Received
	local damageReceived = Instance.new("RemoteEvent")
	damageReceived.Name = "DamageReceived"
	damageReceived.Parent = container
	
	GameEvents.Container = container
else
	GameEvents.Container = ReplicatedStorage:FindFirstChild("GameEvents")
end

return GameEvents