"""LevelManager: owns the list of levels and switches between them."""


class LevelManager:
    def __init__(self, level_classes, player):
        self.level_classes = level_classes
        self.player = player
        self.index = 0
        self.current = None

    def load_current(self):
        self.current = self.level_classes[self.index]()
        self.current.load()
        x, y, z = self.current.spawn
        self.player.set_position(x, y, z)

    def next(self):
        """Go to the next level. Returns False if there is none (game finished)."""
        if self.index + 1 >= len(self.level_classes):
            return False
        self.index += 1
        self.load_current()
        return True

