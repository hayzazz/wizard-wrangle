"""Every wizard animation, as keyframed or procedural poses."""
import math
from wizard import pose, REST

TAU = math.tau

def smooth(t):
    return t * t * (3 - 2 * t)

def keys(*ks):
    """ks = (time, pose-overrides). Returns f(t)."""
    frames = [(t, pose(**kw)) for t, kw in ks]
    def f(t):
        for (t0, a), (t1, b) in zip(frames, frames[1:]):
            if t <= t1:
                k = smooth((t - t0) / (t1 - t0)) if t1 > t0 else 1
                out = {}
                for key in REST:
                    if isinstance(a[key], tuple):
                        out[key] = tuple(x + (y - x) * k for x, y in zip(a[key], b[key]))
                    else:
                        out[key] = a[key] + (b[key] - a[key]) * k
                out['blink'] = a['blink'] if k < 0.5 else b['blink']
                return out
        return frames[-1][1]
    return f

def idle(t):
    s = math.sin(t * TAU)
    return pose(bob=0.022 * s, hp=1.5 * math.sin(t * TAU - 0.8), hat=1.5 * math.sin(t * TAU - 1.4),
                rh=(-0.82, -0.25, 0.98 + 0.018 * s), lh=(0.64 + 0.015 * s, -0.16, 0.90 + 0.025 * s),
                lift=0.03, phase=t * TAU, blink=0)

def walk(t):
    ph = t * TAU
    s, c = math.sin(ph), math.cos(ph)
    bob = 0.075 * abs(c)
    return pose(bob=bob, roll=6 * s, lean=9, twist=5 * s, hp=1, hat=3 * math.sin(2 * ph),
                lf=(-0.20 * s, max(0, c) * 0.17, -14 * max(0, c)),
                rf=(0.20 * s, max(0, -c) * 0.17, -14 * max(0, -c)),
                rh=(-0.82, -0.28 + 0.10 * s, 0.98 + bob * 0.6), staff=(-0.10, -0.12 + 0.08 * s, 1),
                lh=(0.68, -0.16 - 0.24 * s, 0.94 + bob * 0.5), lift=0.34, phase=ph * 1.0)

fireball = keys(
    (0.0, {}),
    (0.22, dict(lean=-12, twist=-30, rh=(-0.82, 0.30, 1.65), staff=(-0.15, 0.75, 0.65), lh=(0.35, -0.75, 1.25), hp=-8, sq=1.03)),
    (0.40, dict(lean=-19, twist=-42, rh=(-0.78, 0.42, 1.82), staff=(-0.05, 0.9, 0.5), lh=(0.28, -0.82, 1.32), hp=-10, sq=1.06)),
    (0.56, dict(lean=25, twist=20, rh=(-0.46, -0.82, 1.42), staff=(0.10, -1, 0.42), lh=(0.62, -0.40, 1.05), lift=0.28,
                sq=0.91, lf=(-0.22, 0, 0), rf=(0.14, 0, 0), hp=6)),
    (0.76, dict(lean=19, twist=13, rh=(-0.48, -0.78, 1.33), staff=(0.10, -1, 0.36), lh=(0.66, -0.32, 1.0), lift=0.18,
                lf=(-0.22, 0, 0), rf=(0.14, 0, 0))),
    (1.0, {}))

meteor = keys(
    (0.0, {}),
    (0.28, dict(rh=(-0.95, -0.15, 1.80), lh=(0.93, -0.15, 1.78), staff=(-0.18, 0.0, 1), hp=-20, lean=-8, sq=0.95, lift=0.15)),
    (0.55, dict(rh=(-0.96, -0.12, 1.92), lh=(0.95, -0.12, 1.90), staff=(-0.12, 0.05, 1), hp=-27, lean=-11, sq=1.08,
                jump=0.20, lift=0.3, lf=(0, 0.08, 14), rf=(0, 0.08, 14))),
    (0.73, dict(rh=(-0.60, -0.72, 0.98), staff=(-0.10, -0.75, 0.66), lh=(0.56, -0.68, 0.95), lean=27, hp=13,
                sq=0.86, lift=0.3)),
    (0.86, dict(rh=(-0.66, -0.66, 0.98), staff=(-0.10, -0.6, 0.8), lh=(0.60, -0.6, 0.95), lean=20, hp=9, sq=0.93, lift=0.18)),
    (1.0, {}))

