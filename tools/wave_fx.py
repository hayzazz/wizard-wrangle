"""Effects and upgrade badges for the wave mode, made like the ones in effects.py.
usage: python wave_fx.py OUT [name ...]      (names from FX, or icon_NAME; no names = everything)"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
import effects as E
from effects import *


# ------------------------------------------------------------ things on the field
def gem(root):
    """Experience: a cut crystal, white so that the game can tint it."""
    m = mat('gm', '#f4f8ff', 0.08, emit='#dfe8ff', emit_strength=0.55, spec=1.0)
    g = empty('g', parent=root)
    cone('top', 0.22, 0.0, 0.30, m, g, (0, 0, 0.15), seg=6)
    cone('bot', 0.0, 0.22, 0.30, m, g, (0, 0, -0.15), seg=6)
    sphere('halo', 0.36, glow_mat('gh', '#dfe8ff', 0.8, edge=0.0, power=1.6, peak=0.22), root)

    def up(f):
        g.rotation_euler = (0, 0, f / 6 * TAU / 6)
    return up


def arrow(root):
    cone('shaft', 0.035, 0.035, 1.0, mat('as', '#e9d3a0', 0.7), root, (0, 0.1, 0), (math.radians(90), 0, 0), seg=10)
    cone('tip', 0.10, 0, 0.26, mat('at', '#d6e0ee', 0.3, metal=0.5), root, (0, -0.52, 0), (math.radians(90), 0, 0), seg=6)
    for i in range(3):
        a = i * TAU / 3 + math.pi / 2
        box('f', 0.03, 0.28, 0.13, mat('af', '#d93848', 0.8), root, (0.08 * math.cos(a), 0.50, 0.08 * math.sin(a)), (0, -a + math.pi / 2, 0))
    return lambda f: None


def boulder(root):
    o = ico('b', 0.42, mat('bm', '#8b8794', 0.9, bump=0.7, bump_scale=10), root, sub=2)
    rng = random.Random(3)
    for v in o.data.vertices:
        v.co *= rng.uniform(0.88, 1.08)

    def up(f):
        o.rotation_euler = (f / 6 * TAU, 0.4, 0.3)
    return up


def bomb(root):
    """What the goblin king throws."""
    g = empty('g', parent=root)
    sphere('b', 0.36, mat('bo', '#2a2838', 0.25, metal=0.3, spec=0.8), g, seg=32)
    cone('n', 0.12, 0.11, 0.14, mat('bn', '#565c70', 0.4, metal=0.5), g, (0, 0, 0.38), seg=16)
    tube('fuse', [(0, 0, 0.42), (0.04, 0, 0.55), (0.14, 0, 0.62)], [0.035] * 3, mat('br', '#d3b27a', 0.9), g)
    core, mid, out = flame_mats('b')
    fl = [sphere('s', r, m, g, (0.16, 0, 0.65), seg=14) for r, m in ((0.17, out), (0.11, mid), (0.06, core))]

    def up(f):
        g.rotation_euler = (f / 6 * TAU, 0.35, 0)
        for o in fl:
            o.scale = (1 + 0.25 * (f % 2),) * 3
    return up


def axe(root):
    """The warlord's axe, spinning flat through the air."""
    g = empty('g', parent=root)
    cone('pole', 0.06, 0.06, 1.7, mat('ap', '#80522d', 0.75, bump=0.3), g, (0, 0, 0), (0, math.radians(90), 0), seg=10)
    st, ed, ir = mat('ab', '#76819a', 0.36, metal=0.55), mat('ae', '#d3dcea', 0.28, metal=0.5), mat('ai', '#565c70', 0.42, metal=0.5)
    pts = [(0.03, -0.14), (0.24, -0.24), (0.48, -0.44), (0.62, -0.22), (0.66, 0), (0.62, 0.22), (0.48, 0.44), (0.24, 0.24), (0.03, 0.14)]
    edge = [(0.50, -0.46), (0.68, -0.23), (0.73, 0), (0.68, 0.23), (0.50, 0.46), (0.58, 0)]
    for s in (-1, 1):
        for m, q, d in ((st, pts, 0.10), (ed, edge, 0.06)):
            n = len(q)
            mesh_obj('blade', [(0.62 + z, s * x, h) for h in (-d / 2, d / 2) for x, z in q],
                     [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)], m, g, False)
    cone('collar', 0.11, 0.11, 0.42, ir, g, (0.62, 0, 0), (0, math.radians(90), 0), seg=12)

    def up(f):
        g.rotation_euler = (0, 0, -f / 8 * TAU)
    return up


