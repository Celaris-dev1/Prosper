"""Handles food consumption and triggers growth/score events."""
from .events import food_events

class FoodEater:
    """Detects head-over-food collisions and emits events."""
    def __init__(self):
        pass

    def check_eat(self, head, foods):
        """
        Check if the snake head is on any food.
        Returns the index of the eaten food, or None.
        """
        for i, food in enumerate(foods):
            if head == food:
                # Emit events
                food_events.emit('food_eaten', food)
                food_events.emit('score_increment', 1)  # or configurable
                food_events.emit('growth_trigger', 1)   # grow by 1 segment
                return i
        return None