"""Turn the arena renders into the game's pictures. Separate from pack.py, so it needs no wizard frames.
usage: python pack_arenas.py [FOLDER]      (default renders/arenas)
reads NAME.png, NAME_bg.png, NAME.json, dummy.png; writes site/assets/{NAME,NAME_bg,dummy,space_bg}.webp and arenas.json"""
import sys, os, json
import numpy as np, cv2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'renders', 'arenas')
OUT = os.path.join(ROOT, 'site', 'assets')
# darkening of the surroundings so the wizards, health bars and buttons stay easy to read
DIM = {'lava': 0.72, 'dungeon': 0.80, 'training': 0.80}


def save(name, im, q=88):
    cv2.imwrite(os.path.join(OUT, name + '.webp'), im, [cv2.IMWRITE_WEBP_QUALITY, q])


def fade_edges(im, px):
    """See-through edges, for screens wider or taller than the picture."""
    h, w = im.shape[:2]
    x, y = np.arange(w), np.arange(h)
    a = np.clip(np.minimum(x, w - 1 - x) / px, 0, 1)[None] * np.clip(np.minimum(y, h - 1 - y) / (px * 2), 0, 1)[:, None]
    return np.dstack([im[..., :3], a * 255]).round().astype(np.uint8)


def cooler_stone(im):
    """Take the red out of the lava arena's stone, but not its glow, so a red wizard stands out on it."""
    f = im[..., :3].astype(np.float32)
    top, low = f.max(2), f.min(2)
    glow = np.clip((top - 120) / 60, 0, 1) * np.clip(((top - low) / np.maximum(top, 1) - 0.5) / 0.15, 0, 1)
    grey = f.mean(2, keepdims=True) * np.array([1.10, 1.0, 0.99], np.float32)
    k = (0.62 * (1 - glow))[..., None]
    return np.dstack([np.clip(f * (1 - k) + grey * k, 0, 255).round().astype(np.uint8), im[..., 3]])


def noise(rng, h, w, cells, octaves=5):
    out, amp, total = np.zeros((h, w), np.float32), 1.0, 0.0
    for _ in range(octaves):
        gh = max(2, round(cells * h / w)) + 3
        g = rng.random((gh, cells + 3), np.float32)
        out += cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC) * amp
        total += amp; amp *= 0.5; cells *= 2
    return out / total


