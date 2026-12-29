// Balance and tuning. Distances are in world units (the arena is 19 across), times in seconds.
// Change anything here and reload; in multiplayer the host's numbers are the ones used.

export const ARENA_R = 9.5;
export const WIZARD_R = 0.6;
export const MAX_HP = 100;
export const BODY_GAP = 1.3;          // wizards cannot get closer than this (centre to centre)
export const MOVE_SPEED = 4.6;
export const TURN_RATE = 11;          // radians per second
export const BEAM_TURN_RATE = 5.5;    // slower while firing the energy beam

export const ORB = {
  fireEvery: 1.6, fireDamage: 1.5, fireSpeed: 10,   // each fire orb shoots this often
  iceEvery: 2.0, iceHeal: 1.0,                    // each ice orb heals this often
  lightSpeed: 0.12,                               // +12% movement speed per lightning orb
};

export const PICKUP = { heal: 10, minGap: 7, maxGap: 12, max: 2, life: 16 };

// What a solid hit feels like. freeze = both wizards stop for a moment; push = how far the victim is knocked back.
// Thunderclap has no push on purpose: its strength is meant to stay as it is.
export const HIT = {
  solid: 10, heavy: 20,                             // damage that counts as a solid or a heavy hit
  freeze: 0.05, freezeHeavy: 0.09, freezeKo: 0.2,
  push: { fireball: 0.9, splash: 0.45, meteor: 0.35, armor: 1.4, icicle: 0.15, deafen: 0.8 },
  pushFade: 12,                                     // higher = the push is over sooner
};

// windup = delay before the spell happens, anim = length of the casting animation
export const SPELLS = {
  fireball: { name: 'Fireball', combo: 'FFF', cd: 10, windup: 0.36, anim: 0.65,
    damage: 27, speed: 16, radius: 0.8, blast: 2.3, splash: 12 },
  meteor: { name: 'Meteor', combo: 'FFI', cd: 10, windup: 0.5, anim: 0.75,
    strikes: 3, gap: 0.45, delay: 0.75, radius: 1.5, damage: 10 },   // each strike is aimed when its mark appears
  beam: { name: 'Energy Beam', combo: 'FFL', cd: 10, windup: 0.35, anim: 0.35,
    duration: 3, dps: 8, width: 0.4, push: 1.2 },
  armor: { name: 'Ice Armor', combo: 'III', cd: 20, windup: 0.5, anim: 0.75,
    duration: 10, hps: 2, reduce: 0.3,
    burstAfter: 1, burstRadius: 3.2, burstDamage: 14 },              // cast again while armoured to shatter it
  steam: { name: 'Steam Blast', combo: 'IIF', cd: 10, windup: 0.25, anim: 0.25,
    duration: 3, range: 6.5, halfAngle: 22 * Math.PI / 180, dps: 4.5, slow: 0.5, linger: 2, push: 0.8 },
  blizzard: { name: 'Blizzard', combo: 'IIL', cd: 10, windup: 0.45, anim: 0.9,
    duration: 10, radius: ARENA_R * Math.sqrt(0.2), dps: 1.8, slow: 0.5 },
  zipzap: { name: 'Zip Zap', combo: 'LLL', cd: 3, windup: 0, anim: 0.35,
    distance: ARENA_R, damage: 12, width: 0.55, stun: 0.5 },
  thunderclap: { name: 'Thunderclap', combo: 'LLF', cd: 10, windup: 0.45, anim: 0.68,
    directDamage: 42, directRadius: 1.8, damage: 15, radius: 3.8 },
  icicles: { name: 'Electric Icicles', combo: 'LLI', cd: 5, windup: 0.26, anim: 0.52,
    damage: 10.5, speed: 17, radius: 0.35, stun: 0.5 },
  deafen: { name: 'Deafening Blast', combo: 'FIL', cd: 10, windup: 0.4, anim: 0.7,
    damage: 18, range: 7.5, speed: 18, halfAngle: Math.PI / 4, silence: 3 },
};

export const SPELL_IDS = Object.keys(SPELLS);

