# Wizard Wrangle

Browser game: two chibi wizards duel in a circular arena. Peer-to-peer multiplayer (PeerJS), bots, practice mode.
Played upright on phones (the owner uses an iPhone 16 Pro, iOS Safari) and with a keyboard on desktop.

## Layout
- `site/`: the whole game, plain JS modules, no build step. Published by `.github/workflows/pages.yml` on push to `main`.
  - `js/config.js`: all balance numbers. `js/sim.js`: rules (the host is authoritative). `js/bot.js`: opponent AI.
  - `js/scene.js` + `js/gl.js`: WebGL drawing. `js/net.js`: networking. `js/ui.js`, `js/input.js`, `css/style.css`.
- `tools/`: Blender (`bpy`) pipeline that renders 3D models to sprites; see README.md. Python 3.13.
- `tests/`: `node tests/sim.test.mjs` for rules; Playwright scripts for the browser (see README.md).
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
- No more than 10 spells (owner's limit, for simplicity).
- Thunderclap: the owner asked to keep its numbers as they are.

## Open items (discussed, none approved yet)
- Ideas offered: best of three, dash, drag from Cast to aim, guided first match, Add to Home Screen,
  screen wake lock, optional mouse aim, gamepad and key rebinding, wider desktop layout.

## Not yet tested
Real iPhone by the developer (only Chrome emulation), Firefox, sound, frame rate, two separate networks,
and the public PeerJS server.
