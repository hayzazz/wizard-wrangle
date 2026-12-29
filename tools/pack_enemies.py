"""Pack the wave mode's pictures: enemies, effects, upgrade badges and the courtyard. Separate from pack.py, so it needs no wizard frames.
usage: python pack_enemies.py [FOLDER]      (default renders/enemies, made by enemies.py, wave_fx.py and courtyard.py)
writes site/assets/{foes0..n,castle,castle_bg,upgrades}.webp and waves.json; the game loads them only when the mode is opened.
Every faction has pages of its own, because only the one being fought is kept on the graphics chip."""
import sys, os, json, glob
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from recolor import outline

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'renders', 'enemies')
OUT = os.path.join(ROOT, 'site', 'assets')
PAGE, PAD = 2048, 2
SETS = {                                     # = `set` in WAVES, js/config.js
    'peasants': ['peasant', 'digger', 'thrower', 'leader'], 'goblins': ['goblin', 'gobarcher', 'goblinking'], 'orcs': ['orc', 'orcarcher', 'warlord'],
    'castle': ['soldier', 'crossbow', 'knight', 'rider', 'castlelord'], 'dragons': ['drake', 'wyvern', 'dragon'],
}
DIM = 0.84                                   # darken the surroundings a little, so wizard, foes and buttons stand out
SHRINK = {'nova': 0.75, 'slam': 0.8}
# order of the badges = order of UPGRADES in js/upgrades.js, then the mode's own button
BADGES = ['boots', 'haste', 'power', 'vital', 'magnet', 'ward', 'crit', 'phoenix', 'boltdmg', 'boltrate', 'pierce', 'fork', 'mend', 'frost',
          'static', 'nova', 'volley', 'echo', 'leech', 'stars', 'laser', 'meteors', 'storm']
COLS = 6


def read(path):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None or im.ndim != 3 or im.shape[2] != 4:
        sys.exit('missing or unreadable: ' + path)
    return im


def premul(im):
    f = im.astype(np.float32)
    f[..., :3] *= f[..., 3:] / 255
    return f


def unpremul(f):
    a = np.clip(f[..., 3:], 0, 255)
    return np.dstack([np.clip(f[..., :3] * 255 / np.maximum(a, 0.5), 0, 255), a]).round().astype(np.uint8)


def resize(im, w, h, how=cv2.INTER_AREA):
    return unpremul(cv2.resize(premul(im), (w, h), interpolation=how))


def crop(im, ax, ay, thresh=3):
    ys, xs = np.nonzero(im[..., 3] > thresh)
    if len(xs) == 0:
        return np.zeros((1, 1, 4), np.uint8), 0.0, 0.0
    x0, x1 = max(0, xs.min() - 1), min(im.shape[1], xs.max() + 2)
    y0, y1 = max(0, ys.min() - 1), min(im.shape[0], ys.max() + 2)
    return im[y0:y1, x0:x1].copy(), ax - x0, ay - y0


items, sprites, home = [], {}, {}             # home = which set a sprite belongs to
for group, name in [(g, n) for g, names in SETS.items() for n in names]:
    m = json.load(open(os.path.join(SRC, name + '.json')))
    DIRS = m.get('dirs', 8)
    for anim, frames in m['anims'].items():
        s = f'{name}_{anim}'
        home[s] = group
        sprites[s] = dict(frames=frames, dirs=DIRS, ppu=m['ppu'], f=[0] * (frames * DIRS * 7))
        for f in range(frames):
            for d in range(DIRS):
                raw = read(os.path.join(SRC, f'{s}_{f:02d}_{d}.png'))
                if max(raw[0, :, 3].max(), raw[-1, :, 3].max(), raw[:, 0, 3].max(), raw[:, -1, 3].max()) > 3:
                    sys.exit(f'{s}_{f:02d}_{d} touches the edge of its frame: make the frame bigger in enemies.py')
                items.append((s, f * DIRS + d, *crop(outline(raw), *m['anchor'])))
for p in sorted(glob.glob(os.path.join(SRC, 'fx', 'meta_*.json'))):
    name, m = os.path.basename(p)[5:-5], json.load(open(p))
    k = SHRINK.get(name, 1.0)
    sprites[name] = dict(frames=m['frames'], dirs=m['dirs'], ppu=round(m['ppu'] * k, 3), f=[0] * (m['frames'] * m['dirs'] * 7))
    for i in range(m['frames'] * m['dirs']):
        im, (ax, ay) = read(os.path.join(SRC, 'fx', f"{name}_{i // m['dirs']:02d}_{i % m['dirs']:02d}.png")), m['anchors'][i]
        if k != 1.0:
            h, w = im.shape[:2]
            im = resize(im, round(w * k), round(h * k))
            ax, ay = ax * k, ay * k
        items.append((name, i, *crop(im, ax, ay)))