def fire(root):
    """A patch of burning ground."""
    core, mid, out = flame_mats('g')
    rng = random.Random(8)
    sphere('glow', 1.0, glow_mat('gg', '#ff6a14', 1.0, edge=0.0, power=1.2, peak=0.5), root, scale=(1.05, 1.05, 0.06))
    tongues = []
    for i in range(11):
        a, r = i * 2.4, 0.78 * math.sqrt((i + 0.5) / 11)
        for m, k in ((out, 1.0), (mid, 0.68), (core, 0.36)):
            o = cone('t', 0.27 * k, 0.0, 0.95 * k, m, root, (r * math.cos(a), r * math.sin(a) - 0.05 * (1 - k), 0), seg=12, smooth=True)
            tongues.append((o, k, rng.random(), r))

    def up(f):
        for i, (o, k, ph, r) in enumerate(tongues):
            h = (1.0 - 0.35 * r) * (0.72 + 0.32 * math.sin((f / 6 + ph) * TAU))
            o.scale = (1, 1, h)
            o.location.z = 0.42 * k * h
            o.rotation_euler = (0.12 * math.sin((f / 6 + ph) * TAU), 0.16 * math.cos((f / 6 + ph) * TAU), 0)
    return up


def puff(root):
    """Where a beaten enemy was."""
    m = [mat('p0', '#f6efe2', 0.9, emit='#c9bda8', emit_strength=0.35), mat('p1', '#ddd2c2', 0.9, emit='#a89c8c', emit_strength=0.3)]
    rng = random.Random(9)
    balls = []
    for i in range(13):
        a = i * 2.4
        d = V((math.cos(a), math.sin(a), rng.uniform(-0.1, 0.9))).normalized()
        balls.append((sphere('b', 0.34, m[i % 2], root, seg=18), d, rng.uniform(0.7, 1.15)))
    stars = [(star('s', 0.13, 0.055, 0.05, emis('ps', '#ffe27a', 1.5), root), V((math.cos(i * TAU / 6), -0.3, 0.5 + 0.7 * math.sin(i * TAU / 6)))) for i in range(6)]

    def up(f):
        t = (f + 0.6) / 8
        e = 1 - (1 - t) ** 2.2
        for o, d, s in balls:
            o.location = d * 0.75 * e * s + V((0, 0, 0.5 + 0.5 * t))
            o.scale = (max(0.001, s * (0.55 + 0.75 * e) * (1 - max(0, t - 0.35) / 0.65) ** 0.8),) * 3
        for o, d in stars:
            o.location = V((0, 0, 0.55)) + d * (0.3 + 1.0 * e)
            o.rotation_euler = (0, t * 4, 0)
            o.scale = (max(0.001, 1 - t),) * 3
    return up


def slam(root):
    """The shock ring of a king's sceptre: dust, cracks and light."""
    gold, pale = emis('sg', '#ffcf4a', 1.6), emis('sp', '#fff3c4', 1.7)
    dust = mat('sd', '#d9c9a6', 0.95, emit='#a08a60', emit_strength=0.3)
    r1, r2 = ring('a', 1.0, 0.05, gold, root), ring('b', 1.0, 0.03, pale, root)
    rng = random.Random(10)
    d = [(sphere('d', 0.17, dust, root, seg=12), i * TAU / 22, rng.uniform(0.7, 1.3)) for i in range(22)]

    def up(f):
        t = (f + 0.5) / 8
        e = 1 - (1 - t) ** 1.8
        r1.scale = (1.0 * e, 1.0 * e, max(0.02, 1 - t)); r2.scale = (0.80 * e, 0.80 * e, max(0.02, 1 - t))
        for o, a, s in d:
            o.location = (math.cos(a) * e * 0.98, math.sin(a) * e * 0.98, 0.10 + 0.16 * math.sin(t * math.pi))
            o.scale = (max(0.001, 0.75 * s * math.sin(min(1, t * 1.15) * math.pi) + 0.05),) * 3
    return up


