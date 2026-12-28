"""Real touch events on a phone-sized screen: thumbstick held down while another finger taps buttons."""
import asyncio, os
from playwright.async_api import async_playwright

ARGS = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader']

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel=os.environ.get('BROWSER', 'chrome'), args=ARGS)
        pg = await (await b.new_context(viewport={'width': 390, 'height': 760}, device_scale_factor=2, has_touch=True, is_mobile=True)).new_page()
        errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        await pg.add_init_script("localStorage.getItem('wizard-wrangle') || localStorage.setItem('wizard-wrangle', '{}')")   # not a first visit
        await pg.goto('http://localhost:8123/')
        await pg.wait_for_selector('#s-title.on', timeout=90000)
        await pg.tap('#goPractice')
        await pg.wait_for_timeout(600)
        cdp = await pg.context.new_cdp_session(pg)
        state = lambda: pg.evaluate("(() => { const w = window.__wizard.sim.w[0]; return [+w.x.toFixed(2), +w.y.toFixed(2), w.orbs.join(''), w.cast && w.cast.s]; })()")
        async def touch(kind, points):
            await cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [{'x': x, 'y': y, 'id': i} for i, x, y in points]})
        zone = await pg.locator('#joyzone').bounding_box()
        sx, sy = zone['x'] + 70, zone['y'] + zone['height'] - 80
        before = await state()
        await touch('touchStart', [(1, sx, sy)])
        await touch('touchMove', [(1, sx + 45, sy - 5)])
        await pg.wait_for_timeout(700)
        for key in 'FFI':                                # second finger taps while the first holds
            box = await pg.locator(f'#pad button[data-press="{key}"]').bounding_box()
            await touch('touchStart', [(1, sx + 45, sy - 5), (2, box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)])
            await pg.wait_for_timeout(80)
            await touch('touchEnd', [(2, box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)])   # lifts finger 2 only
            await pg.wait_for_timeout(150)
        during = await state()
        box = await pg.locator('#castBtn').bounding_box()
        await touch('touchStart', [(1, sx + 45, sy - 5), (2, box['x'] + 48, box['y'] + 48)])
        await pg.wait_for_timeout(120)
        cast = await state()
        await touch('touchEnd', [(2, box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)])   # lifts finger 2 only
        await touch('touchEnd', [])
        await pg.wait_for_timeout(900)
        a = await state(); await pg.wait_for_timeout(500); c = await state()
        print('start', before, '\nwhile steering', during, '\nafter cast tap', cast, '\nreleased', a, '->', c)
        print('moved right:', during[0] > before[0] + 1, '| orbs:', during[2] == 'FFI', '| cast:', cast[3] == 'meteor', '| stops on release:', a[:2] == c[:2])
        print('errors:', errors[:5])
        await b.close()

asyncio.run(main())
