from .index import Scene, Text

class GameHud(Scene):
    def __init__(self, ui_manager):
        super().__init__(ui_manager)
        self.score = 0
        self.level = 1
        self.timer = 0
        self.score_text = Text("Score: 0")
        self.level_text = Text("Level: 1")
        self.timer_text = Text("Time: 0")
        self.add_event_listener("score_update", self.update_score)
        self.add_event_listener("level_update", self.update_level)
        self.add_event_listener("timer_update", self.update_timer)
    def update_score(self, event):
        self.score = event.get("score", 0)
        self.score_text = Text(f"Score: {self.score}")
    def update_level(self, event):
        self.level = event.get("level", 1)
        self.level_text = Text(f"Level: {self.level}")
    def update_timer(self, event):
        self.timer = event.get("time", 0)
        self.timer_text = Text(f"Time: {self.timer}")
    def render(self):
        return f"{self.score_text}\n{self.level_text}\n{self.timer_text}"
    def resize(self, width, height):
        pass