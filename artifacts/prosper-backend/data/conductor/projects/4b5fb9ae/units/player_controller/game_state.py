class GameState:
    def __init__(self, player_name="Player", health=100, position=(0, 0)):
        self.player_name = player_name
        self.health = health
        self.position = position
        self.inventory = []

    def move(self, dx, dy):
        x, y = self.position
        self.position = (x + dx, y + dy)

    def take_damage(self, amount):
        self.health -= amount
        if self.health < 0:
            self.health = 0

    def add_item(self, item):
        self.inventory.append(item)

    def __repr__(self):
        return f"GameState(player_name={self.player_name!r}, health={self.health}, position={self.position!r})"