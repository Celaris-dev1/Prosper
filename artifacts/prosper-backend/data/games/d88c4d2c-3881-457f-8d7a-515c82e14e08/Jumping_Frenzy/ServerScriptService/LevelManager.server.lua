--!strict
--[[
	LevelManager.server.lua
	Manages level spawning, checkpoints, and obstacle logic.
]]

local ServerScriptService = game:GetService("ServerScriptService")
local Workspace = game:GetService("Workspace")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Events = require(ReplicatedStorage.Remotes.PlatformerEvents)

local LevelManager = {}
local CurrentLevel = nil

-- Simple Level Definition
local function GenerateLevel()
	local levelParts = {}
	
	-- Ground
	local ground = Instance.new("Part")
	ground.Name = "Ground"
	ground.Size = Vector3.new(100, 1, 100)
	ground.Position = Vector3.new(0, -2, 0)
	ground.Material = Enum.Material.Neon
	ground.Color = Config.ColorPalette.Background
	ground.Anchored = true
	ground.Parent = Workspace
	
	-- Platforms
	for i = 1, 5 do
		local plat = Instance.new("Part")
		plat.Name = "Platform_" .. i
		plat.Size = Vector3.new(10, 1, 10)
		plat.Position = Vector3.new((i * 15) - 30, 2, 0)
		plat.Material = Enum.Material.Plastic
		plat.Color = Config.ColorPalette.Primary
		plat.Anchored = true
		plat.Parent = Workspace
		
		table.insert(levelParts, plat)
	end
	
	-- Obstacles
	local obs = Instance.new("Part")
	obs.Name = "Obstacle"
	obs.Size = Vector3.new(2, 2, 2)
	obs.Position = Vector3.new(20, 2, 0)
	obs.Material = Enum.Material.Metal
	obs.Color = Config.ColorPalette.Danger
	obs.Anchored = true
	obs.Parent = Workspace
	
	return levelParts
end

-- Reset Player Position
local function ResetPlayerPosition(player: Player)
	local character = player.Character
	if character then
		local root = character:FindFirstChild("HumanoidRootPart")
		if root then
			root.CFrame = CFrame.new(0, 5, 0)
		end
	end
end

-- Handle Level Completion
Events.LevelComplete.OnServerEvent:Connect(function(player: Player)
	print(player.Name .. " completed the level!")
	ResetPlayerPosition(player)
	-- Logic to award points could go here
end)

-- Handle Damage
Events.TakeDamage.OnServerEvent:Connect(function(player: Player)
	local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid.Health = math.max(0, humanoid.Health - 10)
	end
end)

-- Initialize Level
function LevelManager.LoadLevel()
	CurrentLevel = GenerateLevel()
	print("Level Loaded")
end

-- Start Service
LevelManager.LoadLevel()

return LevelManager