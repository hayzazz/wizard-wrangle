"""Turn the raw renders into the game's texture atlas.
usage: python3 pack.py [--partial]      (partial = stand in for frames that are not rendered yet)
reads renders/{wizard,wizard_big,fx,arena}, writes site/assets/"""
import sys, os, json, glob
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from anims import ANIMS
from recolor import outline, p2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, 'renders')
OUT = os.path.join(ROOT, 'site', 'assets')
PARTIAL = '--partial' in sys.argv
PAGE, PAD = 2048, 2
SPELLS = ['fireball', 'meteor', 'beam', 'armor', 'steam', 'blizzard', 'zipzap', 'thunderclap', 'icicles', 'deafen']
# soft, large effects are stored smaller: nobody can tell and phones have less to hold
SHRINK = {'steam': 0.6, 'blizz_storm': 0.6, 'blizz_ground': 0.75, 'thunder_ground': 0.8, 'explosion': 0.85, 'meteor_mark': 0.8, 'wave': 0.75}
BLOOM = {'orb_fire': 0.5, 'orb_ice': 0.45, 'orb_light': 0.5, 'bolt_fire': 0.45, 'fireball': 0.3, 'spark': 0.4, 'rune': 0.35,
         'icicle': 0.25, 'heart': 0.3, 'heal': 0.3}

missing = []


def read(path):
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED) if os.path.exists(path) else None
    if im is None or im.ndim != 3 or im.shape[2] != 4:
        return None
    return im


def premul(im):
    f = im.astype(np.float32)
    f[..., :3] *= f[..., 3:] / 255
    return f


def unpremul(f):
    a = np.clip(f[..., 3:], 0, 255)
    rgb = f[..., :3] * 255 / np.maximum(a, 0.5)
    return np.dstack([np.clip(rgb, 0, 255), a]).round().astype(np.uint8)


def bloom(im, k):
    pad = 8
    f = premul(cv2.copyMakeBorder(im, pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=0))
    glow = cv2.GaussianBlur(f, (0, 0), 3.2) * k
    out = f + glow * (1 - f[..., 3:] / 255)
    return unpremul(out), pad


def crop(im, ax, ay, thresh=3):
    ys, xs = np.nonzero(im[..., 3] > thresh)
    if len(xs) == 0:
        return np.zeros((1, 1, 4), np.uint8), 0.0, 0.0
    x0, x1 = max(0, xs.min() - 1), min(im.shape[1], xs.max() + 2)
    y0, y1 = max(0, ys.min() - 1), min(im.shape[0], ys.max() + 2)
    return im[y0:y1, x0:x1].copy(), ax - x0, ay - y0


# ------------------------------------------------------------ collect
items = []          # (sprite, index, image, ox, oy)
sprites = {}
gem = {}


def wizard_meta(folder):
    m = {'gem': {}, 'anchor': None, 'size': 224, 'ppu': None}
    for p in glob.glob(os.path.join(R, folder, 'meta_*.json')):
        d = json.load(open(p))
        m['gem'].update(d['gem'])
        m['anchor'], m['ppu'], m['size'] = d['anchor'], d['ppu'], d.get('size', 224)
    return m


small = wizard_meta('wizard')
if small['anchor'] is None:                    # still rendering: the same numbers lib.anchor_px gives
    import math
    ppu = 224 / 4.6
    small.update(anchor=[112, 112 + 1.60 * math.cos(math.radians(42)) * ppu], ppu=ppu)
anchor, wppu = small['anchor'], small['ppu']


def wizard_frame(name, f, d):
    """-> image, anchor, gem point (in the small frame's coordinates)"""
    key = f'{name}_{f}_{d}'
    fn = f'{name}_{f:02d}_{d:02d}.png'
    im = read(os.path.join(R, 'wizard_big', fn))          # a wider re-render of the same pose, if any
    if im is None:
        im = read(os.path.join(R, 'wizard', fn))
    off = 0 if im is None else (im.shape[0] - 224) / 2
    return im, (anchor[0] + off, anchor[1] + off), small['gem'].get(key)


