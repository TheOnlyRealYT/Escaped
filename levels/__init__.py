"""The list of levels, in play order. Owned by Team A.

The Maze is always last. When Team C / Team D add levels/bedroom.py
(class BedroomLevel) or levels/living_room.py (class LivingRoomLevel) they are
inserted before it AUTOMATICALLY: no edit needed here. An error INSIDE their
file is not hidden; it crashes with a normal traceback.
"""
import importlib
import importlib.util

from levels.maze import MazeLevel

LEVELS = []
for _module, _class in (("bedroom", "BedroomLevel"), ("living_room", "LivingRoomLevel")):
    if importlib.util.find_spec("levels." + _module) is not None:
        LEVELS.append(getattr(importlib.import_module("levels." + _module), _class))
LEVELS.append(MazeLevel)           # Bedroom -> Living room -> Maze