BEAM = dict(rh=(-0.46, -0.66, 1.16), staff=(0.02, -1, 0.05), lh=(0.10, -0.84, 1.10), lean=9, twist=8,
            lf=(-0.22, 0, 0), rf=(0.18, 0, 0), hp=4, lift=0.25)
beam = keys(
    (0.0, {}),
    (0.45, dict(rh=(-0.82, 0.20, 1.20), staff=(-0.25, 0.3, 1), lh=(-0.05, -0.72, 1.18), lean=-9, twist=-28, sq=1.04)),
    (1.0, BEAM))

def beamloop(t):
    ph = t * TAU
    j = 0.022 * math.sin(ph * 2)
    return pose(**{**BEAM, 'rh': (-0.46, -0.66 + j, 1.16), 'lh': (0.10, -0.84 + j, 1.10), 'bob': 0.018 * math.sin(ph),
                   'lift': 0.42 + 0.08 * math.sin(ph), 'phase': ph, 'hat': -7 + 3 * math.sin(ph * 2), 'lean': 5 + 2 * math.sin(ph)})

armor = keys(
    (0.0, {}),
    (0.30, dict(rh=(-0.42, -0.66, 1.08), lh=(0.20, -0.68, 1.12), staff=(-0.65, -0.12, 0.75), lean=14, sq=0.90, hp=15, blink=1)),
    (0.52, dict(rh=(-0.34, -0.64, 1.02), lh=(0.14, -0.68, 1.08), staff=(-0.60, -0.10, 0.8), lean=19, sq=0.84, hp=20, blink=1)),
    (0.72, dict(rh=(-1.02, -0.26, 1.62), lh=(0.98, -0.26, 1.60), staff=(-0.24, 0, 1), lean=-11, sq=1.11, jump=0.20,
                hp=-15, lift=0.6, lf=(0, 0.1, 18), rf=(0, 0.1, 18))),
    (0.86, dict(rh=(-0.98, -0.26, 1.40), lh=(0.92, -0.26, 1.36), staff=(-0.18, 0, 1), sq=0.97, lift=0.3)),
    (1.0, {}))

STEAM = dict(rh=(-0.56, -0.46, 0.98), staff=(0.08, -1, 0.14), lh=(0.40, -0.82, 1.22), lean=13, twist=-7,
             lf=(-0.22, 0, 0), rf=(0.16, 0, 0), hp=7, lift=0.2)
steam = keys(
    (0.0, {}),
    (0.5, dict(rh=(-0.82, 0.22, 1.0), staff=(-0.2, -0.6, 0.6), lh=(0.55, 0.05, 1.15), lean=-12, sq=1.05, hp=-8)),
    (1.0, STEAM))

def steamloop(t):
    ph = t * TAU
    return pose(**{**STEAM, 'bob': 0.03 * math.sin(ph * 2), 'lean': 13 + 4 * math.sin(ph), 'sq': 1 - 0.035 * math.sin(ph),
                   'lift': 0.3 + 0.1 * math.sin(ph), 'phase': ph,
                   'lh': (0.40, -0.82 - 0.05 * math.sin(ph), 1.22 + 0.04 * math.cos(ph))})

def blizzard(t):
    # baton-twirl the staff beside the hat while the free hand conducts
    e = math.sin(math.pi * min(1, t * 1.02))
    ramp = smooth(min(1, t * 4)) * smooth(min(1, (1 - t) * 4))
    a = smooth(t) * TAU * 2
    rest, up = REST, dict(rh=(-1.02, -0.20, 1.50), lh=(0.86, -0.48, 1.74))
    mix = lambda k: tuple(x + (y - x) * ramp for x, y in zip(rest[k], up[k]))
    lc = mix('lh')
    return pose(rh=mix('rh'), lh=(lc[0] + 0.14 * math.cos(a) * ramp, lc[1], lc[2] + 0.14 * math.sin(a) * ramp),
                staff=(-0.10 - 0.05 * ramp, -0.05 - math.sin(a), math.cos(a)), hp=-12 * ramp, lean=-7 * ramp,
                twist=9 * math.sin(a) * ramp, bob=0.05 * e, lift=0.45 * ramp, phase=a, blink=0)

