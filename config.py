"""All tunable numbers in one place. Change them here, not inside the code."""

# Window
WINDOW_TITLE = "Escape Room"
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720

# Camera
FOV = 70.0
NEAR_PLANE = 0.1
FAR_PLANE = 100.0
EYE_HEIGHT = 1.6          # meters
MOUSE_SENSITIVITY = 0.03 # degrees per pixel
MAX_PITCH = 89.0          # degrees, stops the camera flipping over

# Player
WALK_SPEED = 3.0          # meters per second
PLAYER_RADIUS = 0.3       # meters, used by collision
RUN_MULTIPLIER = 2.3

# Interaction (used by Pair B)
INTERACT_DISTANCE = 2.0   # meters
INTERACT_ANGLE = 30.0     # degrees from the view direction
INTERACT_KEY = "e"        # lowercase
MESSAGE_SECONDS = 3.0     # how long an on-screen message stays
MAX_MESSAGES = 3          # how many messages show at once

# Rendering limits from the design doc
MAX_LIGHTS = 8
MAX_TEXTURE_SIZE = 1024
BACKFACE_CULLING = False  # downloaded models often have flipped faces: keep off

# Maze (Level 3)
MAZE_CELLS = 15
MAZE_CELL_SIZE = 2.0      # meters