// ------------------------------------------------------------------ the wave mode (rules in js/waves.js, upgrades in js/upgrades.js)
// Foes, a faction to a wave. r = body radius, reach = how far they strike, windup = the warning before a blow, rest = pause after it,
// mass = how hard they are to push, room = how much of the space on the field (WAVE.room) one takes up.
// shot = what they shoot or throw at speed v, from between near and far. rush = a dash in a straight line (times = how many in a row).
export const FOES = {
  // wave 1
  peasant: { name: 'Peasant', hp: 14, speed: 2.1, r: 0.42, dmg: 5, reach: 1.25, windup: 0.5, rest: 0.9, xp: 1, mass: 1, room: 1 },
  digger: { name: 'Peasant', hp: 17, speed: 1.95, r: 0.42, dmg: 7, reach: 1.15, windup: 0.62, rest: 1.0, xp: 1, mass: 1.1, room: 1 },
  thrower: { name: 'Stone thrower', hp: 10, speed: 2.0, r: 0.42, dmg: 5, windup: 0.8, rest: 1.9, near: 3.6, far: 6.2, shot: 'stone', v: 7, xp: 1, mass: 1, room: 1 },
  leader: { name: 'Peasant Leader', title: 'The Leader of\nthe Peasants!', hp: 420, speed: 1.6, r: 0.8, dmg: 16, xp: 16, mass: 8, room: 5, boss: true, rest: 1.5,
    moves: ['slam', 'lob', 'slam', 'call'], slam: { ready: 1.0, r: 2.9 }, lob: { ready: 0.8, n: 2, more: 3, kind: 'boulder', flight: 1.25, blast: 1.4, dmg: 12 },
    call: { ready: 0.9, who: [['peasant', 3], ['digger', 2]] } },
  // wave 2: small, quick, many
  goblin: { name: 'Goblin', hp: 19, speed: 2.75, r: 0.38, dmg: 6, reach: 1.1, windup: 0.42, rest: 0.8, xp: 1, mass: 0.8, room: 0.9 },
  gobarcher: { name: 'Goblin archer', hp: 14, speed: 2.4, r: 0.38, dmg: 6, windup: 0.8, rest: 1.8, near: 4.2, far: 7.2, shot: 'arrow', v: 8.5, xp: 2, mass: 0.8, room: 1 },
  goblinking: { name: 'Goblin King', title: 'The Goblin King!', hp: 760, speed: 1.7, r: 0.85, dmg: 17, xp: 24, mass: 9, room: 5, boss: true, rest: 1.3,
    moves: ['leap', 'lob', 'slam', 'leap', 'call'], slam: { ready: 0.9, r: 2.8 }, leap: { ready: 0.75, time: 0.8, r: 2.4, high: 3.6 },
    lob: { ready: 0.75, n: 3, more: 5, kind: 'bomb', flight: 1.3, blast: 1.5, dmg: 13 }, call: { ready: 0.8, who: [['goblin', 5], ['gobarcher', 1]] } },
  // wave 3: big, slow, strong
  orc: { name: 'Orc warrior', hp: 74, speed: 1.9, r: 0.55, dmg: 13, reach: 1.45, windup: 0.62, rest: 0.95, xp: 4, mass: 2.6, room: 1.7 },
  orcarcher: { name: 'Orc archer', hp: 48, speed: 1.75, r: 0.52, dmg: 12, windup: 1.0, rest: 2.0, near: 4.5, far: 7.8, shot: 'arrow', v: 9.5, xp: 4, mass: 2.2, room: 1.6 },
  warlord: { name: 'Orc Warlord', title: 'The Orc Warlord!', hp: 1200, speed: 1.8, r: 0.95, dmg: 21, xp: 32, mass: 12, room: 6, boss: true, rest: 1.3,
    moves: ['axe', 'slam', 'rush', 'axe', 'call'], slam: { ready: 0.95, r: 3.3 }, axe: { ready: 0.75, v: 11, out: 0.95, dmg: 17 },
    rush: { ready: 0.75, speed: 10.5, time: 1.1, dmg: 19, times: 2 }, call: { ready: 0.9, who: [['orc', 2]] } },
  // wave 4
  soldier: { name: 'Foot soldier', hp: 42, speed: 2.2, r: 0.45, dmg: 9, reach: 1.45, windup: 0.5, rest: 0.9, xp: 2, mass: 1.3, room: 1 },
  crossbow: { name: 'Crossbowman', hp: 32, speed: 1.9, r: 0.42, dmg: 13, windup: 1.15, rest: 2.6, near: 4.8, far: 8.2, shot: 'arrow', v: 13.5, aim: true, xp: 3, mass: 1.1, room: 1.2 },      // aim = a line shows where it will go
  knight: { name: 'Knight', hp: 105, speed: 1.8, r: 0.52, dmg: 14, reach: 1.35, windup: 0.6, rest: 0.9, xp: 5, mass: 2.4, room: 1.5, shield: 0.35 },  // small bolts from the front do 35%
  rider: { name: 'Mounted knight', hp: 120, speed: 3.0, r: 0.75, rest: 2.8, mounted: true, rush: { ready: 0.8, speed: 12, time: 1.5, dmg: 16 }, xp: 7, mass: 3.5, room: 3 },
  castlelord: { name: 'Lord of the Castle', title: 'The Lord\nof the Castle!', hp: 1250, speed: 3.0, r: 0.95, dmg: 20, xp: 40, mass: 10, room: 6, boss: true, mounted: true, rest: 1.5,
    moves: ['rush', 'volley', 'rush', 'call'], rush: { ready: 0.75, speed: 13.5, time: 1.4, dmg: 20, times: 3 },
    volley: { ready: 1.15, lanes: 7, gap: 1.9, v: 14, dmg: 13 }, call: { ready: 0.9, who: [['knight', 2], ['soldier', 2]] } },
  // wave 5
  hatchling: { name: 'Hatchling', look: 'drake', size: 0.62, tint: [1.12, 1.02, 0.72], hp: 34, speed: 3.0, r: 0.4, dmg: 8, reach: 1.1, windup: 0.4, rest: 0.8, xp: 2, mass: 0.9, room: 1 },
  drake: { name: 'Drake', hp: 125, speed: 2.3, r: 0.72, dmg: 14, reach: 1.45, windup: 0.5, rest: 0.9, rush: { ready: 0.65, speed: 9.5, time: 0.5, dmg: 15, every: 4 }, xp: 5, mass: 3, room: 2.2 },
  wyvern: { name: 'Wyvern', hp: 85, speed: 2.6, r: 0.62, dmg: 9, windup: 0.85, rest: 2.0, near: 4.2, far: 7.4, shot: 'ember', v: 8, fan: 3, spread: 0.34, fly: 1.3, xp: 5, mass: 2, room: 2 },
  dragon: { name: 'The Dragon', title: 'The Dragon!', hp: 2150, speed: 1.7, r: 1.45, dmg: 14, xp: 0, mass: 40, room: 8, boss: true,
    breath: { ready: 0.85, time: 2.2, range: 6.8, halfAngle: 0.34, dps: 24, turn: 0.95 },
    spit: { ready: 0.6, shots: 3, speed: 8.5, dmg: 13, spread: 0.3 },
    swoop: { speed: 10.5, dmg: 20, dps: 9, patch: 3.6 }, beat: { range: 2.7, dmg: 10, push: 3 } },
};