def orbstar(root):
    """The star that circles the player."""
    g = empty('g', parent=root)
    star('s', 0.40, 0.18, 0.16, mat('os', '#ffe04a', 0.22, emit='#ffc400', emit_strength=0.65), g, points=5)
    star('i', 0.21, 0.10, 0.22, emis('oi', '#fff8d8', 1.5), g, points=5)
    sphere('h', 0.55, glow_mat('oh', '#c79bff', 1.1, edge=0.0, power=1.4, peak=0.45), root)

    def up(f):
        g.rotation_euler = (math.radians(-40), 0, 0)
        g.rotation_euler = (math.radians(-40), f / 6 * TAU / 5, 0)
    return up


def nova(root):
    vio, pale = emis('nv', '#a875ff', 1.8), emis('np', '#f0e2ff', 1.9)
    glow = glow_mat('ng', '#8a4cff', 0.9, edge=0.0, power=1.3, peak=0.35)
    r1, r2 = ring('a', 1.0, 0.045, vio, root), ring('b', 1.0, 0.025, pale, root)
    d = sphere('d', 1.0, glow, root)
    st = [(star('s', 0.10, 0.045, 0.05, pale, root), i * TAU / 10) for i in range(10)]

    def up(f):
        t = (f + 0.6) / 7
        e = 1 - (1 - t) ** 2
        r1.scale = (e, e, max(0.03, 1 - t)); r2.scale = (0.86 * e, 0.86 * e, max(0.03, 1 - t))
        d.scale = (e, e, 0.05)
        for o, a in st:
            a += t
            o.location = (0.93 * e * math.cos(a), 0.93 * e * math.sin(a), 0.1)
            o.rotation_euler = (math.radians(-45), t * 5, 0)
            o.scale = (max(0.001, 1.3 * (1 - t) + 0.1),) * 3
    return up


WFX = {
    'gem': (56, 56, 56, 6, 1, gem, {}), 'arrow': (80, 80, 48, 1, 16, arrow, {}), 'boulder': (64, 64, 46, 6, 1, boulder, {}),
    'bomb': (88, 88, 46, 6, 1, bomb, {}), 'axe': (184, 144, 50, 8, 1, axe, {}),
    'fire': (120, 128, 42, 6, 1, fire, {'target': 0.4}), 'puff': (144, 144, 38, 8, 1, puff, {'target': 0.7}),
    'slam': (160, 128, 64, 8, 1, slam, {'target': 0.1}), 'orbstar': (72, 72, 54, 6, 1, orbstar, {}), 'nova': (144, 112, 60, 7, 1, nova, {}),
}


# ------------------------------------------------------------ badges (seen head on: x right, z up, -y towards you)
def flat(root, m, pts, y=-0.25, depth=0.16):
    n = len(pts)
    verts = [(x, yy, z) for yy in (y - depth, y) for x, z in pts]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    return mesh_obj('flat', verts, faces, m, root, False)


def up_arrow(root, x, z, s, m=None):
    flat(root, m or emis('ua', '#8dff9a', 1.0), [(x, z + 0.30 * s), (x + 0.26 * s, z), (x + 0.10 * s, z), (x + 0.10 * s, z - 0.28 * s), (x - 0.10 * s, z - 0.28 * s), (x - 0.10 * s, z), (x - 0.26 * s, z)], -0.75, 0.1)


