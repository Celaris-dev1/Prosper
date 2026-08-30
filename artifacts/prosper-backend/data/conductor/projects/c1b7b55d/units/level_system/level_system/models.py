class Level:
    def __init__(self, id, platforms, coins, goal_flag):
        self.id = id
        self.platforms = platforms
        self.coins = coins
        self.goal_flag = goal_flag

class Platform:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height

class Coin:
    def __init__(self, x, y):
        self.x = x
        self.y = y

class GoalFlag:
    def __init__(self, x, y):
        self.x = x
        self.y = y