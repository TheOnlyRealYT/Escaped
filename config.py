"""Shared constants. Change numbers here, never hard-code them in other files."""

TITLE = "Escape Room"
WINDOW_W = 1280
WINDOW_H = 720

# Camera
FOV = 70.0
NEAR = 0.05
FAR = 100.0

# Player (1 unit = 1 metre, Y up, -Z forward)
EYE_HEIGHT = 1.6
PLAYER_RADIUS = 0.25
WALK_SPEED = 2.5            # metres per second
GOD_SPEED_MULT = 3.0        # --god flag
MOUSE_SENSITIVITY = 0.12    # degrees per pixel
MAX_PITCH = 85.0

# Interaction (from the GDD)
INTERACT_DISTANCE = 2.0     # metres
INTERACT_ANGLE = 30.0       # degrees from the view direction

# Textures
MAX_TEXTURE_SIZE = 1024