extends UnitTest

func test_patrol_logic():
    var enemy_ai = EnemyAI.new()
    enemy_ai.patrol_points = load("res://test_patrol_points.tres")
    enemy_ai._ready()
    assert_not_null(enemy_ai.patrol_points)
    # Mock movement and assert position changes correctly

func test_aggro_radius():
    var enemy_ai = EnemyAI.new()
    var player = PlayerController.new()
    enemy_ai.on_aggro_area_entered(player.get_collision_shape())
    assert_true(enemy_ai.is_aggroed)
    enemy_ai.on_aggro_area_exited(player.get_collision_shape())
    assert_false(enemy_ai.is_aggroed)