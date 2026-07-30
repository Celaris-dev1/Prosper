extends CharacterBody2D

@export var speed: float = 150.0
@export var detection_range: float = 300.0
@export var attack_range: float = 100.0
@export var damage: int = 10

var nav_agent: NavigationAgent2D
var player: Node2D
var is_chasing: bool = false

func _ready() -> void:
	nav_agent = $NavigationAgent2D
	nav_agent.target_position = global_position

func _physics_process(delta: float) -> void:
	if player == null:
		player = GameManager.get_player()
		
	if player:
		var distance := global_position.distance_to(player.global_position)
		
		if distance < detection_range:
			is_chasing = true
		elif distance > detection_range * 1.5:
			is_chasing = false
			
		if is_chasing:
			nav_agent.target_position = player.global_position
			var next_path := nav_agent.get_next_path_segment()
			
			if next_path != Vector2.ZERO:
				velocity = next_path.normalized() * speed
			else:
				velocity = Vector2.ZERO
		else:
			velocity = velocity.move_toward(Vector2.ZERO, delta * 10.0)
	else:
		velocity = velocity.move_toward(Vector2.ZERO, delta * 10.0)
		
	move_and_slide()

func take_damage(amount: int) -> void:
	queue_free()
	GameWorld.register_enemy_death(self)
	GameManager.add_score(50)