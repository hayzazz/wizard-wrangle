// A stand-in player for the wave mode, to try out the balance. Not part of the game.
// node tests/wave_bot.mjs [new|middling|good] [games] [first seed]    plays whole runs and prints how far they got
import { WaveSim } from '../site/js/waves.js';
import { SPELLS, SPELL_IDS, FOES, WAVE, ARENA_R } from '../site/js/config.js';
import { UPGRADES } from '../site/js/upgrades.js';
import { pathToFileURL } from 'node:url';

export const DT = 1 / 60;
export function seeded(seed) { let s = seed * 7919 + 13; return () => { s = (s + 0x6D2B79F5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

// see = how often it looks again, dodge = how much it minds danger, tap = time between button presses, rest = pause between spells
export const SKILL = {
  new: { see: 0.5, dodge: 0.45, tap: 0.42, rest: 3.5, notice: 0.35 },
  middling: { see: 0.28, dodge: 0.8, tap: 0.26, rest: 1.2, notice: 0.7 },
  good: { see: 0.13, dodge: 1.15, tap: 0.15, rest: 0.25, notice: 0.97 },
};

export class Player {
  constructor(skill, random) { this.k = SKILL[skill]; this.r = random; this.seeT = 0; this.tapT = 1; this.go = { mx: 0, my: 0 }; this.plan = null; this.seen = new Map(); }

  look(s) {
    const w = s.w[0], K = this.k;
    let x = 0, y = 0;
    const away = (ox, oy, reach, weight) => { const dx = w.x - ox, dy = w.y - oy, d = Math.hypot(dx, dy) || 0.1; if (d < reach) { const f = weight * (1 - d / reach) / d; x += dx * f; y += dy * f; } };
    const aside = (ox, oy, a, width, weight) => {       // step out of a line
      const dx = w.x - ox, dy = w.y - oy, along = dx * Math.cos(a) + dy * Math.sin(a), side = -dx * Math.sin(a) + dy * Math.cos(a);
      if (along > -0.5 && Math.abs(side) < width) { const q = side >= 0 ? 1 : -1; x += -Math.sin(a) * q * weight; y += Math.cos(a) * q * weight; }
    };
    // whether it notices each danger is decided once
    const notices = id => { if (!this.seen.has(id)) this.seen.set(id, this.r() < K.notice); return this.seen.get(id); };
    for (const f of s.foes) {
      const F = FOES[f.k];
      away(f.x, f.y, F.r + 2.6, 2.4 * K.dodge * Math.min(2, F.room));
      if ((f.s === 'ready' || f.s === 'charge') && F.rush && notices(f.id + ':' + Math.round((s.t - f.t) * 2))) aside(f.x, f.y, f.face, 2, 4);
      if (F.boss && F.moves && ['windup', 'air'].includes(f.s) && notices(f.id + ':' + f.move)) {
        if (f.act === 'slam') away(f.x, f.y, F.slam.r + 1.6, 9);
        if (f.act === 'leap') away(f.tx ?? w.x, f.ty ?? w.y, F.leap.r + 1.6, 9);
        if (f.act === 'axe') aside(f.x, f.y, f.face, 2, 5);
        if (f.act === 'volley') { const l = f.lanes.reduce((b, x) => (Math.abs(x - w.x) < Math.abs(b - w.x) ? x : b), 99); if (Math.abs(l - w.x) < 0.8) x += w.x >= l ? 6 : -6; }
      }
      if (F.aim && f.s === 'windup' && notices(f.id + 'a' + Math.round((s.t - f.t) * 2))) aside(f.x, f.y, f.face, 0.9, 2);
      if (f.k === 'dragon') {
        if ((f.s === 'ready' && f.act === 'breath') || f.s === 'breath') aside(f.x, f.y, f.face, 3.6, 4 * K.dodge);
        if (f.s === 'swoop') aside(f.x, f.y, f.dir, 2.8, 5 * K.dodge);
        away(f.x, f.y, 5, 3);
      }
    }
    for (const p of s.shots) if (Math.hypot(p.x - w.x, p.y - w.y) < 5 && notices(p.id)) aside(p.x, p.y, p.a, p.k === 'axe' ? 1.7 : 1.1, p.k === 'axe' ? 5 : 2);
    for (const z of s.zones) if ((z.k === 'rock' && notices(z.id)) || z.k === 'fire') away(z.x, z.y, z.k === 'rock' ? z.blast + 1 : 1.7, 7);
    const want = (o, weight) => { const d = Math.hypot(o.x - w.x, o.y - w.y) || 0.1; x += (o.x - w.x) / d * weight; y += (o.y - w.y) / d * weight; };
    let g = null, best = 0;
    for (const o of s.gems) { const v = 1 / (0.8 + Math.hypot(o.x - w.x, o.y - w.y)); if (v > best) { best = v; g = o; } }
    if (g) want(g, 0.9);
    if (w.hp < s.maxHp(w) * 0.65) for (const h of s.pickups) want(h, 1.4);
    const r = Math.hypot(w.x, w.y); if (r > 5.5) { x -= w.x / r * (r - 5.5) * 0.6; y -= w.y / r * (r - 5.5) * 0.6; }
    const m = Math.hypot(x, y);
    this.go = m < 0.25 ? { mx: 0, my: 0 } : { mx: x / m, my: y / m };
  }

  spell(s) {                                             // a spell that is ready and has somebody to hit
    const w = s.w[0], near = r => s.foes.filter(f => Math.hypot(f.x - w.x, f.y - w.y) < r + FOES[f.k].r).length;
    const ids = SPELL_IDS.filter(id => !(w.cd[id] > 0) && !(id === 'armor' && w.armor > 0) && s.foes.length
      && (id !== 'thunderclap' || near(4)) && (id !== 'steam' || near(3.5)) && (id !== 'zipzap' || this.r() < 0.3));
    if (w.hp < s.maxHp(w) * 0.5 && ids.includes('armor')) return 'armor';
    return ids.length ? ids[Math.floor(this.r() * ids.length)] : null;
  }

  think(s) {
    const w = s.w[0], presses = [];
    if ((this.seeT -= DT) <= 0) { this.seeT = this.k.see * (0.7 + 0.6 * this.r()); this.look(s); }
    let { mx, my } = this.go;
    if ((this.tapT -= DT) <= 0) {
      this.tapT = this.k.tap * (0.7 + 0.6 * this.r());
      if (!this.plan) { const id = this.spell(s); if (id) this.plan = { id, taps: [...SPELLS[id].combo] }; }
      else if (this.plan.taps.length) presses.push(this.plan.taps.shift());
      else {
        presses.push('C'); this.plan = null; this.tapT = this.k.rest * (0.6 + 0.8 * this.r());
        const f = s.nearestFoe(w); if (f) { const a = Math.atan2(f.y - w.y, f.x - w.x); this.aim = { a, t: 0.45 }; }
      }
    }
    if (this.aim) { this.aim.t -= DT; mx = Math.cos(this.aim.a); my = Math.sin(this.aim.a); if (this.aim.t <= 0) this.aim = null; }
    return { mx, my, presses };
  }

  pick(s) { const { ids } = s.offer, own = ids.filter(id => s.w[0].up[id]); return own.length && this.r() < 0.6 ? own[0] : ids[Math.floor(this.r() * ids.length)]; }
}

export function play(skill, seed, { wave = 0, limit = 1200, watch } = {}) {
  const random = seeded(seed), s = new WaveSim({ random, countdown: 0, wave }), p = new Player(skill, seeded(seed + 5000)), starts = [0];
  const met = [], fell = [];
  let most = 0, took = {};
  while (!s.over && s.t < limit) {
    while (s.offer) s.choose(p.pick(s));
    const hp = s.w[0].hp;
    s.step(DT, [p.think(s)]);
    for (const e of s.events.splice(0)) { if (e.e === 'wave' && e.n) starts[e.n] = s.t; if (e.e === 'boss') met[s.wave] = s.t; if (e.e === 'foeDie' && FOES[e.k].boss) fell[s.wave] = s.t; }
    if (s.w[0].hp < hp) took[s.wave] = (took[s.wave] || 0) + hp - s.w[0].hp;
    most = Math.max(most, s.foes.length);
    watch?.(s);
  }
  const boss = s.foes.find(f => FOES[f.k].boss);
  return { won: s.over && s.winner === 0, over: s.over, wave: s.wave + 1, t: s.t, level: s.w[0].level, kills: s.kills, most, starts, met, fell, took, boss: boss ? boss.hp / boss.max : null, up: s.w[0].up };
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [skill = 'middling', n = 10, from = 1] = process.argv.slice(2), res = [];
  for (let k = 0; k < +n; k++) res.push(play(skill, +from + k));
  const mean = f => (res.reduce((s, r) => s + f(r), 0) / res.length).toFixed(1), won = res.filter(r => r.won);
  console.log(`${skill}: won ${won.length}/${n}, fell in wave ${[1, 2, 3, 4, 5].map(w => res.filter(r => !r.won && r.wave === w).length).join('/')}` +
    `, level ${mean(r => r.level)}, most foes ${Math.max(...res.map(r => r.most))}, minutes ${mean(r => r.t / 60)}` + (won.length ? `, a win takes ${(won.reduce((s, r) => s + r.t, 0) / won.length / 60).toFixed(1)}` : '') +
    `, wave starts ${[1, 2, 3, 4].map(w => { const v = res.filter(r => r.starts[w]); return v.length ? Math.round(v.reduce((s, r) => s + r.starts[w], 0) / v.length) : '-'; }).join('/')}` +
    `, damage per wave ${[0, 1, 2, 3, 4].map(w => { const v = res.filter(r => r.took[w]); return v.length ? Math.round(v.reduce((s, r) => s + r.took[w], 0) / v.length) : '-'; }).join('/')}` +
    `, stalled ${res.filter(r => !r.over).length}, boss met/beaten ${[0, 1, 2, 3, 4].map(w => res.filter(r => r.met[w]).length + '/' + res.filter(r => r.fell[w]).length).join(' ')}, seconds per boss ${[0, 1, 2, 3, 4].map(w => { const v = res.filter(r => r.fell[w]); return v.length ? Math.round(v.reduce((s, r) => s + r.fell[w] - r.met[w], 0) / v.length) : '-'; }).join('/')}`);
}
