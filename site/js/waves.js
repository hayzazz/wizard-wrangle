// The wave mode: a wizard against an army. No drawing here, like sim.js, whose wizards it shares.
// Written for any number of wizards, so that a second one can join later; the game starts it with one.
import { ARENA_R, WIZARD_R, MAX_HP, HIT, SPELLS, SPELL_IDS, FOES, WAVES, WAVE } from './config.js';
import { Sim, DIR_STEP, TAU, clampToArena, toWall, segDist, speedScaleOf } from './sim.js';
import { drawOffer } from './upgrades.js';

const wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
const angle = (from, to) => Math.atan2(to.y - from.y, to.x - from.x);
const U = WAVE.up, D = WAVE.spell;
export const GATE_ANGLE = [0, Math.PI / 2, Math.PI, -Math.PI / 2];      // right, bottom, left, castle
const GATE_AT = [13, 13.5, 13, 12.4];                                    // how far out they appear
const INSIDE = ARENA_R - 0.5;
const SHOT = { arrow: { r: 0.12, push: 0.1 }, stone: { r: 0.2, push: 0.25 }, ember: { r: 0.32, push: 0.4 }, fire: { r: 0.5, push: 0.8 }, axe: { r: 0.75, push: 1.2 } };      // how wide missiles are

export class WaveSim extends Sim {
  constructor({ players = 1, random = Math.random, countdown = 3, wave = 0 } = {}) {
    super({ random, countdown });
    this.w = this.w.slice(0, players);
    this.w.forEach((w, i) => Object.assign(w, {
      x: (i - (players - 1) / 2) * 2.4, y: 1, face: -Math.PI / 2, up: {}, xp: 0, level: 0, safe: 0, spin: 0, laserT: 1.5, meteorT: 1.5, staticT: 0, phoenix: 0,
    }));
    this.waiting = players > 1 ? [[], []] : [[]];
    this.foes = [];
    this.shots = [];                 // arrows, stones, fire and a flying axe
    this.gems = [];
    this.offer = null;               // { p, ids } while someone chooses an upgrade: time stands still
    this.kills = 0;
    this.wave = wave;
    this.startWave();
  }

  // ------------------------------------------------------------ what upgrades change
  rank(w, id) { return w.up[id] || 0; }
  maxHp(w) { return MAX_HP + U.vital * this.rank(w, 'vital'); }
  speedOf(w) { return speedScaleOf(w) * (1 + U.boots * this.rank(w, 'boots')); }
  fireEvery(w) { return WAVE.orb.fireEvery / (1 + U.boltrate * this.rank(w, 'boltrate')); }
  iceHeal(w) { return WAVE.orb.iceHeal * (1 + U.mend * this.rank(w, 'mend')); }
  boltDamage(w) { return WAVE.orb.fireDamage * (1 + U.boltdmg * this.rank(w, 'boltdmg')); }
  frostRadius(w) { return U.frost.r + U.frost.more * this.rank(w, 'frost'); }
  starCount(w) { const r = this.rank(w, 'stars'); return r ? r + 1 : 0; }
  need(level) { return Math.round(WAVE.level.first + WAVE.level.more * level ** WAVE.level.power); }

  startCooldown(i, id) {
    const w = this.w[i];
    if (id !== 'armor' && this.random() < U.echo * this.rank(w, 'echo')) { this.emit('echo', { p: i }); return; }
    w.cd[id] = SPELLS[id].cd * WAVE.cooldown / (1 + U.haste * this.rank(w, 'haste'));
  }

  choose(id) {
    const { p, ids } = this.offer || {}, w = this.w[p];
    if (!w || !ids.includes(id)) return false;
    w.up[id] = this.rank(w, id) + 1;
    if (id === 'vital') this.heal(p, U.vital);
    if (id === 'phoenix') w.phoenix = 1;
    this.offer = null;
    this.emit('chosen', { p, id });
    this.checkLevel(p);
    return true;
  }

  gain(p, xp) { this.w[p].xp += xp; this.checkLevel(p); }
  checkLevel(p) {
    const w = this.w[p];
    if (this.offer || this.over || w.hp <= 0 || w.xp < this.need(w.level)) return;
    w.xp -= this.need(w.level);
    w.level++;
    this.emit('level', { p, n: w.level });
    const ids = drawOffer(w.up, this.random);
    if (ids.length) this.offer = { p, ids };
    else this.heal(p, 25);
  }

  // ------------------------------------------------------------ waves
  startWave() {
    this.script = WAVES[this.wave].groups.map(g => ({ ...g }));
    this.total = this.script.reduce((s, g) => s + g.n, 0);
    this.beaten = 0;
    this.waveT = 0; this.restT = 0;
    this.queue = [];                 // foes waiting at the gates
    this.gateT = 0;
    this.emit('wave', { n: this.wave, name: WAVES[this.wave].name });
  }

  stepWaves(dt) {
    if (this.restT > 0) {
      this.restT -= dt;
      if (this.restT <= 0) { this.wave++; this.startWave(); }
      return;
    }
    const clear = !this.foes.length && !this.queue.length;
    const next = this.script[0];
    // an empty field brings the next group sooner
    this.waveT += clear && next && next.at - this.waveT > 1 ? Math.min(dt * 5, next.at - this.waveT) : dt;
    if (next && this.waveT >= next.at && (!next.alone || clear)) {
      this.script.shift();
      const first = Math.floor(this.random() * 4);
      for (let k = 0; k < next.n; k++) this.queue.push({ k: next.k, gate: next.gate ?? (first + Math.floor(k / 3)) % 4, counts: true });
    }
    this.gateT -= dt;
    if (this.queue.length && this.gateT <= 0) {
      const used = this.foes.reduce((s, f) => s + FOES[f.k].room, 0), q = this.queue[0];
      if (used + FOES[q.k].room <= WAVE.room) { this.queue.shift(); this.spawnFoe(q.k, q.gate, q.counts); this.gateT = 0.28; }
    }
    if (!this.script.length && !this.queue.length && !this.foes.length) this.endWave();
  }

  endWave() {
    for (const g of this.gems) g.pull = 0;                       // leftover crystals fly to the nearest wizard
    if (this.wave + 1 < WAVES.length) {
      this.restT = WAVE.rest;
      this.w.forEach((w, i) => this.heal(i, WAVE.restHeal));
      this.emit('cleared', { n: this.wave });
    } else this.finish(0);
  }

  finish(winner) {
    if (this.over) return;
    this.over = true; this.winner = winner;
    this.shots = []; this.proj = []; this.zones = []; this.rain = []; this.offer = null;
    for (const w of this.w) { w.cast = null; w.chan = null; w.armor = 0; }
    this.emit('over', { winner });
  }

