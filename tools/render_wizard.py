"""Render every wizard frame. usage: python3 render_wizard.py OUT PART NPARTS [anim ...]
With BIG=<size> it redoes, on a wider canvas, only the frames that were clipped (see rerender_wide.sh)."""
import sys, os, math, json, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from mathutils import Vector
from lib import *
from wizard import Wizard, pose, TORSO, HEAD
from anims import ANIMS, sample

SIZE, ORTHO, TH = 224, 4.6, 1.60
if os.environ.get('BIG'):                        # same scale, wider frame (BIG=256, 288...), for far-reaching poses
    SIZE, ORTHO = int(os.environ['BIG']), 4.6 * int(os.environ['BIG']) / 224

BIG = bool(os.environ.get('BIG'))

def clipped(path):
    """True if the normal-size render of this frame runs into its border."""
    import cv2
    im = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if im is None:
        return False
    a = im[..., 3]
    return bool(max(a[0].max(), a[-1].max(), a[:, 0].max(), a[:, -1].max()) > 60)

def build_ice_armor(w):
    random.seed(11)
    ice = mat('iceA', '#c4ecff', 0.08, emit='#4fb6ff', emit_strength=0.45, spec=1.0, alpha=0.82)
    ice2 = mat('iceB', '#8fd4ff', 0.1, emit='#2f8fe8', emit_strength=0.55, spec=1.0, alpha=0.70)
    made = []
    def shard(parent, rest, pos, direction, length, width, m):
        d = Vector(direction).normalized()
        p = Vector(pos)
        length, width = length * 1.3, width * 1.45
        verts = [p - d * length * 0.18]
        q = Vector((0, 0, 1)).rotation_difference(d)
        for i in range(5):
            a = i * math.tau / 5
            verts.append(p + d * length * 0.28 + q @ Vector((math.cos(a) * width, math.sin(a) * width, 0)))
        verts.append(p + d * length)
        faces = []
        for i in range(5):
            j = (i + 1) % 5
            faces += [(0, 1 + j, 1 + i), (1 + i, 1 + j, 6)]
        o = mesh_obj('shard', [v - rest for v in verts], faces, m, parent, False)
        made.append(o)
    t, h = w.torso, w.head
    for sx in (-1, 1):  # shoulder spikes
        for pos, d, ln, wd in (((0.46, 0.0, 1.34), (0.55, 0.0, 1.0), 0.62, 0.14), ((0.56, -0.08, 1.24), (1.0, -0.2, 0.55), 0.48, 0.11),
                               ((0.50, 0.18, 1.25), (0.9, 0.5, 0.6), 0.44, 0.10)):
            shard(t, TORSO, (pos[0] * sx, pos[1], pos[2]), (d[0] * sx, d[1], d[2]), ln, wd, ice)
    for i in range(9):  # chest and belt plates
        a = (i - 4) * 0.27
        shard(t, TORSO, (0.47 * math.sin(a), -0.47 * math.cos(a), 1.00 - 0.02 * (i % 2)),
              (0.25 * math.sin(a), -0.25, -1), 0.30 + 0.06 * (i % 2), 0.09, ice2 if i % 2 else ice)
    for i in range(14):  # skirt of crystals
        a = i * math.tau / 14
        shard(t, TORSO, (0.66 * math.sin(a), -0.66 * math.cos(a), 0.12), (0.45 * math.sin(a), -0.45 * math.cos(a), 1),
              random.uniform(0.34, 0.56), 0.10, ice2 if i % 2 else ice)
    for i in range(9):  # crown around the hat
        a = i * math.tau / 9 + 0.15
        shard(h, HEAD, (0.55 * math.sin(a), 0.05 - 0.55 * math.cos(a), 2.20 + 0.16 * math.cos(a)),
              (0.35 * math.sin(a), -0.35 * math.cos(a), 1), random.uniform(0.28, 0.44), 0.075, ice)
    shell = glow_mat('iceshell', '#8fd8ff', 1.05, edge=0.72, power=1.6, core='#d9f6ff', peak=0.13)
    made.append(sphere('shell', 1.0, shell, t, Vector((0, 0, 0.93)) - TORSO, (0.80, 0.76, 1.02), seg=40))
    glint = mat('iceglint', '#ffffff', 0.2, emit='#ffffff', emit_strength=2.5)
    glints = [ico('glint', 0.035, glint, t, (0, 0, 0), sub=1) for _ in range(5)]
    return made, glints

def main():
    out, part, nparts = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
    only = sys.argv[4:]
    os.makedirs(out, exist_ok=True)
    sc = reset(samples=20, size=SIZE, threads=1)
    camera(sc, ORTHO, TH)
    std_lights(sc)
    w = Wizard()
    meta, n = {}, 0
    for name, (_, frames, _) in ANIMS.items():
        if only and name not in only:
            continue
        for f in range(frames):
            p = sample(name, f)
            for d in range(16):
                n += 1
                if n % nparts != part:
                    continue
                if BIG:                        # (checked after splitting the work, so parts never disagree)
                    fn = f'{name}_{f:02d}_{d:02d}.png'
                    best = os.path.join(out, fn)
                    if not os.path.exists(best):
                        best = os.path.join(os.path.dirname(out), 'wizard', fn)
                    if not clipped(best):
                        continue
                w.apply(p, d)
                g = w.gem_world()
                meta[f'{name}_{f}_{d}'] = [round(v, 1) for v in project(g, SIZE, ORTHO, TH)]
                render(f'{out}/{name}_{f:02d}_{d:02d}.png')
    if not BIG and (not only or 'icearmor' in only):
        shards, glints = build_ice_armor(w)
        hold = holdout_mat()
        armor = set(shards) | set(glints)
        for o in bpy.context.scene.collection.objects:
            if o.type in ('MESH', 'CURVE') and o not in armor:
                if not o.data.materials:
                    continue
                for i in range(len(o.data.materials)):
                    o.data.materials[i] = hold
        rng = random.Random(5)
        spots = [[Vector((rng.uniform(-0.6, 0.6), rng.uniform(-0.62, -0.4), rng.uniform(0.2, 1.4))) for _ in range(5)] for _ in range(4)]
        for f in range(4):
            for d in range(16):
                n += 1
                if n % nparts != part:
                    continue
                w.apply(pose(bob=0.02 * math.sin(f / 4 * math.tau)), d)
                for g, p in zip(glints, spots[f]):
                    g.location = p - TORSO
                render(f'{out}/icearmor_{f:02d}_{d:02d}.png')
    path = f'{out}/meta_{part}.json'
    if (only or BIG) and os.path.exists(path):          # a partial re-render must not lose the other frames' data
        meta = {**json.load(open(path))['gem'], **meta}
    anchor = anchor_px(SIZE, ORTHO, TH)
    json.dump({'gem': meta, 'anchor': anchor, 'ppu': SIZE / ORTHO, 'size': SIZE}, open(path, 'w'))

main()
