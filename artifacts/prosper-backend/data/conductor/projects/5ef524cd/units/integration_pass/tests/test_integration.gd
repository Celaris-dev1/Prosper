extends SceneTree

# This test script verifies that all modules can be loaded and basic integration works.
# Run with: godot --script tests/test_integration.gd

func _init():
    # Test that all preloads work
    var auth = preload("res://auth/auth_server.gd")
    var persistence = preload("res://persistence/persistence_layer.gd")
    var world = preload("res://world/world_server.gd")
    var matchmaking = preload("res://matchmaking/matchmaking.gd")
    var chat = preload("res://chat/chat_system.gd")
    var player = preload("res://player/player_controller.gd")
    var combat = preload("res://combat/combat_system.gd")
    var economy = preload("res://economy/economy_engine.gd")
    var faction = preload("res://faction/faction_system.gd")
    var economy_sim = preload("res://economy_sim/economy_simulator.gd")
    
    # Test that they can be instantiated
    var auth_instance = auth.new()
    var persistence_instance = persistence.new()
    var world_instance = world.new()
    var matchmaking_instance = matchmaking.new()
    var chat_instance = chat.new()
    var player_instance = player.new()
    var combat_instance = combat.new()
    var economy_instance = economy.new()
    var faction_instance = faction.new()
    var economy_sim_instance = economy_sim.new()
    
    # Test config loading
    var config = preload("res://scripts/config.gd").new()
    config._ready()
    assert(config.config.size() > 0, "Config should have values")
    
    # Test network manager
    var network = preload("res://scripts/network_manager.gd").new()
    network._ready()
    var response = network.get("/health")
    assert(response.has("code"), "Response should have code")
    
    print("All integration tests passed")
    quit()