"""The castle courtyard of the wave mode. Everything is on one level, and four gates and paths let enemies walk in.
usage: python courtyard.py OUTDIR [samples] [threads] [arena|bg|both] [scale]
Writes castle.png, castle_bg.png and castle.json like arenas.py; pack_enemies.py packs them.
The two pictures can be rendered at the same time by two processes. scale < 1 gives a quick look."""
import sys, os, math, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from lib import *
from arena import sector, emis, R, PPU, W, H, TARGET
import arenas
from arenas import far, rings, wander, flame, ground, ramp_material, FAR, BG_PPU, BG_X, BG_TOP, BG_BOTTOM

V = Vector
TAU = math.tau
GATES = (0, 90, 180, 270)               # degrees; 90 is the gatehouse at the back
WALL = 13.4


def courtyard():
    rng, root = random.Random(21), empty('courtyard')
    stones = [mat(f'cs{i}', c, 0.88, bump=0.5, bump_scale=3.2) for i, c in enumerate(('#8f8878', '#857e70', '#999181', '#8a8276', '#7d776b'))]
    dark = [mat(f'cd{i}', c, 0.9, bump=0.6, bump_scale=3.6) for i, c in enumerate(('#6a6459', '#625c53', '#726b5f'))]
    bricks = [mat(f'cb{i}', c, 0.92, bump=0.7, bump_scale=2.6) for i, c in enumerate(('#8d8272', '#837969', '#988c7a', '#7a7163', '#a09380'))]
    mortar = mat('cm', '#3d382f', 0.95)
    wood = mat('cwood', '#7d5330', 0.8, bump=0.5, bump_scale=7)
    dwood = mat('cdwood', '#4d321d', 0.85, bump=0.5, bump_scale=7)
    iron = mat('ciron', '#3d4048', 0.42, metal=0.8)
    gold = mat('cgold', '#d9a53e', 0.4, metal=0.6)
    red, cream, purple = mat('cred', '#b52b38', 0.85), mat('ccream', '#ecdfc0', 0.85), mat('cpurple', '#5c2f92', 0.85)
    straw = mat('cstraw', '#d9b24e', 0.95, bump=1.0, bump_scale=14)
    leaf = [mat(f'cl{i}', c, 0.95, bump=0.9, bump_scale=5) for i, c in enumerate(('#4d7a3a', '#5c8a40', '#3f6b34'))]
    roof = mat('croof', '#3f5f8c', 0.8, bump=0.6, bump_scale=6)
    ink = mat('cink', '#0d0a10', 1.0)

    rings(rng, root, stones, dark, mortar, gold, red)
    # medallion: a crown
    lathe('mid', [(-0.06, 1.55), (0.02, 1.52), (0.03, 0.01)], dark[1], root, 64)
    torus('mring', 1.45, 0.05, gold, root, (0, 0, 0.035), scale=(1, 1, 0.45), seg=96)
    pts = [(-0.80, -0.55), (0.80, -0.55), (0.98, 0.50), (0.48, 0.02), (0, 0.80), (-0.48, 0.02), (-0.98, 0.50)]
    mesh_obj('crown', [(x, y, 0.045) for x, y in pts] + [(0, -0.2, 0.05)], [(i, (i + 1) % 7, 7) for i in range(7)], gold, root, False)
    for x, y in ((-0.98, 0.56), (0, 0.88), (0.98, 0.56)):
        sphere('pearl', 0.11, gold, root, (x, y, 0.05), (1, 1, 0.4), seg=16)
    for x in (-0.42, 0, 0.42):
        sphere('gem', 0.09, red, root, (x, -0.36, 0.055), (1, 1, 0.5), seg=14)
    for i in range(16):
        a, r = rng.uniform(0, TAU), rng.uniform(2.2, 8.8)
        tube('crack', wander(rng, (r * math.cos(a), r * math.sin(a), 0.014), 4, (0.2, 0.42)), [0.008, 0.022, 0.018, 0.012, 0.002], mortar, root, bevel_res=1, res=3, smooth_handles=False)
    for i in range(50):                                 # grass coming up between the stones by the edge
        a, r = rng.uniform(0, TAU), rng.uniform(8.7, 9.6)
        for k in range(3):
            sphere('tuft', rng.uniform(0.07, 0.18), rng.choice(leaf), root, (r * math.cos(a) + rng.uniform(-.2, .2), r * math.sin(a) + rng.uniform(-.2, .2), 0), (1, 1, 0.3), seg=8)

    # a low kerb with a gap at each gate
    n = 48
    for i in range(n):
        mid = (i + 0.5) * 360 / n
        if min(abs((mid - g + 180) % 360 - 180) for g in GATES) < 11:
            continue
        a, front = i * TAU / n, max(0.0, -math.sin(math.radians(mid)))
        sector('kerb', R + 0.06, R + 0.74 + rng.uniform(-0.05, 0.07), a, a + TAU / n, -0.45, 0.30 - 0.13 * front + rng.uniform(-0.04, 0.06), rng.choice(stones), root, gap=0.05, bevel=0.09)
    # paths from the gates
    for g in GATES:
        a = math.radians(g)
        d, s = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        for k in range(36 if g == 270 else 14 if g != 90 else 5):
            for j in range(3):
                p = d * (R + 0.45 + k * 0.92) + s * ((j - 1) * 1.16 + rng.uniform(-0.04, 0.04) + (0.2 if k % 2 else -0.2))
                box('flag', 0.84, 1.08, 0.3, rng.choice(stones), root, (p.x, p.y, -0.17 + rng.uniform(-0.015, 0.015)), (0, 0, a), bevel=0.05)
        if g != 90:                                      # a post with a lantern on each side of the gap
            for side in (-1, 1):
                p = d * (R + 0.45) + s * side * 2.35
                h = 0.55 if g == 270 else 1.5
                cone('post', 0.34, 0.28, h + 0.3, bricks[2], root, (p.x, p.y, h / 2), seg=8)
                sphere('ball', 0.30, stones[2], root, (p.x, p.y, h + 0.30), seg=16)
    # grass
    grass = ramp_material('cgrass', 'noise', ((0.3, '#4b6b33'), (0.5, '#5d7f3b'), (0.7, '#779048')), 0, 0.35, 1.0)
    ground('lawn', grass, -0.10)
    for i in range(520):
        x, y = rng.uniform(-22, 22), rng.uniform(-40, 12)
        if math.hypot(x, y) < 10.7 or abs(x) < 2.3 or abs(y) < 2.3:
            continue
        if i % 5:
            for k in range(3):
                far(cone('blade', 0.08, 0, rng.uniform(0.25, 0.5), rng.choice(leaf), root, (x + rng.uniform(-.2, .2), y + rng.uniform(-.2, .2), 0.08), (rng.uniform(-.3, .3), rng.uniform(-.3, .3), 0), seg=4))
        else:
            far(sphere('flower', rng.uniform(0.09, 0.14), rng.choice((cream, red, gold)), root, (x, y, 0.08), (1, 1, 0.6), seg=8))

    # the castle wall behind, with a gatehouse in the middle
    def wall_run(x0, x1, top, y=WALL):
        z, row = -0.2, 0
        while z < top:
            x = x0 - (row % 2) * 0.8
            while x < x1:
                w = rng.uniform(1.4, 2.0)
                a, b = max(x, x0), min(x + w, x1)
                if b - a > 0.2:
                    far(box('brick', b - a - 0.06, 1.0, 0.84, rng.choice(bricks), root, ((a + b) / 2, y + rng.uniform(-0.05, 0.05), z + 0.45), bevel=0.07))
                x += w
            z += 0.9; row += 1
        far(box('core', x1 - x0, 0.6, z + 0.2, mortar, root, ((x0 + x1) / 2, y + 0.4, z / 2 - 0.1)))
        k = x0 + 0.6
        while k < x1 - 0.3:                             # battlements
            far(box('merlon', 0.95, 1.15, 1.0, rng.choice(bricks), root, (k, y, z + 0.45), bevel=0.09))
            k += 1.65
        return z
    for x0, x1 in ((-24, -4.2), (4.2, 24)):
        wall_run(x0, x1, 5.2)
    # gate opening, arch, portcullis pulled up
    far(box('dark', 5.0, 0.2, 6.2, ink, root, (0, WALL + 0.6, 2.9)))
    for k in range(9):
        a = math.pi * k / 8
        far(box('arch', 0.78, 1.4, 0.92, stones[k % 5], root, (2.35 * math.cos(a), WALL - 0.25, 2.6 + 2.0 * math.sin(a)), (0, -a + math.pi / 2, 0), bevel=0.09))
    for side in (-1, 1):
        for k in range(3):
            far(box('jamb', 0.8, 1.4, 0.92, stones[(k + side) % 5], root, (2.38 * side, WALL - 0.25, 0.36 + 0.95 * k), bevel=0.09))
    z = 4.95
    while z < 7.4:
        x = -3.0
        while x < 3.0:
            w = min(rng.uniform(1.3, 1.9), 3.0 - x + 0.01)
            far(box('brick', max(0.2, w - 0.06), 1.0, 0.84, rng.choice(bricks), root, (x + w / 2, WALL, z + 0.4), bevel=0.07)); x += w
        z += 0.9
    for k in range(4):
        far(box('merlon', 0.95, 1.15, 1.0, bricks[k], root, (-2.4 + 1.6 * k, WALL, z + 0.35), bevel=0.09))
    for k in range(7):
        x = -1.5 + 0.5 * k
        far(cone('bar', 0.075, 0.075, 1.3, iron, root, (x, WALL - 0.35, 4.15), seg=8))
        far(cone('spike', 0.0, 0.11, 0.3, iron, root, (x, WALL - 0.35, 3.38), seg=8))
    far(box('cross', 3.6, 0.12, 0.13, iron, root, (0, WALL - 0.36, 3.95)))
    # towers
    def tower(x, y, r, h, m, cap=True):
        rows = int(h / 0.95)
        for j in range(rows):
            k = 12
            for i in range(k):
                a0 = (i + 0.5 * (j % 2)) * TAU / k
                if math.sin(a0 + TAU / k / 2) > 0.55:
                    continue
                o = sector('tb', r - 0.4, r, a0, a0 + TAU / k, j * 0.95 - 0.2, (j + 1) * 0.95 - 0.2, rng.choice(bricks), root, gap=0.03, bevel=0.07)
                o.location = (x, y, 0); far(o)
        far(cone('tcore', r - 0.12, r - 0.12, h, mortar, root, (x, y, h / 2 - 0.2), seg=20))
        far(torus('ledge', r + 0.05, 0.2, stones[1], root, (x, y, h - 0.1), seg=32))
        for i in range(9):
            a = i * TAU / 9
            far(box('merlon', 0.7, 0.55, 0.85, bricks[i % 5], root, (x + r * math.cos(a), y + r * math.sin(a), h + 0.45), (0, 0, a + math.pi / 2), bevel=0.08))
        if cap:
            far(cone('roof', r * 0.98, 0.0, r * 1.9, m, root, (x, y, h + 0.6 + r * 0.95), seg=20, smooth=True))
            far(sphere('knob', 0.2, gold, root, (x, y, h + 0.7 + r * 1.9), seg=12))
        far(box('slit', 0.24, 0.3, 1.0, ink, root, (x, y - r + 0.02, h * 0.62), bevel=0.05))
    for s in (-1, 1):
        tower(4.1 * s, WALL - 0.35, 1.45, 8.4, roof)
        tower(13.6 * s, WALL - 0.4, 1.9, 6.6, roof)
    # banners
    def banner(x, y, top, w, h, m, sign):
        far(cone('rod', 0.06, 0.06, w + 0.4, dwood, root, (x, y, top), (0, math.pi / 2, 0), seg=8))
        far(mesh_obj('banner', [(x - w / 2, y - 0.02, top), (x + w / 2, y - 0.02, top), (x + w / 2, y - 0.08, top - h), (x, y - 0.10, top - h - 0.5), (x - w / 2, y - 0.08, top - h)], [(0, 1, 2, 3, 4)], m, root, False))
        far(box('b1', 0.16 * w, 0.05, h * 0.62, sign, root, (x, y - 0.10, top - h * 0.52)))
        far(box('b2', 0.62 * w, 0.05, 0.16 * w, sign, root, (x, y - 0.11, top - h * 0.42)))
    for x, m, sg in ((-7.2, red, cream), (7.2, red, cream), (-10.2, purple, gold), (10.2, purple, gold), (-17.2, red, cream), (17.2, red, cream)):
        banner(x, WALL - 0.62, 4.9, 1.3, 2.5, m, sg)
    banner(0, WALL - 0.62, 7.2, 1.7, 1.3, purple, gold)
    # torches beside the gate and along the wall
    for x, z in ((-2.0, 0), (2.0, 0), (-8.7, 0), (8.7, 0)):
        if abs(x) < 3:
            continue
        far(box('bracket', 0.16, 0.6, 0.16, iron, root, (x, WALL - 0.75, 2.5)))
        far(cone('cup', 0.14, 0.28, 0.45, iron, root, (x, WALL - 1.05, 2.7), seg=10))
        flame(root, x, WALL - 1.05, 2.95, 0.9, 150)
    for s in (-1, 1):                                    # braziers beside the gatehouse
        x, y = 2.95 * s, 11.35
        cone('bfoot', 0.4, 0.3, 0.9, stones[2], root, (x, y, 0.35), seg=8)
        cone('bowl', 0.26, 0.5, 0.34, iron, root, (x, y, 0.95), seg=12)
        flame(root, x, y, 1.15, 1.05, 130)
    # things standing about, well away from the paths
    def barrel(x, y):
        far(lathe('barrel', [(-0.1, 0.52), (0.45, 0.66), (0.95, 0.66), (1.5, 0.52)], wood, root, 20, close_top=True, loc=(x, y, 0)))
        for zz in (0.25, 1.15):
            far(torus('hoop', 0.635, 0.05, iron, root, (x, y, zz), seg=28))
    def crate(x, y, s, rot, z=0.0):
        far(box('crate', s, s, s, wood, root, (x, y, z + s / 2 - 0.08), (0, 0, rot), bevel=0.06))
        for zz in (0.1, 0.9):
            far(box('slat', s * 1.07, s * 1.07, s * 0.13, dwood, root, (x, y, z + s * zz - 0.08), (0, 0, rot), bevel=0.03))
    def bale(x, y, rot, z=0.45):
        far(box('bale', 1.8, 1.1, 1.0, straw, root, (x, y, z), (0, 0, rot), bevel=0.14))
        for k in (-0.5, 0.5):
            far(box('band', 0.1, 1.15, 1.05, dwood, root, (x + k * math.cos(rot), y + k * math.sin(rot), z), (0, 0, rot), bevel=0.12))
    for x, y in ((-10.6, 9.9), (-9.6, 10.9), (11.6, 8.4), (-13.5, -7.5), (12.6, -12.5)):
        barrel(x, y)
    crate(10.0, 10.6, 1.3, 0.3); crate(11.6, 10.2, 1.1, -0.2); crate(-12.4, -9.0, 1.3, 0.4); crate(-6.6, -14.5, 1.3, 0.2)
    for b in ((-12.4, 6.4, 0.5), (-13.0, 4.6, 0.1), (12.9, 5.2, -0.4), (12.6, -6.2, 0.6), (13.4, -8.0, 0.1), (7.4, -16.0, 0.5), (8.6, -14.4, -0.2)):
        bale(*b)
    for x, y, m in ((-7.6, -11.6, red), (7.6, -11.6, red), (-8.2, -19, purple), (8.2, -20, purple)):       # standards by the road
        far(cone('pole', 0.08, 0.08, 3.4, dwood, root, (x, y, 1.6), seg=8))
        far(sphere('knob', 0.15, gold, root, (x, y, 3.35), seg=12))
        far(mesh_obj('flag', [(x, y - 0.05, 3.1), (x + 1.35, y - 0.1, 2.85), (x + 0.95, y - 0.1, 2.5), (x + 1.35, y - 0.1, 2.1), (x, y - 0.05, 1.9)], [(0, 1, 2, 3, 4)], m, root, False))
    wx, wy = -14.6, -2.9 - 9.5                            # a well
    far(lathe('well', [(-0.1, 1.25), (0.95, 1.2), (1.05, 1.2), (1.05, 0.85), (0.2, 0.85)], stones[1], root, 24, loc=(wx, wy, 0)))
    far(lathe('water', [(0.3, 0.86), (0.31, 0.01)], mat('cwater', '#3d86c0', 0.1, spec=0.9), root, 24, loc=(wx, wy, 0)))
    for i in range(12):                                  # bushes along the foot of the wall
        x = rng.choice((-1, 1)) * rng.uniform(6, 20)
        for k in range(3):
            far(ico('bush', rng.uniform(0.35, 0.65), rng.choice(leaf), root, (x + rng.uniform(-.7, .7), WALL - 1.0 - rng.uniform(0, 0.4), 0.2), (1.2, 1, 0.85), sub=2, smooth=True))
    # late afternoon
    sun(bpy.context.scene, 'key', 2.7, (1.0, 0.84, 0.64), (0.62, 0.42, -0.60), 5)
    sun(bpy.context.scene, 'fill', 0.65, (0.60, 0.70, 1.0), (-0.8, 0.3, -0.4), 40)


