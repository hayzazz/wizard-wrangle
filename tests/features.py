"""Browser checks for the tutorial, ladder, robes, controls, controller and arenas. Saves pictures to tests/shots/.
usage: python tests/features.py [tutorial] [ladder] [controls] [pad] [arenas]   (site served on :8123)"""
import asyncio, os, sys
from playwright.async_api import async_playwright
os.makedirs('tests/shots', exist_ok=True)

URL = 'http://localhost:8123/'
# the real graphics card by default; SOFTWARE=1 for machines without one (slower)
ARGS = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] if os.environ.get('SOFTWARE') else ['--enable-gpu', '--ignore-gpu-blocklist']
SEEN = "localStorage.getItem('wizard-wrangle') || localStorage.setItem('wizard-wrangle', '{\"volume\":0}')"
# a pretend controller: window.__pad.press(n), .stick(x, y)
PAD = """window.__pad = { b: Array.from({ length: 17 }, () => ({ pressed: false, value: 0 })), axes: [0, 0, 0, 0], id: 'Xbox 360 Controller (XInput STANDARD GAMEPAD)' };
navigator.getGamepads = () => [{ connected: true, index: 0, id: __pad.id, mapping: 'standard', buttons: __pad.b, axes: __pad.axes }, null, null, null];"""
results, errors = [], []


