"""3D models for every spell effect, pickup, decal and icon, rendered to frames.
usage: python3 effects.py OUT [name ...]"""
import sys, os, math, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, noise
import lib
from lib import *

V = Vector
TAU = math.tau
OUT = None
SPRITES = {}          # name -> dict(dirs, frames, ppu, anchors)


def setup(w, h=None, ppu=48.0, target=0.0, samples=24, elev=ELEV, lights=True):
    lib._mats.clear()
    sc = reset(samples=samples, size=w, denoise=True, threads=1)
    h = h or w
    sc.render.resolution_x, sc.render.resolution_y = w, h
    camera(sc, max(w, h) / ppu, target, elev=elev)
    if lights:
        std_lights(sc)
    return sc


def run(name, w, h, ppu, frames, dirs, build, target=0.0, samples=24, offset=0.0, elev=ELEV):
    """build() -> update(frame) function; objects must be parented to the returned root."""
    sc = setup(w, h, ppu, target, samples, elev)
    root = empty('fxroot')
    update = build(root)
    anchors = []
    for f in range(frames):
        update(f)
        for d in range(dirs):
            anchor_d = None
            if dirs > 1:
                yaw = yaw_for_dir(d)
                root.rotation_euler.z = yaw
                if offset:       # shift so the middle of a long effect sits in the frame
                    a = d * TAU / dirs
                    root.location = (-math.cos(a) * offset, math.sin(a) * offset, 0)
            bpy.context.view_layer.update()
            p = root.location
            ax = w / 2 + p.x * ppu
            ay = h / 2 - ((p.z - target) * math.cos(elev) + p.y * math.sin(elev)) * ppu
            anchors.append([round(ax, 2), round(ay, 2)])
            render(f'{OUT}/{name}_{f:02d}_{d:02d}.png')
    SPRITES[name] = dict(dirs=dirs, frames=frames, ppu=ppu, anchors=anchors)
    with open(f'{OUT}/meta_{name}.json', 'w') as fp:
        json.dump(SPRITES[name], fp)
    print('DONE', name, flush=True)


# ------------------------------------------------------------ small builders
def blob(name, r, material, parent, loc=(0, 0, 0), sub=3, rough=0.25, freq=2.2, seed=0, scale=(1, 1, 1)):
    """Icosphere whose surface can be re-noised each frame: returns (obj, animate(t))."""
    o = ico(name, r, material, parent, loc, scale, sub=sub, smooth=True)
    base = [v.co.copy() for v in o.data.vertices]

    def animate(t, amp=1.0):
        off = V((seed * 3.1, math.cos(t * TAU) * 0.55, math.sin(t * TAU) * 0.55))
        for v, b in zip(o.data.vertices, base):
            n = noise.noise(b.normalized() * freq + off)
            v.co = b * (1 + n * rough * 2.0 * amp)
        o.data.update()
    animate(0)
    return o, animate


def set_tube(o, pts, radii=None):
    bps = o.data.splines[0].bezier_points
    for i, (bp, p) in enumerate(zip(bps, pts)):
        bp.co = p
        if radii:
            bp.radius = radii[i]
        bp.handle_left_type = bp.handle_right_type = o.get('htype', 'AUTO')
    o.data.update_tag()


def zigzag(name, n, material, parent, jag_type='VECTOR'):
    o = tube(name, [(i * 0.1, 0, 0) for i in range(n)], [0.03] * n, material, parent, bevel_res=2, res=2, smooth_handles=False)
    o['htype'] = jag_type
    return o


def jagged(a, b, n, amp, rng, ends=True):
    a, b = V(a), V(b)
    d = (b - a).normalized()
    s1 = d.orthogonal().normalized()
    s2 = d.cross(s1)
    pts = []
    for i in range(n):
        t = i / (n - 1)
        k = 0 if (ends and i in (0, n - 1)) else 1
        pts.append(a.lerp(b, t) + (s1 * rng.uniform(-1, 1) + s2 * rng.uniform(-1, 1)) * amp * k)
    return pts


def emis(name, color, strength):
    m = mat(name, color, 0.5, emit=color, emit_strength=strength)
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0, 0, 0, 1)
    m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = 0
    return m


def shard_mesh(name, material, parent, pos, direction, length, width, back=0.25, sides=6):
    d = V(direction).normalized()
    p = V(pos)
    q = V((0, 0, 1)).rotation_difference(d)
    verts = [p - d * length * back]
    for i in range(sides):
        a = i * TAU / sides
        verts.append(p + d * length * 0.15 + q @ V((math.cos(a) * width, math.sin(a) * width, 0)))
    verts.append(p + d * length * (1 - back))
    faces = []
    for i in range(sides):
        j = (i + 1) % sides
        faces += [(0, 1 + j, 1 + i), (1 + i, 1 + j, sides + 1)]
    return mesh_obj(name, verts, faces, material, parent, False)


def flame_mats(prefix='f'):
    return (emis(prefix + 'core', '#fff3b0', 2.2),
            glow_mat(prefix + 'mid', '#ffb01f', 1.5, edge=0.0, power=0.9, core='#ffe27a'),
            glow_mat(prefix + 'out', '#ff4a0d', 1.25, edge=0.0, power=1.1, core='#ff8a14'))


# ------------------------------------------------------------ orbs
def orb_fire(root):
    core, mid, outer = flame_mats()
    sphere('c', 0.11, core, root)
    b1, a1 = blob('m', 0.19, mid, root, rough=0.3, freq=2.6, seed=1)
    b2, a2 = blob('o', 0.27, outer, root, rough=0.4, freq=3.0, seed=2)
    wisps = [tube('w', [(0, 0, 0), (0, 0, 0.1), (0, 0, 0.2)], [0.06, 0.04, 0.004], mid, root) for _ in range(4)]

    def up(f):
        t = f / 8
        a1(t); a2(t + 0.3)
        for i, w in enumerate(wisps):
            a = t * TAU + i * TAU / 4
            base = V((math.cos(a) * 0.14, math.sin(a) * 0.14, 0.04))
            k = (t * 2 + i * 0.37) % 1
            set_tube(w, [base, base * 1.1 + V((0, 0, 0.13 + 0.1 * k)), base * 0.7 + V((0, 0, 0.26 + 0.16 * k))],
                     [0.065, 0.038, 0.004])
    return up


def orb_ice(root):
    ice = mat('ic', '#bfeaff', 0.08, emit='#43a8ff', emit_strength=0.7, spec=1.0)
    halo = glow_mat('ih', '#4fb4ff', 1.1, edge=0.0, power=1.4, core='#d6f4ff', peak=0.42)
    c = ico('c', 0.15, ice, root, scale=(1, 1, 1.25), sub=1)
    sphere('h', 0.30, halo, root)
    shards = [shard_mesh('s', ice, root, (0, 0, 0), (0, 0, 1), 0.14, 0.035) for _ in range(3)]

    def up(f):
        t = f / 8
        c.rotation_euler = (0.25 * math.sin(t * TAU), 0.2, t * TAU / 3)
        for i, s in enumerate(shards):
            a = -t * TAU + i * TAU / 3
            s.location = (math.cos(a) * 0.25, math.sin(a) * 0.25, 0.08 * math.sin(a * 2 + i))
    return up


