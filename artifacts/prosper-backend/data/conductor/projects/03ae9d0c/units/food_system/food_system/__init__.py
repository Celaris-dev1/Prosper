"""Food system: spawn and consume food."""
from .events import EventEmitter, food_events
from .spawner import FoodSpawner
from .eat import FoodEater

__all__ = ['EventEmitter', 'food_events', 'FoodSpawner', 'FoodEater']