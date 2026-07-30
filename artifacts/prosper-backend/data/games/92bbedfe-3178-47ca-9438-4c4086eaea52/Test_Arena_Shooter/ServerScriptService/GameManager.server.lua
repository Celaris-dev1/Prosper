--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Modules.Config)
local GameEvents = require(ReplicatedStorage.Remotes.GameEvents)

type GameState = "Waiting" | "Playing" | "GameOver"

local GameManager = {}
GameManager.__index = GameManager

local gameState: GameState = "Waiting"
local currentWave: number = 1
local score: number = 0
local activeEnemies: table = {}

function GameManager:init()
	Players.PlayerAdded:Connect(function(player: Player)
		self:onPlayerJoin(player)
	end)
	
	Players.PlayerRemoving:Connect(function(player: Player)
		self:onPlayerLeave(player)
	end)
	
	-- Start round after delay
	task.spawn(function()
		task.wait(Config.WAIT_TIME_BEFORE_ROUND)
		self:startRound()
	end)
end

function GameManager:startRound()
	if gameState == "Playing" then return end
	
	gameState = "Playing"
	currentWave = 1
	score = 0
	
	GameEvents.RoundStarted:FireAllClients(currentWave)
	
	self:spawnWave(currentWave)
end

function GameManager:spawnWave(waveNumber: number)
	local enemyCount = Config.ENEMY_SPAWN_BASE + (waveNumber * Config.ENEMY_SCALING)
	for i = 1, enemyCount do
		task.spawn(function()
			task.wait(0.5) -- Stagger spawns
			local enemy = self:createEnemy()
			if enemy then
				table.insert(activeEnemies, enemy)
			end
		end)
	end
end

function GameManager:createEnemy(): Model?
	-- Placeholder for enemy creation logic
	-- In production, load from Workspace or clone from Template
	return nil 
end

function GameManager:onPlayerJoin(player: Player)
	-- Initialize player data
	player:SetAttribute("Score", 0)
	player:SetAttribute("Kills", 0)
end

function GameManager:onPlayerLeave(player: Player)
	-- Cleanup if necessary
end

function GameManager:updateScore(player: Player, amount: number)
	local currentScore = player:GetAttribute("Score") or 0
	player:SetAttribute("Score", currentScore + amount)
	score += amount
	GameEvents.ScoreUpdate:FireAllClients(player.Name, score)
end

function GameManager:handleEnemyDeath(enemy: Model, killer: Player?)
	activeEnemies = table.filter(activeEnemies, function(e) return e ~= enemy end)
	
	if killer then
		local kills = killer:GetAttribute("Kills") or 0
		killer:SetAttribute("Kills", kills + 1)
		self:updateScore(killer, Config.KILL_SCORE)
	end
	
	if #activeEnemies == 0 and gameState == "Playing" then
		task.wait(Config.WAVE_CLEAR_DELAY)
		currentWave += 1
		self:spawnWave(currentWave)
	end
end

function GameManager:setGameOver()
	gameState = "GameOver"
	GameEvents.GameOver:FireAllClients(score)
end

return GameManager