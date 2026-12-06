"""TestRoom: a plain box room to test movement and collision (Milestone 2).

Walk onto the green pad to complete the level.
"""
from OpenGL.GL import *

from core.contracts import Level

HALF = 5.0      # room is 10 m x 10 m
WALL_T = 0.5


def _box(min_x, min_z, max_x, max_z, height, color):
    """Draw an axis-aligned box standing on the floor."""
    glColor3f(*color)
    glBegin(GL_QUADS)
    glVertex3f(min_x, 0, max_z); glVertex3f(max_x, 0, max_z)       # +Z
    glVertex3f(max_x, height, max_z); glVertex3f(min_x, height, max_z)
    glVertex3f(max_x, 0, min_z); glVertex3f(min_x, 0, min_z)       # -Z
    glVertex3f(min_x, height, min_z); glVertex3f(max_x, height, min_z)
    glVertex3f(max_x, 0, max_z); glVertex3f(max_x, 0, min_z)       # +X
    glVertex3f(max_x, height, min_z); glVertex3f(max_x, height, max_z)
    glVertex3f(min_x, 0, min_z); glVertex3f(min_x, 0, max_z)       # -X
    glVertex3f(min_x, height, max_z); glVertex3f(min_x, height, min_z)
    glVertex3f(min_x, height, max_z); glVertex3f(max_x, height, max_z)  # top
    glVertex3f(max_x, height, min_z); glVertex3f(min_x, height, min_z)
    glEnd()


class TestRoom(Level):
    spawn = (0.0, 1.6, 3.0)

    def load(self):
        t = WALL_T
        self.walls = [
            (-HALF - t, -HALF - t, HALF + t, -HALF),
            (-HALF - t, HALF, HALF + t, HALF + t),
            (-HALF - t, -HALF, -HALF, HALF),
            (HALF, -HALF, HALF + t, HALF),
        ]
        self.obstacles = [
            (-1.0, -1.0, 1.0, 1.0),
            (2.5, -3.5, 3.5, -2.5),
        ]
        self.colliders = self.walls + self.obstacles
        self.pad = (3.0, 3.0, 4.5, 4.5)
        self.done = False

        self.list_id = glGenLists(1)
        glNewList(self.list_id, GL_COMPILE)
        self._build()
        glEndList()

    def _build(self):
        glColor3f(0.35, 0.3, 0.25)  # floor
        glBegin(GL_QUADS)
        glVertex3f(-HALF, 0, HALF); glVertex3f(HALF, 0, HALF)
        glVertex3f(HALF, 0, -HALF); glVertex3f(-HALF, 0, -HALF)
        glEnd()

        x0, z0, x1, z1 = self.pad
        glColor3f(0.2, 0.8, 0.3)    # exit pad
        glBegin(GL_QUADS)
        glVertex3f(x0, 0.01, z1); glVertex3f(x1, 0.01, z1)
        glVertex3f(x1, 0.01, z0); glVertex3f(x0, 0.01, z0)
        glEnd()

        for a, b, c, d in self.walls:
            _box(a, b, c, d, 3.0, (0.6, 0.6, 0.65))
        for a, b, c, d in self.obstacles:
            _box(a, b, c, d, 1.0, (0.7, 0.35, 0.3))

    def update(self, dt, state):
        x, _, z = state.player_pos
        x0, z0, x1, z1 = self.pad
        if x0 <= x <= x1 and z0 <= z <= z1:
            self.done = True

    def draw(self):
        glCallList(self.list_id)

    def is_complete(self):
        return self.done
