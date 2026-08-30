# Design Guidelines for Godot Playtest Runner

## Sprite Standards
- All sprites must be **64x64 pixels** for characters, **32x32 pixels** for coins, and **16x16 pixels** for hazards (spikes).
- Sprites must use **PNG format** with transparency where needed.
- Sprite sheets must be **power-of-two** dimensions (e.g., 256x256, 512x512) for optimal rendering.

## Collision Shapes
- **CharacterBody2D**: Use `CollisionShape2D` with a `RectangleShape2D` of size `(48, 64)` for the player.
- **Platforms**: Use `CollisionShape2D` with a `RectangleShape2D` matching the sprite width and a height of `8`.
- **Coins**: Use `CollisionShape2D` with a `CircleShape2D` of radius `12`.
- **Spikes**: Use `CollisionShape2D` with a `RectangleShape2D` of size `(16, 16)`.
- **Exit Portal**: Use `CollisionShape2D` with a `CircleShape2D` of radius `24`.

## Animation Timings
- **Player Idle**: 4 frames, 0.1 seconds per frame (4 FPS).
- **Player Run**: 6 frames, 0.08 seconds per frame (~12.5 FPS).
- **Player Jump**: 4 frames, 0.1 seconds per frame (4 FPS).
- **Coin Spin**: 8 frames, 0.05 seconds per frame (20 FPS).
- **Portal Swirl**: 12 frames, 0.04 seconds per frame (~25 FPS).

## Layer Assignments
- **Player**: Layer `1` (bitmask `1`).
- **Platforms**: Layer `2` (bitmask `2`).
- **Coins**: Layer `3` (bitmask `4`).
- **Spikes**: Layer `4` (bitmask `8`).
- **Exit Portal**: Layer `5` (bitmask `16`).
- **UI**: Layer `10` (bitmask `1024`).

## Node Structure Rules
- All scenes must have a root node of type `Node2D` or `CharacterBody2D`.
- Collision nodes must be direct children of the visual node (e.g., `Sprite2D`).
- Animation players must be named `AnimationPlayer` and be direct children of the root.
- Scripts must be attached to the root node and named after the scene (e.g., `player.gd` for `player.tscn`).

## Edge Cases to Validate
- Missing sprites or collision shapes.
- Incorrect layer assignments (e.g., spikes on the same layer as the player).
- Invalid node structures (e.g., `CollisionShape2D` without a parent `Sprite2D`).
- Animation timings outside the specified ranges.