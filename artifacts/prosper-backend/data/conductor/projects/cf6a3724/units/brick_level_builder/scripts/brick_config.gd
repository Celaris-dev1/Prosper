extends RefCounted

## Brick configuration constants and helpers for Block Blaster levels.
## Exported to be imported by level_generator.gd and level_data.gd.

# Brick hit counts (1-3)
enum BrickHitCount { HIT_1 = 1, HIT_2 = 2, HIT_3 = 3 }

# Brick colors (matching Godot Color constants for clarity)
enum BrickColor {
	COLOR_RED,
	COLOR_GREEN,
	COLOR_BLUE,
	COLOR_YELLOW,
	COLOR_PURPLE,
	COLOR_ORANGE
}

# Color to hit count mapping (higher hit counts get "stronger" colors)
const COLOR_BY_HITS: Dictionary = {
	HIT_1: COLOR_RED,
	HIT_2: COLOR_GREEN,
	HIT_3: COLOR_BLUE
}

# Default brick dimensions (in pixels)
const BRICK_WIDTH: int = 64
const BRICK_HEIGHT: int = 32

# Default grid spacing (in pixels)
const GRID_SPACING: int = 8

# Maximum bricks per row (for validation)
const MAX_BRICKS_PER_ROW: int = 12

# Screen boundaries (in pixels) - assuming 800x600 base resolution
const SCREEN_WIDTH: int = 800
const SCREEN_HEIGHT: int = 600

# Top margin for bricks (to leave space for UI)
const TOP_MARGIN: int = 50

# Method to get color from hit count
func get_color_from_hits(hits: int) -> Color:
	match hits:
		HIT_1:
			return Color.RED
		HIT_2:
			return Color.GREEN
		HIT_3:
			return Color.BLUE
		_:
			return Color.WHITE  # fallback

# Method to validate brick position
func is_position_valid(x: int, y: int) -> bool:
	var max_x: int = SCREEN_WIDTH - BRICK_WIDTH
	var max_y: int = SCREEN_HEIGHT - TOP_MARGIN - BRICK_HEIGHT
	return x >= 0 and x <= max_x and y >= TOP_MARGIN and y <= max_y

# Method to calculate position from grid coordinates
func grid_to_position(grid_x: int, grid_y: int) -> Vector2:
	var x: int = grid_x * (BRICK_WIDTH + GRID_SPACING)
	var y: int = TOP_MARGIN + grid_y * (BRICK_HEIGHT + GRID_SPACING)
	return Vector2(x, y)