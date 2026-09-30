--!strict
-- Server: owns the match. Waves of drones, validated shots, scores, and the round loop. Clients send
-- only a direction; everything else is decided here.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local DataStoreService = game:GetService("DataStoreService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared.Config)
local Remotes = require(Shared.Remotes)
local WaveDirector = require(Shared.Logic.WaveDirector)
local FireValidator = require(Shared.Logic.FireValidator)
local ScoreBoard = require(Shared.Logic.ScoreBoard)
local Arena = require(script.Arena)
local Drones = require(script.Drones)

Arena.build()

local scores = ScoreBoard.new()
local fireState: { [Player]: FireValidator.FireState } = {}
local status = "lobby" -- lobby | playing | intermission | won
local wave = 0
local intermissionLeft = 0

local bestStore: DataStore? = nil
pcall(function()
	bestStore = DataStoreService:GetDataStore("IonArenaBest")
end)

local function broadcast()
	Remotes.State:FireAllClients({
		status = status,
		wave = wave,
		drones = Drones.count(),
		top = scores:top(5),
	})
end

local function setScoreStat(player: Player)
	local stats = player:FindFirstChild("leaderstats")
	local value = stats and stats:FindFirstChild("Score")
	if value and value:IsA("IntValue") then
		value.Value = scores:get(player.UserId)
	end
end

local function startMatch()
	scores:reset()
	for _, player in Players:GetPlayers() do
		setScoreStat(player)
		player:LoadCharacter()
	end
	Drones.clear()
	wave = 1
	status = "playing"
	Drones.spawnWave(wave)
	broadcast()
end

local function finishMatch()
	status = "won"
	for _, player in Players:GetPlayers() do
		local best = bestStore
		if best then
			pcall(function()
				best:UpdateAsync(tostring(player.UserId), function(old: any)
					local mine = scores:get(player.UserId)
					return if type(old) == "number" and old >= mine then old else mine
				end)
			end)
		end
	end
	broadcast()
	task.delay(Config.RESTART_DELAY, function()
		if #Players:GetPlayers() > 0 then
			startMatch()
		else
			status = "lobby"
		end
	end)
end

Players.PlayerAdded:Connect(function(player: Player)
	local stats = Instance.new("Folder")
	stats.Name = "leaderstats"
	local score = Instance.new("IntValue")
	score.Name = "Score"
	score.Parent = stats
	stats.Parent = player
	fireState[player] = FireValidator.newState()
	if status == "lobby" then
		task.defer(startMatch)
	end
end)

Players.PlayerRemoving:Connect(function(player: Player)
	fireState[player] = nil
end)

Remotes.Fire.OnServerEvent:Connect(function(player: Player, payload: any)
	if status ~= "playing" then
		return
	end
	local state = fireState[player]
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not state or not root or not root:IsA("BasePart") then
		return
	end
	local result = FireValidator.validate(payload, state, os.clock())
	if not result.ok or not result.dx or not result.dz then
		return
	end
	local origin = root.Position + Vector3.new(0, 1.5, 0)
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { workspace:FindFirstChild("Drones") :: Instance }
	local hit = workspace:Raycast(origin, Vector3.new(result.dx, 0, result.dz) * Config.FIRE_RANGE, params)
	if hit and Drones.hit(hit.Instance) then
		scores:add(player.UserId)
		setScoreStat(player)
	end
end)

RunService.Heartbeat:Connect(function(dt)
	if status == "playing" then
		Drones.step(dt, os.clock())
		if Drones.count() == 0 then
			if WaveDirector.isFinalWave(wave) then
				finishMatch()
			else
				status = "intermission"
				intermissionLeft = Config.INTERMISSION
				broadcast()
			end
		end
	elseif status == "intermission" then
		intermissionLeft -= dt
		if intermissionLeft <= 0 then
			wave += 1
			status = "playing"
			Drones.spawnWave(wave)
			broadcast()
		end
	end
end)

task.spawn(function()
	while true do
		task.wait(1)
		if status ~= "lobby" then
			broadcast()
		end
	end
end)
