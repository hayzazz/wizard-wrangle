// The whole game, with no drawing or networking. The host (or single player) runs this.
import { ARENA_R, WIZARD_R, MAX_HP, MOVE_SPEED, TURN_RATE, BEAM_TURN_RATE, ORB, PICKUP, SPELLS, SPELL_IDS, BODY_GAP, HIT } from './config.js';

export const TAU = Math.PI * 2;
export const DIR_STEP = TAU / 16;
// nearest of the 16 drawn directions; only for choosing sprites, spells fly at any angle
export const dirOf = a => ((Math.round(a / DIR_STEP) % 16) + 16) % 16;

const COMBOS = {};
for (const id of SPELL_IDS) COMBOS[[...SPELLS[id].combo].sort().join('')] = id;
export function spellFor(orbs) {
  return orbs.length === 3 ? COMBOS[[...orbs].sort().join('')] || null : null;
}

// ice armor can be shattered once it has been up for a moment, so a double tap does not waste it
export const canShatter = w => w.armor > 0 && w.armor <= SPELLS.armor.duration - SPELLS.armor.burstAfter
  && !(w.silence > 0) && !(w.stun > 0) && !w.cast && !w.chan;

const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const wrap = a => Math.atan2(Math.sin(a), Math.cos(a));

export function clampToArena(o, margin = 0.45) {
  const r = Math.hypot(o.x, o.y), max = ARENA_R - margin;
  if (r > max) { o.x *= max / r; o.y *= max / r; }
}

// how far it is from (x, y) to a circle of radius r around the arena's centre, along the unit vector (ux, uy)
export function toWall(x, y, ux, uy, r = ARENA_R) {
  const b = x * ux + y * uy;
  return Math.max(0, -b + Math.sqrt(Math.max(0, b * b - (x * x + y * y - r * r))));
}

// shared with the guest's movement prediction
export function moveWizard(w, mx, my, dt, speedScale, turnRate) {
  const mag = Math.hypot(mx, my);
  if (mag < 0.14) return false;
  const want = Math.atan2(my, mx);
  const diff = wrap(want - w.face);
  w.face = wrap(w.face + clamp(diff, -turnRate * dt, turnRate * dt));
  const k = Math.min(1, mag / 0.8) * speedScale;
  w.x += (mx / mag) * MOVE_SPEED * k * dt;
  w.y += (my / mag) * MOVE_SPEED * k * dt;
  clampToArena(w);
  return k > 0.05;
}

export function speedScaleOf(w) {
  if (w.stun > 0 || w.hp <= 0) return 0;
  let s = 1 + ORB.lightSpeed * w.orbs.filter(o => o === 'L').length;
  if (w.slowed) s *= 0.5;
  if (w.cast && w.cast.t < SPELLS[w.cast.s].windup) s *= 0.45;
  return s;
}

// Keep o at least BODY_GAP from another wizard. share = how much of the overlap o gives up.
export function separate(o, other, share = 1, fallback = 1) {
  const dx = o.x - other.x, dy = o.y - other.y, d = Math.hypot(dx, dy);
  if (d >= BODY_GAP) return;
  const ux = d > 1e-4 ? dx / d : fallback, uy = d > 1e-4 ? dy / d : 0;
  o.x += ux * (BODY_GAP - d) * share; o.y += uy * (BODY_GAP - d) * share;
  clampToArena(o);
}

export function newWizard(i) {
  return {
    x: i ? 6.8 : -6.8, y: 0, face: i ? Math.PI : 0, hp: MAX_HP,
    orbs: [], orbT: [], cd: Object.fromEntries(SPELL_IDS.map(id => [id, 0])),
    cast: null, chan: null, armor: 0, stun: 0, silence: 0, linger: 0, slowed: false,
    moving: false, walk: 0, hitT: 0, deadT: 0, hurtAcc: 0, hurtT: 0, healAcc: 0, sinceHurt: 9,
    kx: 0, ky: 0,
  };
}

export class Sim {
  constructor({ practice = false, countdown = 3, random = Math.random } = {}) {
    this.random = random;
    this.practice = practice;
    this.noCooldowns = practice;
    this.t = 0;
    this.count = practice ? 0 : countdown;
    this.over = false;
    this.winner = -1;
    this.w = [newWizard(0), newWizard(1)];
    this.proj = [];
    this.zones = [];
    this.rain = [];            // meteors still to be called down
    this.pickups = [];
    this.events = [];
    this.freeze = 0;           // time left of the short stop after a solid hit
    this.waiting = [[], []];   // buttons pressed during that stop
    this.nextId = 1;
    this.pickupT = practice ? 2 : this.gap();
    if (practice) { this.w[1].x = 3.5; }
  }