  spawnFoe(k, gate = 3, counts = false) {
    const F = FOES[k], a = GATE_ANGLE[gate], r = GATE_AT[gate], side = (this.random() - 0.5) * (F.r > 0.7 ? 0.6 : 2);
    const f = {
      id: this.nextId++, k, x: Math.cos(a) * r - Math.sin(a) * side, y: Math.sin(a) * r + Math.cos(a) * side, face: wrap(a + Math.PI), hp: F.hp, max: F.hp,
      s: 'enter', t: 0, cd: 0.4 + this.random() * 0.8, slow: 0, stun: 0, kx: 0, ky: 0, hitT: 0, walk: this.random() * 6, acc: 0, starT: 0, gate, counts, z: F.fly || 0, moving: true,
      side: this.random() < 0.5 ? 1 : -1, blockT: 0, rushT: 1.5, move: 0,
    };
    if (k === 'dragon') { f.y -= 5; f.z = 4.5; f.s = 'arrive'; f.next = 'breath'; }
    if (F.boss) this.emit('boss', { k });
    this.foes.push(f);
    return f;
  }

  // ------------------------------------------------------------ one step
  step(dt, inputs) {
    if (this.offer) return;
    if (this.freeze > 0) { this.freeze = Math.max(0, this.freeze - dt); return; }
    this.t += dt;
    if (this.count > 0) { this.count -= dt; if (this.count <= 0) this.emit('go', {}); }
    for (let i = 0; i < this.w.length; i++) this.stepWizard(i, inputs[i] || { mx: 0, my: 0, presses: [] }, dt);
    if (this.count <= 0 && !this.over) {
      this.stepWaves(dt);
      for (let i = 0; i < this.w.length; i++) if (this.w[i].hp > 0) this.stepPassives(i, dt);
    }
    this.stepFoes(dt);
    this.stepProjectiles(dt);
    this.stepShots(dt);
    this.stepZones(dt);
    this.foes = this.foes.filter(f => f.hp > 0);
    this.stepGems(dt);
    this.stepStatus(dt);
    if (!this.over && this.count <= 0) this.stepPickups(dt);
    this.checkDeaths();
  }

  nearestWizard(o) {
    let best = null, d = Infinity;
    for (const w of this.w) if (w.hp > 0 && dist(w, o) < d) { d = dist(w, o); best = w; }
    return best;
  }
  nearestFoe(o, range = Infinity) {
    let best = null, d = range;
    for (const f of this.foes) { const g = dist(f, o) - FOES[f.k].r; if (f.hp > 0 && g < d && this.inside(f)) { d = g; best = f; } }
    return best;
  }
  inside(f) { return Math.hypot(f.x, f.y) < ARENA_R + 0.6; }
  // the foe with the most company within a radius
  thickest(radius) {
    let best = null, most = 0;
    for (const f of this.foes) {
      if (!this.inside(f)) continue;
      let n = 0;
      for (const g of this.foes) if (dist(f, g) <= radius) n += FOES[g.k].room;
      if (n > most) { most = n; best = f; }
    }
    return best;
  }

  // ------------------------------------------------------------ damage
  hurt(i, amount, { dot = false, push = 0, angle: a = 0 } = {}) {
    const w = this.w[i];
    if (w.hp <= 0 || this.over || w.safe > 0) return false;
    amount *= 1 - U.ward * this.rank(w, 'ward');
    if (w.armor > 0) amount *= 1 - SPELLS.armor.reduce;
    w.hp = Math.max(0, w.hp - amount);
    w.sinceHurt = 0;
    w.kx += Math.cos(a) * push * HIT.pushFade; w.ky += Math.sin(a) * push * HIT.pushFade;
    if (dot) w.hurtAcc += amount;
    else { this.emit('dmg', { p: i, a: Math.round(amount), x: w.x, y: w.y }); if (amount >= 8) w.hitT = 0.32; }
    if (w.hp <= 0 && w.phoenix) {
      w.phoenix = 0;
      w.hp = this.maxHp(w) * U.phoenix; w.safe = 2; w.stun = 0;
      this.emit('phoenix', { p: i, x: w.x, y: w.y });
      for (const f of this.foes) if (dist(f, w) < 4.5) this.hit(f, 60, { push: 2.5, from: w });
    }
    return true;
  }

  // kind: 'spell' | 'bolt' | 'passive'. from = where the push comes from
  hit(f, amount, { i = 0, kind = 'passive', push = 0, from = null, a = null, dot = false, stun = 0 } = {}) {
    if (f.hp <= 0 || f.s === 'arrive') return;
    const w = this.w[i], F = FOES[f.k];
    if (a === null) a = from && dist(from, f) > 0.05 ? angle(from, f) : 0;
    if (kind === 'spell') amount *= 1 + U.power * this.rank(w, 'power');
    let big = false;
    if (kind === 'bolt' && F.shield && Math.abs(wrap(a + Math.PI - f.face)) < 1.1 && f.stun <= 0) {
      amount *= F.shield;
      if (f.blockT <= 0) { f.blockT = 0.3; this.emit('block', { x: f.x, y: f.y }); }
    } else if (!dot && this.random() < U.crit * this.rank(w, 'crit')) { amount *= 2; big = true; }
    f.hp -= amount;
    if (dot) f.acc += amount;
    else { f.hitT = 0.14; this.emit('foeHit', { x: f.x, y: f.y, a: Math.max(1, Math.round(amount)), big, h: F.r }); }
    if (push && (f.z <= 0 || F.fly)) { const k = push * HIT.pushFade / F.mass; f.kx += Math.cos(a) * k; f.ky += Math.sin(a) * k; }
    if (stun && !F.boss) { f.stun = Math.max(f.stun, stun); if (f.s === 'windup' || f.s === 'ready') { f.s = 'walk'; f.t = 0; f.cd = 0.6; } }
    if (f.hp <= 0) this.beat(f);
  }

  beat(f) {
    const F = FOES[f.k];
    this.kills++;
    if (f.counts) this.beaten++;
    this.emit('foeDie', { x: f.x, y: f.y, k: f.k, z: f.z });
    let left = F.xp;
    while (left > 0) {
      const v = left >= 10 ? 5 : left >= 4 ? 3 : 1, a = this.random() * TAU, r = F.xp > 2 ? this.random() * 0.9 : 0;
      left -= v;
      const g = { id: this.nextId++, x: f.x + Math.cos(a) * r, y: f.y + Math.sin(a) * r, v, pull: -1 };
      clampToArena(g, 0.8);
      if (this.gems.length < WAVE.crystals) this.gems.push(g);
      else this.gems[Math.floor(this.random() * this.gems.length)].v += v;
    }
    if (this.random() < WAVE.heart * Math.min(3, F.room) || F.boss) {
      const h = { id: this.nextId++, x: f.x, y: f.y, life: 16 };
      clampToArena(h, 0.9); this.pickups.push(h);
    }
    if (F.boss) { this.script = []; this.queue = []; this.shots = []; this.zones = this.zones.filter(z => z.k !== 'rock'); for (const o of this.foes) if (o !== f && o.hp > 0) { o.hp = 0; this.beat(o); } }
  }

