"""Make the itch.io pictures in promo/ from the game. The site must be served on :8123 (tests/serve.py).
usage: python tools/promo.py [covers] [shots] [phones] [duel] [spells]
covers needs tools/promo_wizards.py renders/promo first. The game is run a fixed amount of time per picture, so
everything but the covers is the real game: bots play the duel, and the shots and spells are set-up moments."""
import asyncio, json, os, sys, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2, numpy as np
from PIL import Image
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'promo')
FULL = {'volume': 0, 'ladder': {'beaten': 9, 'wins': [1] * 9}, 'robe': 'blue'}
HELP = r"""
window.rng = s => () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
// start a ladder fight with a rival in a wanted arena, and get past the countdown
window.fight = async (rival, arena) => {
  const G = __wizard; G.hold = true;
  document.querySelector('[data-go=ladder]').click();
  document.querySelectorAll('.rival')[rival].click();
  for (let i = 0; i < 300 && G.arena !== arena; i++) document.querySelector('#rematch').click();
  G.sim.pickupT = 1e9;
  await new Promise(r => setTimeout(r, 200));                // let the layout settle
};
// both wizards stand where they are put and cast only when told to
window.stage = async () => {
  const G = __wizard, s = G.sim, step = s.step;
  s.count = 0.05; s.due = () => [];
  s.step = dt => step.call(s, dt, [0, 1].map(i => ({ mx: 0, my: 0, presses: s.due(i) })));
  G.advance(0.1);
  await new Promise(r => setTimeout(r, 1300));               // the word "Fight!" fades by the clock
};
window.autoplay = async (seed, skill) => {
  const { Bot, skillLevel } = await import('/js/bot.js'), s = __wizard.sim, r = rng(seed), step = s.step;
  s.random = r; s.count = 0.3; s.pickupT = 9;
  const bots = [0, 1].map(i => new Bot(skillLevel(skill), i, r));
  s.step = dt => { const a = bots[0].input(s, dt), b = bots[1].input(s, dt); step.call(s, dt, [a, b]); };
};
// play whole fights without drawing and find the busiest stretch that ends in a win for the player
window.findDuel = async (length, skill) => {
  const { Bot, skillLevel } = await import('/js/bot.js'), { Sim } = await import('/js/sim.js');
  const worth = { cast: 1, explode: 3, meteorHit: 1, thunder: 3, zip: 2, silence: 2, armorBurst: 3, stun: 1.5 };
  let best = { score: -1 };
  for (let seed = 1; seed < 300; seed++) {
    const s = new Sim(), r = rng(seed), log = [];
    s.random = r; s.count = 0.3; s.pickupT = 9;
    const bots = [0, 1].map(i => new Bot(skillLevel(skill), i, r));
    while (!s.over && s.t < 90) {
      const a = bots[0].input(s, 1 / 60), b = bots[1].input(s, 1 / 60);
      s.step(1 / 60, [a, b]);
      for (const e of s.events.splice(0)) if (worth[e.e]) log.push([s.t, worth[e.e], e.s]);
    }
    if (s.winner !== 0) continue;
    const from = s.t - length, near = log.filter(e => e[0] > from);
    const score = near.reduce((n, e) => n + e[1], 0) + 3 * new Set(near.map(e => e[2])).size;
    if (score > best.score) best = { seed, from, end: s.t, score };
  }
  return best;
};
"""


async def shoot(pg, **kw):
    return cv2.imdecode(np.frombuffer(await pg.screenshot(**kw), np.uint8), cv2.IMREAD_COLOR)


CLOSE = {'x': 126, 'y': 100, 'width': 704, 'height': 440}      # the arena without the bars and buttons, on a 960 x 540 page


async def game(b, w, h, touch=False, scale=1, saved=FULL):
    pg = await (await b.new_context(viewport={'width': w, 'height': h}, has_touch=touch, is_mobile=touch, device_scale_factor=scale)).new_page()
    pg.on('pageerror', lambda e: print('PAGE ERROR', e))
    await pg.add_init_script(f"localStorage.setItem('wizard-wrangle', '{json.dumps(saved)}')")
    await pg.goto('http://localhost:8123/')
    await pg.wait_for_selector('#s-title.on', timeout=60000)
    await pg.evaluate(HELP)
    return pg