GOLD = lambda: mat('bg_', '#ffc247', 0.3, metal=0.7)
WHITE = lambda: emis('bw', '#fffaf0', 1.0)
FLAME = [(0, 0.66), (0.20, 0.30), (0.34, 0.40), (0.44, -0.10), (0.30, -0.46), (0, -0.60), (-0.30, -0.46), (-0.44, -0.10), (-0.32, 0.18), (-0.18, 0.06)]


def flame_shape(root, k=1.0, x=0.0, z=0.0, y=-0.2):
    for m, s, dz, dy in ((emis('f1', '#ff6a14', 1.1), 1.0, 0, 0), (emis('f2', '#ffb01f', 1.3), 0.68, -0.13, -0.1), (emis('f3', '#fff3b0', 1.5), 0.36, -0.24, -0.2)):
        flat(root, m, [(x + px * k * s, z + (pz * s + dz) * k) for px, pz in FLAME], y + dy, 0.1)


def drop_heart(root, k=1.0, x=0.0, z=0.0, color='#ff2d55'):
    e = empty('hh', (x, -0.3, z), root); e.scale = (k,) * 3
    pts = [(0.62 * math.sin(a) ** 3 * 1.0, (0.50 * math.cos(a) - 0.19 * math.cos(2 * a) - 0.075 * math.cos(3 * a) - 0.04 * math.cos(4 * a))) for a in [i * TAU / 40 for i in range(40)]]
    n = len(pts)
    mesh_obj('heart', [(x_, 0, z_) for x_, z_ in pts] + [(0, -0.26, 0.05)], [(i, (i + 1) % n, n) for i in range(n)], mat('h_' + color, color, 0.25, emit=color, emit_strength=0.35, spec=0.8), e)
    sphere('gl', 0.07, WHITE(), e, (-0.26, -0.24, 0.24), (1.4, 0.5, 0.8), rot=(0, 0.6, 0))


def i_boots(r):
    icon_backdrop(r, '#0f4a34', '#2fc98a')
    lea = mat('bl', '#a5602c', 0.5, bump=0.2)
    e = empty('b', (0.10, -0.3, 0.02), r)
    cone('leg', 0.23, 0.27, 0.56, lea, e, (-0.12, 0, 0.20), seg=24, smooth=True)
    sphere('foot', 1.0, lea, e, (0.06, 0, -0.24), (0.42, 0.22, 0.21))
    tube('toe', [(0.36, 0, -0.26), (0.56, 0, -0.16), (0.56, 0, 0.04), (0.44, 0, 0.06)], [0.13, 0.08, 0.04, 0.02], lea, e)
    torus('cuff', 0.27, 0.075, GOLD(), e, (-0.12, 0, 0.48))
    for k in range(3):
        tube('wing', [(-0.30, -0.12, 0.05 + 0.12 * k), (-0.56, -0.14, 0.14 + 0.15 * k), (-0.78 + 0.05 * k, -0.14, 0.30 + 0.16 * k)], [0.05, 0.095, 0.01], WHITE(), e)


def i_haste(r):
    icon_backdrop(r, '#123a5a', '#3fa8e8')
    g = GOLD()
    for s in (-1, 1):
        cone('cap', 0.44, 0.44, 0.12, g, r, (0, -0.3, 0.55 * s), seg=28)
        cone('glass', 0.36 if s < 0 else 0.05, 0.05 if s < 0 else 0.36, 0.50, mat('hg', '#d8f2ff', 0.05, emit='#9fdcff', emit_strength=0.35, spec=1, alpha=0.55), r, (0, -0.3, 0.25 * s), seg=28, smooth=True)
        tube('leg', [(0.40 * s, -0.35, 0.5), (0.40 * s, -0.35, -0.5)], [0.045] * 2, g, r)
    sand = emis('sa', '#ffd24a', 1.0)
    cone('s1', 0.29, 0.03, 0.26, sand, r, (0, -0.34, -0.34), seg=24, smooth=True)
    cone('s2', 0.03, 0.22, 0.24, sand, r, (0, -0.34, 0.14), seg=24, smooth=True)


