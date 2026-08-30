class_name StateMachine
extends RefCounted

## Current state of the game
static var current_state: StateEnums.State = StateEnums.State.START

## Initialize the state machine
static func initialize() -> void:
	current_state = StateEnums.State.START

## Attempt to transition to a new state
## Returns true if transition is valid, false otherwise
static func transition(from_state: StateEnums.State, to_state: StateEnums.State) -> bool:
	# Check if this is a direct valid transition
	if StateEnums.TRANSITIONS.has(from_state):
		for action in StateEnums.TRANSITIONS[from_state]:
			if StateEnums.TRANSITIONS[from_state][action] == to_state:
				return true

	# Check for any action that leads to the target state
	for state in StateEnums.TRANSITIONS:
		for action in StateEnums.TRANSITIONS[state]:
			if StateEnums.TRANSITIONS[state][action] == to_state:
				# Only allow if coming from current state
				if state == from_state:
					return true
	return false

## Check if an action can be performed in the current state
static func can_perform_action(state: StateEnums.State, action: StateEnums.Action) -> bool:
	if not StateEnums.TRANSITIONS.has(state):
		return false
	return StateEnums.TRANSITIONS[state].has(action)

## Get the next state for a given action in current state
## Returns null if action is not valid in current state
static func get_next_state(state: StateEnums.State, action: StateEnums.Action) -> StateEnums.State:
	if not StateEnums.TRANSITIONS.has(state):
		return null
	if not StateEnums.TRANSITIONS[state].has(action):
		return null
	return StateEnums.TRANSITIONS[state][action]