def orb_light(root):
    core = emis('lc', '#fffbe0', 2.4)
    halo = glow_mat('lh', '#ffcc1f', 1.2, edge=0.0, power=1.3, core='#fff29a', peak=0.55)
    arc = emis('la', '#fff0a0', 2.0)
    vio = emis('lv', '#c9a2ff', 1.8)
    sphere('c', 0.11, core, root)
    sphere('h', 0.27, halo, root)
    arcs = [zigzag('z', 5, arc if i % 2 == 0 else vio, root) for i in range(5)]

    def up(f):
        rng = random.Random(100 + f)
        for z in arcs:
            d = V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.8, 1))).normalized()
            set_tube(z, jagged(d * 0.07, d * rng.uniform(0.26, 0.36), 5, 0.07, rng, ends=False),
                     [0.022, 0.02, 0.016, 0.012, 0.004])
    return up


# ------------------------------------------------------------ fire
def comet(root, size, trail, seed, n_tail=7):
    """Forward is -Y; the tail streams toward +Y."""
    core, mid, outer = flame_mats()
    sphere('c', 0.55 * size, core, root)
    _, a1 = blob('m', 0.80 * size, mid, root, rough=0.22, freq=2.0 / size, seed=seed)
    _, a2 = blob('o', 1.12 * size, outer, root, loc=(0, 0.12 * size, 0), rough=0.33, freq=2.4 / size, seed=seed + 1)
    rng = random.Random(seed)
    tails = []
    for i in range(n_tail):
        a = i * TAU / n_tail
        off = V((math.cos(a), 0, math.sin(a))) * size * (0.55 if i % 2 else 0.8)
        tails.append((tube('t', [(0, 0, 0), (0, 0.5, 0), (0, 1, 0), (0, 1.5, 0)], [0.2] * 4,
                           mid if i % 4 == 0 else outer, root), off, rng.random()))
    sparks = [(sphere('sp', 0.07 * size + 0.02, core if i % 3 == 0 else mid, root), rng.random(),
               V((rng.uniform(-1, 1), 0, rng.uniform(-1, 1))) * size * 1.3) for i in range(10)]

    def up(t):
        a1(t); a2(t + 0.4)
        for tb, off, ph in tails:
            k = (t + ph) % 1
            L = trail * (0.65 + 0.35 * math.sin((t + ph) * TAU))
            wig = lambda s: V((math.sin((s * 2 - t + ph) * TAU) * 0.17 * size * s, 0, math.cos((s * 2 - t * 1 + ph) * TAU) * 0.14 * size * s))
            pts = [off * 0.55 + V((0, 0.1, 0))] + [off * (1 - s * 0.75) + V((0, L * s, 0)) + wig(s) for s in (0.33, 0.66, 1.0)]
            set_tube(tb, pts, [0.46 * size, 0.33 * size, 0.17 * size, 0.01])
        for s, ph, off in sparks:
            k = (t + ph) % 1
            s.location = off * (0.5 + 0.6 * k) + V((0, trail * 1.15 * k, 0))
            s.scale = (1 - k * 0.8,) * 3
    return up


def bolt_fire(root):
    c = comet(root, 0.22, 0.95, 5, 5)
    return lambda f: c(f / 4)


def fireball(root):
    c = comet(root, 0.78, 2.2, 9, 9)
    return lambda f: c(f / 8)


def meteor(root):
    body = empty('body', parent=root)
    rock = mat('rock', '#4a2c22', 0.9, bump=1.0, bump_scale=5)
    lava = emis('lava', '#ff7a12', 3.0)
    _, _ = blob('rk', 0.85, rock, body, rough=0.2, freq=1.9, seed=4, sub=2)
    rng = random.Random(3)
    for i in range(16):
        d = V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized()
        pts = [d * 0.90]
        for k in range(3):
            d = (d + V((rng.uniform(-.45, .45), rng.uniform(-.45, .45), rng.uniform(-.45, .45)))).normalized()
            pts.append(d * 0.90)
        tube('crack', pts, [0.05, 0.055, 0.04, 0.008], lava, body, bevel_res=1, res=4)
    tail = empty('tail', parent=root)
    c = comet(tail, 0.95, 2.6, 21, 9)
    for o in list(tail.children):
        if o.name in ('c', 'm', 'o'):
            o.hide_render = True
    # the trail streams up and back, opposite the fall
    tail.rotation_euler.x = math.radians(58)

    def up(f):
        t = f / 6
        body.rotation_euler = (t * TAU, 0.4, 0.2)
        c(t)
    return up


def explosion(root):
    core, mid, outer = flame_mats()
    smoke = glow_mat('smoke', '#4a3a40', 1.0, edge=0.0, power=0.8, core='#6e5a58', peak=0.75)
    flash = glow_mat('flash', '#fff6c8', 2.6, edge=0.0, power=1.8)
    rng = random.Random(8)
    fl = sphere('flash', 1.0, flash, root)
    balls = []
    for i in range(30):
        d = V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.25, 0.9))).normalized()
        kind = i % 3
        o, a = blob('b', 1.0, (core if i % 9 == 0 else mid) if kind == 0 else outer if kind == 1 else smoke, root,
                    rough=0.28, freq=1.7, seed=i, sub=2)
        balls.append((o, a, d, rng.uniform(0.55, 1.0), kind))
    sparks = [(tube('s', [(0, 0, 0), (0, 0, 0.1)], [0.05, 0.005], core, root),
               V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0, 1.1))).normalized(), rng.uniform(2.2, 3.2))
              for _ in range(24)]

    def up(f):
        t = (f + 0.6) / 12
        e = 1 - (1 - t) ** 2.6
        fl.scale = (max(0.001, 1.9 * e) if t < 0.3 else 0.001,) * 3
        for o, a, d, k, kind in balls:
            reach = (1.35 if kind == 2 else 1.7 if kind == 1 else 1.1) * k
            o.location = d * reach * e + V((0, 0, 0.9 * t * t * (2 if kind == 2 else 0.6)))
            grow = (0.35 + 0.55 * e) * k
            fade = max(0.0, 1 - max(0, t - (0.3 if kind == 0 else 0.45 if kind == 1 else 0.7)) * (3.2 if kind < 2 else 3.3))
            if kind == 2 and t < 0.25:
                fade = t * 4
            o.scale = (max(0.001, grow * fade ** 0.6),) * 3
            a(t * 0.7)
        for s, d, speed in sparks:
            p = d * speed * e
            p.z -= 1.6 * t * t
            r = max(0.001, 0.07 * (1 - t))
            set_tube(s, [p, p - d * (0.55 * (1 - t) + 0.05)], [r, 0.002])
    return up


