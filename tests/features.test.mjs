// node tests/features.test.mjs      tutorial, ladder, robes and key bindings (no browser needed)
import { Sim } from '../site/js/sim.js';
import { Bot, skillLevel } from '../site/js/bot.js';
import { Tutorial, nextPress } from '../site/js/tutorial.js';
import { RIVALS, cleanLadder, recordWin, unlockedRobes, canFight } from '../site/js/ladder.js';
import { ROBES, lookOf, isRobe, recolorPixels } from '../site/js/robes.js';
import { cleanBinds, rebind, ACTIONS, DEFAULT_BINDS } from '../site/js/input.js';
let fails = 0;
const ok = (c, msg) => { if (!c) { fails++; console.log('FAIL', msg); } };
const DT = 1 / 60;
const still = presses => ({ mx: 0, my: 0, presses });

// ---- tutorial: a player who only does what the card says gets all the way through
{
  const s = new Sim({ practice: true, random: () => 0.5 }); s.pickupT = 1e9;
  let done = false; const seen = [], spells = [];
  const t = new Tutorial(s, () => { done = true; });
  const words = { move: 'm', cast: 'c', C: 'C', F: 'F', I: 'I', L: 'L' };
  let time = 0, wait = 0;
  while (!done && time < 400) {
    const v = t.view(words), me = s.w[0], foe = s.w[1], inp = still([]);
    if (seen.at(-1) !== v.title) {
      seen.push(v.title); if (v.spell) spells.push(v.spell);
      ok(v.good || (v.text.length > 10 && !v.text.includes('undefined')), 'text for ' + v.title);
    }
    const target = t.marker || foe, dx = target.x - me.x, dy = target.y - me.y, d = Math.hypot(dx, dy) || 1;
    const near = v.spell === 'thunderclap' ? 1.5 : v.spell === 'steam' ? 3 : 5;
    if (t.marker || d > near) { inp.mx = dx / d; inp.my = dy / d; }
    else if (Math.cos(Math.atan2(dy, dx) - me.face) < 0.995) { inp.mx = dx / d * 0.2; inp.my = dy / d * 0.2; }
    wait -= DT;
    if (v.hint && v.hint !== 'move' && wait <= 0 && (v.hint !== 'C' || d <= near + 0.2)) { inp.presses.push(v.hint); wait = 0.3; }
    if (v.button) t.next();
    s.step(DT, [inp, still([])]);
    t.update(DT, s.events.splice(0));
    time += DT;
  }
  ok(done, 'tutorial finishes; stopped at ' + seen.at(-1));
  ok(new Set(spells).size === 10, 'tutorial teaches every spell: ' + spells.length);
  console.log(`tutorial: a quick learner finishes in ${time.toFixed(0)}s`);
}
{ // standing still passes nothing, casting the wrong spell does not count, a miss is noticed
  const s = new Sim({ practice: true, random: () => 0.5 }), t = new Tutorial(s, () => {});
  const play = first => { for (let k = 0; k < 300; k++) { s.step(DT, [still(k ? [] : first), still([])]); t.update(DT, s.events.splice(0)); } };
  play([]);
  ok(t.i === 0, 'nothing passes by waiting');
  while (t.view({}).spell !== 'fireball') t.next();
  const at = t.i, hold = orbs => { s.w[0].orbs = [...orbs]; s.w[0].orbT = [1e9, 1e9, 1e9]; };
  s.w[0].face = Math.PI; hold('FFF'); play(['C']);
  ok(t.i === at && t.missed, 'a miss does not pass, and is pointed out');
  hold('FFI'); play(['C']);
  ok(t.i === at, 'another spell does not count');
}
ok(nextPress([], 'FFI') === 'F' && nextPress(['F', 'F'], 'FFI') === 'I' && nextPress(['I', 'F', 'F'], 'FFI') === 'C' && nextPress(['L', 'F', 'F'], 'FFI') === 'I', 'next button to press');

