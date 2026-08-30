class Text:
    def __init__(self, text):
        self.text = self.escape(text)
    @staticmethod
    def escape(text):
        return str(text).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;').replace("'", '&#39;')
    def __str__(self):
        return self.text

class Scene:
    def __init__(self, ui_manager):
        self.ui_manager = ui_manager
        self.listeners = []
        self.sprite = None  # may be missing
    def on_enter(self):
        pass
    def on_exit(self):
        self.cleanup()
    def handle_event(self, event):
        pass
    def render(self):
        return ""
    def resize(self, width, height):
        pass
    def cleanup(self):
        for listener in self.listeners:
            self.ui_manager.remove_event_listener(listener)
        self.listeners.clear()
    def add_event_listener(self, event_type, callback):
        listener = (event_type, callback)
        self.listeners.append(listener)
        self.ui_manager.add_event_listener(event_type, callback)

class UIManager:
    def __init__(self):
        self.current_scene = None
        self.event_listeners = {}
        self.width = 800
        self.height = 600
        self._switching = False
        self.game_scene = None  # set externally
        self._quit_callback = None
    def set_game_scene(self, scene):
        self.game_scene = scene
    def set_quit_callback(self, callback):
        self._quit_callback = callback
    def quit(self):
        if self._quit_callback:
            self._quit_callback()
    def switch_scene(self, scene):
        if self._switching:
            return
        self._switching = True
        try:
            if self.current_scene:
                self.current_scene.on_exit()
            self.current_scene = scene
            if scene:
                scene.on_enter()
        finally:
            self._switching = False
    def add_event_listener(self, event_type, callback):
        if event_type not in self.event_listeners:
            self.event_listeners[event_type] = []
        self.event_listeners[event_type].append(callback)
    def remove_event_listener(self, listener):
        event_type, callback = listener
        if event_type in self.event_listeners:
            self.event_listeners[event_type] = [cb for cb in self.event_listeners[event_type] if cb != callback]
    def handle_event(self, event):
        if self.current_scene:
            self.current_scene.handle_event(event)
        event_type = event.get('type')
        if event_type in self.event_listeners:
            for cb in self.event_listeners[event_type]:
                cb(event)
    def render(self):
        if self.current_scene:
            return self.current_scene.render()
        return ""
    def resize(self, width, height):
        self.width = width
        self.height = height
        if self.current_scene:
            self.current_scene.resize(width, height)
    def cleanup(self):
        if self.current_scene:
            self.current_scene.on_exit()
        self.event_listeners.clear()