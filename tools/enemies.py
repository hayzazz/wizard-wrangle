"""The armies of the wave mode: peasants, goblins, orcs, the castle and dragons. 8 angles each, 16 for the five bosses.
usage: python enemies.py OUT PART NPARTS [name ...]      (PART counts from 0; run several parts at once to go faster)
       python enemies.py OUT look [name ...]             (one picture per model and animation, to check the look)
Front of every model is -Y and its right hand is -X, like the wizard. pack_enemies.py turns the frames into the atlas."""
import sys, os, math, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from lib import *

V = Vector
TAU = math.tau
UP = V((0, 0, 1))
rad = math.radians


# ---------------------------------------------------------------- materials
def M(name):
    c = dict(
        crimson=('#c42636', 0.72, 0, 0.14), cream=('#f0e2bf', 0.75, 0, 0.14), gold=('#ffc247', 0.32, 0.7, 0.06),
        steel=('#c3cddd', 0.30, 0.55, 0.05), dsteel=('#76819a', 0.36, 0.55, 0.08), skin=('#f2b592', 0.52, 0, 0), nose=('#ec9c80', 0.45, 0, 0),
        leather=('#7a4522', 0.55, 0, 0.25), dark=('#3a2117', 0.6, 0, 0.2), wood=('#b87a40', 0.7, 0, 0.4), dwood=('#80522d', 0.75, 0, 0.4),
        dun=('#a8834e', 0.85, 0, 0.3), olive=('#6d8038', 0.85, 0, 0.3), brown=('#6f4a2c', 0.85, 0, 0.3), straw=('#e8c25a', 0.9, 0, 0.8),
        forest=('#2f7a3e', 0.78, 0, 0.2), dforest=('#205a30', 0.8, 0, 0.2), hair=('#7a4320', 0.7, 0, 0.2), white=('#f4efe6', 0.65, 0, 0.16),
        purple=('#6d2fa8', 0.68, 0, 0.14), plum=('#4b1d78', 0.72, 0, 0.14), horse=('#8a5230', 0.6, 0, 0.08), mane=('#2f1c14', 0.7, 0, 0.3),
        whorse=('#efe9e2', 0.6, 0, 0.06), wmane=('#cfc4d6', 0.7, 0, 0.3), rope=('#d3b27a', 0.9, 0, 0.6), stone=('#8b8794', 0.9, 0, 0.7),
        velvet=('#a01830', 0.8, 0, 0.14), black=('#120a08', 0.3, 0, 0), ermine=('#fbf6ec', 0.85, 0, 0.3),
        scale=('#d23a2a', 0.5, 0, 0.35), dscale=('#8f1d24', 0.55, 0, 0.35), belly=('#ffd27a', 0.6, 0, 0.12), wing=('#ff8a2a', 0.6, 0, 0.1),
        horn=('#fbe9c4', 0.45, 0, 0.12), mouth=('#7a1026', 0.5, 0, 0),
        goblin=('#c6da5c', 0.5, 0, 0.05), dgoblin=('#93ab38', 0.55, 0, 0.05), orc=('#2f6b34', 0.5, 0, 0.08), dorc=('#1d4823', 0.55, 0, 0.08),
        iron=('#565c70', 0.42, 0.5, 0.2), rust=('#a06a4a', 0.6, 0.35, 0.35), fur=('#6e5945', 0.95, 0, 0.9), dfur=('#3f342e', 0.95, 0, 0.9), bone=('#efe3c4', 0.6, 0, 0.2),
        rag=('#8d5a3a', 0.9, 0, 0.4), drake=('#c98432', 0.5, 0, 0.35), ddrake=('#7f4a1e', 0.55, 0, 0.35), dbelly=('#ffe9b0', 0.6, 0, 0.12), dfin=('#e2502c', 0.6, 0, 0.1),
        wyvern=('#5a4bb0', 0.5, 0, 0.35), dwyvern=('#352a78', 0.55, 0, 0.35), wbelly=('#d9c4f5', 0.6, 0, 0.12), wfin=('#e05aa8', 0.6, 0, 0.1),
    )[name]
    return mat('e_' + name, c[0], c[1], metal=c[2], bump=c[3], bump_scale=22)


def shine(name, color, k):
    return mat('e_' + name, color, 0.2, emit=color, emit_strength=k)


# ---------------------------------------------------------------- builders
def limb(name, r0, r1, m, parent, belly=0.0):
    """A sleeve or leg of length 1 that `put` stretches between two points."""
    o = lathe(name, [(0, r0), (0.5, (r0 + r1) / 2 + belly), (1, r1)], m, parent, 20)
    o.rotation_mode = 'QUATERNION'
    return o


def put(o, a, b):
    a, b = V(a), V(b)
    d = b - a
    o.location = a
    o.rotation_quaternion = UP.rotation_difference(d.normalized())
    o.scale = (1, 1, max(0.05, d.length))


def aim(e, d, roll=0.0):
    e.rotation_mode = 'QUATERNION'
    from mathutils import Quaternion
    e.rotation_quaternion = UP.rotation_difference(V(d).normalized()) @ Quaternion(UP, roll)


