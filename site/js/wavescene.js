// Draws what only the wave mode has: the army, its missiles, crystals, and what upgrades do. scene.js calls in here
// when a snapshot has foes. The pictures are loaded when the mode is opened.
// Only the faction being fought is on the graphics chip: the next one goes up during the pause between waves, a page a frame.
import { FOES, SPELLS, WAVE, ARENA_R } from './config.js';
import { TAU } from './sim.js';

const U = WAVE.up;
const facing = (a, n) => ((Math.round(a / TAU * n) % n) + n) % n;      // the nearest of n drawn angles
const look = k => FOES[k].look || k;
const GEM_TINT = v => (v >= 5 ? [1, 0.8, 0.25] : v >= 3 ? [0.45, 1, 0.5] : [0.4, 0.78, 1]);
const TOP = { goblin: 2.0, gobarcher: 2.1, hatchling: 1.7, orc: 3.0, orcarcher: 3.1, knight: 2.8, rider: 3.6, drake: 2.4, wyvern: 3.4 };     // where bars go (2.4 = everybody else)

export class WaveScene {
  constructor(scene, art) {
    this.s = scene;
    this.sprites = art.meta.sprites;
    this.art = art;
    this.pages = art.pages.map(() => null);
    this.setOf = [];
    for (const [name, list] of Object.entries(art.meta.sets)) for (const p of list) this.setOf[p] = name;
    for (const id in this.sprites) this.sprites[id].pages = this.pages;
  }
  free() { this.pages.forEach((p, i) => { this.s.g.free(p); this.pages[i] = null; }); }

  loaded(set) { return this.art.meta.sets[set].every(p => this.art.pages[p]); }       // downloaded, that is
  upload(p) { if (!this.pages[p] && this.art.pages[p]) { this.pages[p] = this.s.g.texture(this.art.pages[p], this.s.lowRes ? 0.5 : 1); return true; } return false; }

  prepare(snap) {
    this.snap = snap;
    const now = new Set(['fx']);                          // needed for this very frame
    for (const f of snap.foes) now.add(this.setOf[this.sprites[look(f.k) + '_walk'].f[0]]);
    if (snap.wave.rest <= 0) now.add(snap.wave.set);
    let went = false;
    this.setOf.forEach((set, p) => {
      if (now.has(set)) this.upload(p);
      else if (set === snap.wave.set) { if (!went) went = this.upload(p); }
      else if (this.pages[p]) { this.s.g.free(this.pages[p]); this.pages[p] = null; }
    });
  }

