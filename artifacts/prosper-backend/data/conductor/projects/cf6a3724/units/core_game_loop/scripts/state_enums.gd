class_name StateEnums
extends RefCounted

## Game states enumeration
enum State {
	START,      ## Initial state - waiting at start screen
	PLAY,       ## Active gameplay
	PAUSE,      ## Game paused
	GAME_OVER,  ## Game over state
	TRANSITION  ## Between states (prevents invalid transitions)
}

## Possible actions that can be performed in each state
enum Action {
	START_GAME,
	PAUSE_GAME,
	RESUME_GAME,
	END_GAME,
	RESTART_GAME
}

## Valid state transitions map
## Format: {from_state: {action: to_state}}
const TRANSITIONS: Dictionary = {
	State.START: {
		Action.START_GAME: State.PLAY
	},
	State.PLAY: {
		Action.PAUSE_GAME: State.PAUSE,
		Action.END_GAME: State.GAME_OVER
	},
	State.PAUSE: {
		Action.RESUME_GAME: State.PLAY,
		Action.END_GAME: State.GAME_OVER
	},
	State.GAME_OVER: {
		Action.RESTART_GAME: State.START
	}
}