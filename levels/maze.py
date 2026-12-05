import math
import random

import config
from OpenGL.GL import *

from core.contracts import Level
from levels.maze_grid import MazeGrid

def _draw_box(x, y, z, width, height, depth, color):
    hx = width / 2
    hy = height / 2
    hz = depth / 2

    glColor3f(*color)

    glBegin(GL_QUADS)

    # Front
    glVertex3f(x-hx, y-hy, z+hz)
    glVertex3f(x+hx, y-hy, z+hz)
    glVertex3f(x+hx, y+hy, z+hz)
    glVertex3f(x-hx, y+hy, z+hz)

    # Back
    glVertex3f(x+hx, y-hy, z-hz)
    glVertex3f(x-hx, y-hy, z-hz)
    glVertex3f(x-hx, y+hy, z-hz)
    glVertex3f(x+hx, y+hy, z-hz)

    # Right
    glVertex3f(x+hx, y-hy, z+hz)
    glVertex3f(x+hx, y-hy, z-hz)
    glVertex3f(x+hx, y+hy, z-hz)
    glVertex3f(x+hx, y+hy, z+hz)

    # Left
    glVertex3f(x-hx, y-hy, z-hz)
    glVertex3f(x-hx, y-hy, z+hz)
    glVertex3f(x-hx, y+hy, z+hz)
    glVertex3f(x-hx, y+hy, z-hz)

    # Top
    glVertex3f(x-hx, y+hy, z+hz)
    glVertex3f(x+hx, y+hy, z+hz)
    glVertex3f(x+hx, y+hy, z-hz)
    glVertex3f(x-hx, y+hy, z-hz)

    # Bottom
    glVertex3f(x-hx, y-hy, z-hz)
    glVertex3f(x+hx, y-hy, z-hz)
    glVertex3f(x+hx, y-hy, z+hz)
    glVertex3f(x-hx, y-hy, z+hz)

    glEnd()


class Maze(Level):

    GROUND_COLOR = (0.12, 0.13, 0.15)
    WALL_COLOR = (0.22, 0.24, 0.27)

    SKY_HORIZON = (0.025, 0.035, 0.06)
    SKY_TOP = (0.005, 0.008, 0.025)
    STAR_COLOR = (0.85, 0.88, 1.0)

    wall_height = 3.5

    def __init__(self):
        super().__init__()

        self.grid = MazeGrid(
            __import__("pathlib").Path(__file__).with_name(
                "maze_layout.txt"
            ),
            cell_size=config.MAZE_CELL_SIZE
        )

        self.stars = self._make_stars()
        self.done = False

        sx, sz = self.grid.start_world_position()
        self.spawn = (sx, config.EYE_HEIGHT, sz)

    def load(self):
        size = self.grid.cell_size

        self.colliders = []

        for row, col in self.grid.wall_cells():

            x, z = self.grid.cell_center(row, col)

            self.colliders.append((
                x - size / 2,
                z - size / 2,
                x + size / 2,
                z + size / 2
            ))

        self.configure_fog()

    def _make_stars(self):
        rng = random.Random(17)
        stars = []

        for _ in range(220):
            angle = rng.uniform(0, 2 * math.pi)
            height = rng.uniform(0.08, 0.98)
            radius = rng.uniform(28.0, 42.0)

            stars.append((
                math.cos(angle) * radius,
                height * 22.0 + 4.0,
                math.sin(angle) * radius
            ))

        return stars

    def draw_ground(self):
        half_x = self.grid.width * self.grid.cell_size / 2 + 3
        half_z = self.grid.height * self.grid.cell_size / 2 + 3

        glDisable(GL_LIGHTING)
        glColor3f(*self.GROUND_COLOR)

        glBegin(GL_QUADS)

        glVertex3f(-half_x, -0.03, -half_z)
        glVertex3f(half_x, -0.03, -half_z)
        glVertex3f(half_x, -0.03, half_z)
        glVertex3f(-half_x, -0.03, half_z)

        glEnd()

        glEnable(GL_LIGHTING)

    def draw_walls(self):
        size = self.grid.cell_size

        for row, col in self.grid.wall_cells():

            x, z = self.grid.cell_center(row, col)

            _draw_box(
                x,
                self.wall_height / 2,
                z,
                size,
                self.wall_height,
                size,
                self.WALL_COLOR
            )

    def draw_exit(self):
        row, col = self.grid.exit
        x, z = self.grid.cell_center(row, col)

        size = self.grid.cell_size
        post_w = 0.16
        warm = (1.0, 0.63, 0.25)

        _draw_box(
            x - size * 0.40,
            self.wall_height / 2,
            z,
            post_w,
            self.wall_height,
            0.22,
            warm
        )

        _draw_box(
            x + size * 0.40,
            self.wall_height / 2,
            z,
            post_w,
            self.wall_height,
            0.22,
            warm
        )

        _draw_box(
            x,
            self.wall_height - 0.08,
            z,
            size * 0.90,
            0.16,
            0.22,
            warm
        )

    def draw(self):
        self.draw_ground()
        self.draw_walls()
        self.draw_exit()

    def draw_sky(self, camera_x, camera_y, camera_z):
        glPushAttrib(
            GL_ENABLE_BIT |
            GL_FOG_BIT |
            GL_DEPTH_BUFFER_BIT |
            GL_CURRENT_BIT
        )

        glDisable(GL_LIGHTING)
        glDisable(GL_FOG)
        glDisable(GL_DEPTH_TEST)
        glDepthMask(GL_FALSE)

        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()

        glTranslatef(camera_x, camera_y, camera_z)

        radius = 55.0
        bottom = 2.0
        top = 45.0

        glBegin(GL_QUADS)

        glColor3f(*self.SKY_HORIZON)
        glVertex3f(-radius, bottom, -radius)
        glVertex3f(radius, bottom, -radius)

        glColor3f(*self.SKY_TOP)
        glVertex3f(radius, top, -radius)
        glVertex3f(-radius, top, -radius)

        glEnd()

        glPointSize(2.0)
        glColor3f(*self.STAR_COLOR)

        glBegin(GL_POINTS)

        for sx, sy, sz in self.stars:
            glVertex3f(sx, sy, sz)

        glEnd()

        glPopMatrix()

        glDepthMask(GL_TRUE)
        glPopAttrib()

    def configure_fog(self):
        fog_color = (*self.SKY_HORIZON, 1.0)

        glFogi(GL_FOG_MODE, GL_LINEAR)
        glFogfv(GL_FOG_COLOR, fog_color)

        glFogf(GL_FOG_START, 6.0)
        glFogf(GL_FOG_END, 24.0)

        glHint(GL_FOG_HINT, GL_NICEST)
        glEnable(GL_FOG)

    def update(self, dt, state):
        x, _, z = state.player_pos

        if self.grid.is_exit_cell(x, z):
            self.done = True

    def is_complete(self):
        return self.done
