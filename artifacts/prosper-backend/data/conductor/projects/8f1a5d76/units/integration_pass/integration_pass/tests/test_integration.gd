extends TestCase

func test_all_systems_loaded():
    var main = load("res://integration_pass/main.gd").new()
    main._ready()
    assert_not_null(main.get_node("DesignSubagent"))
    assert_not_null(main.get_node("AssetManifest"))
    assert_not_null(main.get_node("PlayerController"))
    assert_not_null(main.get_node("CombatSystem"))
    assert_not_null(main.get_node("EnemyAI"))
    assert_not_null(main.get_node("BalanceValidator"))

func test_system_wiring():
    var main = load("res://integration_pass/main.gd").new()
    main._ready()
    var player_controller = main.get_node("PlayerController")
    var combat_system = main.get_node("CombatSystem")
    assert_equal(player_controller.combat_system, combat_system)