# ------------------------------------------------------------ ground decals
def ring(name, R, r, m, parent, z=0.0, arc=1.0, rot=0.0):
    return torus(name, R, r, m, parent, (0, 0, z), (0, 0, rot), seg=max(12, int(96 * arc)), sides=6, arc=arc, scale=(1, 1, 0.3))


def meteor_mark(root):
    red = emis('mred', '#ff3b14', 1.7)
    hot = emis('mhot', '#ffc23a', 2.0)
    wash = glow_mat('mwash', '#ff3010', 0.9, edge=0.10, power=1.0, peak=0.30)
    R = 2.0
    cone('wash', R, R, 0.01, wash, root, seg=64)
    ring('r1', R, 0.075, red, root)
    spin = empty('spin', parent=root)
    spin2 = empty('spin2', parent=root)
    for i in range(3):
        ring('a', R * 0.78, 0.055, hot, spin, arc=0.22, rot=i * TAU / 3)
    for i in range(8):
        a = i * TAU / 8
        d = V((math.cos(a), math.sin(a), 0))
        s = V((-d.y, d.x, 0))
        mesh_obj('tri', [d * R * 0.60, d * R * 0.95 + s * 0.14, d * R * 0.95 - s * 0.14], [(0, 1, 2)], red, spin2, False)
    ring('r2', R * 0.38, 0.05, red, root)
    for i in range(4):
        a = i * TAU / 4 + TAU / 8
        d = V((math.cos(a), math.sin(a), 0))
        tube('x', [d * 0.10, d * R * 0.34], [0.05, 0.02], hot, root)
    inner = ring('inner', 1.0, 0.045, hot, root)

    def up(f):
        t = f / 8
        spin.rotation_euler.z = t * TAU / 3
        spin2.rotation_euler.z = -t * TAU / 8
        k = R * (1.0 - t * 0.85)
        inner.scale = (k, k, 0.3)
    return up


def crater(root):
    dark = glow_mat('scorch', '#1c0d0a', 1.0, edge=0.0, power=0.45)
    ember = emis('ember', '#ff6a10', 1.6)
    ash = mat('ash', '#2a1a16', 1.0)
    rng = random.Random(2)
    cone('s', 2.0, 2.0, 0.004, mat('soot', '#160c0b', 1.0, alpha=0.62), root, seg=48)
    for i in range(14):
        a = i * TAU / 14 + rng.uniform(-.2, .2)
        pts = [V((math.cos(a), math.sin(a), 0.02)) * 0.3]
        for k in range(1, 4):
            aa = a + rng.uniform(-.25, .25)
            pts.append(V((math.cos(aa), math.sin(aa), 0)) * (0.3 + k * 0.55) + V((0, 0, 0.02)))
        tube('cr', pts, [0.07, 0.05, 0.03, 0.004], ember, root, bevel_res=1)
    for i in range(22):
        a, r = rng.uniform(0, TAU), rng.uniform(1.0, 2.15)
        ico('rb', rng.uniform(0.07, 0.19), ash, root, (math.cos(a) * r, math.sin(a) * r, 0.03), (1, 1, 0.6), sub=1)
    return lambda f: None


def wave(root):
    """A 90 degree rainbow shockwave, 4.5 units out, facing -Y."""
    cols = ('#ffffff', '#ff5a6e', '#ffa53a', '#ffe94a', '#5cf08a', '#4fc3ff', '#b07bff')
    bands = []
    for i, c in enumerate(cols):
        m = emis(f'wv{i}', c, 1.25 if i == 0 else 1.05)
        r = 4.5 - i * 0.15
        o = tube('band', [(0, 0, 0)] * 17, [0.01] * 17, m, root, bevel_res=2, res=3)
        bands.append((o, r, 0.085 if i == 0 else 0.07, i))
    haze = glow_mat('wvh', '#dfe9ff', 1.0, edge=0.0, power=1.0, core='#ffffff', peak=0.35)
    flecks = [ico('fl', 0.07, emis('wvf', '#ffffff', 1.4), root, sub=1) for _ in range(14)]
    puffs = [sphere('hz', 0.3, haze, root, scale=(1, 1, 0.5)) for _ in range(13)]

    def up(f):
        t = f / 6
        for o, r, w, i in bands:
            pts, radii = [], []
            for k in range(17):
                u = k / 16
                a = -math.pi / 2 + (u - 0.5) * math.pi / 2
                rr = r + 0.07 * math.sin(u * 19 + t * TAU + i)
                pts.append((rr * math.cos(a), rr * math.sin(a), 0.12 * math.sin(u * 11 - t * TAU + i * 0.6)))
                radii.append(max(0.008, w * math.sin(math.pi * (0.04 + 0.92 * u)) ** 0.5))
            set_tube(o, pts, radii)
        for k, o in enumerate(puffs):
            a = -math.pi / 2 + (k / 12 - 0.5) * math.pi / 2 * 0.94
            o.location = (4.3 * math.cos(a), 4.3 * math.sin(a), 0)
        rng = random.Random(30 + f)
        for o in flecks:
            a = -math.pi / 2 + rng.uniform(-0.5, 0.5) * math.pi / 2
            r = rng.uniform(3.2, 4.8)
            o.location = (r * math.cos(a), r * math.sin(a), rng.uniform(-0.2, 0.5))
    return up


def silenced(root):
    """A struck-out ring that hangs over a wizard who cannot cast."""
    red = emis('sr', '#ff4d6a', 1.1)
    white = emis('sw', '#ffffff', 1.1)
    face = empty('f', (0, 0, 0), root)
    face.rotation_euler.x = math.radians(90 - 42)
    ring('o', 0.42, 0.075, red, face)
    tube('s', [(-0.30, -0.30, 0.05), (0.30, 0.30, 0.05)], [0.07, 0.07], red, face, smooth_handles=False)
    star_ = ico('c', 0.13, white, face, sub=1)
    dots = [ico('d', 0.075, white, root, sub=1) for _ in range(3)]

    def up(f):
        t = f / 6
        s = 1 + 0.08 * math.sin(t * TAU)
        face.scale = (s, s, s)
        for i, d in enumerate(dots):
            a = t * TAU / 3 + i * TAU / 3
            d.location = (0.66 * math.cos(a), 0.66 * math.sin(a), 0)
    return up


def icon_deafen(root):
    icon_backdrop(root, '#3a1450', '#ff5fd0')
    for i, c in enumerate(('#ffffff', '#ffe94a', '#5cf08a', '#4fc3ff')):
        r = 1.12 - i * 0.25
        m = emis(f'ic{i}', c, 1.1)
        pts = [(-0.45 + r * math.cos(a), -0.2, r * math.sin(a)) for a in [(k / 8 - 0.5) * math.pi / 2 for k in range(9)]]
        tube('a', pts, [0.075] * 9, m, root)
    sphere('src', 0.13, emis('icw', '#ffffff', 1.2), root, (-0.5, -0.25, 0))


