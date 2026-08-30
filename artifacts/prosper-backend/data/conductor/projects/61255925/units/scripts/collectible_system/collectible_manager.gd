extends Node

class_name CollectibleManager

signal collectible_collected(value: int)
signal all_collectibles_collected

@export var coin_scene: PackedScene
@export var total_collectibles: int = 0
@export var collected: int = 0

var collectibles: Array = []

func _ready():
    spawn_collectibles()
    connect_signals()

func spawn_collectibles():
    for i in range(total_collectibles):
        var coin = coin_scene.instantiate()
        add_child(coin)
        collectibles.append(coin)
        coin.connect("collected", Callable(self, "_on_coin_collected"))

func connect_signals():
    pass

func _on_coin_collected(value: int):
    collected += 1
    emit_signal("collectible_collected", value)
    if collected >= total_collectibles:
        emit_signal("all_collectibles_collected")

func reset():
    for coin in collectibles:
        coin.queue_free()
    collectibles.clear()
    collected = 0
    spawn_collectibles()