  event(ev) {
    const s = this.s;
    switch (ev.e) {
      case 'foeHit':
        if (s.numbers.length < 26 || ev.big) s.number({ x: ev.x, y: ev.y }, ev.a + (ev.big ? '!' : ''), ev.big ? '#ffd23a' : ev.dot ? '#e6dcff' : '#ffffff', ev.big ? 1.2 : ev.a >= 30 ? 1.05 : 0.78, 1.7 + ev.h * 1.6);
        if (!ev.dot && s.fx.length < 90) s.spawn('spark', ev.x, ev.y, 0.9, 0.18, { scale: ev.big ? 1.1 : 0.55, add: 0.4 });
        break;
      case 'foeDie': {
        const k = FOES[ev.k].r / 0.45;
        s.spawn('puff', ev.x, ev.y, ev.z || 0, 0.5, { scale: Math.min(2.6, 0.75 * k) });
        if (FOES[ev.k].boss) {
          for (let i = 0; i < (ev.k === 'dragon' ? 12 : 8); i++) { const a = i * 2.4, r = 0.4 + i * 0.16; s.spawn('puff', ev.x + Math.cos(a) * r, ev.y + Math.sin(a) * r, 0.4, 0.6 + i * 0.07, { scale: 1.6 }); }
          s.shake = 0.8;
        }
        break;
      }
      case 'block': s.spawn('spark', ev.x, ev.y, 1.0, 0.16, { scale: 0.5, add: 0.6, tint: [0.75, 0.85, 1] }); break;
      case 'slam': s.spawn('slam', ev.x, ev.y, 0, 0.5, { layer: 'ground', scale: ev.r }); s.shake = Math.max(s.shake, 0.5); break;
      case 'summon': s.spawn('rune', ev.x, ev.y, 0, 0.6, { layer: 'ground', still: true, fadeAll: true, scale: 1.4, add: 0.6, tint: [1, 0.8, 0.3] }); break;
      case 'charge': s.spawn('puff', ev.x, ev.y, 0, 0.4, { scale: 0.8 }); break;
      case 'rockHit':
        s.spawn('puff', ev.x, ev.y, 0.1, 0.5, { scale: 1.5 });
        s.spawn('slam', ev.x, ev.y, 0, 0.4, { layer: 'ground', scale: ev.r });
        if (ev.kind === 'bomb') s.spawn('explosion', ev.x, ev.y, 0.6, 0.6, { add: 0.15, scale: 0.75 });
        s.spawn('crater', ev.x, ev.y, 0, 3.5, { layer: 'ground', still: true, fade: 2, scale: 0.7 });
        s.shake = Math.max(s.shake, 0.45); break;
      case 'nova': s.spawn('nova', ev.x, ev.y, 0.1, 0.38, { layer: 'ground', scale: ev.r, add: 0.5 }); break;
      case 'zap': this.line('zip_seg', ev.x1, ev.y1, ev.a, Math.hypot(ev.x2 - ev.x1, ev.y2 - ev.y1), 0.2, { scale: 0.55, step: 0.88 }); break;
      case 'laser': this.line('beam_seg', ev.x, ev.y, ev.a, ev.len, 0.34, { tint: [1, 0.45, 0.95], step: 1.6 }); break;
      case 'phoenix':
        s.spawn('explosion', ev.x, ev.y, 1, 0.8, { add: 0.4, scale: 1.8 });
        s.spawn('nova', ev.x, ev.y, 0.1, 0.5, { layer: 'ground', scale: 4.5, add: 0.6, tint: [1, 0.7, 0.3] });
        s.flash = 0.4; s.shake = 0.7; break;
      case 'level': { const w = this.snap.w[ev.p]; s.spawn('nova', w.x, w.y, 0.1, 0.5, { layer: 'ground', scale: 1.8, add: 0.6, tint: [1, 0.9, 0.5] }); break; }
      case 'echo': { const w = this.snap.w[ev.p]; s.number(w, 'Echo!', '#8ff5f5', 1); break; }
    }
  }

  line(sprite, x, y, a, len, dur, { step, ...opts }) {
    for (let d = step / 2 + 0.6; d < len; d += step) this.s.spawn(sprite, x + Math.cos(a) * d, y + Math.sin(a) * d, 1.0, dur, { angle: a, offset: Math.floor(d * 3), add: 0.5, fadeAll: true, rate: 24, ...opts });
  }