def plate(name, pts, depth, m, parent, loc=(0, 0, 0), dome=0.0):
    """A flat outline in XZ, thick along Y, bulging towards -Y."""
    n = len(pts)
    verts = [V((x, 0, z)) for x, z in pts] + [V((x, -depth, z)) for x, z in pts] + [V((0, -depth - dome, sum(p[1] for p in pts) / n))]
    faces = [tuple(range(n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [(i + n, (i + 1) % n + n, 2 * n) for i in range(n)]
    return mesh_obj(name, verts, faces, m, parent, False, loc)


HEATER = [(-0.40, 0.42), (0, 0.48), (0.40, 0.42), (0.40, 0.02), (0.24, -0.34), (0, -0.56), (-0.24, -0.34), (-0.40, 0.02)]


def heater(parent, m1, m2, k=1.0):
    pts = [(x * k, z * k) for x, z in HEATER]
    plate('rim', [(x * 1.13, z * 1.12) for x, z in pts], 0.06, M('gold'), parent, (0, 0.02, 0))
    plate('face', pts, 0.09, m1, parent, (0, 0, 0), 0.07)
    box('bar', 0.13 * k, 0.05, 0.92 * k, m2, parent, (0, -0.125, -0.03), bevel=0.02)
    box('bar', 0.72 * k, 0.05, 0.13 * k, m2, parent, (0, -0.128, 0.10 * k), bevel=0.02)
    sphere('boss', 0.085, M('gold'), parent, (0, -0.17, 0.10 * k))


def roundel(parent):
    r = (rad(90), 0, 0)
    cone('rim', 0.40, 0.40, 0.10, M('dsteel'), parent, (0, 0, 0), r, seg=32)
    cone('face', 0.35, 0.35, 0.10, M('crimson'), parent, (0, -0.03, 0), r, seg=32)
    box('bar', 0.13, 0.05, 0.66, M('cream'), parent, (0, -0.085, 0), bevel=0.02)
    sphere('boss', 0.12, M('steel'), parent, (0, -0.09, 0), (1, 0.7, 1))


def sword(parent, k=1.0):
    plate('blade', [(-0.085 * k, 0.12), (0.085 * k, 0.12), (0.075 * k, 0.88 * k), (0, 1.08 * k), (-0.075 * k, 0.88 * k)], 0.05, M('steel'), parent, (0, 0.025, 0), 0.02)
    box('guard', 0.40 * k, 0.09, 0.09, M('gold'), parent, (0, 0, 0.11), bevel=0.03)
    cone('grip', 0.045, 0.045, 0.26, M('leather'), parent, (0, 0, -0.03), seg=12)
    sphere('pommel', 0.075, M('gold'), parent, (0, 0, -0.18))


def pole(parent, lo, hi, r=0.042, m='wood'):
    cone('pole', r, r, hi - lo, M(m), parent, (0, 0, (lo + hi) / 2), seg=12, smooth=True)


def lance(parent, stripe, k=1.0):
    n = 9
    for i in range(n):
        a, b = -0.45 + 2.35 * i / n * k, -0.45 + 2.35 * (i + 1) / n * k
        cone('lance', 0.085 - 0.045 * i / n, 0.085 - 0.045 * (i + 1) / n, b - a, stripe if i % 2 else M('cream'), parent, (0, 0, (a + b) / 2), seg=14, smooth=True)
    cone('vamp', 0.19, 0.07, 0.20, M('gold'), parent, (0, 0, 0.16), seg=20)
    cone('tip', 0.055, 0.0, 0.26, M('steel'), parent, (0, 0, 1.90 * k + 0.12), seg=10)


def face(h, moustache=None, brow='hair', angry=0.03):
    """h = the head's empty, centred in the middle of the head."""
    sphere('skull', 0.47, M('skin'), h, scale=(1.03, 0.96, 0.95), seg=32)
    sphere('jaw', 0.30, M('skin'), h, (0, -0.11, -0.20), (1.25, 1.0, 0.8), seg=24)
    for s in (-1, 1):
        x = 0.175 * s
        sphere('eye', 0.105, mat('e_eye', '#fbf8f2', 0.25, emit='#fbf8f2', emit_strength=0.12), h, (x, -0.405, 0.0), (1, 0.6, 1.15))
        sphere('iris', 0.066, M('black'), h, (x - 0.012 * s, -0.462, -0.005), (1, 0.45, 1.2))
        sphere('glint', 0.022, shine('glint', '#ffffff', 1.4), h, (x - 0.04, -0.492, 0.03))
        tube('brow', [(0.07 * s, -0.47, 0.135 - angry), (0.18 * s, -0.47, 0.17), (0.30 * s, -0.38, 0.165)], [0.028, 0.045, 0.012], M(brow), h, res=5)
        sphere('ear', 0.10, M('skin'), h, (0.48 * s, 0.0, -0.05), (0.5, 0.8, 1.1))
        sphere('blush', 0.085, mat('e_blush', '#ee8a78', 0.6), h, (0.285 * s, -0.36, -0.14), (1, 0.35, 0.75))
        if moustache:
            tube('stache', [(0.01 * s, -0.485, -0.175), (0.15 * s, -0.49, -0.20), (0.29 * s, -0.41, -0.16)], [0.05, 0.06, 0.006], M(moustache), h, res=5)
    sphere('nose', 0.095, M('nose'), h, (0, -0.475, -0.09), (1.05, 1, 0.95))
    if not moustache:
        tube('mouth', [(-0.09, -0.435, -0.245), (0, -0.455, -0.225), (0.09, -0.435, -0.245)], [0.012, 0.02, 0.012], M('dark'), h, res=5)


def great_helm(h, plume, crownlet=False):
    lathe('helm', [(-0.40, 0.38), (-0.36, 0.44), (-0.05, 0.50), (0.02, 0.515), (0.06, 0.50), (0.28, 0.47), (0.42, 0.34), (0.50, 0.03)], M('steel'), h, 40)
    torus('band', 0.505, 0.035, M('gold'), h, (0, 0, 0.17), seg=40)
    box('slit', 0.60, 0.22, 0.15, M('black'), h, (0, -0.41, 0.035), bevel=0.05)
    for s in (-1, 1):
        sphere('eye', 0.062, shine('hotwhite', '#fffbe8', 0.9), h, (0.14 * s, -0.515, 0.03), (1.15, 0.4, 0.85))
        for k in range(3):
            sphere('hole', 0.024, M('black'), h, (0.12 * s + 0.06 * s * (k % 2), -0.46 + 0.02 * k, -0.13 - 0.075 * k), seg=8)
    box('ridge', 0.07, 0.07, 0.42, M('gold'), h, (0, -0.49, -0.13), (rad(-9), 0, 0), bevel=0.02)
    tube('plume', [(0, 0.02, 0.48), (0, -0.02, 0.72), (0, 0.24, 0.86), (0, 0.50, 0.62), (0, 0.56, 0.32)], [0.05, 0.13, 0.17, 0.14, 0.02], plume, h, bevel_res=4)
    if crownlet:
        crown(h, 0.29, 0.44, 0.16, 7)


def crown(h, z, r, tall, n, jewels=False):
    lathe('crown', [(z, r), (z, r + 0.05), (z + tall * 0.55, r + 0.075), (z + tall * 0.55, r + 0.02)], M('gold'), h, 40)
    for i in range(n):
        a = i * TAU / n
        x, y = (r + 0.05) * math.sin(a), -(r + 0.05) * math.cos(a)
        cone('spike', 0.085, 0.015, tall * 0.8, M('gold'), h, (x * 1.03, y * 1.03, z + tall * 0.85), seg=8)
        sphere('ball', 0.045, M('gold'), h, (x * 1.05, y * 1.05, z + tall * 1.3), seg=12)
        if jewels:
            ico('gem', 0.062, shine('ruby' if i % 2 else 'sapph', '#ff3355' if i % 2 else '#47c4ff', 0.7), h, (x * 1.09, y * 1.09, z + tall * 0.30), sub=1)


# ---------------------------------------------------------------- a man
REST = dict(bob=0, lean=0, twist=0, roll=0, hp=-7, hy=0, jump=0, lf=(0, 0), rf=(0, 0), rh=(-0.52, -0.30, 0.86), lh=(0.52, -0.30, 0.86),
            wd=(0, -0.2, 1), wr=0.0, sd=(0.45, -1, 0.1), draw=0.0, arrow=True, pitch=0, arm=0.0, wheel=0.0, jaw=0.0, flap=0.0, fold=0.0, neck=0.0, legs=None)


class Man:
    HEAD = V((0, 0, 1.60))
    SH = V((0.34, 0, 1.10))                  # the left shoulder
    THICK = 1.0                              # arms and legs

    def __init__(self, parent=None, riding=False):
        self.root = parent or empty('root')
        self.riding = riding
        self.body = empty('body', parent=self.root)
        self.head = empty('head', self.HEAD, self.body)
        self.weapon = empty('weapon', parent=self.body)
        self.shield = None
        self.string = None
        self.loads = []                       # hidden once thrown (arrow=False)
        self.carry = None                     # what the left hand throws
        self.dress()

    def torso(self, m, skirt=None, belt='leather', wide=1.0):
        b = self.body
        lathe('torso', [(0.50, 0.33), (0.56, 0.40), (0.80, 0.39), (1.02, 0.37), (1.16, 0.31), (1.26, 0.16)], m, b, 40, lambda r, z, p: r * wide)
        if skirt:
            lathe('skirt', [(0.34, 0.47), (0.36, 0.49), (0.55, 0.43), (0.72, 0.39)], skirt, b, 48, lambda r, z, p: r * wide * (1 + 0.05 * math.sin(8 * p) * (0.75 - z) * 2))
        lathe('belt', [(0.67, 0.38), (0.68, 0.425), (0.77, 0.42), (0.78, 0.38)], M(belt), b, 40, lambda r, z, p: r * wide)
        box('buckle', 0.13, 0.06, 0.12, M('gold'), b, (0, -0.42 * wide, 0.725), bevel=0.02)

    def limbs(self, sleeve, leg, boot, hand='skin', puff=0.0):
        self.arms, self.legs = {}, {}
        for side, s in (('R', -1), ('L', 1)):
            k, at = self.THICK, V((self.SH.x * s, self.SH.y, self.SH.z))
            a = limb('arm', (0.125 + puff) * k, 0.115 * k, M(sleeve), self.body)
            sphere('shoulder', (0.15 + puff) * k, M(sleeve), self.body, at)
            h = sphere('hand', 0.115 * k, M(hand), self.body)
            self.arms[side] = (a, h, at)
            f = empty('foot', (0.19 * s, 0, 0), self.root)
            sphere('boot', 1.0, M(boot), f, (0, -0.07, 0.10), (0.135 * k, 0.215 * k, 0.115))
            self.legs[side] = (limb('leg', 0.15 * k, 0.115 * k, M(leg), self.root), f, s)

    def apply(self, p):
        b = self.body
        b.location = (0, 0, p['bob'] + p['jump'])
        b.rotation_euler = (rad(p['lean']), rad(p['roll']), rad(p['twist']))
        self.head.rotation_euler = (rad(p['hp']), 0, rad(p['hy']))
        for side, key in (('R', 'rh'), ('L', 'lh')):
            a, h, sh = self.arms[side]
            put(a, sh, p[key]); h.location = p[key]
        for side, key in (('L', 'lf'), ('R', 'rf')):
            leg, f, s = self.legs[side]
            if self.riding:
                k = V((0.47 * s, -0.16, 0.18))
                put(leg, (0.24 * s, 0, 0.52), k); f.location = k + V((0, 0.02, -0.16))
                continue
            y, z = p[key]
            f.location = (0.19 * s, y, z + p['jump'])
            f.rotation_euler = (rad(-60 * z), 0, 0)
            put(leg, (0.17 * s, y * 0.2, 0.60 + p['bob'] + p['jump']), (0.19 * s, y, 0.12 + z + p['jump']))
        self.weapon.location = p['rh']
        aim(self.weapon, p['wd'], p['wr'])
        if self.shield:
            self.shield.location = V(p['lh']) + V(p['sd']).normalized() * 0.10
            self.shield.rotation_mode = 'QUATERNION'
            self.shield.rotation_quaternion = V((0, -1, 0)).rotation_difference(V(p['sd']).normalized())
        if self.string:
            self.pull(p)
        for o in self.loads:
            o.hide_render = not p['arrow']
        if self.carry:
            self.carry.location = V(p['lh']) + V((0.02, -0.04, 0.24))
            for o in self.carry.children:
                o.hide_render = not p.get('load')

    def frames(self):
        raise NotImplementedError


def stride(t, reach=0.21, lift=0.13):
    s, c = math.sin(t * TAU), math.cos(t * TAU)
    return dict(lf=(-reach * s, max(0, c) * lift), rf=(reach * s, max(0, -c) * lift), bob=0.055 * abs(c), roll=5 * s, twist=5 * s, lean=7)


def walk(n, **kw):
    out = []
    for i in range(n):
        p = {**stride(i / n), **{k: (v(i / n) if callable(v) else v) for k, v in kw.items()}}
        out.append(p)
    return out


sway = lambda x, y, z, k=0.06: (lambda t: (x, y + k * math.sin(t * TAU), z + 0.03 * abs(math.cos(t * TAU))))

THRUST = [dict(lean=-8, twist=-28, rh=(-0.50, 0.16, 0.92), lh=(0.06, -0.42, 0.96), wd=(0.30, -1, 0.10), lf=(-0.12, 0), rf=(0.18, 0)),
          dict(lean=-12, twist=-36, rh=(-0.50, 0.26, 0.96), lh=(0.02, -0.38, 1.00), wd=(0.34, -1, 0.10), lf=(-0.10, 0), rf=(0.20, 0), hp=-10),
          dict(lean=20, twist=16, rh=(-0.30, -0.62, 0.90), lh=(0.14, -0.72, 0.92), wd=(0.02, -1, -0.02), lf=(-0.32, 0), rf=(0.24, 0), hp=-16),
          dict(lean=9, twist=4, rh=(-0.42, -0.36, 0.88), lh=(0.20, -0.52, 0.90), wd=(0.10, -1, 0.22), lf=(-0.16, 0), rf=(0.12, 0))]
SWING = [dict(lean=-7, twist=-24, rh=(-0.66, 0.02, 1.36), wd=(-0.35, 0.35, 1), lf=(-0.10, 0), rf=(0.14, 0)),
         dict(lean=-13, twist=-36, rh=(-0.62, 0.16, 1.52), wd=(-0.25, 0.85, 0.7), lf=(-0.10, 0), rf=(0.18, 0), hp=-10),
         dict(lean=20, twist=30, rh=(-0.20, -0.66, 0.86), wd=(0.55, -1, -0.05), lf=(-0.28, 0), rf=(0.20, 0), hp=-16),
         dict(lean=10, twist=18, rh=(-0.12, -0.56, 0.76), wd=(0.9, -0.7, -0.15), lf=(-0.18, 0), rf=(0.12, 0))]


SLAM = [dict(lh=(0.62, -0.26, 0.86), rh=(-0.66, -0.20, 1.22), wd=(-0.1, 0.1, 1), lean=-5),
        dict(rh=(-0.50, -0.16, 1.66), lh=(0.46, -0.20, 1.60), wd=(0.05, 0.15, 1), lean=-13, hp=-14, jump=0.05),
        dict(rh=(-0.46, -0.14, 1.78), lh=(0.42, -0.18, 1.72), wd=(0.05, 0.35, 1), lean=-17, hp=-16, jump=0.18, lf=(0, 0.05), rf=(0, 0.05)),
        dict(rh=(-0.34, -0.72, 0.72), lh=(0.20, -0.74, 0.86), wd=(0.05, -0.75, 0.55), lean=22, hp=-18),
        dict(rh=(-0.52, -0.52, 0.80), lh=(0.50, -0.42, 0.86), wd=(0, -0.45, 1), lean=10, hp=-10)]
THROW = [dict(lean=-8, twist=-20, rh=(-0.62, 0.10, 1.30), lh=(0.46, -0.44, 1.02), lf=(-0.10, 0), rf=(0.14, 0)),
         dict(lean=-14, twist=-38, rh=(-0.60, 0.34, 1.62), lh=(0.36, -0.56, 1.16), lf=(-0.16, 0.05), rf=(0.18, 0), hp=-10),
         dict(lean=18, twist=28, rh=(-0.30, -0.62, 1.42), lh=(0.54, 0.06, 0.88), lf=(-0.28, 0), rf=(0.20, 0), hp=-16, arrow=False),
         dict(lean=12, twist=18, rh=(-0.10, -0.56, 0.86), lh=(0.52, -0.02, 0.84), lf=(-0.18, 0), rf=(0.12, 0), arrow=False)]


def tilted(head, back=20):
    """A holder for a hat, tipped back so that the face can be seen from above."""
    e = empty('hat', (0, 0.07, 0.05), head)
    e.rotation_euler = (rad(-back), 0, 0)
    return e


class Peasant(Man):
    """Militia with a pitchfork."""
    def dress(self):
        self.torso(M('dun'), M('dun'), 'rope')
        self.limbs('cream', 'brown', 'dark')
        face(self.head, 'hair')
        h = tilted(self.head)
        lathe('brim', [(0.17, 0.72), (0.20, 0.73), (0.26, 0.56), (0.33, 0.47)], M('straw'), h, 48, lambda r, z, p: r * (1 + 0.035 * math.sin(5 * p)))
        lathe('crown', [(0.28, 0.46), (0.50, 0.40), (0.62, 0.26), (0.66, 0.02)], M('straw'), h, 40)
        torus('hatband', 0.455, 0.045, M('crimson'), h, (0, 0, 0.33), seg=36)
        sphere('patch', 0.12, M('olive'), self.body, (0.18, -0.38, 0.95), (1, 0.3, 1))
        w = self.weapon
        pole(w, -0.75, 0.78)
        tube('bar', [(-0.17, 0, 0.86), (0, 0, 0.77), (0.17, 0, 0.86)], [0.04] * 3, M('dsteel'), w, res=6)
        for x in (-0.17, 0, 0.17):
            cone('tine', 0.036, 0.008, 0.42, M('steel'), w, (x, 0, 1.04), seg=8)

    def frames(self):
        return dict(walk=walk(6, rh=sway(-0.46, -0.34, 0.92), lh=(0.12, -0.50, 0.98), wd=(0.28, -0.75, 0.75)), attack=THRUST)


class Torcher(Man):
    """Militia with a burning torch."""
    def dress(self):
        self.torso(M('olive'), M('olive'), 'leather')
        self.limbs('olive', 'dun', 'leather')
        face(self.head, None)
        h = self.head
        sphere('cap', 0.51, M('brown'), h, (0, 0.05, 0.08), (1.02, 1, 0.95), seg=32)
        sphere('flop', 0.20, M('brown'), h, (0.20, 0.28, 0.46), (1.2, 1.1, 0.8))
        box('patch', 0.18, 0.04, 0.18, M('crimson'), self.body, (-0.16, -0.385, 0.98), (0, 0.2, 0), bevel=0.02)
        for i in range(7):                       # a fringe under the cap
            a = (i - 3) * 0.30
            sphere('fringe', 0.085, M('hair'), h, (0.44 * math.sin(a), -0.42 * math.cos(a), 0.20), (1, 0.6, 1.2), seg=12)
        w = self.weapon
        pole(w, -0.28, 0.42, 0.05, 'dwood')
        cone('cloth', 0.075, 0.13, 0.22, M('dark'), w, (0, 0, 0.50), seg=12)
        self.fl = [sphere('fl', 0.17, shine('f1', '#ff7a1c', 1.5), w, (0, 0, 0.68), (1, 1, 1.15), seg=16),
                   cone('ft', 0.155, 0, 0.44, shine('f1', '#ff7a1c', 1.5), w, (0, 0, 0.92), seg=14, smooth=True),
                   sphere('fc', 0.105, shine('f2', '#ffe27a', 1.9), w, (0, -0.10, 0.68), (1, 1, 1.4), seg=14)]

    def frames(self):
        return dict(walk=walk(6, rh=sway(-0.60, -0.26, 1.10), lh=sway(0.50, -0.20, 0.78, -0.16), wd=(-0.12, -0.25, 1)), attack=SWING)


class Soldier(Man):
    """Foot soldier: kettle hat, red and cream tabard, spear and round shield."""
    def dress(self):
        self.torso(M('crimson'), M('crimson'))
        plate('tab', [(-0.15, 1.10), (0.15, 1.10), (0.17, 0.80), (-0.17, 0.80)], 0.03, M('cream'), self.body, (0, -0.375, 0), 0.02)
        plate('tab', [(-0.17, 0.66), (0.17, 0.66), (0.19, 0.36), (-0.19, 0.36)], 0.03, M('cream'), self.body, (0, -0.445, 0), 0.02)
        self.limbs('dsteel', 'brown', 'leather', 'leather')
        torus('mail', 0.32, 0.085, M('dsteel'), self.body, (0, 0, 1.17), seg=36)
        face(self.head, 'hair')
        h = tilted(self.head)
        lathe('kettle', [(0.15, 0.63), (0.185, 0.645), (0.24, 0.53), (0.38, 0.49), (0.53, 0.36), (0.62, 0.15), (0.64, 0.02)], M('steel'), h, 48)
        torus('rim', 0.635, 0.032, M('dsteel'), h, (0, 0, 0.17), seg=48)
        box('ridge', 0.07, 0.92, 0.07, M('dsteel'), h, (0, 0, 0.60), bevel=0.03).scale = (1, 0.42, 1)
        pole(self.weapon, -0.80, 0.95)
        cone('head', 0.10, 0.0, 0.36, M('steel'), self.weapon, (0, 0, 1.15), seg=4)
        cone('socket', 0.06, 0.085, 0.10, M('gold'), self.weapon, (0, 0, 0.94), seg=12)
        self.shield = empty('shield', parent=self.body); roundel(self.shield)

    def frames(self):
        thrust = [{**p, 'lh': (0.46, -0.44, 0.92), 'sd': (0.35, -1, 0.1)} for p in THRUST]
        thrust[2]['wd'] = (0.10, -1, 0.02)
        return dict(walk=walk(6, rh=sway(-0.56, -0.24, 0.92), lh=sway(0.50, -0.34, 0.86, -0.04), wd=(-0.05, -0.35, 1)), attack=thrust)


def bow(self, stave='wood', wrap='crimson'):
    # the bow bends in its own YZ plane and is held in the left hand
    self.bow = empty('bow', parent=self.body)
    tube('bowstave', [(0, 0.26, 0.78), (0, 0.10, 0.62), (0, -0.05, 0.30), (0, 0, 0), (0, -0.05, -0.30), (0, 0.10, -0.62), (0, 0.26, -0.78)],
         [0.022, 0.034, 0.046, 0.055, 0.046, 0.034, 0.022], M(stave), self.bow)
    torus('wrap', 0.05, 0.022, M(wrap), self.bow, seg=16)
    self.string = tube('string', [(0, 0.26, 0.78), (0, 0.26, 0), (0, 0.26, -0.78)], [0.012] * 3, M('cream'), self.bow, smooth_handles=False)
    self.nock = empty('nock', parent=self.bow)
    cone('shaft', 0.022, 0.022, 0.95, M('cream'), self.nock, (0, -0.48, 0), (rad(90), 0, 0), seg=8)
    cone('tip', 0.055, 0, 0.16, M('steel'), self.nock, (0, -1.02, 0), (rad(90), 0, 0), seg=6)


class Archer(Man):
    """Hood, feather and longbow."""
    def dress(self):
        self.torso(M('forest'), M('forest'))
        self.limbs('dun', 'brown', 'leather')
        lathe('mantle', [(0.98, 0.50), (1.02, 0.50), (1.16, 0.40), (1.28, 0.22)], M('dforest'), self.body, 40, lambda r, z, p: r * (1 + 0.05 * math.sin(9 * p) * (1.3 - z) * 3))
        face(self.head, None)
        h = self.head
        sphere('hood', 0.545, M('forest'), h, (0, 0.10, 0.06), (1.0, 0.98, 1.0), seg=36)
        tube('point', [(0, 0.35, 0.42), (0, 0.62, 0.42), (0, 0.80, 0.22)], [0.26, 0.15, 0.02], M('forest'), h)
        tube('hem', [(0.485 * math.sin(a), -0.21, 0.05 + 0.47 * math.cos(a)) for a in
                     [i * TAU / 16 for i in range(17)]], [0.045] * 17, M('dforest'), h, res=3)
        tube('feather', [(0.40, -0.05, 0.36), (0.52, 0.18, 0.66), (0.50, 0.46, 0.78)], [0.03, 0.085, 0.006], M('crimson'), h)
        q = empty('quiver', (-0.16, 0.42, 1.0), self.body); q.rotation_euler = (rad(-14), rad(-26), 0)
        cone('quiv', 0.13, 0.15, 0.62, M('leather'), q, seg=16)
        torus('qrim', 0.15, 0.03, M('gold'), q, (0, 0, 0.31), seg=20)
        for i in range(5):
            a = i * TAU / 5
            cone('fletch', 0.05, 0.03, 0.20, M('cream') if i % 2 else M('crimson'), q, (0.07 * math.cos(a), 0.07 * math.sin(a), 0.42), seg=4)
        bow(self)

    def pull(self, p):
        b = self.bow
        b.location = p['lh']
        b.rotation_euler = (0, rad(12), rad(p.get('by', 0)))
        y = 0.26 + 0.34 * p['draw']
        m = self.string.data.splines[0].bezier_points[1]
        m.co = (0, y, 0)
        for q in self.string.data.splines[0].bezier_points:
            q.handle_left_type = q.handle_right_type = 'VECTOR'
        self.string.data.update_tag()
        self.nock.location = (0, y, 0)
        for o in self.nock.children:
            o.hide_render = not p['arrow']

    def frames(self):
        def aimed(k, arrow=True, rh=None):
            lh = V((0.30, -0.66, 1.10))
            return dict(lean=-4 * k, twist=-10, lh=tuple(lh), rh=rh or (0.24, -0.66 + 0.26 + 0.34 * k + 0.06, 1.10), draw=k, arrow=arrow, hy=0, lf=(-0.16, 0), rf=(0.14, 0), by=0)
        return dict(walk=walk(6, lh=sway(0.60, -0.28, 0.88), rh=sway(-0.50, -0.20, 0.80, -0.14), arrow=False, by=20),
                    attack=[aimed(0.2), aimed(0.65), aimed(1.0), aimed(0.0, False, (-0.40, 0.10, 1.10))])


class Knight(Man):
    """Full plate, great helm with a red plume, sword and heater shield."""
    PLUME, COAT, CROSS = 'crimson', 'crimson', 'cream'

    def dress(self):
        self.torso(M('steel'), M(self.COAT), 'dark', 1.06)
        plate('coat', [(-0.20, 1.12), (0.20, 1.12), (0.23, 0.80), (-0.23, 0.80)], 0.04, M(self.COAT), self.body, (0, -0.375, 0), 0.03)
        plate('sign', [(0, 1.08), (0.10, 0.97), (0, 0.86), (-0.10, 0.97)], 0.03, M('gold'), self.body, (0, -0.44, 0), 0.02)
        self.limbs('steel', 'dsteel', 'dsteel', 'dsteel')
        for s in (-1, 1):
            sphere('pauldron', 0.215, M('steel'), self.body, (0.40 * s, 0, 1.15), (1, 1, 0.85))
            torus('ptrim', 0.20, 0.028, M('gold'), self.body, (0.41 * s, 0, 1.11), seg=24)
        great_helm(self.head, M(self.PLUME), self.CROSS == 'gold')
        self.arms_gear()

    def arms_gear(self):
        sword(self.weapon, 1.0)
        self.shield = empty('shield', parent=self.body); heater(self.shield, M(self.COAT), M(self.CROSS))

    def frames(self):
        swing = [{**p, 'lh': (0.50, -0.40, 0.90), 'sd': (0.30, -1, 0.1)} for p in SWING]
        return dict(walk=walk(6, rh=sway(-0.62, -0.26, 0.84), lh=sway(0.42, -0.50, 0.90, -0.03), wd=(-0.12, -0.55, 1), sd=(0.22, -1, 0.1)), attack=swing)


# ---------------------------------------------------------------- riders
class Horse:
    def __init__(self, root, coat, mane, cloth, trim, fancy):
        self.root = root
        b = self.body = empty('hbody', (0, 0, 0), root)
        sphere('barrel', 1.0, M(coat), b, (0, 0.05, 0.98), (0.41, 0.74, 0.42), seg=32)
        self.neck = empty('neck', (0, -0.52, 1.08), b)
        n = self.neck
        tube('necktube', [(0, 0.10, -0.08), (0, -0.16, 0.26), (0, -0.26, 0.60)], [0.32, 0.27, 0.22], M(coat), n)
        sphere('skull', 0.27, M(coat), n, (0, -0.33, 0.68), (0.92, 1.05, 0.98))
        sphere('muzzle', 0.205, M(coat), n, (0, -0.66, 0.50), (0.98, 1.2, 0.9))
        sphere('snout', 0.165, M('nose' if coat == 'whorse' else 'mane'), n, (0, -0.80, 0.45), (1.05, 0.75, 0.9))
        for s in (-1, 1):
            cone('ear', 0.085, 0.01, 0.25, M(coat), n, (0.15 * s, -0.24, 0.98), (rad(-6), rad(12 * s), 0), seg=10, smooth=True)
            sphere('eye', 0.075, M('black'), n, (0.215 * s, -0.46, 0.72), (0.6, 1, 1.25))
            sphere('glint', 0.022, shine('glint', '#ffffff', 1.4), n, (0.258 * s, -0.485, 0.76))
            tube('rein', [(0.20 * s, -0.66, 0.50), (0.33 * s, -0.20, 0.42), (0.24 * s, 0.40, 0.50)], [0.022] * 3, M('leather'), n)
        for y, z, r in ((-0.10, 0.95, 0.13), (0.03, 0.82, 0.14), (0.10, 0.62, 0.14), (0.15, 0.42, 0.14), (0.20, 0.22, 0.12), (-0.28, 0.93, 0.10)):
            sphere('mane', r, M(mane), n, (0, y, z), (0.65, 1, 1.1), seg=14)
        torus('noseband', 0.205, 0.028, M('gold' if fancy else 'leather'), n, (0, -0.60, 0.53), (rad(68), 0, 0), seg=24)
        # the cloth that covers the horse
        fold = lambda r, z, p: r * (1 + 0.045 * math.sin(10 * p) * max(0, 1.05 - z))
        c = lathe('cloth', [(0.36, 0.55), (0.40, 0.545), (0.75, 0.49), (1.05, 0.47), (1.28, 0.36), (1.42, 0.12)], M(cloth), b, 72, fold)
        c.scale = (1, 1.62, 1); c.location = (0, 0.05, 0)
        h = lathe('hem', [(0.33, 0.55), (0.35, 0.58), (0.44, 0.565), (0.46, 0.54)], M(trim), b, 72, fold)
        h.scale = (1, 1.62, 1); h.location = (0, 0.05, 0)
        for s in (-1, 1):                          # heraldry on both flanks and a badge at the front
            for y in (-0.36, 0.40):
                o = ico('sign', 0.13, M(trim), b, (0.485 * s, y, 0.80), (0.35, 1, 1.25), sub=1)
        lathe('collar', [(-0.05, 0.36), (0.02, 0.375), (0.08, 0.335)], M(trim), n, 32)
        if fancy:
            plate('chanfron', [(-0.13, 0.12), (0.13, 0.12), (0.09, -0.22), (0, -0.32), (-0.09, -0.22)], 0.05, M('gold'), n, (0, -0.58, 0.80), 0.04).rotation_euler = (rad(-42), 0, 0)
            tube('hplume', [(0, -0.36, 0.92), (0, -0.38, 1.16), (0, -0.16, 1.26), (0, 0.02, 1.10)], [0.04, 0.10, 0.12, 0.01], M('white'), n)
        self.tail = tube('tail', [(0, 0.72, 1.12), (0, 0.98, 1.10), (0, 1.12, 0.78), (0, 1.10, 0.46)], [0.07, 0.13, 0.12, 0.02], M(mane), b)
        self.legs = []
        for x, y in ((0.23, -0.44), (-0.23, -0.44), (0.23, 0.52), (-0.23, 0.52)):
            l = limb('hleg', 0.145, 0.095, M(coat), root)
            hoof = cone('hoof', 0.135, 0.105, 0.17, M('dark'), root, seg=16)
            self.legs.append((l, hoof, x, y))

    def apply(self, t, reach, lift, pitch, bob, rear=0.0):
        self.body.location = (0, 0, bob)
        self.body.rotation_euler = (rad(pitch), 0, 0)
        self.neck.rotation_euler = (rad(6 * math.sin(t * TAU + 0.6)) - rad(pitch) * 0.5, 0, 0)
        for i, (l, hoof, x, y) in enumerate(self.legs):
            ph = t * TAU + (0, 0.7, math.pi, math.pi + 0.7)[i]
            s, c = math.sin(ph), math.cos(ph)
            fy, fz = y - reach * s, max(0, c) * lift
            if rear and y < 0:
                fy, fz = y - 0.18 - 0.08 * (i % 2), 0.48 * rear + 0.10 * (i % 2)
            top = V((x, y * math.cos(rad(pitch)), 0.78 + bob - y * math.sin(rad(pitch)) * -1 * -1))
            foot = V((x, fy, 0.09 + fz))
            put(l, top, foot + V((0, 0, 0.05))); hoof.location = foot


class Rider:
    """A knight on a horse, with lance and shield."""
    COAT, MANE, CLOTH, TRIM, FANCY, MAN = 'horse', 'mane', 'crimson', 'cream', False, Knight

    def __init__(self):
        self.root = empty('root')
        self.horse = Horse(self.root, self.COAT, self.MANE, self.CLOTH, self.TRIM, self.FANCY)
        self.seat = empty('seat', (0, 0.14, 0.86), self.horse.body)
        self.seat.scale = (0.88,) * 3
        kind = self.MAN
        stripe, k = M(self.CLOTH), 1.12 if self.FANCY else 1.0

        class Lancer(kind):
            def arms_gear(me):
                lance(me.weapon, stripe, k)
                if k > 1:
                    plate('pennant', [(0, 0.16), (0.62, 0.06), (0.36, 0), (0.62, -0.06), (0, -0.16)], 0.03, M('gold'), me.weapon, (0.04, 0, 1.62), 0.0)
                me.shield = empty('shield', parent=me.body); heater(me.shield, M(me.COAT), M(me.CROSS), 0.95)
        self.man = Lancer(self.seat, True)

    def apply(self, p):
        self.horse.apply(p['t'], p['reach'], p['lift'], p['hpitch'], p['bob'], p.get('rear', 0))
        self.man.apply({**p, 'bob': 0})

    def frames(self):
        up = dict(rh=(-0.60, -0.18, 0.94), wd=(-0.10, -0.32, 1), lh=(0.52, -0.30, 0.96), sd=(0.7, -1, 0.1), lean=4)
        low = dict(rh=(-0.50, -0.16, 0.98), wd=(0.10, -1, -0.10), lh=(0.46, -0.44, 0.98), sd=(0.4, -1, 0.1), lean=16, hp=-18)
        trot = [dict(up, t=i / 6, reach=0.24, lift=0.20, hpitch=2.5 * math.sin(i / 6 * TAU), bob=0.05 + 0.06 * math.sin(i / 3 * TAU)) for i in range(6)]
        ready = [dict(up, t=0, reach=0.05, lift=0, hpitch=-13, bob=0.10, rear=0.6, wd=(0, -0.75, 0.6), lean=8),
                 dict(up, t=0, reach=0.05, lift=0, hpitch=-20, bob=0.16, rear=1.0, wd=(0.05, -1, 0.35), lean=12)]
        charge = [dict(low, t=i / 4, reach=0.46, lift=0.26, hpitch=6 * math.sin(i / 4 * TAU), bob=0.10 + 0.08 * math.cos(i / 4 * TAU)) for i in range(4)]
        return dict(walk=trot, attack=ready + charge)


class LordMan(Knight):
    PLUME, COAT, CROSS = 'white', 'purple', 'gold'

    def dress(self):
        super().dress()
        cape(self.body, 'plum', 'gold', 0.62)


class Lord(Rider):
    COAT, MANE, CLOTH, TRIM, FANCY, MAN = 'whorse', 'wmane', 'purple', 'gold', True, LordMan


def cape(parent, m, trim, long=0.9):
    verts, faces, U_, V_ = [], [], 24, 10
    for j in range(V_ + 1):
        v = j / V_
        for i in range(U_ + 1):
            u = i / U_ * 2 - 1
            phi = math.pi + u * 1.45
            r = 0.36 + 0.26 * v ** 1.2 + 0.035 * math.sin(u * 9) * v
            verts.append((r * math.sin(phi), -r * math.cos(phi) + 0.12 * v, 1.24 - v * long))
    for j in range(V_):
        for i in range(U_):
            a = j * (U_ + 1) + i
            faces.append((a, a + U_ + 1, a + U_ + 2, a + 1))
    c = mesh_obj('cape', verts, faces, M(m), parent)
    s = c.modifiers.new('s', 'SOLIDIFY'); s.thickness = 0.05; s.offset = 0
    hem = verts[V_ * (U_ + 1):]
    tube('chem', hem[::2], [0.045] * len(hem[::2]), M(trim), parent, bevel_res=2, res=4)


class King(Man):
    """Crown, beard, ermine and a sceptre heavy enough to crack the floor."""
    def dress(self):
        b = self.body
        lathe('robe', [(0.05, 0.60), (0.10, 0.61), (0.35, 0.53), (0.65, 0.46), (0.95, 0.43), (1.15, 0.36), (1.28, 0.16)], M('velvet'), b, 64,
              lambda r, z, p: r * (1 + 0.05 * math.sin(10 * p) * max(0, 0.8 - z)))
        lathe('hem', [(0.04, 0.60), (0.06, 0.66), (0.20, 0.63), (0.22, 0.57)], M('ermine'), b, 64, lambda r, z, p: r * (1 + 0.04 * math.sin(10 * p)))
        plate('front', [(-0.12, 1.1), (0.12, 1.1), (0.17, 0.22), (-0.17, 0.22)], 0.04, M('gold'), b, (0, -0.50, 0), 0.0).rotation_euler = (rad(-7), 0, 0)
        lathe('belt', [(0.64, 0.45), (0.66, 0.50), (0.76, 0.485), (0.78, 0.44)], M('dark'), b, 48)
        box('buckle', 0.20, 0.08, 0.17, M('gold'), b, (0, -0.54, 0.71), bevel=0.03)
        lathe('mantle', [(0.92, 0.58), (0.95, 0.62), (1.10, 0.54), (1.24, 0.36), (1.32, 0.20)], M('ermine'), b, 48)
        for i in range(11):
            a = i * TAU / 11 + 0.28
            sphere('spot', 0.036, M('black'), b, (0.605 * math.sin(a), -0.605 * math.cos(a), 1.02), (1, 1, 1.5), seg=8)
        cape(b, 'velvet', 'ermine', 1.12)
        self.limbs('velvet', 'dark', 'dark', 'skin', 0.04)
        h = self.head
        face(h, 'white', 'white', 0.05)
        for i, (x, y, z, r) in enumerate(((0, -0.36, -0.36, 0.20), (0.18, -0.30, -0.30, 0.17), (-0.18, -0.30, -0.30, 0.17), (0.33, -0.18, -0.20, 0.15), (-0.33, -0.18, -0.20, 0.15),
                                          (0, -0.42, -0.54, 0.15), (0.11, -0.38, -0.47, 0.14), (-0.11, -0.38, -0.47, 0.14), (0, -0.44, -0.68, 0.085))):
            sphere('beard', r, M('white'), h, (x, y, z), seg=18)
        for i in range(9):
            a = rad(100 + i * 20)
            sphere('hair', 0.17, M('white'), h, (0.40 * math.sin(a), -0.40 * math.cos(a), -0.10), (1, 1, 1.4), seg=14)
        sphere('velvetcap', 0.40, M('velvet'), h, (0, 0, 0.40), (1, 1, 0.72), seg=28)
        crown(h, 0.24, 0.45, 0.28, 8, True)
        sphere('orb', 0.10, M('gold'), h, (0, 0, 0.74))
        w = self.weapon
        pole(w, -0.62, 0.95, 0.058, 'gold')
        for z in (-0.2, 0.2, 0.86):
            torus('ring', 0.075, 0.03, M('gold'), w, (0, 0, z), seg=20)
        ico('ruby', 0.20, shine('rubyb', '#ff2f55', 0.8), w, (0, 0, 1.18), (1, 1, 1.15), sub=1)
        for i in range(4):
            a = i * TAU / 4
            tube('claw', [(0.05 * math.cos(a), 0.05 * math.sin(a), 0.93), (0.25 * math.cos(a), 0.25 * math.sin(a), 1.10), (0.13 * math.cos(a), 0.13 * math.sin(a), 1.40)],
                 [0.05, 0.045, 0.012], M('gold'), w)

    def frames(self):
        return dict(walk=walk(6, rh=sway(-0.70, -0.32, 0.92), lh=sway(0.62, -0.24, 0.84, -0.1), wd=(-0.08, -0.15, 1), lean=4),
                    attack=SLAM)


# ---------------------------------------------------------------- the catapult
class Catapult:
    def __init__(self):
        r = self.root = empty('root')
        b = self.body = empty('cbody', parent=r)
        for s in (-1, 1):
            box('rail', 0.20, 2.5, 0.24, M('wood'), b, (0.62 * s, 0.05, 0.62), bevel=0.05)
            box('post', 0.20, 0.24, 1.15, M('wood'), b, (0.62 * s, -0.10, 1.22), bevel=0.05)
            for y, a in ((-0.62, 34), (0.42, -34)):
                box('brace', 0.13, 0.15, 1.25, M('dwood'), b, (0.62 * s, y, 1.12), (rad(-a), 0, 0), bevel=0.03)
            for y in (-1.12, 1.18):
                box('cap', 0.24, 0.12, 0.28, M('dsteel'), b, (0.62 * s, y, 0.62), bevel=0.04)
        for y in (-0.95, 0.40, 1.05):
            box('beam', 1.3, 0.18, 0.18, M('dwood'), b, (0, y, 0.62), bevel=0.04)
        box('top', 1.56, 0.26, 0.24, M('wood'), b, (0, -0.10, 1.78), bevel=0.05)
        sphere('pad', 0.20, M('leather'), b, (0, 0.03, 1.78), (1.4, 0.9, 1))
        cone('rope', 0.19, 0.19, 1.06, M('rope'), b, (0, 0.20, 0.80), (0, rad(90), 0), seg=16)
        for x in (-0.3, -0.15, 0.15, 0.3):
            torus('coil', 0.195, 0.035, M('dwood'), b, (x, 0.20, 0.80), (0, rad(90), 0), seg=20)
        self.arm = empty('arm', (0, 0.20, 0.80), b)
        box('armbeam', 0.18, 0.20, 1.72, M('wood'), self.arm, (0, 0, 0.80), bevel=0.05)
        for z in (0.55, 1.2):
            torus('armband', 0.135, 0.035, M('dsteel'), self.arm, (0, 0, z), seg=16)
        lathe('bucket', [(0.0, 0.16), (0.02, 0.32), (0.20, 0.42), (0.22, 0.36), (0.08, 0.24), (0.07, 0.02)], M('dwood'), self.arm, 24).location = (0, -0.05, 1.72)
        self.arm.children[-1].rotation_euler = (rad(90), 0, 0)
        self.rock = ico('rock', 0.33, M('stone'), self.arm, (0, -0.34, 1.72), sub=2)
        rng = random.Random(4)
        for v in self.rock.data.vertices:
            v.co *= rng.uniform(0.92, 1.06)
        self.wheels = []
        for s in (-1, 1):
            for y in (-0.80, 0.90):
                w = empty('wheel', (0.82 * s, y, 0.40), r)
                torus('tyre', 0.34, 0.075, M('dwood'), w, rot=(0, rad(90), 0), seg=28)
                for k in range(4):
                    box('spoke', 0.09, 0.09, 0.66, M('wood'), w, rot=(k * math.pi / 4, 0, 0))
                sphere('hub', 0.12, M('gold'), w)
                self.wheels.append(w)
        plate('flag', [(0, 0.18), (0.6, 0.10), (0.42, 0), (0.6, -0.10), (0, -0.18)], 0.03, M('crimson'), b, (0.70, -0.10, 2.28))
        cone('mast', 0.035, 0.035, 0.75, M('dwood'), b, (0.68, -0.10, 2.15), seg=8)
        self.crew = Torcher(empty('crew', (0.72, 1.62, 0), r))
        for o in self.crew.weapon.children:
            o.hide_render = True
        self.crew.root.scale = (0.92,) * 3

    def apply(self, p):
        self.arm.rotation_euler = (rad(p['arm']), 0, 0)
        self.rock.hide_render = not p['arrow']
        for w in self.wheels:
            w.rotation_euler = (rad(p['wheel']), 0, 0)
        self.body.location = (0, 0, p['bob'])
        self.crew.apply({**p, 'bob': abs(p['bob'])})

    def frames(self):
        push = dict(rh=(-0.34, -0.60, 0.98), lh=(0.34, -0.60, 0.98), lean=16, arm=-82)
        cheer = dict(rh=(-0.55, -0.10, 1.62), lh=(0.55, -0.10, 1.62), lean=-6, arrow=False)
        return dict(walk=[{**stride(i / 4, 0.2), **push, 'wheel': i / 4 * 90, 'bob': 0.02 * (i % 2)} for i in range(4)],
                    attack=[dict(push, arm=-90, lean=24, rh=(-0.34, -0.56, 0.74), lh=(0.34, -0.56, 0.74)), dict(cheer, arm=-36, arrow=True, bob=0.05), dict(cheer, arm=6, bob=0.03),
                            dict(cheer, arm=-6, bob=0), dict(push, arm=-48, lean=10, arrow=False)])


# ---------------------------------------------------------------- the dragon
class Dragon:
    SKIN = ('scale', 'dscale', 'belly', 'wing')
    LEGS = ((0.62, -0.62, 0.9), (-0.62, -0.62, 0.9), (0.74, 0.62, 1.1), (-0.74, 0.62, 1.1))
    WINGED, GIRTH, HEAD_K, NECK_K, NECK_P, HORN_K = True, 1.0, 1.0, 1.0, 0.0, 1.0
    SPINE, SPINE_K = 'horn', 1.0

    def __init__(self):
        r = self.root = empty('root')
        b = self.body = empty('dbody', parent=r)
        s0, s1, be, fin = (M(m) for m in self.SKIN)
        g = self.GIRTH
        sphere('barrel', 1.0, s0, b, (0, 0.15, 1.25), (0.92 * g, 1.18, 0.92 * g), seg=48)
        sphere('chest', 1.0, s0, b, (0, -0.55, 1.42), (0.74 * g, 0.70, 0.78 * g), seg=40)
        for i in range(7):                             # belly plates
            t = i / 6
            sphere('plate', 1.0, be, b, (0, -1.12 + 0.82 * t, 1.62 - 0.98 * t + 0.12 * t * t), ((0.50 + 0.12 * math.sin(t * 3.1)) * g, 0.24, 0.20), (rad(-52 + 60 * t), 0, 0), seg=24)
        self.neck = empty('neck', (0, -0.72, 1.85), b)
        n = self.neck
        n.scale = (self.NECK_K,) * 3
        tube('necktube', [(0, 0.24, -0.35), (0, -0.16, 0.12), (0, -0.28, 0.62), (0, -0.44, 0.98)], [0.66, 0.50, 0.40, 0.42], s0, n, bevel_res=6)
        for i in range(5):
            t = i / 4
            sphere('nplate', 1.0, be, n, (0, -0.52 - 0.08 * t, -0.12 + 0.74 * t), (0.32 - 0.05 * t, 0.16, 0.13), (rad(-20), 0, 0), seg=20)
        h = self.head = empty('dhead', (0, -0.50, 1.16), n)
        h.scale = (self.HEAD_K / self.NECK_K,) * 3
        q = self.HORN_K
        sphere('skull', 0.60, s0, h, (0, 0, 0.05), (1.02, 1.0, 0.92), seg=40)
        sphere('snout', 0.44, s0, h, (0, -0.58, -0.02), (0.98, 1.08, 0.66), seg=36)
        sphere('gum', 0.40, M('mouth'), h, (0, -0.55, -0.13), (0.95, 1.06, 0.5), seg=30)
        self.jaw = empty('jaw', (0, -0.12, -0.20), h)
        sphere('jawb', 0.40, s1, self.jaw, (0, -0.42, -0.08), (0.92, 1.10, 0.40), seg=32)
        sphere('tongue', 0.24, shine('tongue', '#ff6a5a', 0.15), self.jaw, (0, -0.40, 0.06), (0.8, 1.3, 0.3), seg=20)
        for s in (-1, 1):
            sphere('nostril', 0.11, s0, h, (0.20 * s, -0.96, 0.12), seg=16)
            sphere('nosehole', 0.05, M('black'), h, (0.21 * s, -1.05, 0.14), seg=10)
            sphere('eyeball', 0.185, mat('e_deye', '#ffe95e', 0.2, emit='#ffd21f', emit_strength=0.55), h, (0.36 * s, -0.36, 0.30), (0.75, 0.85, 1.05), seg=24)
            sphere('slit', 0.10, M('black'), h, (0.42 * s, -0.49, 0.30), (0.42, 0.5, 1.35), seg=16)
            sphere('glint', 0.035, shine('glint', '#ffffff', 1.4), h, (0.40 * s - 0.05, -0.55, 0.39), seg=10)
            tube('ridge', [(0.12 * s, -0.55, 0.42), (0.36 * s, -0.46, 0.53), (0.58 * s, -0.12, 0.46)], [0.05, 0.10, 0.02], s1, h)
            tube('horn', [(0.30 * s, 0.16, 0.44), (0.46 * s, 0.16 + 0.30 * q, 0.44 + 0.34 * q), (0.44 * s, 0.16 + 0.70 * q, 0.44 + 0.52 * q), (0.32 * s, 0.16 + 0.94 * q, 0.44 + 0.46 * q)], [0.17, 0.13, 0.075, 0.006], M('horn'), h, bevel_res=5)
            for k in range(3):                        # frill
                cone('frill', 0.13, 0.0, 0.50 - 0.08 * k, fin, h, (0.58 * s, 0.10 + 0.08 * k, 0.12 - 0.20 * k), (rad(-40), rad((70 + 15 * k) * s), 0), seg=8)
            for y in (-0.92, -0.72, -0.50):
                cone('fang', 0.055, 0, 0.17, M('horn'), h, (0.26 * s * (1.05 if y > -0.9 else 0.7), y, -0.21), (math.pi, 0, 0), seg=8)
        for i in range(4):
            cone('spine', 0.13, 0.0, 0.34, M(self.SPINE), n, (0, 0.18 - 0.10 * i, 0.38 + 0.26 * i), (rad(-52), 0, 0), (0.5, 1, 1), seg=8)
        for i in range(5):
            y = -0.35 + 0.34 * i
            z = self.SPINE_K
            cone('spine', 0.17 * z, 0.0, 0.44 * z, M(self.SPINE), b, (0, y, 2.16 - 0.92 * (1 - g) + 0.10 * (z - 1) - 0.10 * abs(i - 1.2) ** 1.5), (rad(-28 - 6 * i), 0, 0), (0.5, 1, 1), seg=8)
        if g < 1:
            sphere('hip', 0.66 * g, s0, b, (0, 1.02, 1.12), (1, 1.1, 1), seg=28)
        self.tail = tube('tail', [(0, 1.05, 1.10), (0, 1.75, 0.72), (0, 2.35, 0.45), (0, 2.85, 0.62)], [0.58 * g, 0.36 * g, 0.20, 0.07], s0, b, bevel_res=6)
        self.tip = plate('tip', [(0, 0.46), (0.30, 0.02), (0.10, -0.16), (-0.10, -0.16), (-0.30, 0.02)], 0.10, fin, b)
        self.legs = []
        for x, y, k in self.LEGS:
            thigh = sphere('thigh', 0.42 * k, s0, b, (x, y, 0.92), (0.85, 1.05, 1.1), seg=28)
            l = limb('shin', 0.30 * k, 0.22 * k, s0, r)
            f = empty('paw', parent=r)
            sphere('foot', 0.27 * k, s0, f, (0, -0.08, 0.13), (1, 1.25, 0.62), seg=24)
            for c in (-1, 0, 1):
                cone('claw', 0.07, 0, 0.22, M('horn'), f, (0.15 * c, -0.42 * k, 0.10), (rad(100), 0, 0), seg=8)
            self.legs.append((l, f, x, y))
        self.wings = []
        for s in (-1, 1) if self.WINGED else ():
            w = empty('wing', (0.48 * s, -0.10, 2.00), b)
            mem = mesh_obj('membrane', [(0, 0, 0)] * 28, [(j * 7 + i, j * 7 + i + 1, j * 7 + i + 8, j * 7 + i + 7) for j in range(3) for i in range(6)], fin, w)
            so = mem.modifiers.new('s', 'SOLIDIFY'); so.thickness = 0.05; so.offset = 0
            sb = mem.modifiers.new('ss', 'SUBSURF'); sb.levels = sb.render_levels = 2
            bones = [tube('bone', [(0, 0, 0), (0.5, 0, 0), (1, 0, 0)], [0.12, 0.10, 0.03], s1, w) for _ in range(4)]
            claw = cone('wclaw', 0.09, 0, 0.30, M('horn'), w, seg=8)
            self.wings.append((s, mem, bones, claw))

    def wing_shape(self, s, flap, fold):
        """Points of a wing: flap = degrees up, fold = 0 spread, 1 tucked in."""
        a = rad(flap)
        def out(d, y, up=0.0):                         # d = along the wing, y = backwards
            d2 = d * (1 - 0.55 * fold)
            lift = 0.95 * fold * math.sin(min(1.0, d / 1.4) * math.pi * 0.75)
            return V((s * (d2 * math.cos(a)), y + 0.55 * fold * d * 0.5, d2 * math.sin(a) + up + lift))
        elbow = out(1.15, -0.42, 0.42)
        tips = [out(2.95, 0.20, 0.10), out(2.55, 1.05, -0.05), out(1.75, 1.62, -0.12), out(0.70, 1.72, -0.15)]
        root = [V((0, -0.15, 0)), V((0, 0.95, -0.12))]
        return root, elbow, tips

    def apply(self, p):
        b = self.body
        b.location = (0, 0, p['bob'] + p['jump']); b.rotation_euler = (rad(p['lean']), rad(p['roll']), rad(p['twist']))
        nod = p['neck'] + self.NECK_P
        self.neck.rotation_euler = (rad(nod), 0, rad(p['hy']))
        self.head.rotation_euler = (rad(p['hp'] - nod * 0.6), 0, 0)
        self.jaw.rotation_euler = (rad(p['jaw']), 0, 0)
        sw = p.get('tail', 0.0)
        pts = [V((0, 1.05, 1.10)), V((0.22 * sw, 1.75, 0.72)), V((0.62 * sw, 2.35, 0.45)), V((0.95 * sw, 2.80, 0.66))]
        for q, c in zip(self.tail.data.splines[0].bezier_points, pts):
            q.co = c; q.handle_left_type = q.handle_right_type = 'AUTO'
        self.tail.data.update_tag()
        self.tip.location = pts[3]
        d = (pts[3] - pts[2]).normalized()
        aim(self.tip, d)
        for i, (l, f, x, y) in enumerate(self.legs):
            fy, fz = p['paws'][i]
            foot = V((x, y + fy, fz + p['jump']))
            put(l, (x, y, 0.95 + p['bob'] + p['jump']), foot + V((0, 0, 0.12))); f.location = foot
            f.rotation_euler = (rad(p.get('toe', 0)), 0, 0)
        for s, mem, bones, claw in self.wings:
            root, elbow, tips = self.wing_shape(s, p['flap'], p['fold'])
            # four ribs from the elbow to the tips, the sheet between them sagging a little
            edge = tips + [root[1]]
            rows = []
            for j in range(4):
                v = j / 3
                row = []
                for i in range(7):
                    u = i / 6 * (len(edge) - 1)
                    k = min(int(u), len(edge) - 2)
                    e = edge[k].lerp(edge[k + 1], u - k)
                    e = e.lerp(elbow, 0.13 * math.sin((u - k) * math.pi))           # scalloped rear edge
                    inner = elbow.lerp(root[0], i / 6)
                    row.append(inner.lerp(e, v) + V((0, 0, -0.10 * math.sin(v * math.pi))))
                rows += row
            for vert, c in zip(mem.data.vertices, rows):
                vert.co = c
            mem.data.update()
            lines = [(root[0], elbow)] + [(elbow, t) for t in tips[:3]]
            for o, (a, c) in zip(bones, lines):
                for q, co in zip(o.data.splines[0].bezier_points, (a, a.lerp(c, 0.5) + V((0, 0, 0.05)), c)):
                    q.co = co; q.handle_left_type = q.handle_right_type = 'AUTO'
                o.data.update_tag()
            claw.location = elbow + V((0, -0.10, 0.10)); claw.rotation_euler = (rad(40), 0, 0)

    def frames(self):
        still = [(0, 0)] * 4
        def step(t):
            out = []
            for ph in (0, 0.5, 0.5, 0):
                s, c = math.sin((t + ph) * TAU), math.cos((t + ph) * TAU)
                out.append((-0.26 * s, max(0, c) * 0.22))
            return out
        w = [dict(paws=step(i / 6), bob=0.05 * math.cos(i / 3 * TAU), roll=3 * math.sin(i / 6 * TAU), flap=24 + 5 * math.sin(i / 6 * TAU), fold=0.75, neck=4 * math.sin(i / 3 * TAU),
                  hp=-4, tail=math.sin(i / 6 * TAU), jaw=4) for i in range(6)]
        a = [dict(paws=still, lean=-6, flap=40, fold=0.45, neck=-14, hp=-12, jaw=10, tail=0.3, bob=0.02),
             dict(paws=still, lean=-10, flap=56, fold=0.15, neck=-26, hp=-18, jaw=20, tail=0.5, bob=0.05)]
        a += [dict(paws=still, lean=5, flap=30 + 6 * (i % 2), fold=0.25, neck=20 + 2 * (i % 2), hp=-14, jaw=38 + 5 * (i % 2), tail=-0.2 + 0.2 * i, bob=-0.03) for i in range(3)]
        f = []
        for i in range(6):
            s = math.sin(i / 6 * TAU)
            f.append(dict(paws=[(0.20, 0.42), (0.20, 0.42), (0.42, 0.34), (0.42, 0.34)], toe=50, flap=12 + 38 * s, fold=0.0, bob=-0.10 * s, lean=4, neck=8, hp=-10, jaw=8, tail=0.5 * math.cos(i / 6 * TAU)))
        return dict(walk=w, attack=a, fly=f)


# ---------------------------------------------------------------- the peasants' leader and his people
def mirrored(frames, **kw):
    """The same movement with the other hand."""
    flip = lambda v: (-v[0], v[1], v[2])
    out = []
    for p in frames:
        q = {**p, 'twist': -p.get('twist', 0), 'rh': flip(p['lh']), 'lh': flip(p['rh']), **kw}
        q['lf'], q['rf'] = p.get('rf', (0, 0)), p.get('lf', (0, 0))
        out.append(q)
    return out


def rough(name, r, m, parent, loc, seed, lo=0.90, hi=1.07):
    o = ico(name, r, m, parent, loc, sub=2)
    rng = random.Random(seed)
    for v in o.data.vertices:
        v.co *= rng.uniform(lo, hi)
    return o


class Digger(Man):
    """Militia with a shovel, a kerchief round his head."""
    def dress(self):
        self.torso(M('olive'), M('olive'), 'leather')
        self.limbs('olive', 'dun', 'leather')
        face(self.head, None)
        h = self.head
        sphere('kerchief', 0.50, M('crimson'), h, (0, 0.05, 0.10), (1.02, 1, 0.92), seg=32)
        tube('hem', [(0.50 * math.sin(a), 0.05 - 0.50 * math.cos(a), 0.17 + 0.03 * math.cos(a)) for a in [i * TAU / 14 for i in range(15)]], [0.04] * 15, M('cream'), h, res=3)
        for s in (-1, 1):
            tube('tail', [(0.04 * s, 0.52, 0.10), (0.14 * s, 0.72, 0.04), (0.20 * s, 0.80, -0.16)], [0.06, 0.09, 0.01], M('crimson'), h)
        for s in (-1, 1):
            tube('strap', [(0.20 * s, -0.36, 0.76), (0.21 * s, -0.36, 1.02), (0.22 * s, 0.02, 1.22), (0.18 * s, 0.38, 0.80)], [0.045] * 4, M('leather'), self.body)
        w = self.weapon
        pole(w, -0.55, 0.72, 0.045)
        box('grip', 0.26, 0.07, 0.07, M('dwood'), w, (0, 0, -0.56), bevel=0.02)
        cone('socket', 0.05, 0.075, 0.20, M('dsteel'), w, (0, 0, 0.72), seg=12)
        plate('blade', [(-0.21, 0.78), (0.21, 0.78), (0.22, 1.10), (0.13, 1.27), (0, 1.33), (-0.13, 1.27), (-0.22, 1.10)], 0.05, M('steel'), w, (0, 0.02, 0), 0.03)

    def frames(self):
        return dict(walk=walk(6, rh=sway(-0.54, -0.28, 0.92), lh=sway(0.50, -0.26, 0.82, -0.12), wd=(0.05, -0.42, 1)), attack=SWING)


class Thrower(Man):
    """A villager with a headscarf, an apron and a basket of stones."""
    def dress(self):
        b, h = self.body, self.head
        self.torso(M('rag'), M('rag'), 'rope')
        plate('apron', [(-0.20, 1.04), (0.20, 1.04), (0.28, 0.40), (-0.28, 0.40)], 0.03, M('cream'), b, (0, -0.42, 0), 0.02)
        self.limbs('cream', 'brown', 'dark')
        face(h, None)
        sphere('scarf', 0.53, M('dun'), h, (0, 0.08, 0.05), (1.0, 1, 1), seg=32)
        tube('hem', [(0.47 * math.sin(a), -0.23, 0.04 + 0.46 * math.cos(a)) for a in [i * TAU / 16 for i in range(17)]], [0.045] * 17, M('straw'), h, res=3)
        sphere('bun', 0.20, M('dun'), h, (0, 0.54, 0.22), (1, 1, 1))
        for i in range(5):
            a = (i - 2) * 0.30
            sphere('fringe', 0.085, M('hair'), h, (0.40 * math.sin(a), -0.44 * math.cos(a), 0.26), (1.1, 0.6, 1), seg=12)
        e = empty('basket', (0, 0.46, 0.86), b)
        lathe('bask', [(-0.20, 0.20), (-0.18, 0.24), (0.16, 0.30), (0.20, 0.32), (0.20, 0.27)], M('straw'), e, 28, lambda r, z, p: r * (1 + 0.03 * math.sin(14 * p)))
        for i in range(6):
            rough('stone', 0.13, M('stone'), e, (0.15 * math.cos(i * 1.2), 0.14 * math.sin(i * 1.2), 0.18 + 0.05 * (i % 2)), i)
        self.loads = [rough('stone', 0.16, M('stone'), self.weapon, (0, 0, 0.13), 3)]

    def frames(self):
        return dict(walk=walk(6, rh=sway(-0.54, -0.28, 0.98), lh=sway(0.50, -0.20, 0.80, -0.16)), attack=THROW)


class Leader(Man):
    """The leader of the peasants: a huge smith with a pot for a helmet, barrel armour and a log for a hammer."""
    SH, THICK = V((0.45, 0, 1.12)), 1.45
    HEAD = V((0, -0.06, 1.62))

    def dress(self):
        b, h = self.body, self.head
        lathe('belly', [(0.40, 0.40), (0.48, 0.52), (0.72, 0.59), (0.95, 0.55), (1.14, 0.44), (1.28, 0.20)], M('cream'), b, 44)
        lathe('trousers', [(0.30, 0.44), (0.34, 0.50), (0.52, 0.55), (0.60, 0.555)], M('brown'), b, 44)
        lathe('apron', [(0.36, 0.60), (0.40, 0.62), (0.70, 0.635), (1.00, 0.57)], M('leather'), b, 60, lambda r, z, p: r if math.cos(p) > 0.25 else 0.34)
        lathe('belt', [(0.56, 0.57), (0.58, 0.655), (0.70, 0.66), (0.72, 0.58)], M('dark'), b, 44)
        box('buckle', 0.24, 0.08, 0.20, M('gold'), b, (0, -0.66, 0.64), bevel=0.03)
        self.limbs('skin', 'brown', 'dark')
        for s in (-1, 1):                              # barrel lids on the shoulders
            e = empty('lid', (0.55 * s, 0, 1.24), b); e.rotation_euler = (0, rad(38 * s), 0)
            cone('lid', 0.31, 0.29, 0.11, M('wood'), e, seg=28)
            torus('hoop', 0.30, 0.04, M('iron'), e, seg=28)
            box('plank', 0.60, 0.05, 0.04, M('dwood'), e, (0, 0, 0.06)); sphere('stud', 0.07, M('iron'), e, (0, 0, 0.07))
        face(h, None, angry=0.07)
        for i, (x, y, z, r) in enumerate(((0, -0.36, -0.36, 0.22), (0.19, -0.30, -0.28, 0.19), (-0.19, -0.30, -0.28, 0.19), (0.34, -0.16, -0.18, 0.17), (-0.34, -0.16, -0.18, 0.17), (0, -0.40, -0.55, 0.16),
                                          (0.13, -0.36, -0.46, 0.15), (-0.13, -0.36, -0.46, 0.15))):
            sphere('beard', r, M('hair'), h, (x, y, z), seg=18)
        for s in (-1, 1):
            tube('stache', [(0.01 * s, -0.50, -0.18), (0.17 * s, -0.51, -0.19), (0.36 * s, -0.42, -0.08)], [0.06, 0.075, 0.008], M('hair'), h, res=5)
        e = tilted(h, 14)                              # a cooking pot, handles and all
        lathe('pot', [(0.12, 0.53), (0.15, 0.575), (0.20, 0.56), (0.40, 0.55), (0.56, 0.44), (0.62, 0.20), (0.63, 0.02)], M('iron'), e, 40)
        torus('potrim', 0.56, 0.045, M('dsteel'), e, (0, 0, 0.16), seg=40)
        for s in (-1, 1):
            torus('handle', 0.13, 0.035, M('dsteel'), e, (0.64 * s, 0, 0.30), (rad(90), 0, 0), seg=20)
        tube('feather', [(0.10, 0.05, 0.60), (0.16, 0.25, 0.92), (0.14, 0.52, 1.02)], [0.03, 0.12, 0.008], M('crimson'), e)
        # the banner of the revolt on his back
        cone('mast', 0.04, 0.04, 1.9, M('wood'), b, (-0.26, 0.58, 1.75), (rad(-8), rad(-5), 0), seg=10)
        f = plate('flag', [(0, 0.34), (0.86, 0.28), (0.66, 0.02), (0.90, -0.30), (0, -0.34)], 0.04, M('crimson'), b, (-0.32, 0.70, 2.36)); f.rotation_euler = (0, rad(-5), rad(12))
        plate('fist', [(-0.14, 0.10), (0.14, 0.10), (0.12, -0.14), (-0.12, -0.14)], 0.05, M('straw'), b, (0.08, 0.68, 2.38), 0.02).rotation_euler = (0, rad(-5), rad(12))
        w = self.weapon
        pole(w, -0.62, 0.95, 0.065, 'dwood')
        cone('log', 0.31, 0.31, 0.86, M('wood'), w, (0, 0, 1.05), (rad(90), 0, 0), seg=22, smooth=True)
        for y in (-0.44, 0.44):
            cone('cut', 0.27, 0.27, 0.03, M('straw'), w, (0, y, 1.05), (rad(90), 0, 0), seg=22)
            cone('ring', 0.14, 0.14, 0.035, M('wood'), w, (0, y * 1.005, 1.05), (rad(90), 0, 0), seg=18)
        for y in (-0.26, 0.26):
            torus('hoop', 0.315, 0.045, M('iron'), w, (0, y, 1.05), (rad(90), 0, 0), seg=28)
        self.carry = empty('carry', parent=b); rough('rock', 0.36, M('stone'), self.carry, (0, 0, 0.10), 5)

    def frames(self):
        held = dict(wd=(-0.15, -0.35, 1))
        hurl = mirrored(THROW, **held)
        for p in hurl[:2]:
            p['load'] = True
        return dict(walk=walk(6, rh=sway(-0.72, -0.34, 0.92), lh=sway(0.70, -0.26, 0.86, -0.12), wd=(-0.10, -0.30, 1), lean=5), attack=SLAM, throw=hurl)


# ---------------------------------------------------------------- goblins
def goblin_head(h, k=1.0, grin=True):
    sphere('skull', 0.46, M('goblin'), h, (0, 0, 0.02), (1.12, 0.96, 0.88), seg=32)
    sphere('chin', 0.27, M('goblin'), h, (0, -0.16, -0.22), (1.25, 1.0, 0.75), seg=24)
    for s in (-1, 1):
        ear = plate('ear', [(0, -0.13), (0.62, 0.20), (0.30, 0.20), (0, 0.15)], 0.06, M('goblin'), h, (0.42 * s, 0.02, 0.0), 0.03)
        inner = plate('inner', [(0.05, -0.07), (0.48, 0.14), (0.27, 0.13), (0.05, 0.08)], 0.02, M('dgoblin'), h, (0.42 * s, -0.055, 0.005), 0.01)
        for o in (ear, inner):
            o.scale = (s, 1, 1); o.rotation_euler = (0, 0, rad(16 * s))
        sphere('eye', 0.125, mat('e_geye', '#ffe94a', 0.25, emit='#ffd820', emit_strength=0.45), h, (0.19 * s, -0.385, 0.05), (1, 0.6, 1.05))
        sphere('pupil', 0.055, M('black'), h, (0.175 * s, -0.462, 0.045), (0.8, 0.45, 1.35))
        sphere('glint', 0.022, shine('glint', '#ffffff', 1.4), h, (0.175 * s - 0.04, -0.485, 0.09))
        tube('brow', [(0.05 * s, -0.47, 0.115), (0.19 * s, -0.47, 0.19), (0.34 * s, -0.36, 0.225)], [0.045, 0.055, 0.012], M('dgoblin'), h, res=5)
        if grin:
            cone('fang', 0.035, 0, 0.11, M('bone'), h, (0.10 * s, -0.42, -0.205), seg=8)
    tube('nose', [(0, -0.40, 0.03), (0, -0.60, -0.03), (0, -0.70, -0.13)], [0.09, 0.085, 0.045], M('goblin'), h)
    tube('mouth', [(-0.20, -0.345, -0.19), (0, -0.425, -0.255), (0.20, -0.345, -0.19)], [0.012, 0.03, 0.012], M('mouth'), h, res=6)


class Goblin(Man):
    """A small soldier with a dented helmet, a notched blade and a lid for a shield."""
    def dress(self):
        self.torso(M('rag'), M('rag'), 'dark', 0.92)
        lathe('vest', [(0.80, 0.385), (0.84, 0.41), (1.05, 0.385), (1.18, 0.31)], M('leather'), self.body, 36)
        self.limbs('goblin', 'goblin', 'dark', 'goblin')
        h = self.head
        goblin_head(h)
        e = tilted(h, 26)
        lathe('helm', [(0.21, 0.47), (0.24, 0.50), (0.38, 0.46), (0.52, 0.31), (0.60, 0.03)], M('dsteel'), e, 36, lambda r, z, p: r * (1 + 0.02 * math.sin(4 * p)))
        torus('rim', 0.49, 0.045, M('rust'), e, (0, 0, 0.23), seg=36)
        cone('spike', 0.08, 0, 0.30, M('iron'), e, (0, 0, 0.70), seg=8)
        w = self.weapon
        plate('blade', [(-0.05, 0.10), (0.07, 0.10), (0.13, 0.42), (0.09, 0.50), (0.17, 0.64), (0.10, 0.96), (-0.10, 0.74), (-0.08, 0.40)], 0.05, M('dsteel'), w, (0, 0.025, 0), 0.02)
        box('guard', 0.26, 0.08, 0.07, M('iron'), w, (0, 0, 0.09), bevel=0.02)
        cone('grip', 0.045, 0.045, 0.24, M('leather'), w, (0, 0, -0.03), seg=12)
        s = self.shield = empty('shield', parent=self.body)
        r = (rad(90), 0, 0)
        cone('lid', 0.33, 0.33, 0.08, M('dwood'), s, (0, 0, 0), r, seg=24)
        torus('srim', 0.33, 0.04, M('iron'), s, (0, 0, 0), r, seg=28)
        for x in (-0.12, 0.08):
            box('gap', 0.025, 0.03, 0.56, M('dark'), s, (x, -0.04, 0))
        sphere('boss', 0.10, M('rust'), s, (0, -0.06, 0), (1, 0.7, 1))

    def frames(self):
        swing = [{**p, 'lh': (0.48, -0.40, 0.88), 'sd': (0.30, -1, 0.1)} for p in SWING]
        return dict(walk=walk(6, rh=sway(-0.56, -0.26, 0.90, 0.10), lh=sway(0.46, -0.40, 0.86, -0.06), wd=(-0.20, -0.65, 0.8), sd=(0.3, -1, 0.1), lean=13, hp=-14), attack=swing)


class GoblinArcher(Archer):
    """A goblin under a ragged hood."""
    def dress(self):
        b, h = self.body, self.head
        self.torso(M('dun'), M('dun'), 'dark', 0.92)
        self.limbs('goblin', 'goblin', 'dark', 'goblin')
        lathe('mantle', [(0.94, 0.52), (0.98, 0.52), (1.14, 0.41), (1.26, 0.22)], M('plum'), b, 40, lambda r, z, p: r * (1 + 0.09 * math.sin(7 * p) * (1.3 - z) * 3))
        goblin_head(h)
        sphere('hood', 0.50, M('plum'), h, (0, 0.10, 0.12), (1.04, 0.98, 0.92), seg=36)
        tube('point', [(0, 0.30, 0.46), (0, 0.52, 0.60), (0, 0.80, 0.50)], [0.24, 0.14, 0.015], M('plum'), h)
        tube('hem', [(0.49 * math.sin(a), -0.23 + 0.06 * abs(math.sin(a)), 0.12 + 0.40 * math.cos(a)) for a in [rad(-100 + i * 12.5) for i in range(17)]], [0.045] * 17, M('straw'), h, res=3)
        q = empty('quiver', (-0.14, 0.42, 0.96), b); q.rotation_euler = (rad(-14), rad(-26), 0)
        cone('quiv', 0.12, 0.14, 0.52, M('fur'), q, seg=14)
        for i in range(4):
            a = i * TAU / 4
            cone('fletch', 0.05, 0.03, 0.20, M('straw') if i % 2 else M('dgoblin'), q, (0.06 * math.cos(a), 0.06 * math.sin(a), 0.36), seg=4)
        bow(self, 'dwood', 'fur')
        self.bow.scale = (0.9, 0.9, 0.9)


class GoblinKing(Man):
    """Fat, greedy, and wearing a crown far too big for him."""
    SH, THICK = V((0.46, 0, 1.06)), 1.35
    HEAD = V((0, -0.10, 1.56))

    def dress(self):
        b, h = self.body, self.head
        lathe('belly', [(0.26, 0.34), (0.34, 0.52), (0.60, 0.68), (0.82, 0.66), (1.02, 0.52), (1.16, 0.40), (1.26, 0.18)], M('goblin'), b, 48)
        sphere('navel', 0.05, M('dgoblin'), b, (0, -0.675, 0.68), (1, 0.4, 1.2), seg=12)
        lathe('loin', [(0.16, 0.50), (0.20, 0.54), (0.36, 0.565), (0.48, 0.63)], M('velvet'), b, 48, lambda r, z, p: r * (1 + 0.06 * math.sin(9 * p) * (0.5 - z) * 3))
        lathe('belt', [(0.42, 0.59), (0.44, 0.665), (0.55, 0.70), (0.57, 0.64)], M('dark'), b, 48)
        sphere('skullbuckle', 0.13, M('bone'), b, (0, -0.70, 0.50), (1, 0.6, 1), seg=18)
        for s in (-1, 1):
            sphere('socket', 0.035, M('black'), b, (0.05 * s, -0.775, 0.51), (1, 0.6, 1.2), seg=10)
        lathe('mantle', [(0.96, 0.60), (0.99, 0.65), (1.12, 0.56), (1.24, 0.36), (1.30, 0.20)], M('ermine'), b, 48, lambda r, z, p: r * (1 + 0.04 * math.sin(8 * p)))
        for i in range(10):
            a = i * TAU / 10 + 0.31
            sphere('spot', 0.04, M('black'), b, (0.625 * math.sin(a), -0.625 * math.cos(a), 1.05), (1, 1, 1.5), seg=8)
        c = empty('cape', (0, 0.12, 0), b); c.scale = (1.45, 1.42, 1); cape(c, 'velvet', 'gold', 1.10)
        for i in range(9):                              # a chain of stolen gold
            a = rad(-64 + i * 16)
            sphere('chain', 0.06, M('gold'), b, (0.50 * math.sin(a), -0.58 * math.cos(a) - 0.04, 0.98 - 0.16 * math.cos(a)), seg=12)
        ico('medal', 0.13, shine('emer', '#38e07a', 0.6), b, (0, -0.68, 0.76), (1, 0.5, 1.1), sub=1)
        self.limbs('goblin', 'goblin', 'goblin', 'goblin')
        for s in (-1, 1):
            torus('bracelet', 0.17, 0.05, M('gold'), self.legs['L' if s > 0 else 'R'][1], (0, 0, 0.26), seg=20)
        g = empty('gh', parent=h); g.scale = (1.18,) * 3
        goblin_head(g)
        for z, r in ((-0.31, 0.24), (-0.42, 0.20)):     # chins
            sphere('chins', r, M('goblin'), g, (0, -0.16, z), (1.5, 1, 0.55), seg=20)
        sphere('wart', 0.05, M('dgoblin'), g, (0.10, -0.60, 0.02), seg=10)
        e = tilted(g, 10); e.rotation_euler[1] = rad(9)
        crown(e, 0.27, 0.40, 0.36, 7, True)
        sphere('velvetcap', 0.37, M('velvet'), e, (0, 0, 0.36), (1, 1, 0.75), seg=24)
        w = self.weapon                                 # a thigh bone with a skull on it
        pole(w, -0.55, 0.80, 0.075, 'bone')
        for s in (-1, 1):
            sphere('knob', 0.11, M('bone'), w, (0.07 * s, 0, -0.58), seg=14)
        sphere('skull', 0.29, M('bone'), w, (0, 0, 1.02), (1, 1.05, 0.95), seg=24); box('teeth', 0.26, 0.24, 0.16, M('bone'), w, (0, -0.12, 0.78), bevel=0.05)
        for s in (-1, 1):
            sphere('sock', 0.085, M('black'), w, (0.115 * s, -0.255, 1.02), (1, 0.6, 1.1), seg=14)
            sphere('light', 0.035, shine('emer', '#38e07a', 0.9), w, (0.115 * s, -0.30, 1.02), seg=10)
            cone('horn', 0.075, 0, 0.32, M('gold'), w, (0.25 * s, 0, 1.26), (0, rad(28 * s), 0), seg=10)
        self.carry = empty('carry', parent=b)
        sphere('bomb', 0.32, mat('e_bomb', '#2a2838', 0.25, metal=0.3), self.carry, (0, 0, 0.10), seg=28)
        cone('neck', 0.10, 0.09, 0.12, M('iron'), self.carry, (0, 0, 0.44), seg=14)
        tube('fuse', [(0, 0, 0.48), (0.04, 0, 0.60), (0.13, 0, 0.66)], [0.03] * 3, M('rope'), self.carry)
        sphere('spark', 0.09, shine('f2', '#ffe27a', 1.9), self.carry, (0.15, 0, 0.68), seg=12)

    def frames(self):
        hurl = mirrored(THROW, wd=(-0.20, -0.30, 1))
        for p in hurl[:2]:
            p['load'] = True
        leap = [dict(bob=-0.16, lean=20, hp=-16, rh=(-0.70, 0.16, 0.80), lh=(0.70, 0.16, 0.80), wd=(-0.3, 0.5, 0.8), lf=(0.04, 0), rf=(-0.04, 0)),
                dict(lean=-10, hp=-14, rh=(-0.60, -0.10, 1.68), lh=(0.62, -0.10, 1.60), wd=(-0.1, 0.3, 1), lf=(-0.16, 0.20), rf=(0.06, 0.26)),
                dict(bob=-0.18, lean=20, hp=-20, rh=(-0.52, -0.66, 0.60), lh=(0.60, -0.52, 0.56), wd=(0.1, -1, 0.35), lf=(-0.12, 0), rf=(-0.02, 0)),
                dict(bob=-0.06, lean=8, hp=-10, rh=(-0.68, -0.36, 0.82), lh=(0.66, -0.30, 0.82), wd=(-0.05, -0.45, 1))]
        return dict(walk=walk(6, rh=sway(-0.76, -0.34, 0.88), lh=sway(0.74, -0.26, 0.82, -0.12), wd=(-0.10, -0.25, 1), lean=3, roll=lambda t: 8 * math.sin(t * TAU)), attack=SLAM, throw=hurl, leap=leap)


# ---------------------------------------------------------------- orcs
def orc_head(h, paint=False):
    sphere('skull', 0.43, M('orc'), h, (0, 0.02, 0.06), (1.05, 1.0, 0.95), seg=32)
    sphere('jaw', 0.36, M('orc'), h, (0, -0.15, -0.20), (1.32, 1.0, 0.78), seg=28)
    tube('ridge', [(-0.36, -0.31, 0.13), (-0.17, -0.44, 0.10), (0, -0.44, 0.085), (0.17, -0.44, 0.10), (0.36, -0.31, 0.13)], [0.04, 0.085, 0.07, 0.085, 0.04], M('dorc'), h)
    for s in (-1, 1):
        sphere('eye', 0.085, mat('e_oeye', '#fff2c2', 0.25, emit='#ffcf50', emit_strength=0.35), h, (0.17 * s, -0.395, 0.015), (1.1, 0.6, 0.9))
        sphere('iris', 0.045, mat('e_oiris', '#b3121b', 0.3), h, (0.16 * s, -0.442, 0.01), (1, 0.45, 1.1))
        sphere('ear', 0.12, M('orc'), h, (0.45 * s, 0.03, 0.02), (0.9, 0.5, 0.8)); cone('eartip', 0.085, 0, 0.26, M('orc'), h, (0.57 * s, 0.05, 0.09), (0, rad(62 * s), 0), seg=10)
        tube('tusk', [(0.20 * s, -0.42, -0.24), (0.24 * s, -0.51, -0.14), (0.24 * s, -0.50, 0.0)], [0.065, 0.055, 0.008], M('bone'), h, res=6)
        sphere('nostril', 0.03, M('black'), h, (0.045 * s, -0.505, -0.075), seg=8)
        if paint:
            tube('paint', [(0.17 * s, -0.455, -0.07), (0.20 * s, -0.485, -0.15), (0.21 * s, -0.49, -0.27)], [0.035, 0.04, 0.008], M('crimson'), h, res=5)
    sphere('nose', 0.10, M('dorc'), h, (0, -0.43, -0.055), (1.25, 0.8, 0.75))
    tube('mouth', [(-0.25, -0.41, -0.255), (0, -0.505, -0.225), (0.25, -0.41, -0.255)], [0.015, 0.028, 0.015], M('mouth'), h, res=6)


def axe(w, k=1.0, double=False, spike=True):
    pole(w, -0.62, 0.98 * k, 0.055, 'dwood')
    for z in (-0.35, 0.0, 0.3):
        torus('grip', 0.065, 0.025, M('leather'), w, (0, 0, z), seg=14)
    pts = [(0.03, 0.62), (0.22, 0.52), (0.42, 0.32), (0.55, 0.52), (0.58, 0.74), (0.55, 0.96), (0.42, 1.16), (0.22, 0.96), (0.03, 0.86)]
    for s in ((-1, 1) if double else (1,)):
        o = plate('blade', [(x * k, z * k) for x, z in pts], 0.08, M('dsteel'), w, (0, 0.04, 0), 0.03); o.scale = (s, 1, 1)
        o = plate('edge', [(0.44 * k, 0.32 * k), (0.60 * k, 0.52 * k), (0.635 * k, 0.74 * k), (0.60 * k, 0.96 * k), (0.44 * k, 1.16 * k), (0.52 * k, 0.74 * k)], 0.05, M('steel'), w, (0, 0.025, 0)); o.scale = (s, 1, 1)
    cone('collar', 0.10, 0.10, 0.40 * k, M('iron'), w, (0, 0, 0.74 * k), seg=12)
    if spike:
        cone('spike', 0.07, 0, 0.28, M('steel'), w, (0, 0, 1.08 * k), seg=8)


class Orc(Man):
    """A warrior: twice a goblin, bare arms, one spiked shoulder and an axe."""
    SH, THICK = V((0.46, 0, 1.12)), 1.45
    HEAD = V((0, -0.10, 1.58))
    PAINT = False

    def build(self, pants='rag', belt='dark'):
        b = self.body
        lathe('chest', [(0.50, 0.36), (0.58, 0.44), (0.80, 0.47), (1.04, 0.52), (1.20, 0.44), (1.32, 0.20)], M('orc'), b, 44)
        for s in (-1, 1):
            sphere('pec', 0.21, M('orc'), b, (0.18 * s, -0.36, 1.02), (1.1, 0.7, 0.85))
        lathe('kilt', [(0.28, 0.50), (0.31, 0.53), (0.52, 0.48), (0.70, 0.45)], M(pants), b, 48, lambda r, z, p: r * (1 + 0.08 * math.sin(9 * p) * (0.75 - z) * 2))
        lathe('belt', [(0.62, 0.45), (0.64, 0.51), (0.76, 0.51), (0.78, 0.45)], M(belt), b, 44)
        sphere('buckle', 0.12, M('bone'), b, (0, -0.51, 0.70), (1, 0.6, 1))
        self.limbs('orc', 'orc', 'dark', 'orc')
        for s in ('R', 'L'):
            torus('cuff', 0.19, 0.055, M('fur'), self.legs[s][1], (0, 0, 0.25), seg=20)

    def dress(self):
        b, h = self.body, self.head
        self.build('fur')
        tube('strap', [(-0.42, -0.12, 1.24), (-0.12, -0.53, 1.02), (0.26, -0.49, 0.80), (0.46, -0.10, 0.72)], [0.06] * 4, M('leather'), b)
        sphere('pauldron', 0.29, M('iron'), b, (0.50, 0, 1.20), (1, 1, 0.85))
        for i in range(3):
            a = rad(20 + 35 * i)
            cone('pspike', 0.075, 0, 0.26, M('bone'), b, (0.50 + 0.36 * math.cos(a), 0, 1.20 + 0.32 * math.sin(a)), (0, math.pi / 2 - a, 0), seg=8)
        torus('ptrim', 0.27, 0.035, M('rust'), b, (0.51, 0, 1.13), seg=24)
        orc_head(h, True)
        for i in range(6):                              # a crest of hair
            a = rad(-12 + 32 * i)
            sphere('crest', 0.15 - 0.012 * i, M('mane'), h, (0, 0.02 - 0.42 * math.cos(a + 0.6), 0.10 + 0.42 * math.sin(a + 0.6)), (0.6, 1, 1.15), seg=14)
        tube('tail', [(0, 0.40, 0.38), (0, 0.66, 0.40), (0, 0.76, 0.12)], [0.12, 0.13, 0.015], M('mane'), h)
        axe(self.weapon, 0.95)

    def frames(self):
        return dict(walk=walk(6, rh=sway(-0.70, -0.34, 0.90), lh=sway(0.70, -0.28, 0.84, -0.14), wd=(-0.10, -0.45, 1), lean=11, hp=-12), attack=SWING)


class OrcArcher(Archer):
    """An orc with a bow of horn, a bone mask pushed up and a fur collar."""
    SH, THICK = V((0.44, 0, 1.12)), 1.35
    HEAD = V((0, -0.10, 1.58))
    build = Orc.build

    def dress(self):
        b, h = self.body, self.head
        self.build('rag', 'leather')
        lathe('collar', [(0.98, 0.58), (1.02, 0.60), (1.16, 0.53), (1.30, 0.26)], M('fur'), b, 44, lambda r, z, p: r * (1 + 0.07 * math.sin(11 * p)))
        orc_head(h)
        e = tilted(h, 26)
        sphere('cap', 0.46, M('dfur'), e, (0, 0.02, 0.12), (1.03, 1.02, 0.85), seg=28)
        sphere('mask', 0.27, M('bone'), e, (0, -0.30, 0.42), (1.05, 0.8, 0.85), seg=24)
        for s in (-1, 1):
            sphere('sock', 0.07, M('black'), e, (0.11 * s, -0.49, 0.45), (1, 0.6, 1.1), seg=12)
            tube('horn', [(0.34 * s, -0.02, 0.38), (0.56 * s, -0.04, 0.50), (0.60 * s, -0.08, 0.74)], [0.09, 0.075, 0.008], M('bone'), e)
        q = empty('quiver', (-0.18, 0.52, 1.0), b); q.rotation_euler = (rad(-14), rad(-26), 0)
        cone('quiv', 0.15, 0.17, 0.66, M('dfur'), q, seg=16)
        for i in range(5):
            a = i * TAU / 5
            cone('fletch', 0.06, 0.03, 0.24, M('crimson') if i % 2 else M('dark'), q, (0.08 * math.cos(a), 0.08 * math.sin(a), 0.45), seg=4)
        bow(self, 'bone', 'crimson')
        self.bow.scale = (1.15, 1.0, 1.10)


class Warlord(Orc):
    """The orc warlord: black iron, a wolf on his shoulders and a two-headed axe."""
    SH, THICK = V((0.50, 0, 1.14)), 1.65
    HEAD = V((0, -0.14, 1.62))

    def dress(self):
        b, h = self.body, self.head
        self.build('crimson')
        lathe('plate', [(0.76, 0.50), (0.80, 0.54), (1.04, 0.575), (1.18, 0.50), (1.26, 0.34)], M('iron'), b, 44)
        for s in (-1, 1):
            tube('trim', [(0.05 * s, -0.56, 0.84), (0.26 * s, -0.55, 1.00), (0.38 * s, -0.40, 1.18)], [0.035] * 3, M('rust'), b)
        sphere('skull', 0.17, M('bone'), b, (0, -0.58, 1.02), (1, 0.6, 1), seg=20)
        for s in (-1, 1):
            sphere('sock', 0.05, M('black'), b, (0.065 * s, -0.68, 1.03), (1, 0.6, 1.2), seg=10)
            for z, y, r in ((1.30, 0, 0.36), (1.18, 0.02, 0.30)):
                sphere('pauldron', r, M('iron'), b, ((0.56 + 0.10 * (1.30 - z)) * s, y, z), (1, 1, 0.72))
            torus('ptrim', 0.34, 0.045, M('rust'), b, (0.57 * s, 0, 1.24), seg=28)
            for i in range(3):
                a = rad(12 + 36 * i)
                cone('pspike', 0.09, 0, 0.36, M('steel'), b, ((0.56 + 0.45 * math.cos(a)) * s, 0, 1.30 + 0.38 * math.sin(a)), (0, (math.pi / 2 - a) * s, 0), seg=8)
        lathe('wolf', [(1.02, 0.62), (1.06, 0.66), (1.20, 0.58), (1.36, 0.30)], M('dfur'), b, 52, lambda r, z, p: (r if math.cos(p) < 0.45 else r * 0.72) * (1 + 0.06 * math.sin(13 * p)))
        c = empty('cape', (0, 0.12, 0), b); c.scale = (1.3, 1.2, 1); cape(c, 'dfur', 'fur', 1.12)
        orc_head(h, True)
        e = tilted(h, 10)
        lathe('helm', [(0.13, 0.47), (0.17, 0.50), (0.34, 0.45), (0.48, 0.28), (0.54, 0.03)], M('iron'), e, 40)
        torus('rim', 0.49, 0.05, M('rust'), e, (0, 0, 0.17), seg=40)
        box('ridge', 0.10, 0.90, 0.10, M('rust'), e, (0, 0, 0.44), bevel=0.03).scale = (1, 0.7, 1)
        for s in (-1, 1):
            tube('horn', [(0.42 * s, 0.0, 0.28), (0.80 * s, -0.02, 0.36), (0.98 * s, -0.10, 0.70), (0.86 * s, -0.16, 0.98)], [0.15, 0.14, 0.09, 0.008], M('bone'), e, bevel_res=5)
            torus('hring', 0.155, 0.035, M('rust'), e, (0.55 * s, 0, 0.30), (0, rad(82 * s), 0), seg=20)
        tube('plume', [(0, 0.10, 0.52), (0, 0.24, 0.86), (0, 0.62, 0.80), (0, 0.84, 0.36)], [0.06, 0.16, 0.15, 0.015], M('crimson'), e)
        axe(self.weapon, 1.22, True)
        self.loads = list(self.weapon.children)

    def frames(self):
        rush = []
        for i in range(4):
            q = stride(i / 4, 0.36, 0.22)
            rush.append({**q, 'lean': 27, 'hp': -24, 'twist': -26 + 5 * math.sin(i / 4 * TAU), 'lh': (0.42, -0.56, 1.06), 'rh': (-0.66, 0.10, 1.02), 'wd': (-0.45, 0.35, 0.8)})
        hold = dict(THROW[3], rh=(-0.66, -0.44, 1.10), lh=(0.60, -0.30, 0.84), lean=6, twist=-6)
        return dict(walk=walk(6, rh=sway(-0.80, -0.36, 0.90), lh=sway(0.78, -0.28, 0.84, -0.14), wd=(-0.12, -0.40, 1), lean=9, hp=-12), attack=SLAM,
                    throw=[THROW[0], THROW[1], THROW[2], hold], rush=rush)


# ---------------------------------------------------------------- the castle
class Crossbowman(Man):
    """Castle guard with a crossbow, a painted shield on his back."""
    def dress(self):
        b, h = self.body, self.head
        self.torso(M('crimson'), M('crimson'))
        plate('tab', [(-0.15, 1.10), (0.15, 1.10), (0.17, 0.80), (-0.17, 0.80)], 0.03, M('cream'), b, (0, -0.375, 0), 0.02)
        plate('tab', [(-0.17, 0.66), (0.17, 0.66), (0.19, 0.36), (-0.19, 0.36)], 0.03, M('cream'), b, (0, -0.445, 0), 0.02)
        self.limbs('cream', 'brown', 'leather', 'leather')
        torus('mail', 0.32, 0.085, M('dsteel'), b, (0, 0, 1.17), seg=36)
        e = empty('pavise', (0, 0.48, 0.86), b); e.rotation_euler = (rad(-6), 0, math.pi); heater(e, M('crimson'), M('cream'), 1.0)
        face(h, 'hair')
        t = tilted(h, 14)                               # an open helmet that comes down at the back
        sphere('sallet', 0.53, M('steel'), t, (0, 0.05, 0.14), (1.0, 1.0, 0.90), seg=36)
        tube('tail', [(0.0, 0.42, 0.10), (0, 0.62, -0.10), (0, 0.78, -0.16)], [0.34, 0.20, 0.04], M('steel'), t)
        tube('hem', [(0.50 * math.sin(a), 0.03 - 0.52 * math.cos(a), 0.17) for a in [rad(-100 + i * 12.5) for i in range(17)]], [0.04] * 17, M('gold'), t, res=3)
        tube('plume', [(0, 0.02, 0.60), (0, 0.10, 0.80), (0, 0.38, 0.74), (0, 0.52, 0.44)], [0.04, 0.10, 0.09, 0.01], M('crimson'), t)
        w = self.weapon                                 # the stock runs along z, the prongs along x
        box('stock', 0.13, 0.13, 1.05, M('wood'), w, (0, 0, 0.28), bevel=0.03)
        tube('prod', [(-0.56, 0, 0.48), (-0.34, 0, 0.68), (0, 0, 0.76), (0.34, 0, 0.68), (0.56, 0, 0.48)], [0.025, 0.045, 0.06, 0.045, 0.025], M('dsteel'), w)
        torus('stirrup', 0.10, 0.025, M('iron'), w, (0, 0, 0.90), (rad(90), 0, 0), seg=16)
        self.cord = tube('cord', [(-0.56, 0.09, 0.48), (0, 0.09, 0.14), (0.56, 0.09, 0.48)], [0.014] * 3, M('cream'), w, smooth_handles=False)
        self.loads = [cone('quarrel', 0.03, 0.03, 0.66, M('cream'), w, (0, 0.10, 0.46), seg=8), cone('head', 0.06, 0, 0.16, M('steel'), w, (0, 0.10, 0.86), seg=6)]

    def apply(self, p):
        super().apply(p)
        c = self.cord.data.splines[0].bezier_points
        c[1].co = (0, 0.09, 0.14 if p['arrow'] else 0.48)
        for q in c:
            q.handle_left_type = q.handle_right_type = 'VECTOR'
        self.cord.data.update_tag()

    def frames(self):
        low = dict(rh=(-0.30, -0.36, 0.84), lh=(0.16, -0.66, 0.84), wd=(0.55, -1, -0.10), wr=0)
        up = dict(rh=(-0.16, -0.36, 1.16), lh=(0.02, -0.80, 1.14), wd=(0.02, -1, 0.0), lf=(-0.16, 0), rf=(0.16, 0), twist=-6)
        return dict(walk=walk(6, **low), attack=[dict(up, lean=2, rh=(-0.20, -0.36, 1.04), lh=(0.04, -0.78, 1.02)), dict(up, lean=5, hp=-10),
                                                 dict(up, lean=-6, rh=(-0.16, -0.24, 1.20), lh=(0.02, -0.66, 1.22), wd=(0.02, -1, 0.14), arrow=False), dict(low, arrow=False, lean=14, wd=(0.2, -0.6, -0.7), rh=(-0.12, -0.40, 1.0), lh=(0.10, -0.66, 0.64))])


class CastleLordMan(LordMan):
    """More gold, an ermine collar and a proper crown."""
    def dress(self):
        super().dress()
        lathe('mantle', [(0.98, 0.56), (1.01, 0.60), (1.14, 0.52), (1.26, 0.34)], M('ermine'), self.body, 48)
        for i in range(10):
            a = i * TAU / 10 + 0.31
            sphere('spot', 0.036, M('black'), self.body, (0.585 * math.sin(a), -0.585 * math.cos(a), 1.07), (1, 1, 1.5), seg=8)
        crown(self.head, 0.26, 0.47, 0.30, 8, True)


class CastleLord(Lord):
    MAN = CastleLordMan

    def frames(self):
        out = super().frames()
        up = dict(t=0, reach=0.05, lift=0, lh=(0.56, -0.20, 1.02), sd=(0.8, -1, 0.1), lean=-4)
        out['order'] = [dict(up, hpitch=-8, bob=0.05, rear=0.35, rh=(-0.56, -0.10, 1.40), wd=(-0.12, 0.05, 1)), dict(up, hpitch=-18, bob=0.14, rear=0.95, rh=(-0.44, -0.12, 1.66), wd=(0.05, 0.12, 1), hp=-14)]
        return out


# ---------------------------------------------------------------- smaller dragons
class Drake(Dragon):
    """No wings: a low, quick biter."""
    SKIN = ('drake', 'ddrake', 'dbelly', 'dfin')
    LEGS = ((0.70, -0.62, 0.9), (-0.70, -0.62, 0.9), (0.76, 0.62, 1.0), (-0.76, 0.62, 1.0))
    WINGED, GIRTH, HEAD_K, NECK_K, NECK_P, HORN_K = False, 0.86, 1.18, 0.72, 34, 0.35
    SPINE, SPINE_K = 'dfin', 1.9

    def frames(self):
        still = [(0, 0)] * 4
        fold = dict(flap=0, fold=1)
        def step(t):
            return [(-0.34 * math.sin((t + ph) * TAU), max(0, math.cos((t + ph) * TAU)) * 0.26) for ph in (0, 0.5, 0.5, 0)]
        w = [dict(fold, paws=step(i / 6), bob=0.07 * math.cos(i / 3 * TAU) - 0.12, roll=4 * math.sin(i / 6 * TAU), neck=5 * math.sin(i / 3 * TAU), tail=1.2 * math.sin(i / 6 * TAU), jaw=8) for i in range(6)]
        a = [dict(fold, paws=still, bob=-0.24, lean=-5, neck=-12, jaw=14, tail=0.4), dict(fold, paws=still, bob=-0.30, lean=-9, neck=-24, jaw=34, tail=0.8),
             dict(fold, paws=[(-0.30, 0.10), (-0.30, 0.10), (0.25, 0), (0.25, 0)], bob=-0.02, lean=9, neck=14, hp=8, jaw=40, tail=-0.4),
             dict(fold, paws=[(-0.12, 0), (-0.12, 0), (0.10, 0), (0.10, 0)], bob=-0.10, lean=5, neck=10, jaw=2, tail=-0.7)]
        return dict(walk=w, attack=a)


class Wyvern(Dragon):
    """Two legs, great wings, never on the ground."""
    SKIN = ('wyvern', 'dwyvern', 'wbelly', 'wfin')
    LEGS = ((0.50, 0.42, 0.8), (-0.50, 0.42, 0.8))
    WINGED, GIRTH, HEAD_K, NECK_K, NECK_P, HORN_K = True, 0.74, 1.05, 0.88, 12, 0.7

    def frames(self):
        def fly(i, **kw):
            s, c = math.sin(i / 6 * TAU), math.cos(i / 6 * TAU)
            return {**dict(paws=[(0.34, 0.40 - 0.05 * s)] * 2, toe=52, flap=14 + 40 * s, fold=0.0, bob=-0.12 * s, lean=-4, neck=4, hp=-8, jaw=6, tail=0.6 * c), **kw}
        return dict(walk=[fly(i) for i in range(6)], attack=[fly(1, lean=-12, neck=-18, jaw=14), fly(2, lean=-16, neck=-30, hp=-14, jaw=26), fly(4, lean=6, neck=24, hp=-4, jaw=46), fly(5, lean=2, neck=14, jaw=30)])


# name: (class, scale, frame size, pixels per unit, height of the frame's middle)
MODELS = {
    'peasant': (Peasant, 0.80, 208, 48, 0.75), 'digger': (Digger, 0.80, 208, 48, 0.80), 'thrower': (Thrower, 0.80, 176, 48, 0.85),
    'goblin': (Goblin, 0.68, 176, 48, 0.75), 'gobarcher': (GoblinArcher, 0.68, 176, 48, 0.75),
    'orc': (Orc, 1.02, 256, 46, 1.05), 'orcarcher': (OrcArcher, 0.98, 240, 46, 1.05),
    'soldier': (Soldier, 0.86, 224, 48, 0.85), 'crossbow': (Crossbowman, 0.84, 192, 48, 0.85), 'knight': (Knight, 0.98, 192, 48, 1.05), 'rider': (Rider, 0.98, 288, 46, 1.25),
    'drake': (Drake, 0.62, 256, 44, 0.75), 'wyvern': (Wyvern, 0.62, 288, 44, 1.0),
}
BOSSES = {                      # these get 16 angles
    'leader': (Leader, 1.26, 336, 46, 1.65), 'goblinking': (GoblinKing, 1.22, 336, 46, 1.55), 'warlord': (Warlord, 1.42, 400, 44, 1.75),
    'castlelord': (CastleLord, 1.20, 368, 44, 1.50), 'dragon': (Dragon, 1.12, 480, 40, 1.9),
}
MODELS.update(BOSSES)
# not in any wave at the moment, rendered only when named
SHELVED = {
    'torcher': (Torcher, 0.80, 176, 48, 0.85), 'archer': (Archer, 0.82, 160, 48, 0.85), 'lord': (Lord, 1.06, 320, 46, 1.35),
    'king': (King, 1.22, 304, 46, 1.75), 'catapult': (Catapult, 0.92, 288, 44, 1.0),
}


def turn(root, d, scale):
    root.rotation_euler = (0, 0, yaw_for_dir(d))
    root.scale = (scale,) * 3


def main():
    out, look = os.path.abspath(sys.argv[1]), sys.argv[2] == 'look'
    part, nparts = (0, 1) if look else (int(sys.argv[2]), int(sys.argv[3]))
    only = sys.argv[3:] if look else sys.argv[4:]
    os.makedirs(out, exist_ok=True)
    n = 0
    import lib
    for name, (cls, scale, size, ppu, mid) in {**MODELS, **SHELVED}.items():
        if name not in (only or MODELS):
            continue
        lib._mats.clear()
        sc = reset(samples=16 if look else 24, size=size, threads=2 if look else 1)
        camera(sc, size / ppu, mid)
        std_lights(sc)
        model = cls()
        anims, dirs = model.frames(), 16 if name in BOSSES else 8
        for anim, frames in anims.items():
            for f, p in enumerate(frames):
                if look and f not in (0, len(frames) // 2):
                    continue
                for d in range(0, 16, 16 // dirs):              # the picture's number counts the model's own angles
                    n += 1
                    if (n % nparts != part) or (look and d not in (4, 0) and not (d in (6, 12) and f == 0 and anim == 'walk')):
                        continue
                    model.apply({**REST, **p})
                    turn(model.root, d, scale)
                    bpy.context.view_layer.update()
                    render(f'{out}/{name}_{anim}_{f:02d}_{d * dirs // 16}.png')
        if part == 0:
            ax, ay = anchor_px(size, size / ppu, mid)
            json.dump(dict(ppu=ppu, size=size, anchor=[ax, ay], dirs=dirs, anims={a: len(fr) for a, fr in anims.items()}), open(f'{out}/{name}.json', 'w'))
        print('DONE', name, flush=True)


if __name__ == '__main__':
    main()
