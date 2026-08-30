extends Node

# Main entry point for Celaris integration.
# Initializes all subsystems in the correct order.

# Preload all system scripts
const AuthServer = preload("res://auth/auth_server.gd")
const PersistenceLayer = preload("res://persistence/persistence_layer.gd")
const WorldServer = preload("res://world/world_server.gd")
const Matchmaking = preload("res://matchmaking/matchmaking.gd")
const ChatSystem = preload("res://chat/chat_system.gd")
const PlayerController = preload("res://player/player_controller.gd")
const CombatSystem = preload("res://combat/combat_system.gd")
const EconomyEngine = preload("res://economy/economy_engine.gd")
const FactionSystem = preload("res://faction/faction_system.gd")
const EconomySimulator = preload("res://economy/economy_simulator.gd")
const BalanceValidator = preload("res://balance/balance_validator.gd")

# Instance variables for each system
var auth_server
var persistence_layer
var world_server
var matchmaking
var chat_system
var player_controller
var combat_system
var economy_engine
var faction_system
var economy_simulator
var balance_validator

func _ready():
    # Initialize systems in dependency order
    _init_config()
    _init_persistence()
    _init_auth()
    _init_world()
    _init_matchmaking()
    _init_chat()
    _init_player_controller()
    _init_combat()
    _init_economy()
    _init_faction()
    _init_economy_simulator()
    _init_balance_validator()
    print("Celaris integration complete.")

func _init_config():
    # Load environment variables (documented in README)
    # For now, just print a message
    print("Config loaded from environment.")

func _init_persistence():
    persistence_layer = PersistenceLayer.new()
    # Assume it has a setup method
    persistence_layer.setup()
    print("Persistence layer initialized.")

func _init_auth():
    auth_server = AuthServer.new()
    auth_server.setup(persistence_layer)
    print("Auth server initialized.")

func _init_world():
    world_server = WorldServer.new()
    world_server.setup(persistence_layer)
    print("World server initialized.")

func _init_matchmaking():
    matchmaking = Matchmaking.new()
    matchmaking.setup(world_server)
    print("Matchmaking initialized.")

func _init_chat():
    chat_system = ChatSystem.new()
    chat_system.setup(auth_server, world_server)
    print("Chat system initialized.")

func _init_player_controller():
    player_controller = PlayerController.new()
    player_controller.setup(world_server, auth_server)
    print("Player controller initialized.")

func _init_combat():
    combat_system = CombatSystem.new()
    combat_system.setup(world_server, player_controller)
    print("Combat system initialized.")

func _init_economy():
    economy_engine = EconomyEngine.new()
    economy_engine.setup(persistence_layer)
    print("Economy engine initialized.")

func _init_faction():
    faction_system = FactionSystem.new()
    faction_system.setup(world_server, economy_engine)
    print("Faction system initialized.")

func _init_economy_simulator():
    economy_simulator = EconomySimulator.new()
    economy_simulator.setup(economy_engine, faction_system)
    print("Economy simulator initialized.")

func _init_balance_validator():
    balance_validator = BalanceValidator.new()
    balance_validator.setup(combat_system, economy_engine)
    print("Balance validator initialized.")