def gif(name, clips, ms=80, size=(480, 300)):
    out = []
    for frames in clips:                             # each arena gets its own 256 colours
        small = [cv2.cvtColor(cv2.resize(f, size, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB) for f in frames]
        some = Image.fromarray(np.vstack(small[::max(1, len(small) // 12)]))
        # most colours go to the big areas (smooth stone), the rest to small bright things (robes, spells)
        colours = Image.new('P', (1, 1))
        colours.putpalette(some.quantize(180, Image.Quantize.MEDIANCUT).getpalette()[:540] + some.quantize(76, Image.Quantize.MAXCOVERAGE).getpalette()[:228])
        out += [Image.fromarray(f).quantize(palette=colours, dither=Image.Dither.NONE) for f in small]
    path = os.path.join(OUT, name)
    out[0].save(path, save_all=True, append_images=out[1:], duration=ms, loop=0)
    print(name, len(out), 'frames', round(os.path.getsize(path) / 1e6, 2), 'MB')


async def covers(b):
    from recolor import p2
    d, gems = os.path.join(ROOT, 'renders', 'promo'), {}
    cv2.imwrite(os.path.join(d, 'beam_left_red.png'), p2(cv2.imread(os.path.join(d, 'beam_left.png'), -1)))
    for f in os.listdir(d):
        if f.startswith('gems'):
            gems.update(json.load(open(os.path.join(d, f))))
    for v in ('clash', 'storm'):
        pg = await b.new_page(viewport={'width': 1260, 'height': 1000})
        pg.on('pageerror', lambda e: print('PAGE ERROR', e))
        await pg.goto('file:///' + ROOT.replace('\\', '/') + f'/tools/promo_cover.html?v={v}&gems=' + urllib.parse.quote(json.dumps(gems)))
        await pg.wait_for_function('window.done', timeout=20000)
        im = await shoot(pg)
        cv2.imwrite(os.path.join(OUT, f'cover_{v}.png'), cv2.resize(im, (630, 500), interpolation=cv2.INTER_AREA))
        cv2.imwrite(os.path.join(OUT, f'cover_{v}_large.png'), im)


# file, rival, arena, robe, seconds, both wizards [x, y, face, hp, orbs], casts [time, who]
SCENES = [
    ('1_space', 8, 'space', 'blue', 2.45, [[-5.6, 2.0, -0.30, 71, 'FFL'], [4.6, -1.2, 2.84, 58, 'FFI']], [[1.0, 1], [0.8, 0]]),
    ('2_lava', 7, 'lava', 'gold', 0.68, [[-0.6, 0.6, 0.2, 44, 'LLF'], [1.2, 0.9, 3.3, 63, 'III']], [[0.05, 0]]),
    ('3_dungeon', 5, 'dungeon', 'purple', 1.75, [[-4.8, -1.6, 0.35, 82, 'IIL'], [3.4, 1.6, 3.52, 47, 'FFF']], [[0.05, 0], [1.05, 1]]),
]


async def shots(b):
    for name, rival, arena, robe, end, wiz, casts in SCENES:
        pg = await game(b, 1280, 720, scale=1.5, saved={**FULL, 'robe': robe})
        await pg.evaluate('([r, a]) => fight(r, a).then(stage)', [rival, arena])
        await pg.evaluate("""([end, wiz, casts]) => { const G = __wizard, s = G.sim;
            wiz.forEach(([x, y, face, hp, orbs], i) => Object.assign(s.w[i], { x, y, face, hp, orbs: [...orbs], orbT: [0.5, 0.9, 1.3] }));
            const t0 = s.t;
            s.due = i => { const k = casts.findIndex(c => c[1] === i && s.t - t0 >= c[0]); if (k < 0) return []; casts.splice(k, 1); return ['C']; };
            G.advance(end); }""", [end, wiz, casts])
        await pg.wait_for_timeout(100)
        cv2.imwrite(os.path.join(OUT, f'screenshot_{name}.png'), await shoot(pg))
    pg = await game(b, 1280, 720, scale=1.5, saved={**FULL, 'ladder': {'beaten': 6, 'wins': [2, 1, 1, 1, 1, 1]}})
    await pg.click('[data-go=robes]')
    await pg.wait_for_timeout(300)
    cv2.imwrite(os.path.join(OUT, 'screenshot_4_robes.png'), await shoot(pg))


async def phones(b):
    """Three phones side by side."""
    tiles = []
    for rival, arena, seed in ((3, 'space', 3), (1, 'lava', 8), (6, 'dungeon', 21)):
        pg = await game(b, 402, 874, True, 2)
        await pg.evaluate('([r, a, s]) => fight(r, a).then(() => autoplay(s, 0.9))', [rival, arena, seed])
        await pg.evaluate('__wizard.advance(0.5)')
        await pg.wait_for_timeout(1300)
        await pg.evaluate("""() => { const G = __wizard, s = G.sim;
            for (let i = 0; i < 1500 && !s.over; i++) { G.advance(1 / 60);
              if (s.t > 5 && (s.proj.some(p => p.k !== 'bolt') || s.w.some(w => w.chan?.t > 0.6)) && Math.hypot(s.w[0].x - s.w[1].x, s.w[0].y - s.w[1].y) > 5) break; }
            G.advance(0.1); }""")
        tiles.append(cv2.resize(await shoot(pg), (442, 960), interpolation=cv2.INTER_AREA))
    back = cv2.resize(cv2.imread(os.path.join(ROOT, 'site/assets/space_bg.webp'))[250:817], (1920, 1080), interpolation=cv2.INTER_CUBIC)
    back = cv2.GaussianBlur(back, (0, 0), 4).astype(float)
    for i, t in enumerate(tiles):
        x, m = 197 + i * 542, np.zeros((960, 442), np.uint8)
        cv2.rectangle(m, (34, 0), (407, 959), 255, -1)
        cv2.rectangle(m, (0, 34), (441, 925), 255, -1)
        for c in ((34, 34), (407, 34), (34, 925), (407, 925)):
            cv2.circle(m, c, 34, 255, -1, cv2.LINE_AA)
        big = np.zeros((1080, 1920), np.uint8)
        big[60:1020, x:x + 442] = m
        rim = cv2.dilate(big, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25)))[..., None] / 255
        back = back * (1 - rim) + np.array([60, 34, 40]) * rim
        a = m[..., None] / 255
        back[60:1020, x:x + 442] = back[60:1020, x:x + 442] * (1 - a) + t * a
    cv2.imwrite(os.path.join(OUT, 'screenshot_5_phone.png'), back.astype(np.uint8))


async def duel(b):
    pg, length = await game(b, 960, 540), 4.6
    await pg.add_style_tag(content='#hud { opacity: 0; }')
    best = await pg.evaluate(f'findDuel({length}, 0.95)')
    print('duel', best)
    await pg.evaluate("s => fight(8, 'space').then(() => autoplay(s, 0.95))", best['seed'])
    await pg.evaluate('__wizard.advance(0.5)')
    await pg.wait_for_timeout(1300)
    await pg.evaluate(f"while (__wizard.sim.t < {best['from']}) __wizard.advance(1 / 60)")
    frames = []
    for _ in range(int((length + 1.2) * 12.5)):
        await pg.evaluate('__wizard.advance(0.0834)')
        frames.append(await shoot(pg, clip=CLOSE))
    print('winner', await pg.evaluate('__wizard.sim.winner'))
    gif('gif_1_duel.gif', [frames])


async def spells(b):
    pg, clips = await game(b, 960, 540), []
    await pg.add_style_tag(content='#hud { opacity: 0; }')
    # arena, rival, orbs, seconds, your x, their x
    for arena, rival, orbs, length, x0, x1 in (('space', 4, 'FFF', 0.95, -4, 4), ('lava', 2, 'LLF', 0.9, -0.8, 0.9), ('dungeon', 1, 'FIL', 0.95, -3.5, 2),
                                               ('space', 5, 'FFL', 1.3, -4, 4), ('lava', 7, 'LLL', 0.65, -4, 1), ('dungeon', 6, 'FFI', 2.0, -4, 4)):
        await pg.evaluate('([r, a]) => fight(r, a).then(stage)', [rival, arena])
        await pg.evaluate("""([orbs, x0, x1]) => { const G = __wizard, s = G.sim;
            Object.assign(s.w[0], { x: x0, y: 0.5, face: 0, orbs: [...orbs], orbT: [9, 9, 9] }); Object.assign(s.w[1], { x: x1, y: 0.5, face: Math.PI });
            G.advance(0.05); let go = true; s.due = i => (go && !i ? (go = false, ['C']) : []); }""", [orbs, x0, x1])
        clips.append([])
        for _ in range(int(length * 12.5)):
            await pg.evaluate('__wizard.advance(0.0834)')
            clips[-1].append(await shoot(pg, clip=CLOSE))
        await pg.evaluate("document.querySelector('#quit').click()")
        await pg.wait_for_timeout(100)
    gif('gif_2_spells.gif', clips)


async def main():
    os.makedirs(OUT, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(channel=os.environ.get('BROWSER', 'chrome'), args=['--enable-gpu', '--ignore-gpu-blocklist', '--allow-file-access-from-files'])
        parts = {f.__name__: f for f in (covers, shots, phones, duel, spells)}
        for name in sys.argv[1:] or parts:
            await parts[name](b)
        await b.close()

asyncio.run(main())