def i_power(r):
    icon_backdrop(r, '#3a1470', '#a45cff')
    tube('wand', [(-0.50, -0.3, -0.52), (0.10, -0.3, 0.10)], [0.075, 0.055], mat('wd', '#7a4a24', 0.6), r)
    for x in (-0.44, -0.10):
        torus('b', 0.085, 0.03, GOLD(), r, (x, -0.3, x - 0.02), (0, math.radians(45), 0), seg=16)
    s = star('s', 0.42, 0.18, 0.18, mat('ps', '#ffe04a', 0.25, emit='#ffc400', emit_strength=0.7), r, (0.24, -0.4, 0.26)); s.rotation_euler = (0, 0.25, 0)
    for x, z, k in ((-0.42, 0.40, 0.12), (0.56, -0.28, 0.10), (-0.10, 0.62, 0.08)):
        star('t', k, k * 0.4, 0.05, WHITE(), r, (x, -0.4, z), points=4)


def i_vital(r):
    icon_backdrop(r, '#5a0c24', '#ff5a7a')
    drop_heart(r, 0.95, -0.02, 0.0)
    up_arrow(r, 0.46, -0.36, 1.0)


def i_magnet(r):
    icon_backdrop(r, '#143a6a', '#4f9dff')
    red, st = mat('mr', '#e8364a', 0.35), mat('ms', '#e4ebf5', 0.3, metal=0.4)
    e = empty('m', (0, -0.3, 0.14), r); e.rotation_euler = (0, math.radians(180), 0)
    tube('u', [(0.36, 0, 0.32), (0.36, 0, 0.0), (0.0, 0, -0.36), (-0.36, 0, 0.0), (-0.36, 0, 0.32)], [0.15] * 5, red, e, bevel_res=5)
    for s in (-1, 1):
        cone('t', 0.155, 0.155, 0.22, st, e, (0.36 * s, 0, 0.42), seg=20)
    g = mat('mg', '#7de0ff', 0.1, emit='#3fc4ff', emit_strength=0.6)
    for x, z in ((0, -0.56), (-0.30, -0.70), (0.30, -0.70)):
        ico('g', 0.11, g, r, (x, -0.4, z), (0.8, 1, 1.25), sub=1)


def i_ward(r):
    icon_backdrop(r, '#26304a', '#8ea6d8')
    pts = [(-0.50, 0.46), (0, 0.58), (0.50, 0.46), (0.48, 0.0), (0.28, -0.40), (0, -0.64), (-0.28, -0.40), (-0.48, 0.0)]
    flat(r, GOLD(), [(x * 1.12, z * 1.10) for x, z in pts], -0.1, 0.1)
    n = len(pts)
    mesh_obj('sh', [(x, -0.22, z) for x, z in pts] + [(0, -0.42, 0)], [(i, (i + 1) % n, n) for i in range(n)], mat('wb', '#3f78e8', 0.35), r, False)
    star('s', 0.28, 0.12, 0.10, mat('ws', '#ffe04a', 0.25, emit='#ffc400', emit_strength=0.6), r, (0, -0.48, 0.04))


def i_boltdmg(r):
    icon_backdrop(r, '#6a1604', '#ff7a2a')
    flame_shape(r, 0.98, -0.08, 0.0)
    up_arrow(r, 0.48, -0.30, 1.0, emis('ua2', '#fff3b0', 1.2))


def i_boltrate(r):
    icon_backdrop(r, '#6a2a04', '#ff9a2a')
    for i, (x, z) in enumerate(((-0.34, -0.34), (0.02, 0.02), (0.38, 0.38))):
        e = empty('e', (x, -0.1 * i, z), r); e.rotation_euler = (0, math.radians(45), 0)
        flame_shape(e, 0.52)


