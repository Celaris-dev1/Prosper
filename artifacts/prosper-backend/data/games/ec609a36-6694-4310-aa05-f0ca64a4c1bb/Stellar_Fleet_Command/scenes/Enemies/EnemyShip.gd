extends CharacterBody2D

signal enemy_destroyed(enemy_node: Node2D)

@onready var nav_agent: NavigationAgent2D = $NavigationAgent2D
@onready var sprite: Sprite2D = $Sprite2D

var target_player: Node2D = null
var hp: int = 50

func _ready() -> void:
	target_player = get_tree().get_first_node_in_group("Player")
	nav_agent.target_position = target_player.global_position if target_player else global_position
	sprite.modulate = Color(0.9059, 0.2980, 0.2353) # Danger Red

func _physics_process(delta: float) -> void:
	if target_player == null:
		return
		
	nav_agent.target_position = target_player.global_position
	var velocity := nav_agent.get_next_path_position()
	
	if global_position.distance_to(nav_agent.target_position) > 10:
		velocity = (nav_agent.target_position - global_position).normalized() * 150.0
		position += velocity * delta
	else:
		# Stop at distance
		velocity = Vector2.ZERO
		
	move_and_slide()

func take_damage(amount: int) -> void:
	hp -= amount
	if hp <= 0:
		enemy_destroyed.emit(self)
		queue_free()