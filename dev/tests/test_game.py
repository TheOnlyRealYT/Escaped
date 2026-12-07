"""Tests for game/ (state, inventory, keypad, interactions). No OpenGL window needed.

Run from the project folder:   python -m unittest discover -s dev/tests -t .
"""
import contextlib
import io
import unittest

import config
from core.contracts import Interactable
from game.interactions import (Button, DONE, FAIL, ItemLock, KeypadObject, PROGRESS,
                               Pickup, Sequence, Toggle, find_target)
from game.inventory import Inventory
from game.keypad import Keypad, OK, SHORT, WRONG
from game.state import GameState


def tap(state, objects, key):
    """One key press: down for a frame, then up."""
    state.update(0.016, {key}, objects)
    state.update(0.016, set(), objects)


def type_keys(state, objects, text):
    for ch in text:
        tap(state, objects, ch)


def stand(state, pos, view):
    state.player_pos = pos
    state.view_dir = view


FORWARD = (0.0, 0.0, -1.0)


class InventoryTests(unittest.TestCase):
    def test_acts_like_a_set(self):
        inv = Inventory()
        inv.add("key")
        inv.add("key")
        self.assertEqual(len(inv), 1)
        self.assertIn("key", inv)
        inv.discard("key")
        inv.discard("key")             # discarding twice is fine, like a set
        self.assertNotIn("key", inv)

    def test_equals_a_plain_set(self):
        self.assertEqual(Inventory(["a", "b"]), {"a", "b"})

    def test_keeps_pickup_order(self):
        inv = Inventory()
        for name in ("remote", "batteries", "key"):
            inv.add(name)
        self.assertEqual(list(inv), ["remote", "batteries", "key"])

    def test_set_operators_work(self):
        inv = Inventory(["a"])
        inv |= {"b"}
        inv -= {"a"}
        self.assertEqual(list(inv), ["b"])

    def test_take_and_has_all(self):
        inv = Inventory(["a", "b"])
        self.assertTrue(inv.has_all("a", "b"))
        self.assertFalse(inv.has_all("a", "c"))
        self.assertTrue(inv.take("a"))
        self.assertFalse(inv.take("a"))
        self.assertEqual(list(inv), ["b"])

    def test_labels_are_readable(self):
        self.assertEqual(Inventory(["bedroom_key"]).labels(), ["Bedroom key"])

    def test_can_change_while_looping(self):
        inv = Inventory(["a", "b", "c"])
        for item in inv:
            inv.discard(item)
        self.assertEqual(len(inv), 0)


