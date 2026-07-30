--!strict
-- Type Definitions for Player Data
type PlayerStats = {
	Score: number,
	Kills: number,
	WavesSurvived: number
}

type GameSession = {
	State: string,
	Wave: number,
	TotalScore: number
}

return {
	PlayerStats = PlayerStats,
	GameSession = GameSession
}