// set = whose pictures it needs (tools/pack_enemies.py). at = seconds into the wave (sooner if the field is clear), k = who, n = how many,
// gate = 0 right, 1 bottom, 2 left, 3 castle; or any. alone = waits for a clear field: every wave ends with its boss.
export const WAVES = [
  { name: 'The Peasants\' Revolt', set: 'peasants', groups: [
    { at: 0, k: 'peasant', n: 4 }, { at: 9, k: 'digger', n: 4 }, { at: 17, k: 'thrower', n: 3 }, { at: 24, k: 'peasant', n: 7 }, { at: 34, k: 'digger', n: 6 }, { at: 42, k: 'thrower', n: 4 },
    { at: 48, k: 'peasant', n: 9 }, { at: 56, k: 'digger', n: 5 }, { at: 70, k: 'leader', n: 1, gate: 3, alone: true }] },
  { name: 'The Goblin Horde', set: 'goblins', groups: [
    { at: 0, k: 'goblin', n: 8 }, { at: 8, k: 'gobarcher', n: 3 }, { at: 14, k: 'goblin', n: 10 }, { at: 24, k: 'gobarcher', n: 5 }, { at: 30, k: 'goblin', n: 12 }, { at: 41, k: 'gobarcher', n: 5 },
    { at: 45, k: 'goblin', n: 14 }, { at: 70, k: 'goblinking', n: 1, gate: 3, alone: true }] },
  { name: 'The Orc Warband', set: 'orcs', groups: [
    { at: 0, k: 'orc', n: 4 }, { at: 9, k: 'orcarcher', n: 2 }, { at: 16, k: 'orc', n: 6 }, { at: 28, k: 'orcarcher', n: 4 }, { at: 34, k: 'orc', n: 7 }, { at: 46, k: 'orcarcher', n: 4 },
    { at: 52, k: 'orc', n: 7 }, { at: 80, k: 'warlord', n: 1, gate: 3, alone: true }] },
  { name: 'The Royal Castle', set: 'castle', groups: [
    { at: 0, k: 'soldier', n: 8, gate: 3 }, { at: 8, k: 'crossbow', n: 3 }, { at: 15, k: 'knight', n: 4, gate: 3 }, { at: 24, k: 'rider', n: 2 }, { at: 33, k: 'soldier', n: 9 }, { at: 41, k: 'crossbow', n: 5 },
    { at: 48, k: 'knight', n: 5 }, { at: 58, k: 'rider', n: 3 }, { at: 66, k: 'soldier', n: 8 }, { at: 90, k: 'castlelord', n: 1, gate: 3, alone: true }] },
  { name: 'The Dragon\'s Brood', set: 'dragons', groups: [
    { at: 0, k: 'hatchling', n: 9 }, { at: 9, k: 'drake', n: 3 }, { at: 18, k: 'wyvern', n: 3 }, { at: 27, k: 'hatchling', n: 11 }, { at: 36, k: 'drake', n: 4 }, { at: 46, k: 'wyvern', n: 4 },
    { at: 54, k: 'drake', n: 4 }, { at: 62, k: 'hatchling', n: 10 }, { at: 90, k: 'dragon', n: 1, gate: 3, alone: true }] },
];

