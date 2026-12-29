// node tests/waves.test.mjs      rules of the wave mode (balance: tests/wave_bot.mjs)
import { WaveSim } from '../site/js/waves.js';
import { SPELLS, SPELL_IDS, FOES, WAVES, WAVE, MAX_HP, ARENA_R } from '../site/js/config.js';
import { UPGRADES, UPGRADE_IDS, drawOffer } from '../site/js/upgrades.js';
import { readFileSync } from 'node:fs';
import { DT, seeded, play } from './wave_bot.mjs';
let fails = 0;
const ok = (c, msg) => { if (!c) { fails++; console.log('FAIL', msg); } };
const idle = { mx: 0, my: 0, presses: [] };
const run = (s, secs, input = idle) => { const ev = []; for (let k = 0; k < Math.round(secs / DT); k++) { s.step(DT, [{ ...input, presses: k ? [] : input.presses }]); ev.push(...s.events.splice(0)); } return ev; };
// an empty field where nothing arrives by itself
const fresh = (up = {}, seed = 3) => { const s = new WaveSim({ countdown: 0, random: seeded(seed) }); s.stepWaves = () => {}; s.pickupT = 1e9; Object.assign(s.w[0], { x: 0, y: 0, face: 0, up }); s.gain = () => {}; s.events = []; return s; };
const foe = (s, k, x, y = 0, extra = {}) => Object.assign(s.spawnFoe(k), { x, y, s: 'walk', cd: 1e9, z: 0, ...extra });
const still = f => { f.stun = 1e9; return f; };
const cast = (s, id, secs = 1) => { s.w[0].orbs = [...SPELLS[id].combo]; s.w[0].orbT = [1e9, 1e9, 1e9]; return run(s, secs, { mx: 0, my: 0, presses: ['C'] }); };

ok(WAVES.length === 5, 'five waves');
ok(WAVES.map(w => w.groups.at(-1).k).join() === 'leader,goblinking,warlord,castlelord,dragon', 'every wave ends with its boss');
for (const w of WAVES) { ok(w.groups.filter(g => FOES[g.k].boss).length === 1 && w.groups.at(-1).alone, 'one boss, once the field is clear: ' + w.name); }
{ // nobody fights for another faction, whoever calls them: their pictures would not be there
  const art = JSON.parse(readFileSync(new URL('../site/assets/waves.json', import.meta.url))), home = k => { const p = art.sprites[(FOES[k].look || k) + '_walk'].f[0]; return Object.keys(art.sets).find(s => art.sets[s].includes(p)); };
  for (const w of WAVES) for (const g of w.groups) for (const k of [g.k, ...(FOES[g.k].call?.who || []).map(c => c[0]), ...(g.k === 'dragon' ? ['drake', 'hatchling'] : [])]) ok(home(k) === w.set, `${k} belongs to ${w.set}`);
  for (const k of Object.keys(FOES)) ok(art.sprites[(FOES[k].look || k) + '_walk'].dirs === (FOES[k].boss ? 16 : 8), k + ' has its angles');
}
{ const met = new Set(WAVES.flatMap(w => w.groups.map(g => g.k))); for (const k of Object.keys(FOES)) ok(met.has(k), k + ' appears in a wave'); }
for (const w of WAVES) for (const g of w.groups) ok(FOES[g.k] && g.n > 0, 'known foe ' + g.k);
for (const id of UPGRADE_IDS) for (let r = 1; r <= UPGRADES[id].max; r++) ok(!/NaN|undefined|object/.test(UPGRADES[id].text(r)), 'text of ' + id);

// every spell hurts a crowd
for (const id of SPELL_IDS) {
  const s = fresh(), group = [[2, 0], [2.4, 0.5], [2.4, -0.5]].map(([x, y]) => still(foe(s, 'drake', x, y)));
  s.crowd = () => {};
  if (id === 'armor') { s.w[0].orbs = [...SPELLS.armor.combo]; s.w[0].orbT = [1e9, 1e9, 1e9]; run(s, 1.5, { mx: 0, my: 0, presses: ['C'] }); ok(s.w[0].armor > 0, 'armor up'); run(s, 0.1, { mx: 0, my: 0, presses: ['C'] }); }
  else cast(s, id, 3.5);
  ok(group.every(f => f.hp < f.max), `${id} hurts everyone in its way: ${group.map(f => Math.round(f.max - f.hp))}`);
}

