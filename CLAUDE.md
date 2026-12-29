# Wizard Wrangle

Browser game: two chibi wizards duel in a circular arena. Peer-to-peer multiplayer (PeerJS), bots, practice mode.
Played upright on phones (the owner uses an iPhone 16 Pro, iOS Safari) and with a keyboard on desktop.

## Layout
- `site/`: the whole game, plain JS modules, no build step. Published by `.github/workflows/pages.yml` on push to `main`.
  - `js/config.js`: all balance numbers. `js/sim.js`: rules (the host is authoritative). `js/bot.js`: opponent AI.
  - `js/scene.js` + `js/gl.js`: WebGL drawing. `js/ambience.js`: what moves around each arena (stars, embers, ooze).
  - `js/tutorial.js`: the guided lesson. `js/ladder.js`: the nine rivals and saved progress. `js/robes.js`: robe colours.
    `js/menus.js`: ladder, robes and controls screens, and menu navigation with a controller.
  - `js/waves.js`: rules of the wave mode (`WaveSim` extends `Sim`). `js/upgrades.js`: what levelling up offers. `js/wavescene.js`: its drawing.
  `js/music.js`: a theme per arena, written as notes and rendered in the browser (no audio files). `js/audio.js`: sound effects.
  `js/net.js`: networking. `js/ui.js`, `js/input.js`, `css/style.css`.
- `tools/`: Blender (`bpy`) pipeline that renders 3D models to sprites; see README.md. Python 3.13.
  `arenas.py` + `pack_arenas.py` make the lava, dungeon and training arenas and the dummy; they need no wizard frames.
  `enemies.py`, `wave_fx.py`, `courtyard.py` + `pack_enemies.py` make the wave mode's art; they need no wizard frames either.
- `tests/`: `node tests/sim.test.mjs` for rules, `node tests/features.test.mjs` for tutorial, ladder, robes and bindings; Playwright scripts for the browser (see README.md).
- `renders/` (not in git): raw frames that `tools/pack.py` packs into `site/assets/`. Without them, re-render
  everything before repacking, or the atlas will be incomplete.

## Run locally
`python -m http.server 8123 -d site`, then open http://localhost:8123 (opening index.html from disk does not work).

## Rules of thumb
- Bump `PROTOCOL` in `js/net.js` when a change makes old and new builds incompatible in multiplayer.
- Phone layout (approved by the owner, do not change unasked): HUD and arena are a fixed design sized from screen
  width (`--k` in style.css, `k` in scene.js); controls fill the remaining height; big Cast button bottom right
  with the Fire, Ice and Lightning buttons in an arc around it; thumbstick on the left.
- Design choices: no mana, spell cooldowns only; orbs stay after casting; aim = facing direction;
  cute, chunky, high-detail chibi look; wizards drawn at 16 angles.
- Spells fly at the exact angle faced. `aimed` in scene.js turns the nearest of the 16 effect sprites to match, so no
  extra sprites are needed (32 drawn angles was advised against: download and texture memory on iPhone).
- Solid hits briefly freeze both wizards and push the victim (`HIT` in config.js). Thunderclap has no push.
- Meteor is three small strikes, each aimed when its mark appears. Casting Ice Armor again shatters it early.
- Steam Blast: the owner chose to leave it as is for now (offered: a short gust that reflects projectiles).
- Arenas (space, lava pit, dungeon) are all the same size and always picked at random, never the same twice running (owner's
  choice). Online the host picks. The training yard is only for training and the tutorial.
- Ladder: a fixed climb of nine rivals; a loss costs nothing; each first win unlocks that rival's robe (owner's choice).
- Robes are recoloured in the shader, so a new one needs only a line in `robes.js`. Online, both players see each other's
  real robe; floor rings and health bars stay blue and red, and matching robes get a second shade.
- Training uses the `practice` mode of the rules. The dummy is one picture that rocks when hit.
- Newcomers (nothing in localStorage) are offered the tutorial. Everything saved is under the key `wizard-wrangle`.
- Controllers use the browser Gamepad API; menus always use the bottom/right buttons, whatever is remapped.
- Invites carry the itch.io page link plus the room code, never a GitHub Pages or `?join=` link (owner's choice). The page
  address is `ITCH_PAGE` in config.js. P is a second menu key because Esc also leaves fullscreen.
- itch.io page text, cover and screenshots are in `promo/`, made by `tools/promo.py`; the upload by `tools/itch_zip.py`.
- Music: each arena has its own theme (space: floating theremin; lava: war drums and brass; dungeon: organ waltz; training: flute and
  lute; castle: brass march). The menu plays the dungeon theme (owner's choice). Its volume is separate from the sound effects.
  `node tests/music.test.mjs` checks the notes; `tests/music.py` saves each theme to `dist/music/*.wav` and measures it.
- Publishing tags every script and style sheet with the commit (`tools/stamp.py`), because browsers keep GitHub Pages files for
  10 minutes and a mix of old and new files stops the game from starting.
- Castle Siege (wave mode, single player): five waves, a level-up offers three upgrades and stops time, a win takes 8-10 minutes, a new
  player should fall around wave 3-4 (owner's choices). A faction to each wave, ending with its boss, alone on the field (owner's choice):
  peasants (Leader of the Peasants), goblins (Goblin King), orcs (Orc Warlord), royal castle (Lord of the Castle), dragons (the Dragon).
  Enemies have 8 angles, the five bosses 16 (owner's choice). Bosses call only their own faction: just that faction's pictures
  (`set` in WAVES, `SETS` in pack_enemies.py) are on the graphics chip. Catapult, king, mounted lord, longbow archer and torch peasant are
  shelved: their models are still in enemies.py (`SHELVED`), but not in the game. Fire orbs aim at the nearest enemy there, spells do not.
  All its numbers are `FOES`, `WAVES` and `WAVE` in config.js and do not touch duels. After changing them run `node tests/wave_bot.mjs`
  for new, middling and good players. `sim.js` has small hooks for it (`maxHp`, `speedOf`, `fireEvery`, `fireOrb`, `iceHeal`).
  The rules already allow several wizards without friendly fire, but there is no networking for it yet: multiplayer waves are for later.
  Its pictures load when the mode is first opened (wave 1 first, the rest during play) and leave the graphics chip afterwards.
- No more than 10 spells (owner's limit, for simplicity).
- Thunderclap: the owner asked to keep its numbers as they are.

## Open items (discussed, none approved yet)
- Ideas offered: best of three, dash, drag from Cast to aim, guided first match, Add to Home Screen,
  screen wake lock, optional mouse aim, wider desktop layout. For itch.io: own TURN server,
  Quick Match, emotes and names, leaderboard.

## Not yet tested
Real iPhone by the developer (only Chrome emulation), a real controller (only a simulated one), Firefox, sound, frame rate, two separate networks,
and the public PeerJS server.