export const WAVE = {
  room: 26,                       // foes on the field at once, counted by their room; the rest wait at the gates
  rest: 3.5, restHeal: 35,        // pause and healing between waves
  heart: 0.035,                   // chance that a beaten foe leaves a heart
  level: { first: 5, more: 3.4, power: 1.35 },      // crystals for level n: first + more * n ^ power
  magnet: 1.9, crystals: 70,      // pick-up distance; most crystals lying about (then they merge)
  cooldown: 0.62,                 // spells recharge in this share of their usual time
  orb: { fireEvery: 1.15, fireDamage: 6, fireSpeed: 12, iceHeal: 0.9, range: 9 },
  zipSafe: 0.45,                  // nothing can hurt you this long after a Zip Zap
  // spell damage in this mode, where a spell hits everyone in its way
  spell: { fireball: 42, splash: 0.7, icicle: 22, meteor: 34, beam: 30, steam: 22, blizzard: 7, zipzap: 30, thunderDirect: 75, thunder: 34, deafen: 34, armor: 32, stun: 1 },
  // strength of one rank of each upgrade (js/upgrades.js)
  up: { boots: 0.08, haste: 0.1, power: 0.18, vital: 20, magnet: 0.45, ward: 0.09, crit: 0.08, phoenix: 0.5, boltdmg: 0.45, boltrate: 0.22, mend: 0.5,
    frost: { r: 2.1, more: 0.35, dps: 3.2, slow: 0.55 }, static: { every: 2.0, faster: 0.88, dmg: 9, more: 5, range: 6.5 },
    nova: { r: 2.3, more: 0.4, dmg: 12, plus: 9, push: 1.1 }, volley: 6, echo: 0.12, leech: 2,
    stars: { r: 2.0, spin: 2.7, dmg: 9, more: 3, again: 0.5 }, laser: { every: 5, faster: 0.88, dmg: 26, more: 12, width: 0.55 },
    meteors: { every: 5.5, faster: 0.82, dmg: 26, more: 10 } },
};

// Optional relay servers for difficult networks. Leave as null to use PeerJS's defaults.
// Example: [{ urls: 'stun:stun.l.google.com:19302' }, { urls: 'turn:HOST:443', username: 'U', credential: 'P' }]
export const ICE_SERVERS = null;

// The game's itch.io page, which goes in the invite a host sends, next to the
// room code. If it is empty, invites give the game's name and the code only.
export const ITCH_PAGE = 'https://doodworkshop.itch.io/wizard-wrangle';