  // what the wave mode's upgrades change (js/waves.js)
  maxHp() { return MAX_HP; }
  speedOf(w) { return speedScaleOf(w); }
  fireEvery() { return ORB.fireEvery; }
  fireOrb(i) { this.shoot('bolt', i, this.w[i].face, ORB.fireSpeed); }
  iceHeal() { return ORB.iceHeal; }

  gap() { return PICKUP.minGap + this.random() * (PICKUP.maxGap - PICKUP.minGap); }
  emit(e, data) { this.events.push({ e, ...data }); }

  // push = distance to knock the wizard back, along angle
  hurt(i, amount, { dot = false, push = 0, angle = 0 } = {}) {
    const w = this.w[i];
    if (w.hp <= 0 || this.over) return;
    if (w.armor > 0) amount *= 1 - SPELLS.armor.reduce;
    w.hp = Math.max(0, w.hp - amount);
    w.sinceHurt = 0;
    if (w.hp <= 0 && !this.practice) this.freeze = HIT.freezeKo;
    else if (!dot && amount >= HIT.solid) this.freeze = Math.max(this.freeze, amount >= HIT.heavy ? HIT.freezeHeavy : HIT.freeze);
    w.kx += Math.cos(angle) * push * HIT.pushFade;
    w.ky += Math.sin(angle) * push * HIT.pushFade;
    if (dot) { w.hurtAcc += amount; return; }
    this.emit('dmg', { p: i, a: Math.round(amount), x: w.x, y: w.y });
    if (amount >= 8) w.hitT = 0.32;
  }

  heal(i, amount, { dot = false } = {}) {
    const w = this.w[i];
    if (w.hp <= 0) return;
    const gain = Math.min(amount, this.maxHp(w) - w.hp);
    if (gain <= 0) return;
    w.hp += gain;
    if (dot) w.healAcc += gain;
    else this.emit('heal', { p: i, a: Math.round(gain) });
  }

  // inputs: [{mx,my,presses:['F'|'I'|'L'|'C']}, ...]
  step(dt, inputs) {
    if (this.freeze > 0) {
      this.freeze = Math.max(0, this.freeze - dt);
      this.waiting.forEach((q, i) => q.push(...(inputs[i]?.presses || []).slice(0, 8 - q.length)));
      return;
    }
    if (this.waiting[0].length || this.waiting[1].length) {
      inputs = this.waiting.map((q, i) => ({ mx: 0, my: 0, ...inputs[i], presses: [...q, ...(inputs[i]?.presses || [])] }));
      this.waiting = [[], []];
    }
    this.t += dt;
    if (this.count > 0) {
      this.count -= dt;
      if (this.count <= 0) this.emit('go', {});
    }
    for (let i = 0; i < 2; i++) this.stepWizard(i, inputs[i] || { mx: 0, my: 0, presses: [] }, dt);
    const [a, b] = this.w;
    if (a.hp > 0 && b.hp > 0) {
      separate(a, b, 0.5, -1); separate(b, a, 0.5);
      separate(a, b, 1, -1); separate(b, a);      // if the wall stopped one of them, the other gives way
    }
    this.stepProjectiles(dt);
    this.stepZones(dt);
    this.stepStatus(dt);
    if (!this.over && this.count <= 0) this.stepPickups(dt);
    this.checkDeaths();
  }