  ground(snap, T) {
    const s = this.s;
    for (const z of snap.zones) {
      if (z.k === 'rock') s.sprite('meteor_mark', T * 12, 0, z.x, z.y, 0, { scale: z.blast / 2 * (1.25 - 0.25 * Math.min(1, z.t * 4)), alpha: 0.8 + 0.2 * Math.sin(T * 18) });
      if (z.k === 'fire') s.sprite('fire', T * 11 + z.id, 0, z.x, z.y, 0, { alpha: Math.min(1, z.t * 5, (z.dur - z.t) * 2), add: 0.15, scale: 1.0 });
    }
    for (const w of snap.w) if (w.frost && w.hp > 0) s.sprite('rune', 0, 0, w.x, w.y, 0, { scale: w.frost / 2 * (1 + 0.03 * Math.sin(T * 4)), alpha: 0.42, tint: [0.5, 0.85, 1], add: 0.4 });
    for (const f of snap.foes) {
      const k = FOES[f.k].r / 0.6, a = f.s === 'enter' ? Math.min(1, f.t * 2) : 1;
      s.sprite('shadow', 0, 0, f.x, f.y, 0, { scale: k * (1 - 0.1 * Math.min(3, f.z)), alpha: 0.45 * a });
      if (FOES[f.k].boss && f.k !== 'dragon' && f.z < 0.6) s.sprite('rune', 0, 0, f.x, f.y, 0, { scale: k * 0.42, alpha: 0.6, tint: [1, 0.7, 0.25], add: 0.3 });
    }
    for (const g of snap.gems) s.sprite('shadow', 0, 0, g.x, g.y, 0, { scale: 0.3, alpha: 0.35 });
    for (const p of snap.shots) s.sprite('shadow', 0, 0, p.x, p.y, 0, { scale: p.k === 'axe' ? 1.2 : p.k === 'fire' ? 0.9 : 0.35, alpha: 0.35 });
  }

  // which picture of a foe to show
  pose(f, T) {
    const F = FOES[f.k], walk = Math.floor(f.moving ? f.walk * (F.r > 0.7 ? 1.5 : 2.4) : 0) % 6;
    if (f.k === 'dragon') {
      if (['arrive', 'rise', 'swoop', 'land', 'beat'].includes(f.s)) return ['fly', Math.floor(T * (f.s === 'beat' ? 13 : 9)) % 6];
      if (f.s === 'ready') return ['attack', f.t < 0.3 ? 0 : 1];
      if (f.s === 'breath' || f.s === 'spit') return ['attack', 2 + Math.floor(T * 10) % 3];
      return ['walk', Math.floor(f.moving ? f.walk * 1.6 : T * 2) % 6];
    }
    if (f.k === 'wyvern' && f.s !== 'windup' && f.s !== 'strike') return ['walk', Math.floor(T * 10 + f.id) % 6];
    if (F.rush && f.s === 'ready') return f.k === 'warlord' ? ['rush', 0] : ['attack', f.t < F.rush.ready * 0.45 ? 0 : 1];
    if (F.rush && f.s === 'charge') return f.k === 'warlord' ? ['rush', Math.floor(f.walk * 0.9) % 4] : f.k === 'drake' ? ['attack', 2] : ['attack', 2 + Math.floor(f.walk * 0.9) % 4];
    if (F.boss && f.s !== 'walk' && f.s !== 'enter') {
      const up = f.s === 'windup', u = up ? f.t / F[f.act].ready : 0;
      switch (f.act) {
        case 'leap': return ['leap', up ? 0 : f.s === 'air' ? 1 : f.t < 0.3 ? 2 : 3];
        case 'lob': case 'axe': return ['throw', up ? (u < 0.45 ? 0 : 1) : f.t < 0.2 ? 2 : 3];
        case 'slam': return ['attack', up ? Math.min(2, Math.floor(u * 3)) : f.t < 0.24 ? 3 : 4];
        default: return F.mounted ? ['order', up && u < 0.3 ? 0 : 1] : ['attack', up ? 1 + Math.floor(T * 6) % 2 : 0];      // calls for help
      }
    }
    if (f.s === 'windup') return ['attack', f.t < F.windup * 0.4 ? 0 : 1];
    if (f.s === 'strike') return ['attack', f.t < 0.17 ? 2 : 3];
    return ['walk', walk];
  }