class KeypadTests(unittest.TestCase):
    def make(self, code="0415"):
        calls = []
        kp = Keypad()
        kp.open(code, lambda: calls.append("ok"))
        return kp, calls

    def enter(self, kp, text):
        for ch in text:
            kp.press(ch)

    def test_right_code_closes_and_calls_back_once(self):
        kp, calls = self.make()
        self.enter(kp, "0415")
        self.assertEqual(kp.press("\r"), OK)
        self.assertFalse(kp.active)
        self.assertEqual(calls, ["ok"])

    def test_wrong_code_clears_and_flashes(self):
        kp, calls = self.make()
        self.enter(kp, "1111")
        self.assertEqual(kp.press("\r"), WRONG)
        self.assertTrue(kp.active)
        self.assertEqual(kp.entry, "")
        self.assertGreater(kp.flash, 0)
        self.assertEqual(calls, [])

    def test_too_short_is_not_wrong(self):
        kp, _ = self.make()
        self.enter(kp, "04")
        self.assertEqual(kp.press("\r"), SHORT)
        self.assertEqual(kp.entry, "04")          # kept: the player can keep typing

    def test_entry_stops_at_code_length(self):
        kp, _ = self.make()
        self.enter(kp, "123456")
        self.assertEqual(kp.entry, "1234")

    def test_backspace(self):
        kp, _ = self.make()
        self.enter(kp, "12")
        kp.press("\x08")
        self.assertEqual(kp.entry, "1")
        kp.press("\x08")
        kp.press("\x08")                          # on an empty entry: nothing breaks
        self.assertEqual(kp.entry, "")

    def test_e_and_q_close_without_calling_back(self):
        for key in ("e", "q"):
            kp, calls = self.make()
            kp.press(key)
            self.assertFalse(kp.active)
            self.assertEqual(calls, [])

    def test_ignores_letters_and_shift(self):
        kp, _ = self.make()
        kp.press("w")
        kp.press("shift")
        self.assertEqual(kp.entry, "")
        self.assertTrue(kp.active)

    def test_inactive_keypad_ignores_keys(self):
        kp = Keypad()
        kp.press("1")
        self.assertEqual(kp.entry, "")

    def test_code_must_be_a_string_of_digits(self):
        with self.assertRaises(TypeError):
            Keypad().open(415)                    # would lose the leading zero of 0415
        with self.assertRaises(ValueError):
            Keypad().open("12a4")
        with self.assertRaises(ValueError):
            Keypad().open("")

    def test_callback_may_open_another_keypad(self):
        kp = Keypad()
        kp.open("1", lambda: kp.open("2"))
        kp.press("1")
        kp.press("\r")
        self.assertTrue(kp.active)
        self.assertEqual(kp.code, "2")

    def test_flash_counts_down(self):
        kp, _ = self.make("1")
        kp.press("2")
        kp.press("\r")
        kp.update(10.0)
        self.assertEqual(kp.flash, 0.0)


class FindTargetTests(unittest.TestCase):
    def obj(self, x, z, **kw):
        o = Interactable("o", (x, 1.0, z), "use")
        for k, v in kw.items():
            setattr(o, k, v)
        return o

    def test_finds_object_in_front(self):
        o = self.obj(0, -1.5)
        self.assertIs(find_target((0, 1.6, 0), FORWARD, [o]), o)

    def test_ignores_object_behind(self):
        self.assertIsNone(find_target((0, 1.6, 0), FORWARD, [self.obj(0, 1.5)]))

    def test_ignores_object_too_far(self):
        self.assertIsNone(find_target((0, 1.6, 0), FORWARD, [self.obj(0, -2.5)]))

    def test_angle_limit(self):
        # 20 degrees off to the side is inside 30, 40 degrees is not
        import math
        near = self.obj(math.sin(math.radians(20)) * 1.5, -math.cos(math.radians(20)) * 1.5)
        far = self.obj(math.sin(math.radians(40)) * 1.5, -math.cos(math.radians(40)) * 1.5)
        self.assertIs(find_target((0, 1.6, 0), FORWARD, [near]), near)
        self.assertIsNone(find_target((0, 1.6, 0), FORWARD, [far]))

    def test_disabled_objects_are_skipped(self):
        o = self.obj(0, -1.5, enabled=False)
        self.assertIsNone(find_target((0, 1.6, 0), FORWARD, [o]))

    def test_prefers_the_one_nearest_the_crosshair(self):
        centered = self.obj(0.0, -1.8)
        off = self.obj(0.5, -1.0)
        self.assertIs(find_target((0, 1.6, 0), FORWARD, [off, centered]), centered)

    def test_pitch_is_ignored(self):
        o = self.obj(0, -1.5)
        looking_down = (0.0, -0.9, -0.1)
        self.assertIs(find_target((0, 1.6, 0), looking_down, [o]), o)

    def test_straight_down_finds_nothing(self):
        self.assertIsNone(find_target((0, 1.6, 0), (0.0, -1.0, 0.0), [self.obj(0, -1.0)]))

    def test_two_value_positions_work(self):
        o = Interactable("o", (0.0, -1.5), "use")        # (x, z)
        self.assertIs(find_target((0, 1.6, 0), FORWARD, [o]), o)

    def test_per_object_reach(self):
        o = self.obj(0, -3.0, reach=3.5)
        self.assertIs(find_target((0, 1.6, 0), FORWARD, [o]), o)

    def test_turned_player(self):
        o = self.obj(1.5, 0.0)                           # to the east
        self.assertIsNone(find_target((0, 1.6, 0), FORWARD, [o]))
        self.assertIs(find_target((0, 1.6, 0), (1.0, 0.0, 0.0), [o]), o)