// every kind of foe can hurt somebody standing still, and is announced first
for (const k of Object.keys(FOES)) {
  const s = fresh(); foe(s, k, FOES[k].shot ? 6 : 4, 0, { cd: 0, next: 'breath' });
  let warned = false, hurt = false;
  for (let t = 0; t < 12 && !hurt; t += DT) { s.step(DT, [idle]); warned ||= s.foes.some(f => ['windup', 'ready'].includes(f.s)); hurt = s.w[0].hp < MAX_HP; }
  ok(hurt && warned, `${k} warns and strikes`);
}
// every boss of the first four waves makes every move, harms with each, and calls for help
for (const k of Object.keys(FOES)) for (const act of new Set(FOES[k].moves || [])) {
  const s = fresh(), f = foe(s, k, 5, 0, { cd: 0 }), i = FOES[k].moves.indexOf(act); f.move = i; let hurt = false, called = false, out = 0;
  for (let t = 0; t < 9 && !(hurt || called); t += DT) { s.step(DT, [idle]); if (f.s === 'walk' && f.move > i + 1) break; hurt = s.w[0].hp < MAX_HP; called = act === 'call' && s.queue.length > 0; out = Math.max(out, Math.hypot(f.x, f.y)); }
  ok(hurt || called, `${k}: ${act}`); ok(out < ARENA_R + 0.7, k + ' stays on the field');
}
// a boss below half health still ends each move
for (const k of ['leader', 'goblinking', 'warlord', 'castlelord']) { const s = fresh(), f = foe(s, k, 5, 0, { cd: 0 }); f.hp = f.max * 0.4; s.hurt = () => {}; for (let t = 0; t < 60; t += DT) { s.step(DT, [idle]); s.queue = []; } ok(f.move > 8, `${k} keeps going: ${f.move} moves`); }
// beating the boss ends the wave
{ const s = fresh(), f = foe(s, 'goblinking', 5); foe(s, 'goblin', 6); s.queue.push({ k: 'goblin', gate: 0 }); s.hit(f, 1e6); run(s, 0.1); ok(!s.foes.length && !s.queue.length, 'his army goes with him'); ok(s.pickups.length > 0, 'and leaves a heart'); }
// wyverns stay in the air, the axe comes back
{ const s = fresh(), f = foe(s, 'wyvern', 5, 0, { z: FOES.wyvern.fly }); s.hurt = () => {}; run(s, 8); ok(f.z > 1, 'wyverns fly'); s.hit(f, 1); ok(f.hp < f.max, 'and can be hit'); }
{ const s = fresh(); foe(s, 'warlord', 6, 0, { cd: 0, move: 0 }); let hits = 0, thrown = false; s.hurt = () => { hits++; }; for (let t = 0; t < 5; t += DT) { s.step(DT, [idle]); thrown ||= s.shots.length > 0; if (thrown && !s.shots.length) break; } ok(thrown && !s.shots.length && hits >= 1 && hits <= 2, 'the axe goes out and comes back: ' + hits); }
// the dragon does everything it can
{ const s = fresh(), d = foe(s, 'dragon', 4, 0, { cd: 0.5, next: 'breath' }), seen = new Set(); s.hurt = () => {}; for (let t = 0; t < 45; t += DT) { s.step(DT, [idle]); seen.add(d.s); if (s.zones.some(z => z.k === 'fire')) seen.add('flames'); } for (const k of ['breath', 'spit', 'rise', 'swoop', 'land', 'flames']) ok(seen.has(k), 'dragon: ' + k); ok(Math.hypot(d.x, d.y) < 14, 'the dragon stays around'); }

{ const s = fresh(), d = foe(s, 'dragon', 2.4, 0); const ev = run(s, 3); ok(ev.some(e => e.e === 'slam') && s.w[0].hp < MAX_HP, 'the dragon beats its wings at whoever stands beside it'); }

// fire orbs aim by themselves
{ const s = fresh(), f = still(foe(s, 'soldier', -4, 0)); s.w[0].orbs = ['F']; s.w[0].orbT = [0]; run(s, 1); ok(f.hp < f.max, 'fire orbs find the nearest foe behind you'); }
// a knight's shield
{ const s = fresh(), a = foe(s, 'knight', 3, 0, { face: Math.PI }), b = foe(s, 'knight', 3, 0, { face: 0 }); s.hit(a, 10, { kind: 'bolt', a: 0 }); s.hit(b, 10, { kind: 'bolt', a: 0 }); ok(a.max - a.hp < 4 && b.max - b.hp === 10, 'the shield stops bolts from the front only'); }

