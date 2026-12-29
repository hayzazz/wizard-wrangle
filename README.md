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

The other arenas and the training dummy are separate and quick (a few minutes), and need none of the frames above:

    python3 tools/arenas.py lava renders/arenas 24 4    # also: dungeon, training, dummy  (samples, threads)
    python3 tools/pack_arenas.py                        # -> site/assets/, and paints the space backdrop

The wave mode's enemies, effects, upgrade badges and courtyard, also separate. Start one process per part, all at once:

    python3 tools/enemies.py renders/enemies 0 10       # part 0 of 10, then 1 10, 2 10 ... 9 10; add names to render only those, e.g. goblin orc
    python3 tools/wave_fx.py renders/enemies/fx         # name some to render only those, e.g. gem icon_boots
    python3 tools/courtyard.py renders/enemies/map 20 4
    python3 tools/pack_enemies.py                       # -> site/assets/

The itch.io page (needs Pillow, and the site running for `promo.py`):

    python3 tools/promo_wizards.py renders/promo        # large wizards for the cover
    python3 tools/promo.py                              # -> promo/: covers, screenshots and GIFs from the real game
    python3 tools/itch_zip.py                           # -> dist/wizard-wrangle-itch.zip

The wizard is modelled in `tools/wizard.py`, posed in `tools/anims.py`; the effects are in `tools/effects.py`.

## Tests

    node tests/sim.test.mjs                  # rules, every spell, bot-versus-bot matches
    node tests/music.test.mjs                # the written music: bar lengths, scales, chords
    node tests/waves.test.mjs                # wave mode: spells against crowds, enemies, upgrades
    node tests/wave_bot.mjs middling 20      # how far a stand-in player gets (new, middling or good)
    node tests/features.test.mjs             # tutorial, ladder, robes, key bindings

The browser tests need Playwright for Python and Chrome, with `python3 tests/serve.py` running.
Set `BROWSER=msedge` to use Edge.
`tests/duel.py` also needs a local PeerServer: `npm install`, then `node tests/peerserver.cjs`.

    python3 tests/duel.py      # two windows: join by code, fight, rematch, disconnect
    python3 tests/features.py  # tutorial, ladder, robes, controls, controller, arenas (name one to run only that)
    python3 tests/music.py     # renders each arena's music to dist/music/*.wav and checks that the game plays it
    python3 tests/spells.py    # casts each spell, saves contact sheets to tests/shots/
    python3 tests/waves.py     # wave mode: a whole siege, every enemy, menus (name parts to run only those)
    python3 tests/touch.py     # thumbstick held while tapping buttons
    python3 tests/hud.py       # menus and layouts at several screen sizes
