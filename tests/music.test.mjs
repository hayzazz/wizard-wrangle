// Checks the written music: bars add up, notes stay in the scale, and long notes fit the chord. node tests/music.test.mjs
import { THEMES, readTune, readChords } from '../site/js/music.js';

const SCALES = {                       // pitch classes, C = 0
  space: [4, 6, 7, 9, 11, 0, 2, 3],    // E minor, with the D# that leads home
  lava: [2, 3, 6, 7, 9, 10, 0, 1, 4],  // D E-flat F-sharp G A B-flat C, plus the A chord's C# and E
  dungeon: [0, 2, 3, 5, 7, 8, 11, 1],  // C harmonic minor, plus one D-flat chord
  castle: [2, 4, 5, 7, 9, 11, 0, 1],   // D dorian, plus the A chord's C#
  training: [7, 9, 11, 0, 2, 4, 6],    // G major
};
let bad = 0;
const ok = (cond, what) => { if (!cond) { bad++; console.log('FAIL ' + what); } };
for (const [name, th] of Object.entries(THEMES)) {
  const tune = readTune(th.tune), chords = readChords(th.chords);
  ok(tune.length === chords.length, `${name}: ${tune.length} bars of tune, ${chords.length} chords`);
  tune.forEach((bar, b) => {
    ok(bar.reduce((s, n) => s + n.len, 0) === th.bar, `${name} bar ${b + 1} has the wrong length`);
    for (const { note, len } of bar) {
      if (note === null) continue;
      ok(SCALES[name].includes(note % 12), `${name} bar ${b + 1}: note outside the scale`);
      const gap = chords[b].map(c => (note - c + 120) % 12);
      if (len >= 8) ok(!gap.includes(1), `${name} bar ${b + 1}: a long note rubs against the chord`);
    }
  });
  for (const c of chords.flat()) ok(SCALES[name].includes(c % 12), `${name}: chord note outside the scale`);
}
console.log(bad ? `${bad} failed` : 'all passed');
process.exit(bad ? 1 : 0);
