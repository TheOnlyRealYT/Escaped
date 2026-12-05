"""THE SHARED INTERFACE. Changes here need Team A AND Team B to agree.

Teams C/D: subclass Level (one file in levels/) and use Interactable.
Never create a window, a task/loop, or listen to the keyboard.

World axes (Panda3D): X right, Y forward/north, Z up, 1 unit = 1 metre.
"""
from core import collision


class Interactable:
    """Something the player can look at (within 2 m / 30 deg) and press E on."""

    def __init__(self, name, position, prompt="Press E to use"):
        self.name = name
        self.position = position      # (x, y, z) world position of its centre
        self.prompt = prompt          # text shown while it is the target
        self.enabled = True           # False = invisible to the interaction system

    def on_use(self, state):
        """Called when the player presses E on it. Change DATA only."""


class Level:
    name = "level"
    spawn = (0.0, 0.0, 0.0)           # where the player's FEET start (camera adds eye height)
    spawn_heading = 0.0               # degrees; 0 = looking toward +Y
    clear_color = (0.05, 0.05, 0.08)  # background colour
    exit_zone = None                  # (min_x, min_y, max_x, max_y) or None

    def __init__(self):
        self.colliders = []           # (min_x, min_y, max_x, max_y) wall boxes
        self.interactables = []
        self.complete = False
        self.game = None              # the Game (ShowBase): render, camera, loader
        self.root = None              # NodePath holding everything of this level
        self._collider_np = None

    # ---- lifecycle -------------------------------------------------------
    def load(self, game):
        """Called once at start-up for every level (all levels are preloaded)."""
        self.game = game
        self.root = game.render.attachNewNode(self.name)
        self.build_logic()            # colliders, interactables, flags: NO Panda3D needed
        self.build_scene()            # models, lights: needs Panda3D
        self.rebuild_colliders()

    def build_logic(self):
        """Puzzle data only. Must run without a window so it can be unit-tested."""

    def build_scene(self):
        """Create visible things under self.root (load models, lights, fog)."""

    def on_enter(self):
        """The player has just arrived in this level."""

    def on_exit(self):
        """The player is leaving this level."""

    def update(self, dt, state):
        """Puzzle logic every frame. dt is in seconds."""

    def is_complete(self):
        return self.complete

    def unload(self):
        if self.root is not None:
            self.root.removeNode()
            self.root = None

    # ---- collision ---------------------------------------------------------
    def rebuild_colliders(self):
        if self._collider_np is not None:
            self._collider_np.removeNode()
        self._collider_np = collision.attach_boxes(self.root, self.colliders)

    def add_collider(self, box):
        self.colliders.append(box)
        if self.root is not None:
            self.rebuild_colliders()
        return box

    #def remove_collider(self, box):
       # if box in self.colliders: