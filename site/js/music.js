// A looping theme for each arena, written as notes and turned into sound by the browser, so there is nothing to download.
// Each theme is rendered once into a buffer and then simply repeated, which costs a phone almost nothing while playing.

// Tunes: 'note/length' in sixteenths, '-' is a rest, '|' only marks the bars. Chords: one list of notes per bar.
export const THEMES = {
  // floating and wide: bell arpeggios, long pads and a gliding theremin
  space: {
    bpm: 104, bar: 16,
    chords: 'E3 B3 E4 G4|C3 G3 E4 B4|G3 D4 G4 B4|D3 A3 F#4 A4|E3 B3 E4 G4|C3 G3 E4 B4|A3 E4 G4 C5|B3 D4 F#4 B4'
      + '|C3 G3 E4 B4|D3 A3 F#4 A4|B3 D4 F#4 B4|E3 B3 E4 G4|C3 G3 E4 B4|D3 A3 F#4 A4|B2 F#3 A3 D#4|B2 F#3 A3 D#4',
    tune: 'B4/8 E5/4 F#5/4 | G5/12 F#5/2 E5/2 | D5/8 B4/4 D5/4 | A4/16 | B4/8 E5/4 F#5/4 | G5/8 B5/8 | A5/6 G5/2 E5/4 C5/4 | D5/8 F#5/8'
      + '| E5/6 G5/2 B5/8 | A5/6 F#5/2 D5/8 | F#5/6 D5/2 B4/8 | E5/16 | C5/4 E5/4 G5/4 B5/4 | A5/12 G5/2 F#5/2 | F#5/8 D#5/8 | B4/16',
    play(k, T) {
      T.melody((n, t, d) => k.theremin(n, t, d, 0.17));
      T.bars((c, b) => {
        k.pad(c, T.at(b), T.len(16), 0.045);
        const up = [0, 1, 2, 3, 2, 1, 2, 3];
        for (let i = 0; i < 16; i++) k.bell(c[up[(i + (b % 2) * 2) % 8]] + 12, T.at(b, i), 0.5, i % 4 ? 0.035 : 0.06, (i % 3 - 1) * 0.6);
        for (const i of [0, 6, 8, 14]) k.bass(c[0] - 12, T.at(b, i), T.len(i % 8 ? 2 : 5), 0.26);
        k.kick(T.at(b, 0), 0.32); k.kick(T.at(b, 8), 0.26);
        for (const i of [4, 12]) k.brush(T.at(b, i), 0.07);
        for (let i = 2; i < 16; i += 4) k.hat(T.at(b, i), 0.03);
      });
    },
  },

  // a battle at the edge of the pit: war drums, a growling riff and brass in a hot, eastern-sounding scale
  lava: {
    bpm: 144, bar: 16,
    chords: 'D3 A3 D4 F#4|D3 A3 D4 F#4|Eb3 G3 Bb3 Eb4|D3 A3 D4 F#4|D3 A3 D4 F#4|D3 A3 D4 F#4|C3 G3 C4 Eb4|D3 A3 D4 F#4'
      + '|G3 Bb3 D4 G4|G3 Bb3 D4 G4|Eb3 G3 Bb3 Eb4|D3 A3 D4 F#4|G3 Bb3 D4 G4|Eb3 G3 Bb3 Eb4|A2 E3 A3 C#4|D3 A3 D4 F#4',
    tune: 'D4/4 Eb4/2 F#4/2 G4/4 F#4/4 | A4/12 G4/2 F#4/2 | G4/4 Bb4/4 A4/4 G4/4 | F#4/14 -/2 | D4/4 Eb4/2 F#4/2 G4/4 F#4/4 | A4/6 Bb4/2 A4/8 | C5/4 Bb4/4 G4/4 Eb4/4 | D4/14 -/2'
      + '| D5/6 C5/2 Bb4/8 | G4/4 A4/4 Bb4/4 D5/4 | Eb5/6 D5/2 Bb4/8 | A4/8 F#4/8 | D5/6 C5/2 Bb4/8 | Eb5/4 D5/4 Bb4/4 G4/4 | A4/4 A4/4 C#5/4 E5/4 | D5/12 -/4',
    play(k, T) {
      T.melody((n, t, d) => { k.brass(n, t, d * 0.92, 0.15); k.brass(n - 12, t, d * 0.92, 0.08); });
      T.bars((c, b) => {
        const low = c[0] > 45 + 7 ? c[0] - 24 : c[0] - 12;
        for (const i of [0, 3, 4, 6, 8, 11, 12]) k.growl(low, T.at(b, i), T.len(1.6), i % 8 ? 0.15 : 0.2);
        k.growl(low + (b % 4 === 3 ? 7 : 1), T.at(b, 14), T.len(1.6), 0.15);              // the half-step that gives it its bite
        for (const i of [0, 3, 6, 8, 11]) k.drum(i % 8 ? 92 : 68, T.at(b, i), i % 8 ? 0.24 : 0.42, i % 8 ? 0.3 : 0);
        const fill = b % 4 === 3 ? [12, 13, 14, 15] : [12, 14];
        fill.forEach((i, n) => k.drum(150 - n * 18, T.at(b, i), 0.26, -0.4 + n * 0.25));
        for (const i of [4, 12]) k.snare(T.at(b, i), 0.17);
        for (let i = 0; i < 16; i += 2) k.hat(T.at(b, i), i % 4 ? 0.05 : 0.03);
        if (b >= 8) for (const i of [0, 6, 12]) k.stab(c.slice(1), T.at(b, i), T.len(1.5), 0.05);
        if (b % 8 === 0) k.crash(T.at(b), 0.16);
      });
    },
  },

  // a crooked waltz for something green: pipe organ, plucked strings, drips and slurps
  dungeon: {
    bpm: 160, bar: 12,
    chords: 'C3 G3 C4 Eb4|C3 G3 C4 Eb4|G2 F3 B3 D4|C3 G3 C4 Eb4|F3 Ab3 C4 F4|C3 G3 C4 Eb4|Ab2 Eb3 Ab3 C4|G2 F3 B3 D4'
      + '|C3 G3 C4 Eb4|C3 G3 C4 Eb4|Db3 Ab3 Db4 F4|G2 F3 B3 D4|Ab2 Eb3 Ab3 C4|F3 Ab3 C4 F4|G2 F3 B3 D4|C3 G3 C4 Eb4',
    tune: 'G4/8 C5/4 | Eb5/8 D5/4 | F5/4 D5/4 B4/4 | C5/12 | Ab5/8 F5/4 | G5/8 Eb5/4 | C5/4 Eb5/4 Ab4/4 | G4/12'
      + '| C5/4 B4/4 C5/4 | Eb5/8 C5/4 | F5/4 Db5/4 Ab4/4 | G4/4 B4/4 D5/4 | Eb5/8 C5/4 | Ab4/4 C5/4 F5/4 | D5/4 B4/4 G4/4 | C5/12',
    times: 2,                                                        // the second time round a harpsichord runs underneath
    play(k, T) {
      T.melody((n, t, d, again) => { k.organ(n, t, d * 0.95, again ? 0.085 : 0.1); if (again) k.box(n + 12, t, 0.6, 0.05); });
      T.bars((c, b) => {
        const again = b >= 16;
        k.bass(c[0] - (c[0] > 45 ? 12 : 0), T.at(b), T.len(3), 0.3);
        k.kick(T.at(b), 0.22);
        for (const i of [4, 8]) { for (const n of c.slice(1)) k.pluck(n, T.at(b, i), 0.22, 0.05, 0.3); k.brush(T.at(b, i), 0.05); }
        k.organ(c[0], T.at(b), T.len(11), 0.035);
        if (again) [0, 1, 2, 3, 2, 1].forEach((n, i) => k.pluck(c[n] + 12, T.at(b, i * 2), 0.3, 0.055, -0.4));
        if (b % 2) k.drip(T.at(b, [2, 7, 10, 5][(b >> 1) % 4]), 0.07, b % 4 === 1 ? 0.7 : -0.7);
        if (b % 4 === 3) k.slurp(T.at(b, 6), 0.1);
      });
    },
  },

  // the castle under siege: a march for brass and flute over lute, field drums and a walking bass
  castle: {
    bpm: 132, bar: 16,
    chords: 'D3 A3 D4 F4|C3 G3 C4 E4|D3 A3 D4 F4|A2 E3 A3 C4|D3 A3 D4 F4|G3 B3 D4 G4|C3 G3 C4 E4|D3 A3 D4 F4'
      + '|F3 A3 C4 F4|C3 G3 C4 E4|G3 B3 D4 G4|D3 A3 D4 F4|F3 A3 C4 F4|C3 G3 C4 E4|A2 E3 A3 C#4|D3 A3 D4 F4',
    tune: 'D4/4 F4/2 G4/2 A4/6 G4/2 | G4/4 E4/4 C4/4 E4/4 | F4/4 E4/2 D4/2 A4/8 | E4/12 -/4 | D4/4 F4/2 G4/2 A4/6 B4/2 | B4/4 D5/4 B4/4 G4/4 | C5/4 B4/2 A4/2 G4/4 E4/4 | D4/14 -/2'
      + '| C5/6 A4/2 C5/4 F5/4 | E5/6 D5/2 C5/8 | D5/6 B4/2 D5/4 G5/4 | F5/4 E5/4 D5/8 | C5/6 A4/2 C5/4 F5/4 | G5/4 E5/4 C5/4 E5/4 | E5/4 D5/4 C#5/4 A4/4 | D5/12 -/4',
    times: 2,                                                        // the second time round a flute doubles the brass
    play(k, T) {
      T.melody((n, t, d, again) => { k.brass(n, t, d * 0.9, 0.13); if (again) k.flute(n + 12, t, d * 0.9, 0.07); });
      T.bars((c, b) => {
        const low = c[0] - (c[0] > 47 ? 12 : 0), fifth = low + 7;
        for (const [i, n] of [[0, low], [4, fifth], [8, low], [12, fifth]]) k.bass(n, T.at(b, i), T.len(3), 0.28);
        for (const i of [2, 6, 10, 14]) c.slice(1).forEach((n, j) => k.pluck(n + 12, T.at(b, i) + j * 0.01, 0.25, 0.04, -0.35));
        k.drum(74, T.at(b, 0), 0.34); k.drum(74, T.at(b, 8), 0.28);
        for (const i of [4, 12]) k.snare(T.at(b, i), 0.13);
        for (const i of b % 4 === 3 ? [6, 7, 10, 11, 13, 14, 15] : [6, 7, 14, 15]) k.snare(T.at(b, i), 0.05);      // the roll of the field drum
        if (b % 16 >= 8) k.stab(c.slice(1), T.at(b, 0), T.len(3), 0.035);
        if (b % 8 === 0) k.crash(T.at(b), 0.12);
      });
    },
  },

  // a sunny morning at the practice ring: flute, lute, claps and a bouncing bass
  training: {
    bpm: 118, bar: 16,
    chords: 'G3 B3 D4 G4|C3 G3 C4 E4|G3 B3 D4 G4|D3 A3 D4 F#4|G3 B3 D4 G4|C3 G3 C4 E4|D3 A3 D4 F#4|G3 B3 D4 G4'
      + '|E3 B3 E4 G4|C3 G3 C4 E4|G3 B3 D4 G4|D3 A3 D4 F#4|C3 G3 C4 E4|G3 B3 D4 G4|D3 A3 D4 F#4|G3 B3 D4 G4',
    tune: 'D5/4 B4/2 D5/2 G5/4 D5/4 | E5/4 C5/2 E5/2 G5/4 E5/4 | D5/4 B4/2 C5/2 D5/4 B4/4 | A4/12 -/4 | D5/4 B4/2 D5/2 G5/4 D5/4 | E5/4 G5/2 E5/2 C5/8 | D5/4 C5/2 B4/2 A4/4 F#4/4 | G4/12 -/4'
      + '| B4/6 C5/2 B4/4 G4/4 | C5/6 D5/2 E5/8 | D5/6 E5/2 D5/4 B4/4 | A4/8 F#4/8 | E5/4 E5/2 F#5/2 G5/4 E5/4 | D5/4 B4/2 G4/2 B4/4 D5/4 | C5/2 B4/2 A4/4 D5/4 F#4/4 | G4/12 -/4',
    play(k, T) {
      T.melody((n, t, d) => k.flute(n, t, d * 0.9, 0.17));
      T.bars((c, b) => {
        k.bass(c[0] - 12, T.at(b, 0), T.len(3), 0.3); k.bass((c[1] > 50 ? c[1] - 12 : c[1]) - (c[1] - 12 > 50 ? 12 : 0), T.at(b, 8), T.len(3), 0.24);
        for (const i of [4, 12]) { c.forEach((n, j) => k.pluck(n, T.at(b, i) + j * 0.012, 0.35, 0.065, -0.35)); k.clap(T.at(b, i), 0.09); }
        [6, 7, 14, 15].forEach((i, j) => k.pluck(c[[2, 3, 3, 2][j]] + 12, T.at(b, i), 0.25, 0.045, 0.4));
        k.kick(T.at(b, 0), 0.26); k.kick(T.at(b, 8), 0.22);
        for (let i = 2; i < 16; i += 4) k.hat(T.at(b, i), 0.045);
      });
    },
  },
};

