--!strict
-- Handles Local Player Input, Movement Logic, and Double Jump
-- Communicates with Server via Remotes

local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Modules.Config)

local Remotes = ReplicatedStorage.Remotes
local player = Players.LocalPlayer
local character = player.Character or player.CharacterAdded:Wait()
local humanoid = character:WaitForChild("Humanoid")
local rootPart = character:WaitForChild("HumanoidRootPart")

local isGrounded = false
local jumpCount = 0
local maxJumps = 2 -- Double Jump enabled

-- Input Handling
UserInputService.InputBegan:Connect(function(input, processed)
	if processed then return end
	
	if input.KeyCode == Enum.KeyCode.Space then
		RequestJump()
	end
end)

function RequestJump()
	if isGrounded then
		jumpCount = 1
		humanoid.Jump = true
		Remotes.RequestJump:FireServer(true)
	elseif jumpCount < maxJumps then
		jumpCount += 1
		humanoid.Jump = true
		Remotes.RequestJump:FireServer(false)
	end
end

-- Ground Detection
RunService.RenderStepped:Connect(function()
	if not rootPart then return end
	
	local raycastParams = RaycastParams.new()
	raycastParams.FilterType = Enum.RaycastFilterType.Exclude
	raycastParams.FilterDescendantsInstances = {character}
	raycastParams.IncludeParents = false
	
	local result = Workspace:Raycast(rootPart.Position, Vector3.new(0, -1, 0), raycastParams)
	isGrounded = result ~= nil
	if isGrounded then
		jumpCount = 0
	end
end)

-- Coin Collection (Local Prediction)
workspace.ChildAdded:Connect(function(child)
	if child:IsA("Part") and child.Name == "Coin" then
		child.Touched:Connect(function(hit)
			if hit.Parent == character then
				Remotes.CollectCoin:FireServer(child.Name)
			end
		end)
	end
end)

-- Checkpoint Sync
Remotes.SyncCheckpoint.OnClientEvent:Connect(function(position: Vector3)
	-- Visual feedback could go here
end)

-- HUD Updates
Remotes.UpdateHUD.OnClientEvent:Connect(function(data)
	-- Handled by HUD script
end)

print("[LocalMain] Client Ready.")