class StateTests(unittest.TestCase):
    def test_message_expires(self):
        s = GameState()
        s.message("hello", 1.0)
        s.update(0.5, set())
        self.assertEqual(len(s.messages), 1)
        s.update(0.6, set())
        self.assertEqual(s.messages, [])

    def test_same_message_refreshes_instead_of_stacking(self):
        s = GameState()
        s.message("locked")
        s.message("locked")
        self.assertEqual(len(s.messages), 1)

    def test_only_the_newest_messages_are_kept(self):
        s = GameState()
        for i in range(config.MAX_MESSAGES + 2):
            s.message("m%d" % i)
        self.assertEqual(len(s.messages), config.MAX_MESSAGES)
        self.assertEqual(s.messages[-1][0], "m%d" % (config.MAX_MESSAGES + 1))

    def test_give_take_has(self):
        s = GameState()
        s.give("bedroom_key")
        self.assertTrue(s.has("bedroom_key"))
        self.assertIn("Picked up: Bedroom key", [m[0] for m in s.messages])
        self.assertTrue(s.take("bedroom_key"))
        self.assertFalse(s.take("bedroom_key"))

    def test_give_can_be_quiet(self):
        s = GameState()
        s.give("x", quiet=True)
        self.assertEqual(s.messages, [])

    def test_holding_e_uses_the_object_only_once(self):
        s = GameState()
        uses = []
        o = Button("b", (0.0, 1.0, -1.0), "press", lambda st: uses.append(1))
        for _ in range(10):
            s.update(0.016, {"e"}, [o])          # E stays down for 10 frames
        self.assertEqual(len(uses), 1)
        s.update(0.016, set(), [o])
        s.update(0.016, {"e"}, [o])              # pressed again
        self.assertEqual(len(uses), 2)

    def test_e_does_nothing_without_a_target(self):
        s = GameState()
        far = Button("b", (0.0, 1.0, -9.0), "press", lambda st: self.fail("used"))
        tap(s, [far], "e")

    def test_target_is_exposed_for_the_hud(self):
        s = GameState()
        o = Button("b", (0.0, 1.0, -1.0), "press", lambda st: None)
        s.update(0.016, set(), [o])
        self.assertIs(s.target, o)

    def test_keypad_flow_through_update(self):
        s = GameState()
        opened = []
        pad = KeypadObject("pc", (0.0, 1.0, -1.0), "use", "0415", on_success=lambda st: opened.append(1))
        objs = [pad]
        tap(s, objs, "e")
        self.assertTrue(s.keypad.active)
        self.assertTrue(s.input_blocked)
        self.assertIsNone(s.target)
        type_keys(s, objs, "1111")
        tap(s, objs, "\r")
        self.assertIn("Wrong code.", [m[0] for m in s.messages])
        self.assertTrue(s.keypad.active)
        type_keys(s, objs, "0415")
        tap(s, objs, "\r")
        self.assertFalse(s.keypad.active)
        self.assertFalse(s.input_blocked)
        self.assertTrue(pad.solved)
        self.assertEqual(opened, [1])

    def test_e_that_opens_the_keypad_does_not_also_close_it(self):
        s = GameState()
        pad = KeypadObject("pc", (0.0, 1.0, -1.0), "use", "12")
        s.update(0.016, {"e"}, [pad])
        s.update(0.016, {"e"}, [pad])            # E still held
        self.assertTrue(s.keypad.active)

    def test_e_closes_an_open_keypad(self):
        s = GameState()
        pad = KeypadObject("pc", (0.0, 1.0, -1.0), "use", "12")
        tap(s, [pad], "e")
        tap(s, [pad], "e")
        self.assertFalse(s.keypad.active)
        self.assertFalse(pad.solved)

    def test_solved_keypad_object_does_not_reopen(self):
        s = GameState()
        pad = KeypadObject("pc", (0.0, 1.0, -1.0), "use", "1")
        tap(s, [pad], "e")
        type_keys(s, [pad], "1")
        tap(s, [pad], "\r")
        tap(s, [pad], "e")
        self.assertFalse(s.keypad.active)
        self.assertIn("Already unlocked.", [m[0] for m in s.messages])

    def test_keys_typed_into_the_keypad_do_not_use_objects(self):
        s = GameState()
        uses = []
        pad = KeypadObject("pc", (0.0, 1.0, -1.0), "use", "12")
        other = Button("b", (0.0, 1.0, -1.2), "press", lambda st: uses.append(1))
        tap(s, [pad, other], "e")
        tap(s, [pad, other], "1")
        self.assertEqual(uses, [])

    def test_error_in_on_use_does_not_crash(self):
        s = GameState()
        bad = Button("bad", (0.0, 1.0, -1.0), "press", lambda st: 1 / 0)
        with contextlib.redirect_stderr(io.StringIO()):
            tap(s, [bad], "e")
        self.assertTrue(any("bad" in m[0] for m in s.messages))

    def test_error_in_keypad_callback_closes_the_keypad(self):
        s = GameState()
        pad = KeypadObject("pc", (0.0, 1.0, -1.0), "use", "1", on_success=lambda st: 1 / 0)
        tap(s, [pad], "e")
        type_keys(s, [pad], "1")
        with contextlib.redirect_stderr(io.StringIO()):
            tap(s, [pad], "\r")
        self.assertFalse(s.keypad.active)

    def test_timer_runs_until_finished(self):
        s = GameState()
        s.update(1.0, set())
        s.finish()
        s.update(5.0, set())
        self.assertAlmostEqual(s.elapsed, 1.0)

    def test_finish_blocks_input_and_closes_keypad(self):
        s = GameState()
        s.open_keypad("12")
        s.finish()
        self.assertTrue(s.finished)
        self.assertTrue(s.input_blocked)
        self.assertFalse(s.keypad.active)

    def test_stub_contract_is_covered(self):
        # everything dev/stubs.StubState offered still exists
        s = GameState()
        for name in ("inventory", "player_pos", "view_dir", "message", "open_keypad"):
            self.assertTrue(hasattr(s, name), name)


