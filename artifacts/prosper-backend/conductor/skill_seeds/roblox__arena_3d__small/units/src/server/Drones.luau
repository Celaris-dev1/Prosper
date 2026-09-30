--!strict
-- The drones: neon spheres that home in on the nearest living player. Stats come from WaveDirector;
-- hit and contact rules from Damage. This module only moves parts and applies those rules.
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local Config = require(Shared.Config)
local Damage = require(Shared.Logic.Damage)
local WaveDirector = require(Shared.Logic.WaveDirector)

local Drones = {}

local folder = Instance.new("Folder")
folder.Name = "Drones"
folder.Parent = workspace

local lastHurt: { [Player]: number } = {}

function Drones.spawnWave(wave: number)
	local spec = WaveDirector.droneSpec(wave)
	for _, point in WaveDirector.spawnRing(WaveDirector.droneCount(wave), math.random) do
		local drone = Instance.new("Part")
		drone.Name = "Drone"
		drone.Shape = Enum.PartType.Ball
		drone.Size = Vector3.new(4, 4, 4)
		drone.Color = Color3.fromRGB(255, 58, 28)
		drone.Material = Enum.Material.Neon
		drone.Anchored = true
		drone.CanCollide = false
		drone:SetAttribute("Hp", spec.hp)
		drone:SetAttribute("Speed", spec.speed)
		drone.Position = Vector3.new(point.x, 5, point.z)
		drone.Parent = folder
	end
end

function Drones.count(): number
	return #folder:GetChildren()
end

function Drones.clear()
	folder:ClearAllChildren()
end

-- Applies a hit. Returns true when the drone died.
function Drones.hit(drone: Instance): boolean
	if drone.Parent ~= folder or not drone:IsA("BasePart") then
		return false
	end
	local hp = drone:GetAttribute("Hp")
	local left, dead = Damage.applyHit(if typeof(hp) == "number" then hp else 1)
	if dead then
		drone:Destroy()
		return true
	end
	drone:SetAttribute("Hp", left)
	return false
end

local function nearestPlayer(from: Vector3): (Player?, Humanoid?, BasePart?)
	local best: Player?, bestHumanoid: Humanoid?, bestRoot: BasePart?, bestDist = nil, nil, nil, math.huge
	for _, player in Players:GetPlayers() do
		local character = player.Character
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		local root = character and character:FindFirstChild("HumanoidRootPart")
		if humanoid and root and root:IsA("BasePart") and humanoid.Health > 0 then
			local d = (root.Position - from).Magnitude
			if d < bestDist then
				best, bestHumanoid, bestRoot, bestDist = player, humanoid, root, d
			end
		end
	end
	return best, bestHumanoid, bestRoot
end

function Drones.step(dt: number, now: number)
	for _, child in folder:GetChildren() do
		if child:IsA("BasePart") then
			local speed = child:GetAttribute("Speed")
			local player, humanoid, root = nearestPlayer(child.Position)
			if player and humanoid and root then
				local toTarget = Vector3.new(root.Position.X - child.Position.X, 0, root.Position.Z - child.Position.Z)
				if toTarget.Magnitude > 0.01 then
					local step = toTarget.Unit * (if typeof(speed) == "number" then speed else Config.DRONE_BASE_SPEED) * dt
					child.Position += Vector3.new(step.X, 0, step.Z)
				end
				local delta = root.Position - child.Position
				if Damage.inContact(delta.X, delta.Y, delta.Z) and Damage.canContactHurt(now, lastHurt[player] or -math.huge) then
					lastHurt[player] = now
					humanoid:TakeDamage(Config.DRONE_CONTACT_DAMAGE)
				end
			end
		end
	end
end

return Drones