  stepWizard(i, input, dt) {
    const w = this.w[i];
    w.sinceHurt += dt;
    if (w.kx || w.ky) {                     // sliding back from a hit
      const fade = Math.exp(-HIT.pushFade * dt), k = (1 - fade) / HIT.pushFade;
      w.x += w.kx * k; w.y += w.ky * k;
      w.kx *= fade; w.ky *= fade;
      if (Math.hypot(w.kx, w.ky) < 0.05) w.kx = w.ky = 0;
      clampToArena(w);
    }
    if (w.hp <= 0) { w.deadT += dt; w.moving = false; return; }
    w.stun = Math.max(0, w.stun - dt);
    w.hitT = Math.max(0, w.hitT - dt);
    w.linger = Math.max(0, w.linger - dt);
    w.silence = Math.max(0, w.silence - dt);
    if (this.over) { w.moving = false; w.cast = null; w.chan = null; return; }

    for (const press of input.presses || []) {
      if (w.stun > 0) continue;
      if (press === 'C') this.tryCast(i);
      else if (press === 'F' || press === 'I' || press === 'L') {
        w.orbs.push(press);
        w.orbT.push(press === 'F' ? 0.6 : ORB.iceEvery);
        if (w.orbs.length > 3) { w.orbs.shift(); w.orbT.shift(); }
        this.emit('orb', { p: i, k: press });
      }
    }

    const frozen = this.count > 0;
    const turn = w.chan?.s === 'beam' ? BEAM_TURN_RATE : TURN_RATE;
    w.moving = w.stun <= 0 && moveWizard(w, input.mx, input.my, dt, frozen ? 0 : this.speedOf(w), turn);
    if (w.moving) w.walk += dt * MOVE_SPEED * Math.min(1.4, this.speedOf(w));

    if (!frozen) {
      for (let k = 0; k < w.orbs.length; k++) {
        if (w.orbs[k] === 'L') continue;
        w.orbT[k] -= dt;
        if (w.orbT[k] > 0) continue;
        if (w.orbs[k] === 'F') {
          w.orbT[k] += this.fireEvery(w);
          if (w.stun <= 0) this.fireOrb(i);
        } else {
          w.orbT[k] += ORB.iceEvery;
          this.heal(i, this.iceHeal(w));
        }
      }
    }

    if (w.cast && w.stun <= 0) {
      const S = SPELLS[w.cast.s];
      w.cast.t += dt;
      if (!w.cast.done && w.cast.t >= S.windup) { w.cast.done = true; this.release(i, w.cast.s); }
      if (w.cast.t >= S.anim) w.cast = null;
    }

    if (w.chan) this.stepChannel(i, dt);

    if (w.armor > 0) {
      w.armor -= dt;
      this.heal(i, SPELLS.armor.hps * dt, { dot: true });
      if (w.armor <= 0) { w.armor = 0; this.startCooldown(i, 'armor'); this.emit('armorEnd', { p: i }); }
    }

    for (const id of SPELL_IDS) if (w.cd[id] > 0) w.cd[id] = Math.max(0, w.cd[id] - dt);
  }

  busy(w, id) {
    return (w.cast && w.cast.s === id) || (w.chan && w.chan.s === id) || (id === 'armor' && w.armor > 0);
  }

  tryCast(i) {
    const w = this.w[i];
    if (this.count > 0) return;
    const id = spellFor(w.orbs);
    if (id === 'armor' && canShatter(w)) { this.shatter(i); return; }
    if (!id || w.silence > 0 || w.cast || w.chan || w.cd[id] > 0 || this.busy(w, id)) { this.emit('deny', { p: i }); return; }
    w.cast = { s: id, t: 0, done: false };
    this.emit('cast', { p: i, s: id });
    if (SPELLS[id].windup === 0) { w.cast.done = true; this.release(i, id); }
  }

  // break your own ice armor early to hurt and push away anyone close
  shatter(i) {
    const w = this.w[i], foe = this.w[1 - i], S = SPELLS.armor;
    w.armor = 0;
    this.startCooldown(i, 'armor');
    this.emit('armorBurst', { p: i, x: w.x, y: w.y });
    const d = Math.hypot(foe.x - w.x, foe.y - w.y);
    if (d <= S.burstRadius + WIZARD_R * 0.5) this.hurt(1 - i, S.burstDamage, { push: HIT.push.armor, angle: Math.atan2(foe.y - w.y, foe.x - w.x) });
  }

  startCooldown(i, id) {
    if (!this.noCooldowns) this.w[i].cd[id] = SPELLS[id].cd;
  }

  shoot(kind, owner, angle, speed) {
    const w = this.w[owner];
    this.proj.push({
      id: this.nextId++, k: kind, o: owner, a: angle,
      x: w.x + Math.cos(angle) * 0.8, y: w.y + Math.sin(angle) * 0.8,
      vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed, age: 0,
    });
    this.emit('shoot', { p: owner, k: kind });
  }

