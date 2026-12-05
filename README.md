# Escape Room (OpenGL, legacy / fixed-function)

## Run
    pip install -r requirements.txt
    python main.py

Controls: W A S D move, mouse looks, Esc frees / recaptures the mouse.

If `glutInit` raises `NullFunctionError` on Windows, FreeGLUT is missing.

## Tests (no OpenGL needed)
    python -m unittest discover -s dev/tests -t .

## Layout
    main.py          entry point
    config.py        all tunable numbers
    core/            Pair A: window, input, camera, player, collision, model loader, level manager
    game/            Pair B: interaction, inventory, UI
    levels/          one file per level (test_room, bedroom, living_room, maze)
    dev/             stubs and tests, not part of the game
    assets/<level>/  models and textures