  stepGems(dt) {
    const keep = [];
    for (const g of this.gems) {
      const w = this.nearestWizard(g);
      if (!w || this.over) { keep.push(g); continue; }
      const d = dist(w, g);
      if (g.pull < 0 && d < WAVE.magnet * (1 + U.magnet * this.rank(w, 'magnet'))) g.pull = 0;
      if (g.pull >= 0) {
        g.pull = Math.min(1, g.pull + dt * 2.5);
        const v = (4 + 14 * g.pull) * dt;
        if (d <= v + 0.45) { this.emit('xp', { p: this.w.indexOf(w), v: g.v }); this.gain(this.w.indexOf(w), g.v); continue; }
        const a = angle(g, w); g.x += Math.cos(a) * v; g.y += Math.sin(a) * v;
      }
      keep.push(g);
    }
    this.gems = keep;
  }

  // ------------------------------------------------------------ the wizard's spells, now against a crowd
  fireOrb(i) {
    const w = this.w[i], f = this.nearestFoe(w, WAVE.orb.range), n = 1 + this.rank(w, 'fork');
    if (!f) return;
    const a = angle(w, f);
    for (let k = 0; k < n; k++) this.shoot('bolt', i, a + (k - (n - 1) / 2) * 0.22, WAVE.orb.fireSpeed);
  }

  shoot(kind, owner, a, speed) {
    super.shoot(kind, owner, a, speed);
    const p = this.proj[this.proj.length - 1];
    p.pass = kind === 'icicle' ? 99 : kind === 'bolt' ? this.rank(this.w[owner], 'pierce') : 0;
    p.met = [];
  }

  tryCast(i) {
    const w = this.w[i], before = w.cast, armor = w.armor;
    super.tryCast(i);
    if ((w.cast && w.cast !== before) || (armor > 0 && w.armor === 0)) this.onCast(i);
  }

  onCast(i) {
    const w = this.w[i], nova = this.rank(w, 'nova'), volley = this.rank(w, 'volley'), leech = this.rank(w, 'leech');
    if (nova) {
      const r = U.nova.r + U.nova.more * nova;
      this.emit('nova', { x: w.x, y: w.y, r });
      for (const f of this.foes) if (dist(f, w) < r + FOES[f.k].r) this.hit(f, U.nova.dmg + U.nova.plus * (nova - 1), { i, from: w, push: U.nova.push });
    }
    if (volley) { const n = U.volley + 2 * (volley - 1), off = this.random() * TAU; for (let k = 0; k < n; k++) this.shoot('bolt', i, off + k * TAU / n, WAVE.orb.fireSpeed); }
    if (leech) this.heal(i, U.leech * leech);
  }

  shatter(i) {
    const w = this.w[i], S = SPELLS.armor;
    w.armor = 0;
    this.startCooldown(i, 'armor');
    this.emit('armorBurst', { p: i, x: w.x, y: w.y });
    for (const f of this.foes) if (dist(f, w) <= S.burstRadius + FOES[f.k].r) this.hit(f, D.armor, { i, kind: 'spell', from: w, push: 2.2 });
  }

  release(i, id) {
    const w = this.w[i], S = SPELLS[id], a = w.face, spell = { i, kind: 'spell' };
    this.emit('release', { p: i, s: id, x: w.x, y: w.y });
    switch (id) {
      case 'fireball': this.shoot('fireball', i, a, S.speed); break;
      case 'icicles': for (const off of [-1, 0, 1]) this.shoot('icicle', i, a + off * DIR_STEP, S.speed); break;
      case 'meteor': for (let k = 0; k < S.strikes; k++) this.rain.push({ o: i, t: k * S.gap }); break;
      case 'blizzard': {
        const at = this.thickest(S.radius) || w;
        this.zones.push({ id: this.nextId++, k: 'blizzard', o: i, x: at.x, y: at.y, t: 0, a: 0 }); break;
      }
      case 'deafen': this.zones.push({ id: this.nextId++, k: 'deafen', o: i, x: w.x, y: w.y, t: 0, a, met: [] }); break;
      case 'beam': case 'steam': w.chan = { s: id, t: 0, len: 0, hit: false }; break;
      case 'armor': w.armor = S.duration; break;
      case 'zipzap': {
        const x1 = w.x, y1 = w.y, ux = Math.cos(a), uy = Math.sin(a), len = Math.min(S.distance, toWall(x1, y1, ux, uy, ARENA_R - 0.45));
        w.x += ux * len; w.y += uy * len;
        clampToArena(w);
        w.safe = Math.max(w.safe, WAVE.zipSafe);
        this.emit('zip', { p: i, x1, y1, x2: w.x, y2: w.y, a });
        for (const f of this.foes) if (segDist(f, x1, y1, w.x, w.y) < S.width + FOES[f.k].r) this.hit(f, D.zipzap, { ...spell, a, stun: D.stun });
        break;
      }
      case 'thunderclap':
        this.emit('thunder', { x: w.x, y: w.y });
        for (const f of this.foes) {
          const d = dist(f, w) - FOES[f.k].r;
          if (d <= S.directRadius) this.hit(f, D.thunderDirect, spell); else if (d <= S.radius) this.hit(f, D.thunder, spell);
        }
        break;
    }
    if (id !== 'beam' && id !== 'armor') this.startCooldown(i, id);
  }

  stepChannel(i, dt) {
    const w = this.w[i], c = w.chan, S = SPELLS[c.s], a = w.face, ux = Math.cos(a), uy = Math.sin(a);
    c.t += dt; c.hit = false;
    const reach = c.s === 'beam' ? toWall(w.x, w.y, ux, uy) : S.range * Math.min(1, 0.35 + c.t * 2.2);
    c.len = reach;
    for (const f of this.foes) {
      const r = FOES[f.k].r, dx = f.x - w.x, dy = f.y - w.y, d = Math.hypot(dx, dy);
      if (c.s === 'beam') {
        const along = dx * ux + dy * uy;
        if (along < 0 || along > reach + r || Math.abs(dx * uy - dy * ux) > S.width + r) continue;
      } else {
        if (d > reach + r || (d > 0.9 && Math.abs(wrap(Math.atan2(dy, dx) - a)) > S.halfAngle + Math.atan2(r, d))) continue;
        f.slow = Math.max(f.slow, S.linger);
      }
      c.hit = true;
      this.hit(f, D[c.s] * dt, { i, kind: 'spell', dot: true, a, push: S.push * dt });
    }
    if (c.t >= S.duration) { w.chan = null; if (c.s === 'beam') this.startCooldown(i, 'beam'); }
  }

  burst(i, x, y, radius, full, amount, opts = {}) {            // everything in the middle takes it all, the edge a share
    for (const f of this.foes) {
      const d = Math.hypot(f.x - x, f.y - y) - FOES[f.k].r;
      if (d <= radius) this.hit(f, d <= full ? amount : amount * D.splash, { i, kind: 'spell', from: { x, y }, ...opts });
    }
  }

