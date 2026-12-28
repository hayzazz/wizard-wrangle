// What moves around each arena: twinkling stars, lava glow and embers, dripping ooze, drifting seeds.
// Everything is a soft dot or a star shape from one tiny texture, added on top of the backdrop picture.
import { ARENA_R } from './config.js';

const TAU = Math.PI * 2;
const RIM = ARENA_R + 0.9;

// the same scatter every time
function dice(seed) {
  let n = seed;
  return (a = 1, b) => { n = (n * 48271) % 2147483647; const u = n / 2147483647; return b === undefined ? u * a : a + (b - a) * u; };
}
const list = (n, make) => Array.from({ length: n }, (_, i) => make(i));

const STAR_TINTS = [[1, 1, 1], [0.78, 0.86, 1], [1, 0.9, 0.75], [0.9, 0.78, 1]];

function makeStars() {
  const r = dice(90210);
  return list(430, i => ({
    x: r(-26, 26), y: r(-30, 24), big: i % 14 === 0, c: STAR_TINTS[Math.floor(r(4))],
    size: i % 14 === 0 ? r(0.75, 1.25) : r(0.09, 0.24), a: r(0.45, 1), rate: r(0.7, 3.2), ph: r(TAU),
  }));
}

function makeLava(SIN) {
  const r = dice(4711);
  const spots = [];
  while (spots.length < 34) {
    const a = r(TAU), d = r(RIM + 0.8, 26), x = Math.cos(a) * d, y = Math.sin(a) * d * SIN - 1.4;
    if (y < 6.5) spots.push({ x, y, size: r(2.2, 5), rate: r(0.4, 1.3), ph: r(TAU) });
  }
  return { spots, embers: list(54, i => ({ x: r(-20, 20), y: r(-22, 4), v: r(0.7, 2.1), h: r(7, 15), ph: r(20), sway: r(0.2, 0.9), size: r(0.14, 0.34), front: i % 6 === 0 })) };
}

function makeDungeon(SIN, COS) {
  const r = dice(1313), wall = z => 13.05 * SIN + z * COS;
  const drips = [[0, 5], [-2.7, 1], [2.9, 0.4], [-9.6, 4], [9.4, 3], [-12.2, 8], [12, 8], [0.5, 11], [-7.4, 11], [7, 11.8], [-19, 5], [19, 4]]
    .flatMap(([x, z]) => list(2, () => ({ x: x + r(-0.7, 0.7), top: wall(z - r(1, 3)), low: wall(-2.3), every: r(2.4, 5.5), ph: r(9), size: r(0.24, 0.4) })));
  const bubbles = list(30, () => { const a = r(TAU), d = r(10.7, 12.6); return { x: Math.cos(a) * d, y: Math.sin(a) * d * SIN - 2.9 * COS, every: r(2, 5), ph: r(9), size: r(0.5, 1.1) }; });
  const torches = [...[-2.75, 2.75, -10.6, 10.6].map(x => [x, 12.45 * SIN + 5.2 * COS]),
    ...[30, 150].map(d => [(RIM + 0.15) * Math.cos(d * TAU / 360), (RIM + 0.15) * Math.sin(d * TAU / 360) * SIN + 2.3 * COS])];
  return { drips, bubbles, torches };
}

export class Ambience {
  constructor(scene, SIN, COS) {
    this.s = scene;
    this.SIN = SIN; this.COS = COS;
    this.tex = scene.g.texture(this.paint());
    this.data = {};
    this.calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  }

  // left half: a soft dot; right half: a four-pointed star
  paint() {
    const c = document.createElement('canvas');
    c.width = 128; c.height = 64;
    const g = c.getContext('2d');
    const dot = (x, R, stops) => {
      const f = g.createRadialGradient(x, 32, 0, x, 32, R);
      for (const [p, a] of stops) f.addColorStop(p, `rgba(255,255,255,${a})`);
      g.fillStyle = f; g.fillRect(x - 32, 0, 64, 64);
    };
    dot(32, 31, [[0, 1], [0.18, 0.75], [0.45, 0.25], [1, 0]]);
    dot(96, 17, [[0, 1], [0.25, 0.6], [1, 0]]);
    for (const [w, h] of [[30, 1.7], [1.7, 30]]) {
      g.fillStyle = 'rgba(255,255,255,.85)';
      g.beginPath();
      g.moveTo(96 - w, 32); g.lineTo(96, 32 - h); g.lineTo(96 + w, 32); g.lineTo(96, 32 + h);
      g.fill();
    }
    return c;
  }

  // x across and y up from the arena's centre, in world units
  dot(x, y, size, c, alpha, star = false, tall = 1, turn = null) {
    const v = this.s.view, W = this.s.canvas.width, H = this.s.canvas.height;
    const px = v.cx + x * v.ppu, py = v.cy - y * v.ppu, w = Math.max(2, size * v.ppu), h = w * tall;
    if (alpha <= 0.01 || px < -w || px > W + w || py < -h || py > H + h) return;
    const m = turn === null ? null : [Math.cos(turn), -Math.sin(turn), Math.sin(turn), Math.cos(turn), px, py];
    this.s.g.quad(this.tex, star ? 64 : 0, 0, 64, 64, px - w / 2, py - h / 2, w, h, c[0], c[1], c[2], alpha, 1, 0, 0, m);
  }

