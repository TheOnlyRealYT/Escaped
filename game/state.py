"""GameState: the one object every level gets as `state`.

It implements the contract in core/contracts.py:

    state.inventory            set of item names (see inventory.py)
    state.message(text)        show an on-screen message
    state.open_keypad(code, on_success)
    state.player_pos           (x, y, z)        set by core/game.py every frame
    state.view_dir             unit vector      set by core/game.py every frame

and adds a few helpers so puzzle code stays short:

    state.give("key")          put an item in the inventory (and say so)
    state.take("key")          remove it; True if it was there
    state.has("a", "b")        True if all of them are in the inventory
    state.flags                a set of names for "this already happened"
    state.finish()             the game is won: freezes the player, shows the end screen

core/game.py calls state.update(dt, keys, level.interactables) once per frame
and ui.py draws everything the state holds.
"""
import traceback

import config
from game.interactions import Interactions
from game.inventory import Inventory, label
from game.keypad import Keypad, WRONG


class GameState:
    def __init__(self):
        self.inventory = Inventory()
        self.flags = set()
        self.player_pos = (0.0, config.EYE_HEIGHT, 0.0)
        self.view_dir = (0.0, 0.0, -1.0)

        self.keypad = Keypad()
        self.interactions = Interactions()
        self.messages = []          # [[text, seconds_left], ...] oldest first
        self.elapsed = 0.0          # seconds played (stops when finished)
        self.finished = False
        self._held = set()          # keys that were down last frame

    # ---- what levels use ----
    def message(self, text, seconds=None):
        text = str(text)
        seconds = config.MESSAGE_SECONDS if seconds is None else seconds
        if self.messages and self.messages[-1][0] == text:
            self.messages[-1][1] = seconds      # same message again (E on a locked door): just refresh it
            return
        self.messages.append([text, seconds])
        del self.messages[:-config.MAX_MESSAGES]

    def open_keypad(self, code, on_success=None, title=None):
        self.keypad.open(code, on_success, title)

    def give(self, item, quiet=False):
        self.inventory.add(item)
        if not quiet:
            self.message("Picked up: " + label(item))

    def take(self, item):
        return self.inventory.take(item)

    def has(self, *items):
        return self.inventory.has_all(*items)

    def finish(self):
        self.finished = True
        self.keypad.close()
        self.interactions.clear()

    # ---- what core/game.py and ui.py use ----
    @property
    def target(self):
        """The Interactable being aimed at (for the HUD prompt), or None."""
        return self.interactions.target

    @property
    def input_blocked(self):
        """True while the player must not walk or look around (keypad open, game over)."""
        return self.keypad.active or self.finished

    def update(self, dt, keys, interactables=()):
        """Once per frame. keys: the set of keys held right now (core/input.py)."""
        pressed = sorted(set(keys) - self._held)    # keys that went down since last frame
        self._held = set(keys)

        for entry in self.messages:
            entry[1] -= dt
        self.messages = [m for m in self.messages if m[1] > 0]

        if self.finished:
            return
        self.elapsed += dt

        if self.keypad.active:
            self.interactions.clear()
            self.keypad.update(dt)
            for key in pressed:
                self._keypad_key(key)
                if not self.keypad.active:
                    break               # closed: the rest of this frame's keys are not for the keypad
            return

        self.interactions.update(self, interactables, pressed)

    def _keypad_key(self, key):
        try:
            result = self.keypad.press(key)
        except Exception:
            traceback.print_exc()       # a bug in an on_success callback
            self.keypad.close()
            return
        if result == WRONG:
            self.message("Wrong code.")