def i_pierce(r):
    icon_backdrop(r, '#5a1a10', '#ff5a3a')
    tgt = mat('pt', '#f0e2bf', 0.6)
    for x in (-0.18, 0.20):
        cone('t', 0.40, 0.40, 0.07, tgt, r, (x, -0.3, 0), (math.radians(90), 0, math.radians(52)), seg=28)
        cone('t2', 0.22, 0.22, 0.09, mat('pr', '#c42636', 0.6), r, (x, -0.31, 0), (math.radians(90), 0, math.radians(52)), seg=28)
    tube('sh', [(-0.72, -0.6, 0), (0.50, -0.6, 0)], [0.03, 0.075], emis('pf', '#ffb01f', 1.4), r)
    cone('tip', 0.17, 0, 0.34, emis('pf', '#ffb01f', 1.4), r, (0.62, -0.6, 0), (0, math.radians(90), 0), seg=12)


def i_mend(r):
    icon_backdrop(r, '#0a3560', '#3fbcff')
    shard = mat('mi', '#d2f2ff', 0.08, emit='#3f9dff', emit_strength=0.5, spec=1)
    ico('c', 0.50, shard, r, (-0.08, -0.25, 0.04), (0.92, 0.6, 1.15), sub=1)
    g = emis('mp', '#7dff9a', 1.1)
    box('h', 0.46, 0.1, 0.16, g, r, (0.32, -0.75, -0.30), bevel=0.03); box('v', 0.16, 0.1, 0.46, g, r, (0.32, -0.76, -0.30), bevel=0.03)


def i_frost(r):
    icon_backdrop(r, '#0c2c5c', '#5fc8ff')
    f = flake('f', 0.44, emis('fw', '#eefaff', 1.2), r); f.rotation_euler = (math.radians(90), 0, 0); f.location = (0, -0.3, 0)
    for rr, w in ((0.60, 0.035), (0.78, 0.022)):
        torus('r', rr, w, emis('fr', '#a8e6ff', 1.2), r, (0, -0.3, 0), (math.radians(90), 0, 0))


def i_static(r):
    icon_backdrop(r, '#5a4200', '#ffd23a')
    b = bolt_shape(r, mat('zb', '#fff06a', 0.25, emit='#ffd21f', emit_strength=0.8), BOLT, 0.2, (0, -0.25, 0), 0.9); b.rotation_euler = (0, 0.15, 0)
    rng = random.Random(6)
    for a, c in (((-0.75, -0.5, 0.35), (-0.18, -0.5, 0.0)), ((0.75, -0.5, -0.30), (0.2, -0.5, 0.05)), ((0.62, -0.5, 0.52), (0.2, -0.5, 0.2))):
        o = zigzag('z', 5, emis('zz', '#e2c8ff', 1.6), r); set_tube(o, jagged(a, c, 5, 0.10, rng), [0.035] * 5)


def i_nova(r):
    icon_backdrop(r, '#34106a', '#9a5cff')
    for rr, w, m in ((0.34, 0.05, emis('n1', '#ffffff', 1.2)), (0.56, 0.045, emis('n2', '#d9b8ff', 1.3)), (0.76, 0.035, emis('n3', '#a875ff', 1.4))):
        torus('r', rr, w, m, r, (0, -0.3, 0), (math.radians(90), 0, 0))
    star('s', 0.24, 0.10, 0.1, mat('ns', '#ffe04a', 0.25, emit='#ffc400', emit_strength=0.7), r, (0, -0.45, 0))


def i_volley(r):
    icon_backdrop(r, '#7a1e04', '#ff8a3a')
    for i in range(6):
        a = i * TAU / 6
        e = empty('e', (0.46 * math.sin(a), -0.1, 0.46 * math.cos(a)), r); e.rotation_euler = (0, a, 0)
        flame_shape(e, 0.36)
    sphere('c', 0.17, WHITE(), r, (0, -0.35, 0))