class ReadyMadeObjectTests(unittest.TestCase):
    def test_pickup_gives_item_and_disables_itself(self):
        s = GameState()
        picked = []
        p = Pickup("k", (0.0, 1.0, -1.0), "bedroom_key", on_pick=lambda st: picked.append(1))
        tap(s, [p], "e")
        self.assertTrue(s.has("bedroom_key"))
        self.assertFalse(p.enabled)
        self.assertEqual(picked, [1])
        self.assertIsNone(s.target)              # the prompt disappears at once
        tap(s, [p], "e")
        self.assertEqual(list(s.inventory), ["bedroom_key"])

    def test_pickup_can_start_disabled(self):
        s = GameState()
        p = Pickup("k", (0.0, 1.0, -1.0), "key", enabled=False)
        tap(s, [p], "e")
        self.assertFalse(s.has("key"))
        p.enabled = True
        tap(s, [p], "e")
        self.assertTrue(s.has("key"))

    def test_toggle_flips_and_changes_prompt(self):
        s = GameState()
        seen = []
        t = Toggle("fan", (0.0, 1.0, -1.0), "Stop the fan", "Start the fan", on=True,
                   on_change=lambda on, st: seen.append(on))
        self.assertEqual(t.prompt, "Stop the fan")
        tap(s, [t], "e")
        self.assertFalse(t.on)
        self.assertEqual(t.prompt, "Start the fan")
        tap(s, [t], "e")
        self.assertEqual(seen, [False, True])

    def test_item_lock_needs_items_and_uses_them_up(self):
        s = GameState()
        done = []
        tv = ItemLock("tv", (0.0, 1.0, -1.0), "Turn on", needs=["remote", "batteries"],
                      on_unlock=lambda st: done.append(1))
        tap(s, [tv], "e")
        self.assertFalse(tv.unlocked)
        self.assertIn("It's locked.", [m[0] for m in s.messages])
        s.give("remote", quiet=True)
        tap(s, [tv], "e")
        self.assertFalse(tv.unlocked)            # still missing the batteries
        self.assertTrue(s.has("remote"))         # and nothing was taken
        s.give("batteries", quiet=True)
        tap(s, [tv], "e")
        self.assertTrue(tv.unlocked)
        self.assertFalse(tv.enabled)
        self.assertEqual(len(s.inventory), 0)
        self.assertEqual(done, [1])

    def test_item_lock_accepts_one_item_as_a_string(self):
        s = GameState()
        door = ItemLock("door", (0.0, 1.0, -1.0), "Open", needs="key")
        s.give("key", quiet=True)
        tap(s, [door], "e")
        self.assertTrue(door.unlocked)

    def test_sequence(self):
        events = []
        seq = Sequence(["red", "blue", "green"],
                       on_success=lambda st: events.append("win"),
                       on_fail=lambda st: events.append("fail"))
        s = GameState()
        self.assertEqual(seq.press(s, "red"), PROGRESS)
        self.assertEqual(seq.press(s, "green"), FAIL)      # wrong: start over
        self.assertEqual(seq.press(s, "blue"), FAIL)       # blue is not first
        self.assertEqual(seq.press(s, "red"), PROGRESS)
        self.assertEqual(seq.press(s, "blue"), PROGRESS)
        self.assertEqual(seq.press(s, "green"), DONE)
        self.assertEqual(seq.press(s, "red"), DONE)        # ignored once solved
        self.assertEqual(events, ["fail", "fail", "win"])