  stepProjectiles(dt) {
    this.proj = this.proj.filter(p => {
      p.age += dt; p.x += p.vx * dt; p.y += p.vy * dt;
      const R = p.k === 'fireball' ? SPELLS.fireball.radius : p.k === 'icicle' ? 0.45 : 0.25;
      for (const f of this.foes) {
        if (f.hp <= 0 || f.s === 'arrive' || Math.hypot(f.x - p.x, f.y - p.y) > R + FOES[f.k].r || p.met.includes(f.id)) continue;
        if (p.k === 'fireball') {
          this.burst(p.o, p.x, p.y, SPELLS.fireball.blast, 1, D.fireball, { push: HIT.push.fireball * 1.5 });
          this.emit('explode', { x: p.x, y: p.y });
          return false;
        }
        p.met.push(f.id);
        if (p.k === 'icicle') {
          this.hit(f, D.icicle, { i: p.o, kind: 'spell', a: p.a, push: 0.3, stun: D.stun });
          this.emit('shatter', { x: f.x, y: f.y });
        } else {
          this.hit(f, this.boltDamage(this.w[p.o]), { i: p.o, kind: 'bolt', a: p.a, push: 0.12 });
        }
        if (p.met.length > p.pass) return false;
      }
      if (Math.hypot(p.x, p.y) <= ARENA_R + 0.3) return true;
      if (p.k === 'fireball') { this.burst(p.o, p.x, p.y, SPELLS.fireball.blast, 1, D.fireball, { push: HIT.push.fireball }); this.emit('explode', { x: p.x, y: p.y }); }
      else this.emit('fizzle', { x: p.x, y: p.y, k: p.k });
      return false;
    });
  }

  stepZones(dt) {
    this.rain = this.rain.filter(m => {
      if (m.t > 1e-6) { m.t -= dt; return true; }
      const at = this.thickest(SPELLS.meteor.radius);
      if (at) this.dropMeteor(m.o, at, D.meteor, 'spell');
      return false;
    });
    this.zones = this.zones.filter(z => {
      z.t += dt;
      if (z.k === 'meteor') {
        if (z.t < SPELLS.meteor.delay) return true;
        for (const f of this.foes) if (Math.hypot(f.x - z.x, f.y - z.y) <= SPELLS.meteor.radius + FOES[f.k].r) this.hit(f, z.dmg, { i: z.o, kind: z.kind, from: z, push: 0.5 });
        this.emit('meteorHit', { x: z.x, y: z.y });
        return false;
      }
      if (z.k === 'deafen') {
        const S = SPELLS.deafen, reach = S.speed * z.t;
        for (const f of this.foes) {
          const d = Math.hypot(f.x - z.x, f.y - z.y), r = FOES[f.k].r;
          if (z.met.includes(f.id) || d > Math.min(reach, S.range) + r || (d > 1 && Math.abs(wrap(angle(z, f) - z.a)) > S.halfAngle + Math.atan2(r, d))) continue;
          z.met.push(f.id);
          this.hit(f, D.deafen, { i: z.o, kind: 'spell', from: z, push: 2.4, stun: D.stun * 1.3 });
        }
        return reach < S.range;
      }
      if (z.k === 'blizzard') {
        if (z.t > 0.4) for (const f of this.foes) if (Math.hypot(f.x - z.x, f.y - z.y) <= SPELLS.blizzard.radius) { f.slow = Math.max(f.slow, 0.3); this.hit(f, D.blizzard * dt, { i: z.o, kind: 'spell', dot: true }); }
        return z.t < SPELLS.blizzard.duration;
      }
      if (z.k === 'rock') {
        if (z.t < z.dur) return true;
        this.emit('rockHit', { x: z.x, y: z.y, r: z.blast, kind: z.kind });
        this.w.forEach((w, i) => { if (Math.hypot(w.x - z.x, w.y - z.y) <= z.blast + WIZARD_R * 0.4) this.hurt(i, z.dmg, { push: 1, angle: angle(z, w) }); });
        return false;
      }
      if (z.k === 'fire') {
        this.w.forEach((w, i) => { if (Math.hypot(w.x - z.x, w.y - z.y) <= 1.0) this.hurt(i, FOES.dragon.swoop.dps * dt, { dot: true }); });
        return z.t < z.dur;
      }
      return true;
    });
  }

  dropMeteor(o, at, dmg, kind) { this.zones.push({ id: this.nextId++, k: 'meteor', o, x: at.x, y: at.y, t: 0, a: angle(this.w[o], at), dmg, kind }); }

  // ------------------------------------------------------------ what upgrades do by themselves
  stepPassives(i, dt) {
    const w = this.w[i];
    w.safe = Math.max(0, w.safe - dt);
    const count = o => w.orbs.filter(k => k === o).length;

    const frost = this.rank(w, 'frost'), ice = count('I');
    if (frost && ice) for (const f of this.foes) if (dist(f, w) < this.frostRadius(w) + FOES[f.k].r) { f.slow = Math.max(f.slow, 0.2); this.hit(f, U.frost.dps * frost * ice * dt, { i, dot: true }); }

    const st = this.rank(w, 'static'), light = count('L');
    if (st && light) {
      w.staticT -= dt * light;
      if (w.staticT <= 0) {
        const f = this.nearestFoe(w, U.static.range);
        if (f) {
          w.staticT = U.static.every * U.static.faster ** (st - 1);
          this.emit('zap', { x1: w.x, y1: w.y, x2: f.x, y2: f.y, a: angle(w, f) });
          this.hit(f, U.static.dmg + U.static.more * (st - 1), { i });
        } else w.staticT = 0.1;
      }
    }

    const n = this.starCount(w);
    if (n) {
      w.spin = (w.spin + U.stars.spin * dt) % TAU;
      for (let k = 0; k < n; k++) {
        const a = w.spin + k * TAU / n, x = w.x + Math.cos(a) * U.stars.r, y = w.y + Math.sin(a) * U.stars.r;
        for (const f of this.foes) if (f.starT <= 0 && Math.hypot(f.x - x, f.y - y) < 0.45 + FOES[f.k].r) { f.starT = U.stars.again; this.hit(f, U.stars.dmg + U.stars.more * this.rank(w, 'stars'), { i, from: w, push: 0.45 }); }
      }
    }

    const laser = this.rank(w, 'laser');
    if (laser && (w.laserT -= dt) <= 0) {
      let best = null, most = 0;
      const lined = (a, f) => { const dx = f.x - w.x, dy = f.y - w.y; return dx * Math.cos(a) + dy * Math.sin(a) > 0 && Math.abs(dx * Math.sin(a) - dy * Math.cos(a)) < U.laser.width + FOES[f.k].r; };
      for (const f of this.foes) if (this.inside(f)) { const a = angle(w, f); let c = 0; for (const g of this.foes) if (lined(a, g)) c += FOES[g.k].room; if (c > most) { most = c; best = a; } }
      if (best === null) w.laserT = 0.2;
      else {
        w.laserT = U.laser.every * U.laser.faster ** (laser - 1);
        this.emit('laser', { x: w.x, y: w.y, a: best, len: toWall(w.x, w.y, Math.cos(best), Math.sin(best)) });
        for (const f of this.foes) if (lined(best, f)) this.hit(f, U.laser.dmg + U.laser.more * (laser - 1), { i, a: best, push: 0.3 });
      }
    }

    const met = this.rank(w, 'meteors');
    if (met && (w.meteorT -= dt) <= 0) {
      const inside = this.foes.filter(f => this.inside(f) && f.s !== 'arrive');
      if (!inside.length) w.meteorT = 0.3;
      else { w.meteorT = U.meteors.every * U.meteors.faster ** (met - 1); this.dropMeteor(i, inside[Math.floor(this.random() * inside.length)], U.meteors.dmg + U.meteors.more * (met - 1), 'passive'); }
    }
  }

