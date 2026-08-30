extends Node

# This script integrates all systems: auth, persistence, world, matchmaking, chat, player, combat, economy, faction, economy_simulator.
# It initializes them and provides a unified interface.

# Preload all modules (assuming they are in respective directories)
const AuthServer = preload("res://auth/auth_server.gd")
const PersistenceLayer = preload("res://persistence/persistence_layer.gd")
const WorldServer = preload("res://world/world_server.gd")
const Matchmaking = preload("res://matchmaking/matchmaking.gd")
const ChatSystem = preload("res://chat/chat_system.gd")
const PlayerController = preload("res://player/player_controller.gd")
const CombatSystem = preload("res://combat/combat_system.gd")
const EconomyEngine = preload("res://economy/economy_engine.gd")
const FactionSystem = preload("res://faction/faction_system.gd")
const EconomySimulator = preload("res://economy_sim/economy_simulator.gd")

# Instances
var auth
var persistence
var world
var matchmaking
var chat
var player
var combat
var economy
var faction
var economy_sim

func _ready():
    # Initialize all systems
    auth = AuthServer.new()
    persistence = PersistenceLayer.new()
    world = WorldServer.new()
    matchmaking = Matchmaking.new()
    chat = ChatSystem.new()
    player = PlayerController.new()
    combat = CombatSystem.new()
    economy = EconomyEngine.new()
    faction = FactionSystem.new()
    economy_sim = EconomySimulator.new()
    
    # Add them as children to manage lifecycle
    add_child(auth)
    add_child(persistence)
    add_child(world)
    add_child(matchmaking)
    add_child(chat)
    add_child(player)
    add_child(combat)
    add_child(economy)
    add_child(faction)
    add_child(economy_sim)
    
    # Connect signals if needed
    # Example: auth.login_success.connect(_on_login_success)
    
    # Start the game
    start_game()

func start_game():
    # Authenticate with server
    var auth_result = auth.login("player1", "password")
    if auth_result.success:
        # Load player data
        var player_data = persistence.load_player(auth_result.player_id)
        # Initialize world
        world.connect_to_server(Config.get("SERVER_URL"))
        # Start matchmaking
        matchmaking.find_match()
        # etc.
    else:
        print("Authentication failed")

func _process(delta):
    # Update all systems
    if player:
        player.update(delta)
    if combat:
        combat.update(delta)
    # etc.