extends Area2D
class_name CollectibleCoin

const ScoreManager = preload("res://scripts/collectible_system/score_manager.gd")
signal collected

@export var coin_id: String = ""
@export var points: int = 100
@export var respawn_time: float = 5.0
@export var particle_scene: PackedScene
@export var animation_player: AnimationPlayer

var is_collected: bool = false
var can_collect: bool = true

func _ready():
	if animation_player:
		animation_player.play("spin")
	pass

func _on_body_entered(body):
	if not can_collect:
		return
	if body is CharacterBody2D:
		var score_manager = get_node("/root/ScoreManager")
		if score_manager == null:
			score_manager = ScoreManager.new()
			get_tree().root.add_child(score_manager)
		if not score_manager.is_coin_collected(coin_id):
			collect(body)

func collect(body):
	can_collect = false
	is_collected = true
	score_manager.add_score(points)
	score_manager.register_coin(coin_id)
	collected.emit()
	queue_particle_effect()
	hide()
	await get_tree().create_timer(respawn_time).timeout
	respawn()

func queue_particle_effect():
	if particle_scene:
		var particles = particle_scene.instantiate()
		particles.global_position = global_position
		get_parent().add_child(particles)
		particles.finished.connect(_on_particles_finished.bind(particles))

func _on_particles_finished(particles):
	particles.queue_free()

func respawn():
	is_collected = false
	can_collect = true
	show()
	if animation_player:
		animation_player.play("spin")