const STEPS = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
export function noteNumber(name) {                     // 'C4' -> 60
  const m = /^([A-G])([#b]?)(\d)$/.exec(name);
  if (!m) throw new Error('Bad note ' + name);
  return STEPS[m[1]] + (m[2] === '#' ? 1 : m[2] === 'b' ? -1 : 0) + 12 * (Number(m[3]) + 1);
}
export const readTune = text => text.split('|').map(bar => bar.trim().split(/\s+/).map(s => {
  const [n, len] = s.split('/');
  return { note: n === '-' ? null : noteNumber(n), len: Number(len) };
}));
export const readChords = text => text.split('|').map(c => c.trim().split(/\s+/).map(noteNumber));

const hz = n => 440 * 2 ** ((n - 69) / 12);

const seeded = seed => () => { seed = (seed * 16807) % 2147483647; return seed / 2147483647; };

// The band. Every instrument is given a time, so a whole bar is laid out at once. What it plays leaves on three stereo
// channels: dry, on its way to the hall, and on its way to the echo.
class Band {
  constructor(ac, noise, curve, random) {
    Object.assign(this, { ac, noise, curve, random });
    const merge = ac.createChannelMerger(6);
    merge.connect(ac.destination);
    [this.dry, this.wet, this.echo] = [0, 2, 4].map(c => {
      const bus = ac.createGain(), split = ac.createChannelSplitter(2);
      bus.channelCount = 2; bus.channelCountMode = 'explicit';
      bus.connect(split); split.connect(merge, 0, c); split.connect(merge, 1, c + 1);
      return bus;
    });
  }

  // how loud each instrument sits in the mix; the tunes (theremin, flute, brass, organ) are the reference
  static MIX = { bell: 2.5, pluck: 2.4, pad: 1.7, bass: 0.72, hat: 3, clap: 2.4, brush: 2, snare: 2, stab: 1.6, crash: 1.5, drip: 1.6, slurp: 1.4 };

  // a volume shape that ends in the mix: quick or slow start, then hold, then fade out
  out(t, dur, gain, { attack = 0.008, release = 0.08, fall = 1, pan = 0, wet = 0.2, echo = 0 } = {}) {
    const { ac } = this, g = ac.createGain(), p = ac.createStereoPanner ? ac.createStereoPanner() : ac.createGain();
    if (p.pan) p.pan.value = pan;
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(gain, t + attack);
    if (fall < 1) g.gain.exponentialRampToValueAtTime(Math.max(0.0001, gain * fall), t + Math.max(dur, attack + 0.01));
    else g.gain.setValueAtTime(gain, t + Math.max(attack, dur));
    g.gain.linearRampToValueAtTime(0, t + Math.max(dur, attack + 0.01) + release);
    g.connect(p); p.connect(this.dry);
    for (const [bus, k] of [[this.wet, wet], [this.echo, echo]]) if (k) { const s = ac.createGain(); s.gain.value = k; p.connect(s); s.connect(bus); }
    return g;
  }

  osc(type, f, t, end, to, gain = 1, detune = 0) {
    const o = this.ac.createOscillator(); o.type = type; o.frequency.setValueAtTime(f, t); o.detune.value = detune;
    let head = o;
    if (gain !== 1) { head = this.ac.createGain(); head.gain.value = gain; o.connect(head); }
    head.connect(to); o.start(t); o.stop(end);
    return o;
  }

  filter(type, f, to, q = 0.7) {
    const b = this.ac.createBiquadFilter(); b.type = type; b.frequency.value = f; b.Q.value = q; b.connect(to);
    return b;
  }

  hiss(t, dur, type, f, gain, opts = {}, q = 0.8) {
    const s = this.ac.createBufferSource(); s.buffer = this.noise; s.loop = true;
    s.connect(this.filter(type, f, this.out(t, dur, gain, { attack: 0.002, release: 0.02, fall: 0.01, wet: 0.12, ...opts }), q));
    s.start(t, this.random()); s.stop(t + dur + 0.05);
  }

  wobble(o, t, end, depth, rate = 5.5) {               // vibrato that arrives after the note has begun
    const l = this.ac.createOscillator(), g = this.ac.createGain(); l.frequency.value = rate;
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(depth, t + 0.35);
    l.connect(g); g.connect(o.detune); l.start(t); l.stop(end);
  }

  theremin(n, t, d, v) {
    const g = this.out(t, d - 0.06, v, { attack: 0.07, release: 0.12, wet: 0.5, echo: 0.35 }), end = t + d + 0.2, f = hz(n);
    for (const [type, k] of [['sine', 1], ['triangle', 0.35]]) {
      const o = this.osc(type, f, t, end, g, k);
      const from = this.last && this.last.t > t - 0.1 ? this.last.f : f;          // slide over from the note before
      o.frequency.setValueAtTime(from, t); o.frequency.exponentialRampToValueAtTime(f, t + 0.09);
      this.wobble(o, t, end, 22);
    }
    this.last = { f, t: t + d };
  }
  flute(n, t, d, v) {
    const g = this.out(t, d, v, { attack: 0.03, release: 0.06, wet: 0.35, echo: 0.1, pan: 0.1 }), end = t + d + 0.1;
    for (const [m, k] of [[1, 1], [2, 0.22], [3, 0.06]]) this.wobble(this.osc('sine', hz(n) * m, t, end, g, k), t, end, 12, 5);
    this.hiss(t, 0.07, 'bandpass', hz(n) * 2, v * 0.35, {}, 2);
  }
  brass(n, t, d, v) {
    const g = this.out(t, d, v, { attack: 0.035, release: 0.07, wet: 0.3, echo: 0.08 }), f = this.filter('lowpass', 500, g, 1.2), end = t + d + 0.1;
    f.frequency.setValueAtTime(450, t); f.frequency.linearRampToValueAtTime(2600, t + 0.09); f.frequency.linearRampToValueAtTime(1500, t + 0.3);
    for (const c of [-7, 7]) this.wobble(this.osc('sawtooth', hz(n), t, end, f, 0.6, c), t, end, 10);
  }
  stab(notes, t, d, v) {
    const f = this.filter('lowpass', 1800, this.out(t, d, v * Band.MIX.stab, { release: 0.05, wet: 0.4, pan: -0.25 }));
    for (const n of notes) this.osc('sawtooth', hz(n + 12), t, t + d + 0.1, f);
  }
  organ(n, t, d, v) {
    const g = this.out(t, d, v, { attack: 0.02, release: 0.07, wet: 0.6 }), end = t + d + 0.1;
    for (const [m, k] of [[0.5, 0.5], [1, 1], [2, 0.6], [3, 0.3], [4, 0.3], [6, 0.12]]) this.osc('sine', hz(n) * m, t, end, g, k, m * 1.5);
  }
  pad(notes, t, d, v) {
    const f = this.filter('lowpass', 750, this.out(t, d, v * Band.MIX.pad, { attack: 0.5, release: 0.7, wet: 0.5 }));
    f.frequency.setValueAtTime(500, t); f.frequency.linearRampToValueAtTime(1300, t + d * 0.6); f.frequency.linearRampToValueAtTime(600, t + d + 0.6);
    for (const n of notes) for (const c of [-8, 8]) this.osc('sawtooth', hz(n), t, t + d + 0.75, f, 0.5, c);
  }
  bell(n, t, d, v, pan) {
    const g = this.out(t, d, v * Band.MIX.bell, { attack: 0.003, fall: 0.01, pan, wet: 0.3, echo: 0.3 });
    this.osc('sine', hz(n), t, t + d + 0.1, g); this.osc('sine', hz(n) * 2.76, t, t + d + 0.1, g, 0.25); this.osc('triangle', hz(n) * 2, t, t + d + 0.1, g, 0.2);
  }
  box(n, t, d, v) { this.bell(n, t, d, v, 0.3); }
  pluck(n, t, d, v, pan = 0) {
    const g = this.out(t, d, v * Band.MIX.pluck, { attack: 0.002, fall: 0.01, pan, wet: 0.25 }), f = this.filter('lowpass', 4000, g, 1);
    f.frequency.setValueAtTime(4500, t); f.frequency.exponentialRampToValueAtTime(600, t + d * 0.7);
    this.osc('sawtooth', hz(n), t, t + d + 0.1, f); this.osc('triangle', hz(n), t, t + d + 0.1, f, 1, 4);
  }
  bass(n, t, d, v) {
    const g = this.out(t, d, v * Band.MIX.bass, { attack: 0.006, fall: 0.25, wet: 0 }), f = this.filter('lowpass', 700, g), end = t + d + 0.1;
    this.osc('sine', hz(n), t, end, f); this.osc('triangle', hz(n), t, end, f, 0.8); this.osc('square', hz(n + 12), t, end, f, 0.14);     // the octave carries on phone speakers
  }
  growl(n, t, d, v) {
    const g = this.out(t, d, v, { attack: 0.004, fall: 0.35, wet: 0.05 }), f = this.filter('lowpass', 1100, g, 2), s = this.ac.createWaveShaper(), end = t + d + 0.1;
    s.curve = this.curve; s.connect(f);
    f.frequency.setValueAtTime(1700, t); f.frequency.exponentialRampToValueAtTime(350, t + d);
    this.osc('sawtooth', hz(n), t, end, s, 0.6); this.osc('sawtooth', hz(n + 12), t, end, s, 0.3, 6);
  }

  drum(f, t, v, pan = 0) {
    this.osc('sine', f * 1.7, t, t + 0.5, this.out(t, 0.38, v, { attack: 0.002, fall: 0.01, pan, wet: 0.35 })).frequency.exponentialRampToValueAtTime(f, t + 0.07);
    this.hiss(t, 0.05, 'lowpass', 1800, v * 0.9, { pan });          // the slap of the skin, which phones can play
  }
  kick(t, v) {
    this.osc('sine', 130, t, t + 0.3, this.out(t, 0.2, v, { attack: 0.002, fall: 0.01, wet: 0 })).frequency.exponentialRampToValueAtTime(48, t + 0.08);
  }
  snare(t, v) { v *= Band.MIX.snare; this.hiss(t, 0.14, 'bandpass', 1900, v, {}, 0.5); this.osc('triangle', 190, t, t + 0.12, this.out(t, 0.08, v * 0.6, { fall: 0.01 })); }
  brush(t, v) { v *= Band.MIX.brush; this.hiss(t, 0.12, 'bandpass', 3000, v, { attack: 0.02 }, 0.6); }
  hat(t, v) { v *= Band.MIX.hat; this.hiss(t, 0.05, 'highpass', 7000, v, { pan: 0.25 }); }
  clap(t, v) { v *= Band.MIX.clap; for (const d of [0, 0.012, 0.026]) this.hiss(t + d, d ? 0.09 : 0.02, 'bandpass', 1500, v, { wet: 0.3 }, 1.2); }
  crash(t, v) { v *= Band.MIX.crash; this.hiss(t, 1.3, 'highpass', 4500, v, { wet: 0.3, pan: -0.2 }); }
  drip(t, v, pan) {
    this.osc('sine', 700, t, t + 0.14, this.out(t, 0.08, v * Band.MIX.drip, { attack: 0.003, fall: 0.05, pan, wet: 0.9, echo: 0.6 })).frequency.exponentialRampToValueAtTime(1900, t + 0.07);
  }
  slurp(t, v) {
    const o = this.osc('triangle', 95, t, t + 0.5, this.filter('lowpass', 600, this.out(t, 0.35, v * Band.MIX.slurp, { attack: 0.06, wet: 0.3, pan: -0.3 }), 6));
    o.frequency.exponentialRampToValueAtTime(260, t + 0.18); o.frequency.exponentialRampToValueAtTime(80, t + 0.42);
  }
}

// Turn a theme into a buffer that repeats without a gap: whatever still rings at the end is added to the beginning.
// Each bar is rendered on its own and mixed in here, because browsers work through every note for a render's whole length.
export async function renderTheme(name, rate = 32000) {
  const theme = THEMES[name], step = 60 / theme.bpm / 4, barLen = theme.bar * step, ring = 1.8, tail = 2.5;
  const chords = readChords(theme.chords), tune = readTune(theme.tune), bars = chords.length * (theme.times || 1);
  const Offline = window.OfflineAudioContext || window.webkitOfflineAudioContext;
  const n = Math.round(bars * barLen * rate), long = n + Math.ceil(tail * rate);
  const random = seeded(7), curve = Float32Array.from({ length: 257 }, (_, i) => Math.tanh((i / 128 - 1) * 3.5));
  const end = new Offline(2, long, rate);
  const noise = end.createBuffer(1, rate, rate), hiss = noise.getChannelData(0);
  for (let i = 0; i < rate; i++) hiss[i] = random() * 2 - 1;

  const mix = [0, 1, 2].map(() => end.createBuffer(2, long, rate));      // dry, hall, echo
  let last = null;
  const playBar = async b => {
    const ac = new Offline(6, Math.ceil((barLen * 1.05 + ring) * rate), rate), band = new Band(ac, noise, curve, random), r = b % chords.length;
    band.last = last && { ...last, t: last.t - barLen };
    theme.play(band, {
      at: (_, i = 0) => i * step, len: k => k * step,
      bars: fn => fn(chords[r], b),
      melody: fn => { let i = 0; for (const { note, len } of tune[r]) { if (note !== null) fn(note, i * step, len * step, b >= chords.length); i += len; } },
    });
    last = band.last;
    const out = await ac.startRendering(), from = Math.round(b * barLen * rate);
    for (let c = 0; c < 6; c++) {
      const to = mix[c >> 1].getChannelData(c % 2), d = out.getChannelData(c);
      for (let i = 0, stop = Math.min(d.length, long - from); i < stop; i++) to[from + i] += d[i];
    }
  };
  for (let b = 0; b < bars; b += 4) await Promise.all([0, 1, 2, 3].filter(k => b + k < bars).map(k => playBar(b + k)));

  // the hall is made from fading noise; the echo is in time with the music
  const size = Math.floor(rate * 1.6), hall = end.createBuffer(2, size, rate);
  for (let c = 0; c < 2; c++) { const d = hall.getChannelData(c); for (let i = 0; i < size; i++) d[i] = (random() * 2 - 1) * (1 - i / size) ** 3; }
  const [dry, wet, echo] = mix.map(buffer => { const s = end.createBufferSource(); s.buffer = buffer; s.start(); return s; });
  const conv = end.createConvolver(), send = end.createGain(), delay = end.createDelay(2), back = end.createGain();
  conv.buffer = hall; send.gain.value = 0.55; delay.delayTime.value = step * 3; back.gain.value = 0.38;
  dry.connect(end.destination); wet.connect(send); send.connect(conv); conv.connect(end.destination);
  echo.connect(delay); delay.connect(back); back.connect(delay); delay.connect(end.destination); delay.connect(send);

  const full = await end.startRendering(), out = end.createBuffer(2, n, rate);
  let sum = 0, peak = 0;
  for (let c = 0; c < 2; c++) {
    const from = full.getChannelData(c), to = out.getChannelData(c);
    to.set(from.subarray(0, n));
    for (let i = n; i < from.length; i++) to[i - n] += from[i];
    for (let i = 0; i < n; i++) { sum += to[i] * to[i]; peak = Math.max(peak, Math.abs(to[i])); }
  }
  // the same loudness for every theme, and never so loud that it distorts
  const k = Math.min(0.13 / Math.sqrt(sum / n / 2), 0.95 / peak);
  for (let c = 0; c < 2; c++) { const d = out.getChannelData(c); for (let i = 0; i < n; i++) d[i] *= k; }
  return out;
}

// Plays the theme of the current arena, fading between them.
export class Music {
  constructor() {
    this.ac = null;
    this.volume = 0.5;
    this.want = null;              // theme that should be playing
    this.now = null;               // { name, gain, src }
    this.quiet = 1;                // turned down for pauses and results
    this.ready = new Map();
  }

  start(ac) {                      // called once the browser allows sound
    this.ac = ac;
    this.out = ac.createGain();
    this.out.gain.value = 0;
    this.out.connect(ac.destination);
    this.level();
    this.change();
  }

  theme(name) { this.want = name; this.change(); }
  setVolume(v) { this.volume = v; this.level(); this.change(); }
  hush(k) { if (k !== this.quiet) { this.quiet = k; this.level(); } }
  level() { this.out?.gain.setTargetAtTime(this.volume * this.quiet, this.ac.currentTime, 0.15); }

  async change() {
    const name = this.want;
    if (!this.ac || !name || this.volume <= 0 || this.now?.name === name) return;
    if (!this.ready.has(name)) this.ready.set(name, renderTheme(name).catch(err => { console.warn('No music:', err); return null; }));
    const buffer = await this.ready.get(name);
    if (!buffer || this.want !== name || this.now?.name === name) return;      // the arena changed again meanwhile
    const t = this.ac.currentTime, old = this.now;
    if (old) { old.gain.gain.setTargetAtTime(0, t, 0.25); old.src.stop(t + 1.5); }
    const src = this.ac.createBufferSource(), gain = this.ac.createGain();
    src.buffer = buffer; src.loop = true;
    gain.gain.setValueAtTime(0, t); gain.gain.linearRampToValueAtTime(1, t + (old ? 0.8 : 0.3));
    src.connect(gain); gain.connect(this.out); src.start(t);
    this.now = { name, gain, src };
    for (const k of this.ready.keys()) if (k !== name && this.ready.size > 2) this.ready.delete(k);       // keep memory small on phones
  }
}