def rune(root):
    w = emis('white', '#ffffff', 1.0)
    ring('r1', 1.25, 0.045, w, root)
    ring('r2', 0.98, 0.022, w, root)
    for i in range(3):
        a = i * TAU / 3
        b = (i + 1) * TAU / 3
        for off in (0, math.pi):
            tube('tri', [(0.98 * math.cos(a + off), 0.98 * math.sin(a + off), 0),
                         (0.98 * math.cos(b + off), 0.98 * math.sin(b + off), 0)], [0.022, 0.022], w, root, smooth_handles=False)
    for i in range(12):
        a = i * TAU / 12
        box('g', 0.11, 0.05, 0.01, w, root, (1.115 * math.cos(a), 1.115 * math.sin(a), 0), (0, 0, a + (0.6 if i % 2 else -0.4)))
    return lambda f: None


def shadow(root):
    sphere('s', 0.8, glow_mat('sh', '#000000', 1.0, edge=0.0, power=1.2), root, scale=(1, 1, 0.02))
    return lambda f: None


# ------------------------------------------------------------ energy beam
BEAM_L = 1.6


def beam_seg(root):
    core = emis('bcore', '#fff7ea', 2.2)
    mid = glow_mat('bmid', '#ff5fb0', 1.4, edge=0.1, power=0.8, core='#ffd0e8', peak=0.55)
    halo = glow_mat('bhalo', '#c02cff', 1.0, edge=0.0, power=1.3, peak=0.45)
    rib1 = emis('brib1', '#ffc24a', 1.8)
    rib2 = emis('brib2', '#ff3a7a', 1.8)

    def cyl(name, r, m, L):
        seg, verts, faces = 24, [], []
        for y in (-L / 2, L / 2):
            for i in range(seg):
                a = i * TAU / seg
                verts.append((r * math.cos(a), y, r * math.sin(a)))
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((i, j, j + seg, i + seg))
        return mesh_obj(name, verts, faces, m, root)
    cyl('core', 0.13, core, BEAM_L * 1.02)
    cyl('mid', 0.26, mid, BEAM_L)
    cyl('halo', 0.46, halo, BEAM_L)
    N = 17
    ribs = [zigzag('rib', N, rib1 if i == 0 else rib2, root, 'AUTO') for i in range(2)]

    def up(f):
        for i, o in enumerate(ribs):
            pts = []
            for k in range(N):
                s = k / (N - 1)
                a = s * TAU + i * math.pi - f / 4 * TAU
                pts.append(V((math.cos(a) * 0.32, (0.5 - s) * BEAM_L, math.sin(a) * 0.32)))
            set_tube(o, pts, [0.045] * N)
    return up


def beam_head(root):
    core = emis('hcore', '#fff7ea', 2.3)
    mid = glow_mat('hmid', '#ff6fbe', 1.4, edge=0.0, power=1.0, core='#ffe0f0', peak=0.6)
    out = glow_mat('hout', '#b02cff', 1.0, edge=0.0, power=1.4, peak=0.45)
    sphere('c', 0.22, core, root)
    _, a1 = blob('m', 0.45, mid, root, rough=0.25, freq=2.6, seed=3)
    sphere('o', 0.70, out, root)
    rays = [tube('r', [(0, 0, 0), (1, 0, 0)], [0.07, 0.003], mid, root) for _ in range(9)]

    def up(f):
        a1(f / 4)
        rng = random.Random(40 + f)
        for r in rays:
            d = V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized()
            set_tube(r, [d * 0.2, d * rng.uniform(0.65, 0.95)], [0.07, 0.003])
    return up


# ------------------------------------------------------------ steam
STEAM_LEN = 6.5
STEAM_HALF = math.radians(22)


def steam(root):
    mats = [glow_mat(f'st{i}', c, 1.0, edge=0.0, power=p, core=k, peak=0.62) for i, (c, p, k) in enumerate((
        ('#c4d6e8', 1.0, '#ffffff'), ('#aec4dc', 1.2, '#f1f6ff'), ('#d9e6f2', 0.9, '#ffffff')))]
    rng = random.Random(12)
    puffs = []
    for i in range(46):
        o, a = blob('p', 1.0, mats[i % 3], root, rough=0.2, freq=1.8, seed=i, sub=2)
        puffs.append((o, a, (i + rng.random() * 0.5) / 46, rng.uniform(-1, 1), rng.uniform(-0.6, 0.8), rng.uniform(0.8, 1.2)))
    jets = [tube('j', [(0, 0, 0), (0, -1, 0), (0, -2, 0)], [0.05] * 3, mats[2], root) for _ in range(3)]

    def up(f):
        t = f / 12
        for o, a, ph, lat, vert, sz in puffs:
            k = (ph + t) % 1
            d = 0.25 + k * (STEAM_LEN - 0.9)
            spread = math.tan(STEAM_HALF) * d
            o.location = (lat * spread * 0.78, -d, vert * spread * 0.30 + 0.25 * k * k)
            r = (0.16 + 0.80 * k ** 0.8) * sz
            fade = min(1, k * 7 + 0.35) * min(1, (1 - k) * 2.6)
            o.scale = (r * fade ** 0.5 + 0.001,) * 3
            a((t + ph) % 1)
        for i, j in enumerate(jets):
            w = math.sin((t * 2 + i / 3) * TAU)
            set_tube(j, [V((0, -0.1, 0)), V(((i - 1) * 0.3 + w * 0.12, -1.3, 0)), V(((i - 1) * 0.75 - w * 0.2, -2.7, 0.1))],
                     [0.08, 0.24, 0.02])
    return up


# ------------------------------------------------------------ blizzard
BLIZ_R = 4.25


def flake(name, size, m, parent):
    o = empty(name, parent=parent)
    for i in range(3):
        a = i * math.pi / 3
        d = V((math.cos(a), math.sin(a), 0)) * size
        tube('arm', [-d, d], [size * 0.11] * 2, m, o, bevel_res=1, res=1)
        for s in (-0.62, 0.62):
            for side in (-1, 1):
                aa = a + side * 0.8 + (0 if s > 0 else math.pi)
                c = d * s
                tube('bar', [c, c + V((math.cos(aa), math.sin(aa), 0)) * size * 0.32], [size * 0.07, size * 0.03], m, o, bevel_res=1, res=1)
    return o


