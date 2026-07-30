--[=[
	@module GameManager
	@description Round loop, wave spawning, game state machine.
]=]

local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Remotes = require(ReplicatedStorage.Remotes.GameEvents)
local Config = require(ReplicatedStorage.Modules.Config)
local DataManager = require(script.Parent.DataManager)

local GameState = {
	CurrentWave = 1,
	IsRunning = false,
	ActiveEnemies = {},
	LastWaveTime = 0,
}

local function InitializeGame(player: Player)
	GameState.IsRunning = true
	GameState.CurrentWave = 1
	GameState.ActiveEnemies = {}
	
	-- Reset Player Stats
	local data = DataManager.GetCachedData(player.UserId)
	if data then
		data.Score = 0
		data.Kills = 0
		data.WaveReached = 1
	end
	
	Remotes.GameStart:FireClient(player)
	StartWave()
end

local function StartWave()
	print("Starting Wave " .. GameState.CurrentWave)
	local count = Config.Wave.BaseSize + ((GameState.CurrentWave - 1) * Config.Wave.Increment)
	
	for i = 1, count do
		task.spawn(function()
			task.wait(Config.Wave.SpawnDelay)
			SpawnEnemy()
		end)
	end
	
	GameState.LastWaveTime = tick()
end

local function SpawnEnemy()
	if not GameState.IsRunning then return end
	
	local enemyTemplate = Instance.new("Model")
	local head = Instance.new("Part")
	head.Name = "Head"
	head.Size = Vector3.new(2, 2, 2)
	head.Material = Enum.Material.Neon
	head.BrickColor = BrickColor.new("Bright red")
	head.Position = Vector3.new(math.random(-50, 50), 5, math.random(-50, 50))
	head.Anchored = true
	head.CanCollide = false
	
	local humanoid = Instance.new("Humanoid")
	humanoid.Parent = head
	humanoid.Health = Config.Enemy.Health
	humanoid.MaxHealth = Config.Enemy.Health
	
	enemyTemplate.PrimaryPart = head
	enemyTemplate.Parent = Workspace
	
	local enemyId = head:GetObjectId()
	GameState.ActiveEnemies[enemyId] = {
		Model = enemyTemplate,
		Health = Config.Enemy.Health,
		Target = nil,
	}
	
	-- Cleanup on destroy
	head.Destroying:Connect(function()
		GameState.ActiveEnemies[enemyId] = nil
	end)
end

local function EndGame(player: Player)
	GameState.IsRunning = false
	Remotes.GameEnd:FireClient(player)
	
	-- Save Data
	local data = DataManager.GetCachedData(player.UserId)
	if data then
		data.BestWave = math.max(data.BestWave, GameState.CurrentWave)
		DataManager.SaveData(player)
		DataManager.UpdateLeaderboard(player)
	end
end

RunService.Heartbeat:Connect(function()
	if not GameState.IsRunning then return end
	
	local player = Players:GetPlayers()[1]
	if not player then return end
	
	-- Check Wave Progress
	if #GameState.ActiveEnemies == 0 then
		GameState.CurrentWave += 1
		task.wait(Config.Wave.WaveInterval)
		StartWave()
	end
end)

Players.PlayerAdded:Connect(function(player)
	InitializeGame(player)
end)

Players.PlayerRemoving:Connect(function(player)
	if GameState.IsRunning then
		EndGame(player)
	end
end)

return {
	State = GameState,
}