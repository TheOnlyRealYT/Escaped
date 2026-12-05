"""The interfaces everybody codes against (from the design doc).

Do not change these without telling all four pairs.

`state` (passed to update/on_use) provides:
    state.inventory            set of item names
    state.message(text)        show an on-screen message
    state.open_keypad(code, on_success)
    state.player_pos           (x, y, z)
    state.view_dir             unit vector the camera looks along
"""


class Interactable:
    def __init__(self, name, position, prompt):
        self.name = name
        self.position = position
        self.prompt = prompt

    def on_use(self, state):
        """Called when the player presses E on this object."""


class Level:
    spawn = (0.0, 1.6, 0.0)  # camera start, eye height 1.6 m

    def __init__(self):
        self.colliders = []      # (min_x, min_z, max_x, max_z)
        self.interactables = []

    def load(self):
        """Create models, display lists and objects. Needs an OpenGL context."""

    def update(self, dt, state):
        pass

    def draw(self):
        pass

    def is_complete(self):
        return False