def ok(cond, what):
    results.append(bool(cond))
    print(('ok   ' if cond else 'FAIL ') + what)


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel=os.environ.get('BROWSER', 'chrome'), args=ARGS)

        async def page(w, h, touch=False, init=(SEEN,), scale=1, first='#s-title.on'):
            ctx = await b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=scale, has_touch=touch, is_mobile=touch)
            pg = await ctx.new_page()
            pg.on('pageerror', lambda e: errors.append(str(e)))
            for s in init:
                await pg.add_init_script(s)
            await pg.goto(URL)
            await pg.wait_for_selector(first, timeout=40000)
            return pg

        async def shot(pg, name):
            await pg.wait_for_timeout(200)
            await pg.screenshot(path=f'tests/shots/{name}.png')

        async def tutorial():
            pg = await page(402, 874, True, init=(), scale=2, first='#s-welcome.on')
            await shot(pg, 'f_welcome')
            await pg.tap('#welcomeYes')
            await pg.wait_for_timeout(500)
            ok(await pg.evaluate("__wizard.arena === 'training' && !!__wizard.tut"), 'newcomer is offered the tutorial and it starts in the training yard')
            await shot(pg, 'f_tut_move')
            await pg.evaluate("() => { while (__wizard.tut.view({}).spell !== 'fireball') __wizard.tut.next(); }")
            await pg.wait_for_timeout(300)
            ok(await pg.locator('#pad .orb.F.hint').count() == 1, 'the Fire button glows')
            await shot(pg, 'f_tut_spell')
            for _ in range(3):
                await pg.tap('#pad .orb.F')
            await pg.wait_for_timeout(300)
            ok(await pg.locator('#castBtn.hint').count() == 1, 'then the Cast button glows')
            await pg.evaluate("() => { const w = __wizard.sim.w[0]; w.x = -1; w.y = 0; w.face = 0; }")
            await pg.tap('#castBtn')
            await pg.wait_for_function("__wizard.tut.view({}).title === 'Mix them up'", timeout=20000)
            ok(True, 'hitting the dummy moves the lesson on')
            await pg.evaluate("() => { while (!__wizard.tut.view({}).button) __wizard.tut.next(); }")
            await pg.wait_for_timeout(200)
            await pg.tap('#tutNext')
            await pg.wait_for_selector('#s-tutdone.on')
            await shot(pg, 'f_tut_done')
            await pg.tap('#tutTrain')
            await pg.wait_for_timeout(600)
            ok(await pg.evaluate("!__wizard.paused && __wizard.mode === 'practice' && !__wizard.tut"), 'keep training works')
            await shot(pg, 'f_training_phone')
            # knock the dummy away: it comes back
            await pg.evaluate("() => { __wizard.sim.w[1].x = 6; __wizard.hold = true; __wizard.advance(4); }")
            ok(await pg.evaluate("Math.abs(__wizard.sim.w[1].x - 3.5) < 0.3"), 'the dummy rolls back to its spot')
            await pg.reload()
            await pg.wait_for_selector('#s-title.on', timeout=90000)
            ok(True, 'the welcome is shown only once')
            await shot(pg, 'f_title_phone')

        async def ladder():
            pg = await page(402, 874, True, scale=2)
            await pg.tap('[data-go=single]')
            await shot(pg, 'f_single')
            await pg.tap('[data-go=ladder]')
            ok(await pg.locator('.rival:not(:disabled)').count() == 1, 'only the first rival is open')
            await shot(pg, 'f_ladder')
            await pg.tap('.rival.next')
            await pg.wait_for_function("__wizard.mode === 'single' && __wizard.sim.count <= 0", timeout=30000)
            ok(await pg.inner_text('#hp1 .name') == 'Pip Puddlefoot', 'the rival is named')
            await pg.evaluate("__wizard.sim.w[1].hp = 0.1; __wizard.sim.hurt(1, 5)")
            await pg.wait_for_selector('#s-result.on', timeout=30000)
            await shot(pg, 'f_win')
            ok('Meadow' in await pg.inner_text('#resultNote'), 'a win unlocks the robe')
            await pg.tap('#wearRobe')
            a = await pg.evaluate("__wizard.arena")
            await pg.tap('#nextRival')
            await pg.wait_for_function("__wizard.sim.count <= 0 && !__wizard.sim.over", timeout=30000)
            ok(await pg.inner_text('#hp1 .name') == 'Ember Bramble' and await pg.evaluate("__wizard.arena") != a, 'next rival, in another arena')
            await pg.evaluate("__wizard.sim.w[0].hp = 0.1; __wizard.sim.hurt(0, 5)")
            await pg.wait_for_selector('#s-result.on', timeout=30000)
            ok(await pg.locator('#nextRival').is_hidden() and await pg.locator('#wearRobe').is_hidden(), 'a loss unlocks nothing')
            await pg.tap('#resultMenu')
            await pg.reload()
            await pg.wait_for_selector('#s-title.on', timeout=90000)
            await pg.tap('[data-go=robes]')
            ok(await pg.locator('.robe:not(:disabled)').count() == 3 and 'Meadow' in await pg.inner_text('.robe.worn'), 'robe and progress survive a reload')
            await pg.evaluate("localStorage.setItem('wizard-wrangle', JSON.stringify({ volume: 0, ladder: { beaten: 9, wins: [2,1,1,1,1,1,1,1,3] }, robe: 'gold' }))")
            await pg.reload()
            await pg.wait_for_selector('#s-title.on', timeout=90000)
            await pg.tap('[data-go=robes]')
            await shot(pg, 'f_robes')
            await pg.tap('#s-robes [data-back]'); await pg.tap('[data-go=single]'); await pg.tap('[data-go=ladder]')
            await shot(pg, 'f_ladder_full')

        async def controls():
            pg = await page(1366, 768)
            await pg.click('[data-go=options]'); await pg.click('[data-go=controls]')
            await pg.click('[data-bind="keys:F"]')
            await pg.keyboard.press('q')
            ok(await pg.inner_text('[data-bind="keys:F"]') == 'Q', 'a key can be changed')
            await pg.click('[data-bind="keys:I"]'); await pg.keyboard.press('Escape')
            ok(await pg.inner_text('[data-bind="keys:I"]') == 'K', 'Esc cancels')
            await pg.click('[data-bind="keys:I"]'); await pg.click('[data-bind="keys:L"]'); await pg.keyboard.press('q')
            ok(await pg.inner_text('[data-bind="keys:L"]') == 'Q' and await pg.inner_text('[data-bind="keys:F"]') == 'L', 'a used key swaps over')
            await shot(pg, 'f_controls')
            await pg.click('#s-controls .back'); await pg.click('#s-options [data-back]')
            await pg.click('#goPractice'); await pg.wait_for_timeout(500)
            for k in 'lkq':
                await pg.keyboard.press(k)
            await pg.keyboard.down('ArrowLeft'); await pg.wait_for_timeout(500); await pg.keyboard.up('ArrowLeft')
            ok(await pg.evaluate("__wizard.sim.w[0].orbs.join('')") == 'FIL', 'the new keys work in play')
            ok(await pg.evaluate("__wizard.sim.w[0].x") < -7, 'arrow keys still move')
            ok(await pg.inner_text('#pad .orb.F kbd') == 'L', 'the on-screen label follows')
            await shot(pg, 'f_training_desktop')
            await pg.keyboard.press('p'); ok(await pg.locator('#s-pause.on').count() == 1, 'P opens the menu')
            await pg.keyboard.press('p'); ok(await pg.locator('#s-pause.on').count() == 0, 'P closes it')

        async def pad():
            pg = await page(1366, 768, init=(SEEN, PAD))
            async def press(n, hold=120):
                await pg.evaluate(f"__pad.b[{n}] = {{ pressed: true, value: 1 }}"); await pg.wait_for_timeout(hold)
                await pg.evaluate(f"__pad.b[{n}] = {{ pressed: false, value: 0 }}"); await pg.wait_for_timeout(120)
            on = lambda: pg.evaluate("document.querySelector('.screen.on')?.id || null")
            await press(13); await press(12)
            ok(await pg.evaluate("document.activeElement.dataset.go") == 'single', 'd-pad moves through the menu')
            await press(0); ok(await on() == 's-single', 'A opens it')
            await shot(pg, 'f_pad_menu')
            await press(1); ok(await on() == 's-title', 'B goes back')
            await press(0); await press(0); ok(await on() == 's-ladder', 'A twice reaches the ladder')
            await press(0)
            await pg.wait_for_function("__wizard.mode === 'single' && __wizard.sim.count <= 0", timeout=30000)
            x = await pg.evaluate("__wizard.sim.w[0].y")
            await pg.evaluate("__pad.axes = [0, 1, 0, 0]"); await pg.wait_for_timeout(500); await pg.evaluate("__pad.axes = [0.08, 0, 0, 0]")
            ok(await pg.evaluate("__wizard.sim.w[0].y") > x + 0.5, 'left stick walks')
            await pg.wait_for_timeout(150)
            for n in (1, 2, 3):
                await press(n)
            ok(await pg.evaluate("__wizard.sim.w[0].orbs.join('')") == 'FIL', 'B X Y pick orbs')
            await pg.evaluate("__wizard.sim.w[0].stun = 0"); await press(0)
            ok(await pg.evaluate("__wizard.sim.w[0].cd.deafen > 0 || __wizard.sim.w[0].cast?.s === 'deafen'"), 'A casts')
            ok(await pg.inner_text('#pad .orb.F kbd') == 'B', 'labels show controller buttons')
            await shot(pg, 'f_pad_duel')
            await press(9); ok(await on() == 's-pause', 'Menu pauses')
            await pg.click('#s-pause [data-go=options]'); await pg.click('[data-go=controls]')
            await pg.evaluate("__pad.id = 'DualSense Wireless Controller (STANDARD GAMEPAD Vendor: 054c Product: 0ce6)'")
            await press(13)
            await pg.click('#s-controls .back'); await pg.click('[data-go=controls]')
            ok(await pg.inner_text('[data-bind="pad:F"]') == '○', 'PS5 symbols on a DualSense')
            await pg.click('[data-bind="pad:F"]'); await press(5)
            ok(await pg.inner_text('[data-bind="pad:F"]') == 'R1', 'a controller button can be changed')
            await shot(pg, 'f_controls_pad')

        async def arenas():
            for name, w, h, touch, scale in (('phone', 402, 874, True, 2), ('desktop', 1600, 900, False, 1)):
                pg = await page(w, h, touch, scale=scale)
                await pg.click('[data-go=single]'); await pg.click('[data-level=normal]')
                for want in ('space', 'lava', 'dungeon'):
                    for _ in range(40):
                        if await pg.evaluate("__wizard.arena") == want:
                            break
                        await pg.evaluate("() => { document.querySelector('#rematch').click(); }")
                    ok(await pg.evaluate("__wizard.arena") == want, f'{want} comes up ({name})')
                    await pg.evaluate("""() => { const G = __wizard; G.hold = true; G.advance(4.4); const s = G.sim; s.over = false;
                        s.w[0].orbs = ['F', 'F', 'I']; s.w[1].orbs = ['L', 'I', 'I']; s.w[0].hp = 80; s.w[1].hp = 64; G.advance(0.1); }""")
                    await shot(pg, f'f_{want}_{name}')
                    await pg.evaluate("__wizard.hold = false")

        async def guarded(fn):
            try:
                await fn()
            except Exception as e:
                ok(False, f'{fn.__name__}: {str(e)[:300]}')
        parts = {f.__name__: f for f in (tutorial, ladder, controls, pad, arenas)}
        for name in sys.argv[1:] or parts:
            await guarded(parts[name])
        print('page errors:', errors[:6])
        print(f'{sum(results)} of {len(results)} passed')
        await b.close()

asyncio.run(main())