zipzap = keys(
    (0.0, dict(lean=16, sq=0.86, rh=(-0.82, 0.1, 0.9), staff=(-0.2, 0.55, 0.75), lh=(0.55, -0.4, 1.0))),
    (0.3, dict(lean=38, sq=0.90, rh=(-0.78, 0.48, 1.05), staff=(-0.10, 0.92, 0.34), lh=(0.42, -0.82, 1.20),
               lift=0.8, phase=1, jump=0.22, lf=(-0.38, 0.06, -10), rf=(0.36, 0.18, 35), hp=-12, hat=-12)),
    (0.6, dict(lean=34, rh=(-0.80, 0.45, 1.05), staff=(-0.10, 0.9, 0.38), lh=(0.45, -0.80, 1.18), lift=0.7, phase=3,
               jump=0.12, lf=(-0.34, 0.04, -8), rf=(0.32, 0.14, 30), hp=-10, hat=-10)),
    (0.82, dict(lean=-8, sq=0.90, rh=(-0.90, -0.3, 1.05), staff=(-0.2, -0.2, 1), lh=(0.9, -0.3, 1.1), lift=-0.12,
                lf=(-0.2, 0, 0), rf=(0.1, 0, 0))),
    (1.0, {}))

thunderclap = keys(
    (0.0, {}),
    (0.24, dict(sq=0.82, lean=12, rh=(-0.82, -0.36, 0.92), lh=(0.7, -0.3, 0.8), hp=10)),
    (0.50, dict(jump=0.78, sq=1.10, rh=(-0.80, -0.42, 1.86), lh=(0.92, -0.2, 1.74), staff=(-0.08, -0.08, 1),
                lf=(0.05, 0.28, 24), rf=(-0.08, 0.18, -12), lift=0.15, hp=-16, hat=7)),
    (0.68, dict(jump=0.0, sq=0.76, rh=(-0.70, -0.62, 0.82), staff=(0.0, -0.02, 1), lh=(0.92, -0.45, 0.82), lean=22,
                lift=0.42, hp=14, lf=(-0.14, 0, 0), rf=(0.14, 0, 0), blink=1, hat=-9)),
    (0.84, dict(sq=0.90, rh=(-0.72, -0.56, 0.86), staff=(0.0, -0.02, 1), lh=(0.86, -0.4, 0.88), lean=15, lift=0.25)),
    (1.0, {}))

icicles = keys(
    (0.0, {}),
    (0.30, dict(twist=-48, rh=(-0.96, 0.10, 1.36), staff=(-0.9, 0.05, 0.45), lh=(0.12, -0.72, 1.20), lean=-4, sq=1.03)),
    (0.52, dict(twist=0, rh=(-0.48, -0.82, 1.32), staff=(-0.10, -0.95, 0.30), lh=(0.90, -0.30, 1.20), lean=15, lift=0.35)),
    (0.72, dict(twist=44, rh=(0.02, -0.82, 1.24), staff=(0.78, -0.55, 0.30), lh=(0.98, 0.18, 1.28), lean=12, lift=0.45, phase=1.5)),
    (0.84, dict(twist=34, rh=(-0.10, -0.80, 1.20), staff=(0.65, -0.6, 0.4), lh=(0.92, 0.1, 1.2), lean=9, lift=0.25, phase=2.5)),
    (1.0, {}))

# a huge breath, then a shout with both arms flung wide
deafen = keys(
    (0.0, {}),
    (0.34, dict(lean=-22, hp=-24, sq=1.13, rh=(-0.66, -0.50, 1.25), lh=(0.40, -0.66, 1.34), staff=(-0.45, -0.1, 1), lift=0.1)),
    (0.52, dict(lean=-26, hp=-28, sq=1.17, jump=0.1, rh=(-0.62, -0.52, 1.30), lh=(0.34, -0.68, 1.40), staff=(-0.45, -0.1, 1), blink=1)),
    (0.66, dict(lean=26, hp=12, sq=0.86, rh=(-1.10, -0.35, 1.30), lh=(1.04, -0.38, 1.34), staff=(-0.75, -0.2, 0.75), lift=0.7,
                lf=(-0.26, 0, 0), rf=(0.20, 0, 0), hat=-14, phase=1.5)),
    (0.84, dict(lean=20, hp=8, sq=0.92, rh=(-1.06, -0.35, 1.22), lh=(1.0, -0.35, 1.24), staff=(-0.6, -0.15, 0.85), lift=0.45, hat=-8, phase=2.8)),
    (1.0, {}))

