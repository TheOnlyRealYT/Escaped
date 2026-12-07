"""Game: wires window + input + camera + player + level manager together."""
import config

from core.window import Window
from core.input import Input
from core.camera import Camera
from core.player import Player
from core.level_manager import LevelManager

from game.state import GameState      # Pair B's real state (dev/stubs.py is only for tests now)
from game.ui import UI
from levels.maze import Maze
# from levels.interaction_demo import InteractionDemo


# Later, replace with:
# from levels.bedroom import Bedroom
# from levels.living_room import LivingRoom
# from levels.maze import Maze
LEVELS = [Maze]
# To try the keypad / inventory / interactions before the real levels exist:
# LEVELS = [InteractionDemo, Maze]


class Game:
    def __init__(self):
        self.input = Input()
        self.window = Window(config.WINDOW_TITLE, config.WINDOW_WIDTH,
                             config.WINDOW_HEIGHT, self.update, self.draw, self.input)
        self.camera = Camera()
        self.player = Player(self.camera)
        self.state = GameState()
        self.ui = UI()
        self.levels = LevelManager(LEVELS, self.player)
        self.levels.load_current()   # after the window: needs the OpenGL context

    def update(self, dt):
        level = self.levels.current

        dx, dy = self.input.consume_mouse()
        if not self.state.input_blocked:     # keypad open or game over: stand still
            self.camera.rotate(dx, dy)
            self.player.update(dt, self.input.keys, level.colliders)

        self.state.player_pos = self.player.position
        self.state.view_dir = self.camera.view_direction()

        level.update(dt, self.state)
        self.state.update(dt, self.input.keys, getattr(level, "interactables", ()))

        if not self.state.finished and level.is_complete():
            if not self.levels.next():
                self.state.finish()          # shows the end screen

    def draw(self):
        self.camera.apply()
        self.levels.current.draw()
        self.ui.draw(self.state, self.window.width, self.window.height)

    def run(self):
        self.window.run()
