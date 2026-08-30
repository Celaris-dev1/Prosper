extends Node

# Central game manager that coordinates all systems.
# Provides a high-level API for game flow.

var _is_running := false

func _ready():
    # Connect signals from systems if needed.
    pass

func start_game():
    if _is_running:
        return
    _is_running = true
    print("Celaris started.")
    # Additional startup logic can be added here.

func stop_game():
    if not _is_running:
        return
    _is_running = false
    print("Celaris stopped.")
    # Graceful shutdown logic.

func get_system(system_name: String) -> Node:
    # Returns a reference to a system by name.
    match system_name:
        "auth":
            return AuthServer
        "persistence":
            return PersistenceLayer
        "world":
            return WorldServer
        "matchmaking":
            return Matchmaking
        "chat":
            return ChatSystem
        "player":
            return PlayerController
        "combat":
            return CombatSystem
        "economy":
            return EconomyEngine
        "faction":
            return FactionSystem
        "simulator":
            return EconomySimulator
        "balance":
            return BalanceValidator
        _:
            return null