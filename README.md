# Escape Room (OpenGL, legacy / fixed-function)

## Run
    pip install -r requirements.txt
    python main.py

Controls: W A S D move, Shift runs, mouse looks, E uses the object you aim at,
Esc frees / recaptures the mouse. On a keypad: 0-9 type, Backspace deletes,
Enter confirms, E or Q closes.

If `glutInit` raises `NullFunctionError` on Windows, FreeGLUT is missing.

## Tests (no OpenGL needed)
    python -m unittest discover -s dev/tests -t .

## Writing a level with objects (see game/interactions.py and levels/interaction_demo.py)
Put `Pickup`, `Toggle`, `KeypadObject`, `ItemLock`, `Button` objects in `self.interactables`
(positions in level coordinates) and draw their models in `draw()` using `obj.enabled`,
`obj.on`, `obj.solved`, `obj.unlocked`. Return `self.door.unlocked` from `is_complete()`.
Keypad codes are strings: `"0415"`, never `0415`.

## Layout
    main.py          entry point
    config.py        all tunable numbers
    core/            Pair A: window, input, camera, player, collision, model loader, level manager
    game/            Pair B: interaction, inventory, UI
    levels/          one file per level (test_room, bedroom, living_room, maze)
    dev/             stubs and tests, not part of the game
    assets/<level>/  models and textures
