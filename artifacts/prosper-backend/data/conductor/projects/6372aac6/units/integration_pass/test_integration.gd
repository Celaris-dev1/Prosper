extends SceneTree

# Integration test for Celaris systems.
# Run with: godot --script test_integration.gd

func _init():
    # Load main scene or call main initialization?
    # We'll manually instantiate main and call _ready()
    var main = load("res://main.gd").new()
    main._ready()
    # Now check that all systems are non-null
    assert(main.auth_server != null, "Auth server not initialized")
    assert(main.persistence_layer != null, "Persistence layer not initialized")
    assert(main.world_server != null, "World server not initialized")
    assert(main.matchmaking != null, "Matchmaking not initialized")
    assert(main.chat_system != null, "Chat system not initialized")
    assert(main.player_controller != null, "Player controller not initialized")
    assert(main.combat_system != null, "Combat system not initialized")
    assert(main.economy_engine != null, "Economy engine not initialized")
    assert(main.faction_system != null, "Faction system not initialized")
    assert(main.economy_simulator != null, "Economy simulator not initialized")
    assert(main.balance_validator != null, "Balance validator not initialized")
    print("All systems initialized successfully.")
    quit()