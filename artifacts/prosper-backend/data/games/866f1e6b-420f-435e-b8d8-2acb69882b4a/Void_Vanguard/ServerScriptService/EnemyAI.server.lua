local EnemyAI = {}
local Config = require(script.Parent.Parent.ReplicatedStorage.Modules.Config)
local WeaponManager = require(script.Parent.WeaponManager)

local Enemies = {}
local EnemyCounter = 0

function EnemyAI.SpawnEnemy(type)
	EnemyCounter += 1
	local enemyId = EnemyCounter
	
	local enemy = Instance.new("Model")
	local part = Instance.new("Part")
	part.Name = "Core"
	part.Size = Vector3.new(2, 2, 2)
	part.Color = Config.COLORS.enemy
	part.Anchored = true
	part.CanCollide = false
	part.Parent = enemy
	
	local humanoid = Instance.new("Humanoid")
	humanoid.Health = type.health
	humanoid.MaxHealth = type.health
	humanoid.Parent = enemy
	
	enemy:SetPrimaryPartCFrame(CFrame.new(math.random(-50, 50), 10, math.random(-50, 50)))
	enemy.Parent = workspace
	
	Enemies[enemyId] = {
		Model = enemy,
		Type = type,
		Target = nil,
		Alive = true
	}
	
	task.spawn(function()
		while Enemies[enemyId] and Enemies[enemyId].Alive do
			local target = self:GetNearestPlayer()
			if target then
				local char = target.Character
				if char then
					local root = char:FindFirstChild("HumanoidRootPart")
					if root then
						Enemies[enemyId].Target = root
					end
				end
			end
			
			if Enemies[enemyId].Target then
				local model = Enemies[enemyId].Model
				model.PrimaryPart.CFrame = model.PrimaryPart.CFrame:Lerp(
					Enemies[enemyId].Target.CFrame, 
					Config.ENEMY_SPEED * task.wait(0.1)
				)
				
				-- Attack logic handled by WeaponManager
				if Enemies[enemyId].Model.PrimaryPart.Position.Magnitude < 10 then
					WeaponManager.FireProjectile(Enemies[enemyId].Model.PrimaryPart, target)
				end
			end
			
			task.wait(0.1)
		end
	end)
end

function EnemyAI.SpawnBoss()
	EnemyCounter += 1
	local bossId = EnemyCounter
	
	local boss = Instance.new("Model")
	local part = Instance.new("Part")
	part.Name = "Core"
	part.Size = Vector3.new(5, 5, 5)
	part.Color = Config.COLORS.boss
	part.Anchored = true
	part.CanCollide = false
	part.Parent = boss
	
	local humanoid = Instance.new("Humanoid")
	humanoid.Health = Config.BOSS_HEALTH
	humanoid.MaxHealth = Config.BOSS_HEALTH
	humanoid.Parent = boss
	
	boss:SetPrimaryPartCFrame(CFrame.new(0, 20, 0))
	boss.Parent = workspace
	
	Enemies[bossId] = {
		Model = boss,
		Type = "BOSS",
		Target = nil,
		Alive = true
	}
	
	task.spawn(function()
		while Enemies[bossId] and Enemies[bossId].Alive do
			local target = self:GetNearestPlayer()
			if target then
				local char = target.Character
				if char then
					local root = char:FindFirstChild("HumanoidRootPart")
					if root then
						Enemies[bossId].Target = root
					end
				end
			end
			
			if Enemies[bossId].Target then
				local model = Enemies[bossId].Model
				model.PrimaryPart.CFrame = model.PrimaryPart.CFrame:Lerp(
					Enemies[bossId].Target.CFrame, 
					Config.BOSS_SPEED * task.wait(0.1)
				)
				
				if Enemies[bossId].Model.PrimaryPart.Position.Magnitude < 20 then
					WeaponManager.FireProjectile(Enemies[bossId].Model.PrimaryPart, target, true)
				end
			end
			
			task.wait(0.1)
		end
	end)
end

function EnemyAI:GetNearestPlayer()
	local players = game:GetService("Players"):GetPlayers()
	local nearest = nil
	local minDist = math.huge
	
	for _, p in ipairs(players) do
		local char = p.Character
		if char and char:FindFirstChild("HumanoidRootPart") then
			local dist = (workspace.CurrentCamera.CFrame.Position - char.HumanoidRootPart.Position).Magnitude
			if dist < minDist then
				minDist = dist
				nearest = p
			end
		end
	end
	
	return nearest
end

function EnemyAI:DamageEnemy(enemyId, damage)
	if Enemies[enemyId] and Enemies[enemyId].Alive then
		local model = Enemies[enemyId].Model
		local hum = model:FindFirstChildOfClass("Humanoid")
		if hum then
			hum:TakeDamage(damage)
			if hum.Health <= 0 then
				Enemies[enemyId].Alive = false
				-- Cleanup
				task.wait(2)
				Enemies[enemyId].Model:Destroy()
				Enemies[enemyId] = nil
				
				-- Update Game Manager Score
				local gm = require(script.Parent.GameManager)
				gm.gameState.score += Config.SCORE_PER_KILL
				gm.gameState.enemiesAlive -= 1
			end
		end
	end
end

return EnemyAI