"""Level 3: the maze.

The layout comes from maze_layout.txt (read by MazeGrid). Everything that does
not change (ground, walls, exit) is drawn ONCE into a display list in load();
draw() only calls the list. Textures come from core/textures.py (roles "wall"
and "floor"); if a file is missing a plain color is used.

The night sky (dome + stars) is a second display list that is moved to the
camera every frame, so it always looks infinitely far away. The exit has a sign
made from text (core/text_texture.py).
"""
import math
import random
from pathlib import Path

import config
from OpenGL.GL import *

from core import textures
from core.contracts import Level
from levels.maze_grid import MazeGrid

T = textures.TILE_SIZE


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
    STAR_COUNT = 300
    SKY_RADIUS = 50.0   # must stay below config.FAR_PLANE

    #

    wall_height = 3.5
    GROUND_MARGIN = 2   # extra ground cells around the maze

    def __init__(self):
        super().__init__()

        self.grid = MazeGrid(
            Path(__file__).with_name("maze_layout.txt"),
            cell_size=config.MAZE_CELL_SIZE
        )
        if not self.grid.is_reachable():   # BFS: the exit must be reachable from the start
            raise ValueError("Maze layout has no path from S to E")

        self.stars = self._make_stars()
        self.done = False

        sx, sz = self.grid.start_world_position()
        self.spawn = (sx, config.EYE_HEIGHT, sz)
        self._camera_pos = self.spawn   # updated every frame in update(), used to center the sky

    def load(self):
        """Needs the OpenGL context. Builds the display lists once."""
        self.colliders = self.grid.colliders()

        # Load textures BEFORE glNewList (uploading inside a display list is a bug).
        self.tex_wall = textures.get("wall")
        self.tex_floor = textures.get("floor")
       
        self.list_id = glGenLists(1)
        glNewList(self.list_id, GL_COMPILE)
        self.draw_ground()
        self.draw_walls()
        self.draw_exit()
        glEndList()

        self.sky_list = glGenLists(1)
        self._build_sky()

        glClearColor(*self.SKY_HORIZON, 1.0)   # same color as the fog, so far walls fade into the background
        self.configure_fog()

    def _make_stars(self):
        """Stars spread over the whole upper half of the sky (also straight above you).

        Each star is (x, y, z, brightness) on a sphere around the camera.
        """
        rng = random.Random(17)
        radius = self.SKY_RADIUS * 0.97
        stars = []

        for _ in range(self.STAR_COUNT):
            angle = rng.uniform(0, 2 * math.pi)
            up = rng.uniform(0.05, 1.0)             # sin(elevation): uniform = evenly spread on a sphere
            flat = math.sqrt(1.0 - up * up)
            stars.append((
                math.cos(angle) * flat * radius,
                up * radius,
                math.sin(angle) * flat * radius,
                rng.uniform(0.45, 1.0)              # some stars are dimmer
            ))

        return stars

    # ---- geometry (called once, from load(), while the display list is recording) ----
    def _inside(self, row, col):
        return 0 <= row < self.grid.height and 0 <= col < self.grid.width

    def _open(self, row, col):
        """True if a wall face looking toward this cell can be seen (not hidden by another wall)."""
        return (not self._inside(row, col)) or (not self.grid.is_wall(row, col))

    @staticmethod
    def _face(corners, axis):
        """One textured quad. The texture coordinates come from WORLD position, so the
        picture continues seamlessly from one wall cell to the next."""
        for x, y, z in corners:
            u = (x if axis == "x" else z) / T
            glTexCoord2f(u, y / T)
            glVertex3f(x, y, z)

    def draw_ground(self):
        g = self.grid
        half = g.cell_size / 2.0
        y = -0.03
        m = self.GROUND_MARGIN

        textures.use(self.tex_floor, self.GROUND_COLOR)
        glBegin(GL_QUADS)
        for row in range(-m, g.height + m):
            for col in range(-m, g.width + m):
                if self._inside(row, col) and g.is_wall(row, col):
                    continue   # nobody sees the floor under a wall
                x, z = g.cell_center(row, col)
                for px, pz in ((x - half, z + half), (x + half, z + half),
                               (x + half, z - half), (x - half, z - half)):
                    glTexCoord2f(px / T, pz / T)
                    glVertex3f(px, y, pz)
        glEnd()
        textures.done()

    def draw_walls(self):
        g = self.grid
        h = g.cell_size / 2.0
        H = self.wall_height

        textures.use(self.tex_wall, self.WALL_COLOR)
        glBegin(GL_QUADS)
        for row, col in g.wall_cells():
            x, z = g.cell_center(row, col)
            x0, x1, z0, z1 = x - h, x + h, z - h, z + h
            # only faces that can be seen; the tops are never visible from eye height
            if self._open(row + 1, col):   # +Z side
                self._face([(x0, 0, z1), (x1, 0, z1), (x1, H, z1), (x0, H, z1)], "x")
            if self._open(row - 1, col):   # -Z side
                self._face([(x1, 0, z0), (x0, 0, z0), (x0, H, z0), (x1, H, z0)], "x")
            if self._open(row, col + 1):   # +X side
                self._face([(x1, 0, z1), (x1, 0, z0), (x1, H, z0), (x1, H, z1)], "z")
            if self._open(row, col - 1):   # -X side
                self._face([(x0, 0, z0), (x0, 0, z1), (x0, H, z1), (x0, H, z0)], "z")
        glEnd()
        textures.done()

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

     

   

    # ---- sky ----
    def _sky_color(self, elevation_degrees):
        t = max(0.0, elevation_degrees) / 90.0
        return tuple(h + (top - h) * t for h, top in zip(self.SKY_HORIZON, self.SKY_TOP))

    def _build_sky(self):
        """Dome + stars around the point (0, 0, 0), recorded once. draw_sky moves it to the camera."""
        radius = self.SKY_RADIUS
        rings, segments = 10, 32
        low, high = -12.0, 90.0   # start a little below the horizon so there is no gap

        def point(elevation, angle):
            e = math.radians(elevation)
            return (math.cos(e) * math.cos(angle) * radius,
                    math.sin(e) * radius,
                    math.cos(e) * math.sin(angle) * radius)

        glNewList(self.sky_list, GL_COMPILE)
        glDisable(GL_TEXTURE_2D)

        for i in range(rings):
            e0 = low + (high - low) * i / rings
            e1 = low + (high - low) * (i + 1) / rings
            glBegin(GL_QUAD_STRIP)
            for s in range(segments + 1):
                angle = 2 * math.pi * s / segments
                for e in (e0, e1):
                    glColor3f(*self._sky_color(e))
                    glVertex3f(*point(e, angle))
            glEnd()

        glPointSize(2.0)
        glBegin(GL_POINTS)
        for sx, sy, sz, brightness in self.stars:
            glColor3f(*(c * brightness for c in self.STAR_COLOR))
            glVertex3f(sx, sy, sz)
        glEnd()

        glEndList()

    def draw_sky(self, camera_x, camera_y, camera_z):
        glPushAttrib(GL_ENABLE_BIT | GL_DEPTH_BUFFER_BIT | GL_POINT_BIT | GL_CURRENT_BIT)

        glDisable(GL_LIGHTING)
        glDisable(GL_FOG)
        glDisable(GL_CULL_FACE)
        glDisable(GL_DEPTH_TEST)   # the sky is drawn first, everything else covers it
        glDepthMask(GL_FALSE)

        glPushMatrix()
        glTranslatef(camera_x, camera_y, camera_z)   # keeps the camera's turning: the sky turns with the world
        glCallList(self.sky_list)
        glPopMatrix()

        glPopAttrib()   # also restores the depth mask, point size and color

    def draw(self):
        self.draw_sky(*self._camera_pos)
        glCallList(self.list_id)

    def configure_fog(self):
        fog_color = (*self.SKY_HORIZON, 1.0)

        glFogi(GL_FOG_MODE, GL_LINEAR)
        glFogfv(GL_FOG_COLOR, fog_color)

        glFogf(GL_FOG_START, 6.0)
        glFogf(GL_FOG_END, 24.0)

        glHint(GL_FOG_HINT, GL_NICEST)
        glEnable(GL_FOG)

    def update(self, dt, state):
        self._camera_pos = state.player_pos
        x, _, z = state.player_pos

        if self.grid.is_exit_cell(x, z):
            self.done = True

    def is_complete(self):
        return self.done