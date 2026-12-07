"""InteractionDemo: a small room with a whole mini puzzle, to try game/ before the real levels exist.

    1. Walk to the blue box (the computer) and press E. Type 0415, press Enter.
    2. The brown box (the drawer) lights up. Press E to take the key.
    3. Walk to the red panel on the right wall (the door) and press E.
       It needs the key; unlocking it completes the level.

To play it, see the LEVELS lines in core/game.py.
It is also a template for how a real level wires up interactables.
"""
from OpenGL.GL import *

from core.contracts import Level
from game.interactions import ItemLock, KeypadObject, Pickup
from levels.test_room import HALF, WALL_T, _box

CODE = "0415"


class InteractionDemo(Level):
    spawn = (0.0, 1.6, 3.0)

    def load(self):
        t = WALL_T
        walls = [
            (-HALF - t, -HALF - t, HALF + t, -HALF),
            (-HALF - t, HALF, HALF + t, HALF + t),
            (-HALF - t, -HALF, -HALF, HALF),
            (HALF, -HALF, HALF + t, HALF),
        ]
        self.computer_box = (-3.5, -4.5, -2.5, -3.5)
        self.drawer_box = (-0.5, -4.5, 0.5, -3.5)
        self.colliders = walls + [self.computer_box, self.drawer_box]
        self.walls = walls
        self.build_objects()

        self.room_list = glGenLists(1)
        glNewList(self.room_list, GL_COMPILE)
        glColor3f(0.35, 0.3, 0.25)      # floor
        glBegin(GL_QUADS)
        glVertex3f(-HALF, 0, HALF); glVertex3f(HALF, 0, HALF)
        glVertex3f(HALF, 0, -HALF); glVertex3f(-HALF, 0, -HALF)
        glEnd()
        for a, b, c, d in walls:
            _box(a, b, c, d, 3.0, (0.6, 0.6, 0.65))
        glEndList()

    def build_objects(self):
        """The puzzle logic. No OpenGL in here, so dev/tests can run it."""
        self.key = Pickup("key", (0.0, 0.5, -4.0), "demo_key", prompt="Take the key from the drawer",
                          enabled=False)
        self.computer = KeypadObject(
            "computer", (-3.0, 0.5, -4.0), "Use the computer", CODE,
            on_success=self._computer_solved, title="Computer: enter the 4-digit code")
        self.door = ItemLock(
            "door", (HALF, 1.0, 0.0), "Open the door", needs="demo_key",
            locked_text="The door is locked. Find the key.", unlocked_text="The door opens.",
            reach=2.5)
        self.interactables = [self.computer, self.key, self.door]

    def _computer_solved(self, state):
        state.message("Click. Something opened in the drawer.")
        self.key.enabled = True

    def update(self, dt, state):
        pass

    def draw(self):
        glCallList(self.room_list)
        x0, z0, x1, z1 = self.computer_box
        _box(x0, z0, x1, z1, 1.0, (0.25, 0.4, 0.8))
        x0, z0, x1, z1 = self.drawer_box
        _box(x0, z0, x1, z1, 0.8, (0.85, 0.55, 0.2) if self.key.enabled else (0.4, 0.3, 0.2))
        done = self.door.unlocked
        _box(HALF - 0.15, -0.6, HALF, 0.6, 2.2, (0.2, 0.8, 0.3) if done else (0.8, 0.2, 0.2))

    def is_complete(self):
        return self.door.unlocked
