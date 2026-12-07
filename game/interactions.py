"""Interactions: what the player can aim at and use with E.

Two parts:

1. find_target / Interactions: pick the Interactable the player is looking at
   (within INTERACT_DISTANCE metres and INTERACT_ANGLE degrees, see config.py)
   and call its on_use(state) when E is pressed.
   Only the floor plane counts: height (y) is ignored, so a drawer at y = 0.7
   is found just as easily as a poster at y = 1.8.

2. Ready-made Interactable classes, so a level is a few lines per object:

    Pickup       E gives an item                 (key, remote, batteries)
    Toggle       E flips on/off                  (fan, lamp)
    KeypadObject E opens the code keypad         (computer, lockbox)
    ItemLock     E needs item(s) from inventory  (locked door, TV)
    Button       E runs any function             (book, cushion, painting)
    Sequence     not an object: checks an order of presses (the four books)

Every one of them takes these optional keyword arguments:
    enabled=False   hidden from the player until you set obj.enabled = True
    reach=3.0       use this distance instead of config.INTERACT_DISTANCE (big objects)
    angle=45        use this angle instead of config.INTERACT_ANGLE

Your level draws the model; the object only holds the logic and a position.
Check obj.enabled / obj.on / obj.unlocked in draw() to show the right model.

Example (bedroom):

    def load(self):
        self.key = Pickup("key", (2.0, 0.7, -3.0), "bedroom_key", enabled=False)
        self.computer = KeypadObject("computer", (-1.0, 0.9, -3.0), "Use the computer",
                                     "0415", on_success=lambda s: setattr(self.key, "enabled", True))
        self.door = ItemLock("door", (0.0, 1.0, 4.0), "Open the door", needs="bedroom_key")
        self.interactables = [self.computer, self.key, self.door]

    def is_complete(self):
        return self.door.unlocked
"""
import math
import traceback

import config
from core.contracts import Interactable
from game.inventory import label


# ---------------------------------------------------------------- picking the target
def find_target(player_pos, view_dir, interactables):
    """The enabled Interactable the player is aiming at, or None.

    Among the ones in range, the one closest to the middle of the screen wins
    (ties go to the nearer one).
    """
    vx, vz = view_dir[0], view_dir[2]
    length = math.hypot(vx, vz)
    if length < 1e-6:          # looking straight up or down
        return None
    vx, vz = vx / length, vz / length
    px, pz = player_pos[0], player_pos[2]

    best, best_score = None, None
    for obj in interactables:
        if not getattr(obj, "enabled", True):
            continue
        dx, dz = obj.position[0] - px, obj.position[-1] - pz   # works for (x, z) and (x, y, z)
        dist = math.hypot(dx, dz)
        reach = getattr(obj, "reach", None) or config.INTERACT_DISTANCE
        if dist > reach:
            continue
        if dist < 1e-6:
            angle = 0.0        # standing right on top of it
        else:
            cos = max(-1.0, min(1.0, (dx * vx + dz * vz) / dist))
            angle = math.degrees(math.acos(cos))
        if angle > (getattr(obj, "angle", None) or config.INTERACT_ANGLE):
            continue
        score = (angle, dist)
        if best_score is None or score < best_score:
            best, best_score = obj, score
    return best


class Interactions:
    def __init__(self):
        self.target = None     # what the player is aiming at this frame (the HUD shows its prompt)

    def clear(self):
        self.target = None

    def update(self, state, interactables, pressed):
        """pressed: the keys that went down this frame."""
        self.target = find_target(state.player_pos, state.view_dir, interactables)
        if self.target is not None and config.INTERACT_KEY in pressed:
            self._use(self.target, state)
            # the object may have changed (picked up, door opened): look again
            self.target = find_target(state.player_pos, state.view_dir, interactables)

    @staticmethod
    def _use(obj, state):
        try:
            obj.on_use(state)
        except Exception:
            # a bug in one object must not kill the game in the middle of a demo
            traceback.print_exc()
            state.message("(error in %s, see the console)" % obj.name)


# ---------------------------------------------------------------- ready-made objects
class Usable(Interactable):
    """Base of the ready-made objects: adds enabled / reach / angle."""

    def __init__(self, name, position, prompt, reach=None, angle=None, enabled=True):
        super().__init__(name, position, prompt)
        self.reach = reach
        self.angle = angle
        self.enabled = enabled


