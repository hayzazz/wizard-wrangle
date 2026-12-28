"""The arena: a floating stone duelling circle, rendered once from the game camera.
usage: python3 arena.py OUT.png [samples]"""
import sys, os, math, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, noise
from lib import *

V = Vector
TAU = math.tau
R = 9.5
PPU = 62.0
X_HALF = 12.6
UP_TOP, UP_BOTTOM = 10.4, -12.6          # visible range, in screen units above/below the centre
W, H = int(X_HALF * 2 * PPU), int((UP_TOP - UP_BOTTOM) * PPU)
TARGET = (UP_TOP + UP_BOTTOM) / 2 / math.cos(ELEV)


def emis(name, color, strength):
    return mat(name, color, 0.5, emit=color, emit_strength=strength)


def sector(name, r0, r1, a0, a1, z0, z1, material, parent, gap=0.035, bevel=0.06):
    """A bevelled stone tile shaped as a slice of a ring."""
    n = max(3, int((a1 - a0) * r1 / 0.35))
    verts, faces = [], []
    def ring_pts(rr, ang_inset, z):
        g = ang_inset / max(0.4, rr)
        return [V((rr * math.cos(a0 + g + (a1 - a0 - 2 * g) * i / n), rr * math.sin(a0 + g + (a1 - a0 - 2 * g) * i / n), z)) for i in range(n + 1)]
    loops = [(ring_pts(r0 + gap, gap, z0), ring_pts(r1 - gap, gap, z0)),
             (ring_pts(r0 + gap, gap, z1 - bevel), ring_pts(r1 - gap, gap, z1 - bevel)),
             (ring_pts(r0 + gap + bevel, gap + bevel, z1), ring_pts(r1 - gap - bevel, gap + bevel, z1))]
    for inner, outer in loops:
        verts += inner + outer
    m = n + 1
    inner = lambda l, i: l * 2 * m + i
    outer = lambda l, i: l * 2 * m + m + i
    for i in range(n):
        faces.append((inner(2, i), outer(2, i), outer(2, i + 1), inner(2, i + 1)))       # top
        for l in (0, 1):
            faces.append((outer(l, i), outer(l, i + 1), outer(l + 1, i + 1), outer(l + 1, i)))
            faces.append((inner(l, i), inner(l + 1, i), inner(l + 1, i + 1), inner(l, i + 1)))
    for i in (0, n):
        for l in (0, 1):
            q = (inner(l, i), outer(l, i), outer(l + 1, i), inner(l + 1, i))
            faces.append(q if i == 0 else q[::-1])
    return mesh_obj(name, verts, faces, material, parent, False)