  release(i, id) {
    const w = this.w[i], foe = this.w[1 - i], S = SPELLS[id], a = w.face;
    this.emit('release', { p: i, s: id, x: w.x, y: w.y });
    switch (id) {
      case 'fireball':
        this.shoot('fireball', i, a, S.speed); break;
      case 'icicles':
        for (const off of [-1, 0, 1]) this.shoot('icicle', i, a + off * DIR_STEP, S.speed);
        break;
      case 'meteor':
        for (let k = 0; k < S.strikes; k++) this.rain.push({ o: i, t: k * S.gap });
        break;
      case 'blizzard':
        this.zones.push({ id: this.nextId++, k: 'blizzard', o: i, x: foe.x, y: foe.y, t: 0, a: 0 });
        break;
      case 'deafen':
        this.zones.push({ id: this.nextId++, k: 'deafen', o: i, x: w.x, y: w.y, t: 0, a, hit: false });
        break;
      case 'beam':
      case 'steam':
        w.chan = { s: id, t: 0, len: 0, hit: false }; break;
      case 'armor':
        w.armor = S.duration; break;
      case 'zipzap': {
        const x1 = w.x, y1 = w.y;
        const ux = Math.cos(a), uy = Math.sin(a), len = Math.min(S.distance, toWall(x1, y1, ux, uy, ARENA_R - 0.45));
        w.x += ux * len; w.y += uy * len;
        clampToArena(w);
        this.emit('zip', { p: i, x1, y1, x2: w.x, y2: w.y, a });
        if (foe.hp > 0 && segDist(foe, x1, y1, w.x, w.y) < S.width + WIZARD_R * 0.8) {
          this.hurt(1 - i, S.damage);
          foe.stun = S.stun;
          this.emit('stun', { p: 1 - i });
        }
        this.startCooldown(i, id);
        return;
      }
      case 'thunderclap': {
        this.emit('thunder', { x: w.x, y: w.y });
        const d = Math.hypot(foe.x - w.x, foe.y - w.y);
        if (d <= S.directRadius) this.hurt(1 - i, S.directDamage);
        else if (d <= S.radius + WIZARD_R * 0.5) this.hurt(1 - i, S.damage);
        break;
      }
    }
    if (id !== 'beam' && id !== 'armor') this.startCooldown(i, id);
  }

  stepChannel(i, dt) {
    const w = this.w[i], foe = this.w[1 - i], c = w.chan, S = SPELLS[c.s];
    c.t += dt;
    const a = w.face, ux = Math.cos(a), uy = Math.sin(a);
    c.hit = false;
    if (c.s === 'beam') {
      // run to the arena edge, or stop on the other wizard
      let len = toWall(w.x, w.y, ux, uy);
      const along = (foe.x - w.x) * ux + (foe.y - w.y) * uy;
      const side = Math.abs((foe.x - w.x) * uy - (foe.y - w.y) * ux);
      if (foe.hp > 0 && along > 0 && along < len && side < S.width + WIZARD_R * 0.8) {
        len = along; c.hit = true;
        this.hurt(1 - i, S.dps * dt, { dot: true });
        this.push(foe, ux, uy, S.push * dt);
      }
      c.len = len;
    } else {
      const reach = S.range * Math.min(1, 0.35 + c.t * 2.2);
      const dx = foe.x - w.x, dy = foe.y - w.y, d = Math.hypot(dx, dy);
      const off = Math.abs(wrap(Math.atan2(dy, dx) - a));
      c.len = reach;
      if (foe.hp > 0 && d < reach + WIZARD_R * 0.5 && (d < 0.9 || off < S.halfAngle + Math.atan2(WIZARD_R * 0.6, d))) {
        c.hit = true;
        foe.linger = S.linger;
        this.hurt(1 - i, S.dps * dt, { dot: true });
        this.push(foe, ux, uy, S.push * dt);
      }
    }
    if (c.t >= S.duration) {
      w.chan = null;
      if (c.s === 'beam') this.startCooldown(i, 'beam');
    }
  }

  push(w, ux, uy, dist) {
    w.x += ux * dist; w.y += uy * dist;
    clampToArena(w);
  }