def main():
    out = os.path.abspath(sys.argv[1])
    samples = int(sys.argv[2]) if len(sys.argv) > 2 else 24
    threads = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    which = sys.argv[4] if len(sys.argv) > 4 else 'both'
    k = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
    os.makedirs(out, exist_ok=True)
    sc = reset(samples=samples, threads=threads)
    sc.render.resolution_percentage = int(100 * k)
    sc.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.33, 0.33, 0.40, 1)
    courtyard()
    cos = math.cos(ELEV)
    bw, bh, t = int(2 * BG_X * BG_PPU), int((BG_TOP - BG_BOTTOM) * BG_PPU), (BG_TOP + BG_BOTTOM) / 2 / cos
    if which in ('bg', 'both'):
        arenas.shoot(os.path.join(out, 'castle_bg.png'), bw, bh, max(bw, bh) / BG_PPU, t)
    if which in ('arena', 'both'):
        for o in FAR:
            o.visible_camera = False
        arenas.shoot(os.path.join(out, 'castle.png'), W, H, max(W, H) / PPU, TARGET)
    meta = dict(ppu=PPU, w=W, h=H, ox=W / 2, oy=H / 2 + TARGET * cos * PPU,
                bg=dict(ppu=BG_PPU, w=bw, h=bh, ox=bw / 2, oy=bh / 2 + t * cos * BG_PPU))
    with open(os.path.join(out, 'castle.json'), 'w') as f:
        json.dump(meta, f)
    print('DONE courtyard', which, flush=True)


if __name__ == '__main__':
    main()