def build():
    rng = random.Random(42)
    root = empty('arena')
    stones = [mat(f'stone{i}', c, 0.86, bump=0.55, bump_scale=3.2) for i, c in enumerate(
        ('#6a6585', '#5f5b7c', '#736c8a', '#66638a', '#5a5672'))]
    dark = [mat(f'dstone{i}', c, 0.88, bump=0.6, bump_scale=3.6) for i, c in enumerate(('#4a4466', '#433e5c', '#524a6c'))]
    mortar = mat('mortar', '#2a2440', 0.95)
    gold = mat('agold', '#d9a53e', 0.36, metal=0.7)
    rock = mat('arock', '#3d3150', 0.95, bump=1.0, bump_scale=1.3)
    rock2 = mat('arock2', '#2b2240', 0.95, bump=1.0, bump_scale=1.8)
    moss = mat('moss', '#4f7d4a', 0.95, bump=0.8, bump_scale=9)
    inlay = emis('inlay', '#7d5cff', 1.0)
    crystal = mat('crys', '#b59cff', 0.08, emit='#7d4dff', emit_strength=1.4, spec=1.0)
    blue = emis('startb', '#3d86ff', 0.9)
    red = emis('startr', '#ff3d5a', 0.9)

    # bed under the tiles
    lathe('bed', [(-0.55, R + 0.72), (-0.06, R + 0.72), (-0.05, 0.02)], mortar, root, 128)
    # centre medallion
    lathe('mid', [(-0.06, 1.55), (0.02, 1.52), (0.03, 0.01)], dark[1], root, 64)
    for rr, th, m in ((1.45, 0.05, gold), (0.95, 0.025, inlay), (0.35, 0.035, gold)):
        torus('mring', rr, th, m, root, (0, 0, 0.035), scale=(1, 1, 0.45), seg=96)
    for i in range(8):
        a = i * TAU / 8
        d = V((math.cos(a), math.sin(a), 0)); s = V((-d.y, d.x, 0))
        big = 1.35 if i % 2 == 0 else 1.0
        mesh_obj('ray', [d * 0.33 + s * 0.14 + V((0, 0, 0.045)), d * big + V((0, 0, 0.045)), d * 0.33 - s * 0.14 + V((0, 0, 0.045))],
                 [(0, 1, 2)], gold if i % 2 == 0 else inlay, root, False)
    # rings of flagstones
    for r0, r1, count, mats, off in ((1.56, 3.55, 9, stones, 0.1), (3.55, 5.9, 15, stones, 0.35), (6.04, 8.25, 22, stones, 0.0),
                                     (8.38, R + 0.02, 34, dark, 0.2)):
        a = off
        widths = [rng.uniform(0.75, 1.25) for _ in range(count)]
        total = sum(widths)
        for wdt in widths:
            span = TAU * wdt / total
            sector('tile', r0, r1, a, a + span, -0.2, 0.0 + rng.uniform(-0.018, 0.018), rng.choice(mats), root)
            a += span
    torus('inlay1', 5.97, 0.045, inlay, root, (0, 0, -0.01), scale=(1, 1, 0.3), seg=160)
    torus('inlay2', 8.31, 0.045, gold, root, (0, 0, -0.01), scale=(1, 1, 0.3), seg=160)
    for i in range(36):                              # runes set in the outer channel
        a = i * TAU / 36
        box('rune', 0.07, rng.uniform(0.2, 0.34), 0.03, inlay, root, (7.9 * math.cos(a), 7.9 * math.sin(a), 0.012),
            (0, 0, a + rng.uniform(-0.9, 0.9)))
    # starting circles
    for x, m in ((-6.8, blue), (6.8, red)):
        torus('start', 0.95, 0.04, m, root, (x, 0, 0.02), scale=(1, 1, 0.4))
        torus('start2', 0.72, 0.022, m, root, (x, 0, 0.02), scale=(1, 1, 0.4))
    # cracks and moss
    for i in range(16):
        a, r = rng.uniform(0, TAU), rng.uniform(2.0, 8.8)
        p = V((r * math.cos(a), r * math.sin(a), 0.016))
        pts = [p]
        ang = rng.uniform(0, TAU)
        for k in range(4):
            ang += rng.uniform(-0.8, 0.8)
            p = p + V((math.cos(ang), math.sin(ang), 0)) * rng.uniform(0.2, 0.42)
            pts.append(p)
        tube('crack', pts, [0.008, 0.022, 0.018, 0.012, 0.002], mortar, root, bevel_res=1, res=3, smooth_handles=False)
    for i in range(46):
        a = rng.uniform(0, TAU)
        r = rng.choice((rng.uniform(8.9, 9.6), rng.uniform(9.3, 9.9)))
        for k in range(5):
            sphere('moss', rng.uniform(0.09, 0.22), moss, root, (r * math.cos(a) + rng.uniform(-.25, .25), r * math.sin(a) + rng.uniform(-.25, .25), 0.0),
                   (1, 1, 0.28), seg=8)
    # rim stones
    n = 44
    for i in range(n):
        a = i * TAU / n
        front = max(0.0, -math.sin(a))
        sector('rim', R + 0.02, R + 0.78 + rng.uniform(-0.06, 0.08), a, a + TAU / n, -0.45,
               0.30 - 0.13 * front + rng.uniform(-0.05, 0.07), rng.choice(stones), root, gap=0.05, bevel=0.09)
    # the underside of the floating island
    def rough(r, z, phi):
        n3 = noise.noise(V((math.cos(phi) * 2.6, math.sin(phi) * 2.6, z * 0.8)))
        n4 = noise.noise(V((math.cos(phi) * 7.0, math.sin(phi) * 7.0, z * 2.1)))
        depth = min(1.0, max(0.0, (-z - 0.5) / 1.2))
        return r * (1 + depth * (0.22 * n3 + 0.09 * n4))
    profile = [(-8.2, 0.3), (-7.4, 1.9), (-6.0, 4.4), (-4.8, 6.6), (-3.6, 8.4), (-2.6, 9.4), (-1.6, 10.0), (-0.9, 10.1), (-0.5, R + 0.66)]
    lathe('cliff', profile, rock, root, 160, rough)
    def radius_at(z):
        for (z0, r0), (z1, r1) in zip(profile, profile[1:]):
            if z0 <= z <= z1:
                return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
        return 0.3
    for i in range(110):                              # chunky boulders clinging to the cliff face
        a = rng.uniform(math.pi * 0.95, math.pi * 2.05)
        z = -rng.uniform(0.9, 6.4)
        r = radius_at(z) - 0.1
        ico('boulder', rng.uniform(0.28, 0.75), rock if i % 2 else rock2, root, (r * math.cos(a), r * math.sin(a), z),
            (1, 1, rng.uniform(0.8, 1.9)), (rng.random(), rng.random(), rng.random()), sub=1)
    for i in range(17):                               # glowing crystal veins underneath
        a = math.pi * (1.08 + 0.84 * (i + rng.random() * 0.6) / 17)
        z = -rng.uniform(1.6, 5.2)
        r = radius_at(z) + 0.15
        d = V((math.cos(a), math.sin(a), -0.55)).normalized()
        for k in range(3):
            o = cone('vein', rng.uniform(0.13, 0.25), 0.0, rng.uniform(0.7, 1.5), crystal, root,
                     (r * math.cos(a) + rng.uniform(-.3, .3), r * math.sin(a) + rng.uniform(-.3, .3), z), seg=6)
            o.rotation_mode = 'QUATERNION'
            o.rotation_quaternion = V((0, 0, 1)).rotation_difference((d + V((rng.uniform(-.4, .4), 0, rng.uniform(-.4, .2)))).normalized())
    # pillars with crystals around the back half
    for deg in (28, 62, 118, 152):
        a = math.radians(deg)
        x, y = (R + 1.05) * math.cos(a), (R + 1.05) * math.sin(a)
        base = empty('pillar', (x, y, 0), root)
        ico('foot', 0.72, rock, base, (0, 0, -0.45), (1, 1, 1.1), sub=1)
        cone('shaft', 0.46, 0.36, 1.7, stones[2], base, (0, 0, 0.55), seg=8)
        cone('cap', 0.56, 0.56, 0.24, dark[2], base, (0, 0, 1.5), seg=8)
        torus('pring', 0.44, 0.07, gold, base, (0, 0, 1.32))
        cone('gem_top', 0.27, 0.0, 0.66, crystal, base, (0, 0, 2.28), seg=6)
        cone('gem_bot', 0.0, 0.27, 0.34, crystal, base, (0, 0, 1.79), seg=6)
    for deg in (0, 90, 180):                          # low crystal clusters
        a = math.radians(deg)
        x, y = (R + 0.95) * math.cos(a), (R + 0.95) * math.sin(a)
        for k in range(5):
            o = cone('clump', rng.uniform(0.11, 0.2), 0.0, rng.uniform(0.45, 0.95), crystal, root,
                     (x + rng.uniform(-.35, .35), y + rng.uniform(-.35, .35), 0.25), seg=6)
            o.rotation_euler = (rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.random())
    # drifting rocks
    for x, y, z, s in ((-11.3, 7.4, -0.6, 0.8), (11.4, 6.6, 0.2, 0.6), (-10.9, -8.6, -2.2, 0.95), (10.8, -9.4, -3.0, 0.75),
                       (-9.2, -11.6, -3.6, 0.5), (9.0, -12.2, -4.0, 0.4), (-8.6, 11.0, 0.4, 0.45), (8.0, 11.4, -0.2, 0.55),
                       (0.8, 12.3, 0.9, 0.4)):
        ico('drift', s, rock, root, (x, y, z), (1.2, 1, 0.8), (rng.random(), rng.random(), rng.random()), sub=1)
        ico('drifttop', s * 0.9, moss if rng.random() < 0.5 else stones[1], root, (x, y, z + s * 0.45), (1.2, 1, 0.3), sub=1)
        if s > 0.5:
            cone('dg', 0.13, 0.0, 0.7, crystal, root, (x + 0.2, y, z + s * 0.8 + 0.3), seg=6)


def main():
    out = os.path.abspath(sys.argv[1])
    samples = int(sys.argv[2]) if len(sys.argv) > 2 else 48
    sc = reset(samples=samples, size=W, threads=1)
    sc.render.resolution_x, sc.render.resolution_y = W, H
    camera(sc, max(W, H) / PPU, TARGET, dist=60)
    sun(sc, 'key', 2.6, (1.0, 0.91, 0.82), (0.55, 0.45, -0.66), 6)
    sun(sc, 'fill', 0.7, (0.55, 0.65, 1.0), (-0.8, 0.3, -0.4), 40)
    sun(sc, 'under', 0.8, (0.55, 0.35, 1.0), (-0.2, 0.7, 0.55), 30)
    build()
    render(out)
    up0 = (0 - TARGET) * math.cos(ELEV)
    meta = dict(ppu=PPU, w=W, h=H, ox=W / 2, oy=H / 2 - up0 * PPU)
    with open(os.path.splitext(out)[0] + '.json', 'w') as f:
        json.dump(meta, f)
    print('DONE arena', W, H, flush=True)


if __name__ == '__main__':
    main()