  // ------------------------------------------------------------ the army
  stepFoes(dt) {
    for (const f of this.foes) {
      if (f.hp <= 0) continue;
      const F = FOES[f.k];
      f.slow = Math.max(0, f.slow - dt); f.stun = Math.max(0, f.stun - dt); f.hitT = Math.max(0, f.hitT - dt); f.starT = Math.max(0, f.starT - dt); f.blockT = Math.max(0, f.blockT - dt);
      f.moving = false;
      if (f.kx || f.ky) {
        const fade = Math.exp(-HIT.pushFade * dt), k = (1 - fade) / HIT.pushFade;
        f.x += f.kx * k; f.y += f.ky * k; f.kx *= fade; f.ky *= fade;
        if (Math.hypot(f.kx, f.ky) < 0.05) f.kx = f.ky = 0;
      }
      if (f.stun > 0) continue;
      const w = this.nearestWizard(f);
      f.t += dt; f.cd -= dt * (f.slow > 0 ? 0.6 : 1);
      if (f.k === 'dragon') this.stepDragon(f, w, dt);
      else if (f.s === 'enter') this.walkIn(f, dt);
      else if (!w || this.over) { f.s = 'walk'; f.t = 0; f.z = F.fly || 0; }
      else if (F.rush && (f.s === 'ready' || f.s === 'charge')) this.stepRush(f, F, w, dt);
      else if (F.boss) this.stepBoss(f, F, w, dt);
      else if (F.mounted) { if (this.circle(f, w, dt) && f.cd <= 0) this.ready(f, F); }
      else if (F.shot) this.stepArcher(f, F, w, dt);
      else this.stepMelee(f, F, w, dt);
    }
    this.crowd();
  }

  pace(f) { return FOES[f.k].speed * (f.slow > 0 ? U.frost.slow : 1); }
  turn(f, a, rate, dt) { const d = wrap(a - f.face), m = rate * dt; f.face = wrap(f.face + Math.max(-m, Math.min(m, d))); }
  go(f, a, dt, k = 1) {
    const v = this.pace(f) * k;
    f.x += Math.cos(a) * v * dt; f.y += Math.sin(a) * v * dt; f.walk += v * dt; f.moving = true;
  }

  walkIn(f, dt) {
    const a = GATE_ANGLE[f.gate], to = INSIDE - 0.6, x = Math.cos(a) * to, y = Math.sin(a) * to;
    // stay in lane until through the gate
    const along = f.x * Math.cos(a) + f.y * Math.sin(a), lane = -f.x * Math.sin(a) + f.y * Math.cos(a);
    if (along <= to || Math.hypot(f.x - x, f.y - y) < 0.4) { f.s = 'walk'; f.t = 0; return; }
    const go = Math.atan2(Math.sin(a) * (to - 1.5) + Math.cos(a) * lane * 0.8 - f.y, Math.cos(a) * (to - 1.5) - Math.sin(a) * lane * 0.8 - f.x);
    this.turn(f, go, 6, dt); this.go(f, go, dt, 1.25);
  }

  stepMelee(f, F, w, dt) {
    const d = dist(w, f), a = angle(f, w);
    if (f.s === 'walk') {
      this.turn(f, a, 7, dt);
      if (F.rush && (f.rushT -= dt) <= 0 && d > 2.6 && d < 5.6) { f.rushT = F.rush.every * (0.8 + this.random() * 0.4); this.ready(f, F); return; }
      if (d < F.reach + WIZARD_R * 0.5) { if (f.cd <= 0) { f.s = 'windup'; f.t = 0; } else if (d < F.reach * 0.75) return; }
      if (d > F.r + WIZARD_R + 0.1) this.go(f, a, dt);
    } else if (f.s === 'windup') {
      if (f.t < F.windup * 0.6) this.turn(f, a, 5, dt);
      if (f.t < F.windup) return;
      f.s = 'strike'; f.t = 0;
      this.emit('swing', { x: f.x, y: f.y });
      this.w.forEach((v, i) => { if (dist(v, f) < F.reach + WIZARD_R * 0.7 && Math.abs(wrap(angle(f, v) - f.face)) < 1.0) this.hurt(i, F.dmg, { push: 0.25, angle: f.face }); });
    } else if (f.t > 0.42) this.rested(f, F);
  }

  rested(f, F) { f.s = 'walk'; f.t = 0; f.cd = F.rest * (0.8 + this.random() * 0.5) * (F.boss && f.hp < f.max / 2 ? 0.7 : 1); f.side = this.random() < 0.5 ? 1 : -1; }

  stepArcher(f, F, w, dt) {
    const d = dist(w, f), a = angle(f, w);
    if (f.s === 'walk') {
      this.turn(f, a, 7, dt);
      const edge = Math.hypot(f.x, f.y) > INSIDE - 0.3;
      if (d > F.far) this.go(f, a, dt);
      else if (d < F.near && !edge) this.go(f, a + Math.PI, dt, 0.8);
      else if (d < F.near) this.go(f, a + Math.PI / 2 * f.side, dt, 0.8);
      if (d < F.far + 0.5 && f.cd <= 0) { f.s = 'windup'; f.t = 0; }
    } else if (f.s === 'windup') {
      if (f.t < F.windup * 0.75) this.turn(f, a, 6, dt);
      if (f.t < F.windup) return;
      f.s = 'strike'; f.t = 0;
      const n = F.fan || 1;
      for (let k = 0; k < n; k++) this.fling(f, F.shot, f.face + (k - (n - 1) / 2) * (F.spread || 0), F.v, F.dmg);
      this.emit(F.shot === 'arrow' ? 'bow' : F.shot === 'stone' ? 'swing' : 'ember', {});
    } else if (f.t > 0.4) this.rested(f, F);
  }

  fling(f, k, a, v, dmg, out = 0.6) {
    const p = { id: this.nextId++, k, x: f.x + Math.cos(a) * out, y: f.y + Math.sin(a) * out, a, v, dmg, age: 0 };
    this.shots.push(p);
    return p;
  }