def blizz_ground(root):
    frost = glow_mat('frost', '#8fd2ff', 0.9, edge=0.0, power=1.2, core='#d8f3ff', peak=0.42)
    line = emis('fline', '#d9f4ff', 1.1)
    ice = mat('gice', '#cbeeff', 0.1, emit='#4aa8f0', emit_strength=0.45, spec=1.0)
    rng = random.Random(31)
    cone('disc', BLIZ_R, BLIZ_R, 0.004, mat('fd', '#8ac8f5', 0.35, emit='#2f78c0', emit_strength=0.5, alpha=0.34), root, seg=80)
    for i in range(40):
        a, r = rng.uniform(0, TAU), BLIZ_R * math.sqrt(rng.random()) * 0.85
        sphere('patch', rng.uniform(0.35, 0.85), frost, root, (math.cos(a) * r, math.sin(a) * r, 0.0), (1, 1, 0.03))
    ring('edge', BLIZ_R, 0.06, line, root)
    for i in range(46):
        a = i * TAU / 46 + rng.uniform(-.05, .05)
        base = V((math.cos(a), math.sin(a), 0)) * (BLIZ_R - 0.08)
        out = V((math.cos(a), math.sin(a), 0))
        shard_mesh('edge', ice, root, base, out * 0.45 + V((0, 0, 1)), rng.uniform(0.28, 0.62), 0.09, back=0.05)
    for i in range(11):
        a, r = rng.uniform(0, TAU), BLIZ_R * math.sqrt(rng.random()) * 0.8
        flake('gf', rng.uniform(0.25, 0.45), line, root).location = (math.cos(a) * r, math.sin(a) * r, 0.02)
    return lambda f: None


def blizz_storm(root):
    snow = emis('snow', '#f4fbff', 1.25)
    wisp = glow_mat('wisp', '#bfe4ff', 1.1, edge=0.0, power=0.8, core='#ffffff')
    ice = mat('sice', '#d4f1ff', 0.1, emit='#6cc0ff', emit_strength=0.7, spec=1.0)
    cloud = glow_mat('cloud', '#8fa8cc', 0.9, edge=0.0, power=1.4, core='#cfe0f8', peak=0.26)
    rng = random.Random(17)
    flakes = [(flake('f', rng.uniform(0.11, 0.24), snow, root), rng.uniform(0, TAU), math.sqrt(rng.random()) * BLIZ_R * 0.96,
               rng.random(), rng.choice((1, 1, 2)), rng.uniform(0.5, 2.0)) for _ in range(62)]
    dots = [(sphere('d', rng.uniform(0.035, 0.07), snow, root, seg=8), rng.uniform(0, TAU), math.sqrt(rng.random()) * BLIZ_R,
             rng.random()) for _ in range(90)]
    shards = [(shard_mesh('s', ice, root, (0, 0, 0), (0.55, 0, -1), rng.uniform(0.3, 0.6), 0.055),
               rng.uniform(0, TAU), math.sqrt(rng.random()) * BLIZ_R * 0.9, rng.random()) for _ in range(20)]
    N = 9
    wisps = [(tube('w', [(i * 0.1, 0, 0) for i in range(N)], [0.1] * N, wisp, root),
              i * TAU / 9 + rng.uniform(-.2, .2), BLIZ_R * rng.uniform(0.3, 0.95), rng.uniform(0.3, 2.2)) for i in range(9)]
    clouds = []
    for i in range(12):
        a, r = rng.uniform(0, TAU), math.sqrt(rng.random()) * BLIZ_R * 0.8
        o, an = blob('c', rng.uniform(0.55, 1.0), cloud, root, rough=0.2, seed=i, sub=2, scale=(1, 1, 0.45))
        clouds.append((o, an, a, r))

    def up(f):
        t = f / 16
        for o, a, r, ph, turns, spin in flakes:
            h = (ph - t * turns) % 1
            aa = a + t * TAU / 8 * turns * 0 + (h - ph) * 1.6
            o.location = (math.cos(aa) * r, math.sin(aa) * r, 0.1 + h * 3.0)
            o.rotation_euler = (math.sin(h * TAU) * 0.8, math.cos(h * TAU * 1) * 0.6, h * TAU * 2)
        for o, a, r, ph in dots:
            h = (ph - t * 2) % 1
            aa = a + (h - ph) * 0.9
            o.location = (math.cos(aa) * r, math.sin(aa) * r, h * 3.2)
        for o, a, r, ph in shards:
            h = (ph - t) % 1
            o.location = (math.cos(a) * r + (h - 0.5) * -1.1, math.sin(a) * r, 0.15 + h * 3.0)
        for i, (w, a0, r, z) in enumerate(wisps):
            a = a0 + t * TAU / 9 * 3
            pts = [V((math.cos(a + k * 0.11) * r, math.sin(a + k * 0.11) * r, z + 0.25 * math.sin(k * 0.5 + i))) for k in range(N)]
            set_tube(w, pts, [0.005 + 0.12 * math.sin(math.pi * k / (N - 1)) for k in range(N)])
        for o, an, a, r in clouds:
            o.location = (math.cos(a) * r + math.sin(t * TAU + a) * 0.18, math.sin(a) * r, 2.9)
            an(t)
    return up


# ------------------------------------------------------------ lightning
def zip_seg(root):
    core = emis('zc', '#fffef0', 2.6)
    glow = glow_mat('zg', '#ffcc22', 1.3, edge=0.0, power=1.2, core='#fff5b0', peak=0.45)
    vio = emis('zv', '#b98cff', 1.9)
    N = 9
    a, b = (0, 0.8, 0), (0, -0.8, 0)
    main = zigzag('m', N, core, root)
    halo = zigzag('h', N, glow, root)
    sides = [zigzag('s', 6, vio if i else core, root) for i in range(3)]

    def up(f):
        rng = random.Random(300 + f)
        pts = jagged(a, b, N, 0.28, rng)
        set_tube(main, pts, [0.05] * N)
        set_tube(halo, pts, [0.16] * N)
        for s in sides:
            i = rng.randrange(1, N - 3)
            set_tube(s, jagged(pts[i], pts[i + 2] + V((rng.uniform(-.55, .55), 0, rng.uniform(-.4, .5))), 6, 0.1, rng, ends=False),
                     [0.03, 0.028, 0.022, 0.016, 0.012, 0.003])
    return up


def thunder_bolt(root):
    core = emis('tc', '#fffff2', 2.8)
    glow = glow_mat('tg', '#ffd02a', 1.3, edge=0.0, power=1.2, core='#fff6b8', peak=0.45)
    vio = emis('tv', '#bb8dff', 2.0)
    N = 16
    main = zigzag('m', N, core, root)
    halo = zigzag('h', N, glow, root)
    br = [zigzag('b', 6, vio if i % 2 else core, root) for i in range(6)]
    fl = sphere('flash', 1.0, glow_mat('tf', '#fff3a0', 2.0, edge=0.0, power=1.6), root)

    def up(f):
        rng = random.Random(500 + f)
        fade = [1.0, 1.0, 0.85, 1.0, 0.75, 0.5, 0.3, 0.14][f]
        pts = jagged((0, 0, 0), (rng.uniform(-.6, .6), 0, 8.6), N, 0.55, rng)
        pts[0] = V((0, 0, 0))
        set_tube(main, pts, [0.13 * fade] * N)
        set_tube(halo, pts, [0.42 * fade] * N)
        for b in br:
            i = rng.randrange(2, N - 2)
            end = pts[i] + V((rng.uniform(-1.6, 1.6), rng.uniform(-.6, .6), rng.uniform(-1.6, 0.3)))
            set_tube(b, jagged(pts[i], end, 6, 0.18, rng, ends=False),
                     [0.06 * fade, 0.05 * fade, 0.04 * fade, 0.03 * fade, 0.02 * fade, 0.004])
        s = max(0.001, (1.25 - f * 0.17))
        fl.scale = (s, s, s * 0.6)
    return up


