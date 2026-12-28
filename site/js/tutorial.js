// The guided first lesson, played in the training yard against the dummy. No drawing here: main.js shows view().
import { SPELLS } from './config.js';
import { spellFor, canShatter } from './sim.js';

const ORB_NAMES = { F: 'Fire', I: 'Ice', L: 'Lightning' };
// taught in this order; each says what the spell is for and how to land it
const LESSONS = [
  ['fireball', 'Big, fast and painful. Even a near miss singes. Face the dummy and let fly.'],
  ['deafen', 'A shockwave in front of you. A rival it hits can’t cast for 3 seconds.'],
  ['meteor', 'Three meteors that fall on your rival wherever they stand. No aiming needed.'],
  ['beam', 'Three seconds of laser that pushes your rival back. Steer it by moving.'],
  ['armor', 'Blocks 30% of damage and heals you for 10 seconds.'],
  ['steam', 'A short jet that slows and scalds. Get close and keep facing the dummy.'],
  ['blizzard', 'A storm on your rival’s spot. It slows everyone but only hurts them.'],
  ['zipzap', 'Dash half the arena. Go right through the dummy to shock and paralyse it.'],
  ['thunderclap', 'Lightning on your own spot: huge up close. Stand right beside the dummy.'],
  ['icicles', 'Three icicles in a fan. A hit paralyses for half a second, so follow it up.'],
];

// the next button to press for a combo, given that the oldest orb drops first
export function nextPress(orbs, combo) {
  for (let drop = 0; drop <= orbs.length; drop++) {
    const need = [...combo], keep = orbs.slice(drop);
    if (keep.every(o => { const k = need.indexOf(o); if (k < 0) return false; need.splice(k, 1); return true; })) {
      return need[0] || 'C';
    }
  }
  return combo[0];
}

const comboWords = combo => {
  const count = {};
  for (const o of combo) count[o] = (count[o] || 0) + 1;
  return Object.entries(count).map(([o, n]) => (n > 1 ? n + ' ' : '') + ORB_NAMES[o]).join(' + ');
};

function walkTo(title, x, y, text) {
  return {
    title, text, start: t => { t.marker = { x, y }; }, hint: () => 'move',
    check: (t, sim) => Math.hypot(sim.w[0].x - x, sim.w[0].y - y) < 1.1,
  };
}

function lesson(id, about) {
  const S = SPELLS[id];
  return {
    title: S.name, spell: id,
    text: (w, t, sim) => {
      if (id === 'armor' && sim.w[0].armor > 0) return `You’re armoured! ${w.C} again shatters it, blasting anyone close by.`;
      const how = spellFor(sim.w[0].orbs) === id ? `Ready! Now ${w.cast}.` : `Collect ${comboWords(S.combo)}, then ${w.cast}.`;
      return `${t.missed ? 'That one missed. Try again! ' : ''}${about} ${how}`;
    },
    start: t => { t.marker = null; },
    hint: (t, sim) => (id === 'armor' && sim.w[0].armor > 0 ? (canShatter(sim.w[0]) ? 'C' : null) : nextPress(sim.w[0].orbs, S.combo)),
    check: (t, sim, events) => {
      for (const e of events) {
        if (e.e === 'cast' && e.p === 0) { t.lastCast = e.s; t.castAt = t.time; }
        if (id === 'armor') { if (e.e === 'armorBurst' && e.p === 0) return true; }
        else if (e.e === 'dmg' && e.p === 1 && t.lastCast === id && (e.dot || e.a > 2)) return true;       // more than an orb's own bolt
      }
      if (id !== 'armor' && t.lastCast === id && t.time - t.castAt > SPELLS[id].windup + 3.4) { t.missed = true; t.lastCast = null; }
      return false;
    },
  };
}

const STEPS = [
  walkTo('Walk about', -3, 4.5, w => `${w.move} to walk. Head for the glowing circle.`),
  walkTo('Once more', -4.5, -4, () => 'Now over to this one.'),
  {
    title: 'Take aim', hint: () => 'move',
    text: () => 'Spells fly the way you face, shown by the arrow at your feet. Walk towards the dummy to face it.',
    start: (t, sim) => { t.marker = null; t.facing = 0; t.from = { x: sim.w[0].x, y: sim.w[0].y }; t.began = t.time; },
    check: (t, sim, _, dt) => {
      const [a, b] = sim.w, off = Math.atan2(b.y - a.y, b.x - a.x) - a.face;
      const moved = Math.hypot(a.x - t.from.x, a.y - t.from.y) > 0.5 || t.time - t.began > 4;      // or already facing it, once there was time to read
      t.facing = moved && Math.cos(off) > 0.97 ? t.facing + dt : 0;
      return t.facing > 0.3;
    },
  },
  {
    title: 'Gather orbs', hint: (t, sim) => nextPress(sim.w[0].orbs, 'FFF'),
    text: w => `Three orbs make a spell. Press Fire (${w.F}) three times. While you hold them, Fire orbs shoot little bolts by themselves.`,
    check: (t, sim) => sim.w[0].orbs.join('') === 'FFF',
  },
  lesson(...LESSONS[0]),
  {
    title: 'Mix them up', hint: (t, sim) => nextPress(sim.w[0].orbs, 'FIL'),
    text: w => `Now hold one of each. Ice (${w.I}) slowly heals you and Lightning (${w.L}) speeds you up. A new orb replaces your oldest.`,
    check: (t, sim) => [...sim.w[0].orbs].sort().join('') === 'FIL',
  },
  ...LESSONS.slice(1).map(l => lesson(...l)),
  {
    title: 'One last thing', hint: () => null, button: 'Got it',
    text: () => 'In a real duel each spell needs time to recharge; the row at the top counts it down. Grab hearts to heal. First to zero loses!',
    check: () => false,
  },
];

export class Tutorial {
  constructor(sim, onDone) {
    this.sim = sim;
    this.onDone = onDone;
    this.i = -1;
    this.time = 0;
    this.praise = 0;
    this.next();
  }

  get step() { return STEPS[this.i]; }

  next() {
    this.praise = 0;
    this.i++;
    if (this.i >= STEPS.length) { this.i = STEPS.length - 1; this.marker = null; this.onDone(); return; }
    this.lastCast = null; this.missed = false; this.marker = null;
    this.step.start?.(this, this.sim);
  }

  // events = what happened in this step of the game
  update(dt, events) {
    this.time += dt;
    if (this.praise > 0) {
      this.praise -= dt;
      if (this.praise <= 0) this.next();
      return false;
    }
    if (!this.step.check(this, this.sim, events, dt)) return false;
    this.marker = null;
    this.praise = 1.3;
    return true;                   // just got it right
  }

  // words = how to say each control for the device in use
  view(words) {
    const s = this.step, good = this.praise > 0;
    return {
      n: this.i + 1, total: STEPS.length, title: good ? 'Nicely done!' : s.title, spell: s.spell || null, good,
      text: good ? '' : s.text(words, this, this.sim), hint: good ? null : s.hint(this, this.sim), button: s.button || null,
    };
  }
}