  back(id, time) {
    const T = this.calm ? 0 : time;
    if (id === 'space') this.space(T);
    else if (id === 'lava') this.lava(T, false);
    else if (id === 'dungeon') this.dungeon(T);
    else if (id === 'castle') this.castle(T);
  }

  front(id, time) {
    if (this.calm) return;
    if (id === 'lava') this.lava(time, true);
    else if (id === 'training' || id === 'castle') this.seeds(time);
  }

  space(T) {
    for (const s of this.data.stars ||= makeStars()) {
      const k = 0.5 + 0.5 * Math.sin(T * s.rate + s.ph);
      this.dot(s.x, s.y, s.size * (s.big ? 0.65 + 0.35 * k : 1), s.c, s.a * (s.big ? 0.35 + 0.65 * k : 0.3 + 0.7 * k), s.big);
    }
    // a shooting star every few seconds
    const n = Math.floor(T / 6.5), t = (T - n * 6.5) / 0.9;
    if (n > 0 && t < 1) {
      const r = dice(n * 7919 + 13); r();
      const x = r(-9, 9), y = r(8, 14), dir = r() < 0.5 ? -1 : 1, a = 0.45;
      this.dot(x + dir * t * 7 * Math.cos(a), y - t * 7 * Math.sin(a), 2.6, [0.85, 0.92, 1], Math.sin(t * Math.PI), false, 0.05, dir * a);
    }
  }

  lava(T, front) {
    const d = this.data.lava ||= makeLava(this.SIN);
    if (!front) {
      for (const s of d.spots) this.dot(s.x, s.y, s.size, [1, 0.38, 0.08], 0.1 + 0.3 * (0.5 + 0.5 * Math.sin(T * s.rate + s.ph)), false, 0.6);
      for (const deg of [30, 64, 116, 150]) {
        const a = deg * TAU / 360, k = 0.32 + 0.08 * Math.sin(T * 9 + deg) + 0.05 * Math.sin(T * 23 + deg);
        this.dot(10.55 * Math.cos(a), 10.55 * Math.sin(a) * this.SIN + 2.3 * this.COS, 4.2, [1, 0.5, 0.15], k);
      }
    }
    for (const e of d.embers) {
      if (e.front !== front) continue;
      const u = ((T * e.v + e.ph) % e.h) / e.h;
      this.dot(e.x + Math.sin(T * 1.3 + e.ph) * e.sway, e.y + u * e.h, e.size * (1.2 - u * 0.6), [1, 0.62, 0.2], Math.min(1, u * 6) * (1 - u) * (0.75 + 0.25 * Math.sin(T * 11 + e.ph)));
    }
  }

  dungeon(T) {
    const d = this.data.dungeon ||= makeDungeon(this.SIN, this.COS);
    d.torches.forEach(([x, y], i) => this.dot(x, y, 5, [1, 0.5, 0.18], 0.3 + 0.07 * Math.sin(T * 8 + i * 2) + 0.05 * Math.sin(T * 21 + i)));
    for (const p of d.drips) {
      const t = ((T + p.ph) % p.every), hang = 1.1;            // swells, lets go, falls
      if (t < hang) this.dot(p.x, p.top, p.size * (0.4 + 0.6 * t / hang), [0.45, 1, 0.25], 0.9, false, 1.3);
      else {
        const f = t - hang, y = p.top - 7 * f * f, land = Math.sqrt((p.top - p.low) / 7);
        if (y > p.low) this.dot(p.x, y, p.size, [0.45, 1, 0.25], 0.95, false, 1.8);
        else if (f < land + 0.4) this.dot(p.x, p.low, p.size * (2 + 7 * (f - land)), [0.45, 1, 0.25], 0.8 * (1 - (f - land) / 0.4), false, 0.4);
      }
    }
    for (const b of d.bubbles) {
      const u = ((T + b.ph) % b.every) / 1.2;
      if (u < 1) this.dot(b.x, b.y, b.size * (0.3 + 0.9 * u), [0.55, 1, 0.35], 0.6 * Math.sin(u * Math.PI), false, 0.7);
    }
  }

  // torches on the castle wall and the two braziers at the gate
  castle(T) {
    [[-8.7, 12.35, 3.3], [8.7, 12.35, 3.3], [-2.95, 11.35, 1.6], [2.95, 11.35, 1.6]].forEach(([x, y, z], i) =>
      this.dot(x, y * this.SIN + z * this.COS, 4.4, [1, 0.55, 0.2], 0.3 + 0.07 * Math.sin(T * 8 + i * 2) + 0.05 * Math.sin(T * 21 + i)));
  }

  seeds(T) {
    for (const s of this.data.seeds ||= (r => list(26, () => ({ x: r(-22, 22), y: r(-20, 14), v: r(0.25, 0.7), ph: r(TAU), size: r(0.16, 0.3) })))(dice(77))) {
      const x = ((s.x + 22 + T * s.v) % 44) - 22;
      this.dot(x, s.y + Math.sin(T * 0.6 + s.ph) * 0.8, s.size, [1, 0.97, 0.8], 0.55 + 0.25 * Math.sin(T * 1.7 + s.ph));
    }
  }
}
