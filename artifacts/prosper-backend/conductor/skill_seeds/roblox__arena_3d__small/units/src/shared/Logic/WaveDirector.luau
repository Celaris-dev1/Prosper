--!strict
-- Pure rules for the drone waves: how many, how tough, where they spawn. No engine access, so the
-- unit tests run it directly.
local Config = require(script.Parent.Parent.Config)

local WaveDirector = {}

export type DroneSpec = { hp: number, speed: number }
export type Point = { x: number, z: number }

function WaveDirector.droneCount(wave: number): number
	return math.max(1, wave) + 2
end

function WaveDirector.droneSpec(wave: number): DroneSpec
	local w = math.max(1, wave)
	return {
		hp = Config.DRONE_BASE_HP + w // 3,
		speed = Config.DRONE_BASE_SPEED + w * 0.8,
	}
end

-- Evenly spaced points on a ring just inside the wall. `jitter` returns a value in [0, 1) so tests are
-- deterministic (the server passes math.random).
function WaveDirector.spawnRing(count: number, jitter: (() -> number)?): { Point }
	local radius = Config.ARENA_HALF - 6
	local points: { Point } = {}
	for i = 1, count do
		local angle = (i / count) * math.pi * 2 + (if jitter then jitter() * 0.4 else 0)
		table.insert(points, { x = math.cos(angle) * radius, z = math.sin(angle) * radius })
	end
	return points
end

function WaveDirector.isFinalWave(wave: number): boolean
	return wave >= Config.WAVES_TO_WIN
end

return WaveDirector
