--!strict
local PathfindingService = game:GetService("PathfindingService")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Modules.Config)
local GameManager = require(script.Parent.Parent.GameManager)

local EnemyAI = {}
EnemyAI.__index = EnemyAI

function EnemyAI.new(model: Model, target: BasePart)
	local self = setmetatable({}, EnemyAI)
	self.Model = model
	self.Target = target
	self.Health = Config.ENEMY_HEALTH
	self.Damage = Config.ENEMY_DAMAGE
	self.MoveSpeed = Config.ENEMY_SPEED
	self.Path = nil
	return self
end

function EnemyAI:Update(dt: number)
	if not self.Target or not self.Target.Parent then
		self.Model:Destroy()
		return
	end
	
	local distance = (self.Model.PrimaryPart.Position - self.Target.Position).Magnitude
	
	if distance > 5 then
		self:MoveTowardsTarget()
	else
		self:Attack()
	end
end

function EnemyAI:MoveTowardsTarget()
	local path = PathfindingService:CreatePath({})
	local success, result = pcall(function()
		path:ComputeAsync(self.Model.PrimaryPart.Position, self.Target.Position)
	end)
	
	if success and path:GetStatus() == Enum.PathStatus.Success then
		local waypoints = path:GetWaypoints()
		if #waypoints > 1 then
			local nextPos = waypoints[2].Position
			local direction = (nextPos - self.Model.PrimaryPart.Position).Unit
			self.Model.PrimaryPart.CFrame = CFrame.lookAt(self.Model.PrimaryPart.Position, nextPos)
			self.Model.PrimaryPart.Velocity = direction * self.MoveSpeed
		end
	end
end

function EnemyAI:Attack()
	-- Simple melee attack logic
	-- In production, use Raycast or Hitbox
	local damageDealt = self.Damage
	local player = self.Target.Parent
	if player and player:IsA("Model") then
		local humanoid = player:FindFirstChildOfClass("Humanoid")
		if humanoid then
			humanoid:TakeDamage(damageDealt)
			if humanoid.Health <= 0 then
				GameManager:setGameOver()
			end
		end
	end
end

function EnemyAI:TakeDamage(amount: number)
	self.Health -= amount
	if self.Health <= 0 then
		self.Model:Destroy()
		GameManager:handleEnemyDeath(self.Model, nil)
	end
end

return EnemyAI