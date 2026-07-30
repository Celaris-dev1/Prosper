extends CanvasLayer

const COLOR_PRIMARY = Color("#C9A84C")
const COLOR_SURFACE = Color("#2D1F15")

@onready var grid: GridContainer = $GridContainer
@onready var bg: ColorRect = $Background

func _ready() -> void:
	Input.action_press("inventory")
	bg.color = Color("#1A0F0A99")

func toggle_inventory(show: bool) -> void:
	visible = show
	if show:
		populate_grid()
	else:
		grid.clear()

func populate_grid() -> void:
	var items = GameManager.player_stats.get("inventory", [])
	for item in items:
		var slot = TextureRect.new()
		slot.texture = item.icon
		slot.expand_mode = TextureRect.EXPAND_FILL
		slot.mouse_filter = Control.MOUSE_FILTER_PASS
		slot.custom_minimum_size = Vector2(40, 40)
		grid.add_child(slot)

func _input(event: InputEvent) -> void:
	if event.is_action_pressed("inventory"):
		toggle_inventory(not visible)