// The ladder: nine rivals in order. Beating one opens the next and unlocks the robe they wear.
import { SPELL_IDS } from './config.js';
import { FREE, ROBES } from './robes.js';

// skill runs from 0 (barely awake) to 1 (relentless); see skillLevel in bot.js.
// loves = spells this rival reaches for more often
export const RIVALS = [
  { name: 'Pip Puddlefoot', robe: 'green', skill: 0.0, loves: [], line: 'First day at wizard school.' },
  { name: 'Ember Bramble', robe: 'orange', skill: 0.14, loves: ['fireball', 'meteor'], line: 'If it isn’t on fire, it will be.' },
  { name: 'Violet Hush', robe: 'purple', skill: 0.27, loves: ['deafen', 'steam'], line: 'Would like you to stop casting.' },
  { name: 'Marlow Tide', robe: 'teal', skill: 0.4, loves: ['armor', 'steam', 'blizzard'], line: 'Patient, damp, hard to hurt.' },
  { name: 'Rosa Zapwell', robe: 'pink', skill: 0.52, loves: ['zipzap', 'icicles', 'thunderclap'], line: 'Never where you left her.' },
  { name: 'Midas Quill', robe: 'gold', skill: 0.64, loves: ['beam', 'armor'], line: 'Paid extra for the big laser.' },
  { name: 'Luna Frost', robe: 'white', skill: 0.76, loves: ['blizzard', 'icicles', 'meteor'], line: 'Brings the weather with her.' },
  { name: 'Mordrake', robe: 'shadow', skill: 0.88, loves: ['meteor', 'thunderclap', 'deafen'], line: 'Definitely the villain.' },
  { name: 'Archmage Astra', robe: 'rainbow', skill: 1.0, loves: SPELL_IDS, line: 'Wrote the spellbook.' },
];

// saved = { beaten: number of rivals beaten in order, wins: [wins against each] }
export function cleanLadder(saved) {
  const beaten = Math.max(0, Math.min(RIVALS.length, Math.floor(Number(saved?.beaten) || 0)));
  const wins = RIVALS.map((_, i) => Math.max(0, Math.floor(Number(saved?.wins?.[i]) || 0)));
  return { beaten, wins };
}

export const unlockedRobes = ladder => [...FREE, ...RIVALS.slice(0, ladder.beaten).map(r => r.robe)];
export const canFight = (ladder, i) => i >= 0 && i < RIVALS.length && i <= ladder.beaten;

// record a win; returns the robe it unlocked, or null
export function recordWin(ladder, i) {
  ladder.wins[i]++;
  if (i !== ladder.beaten) return null;
  ladder.beaten++;
  return ROBES[RIVALS[i].robe] ? RIVALS[i].robe : null;
}
