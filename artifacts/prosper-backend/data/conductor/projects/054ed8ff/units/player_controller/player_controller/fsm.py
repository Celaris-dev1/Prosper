from .player import PlayerState

class AnimationFSM:
    def __init__(self):
        self.animations = {
            PlayerState.IDLE: "idle",
            PlayerState.RUN: "run",
            PlayerState.JUMP: "jump",
            PlayerState.DOUBLE_JUMP: "double_jump",
            PlayerState.FALL: "fall",
            PlayerState.WALL_SLIDE: "wall_slide",
        }

    def get_animation(self, state):
        return self.animations.get(state, "idle")