  stepProjectiles(dt) {
    const keep = [];
    for (const p of this.proj) {
      p.age += dt;
      p.x += p.vx * dt; p.y += p.vy * dt;
      const t = 1 - p.o, foe = this.w[t];
      const radius = p.k === 'fireball' ? SPELLS.fireball.radius : p.k === 'icicle' ? SPELLS.icicles.radius : 0.22;
      if (foe.hp > 0 && !this.over && Math.hypot(foe.x - p.x, foe.y - p.y) < radius + WIZARD_R * 0.75) {
        if (p.k === 'fireball') {
          this.hurt(t, SPELLS.fireball.damage, { push: HIT.push.fireball, angle: p.a });
          this.emit('explode', { x: foe.x, y: foe.y });
        } else if (p.k === 'icicle') {
          this.hurt(t, SPELLS.icicles.damage, { push: HIT.push.icicle, angle: p.a });
          this.emit('shatter', { x: p.x, y: p.y });
          if (foe.hp > 0) { foe.stun = Math.max(foe.stun, SPELLS.icicles.stun); this.emit('stun', { p: t }); }
        } else {
          this.hurt(t, ORB.fireDamage);
          this.emit('spark', { x: p.x, y: p.y });
        }
        continue;
      }
      // a fireball that just misses bursts as it goes past (or against the wall) for splash damage
      if (p.k === 'fireball' && foe.hp > 0 && !this.over) {
        const along = (foe.x - p.x) * p.vx + (foe.y - p.y) * p.vy;
        const passed = p.closing && along <= 0, wall = Math.hypot(p.x, p.y) > ARENA_R + 0.3;
        p.closing = along > 0;
        if ((passed || wall) && Math.hypot(foe.x - p.x, foe.y - p.y) < SPELLS.fireball.blast) {
          this.hurt(t, SPELLS.fireball.splash, { push: HIT.push.splash, angle: Math.atan2(foe.y - p.y, foe.x - p.x) });
          this.emit('explode', { x: p.x, y: p.y });
          continue;
        }
      }
      if (Math.hypot(p.x, p.y) > ARENA_R + 0.3) {
        this.emit('fizzle', { x: p.x, y: p.y, k: p.k });
        continue;
      }
      keep.push(p);
    }
    this.proj = keep;
  }

  stepZones(dt) {
    this.rain = this.rain.filter(m => {
      if (m.t > 1e-6) { m.t -= dt; return true; }
      const w = this.w[m.o], foe = this.w[1 - m.o];
      this.zones.push({ id: this.nextId++, k: 'meteor', o: m.o, x: foe.x, y: foe.y, t: 0, a: Math.atan2(foe.y - w.y, foe.x - w.x) });
      return false;
    });
    const keep = [];
    for (const z of this.zones) {
      z.t += dt;
      if (z.k === 'meteor') {
        const S = SPELLS.meteor;
        if (z.t >= S.delay) {
          const foe = this.w[1 - z.o];
          if (Math.hypot(foe.x - z.x, foe.y - z.y) <= S.radius + WIZARD_R * 0.4) this.hurt(1 - z.o, S.damage, { push: HIT.push.meteor, angle: Math.hypot(foe.x - z.x, foe.y - z.y) > 0.05 ? Math.atan2(foe.y - z.y, foe.x - z.x) : z.a });
          this.emit('meteorHit', { x: z.x, y: z.y });
          continue;
        }
      } else if (z.k === 'deafen') {
        const S = SPELLS.deafen, t = 1 - z.o, foe = this.w[t], reach = S.speed * z.t;
        const dx = foe.x - z.x, dy = foe.y - z.y, d = Math.hypot(dx, dy);
        const off = Math.abs(wrap(Math.atan2(dy, dx) - z.a));
        if (!z.hit && foe.hp > 0 && d <= Math.min(reach, S.range) + WIZARD_R * 0.5 && (d < 1 || off <= S.halfAngle + Math.atan2(WIZARD_R * 0.6, d))) {
          z.hit = true;
          this.hurt(t, S.damage, { push: HIT.push.deafen, angle: d > 0.05 ? Math.atan2(dy, dx) : z.a });
          foe.silence = S.silence;
          if (foe.cast && !foe.cast.done) foe.cast = null;     // the blast interrupts a spell being wound up
          this.emit('silence', { p: t });
        }
        if (reach >= S.range) continue;
      } else {
        const S = SPELLS.blizzard, foe = this.w[1 - z.o];
        if (z.t >= S.duration) continue;
        if (z.t > 0.4 && Math.hypot(foe.x - z.x, foe.y - z.y) <= S.radius) this.hurt(1 - z.o, S.dps * dt, { dot: true });
      }
      keep.push(z);
    }
    this.zones = keep;
  }

