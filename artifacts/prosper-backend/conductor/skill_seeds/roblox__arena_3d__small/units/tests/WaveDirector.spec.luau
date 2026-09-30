-- Specs run by the pipeline's Lune harness, which provides `import` (dot path into the Rojo tree) and `check`.
local WaveDirector = import("Shared.Logic.WaveDirector")
local Config = import("Shared.Config")

return {
	["drone count grows by one each wave, starting at three"] = function()
		check.eq(WaveDirector.droneCount(1), 3)
		check.eq(WaveDirector.droneCount(2), 4)
		check.eq(WaveDirector.droneCount(5), 7)
		check.eq(WaveDirector.droneCount(0), 3, "a wave below one is treated as wave one")
	end,

	["drones get tougher and faster as the waves go on"] = function()
		local first, last = WaveDirector.droneSpec(1), WaveDirector.droneSpec(5)
		check.truthy(last.hp > first.hp, "hp rises")
		check.truthy(last.speed > first.speed, "speed rises")
		check.eq(first.hp, Config.DRONE_BASE_HP)
	end,

	["spawn points form a ring inside the wall and are deterministic without jitter"] = function()
		local points = WaveDirector.spawnRing(6)
		check.eq(#points, 6)
		for _, p in points do
			local r = math.sqrt(p.x * p.x + p.z * p.z)
			check.near(r, Config.ARENA_HALF - 6, 1e-6, "on the ring")
			check.truthy(math.abs(p.x) < Config.ARENA_HALF and math.abs(p.z) < Config.ARENA_HALF, "inside the arena")
		end
		check.eq(WaveDirector.spawnRing(6)[1].x, points[1].x)
	end,

	["jitter moves the points but keeps them on the ring"] = function()
		local points = WaveDirector.spawnRing(4, function()
			return 0.5
		end)
		for _, p in points do
			check.near(math.sqrt(p.x * p.x + p.z * p.z), Config.ARENA_HALF - 6, 1e-6)
		end
	end,

	["only the configured wave is the final one"] = function()
		check.eq(WaveDirector.isFinalWave(Config.WAVES_TO_WIN - 1), false)
		check.eq(WaveDirector.isFinalWave(Config.WAVES_TO_WIN), true)
	end,
}
