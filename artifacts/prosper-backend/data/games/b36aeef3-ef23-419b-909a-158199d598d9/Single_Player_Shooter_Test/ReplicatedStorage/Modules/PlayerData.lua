--[=[
	@module PlayerData
	@description Shared type definitions for player data structures.
]=]

type PlayerStats = {
	Score: number,
	Kills: number,
	WaveReached: number,
	BestWave: number,
}

type PlayerSession = {
	CurrentHealth: number,
	CurrentAmmo: number,
	IsAlive: boolean,
}

type GameSession = {
	CurrentWave: number,
	IsRunning: boolean,
	StartTime: number,
}

return {
	PlayerStats = PlayerStats,
	PlayerSession = PlayerSession,
	GameSession = GameSession,
}