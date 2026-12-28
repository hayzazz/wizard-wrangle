"""Screenshots of the HUD, menus and layouts. usage: python3 tests/hud.py"""
import asyncio
import numpy as np, cv2
from playwright.async_api import async_playwright
import os
os.makedirs('tests/shots', exist_ok=True)

ARGS = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader']

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel=os.environ.get('BROWSER', 'chrome'), args=ARGS)
        errors, shots = [], {}
        async def open_page(w, h, touch, scale=2):
            pg = await (await b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=scale, has_touch=touch, is_mobile=touch)).new_page()
            pg.on('pageerror', lambda e: errors.append(str(e)))
            await pg.add_init_script("localStorage.getItem('wizard-wrangle') || localStorage.setItem('wizard-wrangle', '{}')")   # not a first visit
            await pg.goto('http://localhost:8123/')
            await pg.wait_for_selector('#s-title.on', timeout=90000)
            return pg
        async def shot(pg, name):
            await pg.wait_for_timeout(250)
            shots[name] = cv2.imdecode(np.frombuffer(await pg.screenshot(), np.uint8), cv2.IMREAD_COLOR)
            cv2.imwrite(f'tests/shots/{name}.png', shots[name])

        pg = await open_page(390, 760, True)
        await pg.click('[data-go=book]'); await shot(pg, 'book')
        await pg.click('#s-book [data-back]'); await pg.click('[data-go=options]'); await shot(pg, 'options')
        await pg.click('#s-options [data-back]'); await pg.click('[data-go=single]'); await shot(pg, 'levels')
        await pg.click('[data-level=normal]')
        await pg.evaluate("""() => { const G = window.__wizard; G.hold = true; G.advance(3.3);
            const s = G.sim; s.w[0].orbs = ['F','F','I']; s.w[0].orbT = [1e9,1e9,1e9]; s.w[0].cd.fireball = 7.2; s.w[0].cd.zipzap = 1.4; s.w[0].cd.armor = 16;
            s.w[0].hp = 64; s.w[1].hp = 82; G.advance(0.1); }""")
        await shot(pg, 'game')
        for name, w, h in (('small', 320, 568), ('landscape', 844, 390), ('desktop', 1366, 768)):
            q = await open_page(w, h, name != 'desktop')
            await q.click('#goPractice'); await q.wait_for_timeout(300)
            await q.evaluate("""() => { const G = window.__wizard; G.hold = true; G.advance(0.2);
                G.sim.w[0].orbs = ['L','L','L']; G.sim.w[0].orbT = [1e9,1e9,1e9]; G.advance(0.1); }""")
            await shot(q, name)
        print('errors:', errors[:6])
        await b.close()

asyncio.run(main())
