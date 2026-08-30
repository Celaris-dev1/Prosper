extends RefCounted
class_name HitEffects

## HitEffects.gd
## Handles visual and audio effects for collision hits.
## Manages effect pooling and cooldowns to prevent spam.

@export var debug_effects: bool = false

# Effect scene paths (set in editor or via code)
@export var small_explosion_scene: PackedScene
@export var big_explosion_scene: PackedScene
@export var electric_spark_scene: PackedScene
@export var ice_freeze_scene: PackedScene
@export var fire_burn_scene: PackedScene

# Audio streams
@export var hit_sound: AudioStream
@export var explosion_sound: AudioStream
@export var electric_sound: AudioStream

# Effect pooling
var effect_pools: Dictionary = {}
var active_effects: Array = []

# Cooldown tracking
var hit_effect_cooldowns: Dictionary = {}

## Initialize effect pools
func _init():
	_initialize_effect_pools()

## Initialize pools for each effect type
func _initialize_effect_pools():
	effect_pools = {
		HitEffectType.SMALL_EXPLOSION: [],
		HitEffectType.BIG_EXPLOSION: [],
		HitEffectType.ELECTRIC_SPARK: [],
		HitEffectType.ICE_FREEZE: [],
		HitEffectType.FIRE_BURN: [],
	}

## Get or create an effect instance from pool
func _get_effect_instance(effect_type: int) -> Node2D:
	var pool: Array = effect_pools.get(effect_type, [])
	var instance: Node2D

	if pool.size() > 0:
		instance = pool.pop_back()
	else:
		instance = _create_new_effect(effect_type)

	active_effects.append(instance)
	return instance

## Create a new effect instance
func _create_new_effect(effect_type: int) -> Node2D:
	var scene: PackedScene
	match effect_type:
		HitEffectType.SMALL_EXPLOSION:
			scene = small_explosion_scene
		HitEffectType.BIG_EXPLOSION:
			scene = big_explosion_scene
		HitEffectType.ELECTRIC_SPARK:
			scene = electric_spark_scene
		HitEffectType.ICE_FREEZE:
			scene = ice_freeze_scene
		HitEffectType.FIRE_BURN:
			scene = fire_burn_scene
		_:
			scene = small_explosion_scene

	if scene:
		var instance: Node2D = scene.instantiate()
		return instance
	else:
		var instance: Node2D = Node2D.new()
		var sprite: Sprite2D = Sprite2D.new()
		sprite.texture = _get_default_effect_texture(effect_type)
		instance.add_child(sprite)
		return instance

## Get default texture for effect type (fallback)
func _get_default_effect_texture(effect_type: int) -> Texture2D:
	var texture: Texture2D = Texture2D.new()
	texture.create(32, 32, Image.FORMAT_RGBA8)
	var image: Image = Image.create(32, 32, false, Image.FORMAT_RGBA8)
	image.fill(Color.WHITE)
	texture.set_image(image)
	return texture

## Play a hit effect at a position
## @param position: World position for the effect
## @param effect_type: Type of effect to play
## @param parent: Node to add the effect to (defaults to current scene)
## @param scale: Scale of the effect
## @param rotation: Rotation in radians
func play_hit_effect(
	position: Vector2,
	effect_type: int = HitEffectType.SMALL_EXPLOSION,
	parent: Node2D = null,
	scale: Vector2 = Vector2.ONE,
	rotation: float = 0.0
) -> void:
	var cooldown_key: String = "effect_%d_%s" % [effect_type, position]
	var current_time: float = Time.get_ticks_msec() / 1000.0

	# Check cooldown to prevent effect spam
	if hit_effect_cooldowns.has(cooldown_key):
		if current_time - hit_effect_cooldowns[cooldown_key] < HIT_COOLDOWN:
			if debug_effects:
				print("Hit effect on cooldown: %s" % cooldown_key)
			return

	hit_effect_cooldowns[cooldown_key] = current_time

	# Determine parent node
	var target_parent: Node2D = parent
	if target_parent == null:
		target_parent = get_tree().current_scene as Node2D
		if target_parent == null:
			return

	# Get effect instance
	var effect: Node2D = _get_effect_instance(effect_type)
	if effect == null:
		return

	# Configure effect
	effect.position = position
	effect.scale = scale
	effect.rotation = rotation
	effect.visible = true

	# Add to parent and start animation
	target_parent.add_child(effect)
	_start_effect_animation(effect, effect_type)