items.sort(key=lambda it: ((['fx'] + list(SETS)).index(home.get(it[0], 'fx')), -it[2].shape[0], -it[2].shape[1]))
pages, heights, shelves, sets = [], [], [], {}
for sprite, index, im, ox, oy in items:
    h, w = im.shape[:2]
    mine = sets.setdefault(home.get(sprite, 'fx'), [])
    for sh in shelves:
        if sh[0] in mine and h <= sh[2] and sh[3] + w + PAD <= PAGE and h > sh[2] * 0.6:
            break
    else:
        for p in mine:
            if heights[p] + h + PAD <= PAGE:
                break
        else:
            pages.append(np.zeros((PAGE, PAGE, 4), np.uint8)); heights.append(0)
            p = len(pages) - 1
            mine.append(p)
        sh = [p, heights[p], h, 0]
        heights[p] += h + PAD
        shelves.append(sh)
    p, y, _, x = sh
    pages[p][y:y + h, x:x + w] = im
    sh[3] = x + w + PAD
    sprites[sprite]['f'][index * 7:index * 7 + 7] = [p, x, y, w, h, round(float(ox), 2), round(float(oy), 2)]
for old in glob.glob(os.path.join(OUT, 'foes*.webp')):
    os.remove(old)
names = []
for i, pg in enumerate(pages):
    names.append(f'foes{i}.webp')
    cv2.imwrite(os.path.join(OUT, names[-1]), pg[:heights[i]], [cv2.IMWRITE_WEBP_QUALITY, 88])

# courtyard
castle = json.load(open(os.path.join(SRC, 'map', 'castle.json')))
cv2.imwrite(os.path.join(OUT, 'castle.webp'), read(os.path.join(SRC, 'map', 'castle.png')), [cv2.IMWRITE_WEBP_QUALITY, 90])
b = castle['bg']
bg = read(os.path.join(SRC, 'map', 'castle_bg.png'))[..., :3].astype(np.float32)
h, w = bg.shape[:2]
up = (b['oy'] - np.arange(h)) / b['ppu']
shade = DIM * (1 - 0.45 * np.clip((up - 11) / 8, 0, 1)) * (1 - 0.35 * np.clip((-up - 9) / 14, 0, 1))
px, x, y = 2 * b['ppu'], np.arange(w), np.arange(h)
alpha = np.clip(np.minimum(x, w - 1 - x) / px, 0, 1)[None] * np.clip(np.minimum(y, h - 1 - y) / (px * 2), 0, 1)[:, None]
cv2.imwrite(os.path.join(OUT, 'castle_bg.webp'), np.dstack([bg * shade[:, None, None], alpha * 255]).round().astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 82])
castle['file'], b['file'] = 'castle.webp', 'castle_bg.webp'

# badges
C = 128
rows = -(-len(BADGES) // COLS)
sheet = np.zeros((rows * C, COLS * C, 4), np.uint8)
yy, xx = np.mgrid[0:C, 0:C]
disc = np.clip(C / 2 - np.hypot(xx - C / 2 + 0.5, yy - C / 2 + 0.5), 0, 1)
for i, name in enumerate(BADGES):
    im = read(os.path.join(SRC, 'fx', f'icon_{name}.png'))
    ys, xs = np.nonzero(im[..., 3] > 128)
    side = max(xs.max() - xs.min(), ys.max() - ys.min()) + 1
    cx, cy, r = (xs.max() + xs.min() + 1) // 2, (ys.max() + ys.min() + 1) // 2, side // 2
    im = resize(im[max(0, cy - r):cy + r, max(0, cx - r):cx + r], C, C)
    im[..., 3] = (im[..., 3] * disc).astype(np.uint8)
    y0, x0 = i // COLS * C, i % COLS * C
    sheet[y0:y0 + C, x0:x0 + C] = im
cv2.imwrite(os.path.join(OUT, 'upgrades.webp'), sheet, [cv2.IMWRITE_WEBP_QUALITY, 90])

with open(os.path.join(OUT, 'waves.json'), 'w') as fp:
    json.dump(dict(pages=names, sets=sets, sprites=sprites, arena=castle), fp, separators=(',', ':'))
files = names + ['castle.webp', 'castle_bg.webp', 'upgrades.webp', 'waves.json']
print(', '.join(f'{k}: {sum(heights[p] for p in v) * PAGE * 4 / 1e6:.0f} MB on the graphics chip' for k, v in sets.items()))
print(f'{len(items)} frames on {len(pages)} pages, heights {heights},', ', '.join(f'{f} {os.path.getsize(os.path.join(OUT, f)) // 1000} KB' for f in files))