def thunder_ground(root):
    core = emis('gc', '#fffbe0', 2.3)
    gold = emis('gg', '#ffc61f', 1.9)
    vio = emis('gv', '#b58cff', 1.8)
    wash = glow_mat('gw', '#ffd540', 1.0, edge=0.0, power=1.3, peak=0.24)
    R = 3.0
    w = sphere('w', R, wash, root, scale=(1, 1, 0.012))
    r1 = ring('r1', 1.0, 0.04, gold, root)
    arcs = [zigzag('a', 9, core if i % 3 == 0 else gold if i % 3 == 1 else vio, root) for i in range(16)]

    def up(f):
        rng = random.Random(700 + f)
        t = f / 7
        grow = min(1.0, 0.45 + t * 1.6)
        fade = 1.0 - max(0, t - 0.4) / 0.72
        w.scale = (grow, grow, 0.012 * fade)
        r1.scale = (R * grow, R * grow, 0.3)
        for i, o in enumerate(arcs):
            a = i * TAU / 16 + rng.uniform(-.25, .25)
            end = V((math.cos(a), math.sin(a), 0)) * R * grow * rng.uniform(0.75, 1.02)
            start = end * rng.uniform(0.0, 0.35)
            set_tube(o, jagged(start, end + V((0, 0, 0.02)), 9, 0.22, rng), [0.055 * fade] * 8 + [0.008])
    return up


def icicle(root):
    ice = mat('iice', '#d2f2ff', 0.06, emit='#3f9dff', emit_strength=0.55, spec=1.0)
    ice2 = mat('iice2', '#8fd0ff', 0.1, emit='#1f6fe0', emit_strength=0.65, spec=1.0)
    halo = glow_mat('ihalo', '#5fb8ff', 1.0, edge=0.0, power=2.0, peak=0.22)
    gold = emis('ig', '#fff08a', 2.2)
    vio = emis('iv', '#c29bff', 2.0)
    shard_mesh('main', ice, root, (0, 0, 0), (0, -1, 0), 1.55, 0.20, back=0.42)
    for i in range(3):
        a = i * TAU / 3 + 0.5
        o = V((math.cos(a) * 0.15, 0.20, math.sin(a) * 0.15))
        shard_mesh('side', ice2, root, o, (math.cos(a) * 0.25, -1, math.sin(a) * 0.25), 0.75, 0.09, back=0.35)
    sphere('h', 0.34, halo, root, scale=(1, 2.2, 1))
    arcs = [zigzag('a', 7, gold if i % 2 else vio, root) for i in range(4)]

    def up(f):
        rng = random.Random(900 + f)
        for o in arcs:
            a0 = rng.uniform(0, TAU)
            y0, y1 = rng.uniform(-0.6, 0.0), rng.uniform(0.2, 1.1)
            p0 = V((math.cos(a0) * 0.12, y0, math.sin(a0) * 0.12))
            a1 = a0 + rng.uniform(1.5, 3.5)
            p1 = V((math.cos(a1) * 0.32, y1, math.sin(a1) * 0.32))
            set_tube(o, jagged(p0, p1, 7, 0.13, rng), [0.028] * 6 + [0.006])
    return up


def shatter(root):
    ice = mat('xice', '#d8f4ff', 0.08, emit='#3f9dff', emit_strength=0.8, spec=1.0)
    puff = glow_mat('xp', '#a8dcff', 1.1, edge=0.0, power=1.4, core='#ffffff', peak=0.45)
    rng = random.Random(55)
    p = sphere('p', 1.0, puff, root)
    bits = [(shard_mesh('b', ice, root, (0, 0, 0), (0, 0, 1), rng.uniform(0.2, 0.45), 0.07),
             V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.3, 1))).normalized(), rng.uniform(0.7, 1.3)) for _ in range(20)]

    def up(f):
        t = (f + 0.5) / 8
        e = 1 - (1 - t) ** 2
        p.scale = (0.2 + 0.7 * e if t < 0.6 else max(0.001, 0.62 * (1 - t) * 2.5),) * 3
        for o, d, s in bits:
            pos = d * 1.15 * e * s
            pos.z -= 0.8 * t * t
            o.location = pos
            o.rotation_mode = 'QUATERNION'
            o.rotation_quaternion = V((0, 0, 1)).rotation_difference(d)
            o.scale = (max(0.001, 1 - t ** 2),) * 3
    return up


def spark(root):
    core = emis('kc', '#fffbe8', 2.4)
    gold = emis('kg', '#ffcf3a', 2.0)
    flash = glow_mat('kf', '#fff0b0', 1.8, edge=0.0, power=1.5)
    fl = sphere('f', 0.5, flash, root)
    rays = [tube('r', [(0, 0, 0), (1, 0, 0)], [0.05, 0.003], core if i % 2 else gold, root) for i in range(14)]
    rng = random.Random(66)
    dirs = [V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.6, 1))).normalized() for _ in rays]

    def up(f):
        t = (f + 0.7) / 6
        fl.scale = (max(0.001, 1.2 - t * 1.3),) * 3
        for r, d in zip(rays, dirs):
            set_tube(r, [d * (1.1 * t), d * (0.35 + 1.15 * t)], [max(0.001, 0.07 * (1 - t)), 0.002])
    return up


def paralyze(root):
    gold = emis('pg', '#fff08a', 2.4)
    vio = emis('pv', '#b98cff', 2.0)
    arcs = [zigzag('a', 7, gold if i % 2 else vio, root) for i in range(7)]

    def up(f):
        rng = random.Random(800 + f)
        for o in arcs:
            a0 = rng.uniform(0, TAU)
            z0 = rng.uniform(0.2, 2.4)
            a1 = a0 + rng.uniform(0.8, 2.0)
            r0 = 0.62 if z0 < 1.6 else 0.8
            p0 = V((math.cos(a0) * r0, math.sin(a0) * r0, z0))
            p1 = V((math.cos(a1) * r0, math.sin(a1) * r0, z0 + rng.uniform(-0.6, 0.6)))
            set_tube(o, jagged(p0, p1, 7, 0.17, rng, ends=False), [0.03] * 6 + [0.005])
    return up