  collect(snap, T) {
    const s = this.s, L = s.list;
    for (const f of snap.foes) {
      const [anim, frame] = this.pose(f, T), name = `${look(f.k)}_${anim}`, F = FOES[f.k];
      const alpha = f.s === 'enter' ? Math.min(1, f.t * 2.2) : 1, tint = f.stun ? [1.1, 1.05, 0.6] : f.slow ? [0.62, 0.84, 1.15] : F.tint || null, z = F.fly ? f.z + 0.12 * Math.sin(T * 3 + f.id) : f.z;
      const shiver = f.s === 'ready' && f.k !== 'dragon' ? Math.sin(T * 60) * 0.04 : 0;
      L.push({ y: f.y + (f.z > 0.6 ? 2 : 0), draw: () => {
        s.sprite(name, frame, facing(f.face, s.find(name).dirs), f.x + shiver, f.y, z, { alpha, tint, scale: F.size || 1, flash: f.hit ? 0.6 : 0 });
        if (f.stun) s.sprite('paralyze', T * 20 + f.id, 0, f.x, f.y, z + 0.7 * F.r / 0.45, { scale: 0.75, add: 0.6 });
      } });
      if (f.k === 'dragon' && f.s === 'breath' && f.len > 0) {
        const a = f.face, ux = Math.cos(a), uy = Math.sin(a), out = 1.7, k = (f.len - out) / SPELLS.steam.range;
        L.push({ y: f.y + (uy > -0.3 ? uy * 3 + 0.4 : -0.6), draw: () => {
          s.aimed('steam', T * 17, a, f.x + ux * out, f.y + uy * out, 1.35, { scale: k * 1.22, tint: [1, 0.25, 0.04], alpha: 0.95 });
          s.aimed('steam', T * 21 + 2, a, f.x + ux * out, f.y + uy * out, 1.35, { scale: k * 1.02, tint: [1, 0.72, 0.18], alpha: 0.85, add: 0.75 });
        } });
      }
    }
    for (const p of snap.shots) {
      const big = p.k === 'fire' || p.k === 'ember';
      L.push({ y: p.y, draw: () => (big ? s.aimed('fireball', p.age * 15, p.a, p.x, p.y, 1.0, { scale: p.k === 'fire' ? 1.05 : 0.62, add: 0.25 })
        : p.k === 'arrow' ? s.aimed('arrow', 0, p.a, p.x, p.y, 0.95, { scale: 0.95 })
          : s.sprite(p.k === 'axe' ? 'axe' : 'boulder', p.age * (p.k === 'axe' ? 26 : 14), 0, p.x, p.y, 1.0, { scale: p.k === 'axe' ? 1.25 : 0.5 })) });
    }
    for (const g of snap.gems) L.push({ y: g.y, draw: () => s.sprite('gem', T * 8 + g.id, 0, g.x, g.y, 0.42 + 0.08 * Math.sin(T * 3 + g.id), { tint: GEM_TINT(g.v), scale: g.v >= 5 ? 1.15 : g.v >= 3 ? 1 : 0.85, add: 0.1 }) });
    for (const z of snap.zones) {
      if (z.k !== 'rock') continue;
      const u = Math.min(1, z.t / z.dur), x = z.x0 + (z.x - z.x0) * u, y = z.y0 + (z.y - z.y0) * u;
      L.push({ y: y + 0.3, draw: () => s.sprite(z.kind, T * 14, 0, x, y, 2.4 * (1 - u) + 5 * 4 * u * (1 - u), { scale: 1.1 }) });
    }
    for (const w of snap.w) for (let k = 0; k < (w.hp > 0 ? w.stars : 0); k++) {
      const a = w.spin + k * TAU / w.stars, x = w.x + Math.cos(a) * U.stars.r, y = w.y + Math.sin(a) * U.stars.r;
      L.push({ y, draw: () => s.sprite('orbstar', T * 10 + k, 0, x, y, 0.8, { add: 0.15 }) });
    }
  }