// ---- ladder
{
  const l = cleanLadder(undefined);
  ok(l.beaten === 0 && l.wins.length === 9 && canFight(l, 0) && !canFight(l, 1), 'fresh ladder');
  ok(unlockedRobes(l).join() === 'blue,red', 'two robes to begin with');
  ok(recordWin(l, 0) === 'green' && l.beaten === 1 && canFight(l, 1), 'first win opens the second rival');
  ok(recordWin(l, 0) === null && l.beaten === 1 && l.wins[0] === 2, 'beating someone again only counts the win');
  for (let i = 1; i < 9; i++) recordWin(l, i);
  ok(l.beaten === 9 && unlockedRobes(l).length === Object.keys(ROBES).length && !canFight(l, 9), 'the whole ladder unlocks every robe');
  const back = cleanLadder(JSON.parse(JSON.stringify(l)));
  ok(back.beaten === 9 && back.wins[0] === 2, 'progress survives saving');
  ok(cleanLadder({ beaten: 'x', wins: [-4, null] }).beaten === 0 && cleanLadder({ beaten: 99 }).beaten === 9, 'damaged saves are repaired');
}
for (const id in ROBES) for (const alt of [false, true]) {
  const l = lookOf(id, alt, 3);
  ok(l === null ? id === 'blue' && !alt : l.length === 4 && l.every(Number.isFinite), 'look of ' + id);
}
ok(!isRobe('constructor') && !isRobe(null) && isRobe('gold'), 'robe names from the network are checked');
{
  const px = new Uint8ClampedArray([40, 90, 220, 255, 200, 150, 120, 255]);
  recolorPixels(px, lookOf('red'));
  ok(px[0] > 180 && px[2] < 110, 'cloth turns red ' + px.slice(0, 3)); ok(px[4] === 200 && px[6] === 120, 'skin keeps its colour');
}

// ---- key bindings
{
  const b = cleanBinds({ keys: { F: 'KeyQ', I: 7 }, pad: { C: 5, F: 'x' } });
  ok(b.keys.F === 'KeyQ' && b.keys.I === 'KeyK' && b.pad.C === 5 && b.pad.F === 1, 'saved bindings are checked');
  rebind(b.keys, 'F', 'KeyL'); ok(b.keys.F === 'KeyL' && b.keys.L === 'KeyQ', 'taking a used key swaps the two');
  ok(new Set(Object.values(b.keys)).size === ACTIONS.length, 'no key does two jobs');
  ok(DEFAULT_BINDS.keys.F === 'KeyJ', 'defaults are not changed by rebinding');
}

// ---- each rival is a step up: against the same mid-level opponent, wins should climb
{
  const N = 40;
  const rate = RIVALS.map((r, i) => {
    let score = 0;
    for (let k = 0; k < N; k++) {
      let n = 5000 + i * 977 + k * 131; const rand = () => ((n = (n * 48271) % 2147483647) / 2147483647);
      const s = new Sim({ countdown: 0, random: rand }), bots = [new Bot('normal', 0, rand), new Bot(skillLevel(r.skill), 1, rand, r.loves)];
      for (let q = 0; q < 60 * 240 && !s.over; q++) { s.step(DT, bots.map(b => b.input(s, DT))); s.events.length = 0; }
      score += s.winner === 1 ? 1 : s.winner === 0 ? 0 : 0.5;
    }
    return score / N;
  });
  console.log('rivals against a normal bot:', RIVALS.map((r, i) => `${r.name.split(' ')[0]} ${Math.round(rate[i] * 100)}%`).join(', '));
  ok(rate[0] < 0.2 && rate[8] > 0.85, 'first is easy, last is hard');
  for (let i = 2; i < 9; i++) ok(rate[i] >= rate[i - 2] - 0.05, `${RIVALS[i].name} is no easier than two rungs down`);
}
console.log(fails ? `${fails} failed` : 'all passed');
process.exit(fails ? 1 : 0);
