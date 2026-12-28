// node tests/sim.test.mjs
import { Sim, spellFor, dirOf } from '../site/js/sim.js';
import { Bot } from '../site/js/bot.js';
import { SPELLS, SPELL_IDS, MAX_HP, ARENA_R, HIT } from '../site/js/config.js';
let fails = 0;
const ok = (c, msg) => { if (!c) { fails++; console.log('FAIL', msg); } };
const DT = 1 / 60;
const idle = { mx: 0, my: 0, presses: [] };
const run = (s, secs, a = idle, b = idle) => { const ev = []; for (let k = 0; k < Math.round(secs / DT); k++) { s.step(DT, [{ ...a, presses: k ? [] : a.presses }, { ...b, presses: k ? [] : b.presses }]); ev.push(...s.events.splice(0)); } return ev; };
const fresh = () => { const s = new Sim({ countdown: 0, random: () => 0.5 }); s.pickupT = 1e9; return s; };
const give = (s, i, combo) => { s.w[i].orbs = [...combo]; s.w[i].orbT = [...combo].map(() => 1e9); };
const cast = (s, i) => { const a = [idle, idle]; a[i] = { mx: 0, my: 0, presses: ['C'] }; s.step(DT, a); return s.events.splice(0); };

ok(SPELL_IDS.length === 10, '10 spells');
ok(new Set(SPELL_IDS.map(id => [...SPELLS[id].combo].sort().join(''))).size === 10, 'combos unique');
ok(spellFor(['I', 'F', 'F']) === 'meteor', 'order does not matter');
ok(spellFor(['F', 'F']) === null, 'two orbs cast nothing');
ok(dirOf(0) === 0 && dirOf(Math.PI / 2) === 4 && dirOf(Math.PI) === 8 && dirOf(-Math.PI / 2) === 12, 'directions');

// orbs roll over, oldest first
let s = fresh();
for (const p of 'FILL') s.step(DT, [{ mx: 0, my: 0, presses: [p] }, idle]);
ok(s.w[0].orbs.join('') === 'ILL', 'oldest orb replaced: ' + s.w[0].orbs.join(''));

// every spell hurts (or helps) as intended with wizards facing each other
const expect = (id, foeX, secs, check) => {
  const s = fresh(); s.w[0].x = -3; s.w[1].x = foeX; give(s, 0, SPELLS[id].combo);
  cast(s, 0); const ev = run(s, secs); check(s, ev);
};
const P = SPELLS, lost = s => MAX_HP - s.w[1].hp, near = (a, b, tol = 1.5) => Math.abs(a - b) < tol;
expect('fireball', 3, 1.5, s => ok(near(lost(s), P.fireball.damage, 0.01), 'fireball ' + lost(s)));
expect('meteor', 3, 1.2, s => ok(lost(s) === 0, 'meteor gives a warning'));
expect('meteor', 3, 3, (s, ev) => { ok(ev.filter(e => e.e === 'meteorHit').length === 3, 'three meteors'); ok(near(lost(s), 3 * P.meteor.damage, 0.01), 'all meteors hit a rival standing still ' + lost(s)); });
s = fresh(); s.w[1].x = 0; give(s, 0, 'FFI'); cast(s, 0);
{ const marks = new Set(); for (let k = 0; k < 150; k++) { s.step(DT, [idle, { mx: 0, my: 1, presses: [] }]); for (const z of s.zones) marks.add(z.y.toFixed(2)); } ok(marks.size === 3, 'each meteor is aimed afresh ' + [...marks]); ok(s.w[1].hp === MAX_HP, 'walking away dodges'); }
expect('beam', 3, 4, s => { ok(near(lost(s), P.beam.dps * P.beam.duration), 'beam 3s ' + lost(s)); ok(s.w[0].cd.beam > 8.5, 'beam cooldown starts after'); });
expect('steam', 1, 4, s => ok(near(lost(s), P.steam.dps * P.steam.duration), 'steam ' + lost(s)));
expect('blizzard', 3, 11, s => ok(near(lost(s), P.blizzard.dps * P.blizzard.duration, 2.5), 'blizzard ' + lost(s)));
expect('zipzap', 1, 0.3, s => { ok(near(lost(s), P.zipzap.damage, 0.01), 'zip damage ' + lost(s)); ok(s.w[0].x > 6, 'zip distance ' + s.w[0].x); });
expect('thunderclap', -2.5, 1, s => ok(near(lost(s), P.thunderclap.directDamage, 0.01), 'thunder direct ' + lost(s)));
expect('thunderclap', -0.6, 1, s => ok(near(lost(s), P.thunderclap.damage, 0.01), 'thunder splash ' + lost(s)));
expect('icicles', -1, 1.5, s => ok(lost(s) >= 2 * P.icicles.damage - 0.01, 'icicles close range ' + lost(s)));
expect('icicles', 5, 1.5, s => ok(near(lost(s), P.icicles.damage, 0.01), 'icicles far ' + lost(s)));

