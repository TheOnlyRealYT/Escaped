"""Where files live. Always build paths from here, never hard-code them."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
LEVEL_DATA = ROOT / "levels" / "data"


def asset(level, filename):
    """asset('bedroom', 'bed.obj') -> <project>/assets/bedroom/bed.obj"""
    return str(ASSETS / level / filename)


def level_data(filename):
    """level_data('maze.txt') -> <project>/levels/data/maze.txt"""
    return str(LEVEL_DATA / filename)
