"""The chibi wizard: model + rig. Front of the model is -Y, right hand is -X."""
import bpy, math, random
from mathutils import Vector, Matrix, Euler
from lib import *

V = Vector
TORSO = V((0, 0, 0.90))
HEAD = V((0, 0, 1.45))
HAT = V((0, 0.05, 2.13))
HAT_TILT = math.radians(-18)
SHOULDER_R = V((-0.38, 0.0, 1.27))
SHOULDER_L = V((0.38, 0.0, 1.27))

ROBE_PROFILE = [(0.13, 0.63), (0.17, 0.645), (0.25, 0.60), (0.36, 0.545), (0.52, 0.47), (0.70, 0.42),
                (0.86, 0.385), (1.00, 0.385), (1.12, 0.40), (1.25, 0.39), (1.36, 0.31), (1.45, 0.17)]

def robe_r(z):
    for (z0, r0), (z1, r1) in zip(ROBE_PROFILE, ROBE_PROFILE[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return ROBE_PROFILE[0][1] if z < ROBE_PROFILE[0][0] else ROBE_PROFILE[-1][1]

def folds(r, z, phi):
    a = 0.085 * max(0.0, min(1.0, (0.92 - z) / 0.7))
    return r * (1 + a * (0.65 * math.sin(11 * phi) + 0.35 * math.sin(5 * phi + 1.3)))


class Wizard:
    def __init__(self):
        random.seed(7)
        self.materials()
        self.root = empty('root')
        self.hips = empty('hips', parent=self.root)
        self.torso = empty('torso', TORSO, self.hips)
        self.head = empty('head', HEAD - TORSO, self.torso)
        self.hat = empty('hat', HAT - HEAD, self.head)
        self.hat.rotation_euler = (HAT_TILT, 0, 0)
        self.deform = []          # (object, rest coordinates) bent with the torso
        self.build_robe()
        self.build_feet()
        self.build_cape()
        self.build_head()
        self.build_face()
        self.build_beard()
        self.build_hat()
        self.build_arms()
        self.build_staff()

    def materials(self):
        self.m_robe = mat('robe', '#2c55d6', 0.72, bump=0.14, bump_scale=24)
        self.m_cape = mat('cape', '#2338a8', 0.78, bump=0.14, bump_scale=20)
        self.m_hat = mat('hatm', '#2a4cc4', 0.68, bump=0.14, bump_scale=18)
        self.m_lining = mat('lining', '#3a1f8c', 0.8)
        self.m_gold = mat('gold', '#ffc247', 0.32, metal=0.75, bump=0.08, bump_scale=40)
        self.m_cream = mat('cream', '#efdcae', 0.75, bump=0.2, bump_scale=30)
        self.m_leather = mat('leather', '#6b3a1c', 0.55, bump=0.25, bump_scale=26)
        self.m_dark = mat('darkleather', '#3a2117', 0.6, bump=0.2)
        self.m_wood = mat('wood', '#7a4a24', 0.7, bump=0.5, bump_scale=14)
        self.m_beard = mat('beard', '#f1ede4', 0.62, bump=0.16, bump_scale=55)
        self.m_beard2 = mat('beard2', '#d9d5d0', 0.66, bump=0.16, bump_scale=55)
        self.m_skin = mat('skin', '#f2b592', 0.52)
        self.m_nose = mat('nose', '#ec9c80', 0.45)
        self.m_lip = mat('lip', '#c4665c', 0.45)
        self.m_eye = mat('eyewhite', '#fbf8f2', 0.25, emit='#fbf8f2', emit_strength=0.12)
        self.m_iris = mat('iris', '#4a2a14', 0.2, spec=0.6)
        self.m_black = mat('black', '#120a08', 0.25)
        self.m_glint = mat('glint', '#ffffff', 0.2, emit='#ffffff', emit_strength=1.4)
        self.m_gem = mat('gem', '#47c4ff', 0.15, emit='#47c4ff', emit_strength=1.25)
        self.m_potion = mat('potion', '#46d17a', 0.12, emit='#2fbf62', emit_strength=0.5, spec=0.8)

    # -- helpers: meshes are authored in world rest coordinates -------------
    def on(self, ob, parent_rest):
        ob.location = V(ob.location) - parent_rest
        return ob

    def bend(self, ob):
        self.deform.append((ob, [v.co.copy() for v in ob.data.vertices]))
        return ob

    def build_robe(self):
        h = self.hips
        prof = ROBE_PROFILE
        self.bend(lathe('robe', prof, self.m_robe, h, 88, folds))
        self.bend(lathe('hem', [(0.125, 0.645), (0.15, 0.668), (0.215, 0.645), (0.235, 0.615)], self.m_gold, h, 88, folds))
        # cream front panel with gold edging
        def panel(name, a0, a1, grow, material, z0=0.15, z1=1.22, n=8):
            zs = [z0 + (z1 - z0) * i / 24 for i in range(25)]
            verts, faces = [], []
            for z in zs:
                for k in range(n + 1):
                    phi = a0 + (a1 - a0) * k / n
                    r = folds(robe_r(z), z, phi) * (1 + grow) + 0.008
                    verts.append((r * math.sin(phi), -r * math.cos(phi), z))
            for j in range(len(zs) - 1):
                for k in range(n):
                    a = j * (n + 1) + k
                    faces.append((a, a + 1, a + n + 2, a + n + 1))
            return self.bend(mesh_obj(name, verts, faces, material, h))
        panel('panel', -0.27, 0.27, 0.025, self.m_cream)
        panel('edgeL', 0.25, 0.34, 0.045, self.m_gold, n=2)
        panel('edgeR', -0.34, -0.25, 0.045, self.m_gold, n=2)
        self.bend(lathe('belt', [(0.82, 0.40), (0.835, 0.432), (0.955, 0.43), (0.97, 0.40)], self.m_leather, h, 64))
        self.on(box('buckle', 0.19, 0.07, 0.17, self.m_gold, h, (0, -0.445, 0.895), bevel=0.025), V())
        self.on(box('buckle_in', 0.09, 0.075, 0.075, self.m_dark, h, (0, -0.458, 0.895), bevel=0.01), V())
        # pouch and potion flask on the belt
        sphere('pouch', 0.13, self.m_leather, h, (0.37, -0.25, 0.76), (1, 0.75, 1.05))
        sphere('pouchflap', 0.10, self.m_dark, h, (0.385, -0.285, 0.815), (1.15, 0.75, 0.5))
        sphere('flask', 0.095, self.m_potion, h, (-0.36, -0.27, 0.72))
        cone('flaskneck', 0.038, 0.038, 0.09, self.m_cream, h, (-0.36, -0.27, 0.83))
        cone('flaskcork', 0.045, 0.045, 0.045, self.m_leather, h, (-0.36, -0.27, 0.885))
        # shoulder mantle
        t = self.torso
        def mantle_folds(r, z, phi):
            return r * (1 + 0.035 * math.sin(9 * phi) * max(0, (1.34 - z) * 4))
        self.on(lathe('mantle', [(1.10, 0.515), (1.20, 0.50), (1.31, 0.43), (1.40, 0.30), (1.47, 0.16)],
                      self.m_cape, t, 72, mantle_folds), TORSO)
        self.on(lathe('mantletrim', [(1.075, 0.512), (1.09, 0.545), (1.135, 0.535), (1.15, 0.505)],
                      self.m_gold, t, 72, mantle_folds), TORSO)
        self.on(ico('brooch', 0.085, self.m_gem, t, (0, -0.515, 1.165), (1, 0.6, 1), sub=1), TORSO)
        self.on(torus('broochring', 0.09, 0.028, self.m_gold, t, (0, -0.51, 1.165), (math.radians(90), 0, 0)), TORSO)

    def build_feet(self):
        self.feet = {}
        for side, x in (('L', 0.23), ('R', -0.23)):
            f = empty('foot' + side, (x, -0.06, 0), self.root)
            sphere('boot' + side, 1.0, self.m_leather, f, (0, -0.27, 0.125), (0.165, 0.27, 0.125))
            sphere('sole' + side, 1.0, self.m_dark, f, (0, -0.27, 0.055), (0.175, 0.285, 0.055))
            tube('curl' + side, [(0, -0.44, 0.09), (0, -0.57, 0.12), (0, -0.60, 0.23), (0, -0.53, 0.26)],
                 [0.085, 0.06, 0.038, 0.018], self.m_leather, f)
            sphere('toebell' + side, 0.042, self.m_gold, f, (0, -0.53, 0.265))
            self.feet[side] = (f, V((x, -0.06, 0)))

    # cape: a parametric sheet that is re-shaped each frame
    CU, CV = 40, 26

    def cape_point(self, u, v, lift, phase, extra=0.0):
        phi = math.pi + u * (1.78 + 0.1 * v)
        r = 0.43 + 0.40 * v ** 1.25 + extra
        r += (0.055 * math.sin(u * 11 + 0.6) + 0.025 * math.sin(u * 5)) * v
        z = 1.34 - v * 1.20
        x = r * math.sin(phi)
        y = -r * math.cos(phi)
        y += lift * 0.85 * v ** 1.5 + 0.075 * math.sin(v * 5.2 - phase + u * 1.5) * v * (0.35 + abs(lift))
        x += 0.05 * math.sin(v * 4.0 - phase * 1.0) * v * abs(lift)
        z += max(0.0, lift) * 0.55 * v ** 2
        return V((x, y, z)) - TORSO

    def build_cape(self):
        verts, faces = [], []
        for j in range(self.CV + 1):
            for i in range(self.CU + 1):
                verts.append(self.cape_point(i / self.CU * 2 - 1, j / self.CV, 0, 0))
        for j in range(self.CV):
            for i in range(self.CU):
                a = j * (self.CU + 1) + i
                faces.append((a, a + self.CU + 1, a + self.CU + 2, a + 1))
        self.cape = mesh_obj('cape', verts, faces, self.m_cape, self.torso)
        self.cape.data.materials.append(self.m_lining)
        s = self.cape.modifiers.new('solid', 'SOLIDIFY'); s.thickness = 0.032; s.offset = 0
        s.material_offset = 1
        self.cape_trims = []
        for kind in ('hem', 'L', 'R'):
            n = 25 if kind == 'hem' else 11
            t = tube('capetrim' + kind, [(0, 0, k * 0.01) for k in range(n)], [0.032] * n, self.m_gold,
                     self.torso, bevel_res=2, res=4)
            self.cape_trims.append((kind, t))
        # standing collar behind the head
        verts, faces = [], []
        rows, cols = 6, 36
        for j in range(rows + 1):
            k = j / rows
            for i in range(cols + 1):
                u = i / cols * 2 - 1
                phi = math.pi + u * 1.9
                r = 0.36 + 0.17 * k + 0.02 * math.sin(u * 9) * k
                z = 1.33 + k * (0.36 - 0.14 * abs(u))
                verts.append(V((r * math.sin(phi), -r * math.cos(phi), z)) - TORSO)
        for j in range(rows):
            for i in range(cols):
                a = j * (cols + 1) + i
                faces.append((a, a + cols + 1, a + cols + 2, a + 1))
        c = mesh_obj('collar', verts, faces, self.m_cape, self.torso)
        c.data.materials.append(self.m_lining)
        s = c.modifiers.new('solid', 'SOLIDIFY'); s.thickness = 0.04; s.offset = 0; s.material_offset = 1
        top = [verts[rows * (cols + 1) + i] for i in range(0, cols + 1, 3)]
        tube('collartrim', top, [0.028] * len(top), self.m_gold, self.torso, bevel_res=2)

    def shape_cape(self, lift, phase, sink=0.0):
        floor = sink + 0.03 - TORSO.z
        def at(u, v, extra=0.0):
            p = self.cape_point(u, v, lift, phase, extra)
            if p.z < floor:
                spread = 1 + (floor - p.z) * 0.35
                p = V((p.x * spread, p.y * spread, floor + 0.02 * v))
            return p
        me = self.cape.data
        for j in range(self.CV + 1):
            for i in range(self.CU + 1):
                me.vertices[j * (self.CU + 1) + i].co = at(i / self.CU * 2 - 1, j / self.CV)
        me.update()
        for kind, t in self.cape_trims:
            pts = t.data.splines[0].bezier_points
            n = len(pts)
            for k in range(n):
                a = k / (n - 1)
                if kind == 'hem':
                    p = at(a * 2 - 1, 1.0, 0.008)
                else:
                    p = at(1 if kind == 'L' else -1, a, 0.008)
                pts[k].co = p
                pts[k].handle_left_type = pts[k].handle_right_type = 'AUTO'
            t.data.update_tag()

    def build_head(self):
        parts = [
            sphere('cranium', 0.47, None, loc=(0, 0.0, 1.87), scale=(1.03, 0.96, 0.95)),
            sphere('jaw', 1.0, None, loc=(0, -0.09, 1.66), scale=(0.405, 0.345, 0.245)),
            sphere('chin', 0.155, None, loc=(0, -0.31, 1.545), scale=(1.15, 1, 0.85)),
            sphere('cheekL', 0.19, None, loc=(0.235, -0.295, 1.70)),
            sphere('cheekR', 0.19, None, loc=(-0.235, -0.295, 1.70)),
            sphere('brow', 1.0, None, loc=(0, -0.33, 1.975), scale=(0.37, 0.155, 0.085)),
        ]
        head = join_remesh('headmesh', parts, 0.022, 7, None)
        skin, blush, shade = lin('#f3b794'), lin('#ee7f74'), lin('#dc9273')

        def colour(p):
            c = V(skin)
            for sx in (-1, 1):
                d = (p - V((0.27 * sx, -0.465, 1.70))).length
                k = max(0.0, 1 - d / 0.19) ** 0.8
                c = c.lerp(V(blush), min(1, k * 1.15))
                d2 = (p - V((0.175 * sx, -0.43, 1.855))).length
                c = c.lerp(V(shade), max(0.0, 1 - d2 / 0.17) * 0.8)
            return tuple(c)
        paint(head, colour)
        head.data.materials.clear()
        head.data.materials.append(vcol_mat('skinv', rough=0.5))
        head.parent = self.head
        head.location = -HEAD

    def build_face(self):
        self.shut = []
        h = self.head
        o = lambda ob: self.on(ob, HEAD)
        # nose: bridge, tip and wings
        o(tube('bridge', [(0, -0.435, 1.93), (0, -0.50, 1.84), (0, -0.53, 1.76)], [0.038, 0.05, 0.07], self.m_nose, h))
        o(sphere('nosetip', 0.108, self.m_nose, h, (0, -0.545, 1.735), (1.05, 1.0, 0.92)))
        for sx in (-1, 1):
            o(sphere('nostril', 0.06, self.m_nose, h, (0.078 * sx, -0.515, 1.715)))
            # eyes
            ex = 0.178 * sx
            o(sphere('eye', 0.102, self.m_eye, h, (ex, -0.425, 1.85), (1.02, 0.6, 1.12)))
            o(sphere('iris', 0.070, self.m_iris, h, (ex - 0.012 * sx, -0.478, 1.843), (1, 0.45, 1.14)))
            o(sphere('pupil', 0.043, self.m_black, h, (ex - 0.014 * sx, -0.505, 1.840), (1, 0.4, 1.15)))
            o(sphere('glint', 0.022, self.m_glint, h, (ex - 0.04, -0.524, 1.875)))
            o(sphere('glint2', 0.010, self.m_glint, h, (ex + 0.012, -0.522, 1.815)))
            o(tube('lid', [(ex - 0.105, -0.455, 1.875), (ex - 0.045, -0.51, 1.945), (ex + 0.05, -0.507, 1.945),
                           (ex + 0.108, -0.45, 1.88)], [0.006, 0.017, 0.017, 0.006], self.m_dark, h))
            # bushy eyebrows, inner end low for a determined look
            o(tube('brow', [(0.065 * sx, -0.515, 2.035), (0.17 * sx, -0.54, 2.07), (0.30 * sx, -0.47, 2.055),
                            (0.41 * sx, -0.36, 2.03)], [0.030, 0.062, 0.048, 0.006], self.m_beard, h))
            o(tube('browtuft', [(0.13 * sx, -0.52, 2.035), (0.27 * sx, -0.50, 2.095), (0.40 * sx, -0.40, 2.11)],
                   [0.035, 0.035, 0.004], self.m_beard, h))
            # ears
            o(sphere('ear', 0.125, self.m_skin, h, (0.49 * sx, -0.02, 1.80), (0.5, 0.8, 1.15)))
            o(sphere('earin', 0.07, self.m_nose, h, (0.535 * sx, -0.045, 1.80), (0.35, 0.8, 1.1)))
            # moustache
            o(tube('stache', [(0.01 * sx, -0.555, 1.655), (0.17 * sx, -0.585, 1.615), (0.33 * sx, -0.51, 1.545),
                              (0.47 * sx, -0.42, 1.565), (0.52 * sx, -0.38, 1.645)],
                   [0.058, 0.095, 0.062, 0.03, 0.006], self.m_beard, h))
            o(tube('stache2', [(0.02 * sx, -0.55, 1.625), (0.14 * sx, -0.57, 1.555), (0.27 * sx, -0.52, 1.47),
                               (0.37 * sx, -0.45, 1.45)], [0.045, 0.062, 0.035, 0.004], self.m_beard2, h))
        for sx in (-1, 1):
            ex = 0.178 * sx
            self.shut.append(o(sphere('lidshut', 0.103, self.m_skin, h, (ex, -0.436, 1.85), (1.04, 0.66, 1.14))))
            self.shut.append(o(tube('shutline', [(ex - 0.10, -0.485, 1.87), (ex, -0.515, 1.835), (ex + 0.10, -0.485, 1.87)],
                                    [0.008, 0.022, 0.008], self.m_dark, h)))
        o(sphere('mouth', 0.07, self.m_black, h, (0, -0.47, 1.565), (1.1, 0.5, 0.55)))
        o(sphere('lip', 0.055, self.m_lip, h, (0, -0.488, 1.535), (1.3, 0.6, 0.55)))

    def build_beard(self):
        h = self.head
        o = lambda ob: self.on(ob, HEAD)
        base = join_remesh('beardbase', [
            sphere('b1', 1.0, None, loc=(0, -0.27, 1.40), scale=(0.34, 0.215, 0.20)),
            sphere('b2', 1.0, None, loc=(0, -0.37, 1.23), scale=(0.23, 0.17, 0.22)),
            sphere('b3', 1.0, None, loc=(0, -0.43, 1.06), scale=(0.11, 0.10, 0.16)),
            sphere('b4', 1.0, None, loc=(0.27, -0.20, 1.53), scale=(0.17, 0.19, 0.17)),
            sphere('b5', 1.0, None, loc=(-0.27, -0.20, 1.53), scale=(0.17, 0.19, 0.17)),
        ], 0.022, 5, self.m_beard2)
        base.parent = h; base.location = -HEAD

        def lock(a, start_r, start_z, end, bulge, width, material, curl=0.0):
            p0 = V((start_r * math.sin(a), -start_r * math.cos(a), start_z))
            p2 = V(end)
            p1 = p0.lerp(p2, 0.45) + V((math.sin(a) * 0.05, -bulge, 0.02))
            pm = p0.lerp(p2, 0.78) + V((math.sin(a * 2 + curl) * 0.035, -bulge * 0.55, 0))
            o(tube('lock', [p0, p1, pm, p2], [width * 0.62, width, width * 0.62, 0.006], material, h, bevel_res=2, res=8))

        # side burns, then three overlapping layers of locks
        for sx in (-1, 1):
            o(tube('burn', [(0.46 * sx, -0.10, 1.95), (0.47 * sx, -0.20, 1.72), (0.38 * sx, -0.33, 1.52),
                            (0.24 * sx, -0.43, 1.36)], [0.05, 0.095, 0.08, 0.008], self.m_beard, h))
        for layer, (count, spread, start_r, start_z, zend, ydepth, bulge, width, m) in enumerate((
                (11, 1.45, 0.43, 1.60, 1.10, -0.36, 0.13, 0.088, self.m_beard2),
                (10, 1.15, 0.47, 1.52, 1.00, -0.45, 0.12, 0.082, self.m_beard),
                (7, 0.75, 0.49, 1.47, 1.07, -0.54, 0.09, 0.070, self.m_beard))):
            for i in range(count):
                k = i / (count - 1) * 2 - 1
                a = k * spread + random.uniform(-0.05, 0.05)
                z0 = start_z + 0.16 * k * k + random.uniform(-0.02, 0.02)
                end = (k * (0.30 - 0.06 * layer), ydepth + 0.10 * k * k + random.uniform(-0.03, 0.02),
                       zend + 0.36 * k * k - (1 - abs(k)) * 0.04 + random.uniform(-0.035, 0.035))
                lock(a, start_r, z0, end, bulge, width * random.uniform(0.88, 1.12), m, curl=i * 1.7)
        # white hair spilling out under the back of the hat
        for i in range(19):
            a = math.radians(82 + i * (196 / 18))
            r0 = 0.44
            p0 = V((r0 * math.sin(a), -r0 * math.cos(a), 2.08))
            p1 = V((0.56 * math.sin(a), -0.55 * math.cos(a), 1.82))
            wob = random.uniform(-0.1, 0.1)
            p2 = V((0.55 * math.sin(a + wob), -0.54 * math.cos(a + wob), 1.56 + random.uniform(-0.06, 0.05)))
            p3 = V((0.63 * math.sin(a + wob * 2), -0.61 * math.cos(a + wob * 2), 1.50 + random.uniform(-0.05, 0.08)))
            o(tube('hair', [p0, p1, p2, p3], [0.07, 0.105, 0.072, 0.006],
                   self.m_beard if i % 2 else self.m_beard2, h, bevel_res=2, res=8))

    def build_hat(self):
        hat = self.hat
        # wide wavy brim
        rings, seg = 12, 72
        verts, faces = [], []
        for j in range(rings + 1):
            k = j / rings
            r = 0.38 + 0.52 * k
            for i in range(seg):
                p = i * math.tau / seg
                z = -0.115 * k ** 2 + 0.045 * math.sin(3 * p + 0.7) * k + 0.02 * math.sin(7 * p) * k * k
                verts.append((r * math.sin(p), -r * math.cos(p), z))
        for j in range(rings):
            for i in range(seg):
                a = j * seg + i; b = j * seg + (i + 1) % seg
                faces.append((a, a + seg, b + seg, b))
        brim = mesh_obj('brim', verts, faces, self.m_hat, hat)
        brim.data.materials.append(self.m_lining)
        s = brim.modifiers.new('solid', 'SOLIDIFY'); s.thickness = 0.06; s.offset = 0; s.material_offset = 1
        edge = [verts[rings * seg + i] for i in range(0, seg, 3)]
        tube('brimtrim', edge + edge[:2], [0.040] * (len(edge) + 2), self.m_gold, hat, bevel_res=2)

        def spine(t):
            return V((0.16 * t ** 2.4, 0.62 * t ** 2.6, 1.20 * t - 0.27 * t ** 3.2))

        def radius(t):
            base = 0.475 * (1 - t) ** 0.82 + 0.035
            return base * (1 + 0.05 * math.sin(t * 21) * math.sin(math.pi * min(1, t * 1.25)) ** 2)

        rows, seg = 30, 48
        verts, faces = [], []
        for j in range(rows + 1):
            t = j / rows
            c = spine(t)
            d = (spine(min(1, t + 0.02)) - spine(max(0, t - 0.02))).normalized()
            q = V((0, 0, 1)).rotation_difference(d)
            r = radius(t)
            for i in range(seg):
                p = i * math.tau / seg
                verts.append(c + q @ V((r * math.sin(p), -r * math.cos(p), 0)))
        for j in range(rows):
            for i in range(seg):
                a = j * seg + i; b = j * seg + (i + 1) % seg
                faces.append((a, b, b + seg, a + seg))
        faces.append(tuple(range(rows * seg, rows * seg + seg)))
        mesh_obj('crown', verts, faces, self.m_hat, hat)
        lathe('band', [(0.02, 0.478), (0.05, 0.505), (0.17, 0.465), (0.195, 0.43)], self.m_leather, hat, 56)
        lathe('bandtrim', [(0.18, 0.455), (0.20, 0.468), (0.225, 0.42)], self.m_gold, hat, 56)
        box('hbuckle', 0.21, 0.06, 0.18, self.m_gold, hat, (0, -0.50, 0.11), (math.radians(-12), 0, 0), bevel=0.025)
        ico('hgem', 0.06, self.m_gem, hat, (0, -0.535, 0.11), (1, 0.6, 1), sub=1)
        tip = spine(1.0)
        sphere('tipball', 0.075, self.m_gold, hat, tip)
        # embroidered stars
        for t, ang, size in ((0.42, -0.55, 0.10), (0.56, 0.75, 0.08), (0.33, 2.3, 0.075), (0.5, -2.2, 0.07), (0.68, -0.15, 0.05)):
            c = spine(t); r = radius(t) * 1.04 + 0.016
            d = (spine(min(1, t + 0.02)) - spine(max(0, t - 0.02))).normalized()
            q = V((0, 0, 1)).rotation_difference(d)
            pos = c + q @ V((r * math.sin(ang), -r * math.cos(ang), 0))
            n = q @ V((math.sin(ang), -math.cos(ang), 0.36)).normalized()
            s = star('hstar', size, size * 0.45, 0.022, self.m_gold, hat, pos)
            s.rotation_mode = 'QUATERNION'
            s.rotation_quaternion = V((0, -1, 0)).rotation_difference(n)

    def build_arms(self):
        self.arms = {}
        for side, sx in (('R', -1), ('L', 1)):
            sh = SHOULDER_R if sx < 0 else SHOULDER_L
            piv = empty('arm' + side, sh - TORSO, self.torso)
            sl = lathe('sleeve' + side, [(0.0, 0.11), (0.15, 0.155), (0.45, 0.15), (0.72, 0.17), (0.92, 0.215), (1.0, 0.23)],
                       self.m_robe, piv, 40, lambda r, z, p: r * (1 + 0.05 * math.sin(7 * p) * z))
            cuff = torus('cuff' + side, 0.212, 0.042, self.m_gold, piv)
            inner = sphere('cuffin' + side, 0.19, self.m_lining, piv, scale=(1, 1, 0.22))
            sphere('shoulderpuff' + side, 0.14, self.m_robe, piv)
            hand = empty('hand' + side, parent=self.torso)
            parts = [sphere('palm', 0.115, None, loc=(0, 0, 0), scale=(1, 0.95, 1.08)),
                     sphere('thumb', 0.058, None, loc=(-0.085 * sx, -0.07, 0.02)),
                     sphere('f1', 0.052, None, loc=(-0.05, -0.085, -0.06)),
                     sphere('f2', 0.054, None, loc=(0.008, -0.095, -0.065)),
                     sphere('f3', 0.050, None, loc=(0.062, -0.08, -0.06))]
            m = join_remesh('mitt' + side, parts, 0.018, 2, self.m_skin)
            m.parent = hand
            self.arms[side] = (piv, sl, cuff, inner, hand, sh)

    def build_staff(self):
        st = empty('staff', parent=self.torso)
        self.staff = st
        pts = [(0, 0, -0.80), (0.018, 0.008, -0.45), (-0.012, -0.006, -0.10), (0.016, 0.0, 0.30),
               (-0.022, 0.010, 0.68), (0.012, -0.006, 1.00), (0.0, 0.0, 1.22)]
        tube('shaft', pts, [0.040, 0.052, 0.056, 0.060, 0.064, 0.072, 0.085], self.m_wood, st)
        tube('crook', [(0, 0, 1.20), (-0.17, 0, 1.34), (-0.235, 0, 1.56), (-0.12, 0, 1.76), (0.06, 0, 1.79),
                       (0.17, 0, 1.70), (0.13, 0, 1.62)], [0.078, 0.075, 0.062, 0.05, 0.038, 0.026, 0.012], self.m_wood, st)
        tube('prong', [(0, 0, 1.22), (0.15, 0.0, 1.32), (0.205, 0, 1.45), (0.18, 0, 1.53)],
             [0.07, 0.05, 0.03, 0.008], self.m_wood, st)
        ico('staffgem', 0.145, self.m_gem, st, (0, 0, 1.52), (1, 1, 1.15), sub=1)
        for z, r in ((-0.14, 0.072), (-0.06, 0.072), (0.02, 0.072), (1.17, 0.095), (1.26, 0.092)):
            torus('wrap', r, 0.024, self.m_gold, st, (0, 0, z))
        cone('ferrule', 0.02, 0.062, 0.14, self.m_gold, st, (0, 0, -0.82))
        tube('ribbon', [(0.07, 0, 1.19), (0.13, -0.04, 1.02), (0.11, -0.02, 0.86), (0.17, -0.05, 0.72)],
             [0.028, 0.035, 0.028, 0.004], self.m_cream, st)
        self.gem = empty('gempoint', (0, 0, 1.52), st)

    # ---------------------------------------------------------------- posing
    def apply(self, p, direction):
        rad = math.radians
        self.root.rotation_euler = (0, 0, yaw_for_dir(direction) + rad(p['spin']))
        self.root.location = (0, 0, p['jump'])
        sq = p['sq']
        self.hips.location = (0, 0, p['bob'])
        for ob in self.shut:
            ob.hide_render = not p['blink']
        self.hips.scale = (1 / math.sqrt(sq), 1 / math.sqrt(sq), sq)
        lean, twist, roll = rad(p['lean']), rad(p['twist']), rad(p['roll'])
        self.torso.location = TORSO + V((0, 0, -p['sink']))
        rsq = p['rsq']
        self.torso.rotation_euler = (lean, roll, twist)
        # bend the robe smoothly with the torso
        for ob, rest in self.deform:
            me = ob.data
            for i, co in enumerate(rest):
                w = min(1.0, max(0.0, (co.z - 0.30) / 0.85))
                w = w * w * (3 - 2 * w)
                m = Euler((lean * w, roll * w, twist * w)).to_matrix()
                q = TORSO + m @ (co - TORSO)
                if rsq != 1.0:
                    spread = 1 + (1 - rsq) * 0.55
                    q = V((q.x * spread, q.y * spread, q.z * rsq))
                me.vertices[i].co = q
            me.update()
        self.head.rotation_euler = (rad(p['hp']), rad(p['hr']), rad(p['hy']))
        self.hat.rotation_euler = (HAT_TILT + rad(p['hat']), 0, 0)
        self.hat.location = HAT - HEAD + V((0, 0, p['hatz']))
        for side, key in (('R', 'rh'), ('L', 'lh')):
            piv, sl, cuff, inner, hand, sh = self.arms[side]
            target = V(p[key])
            hp = target - TORSO
            piv.location = sh - TORSO
            d = hp - piv.location
            dist = max(0.12, d.length)
            piv.rotation_mode = 'QUATERNION'
            piv.rotation_quaternion = V((0, 0, 1)).rotation_difference(d.normalized())
            reach = max(0.1, dist - 0.07)
            sl.scale = (1, 1, reach)
            cuff.location = (0, 0, reach)
            inner.location = (0, 0, reach - 0.015)
            hand.location = hp
            hand.rotation_mode = 'QUATERNION'
            # keep the thumb roughly forward; tilt the mitten with the arm
            hand.rotation_quaternion = V((0, 0, -1)).rotation_difference((d.normalized() + V((0, 0, -1.6))).normalized())
        self.staff.location = V(p['rh']) - TORSO
        sd = V(p['staff']).normalized()
        q = V((0, 0, 1)).rotation_difference(sd)
        self.staff.rotation_mode = 'QUATERNION'
        self.staff.rotation_quaternion = q
        for side, key in (('L', 'lf'), ('R', 'rf')):
            f, rest = self.feet[side]
            y, z, pitch = p[key]
            f.location = rest + V((0, y, z))
            f.rotation_euler = (rad(pitch), 0, 0)
        self.shape_cape(p['lift'], p['phase'], p['sink'])
        bpy.context.view_layer.update()

    def gem_world(self):
        return self.gem.matrix_world.translation.copy()


REST = dict(sink=0.0, rsq=1.0, blink=0, spin=0, jump=0, sq=1.0, bob=0, lean=0, twist=0, roll=0, hp=0, hr=0, hy=0, hat=0, hatz=0,
            rh=(-0.82, -0.25, 0.98), lh=(0.64, -0.16, 0.90), staff=(-0.10, -0.05, 1),
            lf=(0, 0, 0), rf=(0, 0, 0), lift=0.0, phase=0.0)

def pose(**kw):
    p = dict(REST)
    p.update(kw)
    return p
