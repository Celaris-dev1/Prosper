class Enemy:
    def __init__(self, hp, damage, speed):
        self.hp = hp
        self.damage = damage
        self.speed = speed

class PlayerShip:
    def __init__(self, hp, damage, speed):
        self.hp = hp
        self.damage = damage
        self.speed = speed

class CombatOutcome:
    def __init__(self, player_win, time_to_kill):
        self.player_win = player_win
        self.time_to_kill = time_to_kill