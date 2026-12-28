"""The other settings: lava pit, castle dungeon and training yard, plus the training dummy.
usage: python arenas.py lava|dungeon|training|dummy OUTDIR [samples] [threads]

Each setting is one scene rendered twice: NAME.png is the round arena alone (sharp, see-through around it) and
NAME_bg.png is the whole surroundings at a lower resolution. Both use the same camera angle, so they line up."""
import sys, os, math, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector, noise
from lib import *
from arena import sector, emis, R, PPU, W, H, TARGET

V = Vector
TAU = math.tau
BG_PPU, BG_X, BG_TOP, BG_BOTTOM = 36.0, 21.0, 20.0, -27.0       # what the wide picture covers, in screen units
FAR = []                                                         # objects only the wide picture shows


def far(*obs):
    FAR.extend(obs)
    return obs[0]


# ---------------------------------------------------------------- shared pieces
def rings(rng, root, stones, dark, mortar, trim1, trim2):
    lathe('bed', [(-0.55, R + 0.72), (-0.06, R + 0.72), (-0.05, 0.02)], mortar, root, 128)
    for r0, r1, count, mats, off in ((1.56, 3.55, 9, stones, 0.1), (3.55, 5.9, 15, stones, 0.35), (6.04, 8.25, 22, stones, 0.0),
                                     (8.38, R + 0.02, 34, dark, 0.2)):
        a, widths = off, [rng.uniform(0.75, 1.25) for _ in range(count)]
        for w in widths:
            span = TAU * w / sum(widths)
            sector('tile', r0, r1, a, a + span, -0.2, rng.uniform(-0.018, 0.018), rng.choice(mats), root)
            a += span
    torus('trim1', 5.97, 0.05, trim1, root, (0, 0, -0.01), scale=(1, 1, 0.3), seg=160)
    torus('trim2', 8.31, 0.05, trim2, root, (0, 0, -0.01), scale=(1, 1, 0.3), seg=160)


def rim(rng, root, mats, n=44):
    for i in range(n):
        a = i * TAU / n
        front = max(0.0, -math.sin(a))
        sector('rim', R + 0.02, R + 0.78 + rng.uniform(-0.06, 0.08), a, a + TAU / n, -0.45,
               0.30 - 0.13 * front + rng.uniform(-0.05, 0.07), rng.choice(mats), root, gap=0.05, bevel=0.09)


def starts(root):
    for x, m in ((-6.8, emis('startb', '#3d86ff', 0.9)), (6.8, emis('startr', '#ff3d5a', 0.9))):
        torus('start', 0.95, 0.04, m, root, (x, 0, 0.03), scale=(1, 1, 0.4))
        torus('start2', 0.72, 0.022, m, root, (x, 0, 0.03), scale=(1, 1, 0.4))


def wander(rng, p, n, step, turn=0.8):
    ang, pts = rng.uniform(0, TAU), [V(p)]
    for _ in range(n):
        ang += rng.uniform(-turn, turn)
        pts.append(pts[-1] + V((math.cos(ang), math.sin(ang), 0)) * rng.uniform(*step))
    return pts


def point(name, loc, energy, color, size=0.5):
    l = bpy.data.lights.new(name, 'POINT'); l.energy = energy; l.color = color; l.shadow_soft_size = size
    o = bpy.data.objects.new(name, l); o.location = loc
    return link(o)


def flame(root, x, y, z, s=1.0, energy=250):
    outer, core = emis('flame_o', '#ff7a1c', 1.5), emis('flame_c', '#ffd75a', 1.9)
    for m, k, dy in ((outer, 1.0, 0), (core, 0.55, -0.22)):
        sphere('flame', 0.3 * k * s, m, root, (x, y + dy * s, z + 0.12 * s), (1, 1, 1.1), seg=14)
        cone('flame', 0.27 * k * s, 0, 0.8 * k * s, m, root, (x, y + dy * s, z + 0.52 * k * s), seg=14, smooth=True)
    point('torch', (x, y - 0.7, z + 0.6), energy, (1.0, 0.55, 0.22))


def ground(name, material, z):
    return far(mesh_obj(name, [(-60, -60, z), (60, -60, z), (60, 40, z), (-60, 40, z)], [(0, 1, 2, 3)], material, None, False))