def add_sprite(name, frames, dirs, ppu):
    sprites[name] = dict(frames=frames, dirs=dirs, ppu=round(ppu, 3), f=[0] * (frames * dirs * 7))


wizard_sets = [('w_' + n, n, a[1]) for n, a in ANIMS.items()] + [('icearmor', 'icearmor', 4)]
for sprite, name, frames in wizard_sets:
    add_sprite(sprite, frames, 16, wppu)
    for f in range(frames):
        for d in range(16):
            im, (ax, ay), g = wizard_frame(name, f, d)
            if im is None:
                missing.append(f'{name}_{f}_{d}')
                if not PARTIAL:
                    continue
                for alt in ((name, 0), ('idle', 0)):
                    im, (ax, ay), g = wizard_frame(alt[0], alt[1], d)
                    if im is not None and name != 'icearmor':
                        break
                if im is None or name == 'icearmor':
                    im = np.zeros((224, 224, 4), np.uint8)
            if name != 'icearmor':
                im = outline(im)
                if g is not None:
                    gem[f'{name}_{f}_{d}'] = [round(g[0], 1), round(g[1], 1)]
            c, ox, oy = crop(im, ax, ay)
            items.append((sprite, f * 16 + d, c, ox, oy))

for mp in sorted(glob.glob(os.path.join(R, 'fx', 'meta_*.json'))):
    name = os.path.basename(mp)[5:-5]
    m = json.load(open(mp))
    frames, dirs, s = m['frames'], m['dirs'], SHRINK.get(name, 1.0)
    add_sprite(name, frames, dirs, m['ppu'] * s)
    for f in range(frames):
        for d in range(dirs):
            i = f * dirs + d
            im = read(os.path.join(R, 'fx', f'{name}_{f:02d}_{d:02d}.png'))
            if im is None:
                missing.append(f'{name}_{f}_{d}')
                im = np.zeros((4, 4, 4), np.uint8)
            ax, ay = m['anchors'][i]
            if name in BLOOM and im.shape[0] > 8:
                im, pad = bloom(im, BLOOM[name])
                ax, ay = ax + pad, ay + pad
            if s != 1.0:
                h, w = im.shape[:2]
                nw, nh = max(1, round(w * s)), max(1, round(h * s))
                im = unpremul(cv2.resize(premul(im), (nw, nh), interpolation=cv2.INTER_AREA))
                ax, ay = ax * nw / w, ay * nh / h
            c, ox, oy = crop(im, ax, ay)
            items.append((name, i, c, ox, oy))

if missing and not PARTIAL:
    sys.exit(f'{len(missing)} frames missing, e.g. {missing[:5]}')

# ------------------------------------------------------------ shelf pack
items.sort(key=lambda it: (-it[2].shape[0], -it[2].shape[1]))
pages, shelves = [], []          # shelves: [page, y, height, x]
heights = []
for sprite, index, im, ox, oy in items:
    h, w = im.shape[:2]
    for sh in shelves:
        if h <= sh[2] and sh[3] + w + PAD <= PAGE and h > sh[2] * 0.6:
            break
    else:
        for p, used in enumerate(heights):
            if used + h + PAD <= PAGE:
                sh = [p, used, h, 0]
                heights[p] += h + PAD
                break
        else:
            pages.append(np.zeros((PAGE, PAGE, 4), np.uint8))
            heights.append(h + PAD)
            sh = [len(pages) - 1, 0, h, 0]
        shelves.append(sh)
    p, y, _, x = sh
    pages[p][y:y + h, x:x + w] = im
    sh[3] = x + w + PAD
    sprites[sprite]['f'][index * 7:index * 7 + 7] = [p, x, y, w, h, round(float(ox), 2), round(float(oy), 2)]

os.makedirs(OUT, exist_ok=True)
for old in glob.glob(os.path.join(OUT, 'atlas*.webp')):
    os.remove(old)
