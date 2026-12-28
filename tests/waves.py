"""Browser checks for the wave mode. Saves pictures to tests/shots/w_*.png.
usage: python tests/waves.py [run] [hold] [flow] [army] [bosses] [spells] [desktop] [speed]   (site served on :8123; parts may run at the same time)"""
import asyncio, os, sys
from playwright.async_api import async_playwright
os.makedirs('tests/shots', exist_ok=True)

URL = 'http://localhost:8123/'
ARGS = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] if os.environ.get('SOFTWARE') else ['--enable-gpu', '--ignore-gpu-blocklist']
SEEN = "localStorage.getItem('wizard-wrangle') || localStorage.setItem('wizard-wrangle', '{\"volume\":0}')"
results, errors = [], []


def ok(cond, what):
    results.append(bool(cond))
    print(('ok   ' if cond else 'FAIL ') + what, flush=True)


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel=os.environ.get('BROWSER', 'chrome'), args=ARGS)

        async def page(w=402, h=874, touch=True, scale=2):
            ctx = await b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=scale, has_touch=touch, is_mobile=touch)
            ctx.set_default_timeout(12000)
            pg = await ctx.new_page()
            pg.on('pageerror', lambda e: errors.append(str(e)))
            pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
            await pg.add_init_script(SEEN)
            await pg.goto(URL)
            await pg.wait_for_selector('#s-title.on', timeout=40000)
            return pg

        async def start(pg, tap=True):
            hit = pg.tap if tap else pg.click
            await hit('[data-go=single]')
            await hit('#goWaves')
            await pg.wait_for_function("__wizard.mode === 'waves'", timeout=40000)
            await pg.wait_for_timeout(300)

        # stop the clock and set the stage by hand
        STAGE = "() => { const G = __wizard, s = G.sim; G.hold = true; s.count = 0; s.stepWaves = () => {}; s.gain = () => {}; s.pickupT = 1e9; s.hurt = () => {}; s.events = []; document.querySelector('#banner').textContent = ''; }"
        PUT = "([k, x, y, more]) => { Object.assign(__wizard.sim.spawnFoe(k), { x, y, s: 'walk', cd: 1e9, z: 0 }, more || {}); __wizard.sim.events = []; }"

        async def shot(pg, name):
            await pg.screenshot(path=f'tests/shots/w_{name}.png')

        async def flow():
            pg = await page()
            await pg.tap('[data-go=single]')
            await shot(pg, 'menu')
            await pg.tap('#goWaves')
            await pg.wait_for_function("__wizard.mode === 'waves'", timeout=40000)
            await pg.wait_for_function('__wizard.sim.foes.length >= 4', timeout=15000)
            await shot(pg, 'start')
            ok(await pg.evaluate("document.body.dataset.arena === 'castle'"), 'opens in the courtyard and foes arrive')
            # the thumb stays on the stick through a level-up
            await pg.evaluate("() => { __wizard.sim.gain(0, 5); }")
            await pg.wait_for_selector('#s-level.on')
            ok(await pg.locator('.upgrade').count() == 3, 'levelling up shows three cards')
            await pg.evaluate("document.querySelector('.upgrade').click()")
            ok(await pg.evaluate('!!__wizard.sim.offer'), 'a tap in the first moment does not choose')
            t = await pg.evaluate('__wizard.sim.t')
            await pg.wait_for_timeout(600)
            await shot(pg, 'level')
            ok(await pg.evaluate('__wizard.sim.t') == t, 'time stands still')
            await pg.keyboard.press('Escape')
            await pg.wait_for_selector('#s-pause.on')
            await pg.tap('#resume')
            await pg.wait_for_selector('#s-level.on')
            ok(True, 'pausing does not lose the cards')
            await pg.wait_for_timeout(600)
            await pg.tap('.upgrade:nth-child(2)')
            await pg.wait_for_timeout(300)
            ok(await pg.evaluate("Object.keys(__wizard.sim.w[0].up).length === 1 && !document.querySelector('.screen.on') && __wizard.sim.t > 0"), 'choosing goes back to the fight')
            await pg.evaluate("() => { const w = __wizard.sim.w[0]; Object.assign(w.up, { stars: 3, laser: 2, boots: 5, nova: 1 }); }")
            await pg.tap('#menuBtn')
            await pg.wait_for_selector('#s-pause.on')
            ok(await pg.locator('#owned span').count() >= 4, 'the pause menu lists your upgrades')
            await shot(pg, 'pause')
            await pg.tap('#resume')
            await pg.evaluate("() => { __wizard.sim.hurt(0, 9999); }")
            await pg.wait_for_selector('#s-result.on', timeout=10000)
            await shot(pg, 'lost')
            ok('wave 1' in await pg.inner_text('#resultNote'), 'the result says how far you got')
            ok(await pg.evaluate("JSON.parse(localStorage.getItem('wizard-wrangle')).waves.best") == 1, 'the best run is saved')
            await pg.tap('#rematch')
            await pg.wait_for_function('__wizard.sim.count > 0 && !__wizard.sim.over')
            ok(True, 'try again starts over')
            await pg.evaluate("() => { const s = __wizard.sim; s.count = 0; s.finish(0); }")
            await pg.wait_for_selector('#s-result.on', timeout=10000)
            await shot(pg, 'won')
            ok(await pg.evaluate("JSON.parse(localStorage.getItem('wizard-wrangle')).waves.wins") == 1, 'a win is saved')
            await pg.tap('#resultMenu')
            await pg.wait_for_selector('#s-title.on')
            await pg.tap('[data-go=single]'); await pg.tap('[data-level=easy]')
            await pg.wait_for_timeout(500)
            ok(await pg.evaluate("__wizard.sim.w.length === 2 && !document.querySelector('#hud').classList.contains('waves') && document.querySelector('#xp').classList.contains('hidden')"), 'a duel afterwards is as it always was')
            await pg.wait_for_timeout(3500)
            await shot(pg, 'duel_after')

        async def hold():
            # one thumb keeps hold of the stick while the other picks a card
            pg = await page()
            await start(pg)
            await pg.evaluate("() => { const s = __wizard.sim; s.count = 0; s.stepWaves = () => {}; s.w[0].x = -8; }")
            cdp = await pg.context.new_cdp_session(pg)
            touch = lambda kind, *pts: cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [{'x': x, 'y': y, 'id': i} for i, (x, y) in enumerate(pts)]})
            await touch('touchStart', (70, 700)); await touch('touchMove', (115, 700))
            await pg.wait_for_timeout(300)
            await pg.evaluate("() => { __wizard.sim.gain(0, 5); }")
            await pg.wait_for_selector('#s-level.on'); await pg.wait_for_timeout(600)
            r = await pg.locator('.upgrade').first.bounding_box()
            card = (r['x'] + 80, r['y'] + 30)
            await touch('touchStart', (115, 700), card); await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': [{'x': card[0], 'y': card[1], 'id': 1}]})      # lifts only the second finger
            await pg.wait_for_timeout(100)
            ok(await pg.evaluate("!__wizard.sim.offer && !document.querySelector('.screen.on')"), 'the other thumb can pick a card')
            x = await pg.evaluate('__wizard.sim.w[0].x'); await pg.wait_for_timeout(400)
            ok(await pg.evaluate('__wizard.sim.w[0].x') > x + 0.5, 'and the wizard walks on without letting go of the stick')
            await touch('touchEnd')

        async def army():
            pg = await page()
            await start(pg)
            await pg.evaluate(STAGE)
            cast = [('peasant', -6, -4), ('torcher', -3.6, -5.5), ('soldier', -1, -6), ('archer', 2, -6), ('knight', 5, -4.5), ('rider', 7, 0), ('lord', -7, 0.5), ('king', 4.5, 3.6), ('catapult', -4.5, 5), ('soldier', 0, 5.5), ('knight', -3, 1.5), ('peasant', 3, 7)]
            for k, x, y in cast:
                await pg.evaluate(PUT, [k, x, y, {}])
            await pg.evaluate("() => { const s = __wizard.sim; s.w[0].orbs = ['F', 'F', 'I']; s.w[0].orbT = [9, 9, 9]; s.gems.push(...[1, 3, 5].map((v, i) => ({ id: 900 + i, x: 1 + i * 1.2, y: -2.5, v, pull: -1 }))); }")
            await pg.evaluate('__wizard.advance(0.5)')
            await shot(pg, 'army')
            # blows, each drawn halfway through its warning
            await pg.evaluate("() => { for (const f of __wizard.sim.foes) { if (f.k === 'rider' || f.k === 'lord') Object.assign(f, { s: 'ready', t: 0.2 }); else if (f.k !== 'catapult') Object.assign(f, { s: 'windup', t: 0.2 }); else f.cd = 0; } }")
            await pg.evaluate('__wizard.advance(0.22)')
            await shot(pg, 'army_windup')
            await pg.evaluate('__wizard.advance(0.85)')
            await shot(pg, 'army_strike')
            ok(True, 'army drawn')

        async def bosses():
            pg = await page()
            await start(pg)
            await pg.evaluate(STAGE)
            await pg.evaluate("() => { __wizard.sim.w[0].x = -3; __wizard.sim.w[0].y = 4; }")
            await pg.evaluate(PUT, ['dragon', 2, -3, {'cd': 0.3, 'next': 'breath'}])
            for name, cond in (('ready', "f.s === 'ready' && f.t > 0.5"), ('breath', "f.s === 'breath' && f.t > 0.8"), ('spit', "f.s === 'spit' && f.t > 0.35"), ('swoop_warn', "f.s === 'swoop' && f.warn > 0 && f.warn < 0.4"), ('swoop', "f.s === 'swoop' && !f.warn && Math.hypot(f.x, f.y) < 6"), ('land', "f.s === 'land'")):
                found = await pg.evaluate("c => { const t = new Function('f', 'return ' + c), G = __wizard; for (let k = 0; k < 1500; k++) { G.advance(1 / 60); if (t(G.sim.foes[0])) return true; } return false; }", cond)
                ok(found, 'dragon: ' + name)
                await shot(pg, 'dragon_' + name)

        async def spells():
            pg = await page()
            await start(pg)
            await pg.evaluate(STAGE)
            await pg.evaluate("() => { const s = __wizard.sim; s.w[0].x = 0; s.w[0].y = 0; s.w[0].up = { stars: 4, laser: 5, meteors: 4, frost: 2, static: 3, nova: 2, volley: 2, crit: 2 }; s.w[0].orbs = ['F', 'I', 'L']; s.w[0].orbT = [0.2, 1, 9]; s.w[0].laserT = 0.45; s.w[0].meteorT = 0.1; for (let k = 0; k < 14; k++) { const a = k * 2.4, r = 3 + k * 0.4; Object.assign(s.spawnFoe(['knight', 'soldier', 'peasant'][k % 3]), { x: Math.cos(a) * r, y: Math.sin(a) * r, s: 'walk', cd: 1e9, hp: 900, max: 900 }); } }")
            await pg.evaluate('__wizard.advance(0.55)')
            await shot(pg, 'passives')
            await pg.evaluate("() => { __wizard.sim.tryCast(0); }")
            await pg.evaluate('__wizard.advance(0.25)')
            await shot(pg, 'cast')
            await pg.evaluate('__wizard.advance(1.1)')
            await shot(pg, 'cast2')
            ok(True, 'spells and upgrades drawn')

        async def desktop():
            pg = await page(1280, 720, False, 1)
            await start(pg, False)
            await pg.wait_for_function('__wizard.sim.foes.length >= 4', timeout=15000)
            await shot(pg, 'desktop')
            await pg.evaluate("() => { __wizard.sim.gain(0, 5); }")
            await pg.wait_for_selector('#s-level.on')
            await pg.wait_for_timeout(700)
            await shot(pg, 'desktop_level')
            pg = await page(874, 402, True, 2)
            await start(pg)
            await pg.wait_for_function('__wizard.sim.foes.length >= 4', timeout=15000)
            await pg.evaluate("() => { __wizard.sim.gain(0, 5); }")
            await pg.wait_for_selector('#s-level.on')
            await pg.wait_for_timeout(700)
            await shot(pg, 'sideways_level')
            ok(await pg.evaluate("(() => { const c = document.querySelector('#s-level'); return c.scrollHeight <= c.clientHeight + 1; })()"), 'the cards fit a phone held sideways')

        async def speed():
            pg = await page(402, 874, True, 3)
            await start(pg)
            ms = await pg.evaluate("""() => { const G = __wizard, s = G.sim; G.hold = true; s.count = 0; s.hurt = () => {}; s.gain = () => {}; s.stepWaves = () => {};
                s.w[0].up = { stars: 5, laser: 5, meteors: 4, volley: 4, static: 5, frost: 4 };
                for (let k = 0; k < 26; k++) Object.assign(s.spawnFoe(['peasant', 'soldier', 'archer', 'knight'][k % 4], k % 4), { hp: 1e6, max: 1e6 });
                const t = performance.now(); G.advance(5); return (performance.now() - t) / 300; }""")
            print(f'     a full field takes {ms:.2f} ms of script a frame here')
            ok(ms < 8, 'a full field leaves plenty of time in a frame')

        async def run():
            # the whole siege, drawn frame by frame, with a wizard who cannot be hurt and an army that is slowly struck down
            pg = await page()
            await start(pg)
            await pg.evaluate("() => { const G = __wizard, s = G.sim; G.hold = true; s.count = 0; s.hurt = () => {}; window.met = new Set(); }")
            for wave in range(5):
                left = await pg.evaluate("""wave => { const G = __wizard, s = G.sim;
                    for (let k = 0; k < 1500 && s.wave === wave && !s.over; k++) {
                        while (s.offer) { s.choose(s.offer.ids[k % 3]); G.offering = false; }
                        G.advance(0.2);
                        for (const f of s.foes) { met.add(f.k); if (k % 5 === 0) s.hit(f, 22 + wave * 9); }
                        if (k === 200) window.half = true;
                    } return [s.wave, s.over, s.winner, Math.round(s.t), s.w[0].level]; }""", wave)
                ok(left[0] == wave + 1 or (wave == 4 and left[1] and left[2] == 0), f'wave {wave + 1} is beaten at {left[3]} s, level {left[4] + 1}')
            ok(await pg.evaluate('met.size') == 10, 'every kind of foe came')

        parts = dict(run=run, hold=hold, flow=flow, army=army, bosses=bosses, spells=spells, desktop=desktop, speed=speed)
        for name in sys.argv[1:] or parts:
            await parts[name]()
        await b.close()
    for e in errors:
        print('ERROR', e)
    print('all passed' if all(results) and not errors else 'some checks failed')
    sys.exit(0 if all(results) and not errors else 1)

asyncio.run(main())
