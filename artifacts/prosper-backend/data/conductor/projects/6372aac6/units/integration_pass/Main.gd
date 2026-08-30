extends Node

# Main entry point for Celaris.
# This script is attached to the root node of the main scene.
# It initializes all systems in the correct order.

func _ready():
    # Initialize systems in dependency order.
    # Auth and persistence first, then world, then gameplay systems.
    AuthServer.initialize()
    PersistenceLayer.initialize()
    WorldServer.initialize()
    Matchmaking.initialize()
    ChatSystem.initialize()
    PlayerController.initialize()
    CombatSystem.initialize()
    EconomyEngine.initialize()
    FactionSystem.initialize()
    EconomySimulator.initialize()
    BalanceValidator.initialize()
    
    # Start the game loop.
    GameManager.start_game()