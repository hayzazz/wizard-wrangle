// Draws what only the wave mode has: the army, its missiles, crystals, and what upgrades do. scene.js calls in here
// when a snapshot has foes. The pictures are loaded when the mode is opened and leave the graphics chip afterwards.
import { FOES, SPELLS, WAVE, ARENA_R } from './config.js';
import { TAU } from './sim.js';

const U = WAVE.up;
const STEP8 = TAU / 8;
const dir8 = a => ((Math.round(a / STEP8) % 8) + 8) % 8;
const GEM_TINT = v => (v >= 5 ? [1, 0.8, 0.25] : v >= 3 ? [0.45, 1, 0.5] : [0.4, 0.78, 1]);
const TOP = { peasant: 2.3, torcher: 2.3, soldier: 2.5, archer: 2.4, knight: 2.8, rider: 3.6, lord: 4.0, king: 4.0, catapult: 3.2, dragon: 4.5 };    // where numbers and bars go
const FIRE = [1, 0.42, 0.1];

export class WaveScene {
  constructor(scene, art) {
    this.s = scene;
    this.sprites = art.meta.sprites;
    this.pages = art.pages.map(img => scene.g.texture(img, scene.lowRes ? 0.5 : 1));
    for (const id in this.sprites) this.sprites[id].pages = this.pages;
  }
  free() { for (const p of this.pages) this.s.g.free(p); }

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
        if (ev.k === 'dragon' || ev.k === 'king') {
          for (let i = 0; i < (ev.k === 'dragon' ? 12 : 6); i++) { const a = i * 2.4, r = 0.4 + i * 0.16; s.spawn('puff', ev.x + Math.cos(a) * r, ev.y + Math.sin(a) * r, 0.4, 0.6 + i * 0.07, { scale: 1.6 }); }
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
        s.spawn('slam', ev.x, ev.y, 0, 0.4, { layer: 'ground', scale: FOES.catapult.blast });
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
      if (z.k === 'rock') s.sprite('meteor_mark', T * 12, 0, z.x, z.y, 0, { scale: FOES.catapult.blast / 2 * (1.25 - 0.25 * Math.min(1, z.t * 4)), alpha: 0.8 + 0.2 * Math.sin(T * 18) });
      if (z.k === 'fire') s.sprite('fire', T * 11 + z.id, 0, z.x, z.y, 0, { alpha: Math.min(1, z.t * 5, (z.dur - z.t) * 2), add: 0.15, scale: 1.0 });
    }
    for (const w of snap.w) if (w.frost && w.hp > 0) s.sprite('rune', 0, 0, w.x, w.y, 0, { scale: w.frost / 2 * (1 + 0.03 * Math.sin(T * 4)), alpha: 0.42, tint: [0.5, 0.85, 1], add: 0.4 });
    for (const f of snap.foes) {
      const k = FOES[f.k].r / 0.6, a = f.s === 'enter' ? Math.min(1, f.t * 2) : 1;
      s.sprite('shadow', 0, 0, f.x, f.y, 0, { scale: k * (f.k === 'dragon' ? 1.05 : 1) * (1 - 0.1 * Math.min(3, f.z)), alpha: 0.45 * a });
      if (f.rally) s.sprite('rune', 0, 0, f.x, f.y, 0, { scale: 0.42, alpha: 0.55, tint: [1, 0.78, 0.25], add: 0.5 });
      if (f.k === 'king' || f.k === 'lord') s.sprite('rune', 0, 0, f.x, f.y, 0, { scale: 0.62, alpha: 0.6, tint: f.k === 'king' ? [1, 0.8, 0.25] : [0.85, 0.5, 1], add: 0.3 });
    }
    for (const g of snap.gems) s.sprite('shadow', 0, 0, g.x, g.y, 0, { scale: 0.3, alpha: 0.35 });
    for (const p of snap.shots) s.sprite('shadow', 0, 0, p.x, p.y, 0, { scale: p.k === 'fire' ? 0.9 : 0.35, alpha: 0.35 });
  }

  // which picture of a foe to show
  pose(f, T) {
    const F = FOES[f.k], walk = Math.floor(f.moving ? f.walk * (F.r > 0.7 ? 1.5 : 2.4) : 0) % (f.k === 'catapult' ? 4 : 6);
    if (f.k === 'dragon') {
      if (['arrive', 'rise', 'swoop', 'land', 'beat'].includes(f.s)) return ['fly', Math.floor(T * (f.s === 'beat' ? 13 : 9)) % 6];
      if (f.s === 'ready') return ['attack', f.t < 0.3 ? 0 : 1];
      if (f.s === 'breath' || f.s === 'spit') return ['attack', 2 + Math.floor(T * 10) % 3];
      return ['walk', Math.floor(f.moving ? f.walk * 1.6 : T * 2) % 6];
    }
    if (f.k === 'rider' || f.k === 'lord') {
      if (f.s === 'ready') return ['attack', f.t < F.windup * 0.45 ? 0 : 1];
      if (f.s === 'charge') return ['attack', 2 + Math.floor(f.walk * 0.9) % 4];
      return ['walk', walk];
    }
    if (f.k === 'king' && f.s === 'windup') return ['attack', Math.min(2, Math.floor(f.t / F.windup * 3))];
    if (f.k === 'king' && f.s === 'strike') return ['attack', f.t < 0.24 ? 3 : 4];
    if (f.k === 'catapult' && f.s === 'windup') return ['attack', 0];
    if (f.k === 'catapult' && f.s === 'strike') return ['attack', f.t < 0.09 ? 1 : f.t < 0.35 ? 2 : f.t < 0.8 ? 3 : 4];
    if (f.s === 'windup') return ['attack', f.t < F.windup * 0.4 ? 0 : 1];
    if (f.s === 'strike') return ['attack', f.t < 0.17 ? 2 : 3];
    return ['walk', walk];
  }

  collect(snap, T) {
    const s = this.s, L = s.list;
    for (const f of snap.foes) {
      const [anim, frame] = this.pose(f, T), name = `${f.k}_${anim}`;
      const alpha = f.s === 'enter' ? Math.min(1, f.t * 2.2) : 1, tint = f.stun ? [1.1, 1.05, 0.6] : f.slow ? [0.62, 0.84, 1.15] : null;
      const shiver = f.s === 'ready' && f.k !== 'dragon' ? Math.sin(T * 60) * 0.04 : 0;
      L.push({ y: f.y + (f.z > 0.6 ? 2 : 0), draw: () => {
        s.sprite(name, frame, dir8(f.face), f.x + shiver, f.y, f.z, { alpha, tint, flash: f.hit ? 0.6 : 0 });
        if (f.stun) s.sprite('paralyze', T * 20 + f.id, 0, f.x, f.y, 0.7 * FOES[f.k].r / 0.45, { scale: 0.75, add: 0.6 });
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
      L.push({ y: p.y, draw: () => (p.k === 'fire' ? s.aimed('fireball', p.age * 15, p.a, p.x, p.y, 1.0, { scale: 1.05, add: 0.25 }) : s.aimed('arrow', 0, p.a, p.x, p.y, 0.95, { scale: 0.95 })) });
    }
    for (const g of snap.gems) L.push({ y: g.y, draw: () => s.sprite('gem', T * 8 + g.id, 0, g.x, g.y, 0.42 + 0.08 * Math.sin(T * 3 + g.id), { tint: GEM_TINT(g.v), scale: g.v >= 5 ? 1.15 : g.v >= 3 ? 1 : 0.85, add: 0.1 }) });
    for (const z of snap.zones) {
      if (z.k !== 'rock') continue;
      const u = Math.min(1, z.t / z.dur), x = z.x0 + (z.x - z.x0) * u, y = z.y0 + (z.y - z.y0) * u;
      L.push({ y: y + 0.3, draw: () => s.sprite('boulder', T * 14, 0, x, y, 1.6 * (1 - u) + 6.5 * 4 * u * (1 - u), { scale: 1.15 }) });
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
      if (f.s === 'ready' && F.charge) strip(f, f.face, F.r + 0.25, Math.min(14, F.charge * 1.0), Math.min(1, f.t / F.windup));
      if (f.s === 'windup' && F.slam) { const k = Math.min(1, f.t / F.windup); wedge(f, F.slam, Math.PI, 0.16 + 0.08 * pulse); wedge(f, F.slam * k, Math.PI, 0.2); }
      if (f.k !== 'dragon') continue;
      if (f.s === 'ready' && f.act === 'breath') wedge(f, F.breath.range + F.r, F.breath.halfAngle + 0.05, 0.18 + 0.1 * pulse);
      if (f.s === 'beat' && f.t < 0.5) wedge(f, F.beat.range + F.r, Math.PI, 0.16 + 0.1 * pulse);
      if (f.s === 'swoop' && f.warn > 0) strip(f, f.face, F.r + 0.2, 27, 1 - f.warn / 0.75);
    }
    c.restore();
    for (const f of snap.foes) {
      if (f.max < 60 || f.hp >= f.max || FOES[f.k].boss || f.hp <= 0) continue;
      const bw = Math.max(20 * dpr, ppu * 1.4), bh = 3 * dpr, x = s.sx(f.x) - bw / 2, y = s.sy(f.y, TOP[f.k]);
      c.fillStyle = 'rgba(12,8,22,.75)'; c.fillRect(x - dpr, y - dpr, bw + 2 * dpr, bh + 2 * dpr);
      c.fillStyle = '#ff8a5a'; c.fillRect(x, y, bw * f.hp / f.max, bh);
    }
  }
}
