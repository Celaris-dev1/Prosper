--!strict
-- Tunables shared by the server, the client and the tests.
local Config = {
	WAVES_TO_WIN = 5,
	ARENA_HALF = 60, -- studs from the centre to a wall
	FIRE_COOLDOWN = 0.2, -- seconds between shots, enforced by the server
	FIRE_RANGE = 140,
	BOLT_DAMAGE = 1,
	DRONE_BASE_HP = 2,
	DRONE_BASE_SPEED = 11, -- studs per second
	DRONE_CONTACT_DAMAGE = 12,
	DRONE_CONTACT_RADIUS = 4,
	CONTACT_COOLDOWN = 0.6,
	POINTS_PER_DRONE = 100,
	INTERMISSION = 1.4, -- seconds between waves
	RESTART_DELAY = 8,
}

return Config
