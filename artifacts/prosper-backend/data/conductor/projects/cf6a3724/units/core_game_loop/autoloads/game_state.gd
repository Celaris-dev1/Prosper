extends Node
## GameState autoload - Global game state singleton
## Access via `GameState` anywhere in the project

## Current game state (read via GameState.state)
var state: StateMachine.State = StateMachine.State.START

## Reference to the core game loop node (set during initialization)
var core_game_loop: Node = null

## Initialize the game state machine
func _ready() -> void:
	# Initialize state machine
	StateMachine.initialize()
	# Set initial state
	state = StateMachine.State.START

## Transition to a new state with validation
func transition_to(new_state: StateMachine.State) -> bool:
	var result: bool = StateMachine.transition(state, new_state)
	if result:
		state = new_state
	return result

## Check if current state allows a specific action
func can_perform_action(action: StateMachine.Action) -> bool:
	return StateMachine.can_perform_action(state, action)

## Reset game state to initial
func reset() -> void:
	state = StateMachine.State.START