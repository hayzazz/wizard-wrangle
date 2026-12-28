"""Render every arena's music, save it to dist/music/*.wav to listen to, measure it, and check that the game plays it.
usage: python tests/music.py   (site served on :8123)"""
import asyncio, base64, os, wave
import numpy as np
from playwright.async_api import async_playwright

os.makedirs('dist/music', exist_ok=True)
RENDER = """async name => {
  const m = await import('/js/music.js'), t0 = performance.now(), b = await m.renderTheme(name), ms = performance.now() - t0;
  const n = b.length, pcm = new Int16Array(n * 2);
  for (let c = 0; c < 2; c++) { const d = b.getChannelData(c); for (let i = 0; i < n; i++) pcm[i * 2 + c] = Math.max(-1, Math.min(1, d[i])) * 32767; }
  const bytes = new Uint8Array(pcm.buffer); let s = '';
  for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode(...bytes.subarray(i, i + 32768));
  return { ms, rate: b.sampleRate, data: btoa(s) };
}"""
results = []


def ok(cond, what):
    results.append(bool(cond))
    print(('ok   ' if cond else 'FAIL ') + what)


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel=os.environ.get('BROWSER', 'chrome'), args=['--enable-gpu', '--ignore-gpu-blocklist'])
        pg = await b.new_page(viewport={'width': 1280, 'height': 720})
        errors = []
        pg.on('pageerror', lambda e: errors.append(str(e)))
        pg.on('console', lambda m: errors.append(m.text) if 'No music' in m.text else None)
        await pg.add_init_script("localStorage.getItem('wizard-wrangle') || localStorage.setItem('wizard-wrangle', '{}')")
        await pg.goto('http://localhost:8123/')
        await pg.wait_for_selector('#s-title.on', timeout=40000)
        for name in ('space', 'lava', 'dungeon', 'training', 'castle'):
            r = await pg.evaluate(RENDER, name)
            pcm = np.frombuffer(base64.b64decode(r['data']), np.int16).reshape(-1, 2)
            with wave.open(f'dist/music/{name}.wav', 'wb') as w:
                w.setnchannels(2); w.setsampwidth(2); w.setframerate(r['rate']); w.writeframes(pcm.tobytes())
            x = pcm.astype(float) / 32768
            mono, rate = x.mean(1), r['rate']
            sec = len(mono) // rate
            loud = np.sqrt((mono[:sec * rate].reshape(sec, rate) ** 2).mean(1))
            power = np.abs(np.fft.rfft(mono)) ** 2
            f = np.fft.rfftfreq(len(mono), 1 / rate)
            part = [round(100 * power[(f >= a) & (f < z)].sum() / power.sum()) for a, z in ((0, 200), (200, 1000), (1000, 4000), (4000, 16000))]
            seam, usual = np.abs(x[0] - x[-1]).max(), np.abs(np.diff(x, axis=0)).max()
            print(f"{name}: {len(mono) / rate:.1f}s, made in {r['ms']:.0f} ms, peak {np.abs(x).max():.2f}, loudness {np.sqrt((x ** 2).mean()):.3f}, "
                  f"quietest/loudest second {loud.min():.3f}/{loud.max():.3f}, low/mid/high/top % {part}")
            ok(np.abs(x).max() < 0.99 and loud.min() > 0.02, f'{name}: no distortion and no silent gaps')
            ok(seam <= usual, f'{name}: loops without a click')
        # in the game
        playing = 'import("/js/main.js").then(() => __wizard.audio.music)'
        state = lambda: pg.evaluate('(() => { const m = __wizard.audio.music; return { now: m.now?.name, vol: m.volume, quiet: m.quiet }; })()')
        await pg.click('[data-go=single]')
        await pg.wait_for_function("__wizard.audio.music.now?.name === 'dungeon'", timeout=15000)
        ok(True, 'the menu plays the dungeon theme from the first click')
        await pg.click('[data-level=normal]')
        for _ in range(3):
            arena = await pg.evaluate('__wizard.arena')
            await pg.wait_for_function('a => __wizard.audio.music.now?.name === a', arg=arena, timeout=15000)
            ok(True, f'{arena} has its own theme')
            await pg.evaluate("document.querySelector('#rematch').click()")
        await pg.keyboard.press('Escape')
        ok((await state())['quiet'] < 1, 'quieter while paused')
        await pg.keyboard.press('Escape')
        ok((await state())['quiet'] == 1, 'back to normal afterwards')
        await pg.keyboard.press('Escape'); await pg.click('#quit')
        await pg.wait_for_function("__wizard.audio.music.now?.name === 'dungeon' && __wizard.audio.music.quiet === 1", timeout=15000)
        ok(True, 'the dungeon theme returns on the menu')
        await pg.evaluate("() => { const m = document.querySelector('#music'); m.value = 0; m.dispatchEvent(new Event('input')); }")
        ok((await state())['vol'] == 0 and await pg.evaluate("JSON.parse(localStorage['wizard-wrangle']).music") == 0, 'the music slider turns it off and is remembered')
        await pg.reload(); await pg.wait_for_selector('#s-title.on', timeout=40000)
        await pg.click('#goPractice'); await pg.wait_for_timeout(1500)
        ok((await state())['now'] is None, 'it stays off after a reload')
        await pg.evaluate("() => { const m = document.querySelector('#music'); m.value = 40; m.dispatchEvent(new Event('input')); }")
        await pg.wait_for_function("__wizard.audio.music.now?.name === 'training'", timeout=15000)
        ok(True, 'turning it back on plays the training theme')
        ok(not errors, f'no errors {errors[:3]}')
        print(f'{sum(results)} of {len(results)} passed')
        await b.close()

asyncio.run(main())