expect('deafen', 2, 1.0, s => { ok(near(lost(s), P.deafen.damage, 0.01), 'blast ' + lost(s)); give(s, 1, 'LLL'); ok(cast(s, 1).some(e => e.e === 'deny'), 'silenced rival cannot cast'); run(s, 3); ok(cast(s, 1).some(e => e.e === 'cast'), 'silence wears off'); });
s = fresh(); s.w[0].x = 0; s.w[1].x = 0; s.w[1].y = 4; give(s, 0, 'FIL'); cast(s, 0); run(s, 1.2); ok(s.w[1].hp === MAX_HP, 'blast misses outside its arc');

// bodies, pushes and icicle paralysis
const gapOf = s => Math.hypot(s.w[0].x - s.w[1].x, s.w[0].y - s.w[1].y);
s = fresh(); s.w[0].x = -2; s.w[1].x = 2; run(s, 2, { mx: 1, my: 0, presses: [] }, { mx: -1, my: 0, presses: [] }); ok(gapOf(s) > 1.29, 'wizards cannot overlap ' + gapOf(s));
s = fresh(); s.w[0].x = 6; s.w[1].x = 9; run(s, 2, { mx: 1, my: 0, presses: [] }); ok(gapOf(s) > 1.29 && Math.hypot(s.w[1].x, s.w[1].y) <= ARENA_R, 'no overlap against the wall ' + gapOf(s));
for (const id of ['beam', 'steam']) { s = fresh(); s.w[0].x = -3; s.w[1].x = 0; give(s, 0, SPELLS[id].combo); cast(s, 0); run(s, 4); ok(s.w[1].x > 1.5, id + ' pushes ' + s.w[1].x); }
s = fresh(); s.w[0].x = -3; s.w[1].x = 0; give(s, 0, 'LLI'); cast(s, 0); ok(run(s, 0.6).some(e => e.e === 'stun') && s.w[1].stun > 0, 'icicles paralyse'); run(s, 0.6); ok(s.w[1].stun === 0, 'paralysis ends');

// fireball splash, armor blocking
s = fresh(); s.w[0].x = -4; s.w[1].x = 2; s.w[1].y = 1.8; give(s, 0, 'FFF'); cast(s, 0); run(s, 1.5); ok(near(100 - s.w[1].hp, P.fireball.splash, 3.1), 'near miss splashes ' + (100 - s.w[1].hp));
s = fresh(); s.w[0].x = -4; s.w[1].x = 2; s.w[1].y = 4; give(s, 0, 'FFF'); cast(s, 0); run(s, 1.5); ok(s.w[1].hp > 95, 'wide miss does nothing ' + s.w[1].hp);
s = fresh(); s.w[1].armor = 5; s.w[1].hp = 100; s.hurt(1, 20); ok(near(100 - s.w[1].hp, 14, 0.01), 'armor blocks 30%');

