local GameManager = {}
GameManager.__index = GameManager

-- Dependencies
local Config = require(script.Parent.Parent.ReplicatedStorage.Modules.Config)
local EnemyAI = require(script.Parent.EnemyAI)
local WeaponManager = require(script.Parent.WeaponManager)
local DataManager = require(script.Parent.DataManager)
local LeaderboardManager = require(script.Parent.LeaderboardManager)

-- Services
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

-- State
local gameState = {
	wave = 1,
	score = 0,
	isPlaying = false,
	enemiesAlive = 0,
	totalEnemies = 0
}

function GameManager.new()
	local self = setmetatable({}, GameManager)
	self.waveTimer = nil
	self.spawnTimer = nil
	return self
end

function GameManager:StartRound(player)
	if gameState.isPlaying then return end
	
	gameState.isPlaying = true
	gameState.score = 0
	gameState.wave = 1
	
	-- Notify clients
	local remote = ReplicatedStorage:FindFirstChild("GameEvents")
	if remote then
		remote:FireAllClients("RoundStarted", gameState.wave)
	end
	
	task.spawn(function()
		while gameState.isPlaying do
			self:SpawnWave()
			self:WaitForWaveClear()
			
			if gameState.isPlaying then
				gameState.wave += 1
				-- Boss Logic
				if gameState.wave % 3 == 0 then
					self:SpawnBoss()
				else
					self:SpawnWave()
				end
			end
		end
	end)
end

function GameManager:SpawnWave()
	local waveSize = Config.WAVE_SIZE[math.min(gameState.wave, #Config.WAVE_SIZE)]
	if not waveSize then waveSize = 5 end -- Fallback
	
	gameState.totalEnemies = waveSize
	gameState.enemiesAlive = waveSize
	
	for i = 1, waveSize do
		task.spawn(function()
			EnemyAI.SpawnEnemy(Config.ENEMY_TYPES[math.random(1, #CONFIG.ENEMY_TYPES)])
		end)
		task.wait(Config.SPAWN_INTERVAL)
	end
end

function GameManager:SpawnBoss()
	task.spawn(function()
		EnemyAI.SpawnBoss()
	end)
end

function GameManager:WaitForWaveClear()
	while gameState.enemiesAlive > 0 and gameState.isPlaying do
		task.wait(1)
	end
end

function GameManager:EndRound(success)
	gameState.isPlaying = false
	
	if success then
		DataManager.SaveScore(gameState.score)
		LeaderboardManager.UpdateLeaderboard()
	end
	
	-- Notify clients
	local remote = ReplicatedStorage:FindFirstChild("GameEvents")
	if remote then
		remote:FireAllClients("RoundEnded", success, gameState.score)
	end
end

function GameManager:OnPlayerAdded(player)
	player.CharacterAdded:Connect(function(character)
		character:WaitForChild("Humanoid").Died:Connect(function()
			self:HandlePlayerDeath(player)
		end)
	end)
end

function GameManager:HandlePlayerDeath(player)
	if gameState.isPlaying then
		-- Penalty logic could go here
		DataManager.DecrementLives(player.UserId)
	end
end

return GameManager