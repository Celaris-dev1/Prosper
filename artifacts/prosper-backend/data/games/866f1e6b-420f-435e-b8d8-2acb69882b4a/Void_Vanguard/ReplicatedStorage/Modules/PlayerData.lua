local PlayerData = {}

-- Shared type definitions for client-server communication
PlayerData.PlayerStats = {
	UserId = 0,
	Score = 0,
	Wave = 0,
	Lives = 3,
	Kills = 0
}

PlayerData.GameState = {
	IsPlaying = false,
	WaveNumber = 0,
	Score = 0
}

return PlayerData