// upgrades
{ const go = up => { const s = fresh(up); run(s, 1, { mx: 1, my: 0, presses: [] }); return s.w[0].x; }; ok(go({ boots: 5 }) > go({}) * 1.35, 'boots'); }
{ const s = fresh({ haste: 5 }), t = fresh(); cast(s, 'fireball', 0.6); cast(t, 'fireball', 0.6); ok(s.w[0].cd.fireball < t.w[0].cd.fireball, 'hourglass'); }
{ const s = fresh({ ward: 4 }); s.hurt(0, 10); ok(Math.abs(s.w[0].hp - (MAX_HP - 10 * (1 - 4 * WAVE.up.ward))) < 0.01, 'ward'); }
{ const s = fresh({ phoenix: 1 }); s.w[0].phoenix = 1; s.hurt(0, 999); ok(s.w[0].hp === MAX_HP * WAVE.up.phoenix, 'phoenix'); s.w[0].safe = 0; s.hurt(0, 999); run(s, 0.1); ok(s.over && s.winner === 1, 'only once'); }
for (const [id, orbs, x] of [['stars', '', 2], ['laser', '', 5], ['meteors', '', 5], ['frost', 'I', 1.5], ['static', 'L', 4]]) {
  const s = fresh({ [id]: 1 }), f = still(foe(s, 'drake', x, 0)); s.crowd = () => {}; s.w[0].orbs = [...orbs]; s.w[0].orbT = [...orbs].map(() => 1e9); run(s, 7); ok(f.hp < f.max, id + ' works by itself');
  const t = fresh(), g = still(foe(t, 'drake', x, 0)); t.crowd = () => {}; t.w[0].orbs = [...orbs]; t.w[0].orbT = [...orbs].map(() => 1e9); run(t, 7); ok(g.hp === g.max, 'and not without ' + id);
}
for (const id of ['nova', 'volley']) { const s = fresh({ [id]: 1 }), f = still(foe(s, 'drake', -1.8, 0)); s.crowd = () => {}; cast(s, 'fireball', 1); ok(f.hp < f.max, id + ' on cast, also behind you'); }
{ const s = fresh({ leech: 3 }); s.w[0].hp = 50; cast(s, 'fireball', 0.5); ok(s.w[0].hp === 50 + 3 * WAVE.up.leech, 'lifeline'); }
{ const s = fresh({ pierce: 2 }), group = [3, 4.5, 6].map(x => still(foe(s, 'drake', x, 0))); s.crowd = () => {}; s.shoot('bolt', 0, 0, 12); run(s, 1); ok(group.every(f => f.hp < f.max), 'piercing bolts'); }
{ const s = fresh({ fork: 2 }); foe(s, 'soldier', 5); s.fireOrb(0); ok(s.proj.length === 3, 'forked flame'); }
{ const r = seeded(1); for (let k = 0; k < 300; k++) { const o = drawOffer({ boots: 5 }, r); ok(o.length === 3 && new Set(o).size === 3 && !o.includes('boots'), 'three different cards, none used up'); } ok(drawOffer(Object.fromEntries(UPGRADE_IDS.map(id => [id, UPGRADES[id].max])), r).length === 0, 'nothing left to offer'); }

// levelling up stops time until a card is chosen
{ const s = new WaveSim({ countdown: 0, random: seeded(4) }); s.gain(0, 5); ok(s.offer?.ids.length === 3, 'an offer'); const t = s.t; run(s, 1); ok(s.t === t, 'time stands still'); ok(!s.choose('nonsense'), 'only the cards on offer'); const id = s.offer.ids[1]; ok(s.choose(id) && s.w[0].up[id] === 1 && !s.offer, 'chosen'); run(s, 1); ok(s.t > t, 'and on it goes'); }
// foes come in through the gates and do not leave
{ const s = new WaveSim({ countdown: 0, random: seeded(5), wave: 2 }); s.hurt = () => {}; s.gain = () => {}; let out = 0, most = 0; for (let t = 0; t < 60; t += DT) { s.step(DT, [idle]); for (const f of s.foes) if (f.s !== 'enter') out = Math.max(out, Math.hypot(f.x, f.y)); most = Math.max(most, s.foes.reduce((n, f) => n + FOES[f.k].room, 0)); } ok(out < ARENA_R + 0.7, 'foes stay on the field ' + out.toFixed(2)); ok(most <= WAVE.room, 'never too many at once ' + most); ok(s.foes.every(f => f.s !== 'enter' || f.t < 8), 'nobody is stuck at a gate'); }
// two wizards already work underneath (for later), and cannot hurt each other
{ const s = new WaveSim({ players: 2, countdown: 0, random: seeded(6) }); s.stepWaves = () => {}; s.w[0].x = -1; s.w[1].x = 1; s.w[0].face = 0; cast(s, 'fireball', 2); ok(s.w[1].hp === MAX_HP, 'no friendly fire'); s.hurt(0, 999); run(s, 0.1); ok(!s.over, 'one can go on alone'); s.hurt(1, 999); run(s, 0.1); ok(s.over && s.winner === 1, 'both down is the end'); }
// whole runs
{ const r = play('good', 1, { limit: 1500 }); ok(r.over, 'a run comes to an end'); }
{ const s = new WaveSim({ countdown: 0, random: seeded(8), wave: 4 }); s.hurt = () => {}; let k = 0, big = 0; while (!s.over && s.t < 600) { while (s.offer) s.choose(s.offer.ids[0]); s.step(DT, [idle]); if (++k % 60 === 0) { for (const f of s.foes) s.hit(f, 60); big = Math.max(big, JSON.stringify(s.snapshot()).length); } s.events = []; } ok(s.over && s.winner === 0, 'the last wave can be won'); ok(!/null,null|NaN/.test(JSON.stringify(s.snapshot())), 'clean snapshot'); console.log('largest snapshot', big, 'bytes'); }
console.log(fails ? fails + ' failed' : 'all passed');
process.exit(fails ? 1 : 0);
