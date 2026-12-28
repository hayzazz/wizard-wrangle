"""Cast every spell in practice mode and save a contact sheet of the results.
usage: python3 tests/spells.py [spell ...]   (site served on :8123)"""
import sys, asyncio
import numpy as np, cv2
from playwright.async_api import async_playwright
import os
os.makedirs('tests/shots', exist_ok=True)

ARGS = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader']
# spell -> (orbs, caster x, dummy x, [times after the cast to look at])
CASES = {
    'fireball': ('FFF', -4.5, 3.5, [0.3, 0.62, 0.98]), 'meteor': ('FFI', -4.5, 3.0, [0.75, 1.3, 2.2]),
    'beam': ('FFL', -4.5, 3.5, [0.25, 1.0, 2.2]), 'armor': ('III', -2.0, 3.5, [0.4, 0.62, 2.0]),
    'steam': ('IIF', -3.0, 1.5, [0.15, 0.9, 2.2]), 'blizzard': ('IIL', -4.5, 3.0, [0.4, 0.75, 2.5]),
    'zipzap': ('LLL', -4.5, 0.0, [0.03, 0.12, 0.3]), 'thunderclap': ('LLF', 0.0, 0.0, [0.3, 0.52, 0.66]),
    'icicles': ('LLI', -3.5, 1.5, [0.2, 0.42, 0.6]),
    'deafen': ('FIL', -3.0, 2.5, [0.3, 0.56, 1.0]),
}

async def main():
    only = sys.argv[1:] or list(CASES)
    async with async_playwright() as p:
        b = await p.chromium.launch(channel=os.environ.get('BROWSER', 'chrome'), args=ARGS)
        pg = await (await b.new_context(viewport={'width': 390, 'height': 760}, device_scale_factor=2, has_touch=True, is_mobile=True)).new_page()
        errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        await pg.add_init_script("localStorage.getItem('wizard-wrangle') || localStorage.setItem('wizard-wrangle', '{}')")   # not a first visit
        await pg.goto('http://localhost:8123/')
        await pg.wait_for_selector('#s-title.on', timeout=90000)
        await pg.click('#goPractice')
        await pg.wait_for_timeout(500)
        rows = []
        for name in only:
            orbs, x0, x1, times = CASES[name]
            await pg.evaluate("""([orbs, x0, x1, id]) => {
                document.querySelector('#pDummy'); const G = window.__wizard; G.hold = true;
                G.advance(12);                                   // let earlier effects finish
                const s = G.sim; s.zones.length = 0; s.proj.length = 0; s.pickups.length = 0; s.pickupT = 1e9;
                for (const [i, x] of [[0, x0], [1, x1]]) Object.assign(s.w[i], { x, y: id === 'thunderclap' && i ? 0.3 : 0, face: i ? Math.PI : 0, hp: 100, armor: 0, cast: null, chan: null });
                s.w[0].orbs = [...orbs]; s.w[0].orbT = [1e9, 1e9, 1e9]; s.w[0].cd[id] = 0;
                G.advance(0.05);
                s.step(1 / 60, [{ mx: 0, my: 0, presses: ['C'] }, { mx: 0, my: 0, presses: [] }]);
                G.events.push(...s.events.splice(0));
            }""", [orbs, x0, x1, name])
            done, tiles = 0.0, []
            for t in times:
                await pg.evaluate(f'window.__wizard.advance({t - done})')
                done = t
                await pg.wait_for_timeout(120)
                buf = await pg.screenshot(clip={'x': 0, 'y': 150, 'width': 390, 'height': 340})
                im = cv2.imdecode(np.frombuffer(buf, np.uint8), cv2.IMREAD_COLOR)
                im = cv2.resize(im, (520, 453), interpolation=cv2.INTER_AREA)
                cv2.putText(im, f'{name} {t:.2f}s', (8, 20), 0, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
                tiles.append(im)
            rows.append(np.hstack(tiles))
        for i in range(0, len(rows), 3):
            cv2.imwrite(f'tests/shots/spells{i // 3}.png', np.vstack(rows[i:i + 3]))
        print('errors:', errors[:6])
        await b.close()

asyncio.run(main())