def ramp_material(name, texture, stops, strength, scale, distort=0.0, rough=0.9):
    """Emission or plain colour from a noise or crack pattern in world space."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    src = geo.outputs['Position']
    if distort:
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 0.45; n.inputs['Detail'].default_value = 3
        nt.links.new(src, n.inputs['Vector'])
        mix = nt.nodes.new('ShaderNodeVectorMath'); mix.operation = 'MULTIPLY_ADD'
        nt.links.new(n.outputs['Color'], mix.inputs[0]); mix.inputs[1].default_value = (distort,) * 3
        nt.links.new(src, mix.inputs[2]); src = mix.outputs[0]
    if texture == 'cracks':
        t = nt.nodes.new('ShaderNodeTexVoronoi'); t.feature = 'DISTANCE_TO_EDGE'; out = t.outputs['Distance']
    else:
        t = nt.nodes.new('ShaderNodeTexNoise'); t.inputs['Detail'].default_value = 5; out = t.outputs['Fac']
    t.inputs['Scale'].default_value = scale
    nt.links.new(src, t.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    el = ramp.color_ramp.elements
    while len(el) < len(stops):
        el.new(0.5)
    for e, (pos, c) in zip(el, stops):
        e.position = pos; e.color = (*lin(c), 1)
    nt.links.new(out, ramp.inputs['Fac'])
    b.inputs['Roughness'].default_value = rough
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    if strength:
        nt.links.new(ramp.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = strength
    return m


# ---------------------------------------------------------------- lava pit
def lava():
    rng, root = random.Random(7), empty('lava')
    stones = [mat(f'ls{i}', c, 0.88, bump=0.6, bump_scale=3.2) for i, c in enumerate(('#76605f', '#6b5557', '#826a68', '#614f54', '#785f5a'))]
    dark = [mat(f'ld{i}', c, 0.9, bump=0.7, bump_scale=3.6) for i, c in enumerate(('#3b2c31', '#33262b', '#443237'))]
    mortar = mat('lm', '#1d1215', 0.95)
    rock = mat('lr', '#3a2529', 0.95, bump=1.0, bump_scale=1.4)
    rock2 = mat('lr2', '#2a1a20', 0.95, bump=1.0, bump_scale=1.8)
    iron = mat('liron', '#35302f', 0.45, metal=0.8)
    hot, gold = emis('lhot', '#ff5a14', 1.5), mat('lgold', '#b9772c', 0.4, metal=0.7)
    rings(rng, root, stones, dark, mortar, hot, gold)
    starts(root)
    # medallion: a flame
    lathe('mid', [(-0.06, 1.55), (0.02, 1.52), (0.03, 0.01)], dark[1], root, 64)
    torus('mring', 1.45, 0.05, gold, root, (0, 0, 0.035), scale=(1, 1, 0.45), seg=96)
    torus('mring', 0.42, 0.04, hot, root, (0, 0, 0.035), scale=(1, 1, 0.45), seg=64)
    for i in range(10):
        a = i * TAU / 10
        d, s = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        big = 1.32 if i % 2 == 0 else 0.95
        z = V((0, 0, 0.045))
        mesh_obj('ray', [d * 0.5 + s * 0.17 + z, d * big + s * 0.12 + z, d * 0.5 - s * 0.17 + z], [(0, 1, 2)], hot if i % 2 == 0 else gold, root, False)
    # glowing cracks
    for i in range(20):
        a, r = rng.uniform(0, TAU), rng.uniform(2.4, 9.0)
        pts = [p for p in wander(rng, (r * math.cos(a), r * math.sin(a), 0.012), 5, (0.22, 0.5)) if p.length < 9.3]
        if len(pts) > 2:
            tube('crack', pts, [0.012] + [rng.uniform(0.02, 0.045) for _ in pts[2:]] + [0.004], hot if i % 3 else mortar, root,
                 bevel_res=1, res=3, smooth_handles=False)
    rim(rng, root, stones)
    # the plinth going down into the lava
    def rough(r, z, phi):
        return r * (1.05 + 0.06 * noise.noise(V((math.cos(phi) * 5, math.sin(phi) * 5, z * 0.9))))
    lathe('plinth', [(-3.2, 11.4), (-2.2, 10.8), (-1.2, 10.3), (-0.3, R + 0.3)], rock, root, 160, rough)
    for i in range(90):
        a = rng.uniform(math.pi * 0.95, math.pi * 2.05)
        z = -rng.uniform(0.8, 2.3)
        r = 10.35 - z * 0.25
        ico('boulder', rng.uniform(0.25, 0.6), rock if i % 2 else rock2, root, (r * math.cos(a), r * math.sin(a), z), (1, 1, rng.uniform(0.8, 1.5)),
            (rng.random(), rng.random(), rng.random()), sub=1)
    # braziers round the back
    for deg in (30, 64, 116, 150):
        a = math.radians(deg)
        x, y = (R + 1.05) * math.cos(a), (R + 1.05) * math.sin(a)
        ico('foot', 0.8, rock, root, (x, y, -0.6), (1, 1, 1.3), sub=1)
        cone('shaft', 0.44, 0.3, 1.5, stones[2], root, (x, y, 0.55), seg=8)
        cone('bowl', 0.34, 0.66, 0.42, iron, root, (x, y, 1.45), seg=12)
        torus('lip', 0.65, 0.06, gold, root, (x, y, 1.66))
        flame(root, x, y, 1.72, 1.35, 160)
    # surroundings
    lavam = ramp_material('lavam', 'cracks', ((0.0, '#ffd24a'), (0.025, '#ff7a18'), (0.07, '#c8360c'), (0.15, '#5e160d'), (0.34, '#2a0e11')),
                          0.95, 0.34, 2.6)
    ground('lava', lavam, -2.1)
    for i in range(150):                                 # rocks standing in the lava
        a, r = rng.uniform(0, TAU), rng.uniform(12.6, 40)
        x, y = r * math.cos(a), r * math.sin(a)
        if y > 13 or (abs(x) < 21 and rng.random() < 0.35):
            continue
        s = rng.uniform(0.35, 1.25)
        far(ico('rock', s, rng.choice((rock, rock2)), root, (x, y, -2.1), (1.2, 1, rng.uniform(0.6, 1.7)), (rng.random(), rng.random(), rng.random()), sub=1))
    for layer, (y, h, n) in enumerate(((13.6, 5, 30), (16.5, 11, 26), (20, 19, 24))):         # the wall of the pit
        for i in range(n):
            x = -26 + 52 * i / (n - 1) + rng.uniform(-0.6, 0.6)
            hh = h * rng.uniform(0.7, 1.2) * (1 + 0.012 * abs(x))
            far(cone('spire', rng.uniform(1.7, 2.6), rng.uniform(0.5, 1.3), hh, (rock, rock2)[(i + layer) % 2], root,
                     (x, y + 0.02 * x * x * -0.3 + rng.uniform(-0.5, 0.5), hh / 2 - 2.4), (rng.uniform(-.08, .08), rng.uniform(-.08, .08), rng.random()), seg=7))
    fall = ramp_material('fallm', 'noise', ((0.3, '#d9360a'), (0.5, '#ff7a18'), (0.68, '#ffd65a')), 1.25, 1.1)
    for x, w, h in ((-8.4, 0.75, 8.5), (5.2, 0.55, 7.0), (15.5, 1.0, 11), (-17.5, 0.8, 10)):     # lava falls
        y = 11.6 - 0.006 * x * x
        far(box('fall', w * 2, 0.5, h, fall, root, (x, y, h / 2 - 2.1), bevel=0.2))
        for k in range(7):                               # a lip of rock where it pours out
            far(ico('lip', rng.uniform(0.6, 1.0), rock, root, (x + (k - 3) * w * 0.45, y + 0.1 + abs(k - 3) * -0.1, h - 2.0 + rng.uniform(-0.1, 0.35)), (1, 1, 0.8), (k, k, k), sub=1))
        for k in range(6):
            far(sphere('splash', rng.uniform(0.35, 0.7), fall, root, (x + rng.uniform(-w, w) * 1.4, y - 0.4, -2.05), (1, 1, 0.5), seg=12))
        point('fallglow', (x, y - 2, 1.5), 500, (1.0, 0.4, 0.12), 1.5)
    sun(bpy.context.scene, 'key', 2.0, (1.0, 0.82, 0.66), (0.55, 0.45, -0.66), 8)
    sun(bpy.context.scene, 'under', 1.5, (1.0, 0.36, 0.10), (-0.1, 0.7, 0.5), 40)
    sun(bpy.context.scene, 'back', 0.9, (1.0, 0.45, 0.2), (-0.3, -0.75, -0.35), 30)


# ---------------------------------------------------------------- castle dungeon
def ooze_drip(rng, root, m, x, y, top, length, width, facing=(0, -1)):
    """Slime running down a wall: a lump at the crack, several runs with fat ends."""
    for k in range(rng.randint(3, 5)):
        off = rng.uniform(-width, width)
        ln = length * rng.uniform(0.45, 1.0)
        sx, sy = (off, 0) if facing[0] == 0 else (0, off)
        r = rng.uniform(0.10, 0.2)
        pts = [V((x + sx * (0.5 + 0.5 * t) + rng.uniform(-.05, .05), y + sy + facing[1] * 0.05, top - ln * t)) for t in (0, 0.33, 0.66, 1)]
        far(tube('drip', pts, [r * 1.5, r, r * 0.8, r], m, root, bevel_res=3, res=6))
        far(sphere('bead', r * 1.6, m, root, pts[-1], (1, 1, 1.35), seg=14))
    for k in range(9):
        far(sphere('lump', rng.uniform(0.16, 0.46), m, root, (x + rng.uniform(-width, width) * (facing[0] == 0), y + rng.uniform(-width, width) * (facing[0] != 0),
                                                              top + rng.uniform(-0.35, 0.3)), (1.3, 0.7, 0.9), seg=14))


def dungeon():
    rng, root = random.Random(11), empty('dungeon')
    stones = [mat(f'ds{i}', c, 0.86, bump=0.55, bump_scale=3.2) for i, c in enumerate(('#686d73', '#5d636b', '#72757a', '#61686a', '#565c64'))]
    dark = [mat(f'dd{i}', c, 0.88, bump=0.6, bump_scale=3.6) for i, c in enumerate(('#434a50', '#3b4148', '#4b5054'))]
    bricks = [mat(f'db{i}', c, 0.92, bump=0.8, bump_scale=2.4) for i, c in enumerate(('#4a5058', '#41474f', '#535860', '#3a4048', '#48504f'))]
    mortar = mat('dm', '#1c2126', 0.95)
    iron = mat('diron', '#3a3d42', 0.42, metal=0.85)
    wood = mat('dwood', '#5a3b24', 0.8, bump=0.5, bump_scale=7)
    brass = mat('dbrass', '#a5823e', 0.4, metal=0.7)
    ooze = mat('ooze', '#3fae22', 0.12, emit='#2fae14', emit_strength=0.3, spec=0.9)
    glow = emis('dglow', '#6dff3c', 1.0)
    rings(rng, root, stones, dark, mortar, glow, brass)
    starts(root)
    # medallion: an iron drain with ooze under it
    lathe('mid', [(-0.02, 1.5), (0.012, 0.01)], ooze, root, 64)
    for rr in (0.45, 0.95, 1.47):
        torus('grate', rr, 0.075, iron, root, (0, 0, 0.05), scale=(1, 1, 0.6), seg=80)
    for i in range(8):
        a = i * TAU / 8
        box('bar', 1.5, 0.11, 0.07, iron, root, (0.75 * math.cos(a), 0.75 * math.sin(a), 0.055), (0, 0, a))
    for i in range(14):
        a, r = rng.uniform(0, TAU), rng.uniform(2.2, 8.8)
        tube('crack', wander(rng, (r * math.cos(a), r * math.sin(a), 0.014), 4, (0.2, 0.42)), [0.008, 0.022, 0.018, 0.012, 0.002], mortar, root,
             bevel_res=1, res=3, smooth_handles=False)
    for i in range(26):                                 # splats of ooze by the edge
        a, r = rng.uniform(0, TAU), rng.uniform(9.0, 9.9)
        for k in range(4):
            sphere('splat', rng.uniform(0.08, 0.26), ooze, root, (r * math.cos(a) + rng.uniform(-.3, .3), r * math.sin(a) + rng.uniform(-.3, .3), 0.0), (1.2, 1, 0.22), seg=12)
    rim(rng, root, stones)
    # drum wall under the arena, with ooze running down it into a moat
    for row, (z0, z1) in enumerate(((-1.3, -0.45), (-2.2, -1.3), (-3.1, -2.2))):
        n = 40
        for i in range(n):
            a = (i + 0.5 * (row % 2)) * TAU / n
            sector('drum', 9.3, 10.05 + 0.12 * row, a, a + TAU / n, z0, z1, rng.choice(bricks), root, gap=0.03, bevel=0.06)
    for i in range(17):
        a = math.pi * (1.03 + 0.94 * i / 16) + rng.uniform(-0.04, 0.04)
        ln = rng.uniform(0.7, 2.2); r = rng.uniform(0.12, 0.24)
        pts = [V(((10.28 + 0.12 * t) * math.cos(a), (10.28 + 0.12 * t) * math.sin(a), 0.1 - ln * t)) for t in (0, 0.5, 1)]
        tube('run', pts, [r * 1.4, r, r * 0.9], ooze, root, res=6)
        sphere('bead', r * 1.5, ooze, root, pts[-1], (1, 1, 1.3), seg=14)
        sphere('lump', r * 2.1, ooze, root, pts[0], (1.3, 1, 0.6), seg=14)
    # torch posts
    for deg in (30, 150):
        a = math.radians(deg)
        x, y = (R + 1.05) * math.cos(a), (R + 1.05) * math.sin(a)
        cone('foot', 0.62, 0.5, 3.4, bricks[0], root, (x, y, -1.5), seg=8)
        cone('shaft', 0.36, 0.3, 1.5, stones[1], root, (x, y, 0.9), seg=8)
        cone('bowl', 0.28, 0.52, 0.36, iron, root, (x, y, 1.75), seg=12)
        flame(root, x, y, 1.95, 1.1, 170)
    # moat and floor
    moat = ramp_material('moat', 'noise', ((0.35, '#1f7a16'), (0.5, '#36b51f'), (0.66, '#8dff52')), 0.65, 0.55, 1.2, 0.15)
    far(lathe('moat', [(-2.95, 13.0), (-2.95, 9.0)], moat, root, 128))
    for r0, r1, n in ((13.0, 15.4, 34), (15.4, 18.2, 40), (18.2, 21.4, 46), (21.4, 25, 50), (25, 29, 56), (29, 34, 60), (34, 40, 66), (40, 46, 70)):
        off = rng.random()
        for i in range(n):
            a0, a1 = off + i * TAU / n, off + (i + 1) * TAU / n
            if math.sin((a0 + a1) / 2) * r0 > 13.5 or abs(math.cos((a0 + a1) / 2) * r0) > 24:
                continue
            far(sector('flag', r0, r1, a0, a1, -2.9, -2.4 + rng.uniform(-0.05, 0.05), rng.choice(dark), root, gap=0.05))
    ground('under', mortar, -3.2)
    for i in range(16):                                 # puddles
        x, y = rng.uniform(-18, 18), rng.uniform(-38, -15)
        for k in range(6):
            far(sphere('puddle', rng.uniform(0.4, 1.1), ooze, root, (x + rng.uniform(-1, 1), y + rng.uniform(-1, 1), -2.38), (1.3, 1, 0.12), seg=18))
    # back wall
    WY, z = 13.6, -2.4
    windows = ((-5.6, 3.2), (5.6, 3.2), (-15.2, 3.2), (15.2, 3.2))
    row = 0
    while z < 17:
        h = 0.95
        x = -25 - (row % 2) * 0.9
        while x < 25:
            w = rng.uniform(1.5, 2.1)
            cx, cz = x + w / 2, z + h / 2
            if not any(abs(cx - wx) < 1.75 and -2.0 < cz - wz < 2.6 for wx, wz in windows):
                far(box('brick', w - 0.07, 1.0, h - 0.07, rng.choice(bricks), root, (cx, WY + rng.uniform(-0.07, 0.07), cz), bevel=0.07))
            x += w
        z += h; row += 1
    far(box('behind', 60, 0.2, 40, mortar, root, (0, WY + 0.75, 10)))
    for wx, wz in windows:                              # barred arches with something green behind
        far(box('hole', 3.4, 0.1, 5.4, emis('deep', '#0d2a12', 0.8), root, (wx, WY + 0.6, wz + 0.3)))
        for k in range(9):
            a = math.pi * k / 8
            far(box('arch', 0.62, 1.25, 0.8, stones[k % 5], root, (wx + 1.62 * math.cos(a), WY - 0.1, wz + 0.9 + 1.62 * math.sin(a)), (0, -a + math.pi / 2, 0), bevel=0.08))
        for side in (-1, 1):
            for k in range(3):
                far(box('jamb', 0.7, 1.25, 1.0, stones[(k + side) % 5], root, (wx + 1.68 * side, WY - 0.1, wz - 1.6 + k * 1.02), bevel=0.08))
        far(box('sill', 4.2, 1.5, 0.45, stones[1], root, (wx, WY - 0.2, wz - 2.25), bevel=0.08))
        for k in range(5):
            far(cone('bar', 0.09, 0.09, 5, iron, root, (wx - 1.1 + k * 0.55, WY - 0.05, wz + 0.2), seg=8))
        ooze_drip(rng, root, ooze, wx + rng.uniform(-0.6, 0.6), WY - 0.98, wz - 2.0, 2.6, 0.9)
    for x, top, ln, w in ((0, 5.6, 5.6, 1.1), (-2.7, 1.6, 2.8, 0.6), (2.9, 0.7, 2.0, 0.6), (-9.6, 4.8, 5.6, 0.9), (9.4, 3.4, 4.6, 1.0), (-12.2, 9.5, 5.5, 0.8),
                          (12, 8.8, 6.5, 0.8), (0.5, 12, 4.5, 1.2), (-7.4, 11.5, 4.5, 0.8), (7, 12.4, 5, 0.9), (-19, 6, 7, 1.0), (19, 5, 6, 1.0)):
        ooze_drip(rng, root, ooze, x, WY - 0.55, top, ln, w)
    for x in range(-20, 21, 2):                         # slime gathered along the foot of the wall
        for k in range(4):
            far(sphere('foot', rng.uniform(0.4, 0.95), ooze, root, (x + rng.uniform(-1.2, 1.2), WY - 0.7 - rng.uniform(0, 0.7), -2.35), (1.4, 1, 0.3), seg=16))
    for x in (-2.75, 2.75, -10.6, 10.6):                 # torches and hanging chains
        far(box('bracket', 0.16, 0.7, 0.16, iron, root, (x, WY - 0.8, 4.3)))
        far(cone('cup', 0.14, 0.3, 0.5, iron, root, (x, WY - 1.15, 4.5), seg=10))
        n0 = len(bpy.data.objects)
        flame(root, x, WY - 1.15, 4.75, 1.0, 330)
    for x, n in ((-8.0, 11), (8.1, 14), (-17.6, 12), (17.8, 9)):
        for k in range(n):
            far(torus('chain', 0.2, 0.05, iron, root, (x, WY - 0.75, 9 - k * 0.32), (math.pi / 2, 0, (k % 2) * math.pi / 2), seg=14, sides=6, scale=(0.75, 1.1, 1)))
    for x, y in ((-15.5, 7.5), (16.4, 6.5), (-17.2, -4), (17.4, -6), (14.8, -13), (-15.4, -15)):       # barrels
        far(lathe('barrel', [(-2.4, 0.8), (-1.6, 1.0), (-0.8, 1.0), (0, 0.8)], wood, root, 20, close_top=True, loc=(x, y, 0)))
        far(cone('lid', 0.74, 0.74, 0.1, mat('dlid', '#7a5433', 0.8, bump=0.5, bump_scale=7), root, (x, y, 0.03), seg=20))
        for zz in (-1.9, -0.5):
            far(torus('hoop', 0.96, 0.06, iron, root, (x, y, zz), seg=28))
    sun(bpy.context.scene, 'key', 1.9, (0.86, 0.95, 1.0), (0.5, 0.5, -0.68), 10)
    sun(bpy.context.scene, 'fill', 0.55, (0.55, 0.85, 0.75), (-0.8, 0.3, -0.4), 40)
    sun(bpy.context.scene, 'under', 0.7, (0.4, 1.0, 0.35), (-0.1, 0.7, 0.5), 40)


# ---------------------------------------------------------------- training yard
def training():
    rng, root = random.Random(5), empty('training')
    sand = [mat(f'ts{i}', c, 0.95, bump=0.45, bump_scale=6) for i, c in enumerate(('#b08b5d', '#a98456', '#b79264'))]
    chalk = mat('chalk', '#efe5cf', 0.9)
    wood = [mat(f'tw{i}', c, 0.8, bump=0.6, bump_scale=6) for i, c in enumerate(('#8a5c35', '#7c5130', '#99683d'))]
    darkwood = mat('tdw', '#54361f', 0.85, bump=0.5, bump_scale=7)
    rope = mat('rope', '#d3b27a', 0.9, bump=0.8, bump_scale=20)
    straw = mat('straw', '#d9b24e', 0.95, bump=1.0, bump_scale=14)
    red, white, blue = mat('tred', '#c8443c', 0.8), mat('twhite', '#ece2cc', 0.85), mat('tblue', '#3d6fc4', 0.8)
    leaf = [mat(f'leaf{i}', c, 0.95, bump=0.9, bump_scale=5) for i, c in enumerate(('#3f7a3c', '#4d8a40', '#356b3b'))]
    rockm = mat('trock', '#7d7a80', 0.9, bump=0.8, bump_scale=3)
    # packed sand with chalk rings
    lathe('sand', [(-0.5, R + 0.5), (-0.02, R + 0.45), (0.0, 0.01)], sand[0], root, 128)
    for i in range(70):
        a, r = rng.uniform(0, TAU), 9.0 * math.sqrt(rng.random())
        sphere('patch', rng.uniform(0.3, 1.1), rng.choice(sand), root, (r * math.cos(a), r * math.sin(a), -0.01), (1.4, 1, 0.025), seg=18)
    for rr, th in ((3.0, 0.05), (6.0, 0.05), (8.7, 0.07)):
        torus('chalk', rr, th, chalk, root, (0, 0, 0.012), scale=(1, 1, 0.25), seg=140)
    for i in range(16):
        a = i * TAU / 16
        box('tick', 0.5, 0.07, 0.02, chalk, root, (8.3 * math.cos(a), 8.3 * math.sin(a), 0.02), (0, 0, a))
    for i in range(40):                                # scuffs and pebbles
        a, r = rng.uniform(0, TAU), rng.uniform(1, 9)
        ico('pebble', rng.uniform(0.04, 0.1), rockm, root, (r * math.cos(a), r * math.sin(a), 0.02), sub=1)
    # the dummy's spot is a target; the player starts on blue
    for rr, m in ((1.75, red), (1.35, white), (0.95, red), (0.55, white)):
        lathe('spot', [(0.012 + (1.8 - rr) * 0.006, rr), (0.014 + (1.8 - rr) * 0.006, 0.01)], m, root, 64, loc=(3.5, 0, 0))
    torus('start', 0.95, 0.05, emis('startb', '#3d86ff', 0.9), root, (-6.8, 0, 0.03), scale=(1, 1, 0.4))
    # log edging, posts and rope
    n = 40
    for i in range(n):
        a = (i + 0.5) * TAU / n
        cone('log', 0.26, 0.26, TAU * (R + 0.45) / n * 0.96, rng.choice(wood), root, ((R + 0.42) * math.cos(a), (R + 0.42) * math.sin(a), 0.02),
             (math.pi / 2, 0, a), seg=12, smooth=True)
    P = 20
    pos = []
    for i in range(P):
        a = (i + 0.5) * TAU / P
        h = 1.35 if math.sin(a) > -0.1 else 0.55          # low at the front so nothing hides the wizards
        x, y = (R + 0.85) * math.cos(a), (R + 0.85) * math.sin(a)
        pos.append((x, y, h))
        cone('post', 0.2, 0.18, h + 0.7, darkwood, root, (x, y, h / 2 - 0.3), seg=10)
        sphere('cap', 0.24, red if i % 2 else blue, root, (x, y, h + 0.05), (1, 1, 0.8), seg=14)
    for i in range(P):
        (x0, y0, h0), (x1, y1, h1) = pos[i], pos[(i + 1) % P]
        for lv in (0.82, 0.42):
            m = V(((x0 + x1) / 2, (y0 + y1) / 2, (h0 + h1) / 2 * lv - 0.16))
            tube('rope', [V((x0, y0, h0 * lv)), m, V((x1, y1, h1 * lv))], [0.055] * 3, rope, root, bevel_res=2, res=8)
    # meadow
    grass = ramp_material('grass', 'noise', ((0.3, '#2f5a34'), (0.5, '#3d6e3a'), (0.7, '#548548')), 0, 0.35, 1.0)
    far(lathe('hill', [(-1.4, 30), (-0.5, 14), (-0.35, 9.6)], grass, root, 96))
    ground('meadow', grass, -1.0)
    path = mat('path', '#94764f', 0.95, bump=0.4, bump_scale=5)
    for i in range(26):
        far(sphere('path', rng.uniform(1.0, 1.7), path, root, (math.sin(i * 0.5) * 1.6 + rng.uniform(-.3, .3), -10.8 - i * 1.15, -0.42 - i * 0.022), (1.3, 1, 0.09), seg=18))
    petals = [mat(f'pet{i}', c, 0.8) for i, c in enumerate(('#f2d15c', '#f4f0e6', '#e58ab4', '#8fa8f0'))]
    for i in range(420):
        x, y = rng.uniform(-22, 22), rng.uniform(-40, 26)
        if math.hypot(x, y) < 11.8 or (abs(x) < 3.6 and y < 0):
            continue
        z = -0.5 if math.hypot(x, y) < 16 else -0.78
        if i % 3:
            for k in range(3):
                far(cone('blade', 0.09, 0, rng.uniform(0.4, 0.8), rng.choice(leaf), root, (x + rng.uniform(-.25, .25), y + rng.uniform(-.2, .2), z + 0.2), (rng.uniform(-.3, .3), rng.uniform(-.3, .3), 0), seg=4))
        else:
            far(sphere('flower', rng.uniform(0.11, 0.18), rng.choice(petals), root, (x, y, z + 0.32), (1, 1, 0.6), seg=8))
    for i in range(16):                                  # rounded trees behind
        x = -23 + 46 * i / 15 + rng.uniform(-0.8, 0.8)
        for y, s in ((15.5 + rng.uniform(-0.6, 0.6), 1.5), (20 + rng.uniform(-1, 1), 2.1), (25.5, 2.6)):
            xx = x + rng.uniform(-1, 1)
            far(cone('trunk', 0.35 * s / 1.6, 0.25 * s / 1.6, 2.6, darkwood, root, (xx, y, 0.2), seg=8))
            for k in range(4):
                far(ico('crown', s * rng.uniform(0.7, 1.0), rng.choice(leaf), root, (xx + rng.uniform(-.8, .8) * s * 0.6, y + rng.uniform(-.4, .4), 1.9 + rng.uniform(0, 1.3) * s * 0.7), (1, 1, 0.9), sub=2, smooth=True))
    def bale(x, y, rot, z=0.0):
        far(box('bale', 1.9, 1.15, 1.05, straw, root, (x, y, z), (0, 0, rot), bevel=0.14))
        for k in (-0.5, 0.5):
            far(box('band', 0.1, 1.2, 1.1, red, root, (x + k * math.cos(rot), y + k * math.sin(rot), z), (0, 0, rot), bevel=0.12))
    for b in ((-13.2, 5.5, 0.3), (-13.6, 3.4, -0.15), (-13.3, 4.6, 0.1, 1.05), (13.6, -4.2, 0.5), (13.2, -6.3, -0.3), (-7.2, -15.5, 0.4), (8.5, -17.5, -0.2)):
        bale(*b)
    for x, y in ((-4.6, 12.3), (4.6, 12.3), (13.6, 6.6)):                       # archery targets
        for s in (-1, 1):
            far(cone('leg', 0.09, 0.09, 2.7, darkwood, root, (x + 0.6 * s, y + 0.15, 0.6), (0.1, 0.28 * s, 0), seg=8))
        for k, (rr, m) in enumerate(((1.15, white), (0.9, blue), (0.63, red), (0.34, petals[0]))):
            far(cone('tgt', rr, rr, 0.24, m, root, (x, y - 0.1 - k * 0.05, 1.35), (math.pi / 2 - 0.12, 0, 0), seg=32, smooth=False))
    for x, y, m in ((-8.6, 13.4, blue), (8.6, 13.4, red), (0, 14.2, white)):          # tents and pennants
        if x:
            far(cone('tent', 1.9, 1.75, 1.7, white, root, (x, y, 0.2), seg=12))
            far(cone('roof', 2.3, 0, 1.8, m, root, (x, y, 1.95), seg=12))
            far(box('door', 0.9, 0.2, 1.3, darkwood, root, (x, y - 1.8, 0.0), bevel=0.1))
        far(cone('pole', 0.07, 0.07, 3.6, darkwood, root, (x, y, 3.0 if x else 1.2), seg=8))
        zt = 4.7 if x else 2.9
        far(mesh_obj('flag', [(x, y, zt), (x + 1.3, y - 0.1, zt - 0.32), (x, y, zt - 0.64)], [(0, 1, 2)], m if x else petals[0], root, False))
    sun(bpy.context.scene, 'key', 2.7, (1.0, 0.90, 0.76), (0.55, 0.45, -0.66), 5)
    sun(bpy.context.scene, 'fill', 0.6, (0.62, 0.75, 1.0), (-0.8, 0.3, -0.4), 40)


# ---------------------------------------------------------------- the dummy
def dummy():
    """A straw practice wizard on a wheeled stand, facing the player's side of the yard (screen left, a bit forward)."""
    root = empty('dummy')
    rng = random.Random(3)
    sack = mat('sack', '#cfae78', 0.95, bump=0.8, bump_scale=16)
    wood, dwood = mat('dyw', '#8a5c35', 0.8, bump=0.6, bump_scale=6), mat('dydw', '#5b3b22', 0.85, bump=0.5, bump_scale=7)
    straw = mat('dys', '#e0b94f', 0.95, bump=0.8, bump_scale=14)
    red, white, ink = mat('dyr', '#c8443c', 0.75), mat('dywh', '#f0e6d0', 0.85), mat('dyi', '#33211a', 0.6)
    hat, band = mat('dyh', '#7a5a3a', 0.85, bump=0.4, bump_scale=9), mat('dyb', '#d9a53e', 0.5, metal=0.3)
    for a in (math.pi / 4, -math.pi / 4):
        box('foot', 2.0, 0.26, 0.2, dwood, root, (0, 0, 0.24), (0, 0, a), bevel=0.05)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        cone('wheel', 0.2, 0.2, 0.14, wood, root, (0.95 * math.cos(a), 0.95 * math.sin(a), 0.2), (math.pi / 2, 0, a), seg=16)
    cone('post', 0.15, 0.13, 1.3, wood, root, (0, 0, 0.75), seg=12)
    body = empty('body', (0, 0, 0), root)
    lathe('torso', [(0.72, 0.30), (0.80, 0.56), (1.1, 0.68), (1.5, 0.62), (1.85, 0.42), (1.98, 0.2)], sack, body, 32)
    torus('belt', 0.655, 0.06, rope_mat(), body, (0, 0, 1.0))
    f = V((0, -1, 0))
    for k, (rr, m) in enumerate(((0.42, red), (0.29, white), (0.16, red))):
        cone('mark', rr, rr, 0.06, m, body, f * (0.60 + 0.035 * k) + V((0, 0, 1.38)), (math.pi / 2 - 0.12, 0, 0), seg=28)
    tube('arms', [V((-1.15, 0, 1.62)), V((0, 0, 1.68)), V((1.15, 0, 1.62))], [0.11, 0.13, 0.11], wood, body, res=6)
    for s in (-1, 1):
        cone('sleeve', 0.17, 0.27, 0.62, sack, body, (0.78 * s, 0, 1.64), (0, math.pi / 2 * s, 0), seg=18, smooth=True)
        for k in range(11):
            a = k * TAU / 11
            o = cone('straw', 0.045, 0.01, 0.42, straw, body, (1.22 * s, 0.09 * math.cos(a), 1.63 + 0.09 * math.sin(a)), (0, math.pi / 2 * s, 0), seg=5)
            o.rotation_euler = (rng.uniform(-.4, .4), math.pi / 2 * s + rng.uniform(-.4, .4), 0)
    tip = -0.62                                        # head tipped back so the camera sees the face
    hd = empty('hd', (0, 2.42 * math.sin(tip) + 0.02, 2.42 * (1 - math.cos(tip))), body)
    hd.rotation_euler = (tip, 0, 0)
    sphere('head', 0.62, sack, hd, (0, 0, 2.42), (1, 0.95, 0.92), seg=32)
    for k in range(16):
        a = k * TAU / 16
        cone('ruff', 0.055, 0.01, 0.42, straw, body, (0.36 * math.cos(a), 0.36 * math.sin(a), 1.93), (rng.uniform(1.9, 2.5), 0, a + math.pi / 2), seg=5)
    for s in (-1, 1):                                  # button eye and a stitched cross
        x = 0.23 * s
        if s < 0:
            sphere('eye', 0.115, ink, hd, (x, -0.56, 2.47), (1, 0.5, 1), seg=16)
        else:
            for r in (0.75, -0.75):
                box('stitch', 0.24, 0.05, 0.055, ink, hd, (x, -0.575, 2.47), (0, r, 0), bevel=0.02)
    tube('smile', [V((-0.24, -0.555, 2.22)), V((0, -0.60, 2.13)), V((0.24, -0.555, 2.22))], [0.03] * 3, ink, hd, res=8)
    for x in (-0.13, 0.0, 0.13):
        box('st', 0.035, 0.04, 0.13, ink, hd, (x, -0.605, 2.16 - (0.02 if x == 0 else 0)), bevel=0.01)
    lathe('brim', [(2.72, 0.80), (2.78, 0.82), (2.86, 0.56)], hat, hd, 40, close_top=True)
    tube('cone', [V((0, 0, 2.78)), V((0, 0, 3.25)), V((0.10, 0, 3.65)), V((0.42, 0, 3.86))], [0.60, 0.38, 0.2, 0.05], hat, hd, bevel_res=8, res=14)
    torus('hatband', 0.565, 0.07, band, hd, (0, 0, 2.9))
    box('patch', 0.24, 0.05, 0.24, red, hd, (-0.16, -0.43, 3.2), (0.28, 0.2, 0), bevel=0.02)
    body.rotation_euler = (0, 0, math.radians(-38))      # turned towards the player