  // on the flat canvas: where the next blow will land, and health of the bigger foes
  overlay(c, snap) {
    const s = this.s, ppu = s.view.ppu, dpr = s.dpr;
    const at = (x, y) => [s.sx(x), s.sy(y)], pulse = 0.5 + 0.5 * Math.sin(s.time * 16);
    c.save();
    c.lineJoin = 'round';
    const strip = (f, a, w, len, k) => {                 // k = how far the warning has filled up
      const ux = Math.cos(a), uy = Math.sin(a), px = -uy * w, py = ux * w;
      for (const [l, alpha] of [[len, 0.16 + 0.08 * pulse], [len * k, 0.24]]) {
        c.beginPath();
        c.moveTo(...at(f.x + px, f.y + py)); c.lineTo(...at(f.x + ux * l + px, f.y + uy * l + py)); c.lineTo(...at(f.x + ux * l - px, f.y + uy * l - py)); c.lineTo(...at(f.x - px, f.y - py)); c.closePath();
        c.globalAlpha = alpha; c.fillStyle = '#ff4a3a'; c.fill();
      }
    };
    const wedge = (f, r, h, alpha) => {
      c.beginPath();
      if (h < 3) c.moveTo(...at(f.x, f.y));
      for (let k = 0; k <= 24; k++) { const a = f.face - h + h * k / 12; c.lineTo(...at(f.x + Math.cos(a) * r, f.y + Math.sin(a) * r)); }
      c.closePath(); c.fillStyle = '#ff4a3a'; c.globalAlpha = alpha; c.fill();
    };
    for (const f of snap.foes) {
      const F = FOES[f.k];
      if (f.s === 'ready' && F.rush) strip(f, f.face, F.r + 0.25, Math.min(14, F.rush.speed * F.rush.time), Math.min(1, f.t / F.rush.ready));
      if (F.aim && f.s === 'windup') strip(f, f.face, 0.16, 14, Math.min(1, f.t / F.windup));
      if (F.moves && (f.s === 'windup' || f.s === 'air')) {
        const M = F[f.act], k = f.s === 'air' ? 1 : Math.min(1, f.t / M.ready);
        if (f.act === 'slam') { wedge(f, M.r, Math.PI, 0.16 + 0.08 * pulse); wedge(f, M.r * k, Math.PI, 0.2); }
        if (f.act === 'leap' && f.tx !== undefined) { const at = { x: f.tx, y: f.ty, face: 0 }; wedge(at, M.r, Math.PI, 0.16 + 0.08 * pulse); wedge(at, M.r * (f.s === 'air' ? Math.min(1, f.t / M.time) : 0), Math.PI, 0.2); }
        if (f.act === 'axe') strip(f, f.face, 0.8, M.v * M.out + 1, k);
        if (f.lanes) for (const x of f.lanes) { const y = Math.sqrt(Math.max(0, ARENA_R * ARENA_R - x * x)); strip({ x, y: -y }, Math.PI / 2, 0.32, 2 * y, k); }
      }
      if (f.k !== 'dragon') continue;
      if (f.s === 'ready' && f.act === 'breath') wedge(f, F.breath.range + F.r, F.breath.halfAngle + 0.05, 0.18 + 0.1 * pulse);
      if (f.s === 'beat' && f.t < 0.5) wedge(f, F.beat.range + F.r, Math.PI, 0.16 + 0.1 * pulse);
      if (f.s === 'swoop' && f.warn > 0) strip(f, f.face, F.r + 0.2, 27, 1 - f.warn / 0.75);
    }
    c.restore();
    for (const f of snap.foes) {
      if (f.max < 60 || f.hp >= f.max || FOES[f.k].boss || f.hp <= 0) continue;
      const bw = Math.max(20 * dpr, ppu * 1.4), bh = 3 * dpr, x = s.sx(f.x) - bw / 2, y = s.sy(f.y, TOP[f.k] || 2.4);
      c.fillStyle = 'rgba(12,8,22,.75)'; c.fillRect(x - dpr, y - dpr, bw + 2 * dpr, bh + 2 * dpr);
      c.fillStyle = '#ff8a5a'; c.fillRect(x, y, bw * f.hp / f.max, bh);
    }
  }
}
