"""Attaches Panda's camera to the player at eye height."""
import config


class CameraRig:
    def __init__(self, base, player):
        self.cam = base.camera                     # the NodePath that holds the lens
        self.cam.reparentTo(player.node)           # camera now moves/turns with the player
        self.cam.setPos(0, 0, config.EYE_HEIGHT)
        self.cam.setHpr(0, 0, 0)

    def apply(self, player):
        """Once per frame: heading comes from the player node, pitch is set here."""
        self.cam.setP(player.pitch)