  stepStatus(dt) {
    for (let i = 0; i < 2; i++) {
      const w = this.w[i], foe = this.w[1 - i];
      let slowed = w.linger > 0;
      if (foe.chan?.s === 'steam' && foe.chan.hit) slowed = true;
      for (const z of this.zones) {
        if (z.k === 'blizzard' && Math.hypot(w.x - z.x, w.y - z.y) <= SPELLS.blizzard.radius) slowed = true;
      }
      w.slowed = slowed;
      // damage and healing over time are reported in half-second lumps
      w.hurtT += dt;
      if (w.hurtT >= 0.5) {
        w.hurtT = 0;
        if (w.hurtAcc >= 0.5) this.emit('dmg', { p: i, a: Math.round(w.hurtAcc), x: w.x, y: w.y, dot: 1 });
        if (w.healAcc >= 0.5) this.emit('heal', { p: i, a: Math.round(w.healAcc), dot: 1 });
        w.hurtAcc = 0; w.healAcc = 0;
      }
      if (this.practice && w.sinceHurt > 2.5 && w.hp < MAX_HP) { w.hp = Math.min(MAX_HP, w.hp + 30 * dt); }
      if (this.practice && w.hp < 1) w.hp = 1;
    }
  }

  stepPickups(dt) {
    this.pickupT -= dt;
    if (this.pickupT <= 0) {
      this.pickupT = this.gap();
      if (this.pickups.length < PICKUP.max) {
        for (let tries = 0; tries < 20; tries++) {
          const a = this.random() * TAU, r = Math.sqrt(this.random()) * (ARENA_R - 1.6);
          const x = Math.cos(a) * r, y = Math.sin(a) * r;
          if (this.w.every(w => Math.hypot(w.x - x, w.y - y) > 3)) {
            this.pickups.push({ id: this.nextId++, x, y, life: PICKUP.life });
            this.emit('spawn', { x, y });
            break;
          }
        }
      }
    }
    this.pickups = this.pickups.filter(h => {
      h.life -= dt;
      for (let i = 0; i < this.w.length; i++) {
        const w = this.w[i];
        if (w.hp > 0 && w.hp < this.maxHp(w) && Math.hypot(w.x - h.x, w.y - h.y) < WIZARD_R + 0.45) {
          this.heal(i, PICKUP.heal);
          this.emit('pickup', { p: i, x: h.x, y: h.y });
          return false;
        }
      }
      return h.life > 0;
    });
  }

  checkDeaths() {
    if (this.over || this.practice) return;
    const dead = [this.w[0].hp <= 0, this.w[1].hp <= 0];
    if (!dead[0] && !dead[1]) return;
    this.over = true;
    this.winner = dead[0] && dead[1] ? 2 : dead[0] ? 1 : 0;
    for (let i = 0; i < 2; i++) if (dead[i]) this.emit('death', { p: i });
    this.proj = []; this.zones = []; this.rain = [];
    for (const w of this.w) { w.cast = null; w.chan = null; w.armor = 0; w.stun = 0; w.silence = 0; }
    this.emit('over', { winner: this.winner });
  }

  snapshot() {
    const r = v => Math.round(v * 100) / 100;
    return {
      t: r(this.t), count: r(this.count), over: this.over, winner: this.winner, freeze: r(this.freeze),
      w: this.w.map(w => ({
        x: r(w.x), y: r(w.y), face: r(w.face), hp: r(w.hp), orbs: w.orbs.join(''),
        cd: SPELL_IDS.map(id => r(w.cd[id])),
        cast: w.cast && { s: w.cast.s, t: r(w.cast.t), done: w.cast.done },
        chan: w.chan && { s: w.chan.s, t: r(w.chan.t), len: r(w.chan.len), hit: w.chan.hit },
        armor: r(w.armor), stun: r(w.stun), silence: r(w.silence), slowed: w.slowed, moving: w.moving, walk: r(w.walk),
        hitT: r(w.hitT), deadT: r(w.deadT),
      })),
      proj: this.proj.map(p => ({ id: p.id, k: p.k, o: p.o, a: r(p.a), x: r(p.x), y: r(p.y), age: r(p.age) })),
      zones: this.zones.map(z => ({ id: z.id, k: z.k, o: z.o, a: r(z.a), x: r(z.x), y: r(z.y), t: r(z.t) })),
      pickups: this.pickups.map(h => ({ id: h.id, x: r(h.x), y: r(h.y), life: r(h.life) })),
    };
  }
}

export function segDist(p, x1, y1, x2, y2) {
  const dx = x2 - x1, dy = y2 - y1, l2 = dx * dx + dy * dy;
  const t = l2 ? clamp(((p.x - x1) * dx + (p.y - y1) * dy) / l2, 0, 1) : 0;
  return Math.hypot(p.x - x1 - dx * t, p.y - y1 - dy * t);
}

// snapshot wizards keep orbs as a string and cooldowns as a list
export function cooldownOf(snapWizard, id) { return snapWizard.cd[SPELL_IDS.indexOf(id)]; }
