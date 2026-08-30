from .index import Scene, Text

class MenuScene(Scene):
    def __init__(self, ui_manager):
        super().__init__(ui_manager)
        self.title = Text("Snake Eater Reborn")
        self.buttons = [
            {"label": "Start", "action": "start"},
            {"label": "Options", "action": "options"},
            {"label": "Quit", "action": "quit"}
        ]
        self.selected_index = 0
        self.add_event_listener("keydown", self.handle_keydown)
        self.add_event_listener("click", self.handle_click)
    def handle_keydown(self, event):
        key = event.get("key")
        if key == "ArrowUp":
            self.selected_index = (self.selected_index - 1) % len(self.buttons)
        elif key == "ArrowDown":
            self.selected_index = (self.selected_index + 1) % len(self.buttons)
        elif key == "Enter":
            self.activate_button(self.selected_index)
    def handle_click(self, event):
        x = event.get("x")
        y = event.get("y")
        if x is None or y is None:
            return
        # Simple hit test: each button is at a fixed position
        for i, button in enumerate(self.buttons):
            # Assume button rect: x=100, y=100+i*50, width=200, height=30
            if 100 <= x <= 300 and (100 + i*50) <= y <= (130 + i*50):
                self.activate_button(i)
                break
    def activate_button(self, index):
        action = self.buttons[index]["action"]
        if action == "start":
            if self.ui_manager.game_scene:
                self.ui_manager.switch_scene(self.ui_manager.game_scene)
        elif action == "options":
            # Not implemented
            pass
        elif action == "quit":
            self.ui_manager.quit()
    def render(self):
        lines = []
        lines.append(str(self.title))
        lines.append("")
        for i, button in enumerate(self.buttons):
            prefix = "> " if i == self.selected_index else "  "
            lines.append(prefix + button["label"])
        return "\n".join(lines)
    def resize(self, width, height):
        # Adjust layout if needed
        pass