## Start the effect animation
func _start_effect_animation(effect: Node2D, effect_type: int) -> void:
	var anim_player: AnimationPlayer = effect.find_child("AnimationPlayer", true, false) as AnimationPlayer

	if anim_player:
		var anim_name: String
		match effect_type:
			HitEffectType.SMALL_EXPLOSION:
				anim_name = "small_explosion"
			HitEffectType.BIG_EXPLOSION:
				anim_name = "big_explosion"
			HitEffectType.ELECTRIC_SPARK:
				anim_name = "electric_spark"
			HitEffectType.ICE_FREEZE:
				anim_name = "ice_freeze"
			HitEffectType.FIRE_BURN:
				anim_name = "fire_burn"
			_:
				anim_name = "default"

		if anim_player.has_animation(anim_name):
			anim_player.play(anim_name)
			# Connect to animation finished signal to return to pool
			anim_player.animation_finished.connect(_on_effect_animation_finished.bind(effect, effect_type))
		else:
			# Fallback: remove after a short delay
			var timer: Timer = Timer.new()
			timer.timeout.connect(_on_effect_timeout.bind(effect, effect_type))
			timer.timeout = 0.5
			effect.add_child(timer)
			timer.start()
	else:
		# No animation player, just remove after delay
		var timer: Timer = Timer.new()
		timer.timeout.connect(_on_effect_timeout.bind(effect, effect_type))
		timer.timeout = 0.3
		effect.add_child(timer)
		timer.start()

## Called when effect animation finishes
func _on_effect_animation_finished(anim_name: String, effect: Node2D, effect_type: int) -> void:
	_return_effect_to_pool(effect, effect_type)

## Called when effect timer times out
func _on_effect_timeout(effect: Node2D, effect_type: int) -> void:
	_return_effect_to_pool(effect, effect_type)

## Return effect to pool
func _return_effect_to_pool(effect: Node2D, effect_type: int) -> void:
	if effect in active_effects:
		active_effects.erase(effect)

	if effect.get_parent():
		effect.get_parent().remove_child(effect)

	effect.visible = false
	if effect_pools.has(effect_type):
		effect_pools[effect_type].append(effect)
	else:
		effect.queue_free()

## Play a hit sound
## @param sound_type: Type of sound to play (0 = hit, 1 = explosion, 2 = electric)
## @param position: Position for 2D sound (optional)
func play_hit_sound(sound_type: int = 0, position: Vector2 = Vector2.ZERO) -> void:
	var sound_stream: AudioStream
	match sound_type:
		0:
			sound_stream = hit_sound
		1:
			sound_stream = explosion_sound
		2:
			sound_stream = electric_sound
		_:
			sound_stream = hit_sound

	if sound_stream:
		var audio_player: AudioStreamPlayer2D = AudioStreamPlayer2D.new()
		audio_player.stream = sound_stream
		audio_player.position = position
		audio_player.play()

		# Auto-queue free after playing
		audio_player.finished.connect(audio_player.queue_free)

## Apply screen shake effect
## @param intensity: Shake intensity
## @param duration: Shake duration in seconds
func apply_screen_shake(intensity: float = 0.1, duration: float = 0.2) -> void:
	var camera: Camera2D = get_tree().current_scene.find_child("Camera2D", true, false) as Camera2D
	if camera:
		camera.shake(intensity, duration)

## Clean up all active effects
func cleanup() -> void:
	for effect in active_effects:
		if effect:
			effect.queue_free()
	active_effects.clear()
	effect_pools.clear()