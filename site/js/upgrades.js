// Everything a wizard can pick when levelling up in the wave mode. The strengths are in config.js (WAVE.up).
import { WAVE } from './config.js';

const pc = v => Math.round(v * 100) + '%';
const U = WAVE.up;

// order = the cells of assets/upgrades.webp. text(rank) describes what taking that rank does.
export const UPGRADES = {
  // the wizard
  boots: { name: 'Swift Boots', kind: 'Wizard', max: 5, text: () => `Move ${pc(U.boots)} faster.` },
  haste: { name: 'Hourglass', kind: 'Wizard', max: 5, text: () => `Spells recharge ${pc(U.haste)} faster.` },
  power: { name: 'Spell Power', kind: 'Wizard', max: 5, text: () => `Spells hit ${pc(U.power)} harder.` },
  vital: { name: 'Big Heart', kind: 'Wizard', max: 5, text: () => `${U.vital} more health, and heal that much now.` },
  magnet: { name: 'Magnet', kind: 'Wizard', max: 3, text: () => `Pull in crystals from ${pc(U.magnet)} further away.` },
  ward: { name: 'Ward', kind: 'Wizard', max: 4, text: () => `Take ${pc(U.ward)} less damage.` },
  crit: { name: 'Lucky Clover', kind: 'Wizard', max: 4, text: () => `${pc(U.crit)} more chance to hit for double damage.` },
  phoenix: { name: 'Phoenix', kind: 'Wizard', max: 1, text: () => `Once per run, get back up with ${pc(U.phoenix)} health.` },
  // orbs
  boltdmg: { name: 'Kindling', kind: 'Fire orbs', max: 5, text: () => `Fire bolts hit ${pc(U.boltdmg)} harder.` },
  boltrate: { name: 'Quick Fire', kind: 'Fire orbs', max: 5, text: () => `Fire orbs shoot ${pc(U.boltrate)} faster.` },
  pierce: { name: 'Piercing Bolts', kind: 'Fire orbs', max: 3, text: () => 'Fire bolts pass through one more enemy.' },
  fork: { name: 'Forked Flame', kind: 'Fire orbs', max: 2, text: () => 'Each fire orb shoots one more bolt.' },
  mend: { name: 'Clear Ice', kind: 'Ice orbs', max: 4, text: () => `Ice orbs heal ${pc(U.mend)} more.` },
  frost: { name: 'Frost Aura', kind: 'Ice orbs', max: 4, text: r => (r === 1 ? 'Each ice orb chills and hurts enemies close to you.' : 'The aura is colder and reaches further.') },
  static: { name: 'Static', kind: 'Lightning orbs', max: 5, text: r => (r === 1 ? 'Lightning orbs zap the nearest enemy now and then.' : 'Lightning orbs zap harder and more often.') },
  // when you cast
  nova: { name: 'Nova', kind: 'On cast', max: 4, text: r => (r === 1 ? 'Every spell you cast sends out a ring that hurts and pushes.' : 'The ring is stronger and wider.') },
  volley: { name: 'Ember Volley', kind: 'On cast', max: 4, text: r => (r === 1 ? `Every spell you cast throws ${U.volley} fire bolts all around.` : 'Two more bolts in every volley.') },
  echo: { name: 'Echo', kind: 'On cast', max: 4, text: () => `${pc(U.echo)} more chance that a spell is ready again at once.` },
  leech: { name: 'Lifeline', kind: 'On cast', max: 3, text: () => `Every spell you cast heals ${U.leech} more.` },
  // by themselves
  stars: { name: 'Circling Stars', kind: 'Passive', max: 5, text: r => (r === 1 ? 'Two stars circle you and strike what they touch.' : 'One more star.') },
  laser: { name: 'Arcane Laser', kind: 'Passive', max: 5, text: r => (r === 1 ? 'Every few seconds a laser fires through the crowd.' : 'The laser is stronger and fires more often.') },
  meteors: { name: 'Falling Stars', kind: 'Passive', max: 4, text: r => (r === 1 ? 'A meteor drops on an enemy every few seconds.' : 'Meteors fall harder and more often.') },
};
export const UPGRADE_IDS = Object.keys(UPGRADES);

// Three different upgrades that still have a rank left. Ones already started come up a little more often, so builds take shape.
export function drawOffer(ranks, random, n = 3) {
  const pool = UPGRADE_IDS.filter(id => (ranks[id] || 0) < UPGRADES[id].max).map(id => [id, id === 'phoenix' ? 0.5 : ranks[id] ? 1.35 : 1]);
  const out = [];
  while (out.length < n && pool.length) {
    let roll = random() * pool.reduce((s, p) => s + p[1], 0), k = 0;
    while (k < pool.length - 1 && (roll -= pool[k][1]) > 0) k++;
    out.push(pool.splice(k, 1)[0][0]);
  }
  return out;
}