// armor: 20 HP over 10s, cooldown after it fades
s = fresh(); s.w[0].hp = 50; give(s, 0, 'III'); cast(s, 0); run(s, 11);
ok(Math.abs(s.w[0].hp - 70) < 0.5, 'armor heals ' + s.w[0].hp);
ok(s.w[0].cd.armor > 18.5 && s.w[0].cd.armor <= 20, 'armor cooldown ' + s.w[0].cd.armor);

// shattering the armor
const armoured = foeX => { const s = fresh(); s.w[0].x = 0; s.w[1].x = foeX; give(s, 0, 'III'); cast(s, 0); run(s, 1); return s; };
s = armoured(2); ok(cast(s, 0).some(e => e.e === 'deny') && s.w[0].armor > 0, 'a quick second tap does not waste the armor');
run(s, 1); ok(cast(s, 0).some(e => e.e === 'armorBurst') && s.w[0].armor === 0, 'armor shatters');
ok(near(s.w[0].cd.armor, P.armor.cd, 0.05), 'shatter starts the cooldown'); run(s, 0.8);
ok(near(lost(s), P.armor.burstDamage, 0.01) && s.w[1].x > 3, `shatter hurts and pushes ${lost(s)} ${s.w[1].x}`);
s = armoured(6); run(s, 1); cast(s, 0); run(s, 0.5); ok(lost(s) === 0, 'shatter has a short reach');
s = armoured(2); run(s, 1); s.w[0].silence = 1; cast(s, 0); ok(s.w[0].armor > 0, 'silence stops the shatter');

// stun stops movement; steam slow lingers 2s
s = fresh(); s.w[0].x = -3; s.w[1].x = 0; give(s, 0, 'LLL'); cast(s, 0);
let x = s.w[1].x; run(s, 0.4, idle, { mx: 0, my: 1, presses: [] }); ok(s.w[1].y === 0, 'paralysed wizard stays put'); run(s, 0.4, idle, { mx: 0, my: 1, presses: [] }); ok(s.w[1].y > 0.5, 'moves after stun');

// lightning orbs speed up, replaced orbs lose it
const travel = orbs => { const s = fresh(); give(s, 0, orbs); run(s, 1, { mx: 1, my: 0, presses: [] }); return s.w[0].x + 6.8; };
ok(Math.abs(travel('LLL') / travel('') - 1.36) < 0.02, 'lightning speed');

// cooldown blocks a second cast
s = fresh(); give(s, 0, 'FFF'); cast(s, 0); run(s, 1); ok(cast(s, 0).some(e => e.e === 'deny'), 'cooldown blocks');

// arena walls
s = fresh(); run(s, 8, { mx: -1, my: -1, presses: [] }); ok(Math.hypot(s.w[0].x, s.w[0].y) <= ARENA_R, 'stays inside');

// spells fly at the exact angle faced, not one of 16
const turned = (id, a, foe) => { const s = fresh(); s.w[0].x = 0; s.w[0].face = a; [s.w[1].x, s.w[1].y] = foe; give(s, 0, SPELLS[id].combo); cast(s, 0); return s; };
for (const a of [0.19, 1, 2.55, -0.6]) {
  s = turned('fireball', a, [-9 * Math.cos(a), -9 * Math.sin(a)]); run(s, 0.5);
  ok(s.proj.length === 1 && Math.abs(Math.atan2(s.proj[0].y, s.proj[0].x) - a) < 1e-6, 'fireball flies at ' + a);
  s = turned('fireball', a, [8 * Math.cos(a), 8 * Math.sin(a)]); run(s, 1.5); ok(near(lost(s), P.fireball.damage, 0.01), 'direct hit at angle ' + a);
  s = turned('beam', a, [8 * Math.cos(a), 8 * Math.sin(a)]); run(s, 1); ok(lost(s) > 3, 'beam hits at angle ' + a);
}
s = fresh(); s.w[0].x = 5; s.w[0].y = 5; s.w[0].face = 0; give(s, 0, 'LLL'); cast(s, 0); ok(s.w[0].y === 5 && s.w[0].x > 7, 'zip zap stays on its line at the wall');