def i_echo(r):
    icon_backdrop(r, '#0c4a50', '#3fd8d8')
    m = emis('em', '#e6ffff', 1.1)
    for k in range(2):
        pts = [(0.48 * math.cos(math.pi * k + a), -0.35, 0.48 * math.sin(math.pi * k + a)) for a in [0.25 + i * 0.36 for i in range(7)]]
        tube('arc', pts, [0.085] * 7, m, r, smooth_handles=True)
        a = math.pi * k + 0.25 + 6 * 0.36 + 0.28
        c = cone('h', 0.21, 0, 0.32, m, r, (0.48 * math.cos(a), -0.35, 0.48 * math.sin(a)), seg=16)
        c.rotation_euler = (0, -a, 0)
    star('s', 0.20, 0.08, 0.1, mat('es', '#ffe04a', 0.25, emit='#ffc400', emit_strength=0.7), r, (0, -0.4, 0))


def i_leech(r):
    icon_backdrop(r, '#5a0c3a', '#ff5ab4')
    tube('wand', [(-0.56, -0.3, -0.56), (-0.02, -0.3, -0.02)], [0.075, 0.055], mat('wd', '#7a4a24', 0.6), r)
    drop_heart(r, 0.62, 0.20, 0.22)
    for x, z in ((-0.34, 0.36), (0.52, -0.34)):
        g = emis('lp', '#7dff9a', 1.1)
        box('h', 0.26, 0.08, 0.09, g, r, (x, -0.5, z), bevel=0.02); box('v', 0.09, 0.08, 0.26, g, r, (x, -0.51, z), bevel=0.02)


def i_stars(r):
    icon_backdrop(r, '#1c1a5c', '#6a6cff')
    t = torus('o', 0.60, 0.028, emis('ro', '#c8b8ff', 1.2), r, (0, -0.2, 0), (math.radians(90), 0, 0))
    sphere('c', 0.20, mat('rc', '#4f7dff', 0.4, emit='#2f5de0', emit_strength=0.4), r, (0, -0.35, 0))
    for i in range(3):
        a = i * TAU / 3 + 0.5
        s = star('s', 0.27, 0.12, 0.12, mat('rs', '#ffe04a', 0.25, emit='#ffc400', emit_strength=0.7), r, (0.60 * math.cos(a), -0.45, 0.60 * math.sin(a))); s.rotation_euler = (0, a, 0)


def i_laser(r):
    icon_backdrop(r, '#4a0a44', '#ff4fc8')
    for w, m, y in ((0.17, emis('l1', '#ff5ad0', 1.2), -0.3), (0.075, emis('l2', '#ffffff', 1.5), -0.5)):
        tube('l', [(-0.36, y, -0.36), (0.68, y, 0.68)], [w, w], m, r)
    ico('e', 0.32, mat('le', '#ffd0f4', 0.1, emit='#ff4fc8', emit_strength=0.7, spec=1), r, (-0.36, -0.55, -0.36), sub=1)
    for a in (0.2, 1.4, 2.7, 3.9, 5.2):
        tube('ray', [(-0.36 + 0.34 * math.cos(a), -0.5, -0.36 + 0.34 * math.sin(a)), (-0.36 + 0.52 * math.cos(a), -0.5, -0.36 + 0.52 * math.sin(a))], [0.04, 0.008], WHITE(), r)


def i_meteors(r):
    icon_backdrop(r, '#3a0c08', '#e0481a')
    rng = random.Random(3)
    for x, z, k in ((0.16, -0.16, 0.30), (-0.40, 0.30, 0.18), (0.46, 0.42, 0.14)):
        o = ico('m', k, mat('mm', '#5a3a34', 0.9, emit='#ff4a0d', emit_strength=0.12), r, (x, -0.45, z), sub=2)
        for v in o.data.vertices:
            v.co *= rng.uniform(0.9, 1.1)
        for m, w, l in ((emis('t1', '#ff6a14', 1.1), 0.95, 2.9), (emis('t2', '#ffd24a', 1.3), 0.55, 2.2)):
            tube('t', [(x, -0.3 if w > 0.9 else -0.36, z), (x - 0.0 + k * l * 0.5, -0.3 if w > 0.9 else -0.36, z + k * l * 0.6)], [k * w, 0.01], m, r)


