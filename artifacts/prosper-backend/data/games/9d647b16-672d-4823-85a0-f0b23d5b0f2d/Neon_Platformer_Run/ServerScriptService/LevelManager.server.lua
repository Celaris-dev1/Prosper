--!strict
--[[
	Level Management Module for Neon Platformer Run
	Handles checkpoints, respawning, and collectible validation.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Remotes = require(ReplicatedStorage:WaitForChild("Remotes"):WaitForChild("PlatformerEvents"))
local DataManager = require(script.Parent.DataManager)
local Config = require(ReplicatedStorage:WaitForChild("Modules"):WaitForChild("Config"))

-- State Tracking
local PlayerPositions = {} :: { [Player]: Vector3 }
local PlayerCheckpoints = {} :: { [Player]: Vector3 }

-- Initialize Position Tracking
Players.PlayerAdded:Connect(function(player: Player)
	PlayerPositions[player] = Vector3.new(0, 10, 0)
	PlayerCheckpoints[player] = Vector3.new(0, 10, 0)
end)

Players.PlayerRemoving:Connect(function(player: Player)
	PlayerPositions[player] = nil
	PlayerCheckpoints[player] = nil
end)

-- Remote Event Handlers
Remotes.RequestJump.OnServerEvent:Connect(function(player: Player)
	-- Validation: Ensure player exists and has character
	local character = player.Character
	if not character or not character:FindFirstChild("Humanoid") then return end
	
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	if humanoid and humanoid.FloorMaterial == Enum.Material.Air then
		humanoid:ChangeState(Enum.HumanoidStateType.Jumping)
	end
end)

Remotes.RequestDash.OnServerEvent:Connect(function(player: Player)
	-- Validation: Simple cooldown check could go here
	local character = player.Character
	if not character or not character:FindFirstChild("HumanoidRootPart") then return end
	
	local rootPart = character:FindFirstChild("HumanoidRootPart")
	if rootPart then
		-- Apply velocity vector (simplified for scaffold)
		rootPart.Velocity = Vector3.new(rootPart.Velocity.X, rootPart.Velocity.Y, rootPart.Velocity.Z) * 1.5
	end
end)

Remotes.CollectItem.OnServerEvent:Connect(function(player: Player, itemValue: number)
	-- Validate Item Value
	if typeof(itemValue) ~= "number" or itemValue <= 0 then return end
	
	-- Update Score
	DataManager.SetScore(player, itemValue)
	
	-- Notify Client
	Remotes.UpdateUI:FireClient(player, {
		type = "score",
		value = DataManager.GetData(player).score
	})
end)

Remotes.CheckpointReached.OnServerEvent:Connect(function(player: Player, pos: Vector3)
	-- Validate Position
	if typeof(pos) ~= "Vector3" then return end
	
	PlayerCheckpoints[player] = pos
	PlayerPositions[player] = pos
end)

Remotes.Respawn.OnServerEvent:Connect(function(player: Player)
	-- Force Respawn Logic
	local character = player.Character
	if character then
		character:Destroy()
	end
	
	-- Wait for character to spawn again
	task.spawn(function()
		while not player.Character do
			task.wait(0.1)
		end
		
		-- Teleport to checkpoint
		local rootPart = player.Character:FindFirstChild("HumanoidRootPart")
		if rootPart and PlayerCheckpoints[player] then
			rootPart.Position = PlayerCheckpoints[player]
			
			-- Reset Velocity
			rootPart.Velocity = Vector3.new(0, 0, 0)
			
			-- Deduct Life
			DataManager.SetLives(player, DataManager.GetData(player).lives - 1)
			
			-- Notify Client
			Remotes.UpdateUI:FireClient(player, {
				type = "lives",
				value = DataManager.GetData(player).lives
			})
		end
	end)
end)

-- Death Detection Loop (Simple Floor Check)
while true do
	task.wait(1)
	for _, player in ipairs(Players:GetPlayers()) do
		local char = player.Character
		if char and char:FindFirstChild("HumanoidRootPart") then
			local rootPos = char:FindFirstChild("HumanoidRootPart").Position
			if rootPos.Y < -50 then -- Fall off map threshold
				Remotes.Respawn:FireClient(player)
			end
		end
	end
end