  // riders circle round to get a run-up. True once the distance is right for a charge
  circle(f, w, dt) {
    const d = dist(w, f), a = angle(f, w), r = Math.hypot(f.x, f.y), round = Math.atan2(f.y, f.x) + Math.PI / 2 * f.side;
    const go = d < 4.2 && r < INSIDE - 0.6 ? a + Math.PI : r > INSIDE - 0.5 ? round + 0.35 * f.side : d > 7.5 ? a : round;
    this.turn(f, go, 4.5, dt); this.go(f, f.face, dt);
    return d > 2.6 && d < 11;
  }

  ready(f, F) { f.s = 'ready'; f.t = 0; f.left = F.rush.times || 1; }
  stepRush(f, F, w, dt) {
    const R = F.rush;
    if (f.s === 'ready') {
      if (f.t < R.ready * 0.8) this.turn(f, angle(f, w), 6, dt);
      if (f.t >= R.ready) { f.s = 'charge'; f.t = 0; f.met = false; this.emit('charge', { x: f.x, y: f.y }); }
      return;
    }
    const v = R.speed * (f.slow > 0 ? 0.7 : 1) * dt;
    f.x += Math.cos(f.face) * v; f.y += Math.sin(f.face) * v; f.walk += v; f.moving = true;
    if (!f.met) this.w.forEach((o, i) => { if (dist(o, f) < F.r + WIZARD_R + 0.15) { f.met = true; this.hurt(i, R.dmg, { push: 2.2, angle: f.face }); } });
    const out = Math.hypot(f.x, f.y) > INSIDE - 0.2 && f.x * Math.cos(f.face) + f.y * Math.sin(f.face) > 0;
    if (!out && f.t < R.time) return;
    if (--f.left > 0) { f.s = 'ready'; f.t = R.ready * 0.15; } else this.rested(f, F);
  }

  shock(f, r, dmg) {                                          // a blow that shakes the floor all round
    this.emit('slam', { x: f.x, y: f.y, r });
    this.w.forEach((v, i) => { if (dist(v, f) < r + WIZARD_R * 0.4) this.hurt(i, dmg, { push: 2, angle: angle(f, v) }); });
  }

  // The bosses of the first four waves go through their moves (config.js) in turn, each with a warning (s = 'windup', act = the move);
  // below half their health they do more of everything, and sooner.
  stepBoss(f, F, w, dt) {
    const d = dist(w, f), a = angle(f, w), angry = f.hp < f.max * 0.5, M = F[f.act];
    if (f.s === 'walk') {
      if (F.mounted) this.circle(f, w, dt);
      else { this.turn(f, a, 5, dt); if (d > F.r + WIZARD_R + 0.2) this.go(f, a, dt, angry ? 1.25 : 1); }
      if (f.cd > 0 || !this.inside(f)) return;
      const act = F.moves[f.move % F.moves.length];
      if (act === 'slam' && d > F.slam.r * 0.85 && f.cd > -2.5) return;             // walks up to you first, but not for ever
      f.move++;
      if ((act === 'call' && this.foes.length + this.queue.length > 9) || (act === 'slam' && d > F.slam.r + 1)) return;
      f.act = act; f.t = 0;
      if (act === 'rush') { this.ready(f, F); return; }
      f.s = 'windup'; f.again = angry;
      if (act === 'volley') this.aimVolley(f, w, F.volley);
      if (act === 'call') this.emit('summon', { x: f.x, y: f.y });
    } else if (f.s === 'windup') {
      if (f.act !== 'volley' && f.t < M.ready * 0.75) this.turn(f, a, 5, dt);
      if (f.act === 'leap' && f.t < M.ready * 0.8) { f.tx = w.x; f.ty = w.y; }
      if (f.t < M.ready) return;
      f.s = 'strike'; f.t = 0;
      switch (f.act) {
        case 'slam': this.shock(f, F.slam.r, F.dmg); break;
        case 'leap': f.s = 'air'; f.x0 = f.x; f.y0 = f.y; f.moving = true; this.emit('swing', { x: f.x, y: f.y }); break;
        case 'lob': {
          for (let k = 0, n = angry ? M.more : M.n; k < n; k++) {                    // the first at you, the others around you
            const b = this.random() * TAU, r = k ? 1.8 + this.random() * 2 : 0, lead = w.moving && !k ? 1.2 * this.random() : 0;
            const z = { id: this.nextId++, k: 'rock', kind: M.kind, blast: M.blast, dmg: M.dmg, x: w.x + Math.cos(b) * r + Math.cos(w.face) * lead, y: w.y + Math.sin(b) * r + Math.sin(w.face) * lead, x0: f.x, y0: f.y, t: 0, dur: M.flight + k * 0.14, a: 0 };
            clampToArena(z, 0.3); this.zones.push(z);
          }
          this.emit('launch', { x: f.x, y: f.y }); break;
        }
        case 'axe': f.axe = Object.assign(this.fling(f, 'axe', f.face, M.v, M.dmg, 1), { by: f.id, met: [] }).id; this.emit('launch', { x: f.x, y: f.y }); break;
        case 'volley':
          for (const x of f.lanes) this.shots.push({ id: this.nextId++, k: 'arrow', x, y: -Math.sqrt(Math.max(0, ARENA_R ** 2 - x * x)) - 1.5, a: Math.PI / 2, v: M.v, dmg: M.dmg, age: 0 });
          this.emit('bow', {}); break;
        case 'call': {
          const gate = Math.floor(this.random() * 4);
          let n = 0;
          for (const [k, many] of M.who) for (let j = 0; j < many; j++) this.queue.push({ k, gate: (gate + n++) % 4 });
        }
      }
    } else if (f.s === 'air') {
      const L = F.leap, u = Math.min(1, f.t / L.time);
      f.moving = true;
      f.x = f.x0 + (f.tx - f.x0) * u; f.y = f.y0 + (f.ty - f.y0) * u; f.z = L.high * 4 * u * (1 - u);
      if (u < 1) return;
      f.z = 0; f.s = 'strike'; f.t = 0;
      this.shock(f, L.r, F.dmg);
    } else {
      if (f.act === 'axe' && f.t < 4 && this.shots.some(p => p.id === f.axe)) { this.turn(f, a, 3, dt); return; }       // waits for it to come back
      if (f.act === 'volley' && f.again && f.t > 0.35) { f.again = false; f.s = 'windup'; f.t = M.ready * 0.25; this.aimVolley(f, w, M); return; }
      if (f.act === 'leap' && f.again && f.t > 0.4) { f.again = false; f.s = 'windup'; f.t = M.ready * 0.2; return; }
      if (f.t > 0.6) this.rested(f, F);
    }
  }