hit = keys(
    (0.0, dict(lean=-20, hp=-18, hr=9, sq=0.93, rh=(-0.95, 0.02, 1.25), staff=(-0.35, 0.15, 1), lh=(0.95, -0.05, 1.45),
               blink=1, hat=10, lift=-0.1, rf=(0.18, 0, 0))),
    (0.5, dict(lean=-27, hp=-22, hr=13, sq=0.90, rh=(-0.98, 0.08, 1.35), staff=(-0.45, 0.2, 0.9), lh=(0.98, 0.02, 1.55),
               blink=1, hat=14, lift=-0.14, rf=(0.22, 0, 0))),
    (1.0, dict(lean=-9, hp=-6, sq=0.98, rh=(-0.86, -0.18, 1.05), lh=(0.75, -0.15, 1.05), blink=1, hat=4)))

# knocked out: a dizzy spin, then slumping into a heap of robes with the hat on top
death = keys(
    (0.0, dict(lean=-22, hp=-20, blink=1, sq=0.95)),
    (0.14, dict(jump=0.35, sq=1.08, lean=-24, hp=-26, rh=(-1.0, -0.1, 1.55), lh=(0.98, -0.1, 1.55), staff=(-0.55, 0, 0.85),
                spin=45, blink=1, hat=12, hatz=0.18, lift=0.4)),
    (0.30, dict(jump=0.20, lean=-10, rh=(-1.0, -0.2, 1.45), lh=(0.98, -0.2, 1.45), staff=(-0.7, 0, 0.7), spin=180,
                blink=1, hatz=0.22, lift=0.6)),
    (0.46, dict(jump=0.0, sq=0.92, spin=320, lean=8, hp=12, rh=(-0.98, -0.3, 1.15), lh=(0.92, -0.3, 1.1),
                staff=(-0.9, -0.1, 0.55), blink=1, sink=0.25, rsq=0.82, hatz=0.10, lift=0.35)),
    (0.66, dict(spin=360, lean=12, hp=20, hr=10, rh=(-0.95, -0.50, 1.00), lh=(0.80, -0.55, 0.98),
                staff=(-1, -0.25, 0.20), blink=1, sink=0.80, rsq=0.52, hatz=-0.02, hat=8, lift=0.15)),
    (0.82, dict(spin=360, lean=8, hp=16, hr=14, rh=(-1.05, -0.55, 1.18), lh=(0.82, -0.62, 1.14),
                staff=(-1, -0.3, 0.0), blink=1, sink=1.05, rsq=0.40, hatz=-0.14, hat=14, lift=0.05)),
    (1.0, dict(spin=360, lean=8, hp=18, hr=15, rh=(-1.08, -0.55, 1.16), lh=(0.82, -0.62, 1.14),
               staff=(-1, -0.3, 0.0), blink=1, sink=1.07, rsq=0.38, hatz=-0.18, hat=17)))

def victory(t):
    ph = t * TAU
    up = abs(math.sin(ph))
    return pose(jump=0.34 * up, sq=0.92 + 0.14 * up, rh=(-0.96, -0.2, 1.82 + 0.08 * up), staff=(-0.16, 0, 1),
                lh=(0.94, -0.2, 1.68 + 0.14 * up), hp=-12, lf=(0, 0.14 * up, 18 * up), rf=(0, 0.14 * up, 18 * up),
                lift=0.1 + 0.35 * (1 - up), phase=ph, hat=5 * math.sin(ph * 2), blink=1 if 0.2 < t < 0.45 else 0)

# name: (function, frames, loops)
ANIMS = {
    'idle': (idle, 6, True), 'walk': (walk, 8, True), 'fireball': (fireball, 8, False), 'meteor': (meteor, 8, False),
    'beam': (beam, 4, False), 'beamloop': (beamloop, 4, True), 'armor': (armor, 8, False), 'steam': (steam, 4, False),
    'steamloop': (steamloop, 4, True), 'blizzard': (blizzard, 10, False), 'zipzap': (zipzap, 5, False),
    'thunderclap': (thunderclap, 8, False), 'icicles': (icicles, 7, False), 'deafen': (deafen, 8, False), 'hit': (hit, 3, False),
    'death': (death, 10, False), 'victory': (victory, 8, True),
}

def sample(name, i):
    f, n, loop = ANIMS[name]
    return f(i / n if loop else i / (n - 1))