def rope_mat():
    return mat('dyrope', '#a57f45', 0.9, bump=0.8, bump_scale=20)


# ---------------------------------------------------------------- render
def shoot(path, w, h, ortho, target):
    sc = bpy.context.scene
    if sc.camera:
        bpy.data.objects.remove(sc.camera)
    sc.render.resolution_x, sc.render.resolution_y = w, h
    camera(sc, ortho, target, dist=90).data.clip_end = 400
    render(path)


def main():
    name, out = sys.argv[1], os.path.abspath(sys.argv[2])
    samples = int(sys.argv[3]) if len(sys.argv) > 3 else 48
    threads = int(sys.argv[4]) if len(sys.argv) > 4 else 4
    os.makedirs(out, exist_ok=True)
    sc = reset(samples=samples, threads=threads)
    cos = math.cos(ELEV)
    if name == 'dummy':
        ppu, w, h, low, high = 100.0, 340, 420, -0.95, 3.25
        std_lights(sc)
        dummy()
        t = (low + high) / 2 / cos
        shoot(os.path.join(out, 'dummy.png'), w, h, max(w, h) / ppu, t)
        meta = dict(ppu=ppu, w=w, h=h, ox=w / 2, oy=h / 2 + t * cos * ppu)
    else:
        tint = {'lava': (0.30, 0.16, 0.14), 'dungeon': (0.15, 0.22, 0.22), 'training': (0.34, 0.36, 0.42)}[name]
        sc.world.node_tree.nodes['Background'].inputs['Color'].default_value = (*tint, 1)
        {'lava': lava, 'dungeon': dungeon, 'training': training}[name]()
        bw, bh, t = int(2 * BG_X * BG_PPU), int((BG_TOP - BG_BOTTOM) * BG_PPU), (BG_TOP + BG_BOTTOM) / 2 / cos
        shoot(os.path.join(out, name + '_bg.png'), bw, bh, max(bw, bh) / BG_PPU, t)
        for o in FAR:
            o.visible_camera = False                      # still lights and shades the arena
        shoot(os.path.join(out, name + '.png'), W, H, max(W, H) / PPU, TARGET)
        meta = dict(ppu=PPU, w=W, h=H, ox=W / 2, oy=H / 2 + TARGET * cos * PPU,
                    bg=dict(ppu=BG_PPU, w=bw, h=bh, ox=bw / 2, oy=bh / 2 + t * cos * BG_PPU))
    with open(os.path.join(out, name + '.json'), 'w') as f:
        json.dump(meta, f)
    print('DONE', name, flush=True)


if __name__ == '__main__':
    main()