names = []
for i, pg in enumerate(pages):
    names.append(f'atlas{i}.webp')
    cv2.imwrite(os.path.join(OUT, names[-1]), pg[:max(4, heights[i])], [cv2.IMWRITE_WEBP_QUALITY, 90])

# ------------------------------------------------------------ arena, icons, menu art
arena = read(os.path.join(R, 'arena', 'arena.png'))
ameta = json.load(open(os.path.join(R, 'arena', 'arena.json')))
cv2.imwrite(os.path.join(OUT, 'arena.webp'), arena, [cv2.IMWRITE_WEBP_QUALITY, 90])
ameta['file'] = 'arena.webp'

strip = np.zeros((128, 128 * 13, 4), np.uint8)
yy, xx = np.mgrid[0:128, 0:128]
disc = np.clip(64 - np.hypot(xx - 63.5, yy - 63.5), 0, 1)
for i, name in enumerate(SPELLS + ['fire', 'ice', 'light']):
    im = read(os.path.join(R, 'fx', f'icon_{name}.png'))
    if im is None:
        missing.append('icon_' + name)
        continue
    im = unpremul(cv2.resize(premul(im), (128, 128), interpolation=cv2.INTER_AREA))
    ys, xs = np.nonzero(im[..., 3] > 128)
    if len(xs):                                  # fill the cell with the round badge
        side = max(xs.max() - xs.min(), ys.max() - ys.min()) + 1
        cx, cy = (xs.max() + xs.min() + 1) // 2, (ys.max() + ys.min() + 1) // 2
        h = side // 2
        part = im[max(0, cy - h):cy + h, max(0, cx - h):cx + h]
        im = unpremul(cv2.resize(premul(part), (128, 128), interpolation=cv2.INTER_CUBIC))
    im[..., 3] = (im[..., 3] * disc).astype(np.uint8)
    strip[:, i * 128:(i + 1) * 128] = im
cv2.imwrite(os.path.join(OUT, 'icons.webp'), strip, [cv2.IMWRITE_WEBP_QUALITY, 92])

hero = read(os.path.join(R, 'preview', 'hero.png'))
if hero is not None:
    ys, xs = np.nonzero(hero[..., 3] > 3)
    hero = hero[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    blue = outline(cv2.copyMakeBorder(hero, 6, 6, 6, 6, cv2.BORDER_CONSTANT, value=0), width=3)
    red = p2(blue)[:, ::-1]
    gap = -blue.shape[1] // 10
    w = blue.shape[1] * 2 + gap
    art = np.zeros((blue.shape[0], w, 4), np.float32)
    for im, x in ((blue, 0), (red, blue.shape[1] + gap)):
        f = premul(im)
        region = art[:, x:x + im.shape[1]]
        region[:] = f + region * (1 - f[..., 3:] / 255)
    art = unpremul(art)
    s = 360 / art.shape[0]
    art = unpremul(cv2.resize(premul(art), None, fx=s, fy=s, interpolation=cv2.INTER_AREA))
    cv2.imwrite(os.path.join(OUT, 'menu.webp'), art, [cv2.IMWRITE_WEBP_QUALITY, 90])
    # home-screen / tab icon: the blue wizard's head on a dark tile
    side = hero.shape[1]
    head = premul(hero[:side, :side])
    tile = np.zeros_like(head); tile[...] = (58, 30, 36, 255)
    tile = unpremul(head + tile * (1 - head[..., 3:] / 255))
    cv2.imwrite(os.path.join(OUT, 'favicon.png'), cv2.resize(tile, (180, 180), interpolation=cv2.INTER_AREA))

with open(os.path.join(OUT, 'atlas.json'), 'w') as fp:
    json.dump(dict(pages=names, sprites=sprites, anchor=anchor, gem=gem, arena=ameta), fp, separators=(',', ':'))

size = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT))
print(f'{len(items)} frames on {len(pages)} pages, {size / 1e6:.1f} MB, {len(missing)} missing')