// solid hits: a short stop that loses no button presses, then a push away
s = turned('fireball', 0, [4, 0]);
let k = 0; while (!s.freeze && k++ < 200) s.step(DT, [idle, idle]);
ok(s.freeze === HIT.freezeHeavy, 'heavy hit freezes ' + s.freeze);
const before = s.w[0].orbs.join(''), at = s.w[1].x;
s.step(DT, [{ mx: 0, my: 0, presses: ['I'] }, idle]); ok(s.w[0].orbs.join('') === before && s.w[1].x === at, 'nothing moves while frozen');
run(s, 0.6); ok(s.w[0].orbs.join('') === 'FFI', 'press during the freeze still counts ' + s.w[0].orbs.join(''));
ok(near(s.w[1].x - at, HIT.push.fireball, 0.05), 'fireball pushes ' + (s.w[1].x - at));
s = fresh(); s.w[0].x = -2.5; s.w[1].x = -0.5; give(s, 0, 'LLF'); cast(s, 0); run(s, 1); ok(s.w[1].x === -0.5, 'thunderclap does not push');
s = fresh(); s.w[1].x = 9; s.hurt(1, 27, { push: 5, angle: 0 }); run(s, 1); ok(s.w[1].x <= ARENA_R, 'pushes stop at the wall');

// bots keep aiming until the spell is out
{
  let q = 77, off = 0, n = 0; const rand = () => ((q = (q * 48271) % 2147483647) / 2147483647);
  for (let m = 0; m < 10; m++) {
    const s = new Sim({ countdown: 0, random: rand }), bots = [new Bot('hard', 0, rand), new Bot('hard', 1, rand)];
    for (let k = 0; k < 60 * 60 && !s.over; k++) {
      s.step(DT, bots.map(b => b.input(s, DT)));
      for (const e of s.events.splice(0)) if (e.e === 'release' && e.s === 'fireball') {
        const w = s.w[e.p], f = s.w[1 - e.p], d = Math.atan2(f.y - w.y, f.x - w.x) - w.face;
        n++; if (Math.cos(d) < Math.cos(Math.PI / 6)) off++;
      }
    }
  }
  ok(n > 5 && off < n * 0.2, `bots aim fireballs: ${off} of ${n} far off`);
}

// bot against bot: matches finish, and harder bots beat easier ones
function match(a, b, seed) {
  let n = seed; const rand = () => ((n = (n * 48271) % 2147483647) / 2147483647);
  const s = new Sim({ countdown: 0, random: rand }), bots = [new Bot(a, 0, rand), new Bot(b, 1, rand)];
  const casts = {};
  for (let k = 0; k < 60 * 240 && !s.over; k++) {
    s.step(DT, [bots[0].input(s, DT), bots[1].input(s, DT)]);
    for (const e of s.events.splice(0)) if (e.e === 'cast') casts[e.s] = (casts[e.s] || 0) + 1;
  }
  return { winner: s.winner, t: s.t, casts };
}
const used = {}; let hardWins = 0, total = 0, time = 0, finished = 0;
for (let k = 0; k < 40; k++) {
  const side = k % 2;
  const r = match(side ? 'easy' : 'hard', side ? 'hard' : 'easy', 1000 + k * 77);
  total++; time += r.t; if (r.winner >= 0) finished++;
  if (r.winner === side) hardWins++;
  for (const [id, n] of Object.entries(r.casts)) used[id] = (used[id] || 0) + n;
}
console.log(`bots: ${finished}/${total} matches finished, hard beat easy ${hardWins}, average ${(time / total).toFixed(0)}s`);
console.log('spells cast:', JSON.stringify(used));
ok(finished >= total - 1, 'matches finish');
ok(hardWins > total * 0.75, 'hard beats easy');
ok(Object.keys(used).length === SPELL_IDS.length, 'bots use every spell');
console.log(fails ? `${fails} failed` : 'all passed');
process.exit(fails ? 1 : 0);
