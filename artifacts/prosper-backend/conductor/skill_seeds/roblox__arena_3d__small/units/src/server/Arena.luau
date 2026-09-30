--!strict
-- Builds the neon arena out of parts: floor, walls, pillars, and a spawn pad.
local Config = require(game:GetService("ReplicatedStorage").Shared.Config)

local Arena = {}

local PILLARS: { Vector3 } = {
	Vector3.new(-24, 0, -20), Vector3.new(24, 0, -20), Vector3.new(-24, 0, 20), Vector3.new(24, 0, 20),
	Vector3.new(0, 0, 0), Vector3.new(0, 0, -40), Vector3.new(0, 0, 40), Vector3.new(-44, 0, 0), Vector3.new(44, 0, 0),
}

local function part(name: string, size: Vector3, position: Vector3, color: Color3, material: Enum.Material, parent: Instance): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Size = size
	p.Position = position
	p.Color = color
	p.Material = material
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = parent
	return p
end

function Arena.build(): Folder
	local folder = Instance.new("Folder")
	folder.Name = "Arena"
	local half = Config.ARENA_HALF
	part("Floor", Vector3.new(half * 2, 2, half * 2), Vector3.new(0, -1, 0), Color3.fromRGB(12, 16, 38), Enum.Material.Metal, folder)
	local wallColor = Color3.fromRGB(20, 28, 70)
	for _, spec in { { 0, -half, half * 2 + 2, 2 }, { 0, half, half * 2 + 2, 2 }, { -half, 0, 2, half * 2 }, { half, 0, 2, half * 2 } } do
		part("Wall", Vector3.new(spec[3], 10, spec[4]), Vector3.new(spec[1], 5, spec[2]), wallColor, Enum.Material.Metal, folder)
		part("WallLight", Vector3.new(spec[3] + 0.2, 0.6, spec[4] + 0.2), Vector3.new(spec[1], 10.2, spec[2]), Color3.fromRGB(40, 230, 255), Enum.Material.Neon, folder)
	end
	for i, at in PILLARS do
		local colors = { Color3.fromRGB(255, 46, 154), Color3.fromRGB(40, 230, 255), Color3.fromRGB(255, 176, 46) }
		local c = part("Pillar", Vector3.new(5, 16, 5), at + Vector3.new(0, 8, 0), Color3.fromRGB(40, 52, 110), Enum.Material.Metal, folder)
		c.Shape = Enum.PartType.Cylinder
		c.Orientation = Vector3.new(0, 0, 90)
		part("PillarRing", Vector3.new(0.6, 5.6, 5.6), at + Vector3.new(0, 14, 0), colors[(i - 1) % 3 + 1], Enum.Material.Neon, folder).Shape =
			Enum.PartType.Cylinder
	end
	local spawn = Instance.new("SpawnLocation")
	spawn.Name = "Spawn"
	spawn.Anchored = true
	spawn.Size = Vector3.new(12, 1, 12)
	spawn.Position = Vector3.new(0, 0.5, 26)
	spawn.Neutral = true
	spawn.Duration = 0
	spawn.Color = Color3.fromRGB(40, 230, 255)
	spawn.Material = Enum.Material.Neon
	spawn.Parent = folder
	folder.Parent = workspace
	return folder
end

return Arena