class Pickup(Usable):
    """E puts `item` in the inventory and disables the object (hide its model when enabled is False)."""

    def __init__(self, name, position, item, prompt=None, on_pick=None, **kw):
        super().__init__(name, position, prompt or "Pick up " + label(item).lower(), **kw)
        self.item = item
        self.on_pick = on_pick          # on_pick(state), optional

    def on_use(self, state):
        state.give(self.item)
        self.enabled = False
        if self.on_pick:
            self.on_pick(state)


class Toggle(Usable):
    """E flips `on`. The prompt follows the state: prompt_on is shown while it is on."""

    def __init__(self, name, position, prompt_on, prompt_off, on=True, on_change=None, **kw):
        super().__init__(name, position, prompt_on if on else prompt_off, **kw)
        self.prompt_on = prompt_on
        self.prompt_off = prompt_off
        self.on = on
        self.on_change = on_change      # on_change(is_on, state), optional

    def on_use(self, state):
        self.on = not self.on
        self.prompt = self.prompt_on if self.on else self.prompt_off
        if self.on_change:
            self.on_change(self.on, state)


class KeypadObject(Usable):
    """E opens the keypad. A right code sets `solved` and calls on_success(state)."""

    def __init__(self, name, position, prompt, code, on_success=None, title=None,
                 solved_text="Already unlocked.", **kw):
        super().__init__(name, position, prompt, **kw)
        self.code = code
        self.on_success = on_success    # on_success(state), optional
        self.title = title
        self.solved_text = solved_text
        self.solved = False

    def on_use(self, state):
        if self.solved:
            state.message(self.solved_text)
            return
        state.open_keypad(self.code, lambda: self._solve(state), self.title)

    def _solve(self, state):
        self.solved = True
        if self.on_success:
            self.on_success(state)


class ItemLock(Usable):
    """E needs the item(s) in `needs` (a name or a list). It uses them up, sets
    `unlocked`, disables itself and calls on_unlock(state). Without them it
    shows `locked_text`."""

    def __init__(self, name, position, prompt, needs, on_unlock=None,
                 locked_text="It's locked.", unlocked_text=None, **kw):
        super().__init__(name, position, prompt, **kw)
        self.needs = [needs] if isinstance(needs, str) else list(needs)
        self.on_unlock = on_unlock      # on_unlock(state), optional
        self.locked_text = locked_text
        self.unlocked_text = unlocked_text
        self.unlocked = False

    def on_use(self, state):
        if self.unlocked:
            return
        if not state.inventory.has_all(*self.needs):
            state.message(self.locked_text)
            return
        for item in self.needs:
            state.take(item)
        self.unlocked = True
        self.enabled = False
        if self.unlocked_text:
            state.message(self.unlocked_text)
        if self.on_unlock:
            self.on_unlock(state)


class Button(Usable):
    """E calls action(state). The catch-all for anything the other classes do not cover."""

    def __init__(self, name, position, prompt, action, **kw):
        super().__init__(name, position, prompt, **kw)
        self.action = action

    def on_use(self, state):
        self.action(state)


# ---------------------------------------------------------------- ordered presses
PROGRESS, FAIL, DONE = "progress", "fail", "done"


class Sequence:
    """Checks that things are pressed in the right order (the four books).

        books = Sequence(["red", "blue", "yellow", "green"], on_success=..., on_fail=...)
        Button("red book", pos, "Press the red book", lambda s: books.press(s, "red"))

    A wrong press starts over. Once done, further presses are ignored.
    """

    def __init__(self, order, on_success=None, on_fail=None):
        self.order = list(order)
        self.on_success = on_success    # on_success(state), optional
        self.on_fail = on_fail          # on_fail(state), optional
        self.progress = 0
        self.done = False

    def press(self, state, name):
        if self.done:
            return DONE
        if name == self.order[self.progress]:
            self.progress += 1
            if self.progress == len(self.order):
                self.done = True
                if self.on_success:
                    self.on_success(state)
                return DONE
            return PROGRESS
        self.progress = 0
        if self.on_fail:
            self.on_fail(state)
        return FAIL