try:
    from levels.interaction_demo import InteractionDemo
except ImportError:                                        # PyOpenGL not installed
    InteractionDemo = None


@unittest.skipIf(InteractionDemo is None, "needs PyOpenGL to import the level")
class DemoLevelPlaythroughTests(unittest.TestCase):
    """Plays the whole demo puzzle through GameState, with the real object-picking maths."""

    def test_full_puzzle(self):
        level = InteractionDemo()
        level.build_objects()
        objs = level.interactables
        s = GameState()

        # the door is locked and the key is not reachable yet
        stand(s, (3.5, 1.6, 0.0), (1.0, 0.0, 0.0))
        tap(s, objs, "e")
        self.assertFalse(level.is_complete())
        stand(s, (0.0, 1.6, -2.5), FORWARD)
        tap(s, objs, "e")
        self.assertFalse(s.has("demo_key"))

        # computer: wrong code, then the right one
        stand(s, (-3.0, 1.6, -2.5), FORWARD)
        tap(s, objs, "e")
        type_keys(s, objs, "1234")
        tap(s, objs, "\r")
        self.assertTrue(s.keypad.active)
        type_keys(s, objs, "0415")
        tap(s, objs, "\r")
        self.assertFalse(s.keypad.active)
        self.assertTrue(level.key.enabled)

        # drawer, then door
        stand(s, (0.0, 1.6, -2.5), FORWARD)
        tap(s, objs, "e")
        self.assertTrue(s.has("demo_key"))
        stand(s, (3.5, 1.6, 0.0), (1.0, 0.0, 0.0))
        tap(s, objs, "e")
        self.assertTrue(level.is_complete())
        self.assertFalse(s.has("demo_key"))


if __name__ == "__main__":
    unittest.main()