  aimVolley(f, w, V) {                                       // arrows from the castle wall, straight down the field, with gaps to stand in
    f.lanes = [];
    for (let k = 0; k < V.lanes; k++) { const x = w.x + (k - (V.lanes - 1) / 2) * V.gap; if (Math.abs(x) < ARENA_R - 0.3) f.lanes.push(x); }
    this.emit('horn', {});
  }

  burn(x, y) {
    if (Math.hypot(x, y) > ARENA_R - 0.3 || this.zones.some(z => z.k === 'fire' && z.t < 1.5 && Math.hypot(z.x - x, z.y - y) < 1.2)) return;
    this.zones.push({ id: this.nextId++, k: 'fire', x, y, t: 0, dur: FOES.dragon.swoop.patch, a: 0 });
  }

  // arrive, then: walk at the wizard, and in turn breathe fire, spit three fireballs or fly across dropping flames
  stepDragon(f, w, dt) {
    const F = FOES.dragon, angry = f.hp < f.max * 0.5;
    const a = w ? angle(f, w) : f.face, d = w ? dist(w, f) : 99;
    if (f.s === 'arrive') {
      f.face = Math.PI / 2; f.moving = true; f.walk += dt * 4;
      f.y = Math.min(-4.5, f.y + 6.5 * dt);
      if (f.y >= -4.5) f.z = Math.max(0, f.z - 5 * dt);
      if (f.z <= 0) { f.s = 'walk'; f.t = 0; f.cd = 1.2; this.emit('slam', { x: f.x, y: f.y, r: 3 }); this.emit('roar', {}); }
      return;
    }
    if (!w || this.over) { f.s = 'walk'; return; }
    for (const [k, at] of [[1, 0.66], [2, 0.33]]) if (f.hp < f.max * at && (f.called || 0) < k) {       // calls for help twice
      f.called = k;
      for (let j = 0; j < 5; j++) this.queue.push({ k: k === 2 && j < 2 ? 'drake' : 'hatchling', gate: j % 4 });
      this.emit('roar', {});
    }
    const done = rest => { f.s = 'walk'; f.t = 0; f.cd = rest * (angry ? 0.7 : 1); };
    switch (f.s) {
      case 'walk':
        this.turn(f, a, 2.4, dt);
        if (d > 3.4) this.go(f, f.face, dt);
        f.near = d < F.beat.range + 0.4 ? (f.near || 0) + dt : 0;
        if (f.near > 0.9) { f.near = 0; f.s = 'beat'; f.t = 0; }
        else if (f.cd <= 0) {
          const next = f.next;
          f.next = { breath: 'spit', spit: 'swoop', swoop: 'breath' }[next];
          f.act = next; f.s = next === 'swoop' ? 'rise' : 'ready'; f.t = 0;
          this.emit(next === 'spit' ? 'inhale' : 'roar', {});
        }
        break;
      case 'beat':                                                 // a beat of the wings throws you off
        if (f.t > 0.5 && !f.beat) {
          f.beat = true;
          this.emit('slam', { x: f.x, y: f.y, r: F.beat.range + F.r });
          this.w.forEach((v, i) => { if (dist(v, f) < F.beat.range + F.r) this.hurt(i, F.beat.dmg, { push: F.beat.push, angle: angle(f, v) }); });
        }
        if (f.t > 0.9) { f.beat = false; f.s = 'walk'; f.t = 0; }
        break;
      case 'ready':
        if (f.t < F[f.act].ready * 0.8) this.turn(f, a, 2.6, dt);
        if (f.t >= F[f.act].ready) { f.s = f.act; f.t = 0; f.shot = 0; }
        break;
      case 'breath': {
        const B = F.breath;
        this.turn(f, a, B.turn * (angry ? 1.25 : 1), dt);
        const reach = B.range * Math.min(1, 0.3 + f.t * 1.8) + F.r;
        f.len = reach;
        this.w.forEach((v, i) => { const e = dist(v, f); if (e < reach && Math.abs(wrap(angle(f, v) - f.face)) < B.halfAngle + Math.atan2(WIZARD_R * 0.5, e)) this.hurt(i, B.dps * dt, { dot: true }); });
        if (angry && Math.floor(f.t / 0.3) !== Math.floor((f.t - dt) / 0.3)) this.burn(f.x + Math.cos(f.face) * reach * 0.85, f.y + Math.sin(f.face) * reach * 0.85);
        if (f.t > B.time) { f.len = 0; done(1.9); }
        break;
      }
      case 'spit': {
        const S = F.spit, volleys = angry ? 3 : 2;
        this.turn(f, a, 2.5, dt);
        if (f.t > f.shot * 0.65 && f.shot < volleys) {
          for (let k = 0; k < S.shots; k++) {
            const b = f.face + (k - (S.shots - 1) / 2) * S.spread * (f.shot % 2 ? 1.5 : 1);
            this.shots.push({ id: this.nextId++, k: 'fire', x: f.x + Math.cos(b) * 2, y: f.y + Math.sin(b) * 2, a: b, v: S.speed, dmg: S.dmg, age: 0 });
          }
          f.shot++; this.emit('spit', {});
        }
        if (f.t > volleys * 0.65 + 0.3) done(1.7);
        break;
      }
      case 'rise':                                                 // up and away over the nearest edge
        f.z = Math.min(3.2, f.z + 5 * dt); f.moving = true; f.walk += dt * 5;
        if (f.t > 0.7) {
          if (f.pass === undefined) { f.pass = angry ? 3 : 2; f.dir = f.face; }
          f.x += Math.cos(f.dir) * F.swoop.speed * dt; f.y += Math.sin(f.dir) * F.swoop.speed * dt; f.face = f.dir;
          if (Math.hypot(f.x, f.y) > 13) this.aimSwoop(f, w);
        }
        break;
      case 'swoop':
        f.moving = true; f.walk += dt * 5;
        f.warn = Math.max(0, f.warn - dt);
        if (f.warn > 0) break;                                     // the lane is marked before it comes
        f.x += Math.cos(f.dir) * F.swoop.speed * dt; f.y += Math.sin(f.dir) * F.swoop.speed * dt;
        f.z = 1.1;
        if (f.pass > 0) {
          this.burn(f.x, f.y);
          if (!f.met) this.w.forEach((v, i) => { if (dist(v, f) < F.r + WIZARD_R) { f.met = true; this.hurt(i, F.swoop.dmg, { push: 2, angle: f.dir }); } });
        }
        if (f.pass === 0 && Math.hypot(f.x, f.y) < 5) { f.s = 'land'; f.t = 0; f.pass = undefined; }
        else if (Math.hypot(f.x, f.y) > 13 && f.x * Math.cos(f.dir) + f.y * Math.sin(f.dir) > 0) this.aimSwoop(f, w);
        break;
      case 'land':
        f.moving = true; f.walk += dt * 5; f.z = Math.max(0, f.z - 3 * dt);
        if (f.z <= 0) { this.emit('slam', { x: f.x, y: f.y, r: 2.6 }); done(1.6); }
        break;
    }
  }

