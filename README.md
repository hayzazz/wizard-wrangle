# Wizard Wrangle: source

`site/` is the game (published to GitHub Pages), `tools/` rebuilds the art and `tests/` checks it.
Run every command from this folder. See `CLAUDE.md` for notes.

## Rebuilding the art

    pip install bpy numpy opencv-python-headless        # bpy is Blender as a Python module

    python3 tools/render_wizard.py renders/wizard 0 1   # every wizard frame, 16 directions (slow)
    sh tools/rerender_wide.sh                           # redo frames where the staff left the canvas
    python3 tools/effects.py renders/fx                 # spell effects, pickups and icons
    python3 tools/arena.py renders/arena/arena.png      # the arena
    python3 tools/preview.py renders/preview hero       # menu portrait
    python3 tools/pack.py                               # -> site/assets/

The wizard is modelled in `tools/wizard.py`, posed in `tools/anims.py`; the effects are in `tools/effects.py`.

## Tests

    node tests/sim.test.mjs                  # rules, every spell, bot-versus-bot matches

The browser tests need Playwright for Python and Chrome, with `python3 -m http.server 8123 -d site` running.
`tests/duel.py` also needs a local PeerServer: `npm install`, then `node tests/peerserver.cjs`.

    python3 tests/duel.py      # two windows: join by code, fight, rematch, disconnect
    python3 tests/spells.py    # casts each spell, saves contact sheets to tests/shots/
    python3 tests/touch.py     # thumbstick held while tapping buttons
    python3 tests/hud.py       # menus and layouts at several screen sizes
