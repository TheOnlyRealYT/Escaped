"""Game: wires window + input + camera + player + level manager together."""
import config
from core.window import Window
from core.input import Input
from core.camera import Camera
from core.player import Player
from core.level_manager import LevelManager


from dev.stubs import StubState as GameState   # TODO: Pair B's real state goes here
from levels.maze import Maze


# Later, replace with:
# from levels.bedroom import Bedroom
# from levels.living_room import LivingRoom
# from levels.maze import Maze
LEVELS = [Maze]


class Game:
    def __init__(self):
        self.input = Input()
        self.window = Window(config.WINDOW_TITLE, config.WINDOW_WIDTH,
                             config.WINDOW_HEIGHT, self.update, self.draw, self.input)
        self.camera = Camera()
        self.player = Player(self.camera)
        self.state = GameState()
        self.levels = LevelManager(LEVELS, self.player)
        self.levels.load_current()   # after the window: needs the OpenGL context
        self.finished = False

    def update(self, dt):
        level = self.levels.current

        dx, dy = self.input.consume_mouse()
        self.camera.rotate(dx, dy)
        self.player.update(dt, self.input.keys, level.colliders)

        self.state.player_pos = self.player.position
        self.state.view_dir = self.camera.view_direction()

        level.update(dt, self.state)
        if not self.finished and level.is_complete():
            if not self.levels.next():
                self.finished = True
                print("Game finished!")  # TODO (Pair B): end screen

    def draw(self):
        self.camera.apply()
        self.levels.current.draw()

    def run(self):
        self.window.run()
