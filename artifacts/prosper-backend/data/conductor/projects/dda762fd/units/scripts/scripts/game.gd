extends Node

const Obstacle = preload("res://scripts/scripts/obstacle.gd")
const Orb = preload("res://scripts/scripts/orb.gd")
const Player = preload("res://scripts/scripts/player.gd")
@export var player_scene: PackedScene
@export var obstacle_scene: PackedScene
@export var orb_scene: PackedScene

@export var spawn_interval: float = 1.0
@export var obstacle_speed: float = 10.0
@export var orb_spawn_chance: float = 0.3
@export var win_score: int = 100
@export var win_time: float = 60.0

var player: Player
var score: int = 0
var elapsed_time: float = 0.0
var game_over: bool = false

@onready var spawn_timer: Timer = $SpawnTimer

func _ready():
    # Create player
    if player_scene:
        player = player_scene.instantiate()
    else:
        player = Player.new()
    add_child(player)
    player.score_changed.connect(_on_score_changed)
    player.player_died.connect(_on_player_died)

    # Ensure spawn timer exists
    if not spawn_timer:
        spawn_timer = Timer.new()
        spawn_timer.name = "SpawnTimer"
        add_child(spawn_timer)
    spawn_timer.wait_time = spawn_interval
    spawn_timer.timeout.connect(_on_spawn_timer_timeout)
    spawn_timer.start()

func _process(delta):
    if game_over:
        return
    elapsed_time += delta
    if elapsed_time >= win_time:
        end_game(true)

func _on_spawn_timer_timeout():
    if game_over:
        return
    if randf() < orb_spawn_chance:
        spawn_orb()
    else:
        spawn_obstacle()

func spawn_obstacle():
    var obstacle: Obstacle
    if obstacle_scene:
        obstacle = obstacle_scene.instantiate()
    else:
        obstacle = Obstacle.new()
    # Set collision layer (2) and add visual/collision shapes
    obstacle.collision_layer = 2
    obstacle.collision_mask = 0
    # Add a mesh and collision shape if not present
    if not obstacle.get_node_or_null("MeshInstance3D"):
        var mesh = MeshInstance3D.new()
        mesh.name = "MeshInstance3D"
        var box = BoxMesh.new()
        box.size = Vector3(1, 1, 1)
        mesh.mesh = box
        obstacle.add_child(mesh)
    if not obstacle.get_node_or_null("CollisionShape3D"):
        var col = CollisionShape3D.new()
        col.name = "CollisionShape3D"
        var shape = BoxShape3D.new()
        shape.size = Vector3(1, 1, 1)
        col.shape = shape
        obstacle.add_child(col)
    obstacle.global_position = Vector3(randf_range(-5, 5), randf_range(-3, 3), -20)
    obstacle.speed = obstacle_speed
    add_child(obstacle)

func spawn_orb():
    var orb: Orb
    if orb_scene:
        orb = orb_scene.instantiate()
    else:
        orb = Orb.new()
    # Set collision layer (4) and add visual/collision shapes
    orb.collision_layer = 4
    orb.collision_mask = 0
    if not orb.get_node_or_null("MeshInstance3D"):
        var mesh = MeshInstance3D.new()
        mesh.name = "MeshInstance3D"
        var sphere = SphereMesh.new()
        sphere.radius = 0.5
        sphere.height = 1.0
        mesh.mesh = sphere
        orb.add_child(mesh)
    if not orb.get_node_or_null("CollisionShape3D"):
        var col = CollisionShape3D.new()
        col.name = "CollisionShape3D"
        var shape = SphereShape3D.new()
        shape.radius = 0.5
        col.shape = shape
        orb.add_child(col)
    orb.global_position = Vector3(randf_range(-5, 5), randf_range(-3, 3), -20)
    orb.speed = obstacle_speed * 0.8
    add_child(orb)

func _on_score_changed(new_score: int):
    score = new_score
    if score >= win_score:
        end_game(true)

func _on_player_died():
    end_game(false)

func end_game(win: bool):
    if game_over:
        return
    game_over = true
    spawn_timer.stop()
    get_tree().paused = true
    print("Game over: ", "Win" if win else "Lose")