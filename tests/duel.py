"""Two browser windows play each other through a local matchmaking server.
needs: the site on :8123 and a PeerServer on 127.0.0.1:9000"""
import asyncio, json
from playwright.async_api import async_playwright
import os
os.makedirs('tests/shots', exist_ok=True)

URL = 'http://127.0.0.1:8123/?server=127.0.0.1:9000'
# headless Chrome hides local addresses behind .local names, which this sandbox cannot resolve
ARGS = ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--disable-features=WebRtcHideLocalIpsWithMdns',
        '--disable-background-timer-throttling', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows']

STATE = """() => { const G = window.__wizard; if (!G) return null;
  const s = G.mode === 'guest' ? G.snaps.at(-1)?.s : G.sim?.snapshot();
  return { mode: G.mode, me: G.me, count: s && s.count, over: s && s.over, winner: s && s.winner,
    w: s && s.w.map(w => ({ x: +w.x.toFixed(2), y: +w.y.toFixed(2), hp: +w.hp.toFixed(1), orbs: w.orbs })),
    pred: G.pred && { x: +G.pred.x.toFixed(2), y: +G.pred.y.toFixed(2) }, rtt: G.link && Math.round(G.link.rtt),
    screen: document.querySelector('.screen.on')?.id || null }; }"""

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel=os.environ.get('BROWSER', 'chrome'), args=ARGS)
        errors = []
        async def page(name):
            ctx = await b.new_context(viewport={'width': 390, 'height': 760})
            pg = await ctx.new_page()
            pg.on('pageerror', lambda e: errors.append(f'{name}: {e}'))
            await pg.add_init_script("localStorage.getItem('wizard-wrangle') || localStorage.setItem('wizard-wrangle', '{}')")   # not a first visit
            await pg.goto(URL)
            await pg.wait_for_selector('#s-title.on', timeout=90000)
            return pg
        host, guest = await page('host'), await page('guest')
        await guest.evaluate("localStorage.setItem('wizard-wrangle', JSON.stringify({ robe: 'orange', ladder: { beaten: 2 } }))")
        await guest.reload(); await guest.wait_for_selector('#s-title.on', timeout=90000)

        await host.click('[data-go=multi]'); await host.click('#host')
        await host.wait_for_function("!document.querySelector('#share').disabled", timeout=30000)
        code = await host.inner_text('#code')
        await host.screenshot(path='tests/shots/mp_host_code.png')
        print('room code', code)
        for blocked in (False, True):
            await host.evaluate('''blocked => { navigator.clipboard.writeText = async t => { if (blocked) throw new Error('blocked'); window.__copied = t; }; }''', blocked)
            await host.click('#share'); await host.wait_for_timeout(100)
            text = await host.inner_text('#hostStatus') if blocked else await host.evaluate('window.__copied')
            print('invite', '(shown)' if blocked else '(copied)', code in text and 'http://127' not in text, text)
        await guest.click('[data-go=multi]'); await guest.click('[data-go=join]')
        await guest.fill('#codeInput', code.lower()); await guest.click('#join')
        await guest.wait_for_function("window.__wizard.mode === 'guest' && window.__wizard.snaps.length > 2", timeout=40000)
        await host.wait_for_function("window.__wizard.mode === 'host' && window.__wizard.sim.count <= 0", timeout=60000)
        print('connected')
        look = '() => JSON.stringify([__wizard.arena, document.body.dataset.arena])'
        same = await host.evaluate(look) == await guest.evaluate(look)
        print('same arena for both:', same, await guest.evaluate(look), '| guest robe seen by host:', await host.evaluate('__wizard.rivalRobe'))

        # guest moves and picks orbs; host should see it happen
        before = await host.evaluate(STATE)
        await guest.bring_to_front()
        await guest.keyboard.down('a'); await guest.wait_for_timeout(1500); await guest.keyboard.up('a')
        for k in 'lll':
            await guest.keyboard.press(k); await guest.wait_for_timeout(250)
        await guest.wait_for_timeout(1500)
        h, g = await host.evaluate(STATE), await guest.evaluate(STATE)
        print('before', before['w'][1]); print('host view of guest', h['w'][1]); print('guest view', g['w'][1], 'pred', g['pred'], 'rtt', g['rtt'])
        await guest.screenshot(path='tests/shots/mp_guest.png')
        await guest.keyboard.press(' '); await guest.wait_for_timeout(1500)
        h = await host.evaluate(STATE)
        print('after guest zip zap', h['w'])

        # finish the match and ask for a rematch from both sides
        await host.evaluate("window.__wizard.sim.w[1].hp = 0.5; window.__wizard.sim.hurt(1, 5)")
        await host.wait_for_function("document.querySelector('#s-result.on')", timeout=60000)
        await guest.wait_for_function("document.querySelector('#s-result.on')", timeout=60000)
        print('results:', await host.inner_text('#resultTitle'), '/', await guest.inner_text('#resultTitle'))
        await guest.click('#rematch'); await host.wait_for_timeout(500); await host.click('#rematch')
        await guest.wait_for_function("!document.querySelector('.screen.on') && window.__wizard.snaps.length > 2", timeout=40000)
        g = await guest.evaluate(STATE)
        print('rematch', g['w'])

        # a third player is turned away, and leaving tells the other side
        third = await page('third')
        await third.click('[data-go=multi]'); await third.click('[data-go=join]')
        await third.fill('#codeInput', code); await third.click('#join')
        await third.wait_for_selector('#s-notice.on', timeout=40000)
        print('third player:', await third.inner_text('#noticeText'))
        await guest.click('#menuBtn'); await guest.click('#quit')
        await host.wait_for_selector('#s-notice.on', timeout=40000)
        print('host after guest quits:', await host.inner_text('#noticeText'))
        await third.click("#s-notice .cancel")
        await third.click('[data-go=multi]'); await third.click('[data-go=join]')
        await third.fill('#codeInput', 'ZZZZZ'); await third.click('#join')
        await third.wait_for_selector('#s-notice.on', timeout=40000)
        print('wrong code:', await third.inner_text('#noticeText'))
        print('errors:', errors[:10])
        await b.close()

asyncio.run(main())
