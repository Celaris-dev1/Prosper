--[[
	LocalMain.client.lua
	Client-side input handling, movement logic, and UI updates.
]]

local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage:FindFirstChild("Modules"):FindFirstChild("Config"))
local Events = require(ReplicatedStorage:FindFirstChild("Remotes"):FindFirstChild("PlatformerEvents"))

local player = Players.LocalPlayer
local character = player.Character or player.CharacterAdded:Wait()
local humanoid = character:WaitForChild("Humanoid")
local rootPart = character:WaitForChild("HumanoidRootPart")

-- State
local isGrounded = false
local jumpCount = 0
local lastDashTime = 0
local canDash = true

-- Input Handling
local jumpPressed = false
local dashPressed = false

UserInputService.InputBegan:Connect(function(input, processed)
	if processed then return end
	
	if input.KeyCode == Enum.KeyCode.Space then
		jumpPressed = true
	elseif input.KeyCode == Enum.KeyCode.LeftShift then
		dashPressed = true
	end
end)

UserInputService.InputEnded:Connect(function(input, processed)
	if processed then return end
	
	if input.KeyCode == Enum.KeyCode.Space then
		jumpPressed = false
	elseif input.KeyCode == Enum.KeyCode.LeftShift then
		dashPressed = false
	end
end)

-- Movement Logic
local function UpdatePhysics()
	local velocity = rootPart.Velocity
	
	-- Ground Detection
	isGrounded = (velocity.Y <= 0.1) and (humanoid.FloorMaterial ~= Enum.Material.Air)
	
	if isGrounded then
		jumpCount = 0
		canDash = true
	else
		-- Apply Gravity manually if needed, though Humanoid handles most
		-- For custom physics feel, we might override, but sticking to standard Humanoid for stability
	end
	
	-- Jump Logic
	if jumpPressed and isGrounded then
		jumpCount = 1
		humanoid:ChangeState(Enum.HumanoidStateType.Jumping)
		rootPart.AssemblyLinearVelocity = Vector3.new(rootPart.AssemblyLinearVelocity.X, Config.JUMP_POWER, rootPart.AssemblyLinearVelocity.Z)
		Events.Jump:FireServer()
		jumpPressed = false
	elseif jumpPressed and jumpCount == 1 then
		-- Double Jump
		jumpCount = 2
		humanoid:ChangeState(Enum.HumanoidStateType.Jumping)
		rootPart.AssemblyLinearVelocity = Vector3.new(rootPart.AssemblyLinearVelocity.X, Config.DOUBLE_JUMP_POWER, rootPart.AssemblyLinearVelocity.Z)
		jumpPressed = false
	end
	
	-- Dash Logic
	if dashPressed and canDash then
		local now = tick()
		if now - lastDashTime > Config.DASH_COOLDOWN then
			lastDashTime = now
			canDash = false
			
			-- Dash Direction
			local direction = Vector3.new(0, 0, 1) -- Simplified forward dash
			if UserInputService:IsKeyDown(Enum.KeyCode.KeyW) then direction = Vector3.new(0, 0, 1) end
			if UserInputService:IsKeyDown(Enum.KeyCode.KeyS) then direction = Vector3.new(0, 0, -1) end
			if UserInputService:IsKeyDown(Enum.KeyCode.KeyA) then direction = Vector3.new(-1, 0, 0) end
			if UserInputService:IsKeyDown(Enum.KeyCode.KeyD) then direction = Vector3.new(1, 0, 0) end
			
			rootPart.AssemblyLinearVelocity = direction * Config.DASH_SPEED
			task.delay(Config.DASH_DURATION, function()
				rootPart.AssemblyLinearVelocity = Vector3.new(0, rootPart.Velocity.Y, 0)
			end)
			
			dashPressed = false
		end
	end
end

RunService.RenderStepped:Connect(UpdatePhysics)

-- Collision Detection for Collectables (Simple Distance Check)
workspace.ChildAdded:Connect(function(child)
	if child:IsA("BasePart") and child.Name == "Coin" then
		child.Touched:Connect(function(hit)
			if hit.Parent == character then
				Events.CollectItem:FireServer(Config.COLLECTABLE_VALUE)
				child:Destroy()
			end
		end)
	end
end)

-- Respawn Listener
Events.Respawn.OnClientEvent:Connect(function()
	task.wait(Config.RESPAWN_DELAY)
	-- Visual feedback handled by HUD
end)