def heal(root):
    green = emis('hg', '#6dff8e', 1.7)
    pale = emis('hp', '#eaffd8', 2.0)
    glow = glow_mat('hgl', '#3dff7a', 0.9, edge=0.0, power=1.4, peak=0.3)
    rng = random.Random(77)
    base = sphere('b', 1.0, glow, root, scale=(1, 1, 0.05))
    plus = []
    for i in range(9):
        a = i * TAU / 9 + rng.uniform(-.2, .2)
        o = empty('plus', parent=root)
        s = rng.uniform(0.10, 0.19)
        box('h', s * 2, 0.06, s * 0.68, green if i % 3 else pale, o, bevel=0.015)
        box('v', s * 0.68, 0.062, s * 2, green if i % 3 else pale, o, bevel=0.015)
        plus.append((o, a, rng.uniform(0.45, 0.95), rng.random()))
    r = ring('r', 1.0, 0.035, green, root)

    def up(f):
        t = f / 10
        base.scale = (1.0 * (1 - t) + 0.01, 1.0 * (1 - t) + 0.01, 0.05)
        k = 0.45 + 0.6 * t
        r.scale = (k, k, 0.3 * max(0.05, 1 - t))
        for o, a, rad, ph in plus:
            life = min(1, max(0, t * 1.5 - ph * 0.5))
            o.location = (math.cos(a) * rad, math.sin(a) * rad, 0.15 + life * 2.2)
            s = math.sin(math.pi * min(0.999, life * 0.92 + 0.04))
            o.scale = (max(0.001, s),) * 3
    return up


def heart(root):
    red = mat('hred', '#ff2d55', 0.22, emit='#b0001f', emit_strength=0.25, spec=0.8)
    gold = mat('hgold', '#ffc247', 0.3, metal=0.8)
    glint = emis('hgl', '#ffffff', 1.4)
    parts = [sphere('l', 0.26, None, loc=(-0.17, 0, 0.12)), sphere('r', 0.26, None, loc=(0.17, 0, 0.12))]
    bm = cone('tip', 0.01, 0.385, 0.56, None, loc=(0, 0, -0.165), seg=32)
    parts.append(bm)
    h = join_remesh('heartm', parts, 0.018, 8, red, root)
    h.scale = (1, 0.72, 1)
    sphere('g', 0.045, glint, root, (-0.2, -0.20, 0.22), (1, 0.6, 1.3))
    torus('halo', 0.55, 0.022, gold, root, (0, 0, -0.55))

    def up(f):
        root.rotation_euler.z = f / 16 * TAU
    return up


# ------------------------------------------------------------ icons (seen head on)
def icon_backdrop(root, c1, c2):
    cone('bg', 1.02, 1.02, 0.06, mat('ibg', c1, 0.6, emit=c1, emit_strength=0.55), root, (0, 0.55, 0), (math.radians(90), 0, 0), seg=48)
    sphere('inner', 0.86, glow_mat('iin', c2, 0.9, edge=0.0, power=1.3), root, (0, 0.45, 0), (1, 0.05, 1))
    torus('rim', 0.99, 0.07, mat('igold', '#ffc247', 0.3, metal=0.8), root, (0, 0.5, 0), (math.radians(90), 0, 0))


def side_view(root, build, rot, scale, loc=(0, 0, 0)):
    e = empty('h', loc, root)
    e.rotation_euler = rot
    e.scale = (scale,) * 3
    return build(e)


def icon_fireball(root):
    icon_backdrop(root, '#5a1606', '#ff6a14')
    side_view(root, fireball, (0, math.radians(35), math.radians(90)), 0.40, (-0.24, -0.1, -0.20))(1)


def icon_meteor(root):
    icon_backdrop(root, '#3a0c08', '#e0381a')
    u = side_view(root, meteor, (0, 0, 0), 0.36, (-0.22, -0.2, -0.24))
    u(1)
    e = bpy.data.objects['tail']
    e.rotation_euler = (math.radians(45), math.radians(48), 0)


def icon_beam(root):
    icon_backdrop(root, '#3c0640', '#d02cc0')
    e = empty('h', (0, 0, 0), root)
    e.rotation_euler = (0, math.radians(-38), math.radians(90))
    e.scale = (1.0, 1.0, 1.0)
    beam_seg(e)(0)
    side_view(root, beam_head, (0, 0, 0), 0.62, (-0.52, -0.3, -0.42))(1)


def icon_armor(root):
    icon_backdrop(root, '#08284a', '#2f9dff')
    ice = mat('aice', '#d2f2ff', 0.08, emit='#3f9dff', emit_strength=0.45, spec=1.0)
    ice2 = mat('aice2', '#86cbff', 0.1, emit='#1f6fe0', emit_strength=0.5, spec=1.0)
    pts = [(-0.52, 0.34), (-0.26, 0.52), (0, 0.44), (0.26, 0.52), (0.52, 0.34), (0.42, -0.18), (0, -0.60), (-0.42, -0.18)]
    verts = [(x, -0.08, z) for x, z in pts] + [(0, -0.34, 0.06)]
    mesh_obj('shield', verts, [(i, (i + 1) % 8, 8) for i in range(8)], ice, root, False)
    for x, z in pts:
        shard_mesh('s', ice2, root, (x, -0.05, z), (x, -0.2, z), 0.40, 0.09, back=0.2)


def icon_steam(root):
    icon_backdrop(root, '#23324a', '#7fb0d8')
    m = mat('puf', '#eef6ff', 0.8, emit='#9db8d8', emit_strength=0.35)
    for x, z, r in ((-0.55, -0.34, 0.14), (-0.33, -0.20, 0.21), (-0.04, -0.02, 0.29), (0.34, 0.20, 0.36), (0.36, -0.16, 0.23),
                    (0.02, 0.33, 0.21)):
        sphere('p', r, m, root, (x, -0.2 - r * 0.3, z))
    fm = emis('sf', '#ff8a2a', 1.6)
    shard_mesh('flame', fm, root, (-0.60, -0.5, -0.45), (-0.3, 0, 1), 0.34, 0.11)


def icon_blizzard(root):
    icon_backdrop(root, '#0a2350', '#3f8cff')
    f = flake('f', 0.66, emis('wf', '#eefaff', 1.2), root)
    f.rotation_euler = (math.radians(90), 0, 0)
    f.location = (0, -0.25, 0)
    for x, z in ((-0.5, 0.45), (0.55, 0.35), (0.48, -0.5), (-0.55, -0.4)):
        g = flake('g', 0.17, emis('wg', '#bfe6ff', 1.1), root)
        g.rotation_euler = (math.radians(90), 0.3, 0)
        g.location = (x, -0.3, z)