def i_crit(r):
    icon_backdrop(r, '#0f4a1c', '#4fd860')
    g = mat('cg', '#3fc452', 0.45, emit='#1f8a30', emit_strength=0.25)
    for i in range(4):
        a = i * TAU / 4 + TAU / 8
        for s in (-0.30, 0.30):
            sphere('l', 0.215, g, r, (0.40 * math.cos(a + s), -0.35, 0.40 * math.sin(a + s) + 0.06), (1, 0.45, 1))
        sphere('l', 0.17, g, r, (0.22 * math.cos(a), -0.35, 0.22 * math.sin(a) + 0.06), (1, 0.45, 1))
    tube('st', [(0, -0.3, 0), (0.06, -0.3, -0.42), (0.24, -0.3, -0.70)], [0.05, 0.055, 0.03], g, r)


def i_phoenix(r):
    icon_backdrop(r, '#7a2a04', '#ffb03a')
    red, gold = emis('p1', '#ff5a1c', 1.0), emis('p2', '#ffd24a', 1.2)
    for s in (-1, 1):
        for k in range(5):
            a = 0.10 + 0.32 * k
            tube('f', [(0.10 * s, -0.3, -0.04), (0.45 * s * math.cos(a), -0.35, 0.02 + 0.42 * math.sin(a)), (0.80 * s * math.cos(a), -0.3, 0.06 + 0.72 * math.sin(a))], [0.08, 0.10, 0.006], red if k % 2 else gold, r)
    sphere('body', 0.20, red, r, (0, -0.45, -0.10), (1, 0.7, 1.5))
    sphere('head', 0.14, gold, r, (0, -0.55, 0.24))
    cone('beak', 0.05, 0, 0.14, WHITE(), r, (0.12, -0.6, 0.23), (0, math.radians(95), 0), seg=8)
    for x in (-0.16, 0, 0.16):
        tube('tail', [(0, -0.35, -0.3), (x, -0.35, -0.52), (x * 1.8, -0.35, -0.74)], [0.07, 0.06, 0.005], gold, r)


def i_fork(r):
    icon_backdrop(r, '#7a1a1a', '#ff6a5a')
    tube('stem', [(-0.62, -0.25, 0), (-0.18, -0.25, 0)], [0.03, 0.06], emis('kf', '#ffb01f', 1.3), r)
    for a in (-34, 0, 34):
        t = math.radians(a)
        e = empty('e', (-0.14 + 0.52 * math.cos(t), -0.15, 0.62 * math.sin(t)), r); e.rotation_euler = (0, math.radians(90) - t, 0)
        flame_shape(e, 0.46)


def i_storm(r):
    icon_backdrop(r, '#16204a', '#5a7cff')
    f = flake('f', 0.34, emis('fw', '#eefaff', 1.2), r); f.rotation_euler = (math.radians(90), 0, 0); f.location = (-0.32, -0.3, -0.28)
    flame_shape(r, 0.48, 0.36, -0.26)
    bolt_shape(r, mat('zb', '#fff06a', 0.25, emit='#ffd21f', emit_strength=0.8), BOLT, 0.2, (0.02, -0.4, 0.34), 0.48)


WICONS = {k[2:]: v for k, v in list(globals().items()) if k.startswith('i_')}


def main():
    E.OUT = os.path.abspath(sys.argv[1])
    os.makedirs(E.OUT, exist_ok=True)
    only = sys.argv[2:]
    for name, (w, h, ppu, frames, dirs, build, extra) in WFX.items():
        if not only or name in only:
            E.run(name, w, h, ppu, frames, dirs, build, target=extra.get('target', 0.0), samples=16)
    for name, build in WICONS.items():
        if only and 'icons' not in only and 'icon_' + name not in only:
            continue
        E.setup(160, 160, 160 / 2.16, 0.0, 20, elev=0.0)
        build(empty('fxroot'))
        render(f'{E.OUT}/icon_{name}.png')
    print('DONE wave fx', flush=True)


if __name__ == '__main__':
    main()