def space():
    """Nebula, a ringed planet and a moon. The stars are drawn live (js/ambience.js)."""
    ppu, X, TOP, BOTTOM = 24, 21.0, 20.0, -27.0
    w, h = int(2 * X * ppu), int((TOP - BOTTOM) * ppu)
    rng = np.random.default_rng(12)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    wx, wy = xx / ppu - X, TOP - yy / ppu
    a, b, c = noise(rng, h, w, 4), noise(rng, h, w, 5), noise(rng, h, w, 9)
    col = lambda s: np.array([int(s[i:i + 2], 16) for i in (5, 3, 1)], np.float32)
    im = np.ones((h, w, 1), np.float32) * col('#0b0820')
    band = np.exp(-((wy - 0.45 * wx - 3) / 9) ** 2)[..., None]            # a milky way running up to the right
    cloud = lambda n, lo, hi: np.clip((n - lo) / (hi - lo), 0, 1)[..., None] ** 1.4
    im += col('#5a2fb0') * cloud(a, 0.42, 0.78) * (0.35 + 0.65 * band)
    im += col('#c23f9c') * cloud(b * 0.6 + a * 0.4, 0.52, 0.80) * band * 0.75
    im += col('#1f7fb8') * cloud(1 - b, 0.48, 0.82) * 0.55
    im += col('#ffd9f0') * cloud(c * 0.5 + a * 0.5, 0.60, 0.85) * band * 0.35
    im *= 1 - 0.55 * cloud(c, 0.52, 0.8) * band                              # dust lanes
    # faint far-off stars, sprinkled more thickly along the band
    n = 1500
    sx, sy = rng.integers(1, w - 1, n), rng.integers(1, h - 1, n)
    keep = rng.random(n) < 0.35 + 0.65 * band[sy, sx, 0]
    im[sy[keep], sx[keep]] += rng.uniform(50, 150, (keep.sum(), 1)).astype(np.float32)

    def ball(cx, cy, r, light, dark, stripes=0.0, craters=False):
        d = np.hypot(wx - cx, wy - cy) / r
        inside = np.clip((1 - d) * r * ppu, 0, 1)[..., None]
        nz = np.sqrt(np.clip(1 - d * d, 0, 1))
        lit = np.clip((-(wx - cx) / r * 0.62 + (wy - cy) / r * 0.5 + nz * 0.55), 0, 1)[..., None]
        base = col(light) * lit + col(dark) * (1 - lit)
        if stripes:
            v = ((wy - cy) * 0.93 - (wx - cx) * 0.36) / r
            base *= (1 + stripes * np.sin(v * 15 + 3 * (a - 0.5)))[..., None]
        if craters:
            base *= (0.8 + 0.4 * np.clip((c - 0.35) / 0.3, 0, 1))[..., None]
        halo = np.exp(-np.clip(d - 1, 0, None) * 5)[..., None] * (d > 1)[..., None]
        return base, inside, halo

    def paste(base, inside):
        im[:] = im * (1 - inside) + base * inside

    def planet(cx, cy, r):
        base, inside, halo = ball(cx, cy, r, '#ffc28a', '#4a1f52', 0.10)
        im[:] += col('#ff9e6a') * halo * 0.25
        u = (wx - cx) * 0.93 + (wy - cy) * 0.36
        v = (-(wx - cx) * 0.36 + (wy - cy) * 0.93) / 0.24
        rr = np.hypot(u, v) / r
        ring = np.clip((rr - 1.35) * 14, 0, 1) * np.clip((2.15 - rr) * 14, 0, 1) * (0.62 + 0.3 * np.sin(rr * 34)) * 0.8
        behind = (v > 0)
        paste(col('#d9b6e8'), (ring * behind)[..., None])
        paste(base, inside)
        paste(col('#ecd0f4'), (ring * ~behind)[..., None])

    planet(15.0, 6.2, 2.5)
    planet(-7.4, -12.8, 1.5)
    base, inside, halo = ball(-6.6, 9.9, 1.15, '#dfe6ff', '#2b2c5c', craters=True)
    im += col('#9fb4ff') * halo * 0.22
    paste(base, inside)
    base, inside, halo = ball(-16.2, 0.8, 1.9, '#7fd8e8', '#152a5a', 0.07)
    im += col('#6ac8ff') * halo * 0.22
    paste(base, inside)
    im = cv2.GaussianBlur(np.clip(im, 0, 255), (0, 0), 0.6)
    save('space_bg', fade_edges(im, 2 * ppu), 86)
    return dict(ppu=ppu, w=w, h=h, ox=X * ppu, oy=TOP * ppu, file='space_bg.webp')


arena = json.load(open(os.path.join(OUT, 'atlas.json')))['arena']          # the original stays as pack.py made it
meta = {'space': {**arena, 'bg': space()}}
for name in ('lava', 'dungeon', 'training'):
    m = json.load(open(os.path.join(SRC, name + '.json')))
    im = cv2.imread(os.path.join(SRC, name + '.png'), cv2.IMREAD_UNCHANGED)
    save(name, cooler_stone(im) if name == 'lava' else im, 90)
    bg = cv2.imread(os.path.join(SRC, name + '_bg.png'), cv2.IMREAD_UNCHANGED)[..., :3].astype(np.float32)
    h, w = bg.shape[:2]
    up = (m['bg']['oy'] - np.arange(h)) / m['bg']['ppu']                       # screen units above the centre
    shade = DIM[name] * (1 - 0.55 * np.clip((up - 9) / 9, 0, 1)) * (1 - 0.45 * np.clip((-up - 9) / 14, 0, 1))
    save(name + '_bg', fade_edges(bg * shade[:, None, None], 2 * m['bg']['ppu']), 82)
    m['file'], m['bg']['file'] = name + '.webp', name + '_bg.webp'
    meta[name] = m
d = json.load(open(os.path.join(SRC, 'dummy.json')))
save('dummy', cv2.imread(os.path.join(SRC, 'dummy.png'), cv2.IMREAD_UNCHANGED), 92)
d['file'] = 'dummy.webp'
with open(os.path.join(OUT, 'arenas.json'), 'w') as f:
    json.dump(dict(arenas=meta, dummy=d), f, separators=(',', ':'))
for f in sorted(os.listdir(OUT)):
    if not f.startswith('atlas'):
        print(f, round(os.path.getsize(os.path.join(OUT, f)) / 1000), 'KB')