def bolt_shape(root, m, pts, depth, loc=(0, 0, 0), scale=1.0):
    n = len(pts)
    verts = [(x * scale, y, z * scale) for y in (-depth, 0) for x, z in pts]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    faces += [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    return mesh_obj('boltshape', verts, faces, m, root, False, loc)


BOLT = [(0.10, 0.70), (-0.34, -0.04), (-0.05, -0.02), (-0.20, -0.70), (0.34, 0.12), (0.05, 0.11), (0.34, 0.70)]


def icon_zipzap(root):
    icon_backdrop(root, '#4a3000', '#ffb000')
    gold = mat('zb', '#ffe04a', 0.25, emit='#ffc400', emit_strength=0.7)
    b = bolt_shape(root, gold, BOLT, 0.2, (0.06, -0.2, 0))
    b.rotation_euler = (0, math.radians(48), 0)
    w = emis('zw', '#fff6c0', 1.5)
    for z, L, x in ((0.38, 0.45, -0.72), (0.12, 0.34, -0.74), (-0.14, 0.24, -0.66)):
        tube('speed', [(x, -0.4, z - 0.2), (x + L, -0.4, z - 0.2)], [0.008, 0.05], w, root)


def icon_thunderclap(root):
    icon_backdrop(root, '#2a1250', '#8a4cff')
    cl = mat('cl', '#b9aede', 0.8, emit='#5a4a90', emit_strength=0.35)
    for x, z, r in ((-0.36, 0.34, 0.24), (-0.06, 0.46, 0.33), (0.30, 0.36, 0.26), (0.06, 0.26, 0.25)):
        sphere('c', r, cl, root, (x, -0.1, z))
    gold = mat('tb', '#ffe04a', 0.25, emit='#ffc400', emit_strength=0.8)
    bolt_shape(root, gold, BOLT, 0.18, (0.02, -0.42, -0.24), 0.78)
    for s in (-1, 1):
        tube('spark', [(0.20 * s, -0.5, -0.66), (0.62 * s, -0.5, -0.52)], [0.05, 0.006], emis('ts', '#fff2a0', 1.7), root)


def icon_icicles(root):
    icon_backdrop(root, '#1a1a58', '#5a6cff')
    ice = mat('cice', '#dcf5ff', 0.06, emit='#3f9dff', emit_strength=0.5, spec=1.0)
    for a in (-42, 0, 42):
        r = math.radians(a)
        d = V((math.sin(r), 0, math.cos(r)))
        shard_mesh('i', ice, root, d * 0.12 + V((0, -0.3, -0.38)), d, 0.95 if a == 0 else 0.86, 0.14, back=0.18)
    gold = emis('cg', '#fff08a', 2.0)
    rng = random.Random(4)
    for i in range(3):
        o = zigzag('z', 6, gold, root)
        set_tube(o, jagged((-0.62 + i * 0.3, -0.7, -0.45 + 0.1 * i), (0.0 + i * 0.3, -0.7, 0.2 - 0.2 * i), 6, 0.14, rng), [0.02] * 6)


# name: (width, height, ppu, frames, dirs, builder, extra)
FX = {
    'wave': (420, 420, 40, 6, 16, wave, {}), 'silenced': (96, 96, 56, 6, 1, silenced, {}),
    'orb_fire': (64, 64, 72, 8, 1, orb_fire, {}), 'orb_ice': (64, 64, 72, 8, 1, orb_ice, {}),
    'orb_light': (64, 64, 72, 8, 1, orb_light, {}),
    'bolt_fire': (128, 128, 52, 4, 16, bolt_fire, {}), 'fireball': (224, 224, 38, 8, 16, fireball, {}),
    'explosion': (256, 256, 36, 12, 1, explosion, {}), 'meteor': (256, 256, 36, 6, 16, meteor, {}),
    'meteor_mark': (192, 144, 40, 8, 1, meteor_mark, {}), 'crater': (192, 144, 40, 1, 1, crater, {}),
    'rune': (128, 96, 44, 1, 1, rune, {}), 'shadow': (64, 48, 36, 1, 1, shadow, {}),
    'beam_seg': (128, 128, 44, 4, 16, beam_seg, {}), 'beam_head': (112, 112, 44, 4, 1, beam_head, {}),
    'steam': (320, 256, 32, 12, 16, steam, {'offset': 3.1}),
    'blizz_ground': (288, 208, 32, 1, 1, blizz_ground, {}), 'blizz_storm': (288, 272, 32, 16, 1, blizz_storm, {'target': 1.2}),
    'zip_seg': (128, 128, 44, 4, 16, zip_seg, {}),
    'thunder_bolt': (192, 352, 36, 8, 1, thunder_bolt, {'target': 5.4}),
    'thunder_ground': (256, 192, 40, 8, 1, thunder_ground, {}),
    'icicle': (128, 128, 48, 4, 16, icicle, {}), 'shatter': (112, 112, 40, 8, 1, shatter, {}),
    'spark': (112, 112, 36, 6, 1, spark, {}), 'paralyze': (112, 160, 46, 6, 1, paralyze, {'target': 1.3}),
    'heal': (128, 160, 44, 10, 1, heal, {'target': 1.2}), 'heart': (80, 80, 56, 16, 1, heart, {}),
}
def orb_up(root, build, frame):
    e = empty('o', (0, -0.15, -0.04), root)
    e.scale = (2.1,) * 3
    build(e)(frame)


def icon_fire(root):
    icon_backdrop(root, '#7a1e04', '#ff7a1a')
    orb_up(root, orb_fire, 3)


def icon_ice(root):
    icon_backdrop(root, '#0a3560', '#3fbcff')
    orb_up(root, orb_ice, 1)


def icon_light(root):
    icon_backdrop(root, '#5a4200', '#ffc400')
    orb_up(root, orb_light, 2)


ICONS = {'fireball': icon_fireball, 'meteor': icon_meteor, 'beam': icon_beam, 'armor': icon_armor, 'steam': icon_steam,
         'blizzard': icon_blizzard, 'zipzap': icon_zipzap, 'thunderclap': icon_thunderclap, 'icicles': icon_icicles,
         'deafen': icon_deafen, 'fire': icon_fire, 'ice': icon_ice, 'light': icon_light}


def main():
    global OUT
    OUT = os.path.abspath(sys.argv[1])
    os.makedirs(OUT, exist_ok=True)
    only = sys.argv[2:]
    for name, (w, h, ppu, frames, dirs, build, extra) in FX.items():
        if only and name not in only:
            continue
        run(name, w, h, ppu, frames, dirs, build, target=extra.get('target', 0.0), offset=extra.get('offset', 0.0),
            samples=12 if name.startswith(('steam', 'blizz', 'explosion')) else 16)
    for name, build in ICONS.items():
        if only and 'icons' not in only and 'icon_' + name not in only:
            continue
        setup(160, 160, 160 / 2.16, 0.0, 24, elev=0.0)
        root = empty('fxroot')
        build(root)
        render(f'{OUT}/icon_{name}.png')
        print('DONE icon', name, flush=True)


if __name__ == '__main__':
    main()
