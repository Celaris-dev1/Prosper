from .models import Level, Platform, Coin, GoalFlag
import json

class LevelGenerator:
    @staticmethod
    def generate_level(level_data):
        # Basic generation for demo; enhance with procedural logic later
        platforms = [Platform(**p) for p in level_data['platforms']]
        coins = [Coin(**c) for c in level_data['coins']]
        goal_flag = GoalFlag(**level_data['goal_flag'])
        return Level(level_data['id'], platforms, coins, goal_flag)

class LevelValidator:
    @staticmethod
    def validate_level(level):
        # Check for at least one platform and coin, and a goal flag
        if not level.platforms or not level.coins or not level.goal_flag:
            raise ValueError("Level missing critical elements")
        # TO DO: Implement pathfinding to ensure reachable goal

def load_level_from_json(file_path):
    with open(file_path, 'r') as f:
        level_data = json.load(f)
        return LevelGenerator.generate_level(level_data)