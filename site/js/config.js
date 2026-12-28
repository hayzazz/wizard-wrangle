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
// Foes. r = body radius, reach = how far they strike, windup = the warning before a blow, rest = pause after it,
// mass = how hard they are to push, room = how much of the space on the field (WAVE.room) one takes up.
export const FOES = {
  peasant: { name: 'Peasant', hp: 14, speed: 2.1, r: 0.42, dmg: 5, reach: 1.25, windup: 0.5, rest: 0.9, xp: 1, mass: 1, room: 1 },
  torcher: { name: 'Peasant', hp: 11, speed: 2.55, r: 0.42, dmg: 5, reach: 1.0, windup: 0.42, rest: 0.8, xp: 1, mass: 1, room: 1 },
  soldier: { name: 'Foot soldier', hp: 28, speed: 2.2, r: 0.45, dmg: 8, reach: 1.45, windup: 0.5, rest: 0.9, xp: 2, mass: 1.3, room: 1 },
  archer: { name: 'Archer', hp: 18, speed: 2.1, r: 0.42, dmg: 7, windup: 0.95, rest: 2.0, near: 4.5, far: 7.5, arrow: 8.5, xp: 2, mass: 1, room: 1 },
  knight: { name: 'Knight', hp: 75, speed: 1.75, r: 0.52, dmg: 13, reach: 1.35, windup: 0.6, rest: 0.9, xp: 5, mass: 2.4, room: 1.5, shield: 0.35 },  // small bolts from the front do 35%
  rider: { name: 'Mounted knight', hp: 85, speed: 3.0, r: 0.75, dmg: 16, windup: 0.8, rest: 2.8, charge: 12, xp: 7, mass: 3.5, room: 3 },
  lord: { name: 'Lord', hp: 180, speed: 3.1, r: 0.8, dmg: 20, windup: 0.75, rest: 3.0, charge: 13.5, twice: true, rally: 5, xp: 14, mass: 4.5, room: 4 },
  king: { name: 'King', hp: 620, speed: 1.6, r: 0.75, dmg: 22, reach: 2.6, windup: 1.0, rest: 1.5, slam: 3.4, guards: 9, xp: 30, mass: 8, room: 5, boss: true },
  catapult: { name: 'Catapult', hp: 110, speed: 1.15, r: 0.95, dmg: 18, windup: 0.7, rest: 3.6, flight: 1.35, blast: 1.6, xp: 8, mass: 9, room: 3 },
  dragon: { name: 'The Dragon', hp: 2600, speed: 1.7, r: 1.45, dmg: 14, xp: 0, mass: 40, room: 8, boss: true,
    breath: { ready: 0.85, time: 2.2, range: 6.8, halfAngle: 0.34, dps: 24, turn: 0.95 },
    spit: { ready: 0.6, shots: 3, speed: 8.5, dmg: 13, spread: 0.3 },
    swoop: { speed: 10.5, dmg: 20, dps: 9, patch: 3.6 }, beat: { range: 2.7, dmg: 10, push: 3 } },
};

// at = seconds into the wave (sooner if the field is clear), k = who, n = how many, gate = 0 right, 1 bottom, 2 left, 3 castle; or any
export const WAVES = [
  { name: 'The Peasants\' Revolt', hp: 1, groups: [
    { at: 0, k: 'peasant', n: 4 }, { at: 9, k: 'torcher', n: 4 }, { at: 18, k: 'peasant', n: 6 }, { at: 28, k: 'torcher', n: 6 }, { at: 38, k: 'peasant', n: 8 },
    { at: 48, k: 'soldier', n: 3, gate: 3 }, { at: 57, k: 'torcher', n: 8 }, { at: 66, k: 'peasant', n: 8 }, { at: 72, k: 'soldier', n: 4 }] },
  { name: 'The Garrison', hp: 1.15, groups: [
    { at: 0, k: 'soldier', n: 6 }, { at: 9, k: 'archer', n: 3 }, { at: 17, k: 'peasant', n: 9 }, { at: 26, k: 'soldier', n: 7 }, { at: 36, k: 'archer', n: 4 },
    { at: 44, k: 'torcher', n: 10 }, { at: 53, k: 'soldier', n: 8 }, { at: 60, k: 'knight', n: 2, gate: 3 }, { at: 68, k: 'archer', n: 5 }, { at: 76, k: 'soldier', n: 9 }] },
  { name: 'Knights of the Realm', hp: 1.35, groups: [
    { at: 0, k: 'knight', n: 3, gate: 3 }, { at: 6, k: 'soldier', n: 8 }, { at: 16, k: 'rider', n: 2 }, { at: 26, k: 'archer', n: 5 }, { at: 34, k: 'knight', n: 4 },
    { at: 44, k: 'torcher', n: 12 }, { at: 54, k: 'rider', n: 3 }, { at: 62, k: 'catapult', n: 1, gate: 1 }, { at: 68, k: 'soldier', n: 9 }, { at: 78, k: 'knight', n: 4 }] },
  { name: 'The Siege', hp: 1.6, groups: [
    { at: 0, k: 'catapult', n: 2 }, { at: 2, k: 'soldier', n: 9 }, { at: 14, k: 'lord', n: 1, gate: 3 }, { at: 16, k: 'rider', n: 2 }, { at: 28, k: 'archer', n: 7 },
    { at: 36, k: 'knight', n: 5 }, { at: 46, k: 'peasant', n: 12 }, { at: 54, k: 'lord', n: 2 }, { at: 64, k: 'catapult', n: 2 }, { at: 68, k: 'soldier', n: 10 },
    { at: 78, k: 'king', n: 1, gate: 3 }] },
  { name: 'Crowns and Claws', hp: 1.7, groups: [
    { at: 0, k: 'knight', n: 5 }, { at: 8, k: 'archer', n: 7 }, { at: 16, k: 'lord', n: 2 }, { at: 26, k: 'king', n: 1 }, { at: 34, k: 'soldier', n: 10 },
    { at: 46, k: 'rider', n: 4 }, { at: 56, k: 'catapult', n: 2 }, { at: 62, k: 'knight', n: 5 }, { at: 72, k: 'king', n: 1, gate: 3 }, { at: 86, k: 'dragon', n: 1, gate: 3, alone: true }] },   // alone = waits for a clear field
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