  aimSwoop(f, w) {
    f.pass--;
    f.s = 'swoop'; f.met = false; f.warn = 0.75;
    f.dir = f.pass > 0 ? angle(f, w) : Math.atan2(-f.y, -f.x);
    f.face = f.dir; f.z = 3.2;
  }

  // nobody stands inside anybody else
  crowd() {
    const flies = f => f.z > 0.6 && !FOES[f.k].fly;
    for (let i = 0; i < this.foes.length; i++) {
      const f = this.foes[i], F = FOES[f.k];
      if (f.hp <= 0 || flies(f)) continue;
      for (let j = i + 1; j < this.foes.length; j++) {
        const g = this.foes[j], G = FOES[g.k], need = (F.r + G.r) * 0.95;
        if (g.hp <= 0 || flies(g) || !F.fly !== !G.fly || f.s === 'charge' || g.s === 'charge') continue;
        let dx = g.x - f.x, dy = g.y - f.y;
        if (Math.abs(dx) > need || Math.abs(dy) > need) continue;
        let d = Math.hypot(dx, dy);
        if (d >= need) continue;
        if (d < 1e-3) { dx = 0.01 * (i % 2 ? 1 : -1); dy = 0.01; d = 0.014; }
        const k = (need - d) / d * 0.5, a = G.mass / (F.mass + G.mass) * 2;
        f.x -= dx * k * a; f.y -= dy * k * a; g.x += dx * k * (2 - a); g.y += dy * k * (2 - a);
      }
      for (const w of this.w) {
        const need = F.r + WIZARD_R * 0.75, d = dist(w, f);
        if (w.hp <= 0 || d >= need || f.s === 'charge' || F.fly) continue;
        const a = d > 1e-3 ? angle(w, f) : 0, gap = need - d, k = F.mass > 6 ? 0.1 : 0.85;       // big ones shove you aside
        f.x += Math.cos(a) * gap * k; f.y += Math.sin(a) * gap * k;
        w.x -= Math.cos(a) * gap * (1 - k); w.y -= Math.sin(a) * gap * (1 - k); clampToArena(w);
      }
      if (f.s !== 'enter' && f.s !== 'arrive') clampToArena(f, f.k === 'dragon' ? 1.3 : 0.4);
    }
  }

  stepShots(dt) {
    this.shots = this.shots.filter(p => {
      const S = SHOT[p.k];
      p.age += dt;
      if (p.k === 'axe') {                                          // out, and back into the warlord's hand, cutting both ways
        const by = this.foes.find(f => f.id === p.by && f.hp > 0);
        if (!by) return false;
        if (!p.back && (p.age > FOES[by.k].axe.out || Math.hypot(p.x, p.y) > ARENA_R - 0.6)) { p.back = true; p.met = []; }
        if (p.back) { p.a = angle(p, by); if (dist(p, by) < 0.9) return false; }
      }
      p.x += Math.cos(p.a) * p.v * dt; p.y += Math.sin(p.a) * p.v * dt;
      for (let i = 0; i < this.w.length; i++) {
        const w = this.w[i];
        if (w.hp <= 0 || Math.hypot(w.x - p.x, w.y - p.y) > WIZARD_R * 0.75 + S.r || p.met?.includes(i)) continue;
        this.hurt(i, p.dmg, { push: S.push, angle: p.a });
        this.emit(p.k === 'fire' ? 'explode' : 'spark', { x: p.x, y: p.y });
        if (!p.met) return false;
        p.met.push(i);
      }
      return Math.hypot(p.x, p.y) < ARENA_R + 2.5;
    });
  }

  stepStatus(dt) {
    this.dotT = (this.dotT || 0) + dt;
    if (this.dotT >= 0.5) {                                        // damage over time is reported in half-second lumps
      this.dotT = 0;
      for (const f of this.foes) if (f.acc >= 1) { this.emit('foeHit', { x: f.x, y: f.y, a: Math.round(f.acc), dot: 1, h: FOES[f.k].r }); f.acc = 0; }
    }
    this.w.forEach((w, i) => {
      w.slowed = false;
      w.hurtT += dt;
      if (w.hurtT < 0.5) return;
      w.hurtT = 0;
      if (w.hurtAcc >= 0.5) this.emit('dmg', { p: i, a: Math.round(w.hurtAcc), x: w.x, y: w.y, dot: 1 });
      if (w.healAcc >= 0.5) this.emit('heal', { p: i, a: Math.round(w.healAcc), dot: 1 });
      w.hurtAcc = 0; w.healAcc = 0;
    });
  }

  checkDeaths() {
    if (this.over || this.w.some(w => w.hp > 0)) return;
    this.w.forEach((w, i) => this.emit('death', { p: i }));
    this.finish(1);
  }

  snapshot() {
    const s = super.snapshot(), r = v => Math.round(v * 100) / 100;
    this.w.forEach((w, i) => Object.assign(s.w[i], {
      max: this.maxHp(w), level: w.level, xp: w.xp, need: this.need(w.level), stars: this.starCount(w), spin: r(w.spin), safe: r(w.safe),
      frost: this.rank(w, 'frost') && w.orbs.includes('I') ? this.frostRadius(w) : 0, cdMax: SPELL_IDS.map(id => SPELLS[id].cd * WAVE.cooldown / (1 + U.haste * this.rank(w, 'haste'))),
    }));
    this.zones.forEach((z, k) => { if (z.k === 'rock') Object.assign(s.zones[k], { x0: r(z.x0), y0: r(z.y0), dur: r(z.dur), kind: z.kind, blast: z.blast }); if (z.k === 'fire') s.zones[k].dur = z.dur; });
    s.foes = this.foes.map(f => ({
      id: f.id, k: f.k, x: r(f.x), y: r(f.y), z: r(f.z), face: r(f.face), hp: f.hp, max: f.max, s: f.s, t: r(f.t), walk: r(f.walk), moving: f.moving, hit: f.hitT > 0,
      slow: f.slow > 0, stun: f.stun > 0, len: r(f.len || 0), warn: r(f.warn || 0), act: f.act,
      ...(f.act === 'leap' && f.tx !== undefined ? { tx: r(f.tx), ty: r(f.ty) } : {}), ...(f.act === 'volley' && f.s === 'windup' ? { lanes: f.lanes.map(r) } : {}),
    }));
    s.shots = this.shots.map(p => ({ id: p.id, k: p.k, x: r(p.x), y: r(p.y), a: r(p.a), age: r(p.age) }));
    s.gems = this.gems.map(g => ({ id: g.id, x: r(g.x), y: r(g.y), v: g.v }));
    s.wave = { n: this.wave, set: WAVES[this.restT > 0 ? this.wave + 1 : this.wave].set, name: WAVES[this.wave].name, of: WAVES.length, done: this.total ? Math.min(1, this.beaten / this.total) : 0, rest: r(Math.max(0, this.restT)), kills: this.kills };
    return s;
  }
}
