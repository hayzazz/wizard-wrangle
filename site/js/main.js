// Game flow: menus, the fixed-step loop, and the four ways to play.
import { Sim, moveWizard, speedScaleOf, separate } from './sim.js';
import { Bot, skillLevel } from './bot.js';
import { Scene } from './scene.js';
import { Input, ACTIONS, cleanBinds, rebind, keyName, padName } from './input.js';
import { Audio } from './audio.js';
import { Link, PROTOCOL, cleanCode } from './net.js';
import { WaveSim } from './waves.js';
import { Hud, screen, showOffer, showOwned, $, $$ } from './ui.js';
import { Tutorial } from './tutorial.js';
import { ROBES, isRobe } from './robes.js';
import { RIVALS, cleanLadder, recordWin, unlockedRobes } from './ladder.js';
import { renderLadder, renderRobes, renderControls, setPortraitSource, menuNav, focusFirst } from './menus.js';
import { TURN_RATE, BEAM_TURN_RATE, ITCH_PAGE, WAVES, FOES } from './config.js';

const STEP = 1 / 60;
const DEFAULTS = { volume: 0.6, music: 0.5, shake: true, numbers: true, lefty: false, quality: 'auto', level: 'normal', robe: 'blue' };
const DUELS = ['space', 'lava', 'dungeon'];      // arenas a duel can be in, picked at random
let settings = { ...DEFAULTS };
let newcomer = false;           // nothing saved here before, so offer the tutorial
try {
  const saved = localStorage.getItem('wizard-wrangle');
  newcomer = !saved;
  const old = JSON.parse(saved || '{}');
  if (old.volume === 0 && old.music === undefined) old.music = 0;      // someone who had turned the sound off before there was music
  Object.assign(settings, old);
} catch { /* private mode */ }
settings.ladder = cleanLadder(settings.ladder);
settings.binds = cleanBinds(settings.binds);
const whole = n => (Number.isInteger(n) && n > 0 ? n : 0);
settings.waves = { best: Math.min(WAVES.length, whole(settings.waves?.best)), wins: whole(settings.waves?.wins), time: whole(settings.waves?.time) };
if (!unlockedRobes(settings.ladder).includes(settings.robe)) settings.robe = 'blue';
const save = () => { try { localStorage.setItem('wizard-wrangle', JSON.stringify(settings)); } catch { /* ignore */ } };

const audio = new Audio();
audio.volume = settings.volume;
let scene, input, hud;

// ------------------------------------------------------------------ state
const G = {
  mode: 'menu',          // menu | single | waves | practice | host | guest
  sim: null, bots: [], me: 0, paused: false,
  events: [], acc: 0, last: performance.now(), lastDraw: performance.now(),
  link: null, seq: 0, outbox: [], sendT: 0,
  remote: { mx: 0, my: 0, presses: [], seq: 0 },
  snaps: [], lastSnap: 0, pred: null, hist: new Map(),
  resultAt: 0, resultShown: false, countShown: 0, rematch: [false, false],
  dummyMoves: false,
  rung: null,            // which ladder rival, or null for a quick duel
  tut: null, arena: null, rivalRobe: null,
};
window.__wizard = G;      // handy in the browser console
G.audio = audio;

// ------------------------------------------------------------------ assets
function loadImage(url, tries = 3) {
  return new Promise((ok, fail) => {
    const img = new Image();
    img.onload = () => ok(img);
    img.onerror = () => {                          // a dropped connection should not stop the whole game
      if (tries > 1) setTimeout(() => loadImage(url, tries - 1).then(ok, fail), 700);
      else fail(new Error('Could not load ' + url));
    };
    img.src = url;
  });
}

// the wave mode's pictures, fetched the first time it is played: those of the first wave before it starts, the others meanwhile
let waveArt = null;
async function loadWaveArt() {
  if (waveArt) return waveArt;
  const res = await fetch('assets/waves.json');
  if (!res.ok) throw new Error('Could not load assets/waves.json');
  const meta = await res.json(), first = [...meta.sets.fx, ...meta.sets[WAVES[0].set]], pages = meta.pages.map(() => null);
  const files = [...first.map(p => meta.pages[p]), meta.arena.file, meta.arena.bg.file, 'upgrades.webp'];
  let done = 0;
  const images = await Promise.all(files.map(f => loadImage('assets/' + f).then(img => { $('#loadbar i').style.width = (++done / files.length) * 100 + '%'; return img; })));
  first.forEach((p, k) => { pages[p] = images[k]; });
  scene.assets.arenas.castle = { meta: meta.arena, image: images[first.length], bgImage: images[first.length + 1] };
  waveArt = { meta, pages };
  (async () => { for (const { set } of WAVES) for (const p of meta.sets[set]) pages[p] ||= await loadImage('assets/' + meta.pages[p], Infinity); })();
  return waveArt;
}

async function loadAssets() {
  const res = await fetch('assets/atlas.json');
  if (!res.ok) throw new Error('Could not load assets/atlas.json');
  const meta = await res.json();
  const res2 = await fetch('assets/arenas.json');
  if (!res2.ok) throw new Error('Could not load assets/arenas.json');
  const { arenas: places, dummy } = await res2.json();
  let done = 0;
  const files = [...meta.pages, 'icons.webp', dummy.file, ...Object.values(places).flatMap(a => [a.file, a.bg.file])];
  const tick = img => { $('#loadbar i').style.width = (++done / files.length) * 100 + '%'; return img; };
  const images = await Promise.all(files.map(f => loadImage('assets/' + f).then(tick)));
  const image = file => images[files.indexOf(file)];
  const arenas = Object.fromEntries(Object.entries(places).map(([id, a]) => [id, { meta: a, image: image(a.file), bgImage: image(a.bg.file) }]));
  return { meta, arenas, dummy: { meta: dummy, image: image(dummy.file) }, images: { pages: images.slice(0, meta.pages.length) } };
}

// ------------------------------------------------------------------ layout
function resize() {
  if (!scene) return;
  const inGame = !$('#hud').classList.contains('hidden');
  const stage = inGame ? $('#stage').getBoundingClientRect() : { left: 0, top: innerHeight * 0.18, width: innerWidth, height: innerHeight * 0.64 };
  scene.resize(innerWidth, innerHeight, stage);
}

// ------------------------------------------------------------------ modes
function newSim(opts, Rules = Sim) {
  G.sim = new Rules(opts); G.offering = false;
  G.events.length = 0; G.outbox.length = 0; G.acc = 0;
  G.resultAt = 0; G.resultShown = false; G.countShown = 0; G.rematch = [false, false];
  scene.reset(); hud.reset(); audio.stopAll();
}

// where the next fight happens and what the two wizards wear
function dress(arena, robes) {
  G.arena = arena;
  scene.setArena(arena);
  audio.music.theme(arena);
  audio.music.hush(1);
  scene.robes = robes;
}

// any duelling arena except the one just played in
function pickArena() {
  const from = DUELS.filter(a => a !== G.arena);
  return from[Math.floor(Math.random() * from.length)];
}

function enterGame() {
  const waves = G.mode === 'waves';
  scene.setDummy(G.mode === 'practice');
  scene.setWaves(waves ? waveArt : null);
  $('#hud').classList.toggle('waves', waves);
  $('#hp1').classList.remove('boss');
  $('#xp').classList.toggle('hidden', !waves);
  scene.marker = null;
  screen(null);
  $('#hud').classList.remove('hidden');
  $('#practicebar').classList.toggle('hidden', G.mode !== 'practice' || !!G.tut);
  input.release();
  input.enabled = true;
  G.paused = false;
  requestAnimationFrame(resize);
}

function startSingle() {
  G.mode = 'single'; G.me = 0; G.tut = null;
  newSim({});
  const foe = RIVALS[G.rung];
  G.bots = [null, foe ? new Bot(skillLevel(foe.skill), 1, Math.random, foe.loves) : new Bot(settings.level, 1)];
  dress(pickArena(), [settings.robe, foe ? foe.robe : 'red']);
  hud.names('You', foe ? foe.name : { easy: 'Apprentice', normal: 'Adept', hard: 'Archmage' }[settings.level]);
  enterGame();
}

async function startWaves() {
  if (!waveArt) {
    $('#loadbar i').style.width = 0;
    $('#loadText').textContent = 'The army is marching…';
    screen('loading');
    try { await loadWaveArt(); } catch (err) { console.error(err); toMenu(err.message + '. Check your connection and try again.'); return; }
  }
  G.mode = 'waves'; G.me = 0; G.tut = null; G.rung = null; G.bots = [];
  newSim({}, WaveSim);
  dress('castle', [settings.robe]);
  hud.names('You', '');
  enterGame();
  if (!settings.waves.best) hud.tip('Fire orbs aim by themselves. Collect crystals to level up!', 6000);
}

// Time stands still while the cards are up. The stick is left alone, so a thumb that is holding it can carry on afterwards.
function openOffer() {
  const { sim } = G, w = sim.w[G.me];
  G.offering = true;
  input.enabled = false; input.presses.length = 0;
  showOffer(w.level + 1, sim.offer.ids, w.up, id => {
    if (!G.offering || !sim.choose(id)) return;
    G.offering = false;
    if (sim.offer) { openOffer(); return; }
    screen(null);
    input.presses.length = 0; input.enabled = true;
    G.last = performance.now(); G.acc = 0;
  });
  screen('level');
}

function showWaveResult(won) {
  const { sim } = G, best = settings.waves, secs = Math.round(sim.t), reached = sim.wave + 1;
  const record = won ? !best.time || secs < best.time : reached > best.best;
  best.best = Math.max(best.best, reached);
  if (won) { best.wins++; if (record) best.time = secs; }
  save();
  $('#resultTitle').textContent = won ? 'The castle is yours!' : 'Defeated';
  $('#rematch').textContent = won ? 'Play again' : 'Try again';
  $('#resultNote').textContent = `${won ? 'All five waves beaten' : `You fell in wave ${reached} of ${WAVES.length}`} after ${clock(secs)}. Level ${sim.w[G.me].level + 1}, ${sim.kills} foes defeated.${record ? (won ? ' Your fastest win!' : ' Your best yet!') : ''}`;
  $('#resultNote').classList.remove('hidden');
}
const clock = s => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;

function fightRival(i) { G.rung = i; startSingle(); }

function startTutorial() {
  startPractice();
  G.dummyMoves = false;
  G.sim.pickupT = 1e9;
  G.tut = new Tutorial(G.sim, () => {
    G.tut = null; G.paused = true;
    scene.marker = null;
    hud.lesson(null);
    input.enabled = false; input.release();
    screen('tutdone');
  });
  enterGame();
}

// how to name each control for whatever the player is holding
function controlWords() {
  const { keys, pad } = settings.binds, k = a => keyName(keys[a]), p = a => padName(pad[a], input.padKind);
  if (input.device === 'pad') return { move: 'Use the left stick', cast: `press ${p('C')}`, C: p('C'), F: p('F'), I: p('I'), L: p('L') };
  if (input.device === 'touch' || (!input.device && document.body.classList.contains('touch'))) {
    return { move: `Drag your ${settings.lefty ? 'right' : 'left'} thumb`, cast: 'tap Cast', C: 'Cast', F: 'red button', I: 'blue button', L: 'yellow button' };
  }
  return { move: `Press ${k('up')} ${k('left')} ${k('down')} ${k('right')}`, cast: `press ${k('C')}`, C: k('C'), F: k('F'), I: k('I'), L: k('L') };
}

// the labels on the on-screen buttons
function labelButtons() {
  document.body.classList.toggle('pad', input.device === 'pad');
  for (const b of $$('#pad button')) {
    const a = b.dataset.press;
    b.querySelector('kbd').textContent = input.device === 'pad' ? padName(settings.binds.pad[a], input.padKind) : keyName(settings.binds.keys[a]);
  }
}

function startPractice() {
  G.mode = 'practice'; G.me = 0; G.tut = null;
  newSim({ practice: true });
  dress('training', [settings.robe, 'red']);
  hud.names('You', 'Dummy');
  updatePracticeButtons();
  enterGame();
}

function updatePracticeButtons() {
  $('#pCooldown').textContent = 'Cooldowns: ' + (G.sim.noCooldowns ? 'off' : 'on');
  $('#pDummy').textContent = 'Dummy: ' + (G.dummyMoves ? 'moving' : 'still');
}

function toMenu(message) {
  G.link?.close(); G.link = null;
  G.mode = 'menu'; G.me = -1; G.tut = null; G.rung = null; G.paused = false; G.menuOpen = false;
  newSim({ countdown: 0 });
  scene.setDummy(false); scene.setWaves(null); scene.marker = null;
  dress('space', [settings.robe, 'red']);
  audio.music.theme('dungeon');                 // the menu shows the space arena but has the organ waltz
  G.bots = [new Bot('normal', 0), new Bot('normal', 1)];
  input.enabled = false; input.release();
  $('#hud').classList.add('hidden');
  if (message) { $('#noticeText').textContent = message; screen('notice'); } else screen('title');
  requestAnimationFrame(resize);
}

// ------------------------------------------------------------------ multiplayer
function hostGame() {
  G.link?.close();
  $('#code').textContent = '·····';
  $('#hostStatus').textContent = 'Getting a room code…';
  $('#share').disabled = true;
  screen('host');
  G.link = new Link({
    onCode: code => {
      G.code = code;
      $('#code').textContent = code;
      $('#hostStatus').textContent = 'Waiting for your rival. Keep this screen open.';
      $('#share').disabled = false;
    },
    onConnect: () => { $('#hostStatus').textContent = 'Rival found…'; },
    onMessage: onHostMessage,
    onClose: () => toMenu('Your rival disconnected.'),
    onError: text => toMenu(text),
  });
  G.link.host();
}

function startHostMatch() {
  G.mode = 'host'; G.me = 0;
  newSim({});
  G.remote = { mx: 0, my: 0, presses: [], seq: 0 };
  hud.names('You', 'Rival');
  dress(pickArena(), [settings.robe, G.rivalRobe]);
  G.link.send({ t: 'start', m: ++G.matchNo, arena: G.arena, robes: scene.robes });
  enterGame();
}

function onHostMessage(msg) {
  if (msg.t === 'hi') {
    if (msg.v !== PROTOCOL) { G.link.send({ t: 'version' }); toMenu('Your rival has a different version of the game. Both reload the page and try again.'); return; }
    G.matchNo = 0;
    G.rivalRobe = isRobe(msg.robe) ? msg.robe : 'red';
    startHostMatch();
  } else if (msg.t === 'i') {
    const r = G.remote;
    if (Array.isArray(msg.p)) r.presses.push(...msg.p.filter(p => 'FILC'.includes(p)).slice(0, 8));
    if (msg.n > r.seq) {
      r.seq = msg.n;
      const mx = Number(msg.mx) || 0, my = Number(msg.my) || 0, m = Math.max(1, Math.hypot(mx, my));
      r.mx = mx / m; r.my = my / m;
    }
  } else if (msg.t === 'rematch') { G.rematch[1] = true; tryRematch(); }
}

function joinGame(code) {
  code = cleanCode(code);
  if (code.length !== 5) { $('#joinStatus').textContent = 'Codes are 5 letters and numbers.'; return; }
  G.link?.close();
  $('#joinStatus').textContent = 'Connecting…';
  G.link = new Link({
    onCode: () => {},
    onConnect: () => { $('#joinStatus').textContent = 'Connected. Starting…'; G.link.send({ t: 'hi', v: PROTOCOL, robe: settings.robe }); },
    onMessage: onGuestMessage,
    onClose: () => toMenu('The host disconnected.'),
    onError: text => toMenu(text),
  });
  G.link.join(code);
}

function onGuestMessage(msg) {
  if (msg.t === 'start') {
    G.mode = 'guest'; G.me = 1;
    G.matchNo = msg.m;
    G.sim = null;
    G.snaps = []; G.lastSnap = 0; G.hist.clear(); G.pred = null; G.events.length = 0;
    G.resultAt = 0; G.resultShown = false; G.countShown = 0; G.rematch = [false, false];
    scene.reset(); hud.reset(); audio.stopAll();
    dress(DUELS.includes(msg.arena) ? msg.arena : 'space', [0, 1].map(i => (isRobe(msg.robes?.[i]) ? msg.robes[i] : ['blue', 'red'][i])));
    hud.names('Rival', 'You');
    enterGame();
  } else if (msg.t === 's' && G.mode === 'guest' && msg.m === G.matchNo) {
    if (Array.isArray(msg.ev)) G.events.push(...msg.ev);
    if (msg.n <= G.lastSnap) return;           // arrived out of order
    G.lastSnap = msg.n;
    G.snaps.push({ at: performance.now() / 1000, s: msg.s });
    if (G.snaps.length > 12) G.snaps.shift();
    reconcile(msg.s.w[1], msg.ack);
  } else if (msg.t === 'full') toMenu('That game already has two players.');
  else if (msg.t === 'version') toMenu('The host has a different version of the game. Both reload the page and try again.');
}

// The guest moves its own wizard immediately and nudges it towards the host's answer.
function reconcile(host, ack) {
  if (!G.pred) { G.pred = { x: host.x, y: host.y, face: host.face }; return; }
  const h = G.hist.get(ack);
  if (!h) return;
  const ex = host.x - h.x, ey = host.y - h.y;
  const k = Math.hypot(ex, ey) > 2.2 ? 1 : 0.18;    // a big gap is a dash or a teleport: snap
  G.pred.x += ex * k; G.pred.y += ey * k;
  for (const [n, p] of G.hist) {
    if (n <= ack) G.hist.delete(n);
    else { p.x += ex * k; p.y += ey * k; }
  }
  if (k === 1) { G.pred.face = host.face; G.hist.clear(); }
}

function guestFrame(dt) {
  if (!G.snaps.length) return null;
  const now = performance.now() / 1000;
  const newest = G.snaps[G.snaps.length - 1];
  const w = newest.s.w[1];

  // send input (immediately for button presses, otherwise 30 times a second)
  const inp = input.enabled ? input.read() : { mx: 0, my: 0, presses: [] };
  G.sendT += dt;
  if (inp.presses.length || G.sendT >= 1 / 30) {
    G.sendT = 0;
    const n = ++G.seq;
    G.link.send({ t: 'i', n, mx: +inp.mx.toFixed(3), my: +inp.my.toFixed(3), p: inp.presses });
    if (G.pred) G.hist.set(n, { x: G.pred.x, y: G.pred.y });
    if (G.hist.size > 90) G.hist.delete(G.hist.keys().next().value);
  }
  if (G.pred && !newest.s.over && newest.s.count <= 0 && !newest.s.freeze && w.hp > 0) {
    const me = { ...w, orbs: w.orbs.split('') };
    moveWizard(G.pred, inp.mx, inp.my, dt, speedScaleOf(me), w.chan?.s === 'beam' ? BEAM_TURN_RATE : TURN_RATE);
    if (newest.s.w[0].hp > 0) separate(G.pred, newest.s.w[0]);
  }

  // everyone else is shown slightly in the past, blended between two updates
  const t = now - 0.075;
  let a = G.snaps[0], b = newest;
  for (let i = G.snaps.length - 1; i > 0; i--) {
    if (G.snaps[i - 1].at <= t) { a = G.snaps[i - 1]; b = G.snaps[i]; break; }
  }
  const k = Math.max(0, Math.min(1, (t - a.at) / Math.max(0.001, b.at - a.at)));
  const mix = (p, q) => (Math.hypot(q.x - p.x, q.y - p.y) > 3 ? q : { ...q, x: p.x + (q.x - p.x) * k, y: p.y + (q.y - p.y) * k });
  const view = { ...newest.s };
  view.w = [mix(a.s.w[0], b.s.w[0]), { ...w }];
  view.w[0] = { ...newest.s.w[0], x: view.w[0].x, y: view.w[0].y };
  const old = new Map(a.s.proj.map(p => [p.id, p]));
  view.proj = b.s.proj.map(p => (old.has(p.id) ? mix(old.get(p.id), p) : p));
  if (G.pred && w.hp > 0 && !newest.s.over) {
    view.w[1].x = G.pred.x; view.w[1].y = G.pred.y; view.w[1].face = G.pred.face;
    view.w[1].moving = Math.hypot(inp.mx, inp.my) > 0.14 && w.stun <= 0 && newest.s.count <= 0;
    G.walk = (G.walk || 0) + (view.w[1].moving ? dt * 4.6 : 0);
    view.w[1].walk = G.walk;
  }
  return view;
}

function tryRematch() {
  if (G.mode === 'host' && G.rematch[0] && G.rematch[1]) startHostMatch();
}

// ------------------------------------------------------------------ loop
function dummyInput() {
  const w = G.sim.w[1], t = G.sim.t;
  if (!G.dummyMoves) {                          // rolls back to its spot after being knocked away
    const hx = 3.5 - w.x, hy = -w.y, h = Math.hypot(hx, hy);
    return h > 0.12 && w.sinceHurt > 1 ? { mx: hx / h * 0.5, my: hy / h * 0.5, presses: [] } : { mx: 0, my: 0, presses: [] };
  }
  const tx = 3.5 * Math.cos(t * 0.55), ty = 4.5 * Math.sin(t * 0.9);
  const dx = tx - w.x, dy = ty - w.y, m = Math.hypot(dx, dy) || 1;
  return { mx: (dx / m) * 0.55, my: (dy / m) * 0.55, presses: [] };
}

function stepSim() {
  const sim = G.sim;
  if (sim.offer) { if (!G.offering) openOffer(); return; }
  if (G.mode === 'waves' && sim.restT > 0 && sim.restT < 0.5 && !scene.waves.loaded(WAVES[sim.wave + 1].set)) { hud.tip('The next wave is on its way…', 1500); return; }   // still downloading
  let a, b;
  if (G.mode === 'menu') { a = G.bots[0].input(sim, STEP); b = G.bots[1].input(sim, STEP); }
  else {
    a = input.read();
    if (G.mode === 'single') b = G.bots[1].input(sim, STEP);
    else if (G.mode === 'practice') b = dummyInput();
    else if (G.mode !== 'waves') b = { mx: G.remote.mx, my: G.remote.my, presses: G.remote.presses.splice(0) };
  }
  sim.step(STEP, [a, b]);
  const ev = sim.events.splice(0);
  if (G.tut && G.tut.update(STEP, ev)) audio.play('heart');
  if (ev.length) {
    G.events.push(...ev);
    if (G.mode === 'host') G.outbox.push(...ev);
  }
  if (sim.offer && !G.offering) openOffer();
  if (G.mode === 'menu' && sim.over) {
    G.resultAt += STEP;
    if (G.resultAt > 4) { newSim({ countdown: 0 }); G.bots = [new Bot('normal', 0), new Bot('normal', 1)]; }
  }
}

function tick() {
  const now = performance.now();
  const dt = Math.min(0.25, (now - G.last) / 1000);
  G.last = now;
  if (!G.sim || G.paused) return;
  G.acc += dt;
  while (G.acc >= STEP) { G.acc -= STEP; stepSim(); }
  if (G.mode === 'host' && G.link) {
    G.sendT += dt;
    if (G.sendT >= 1 / 30) {
      G.sendT = 0;
      G.link.send({ t: 's', m: G.matchNo, n: ++G.seq, s: G.sim.snapshot(), ev: G.outbox.splice(0), ack: G.remote.seq });
    }
  }
}

function frame() {
  requestAnimationFrame(frame);
  if (G.hold) { G.lastDraw = G.last = performance.now(); return; }     // frozen by a test
  const now = performance.now();
  const dt = Math.min(0.1, (now - G.lastDraw) / 1000);
  G.lastDraw = now;
  input.poll(now);
  tick();
  render(dt);
}

// used by tests/: run the game forward by an exact amount and draw it
G.advance = seconds => { for (let k = Math.round(seconds / STEP); k > 0; k--) { stepSim(); render(STEP); } };

function render(dt) {
  let view;
  if (G.mode === 'guest') view = guestFrame(dt);
  else view = G.sim?.snapshot();
  if (!view) return;
  const events = G.events.splice(0);
  if (G.tut) { scene.marker = G.tut.marker; hud.lesson(G.tut.view(controlWords())); }
  scene.draw(view, events, G.paused ? 0 : dt, G.me);
  if (G.mode === 'menu') return;

  for (const e of events) {
    audio.event(e, G.me);
    if (e.e === 'go') { if (view.wave) hud.banner(`Wave 1\n${view.wave.name}`, 1900); else hud.banner('Fight!', 800); }
    if (e.e === 'wave' && e.n) hud.banner(`Wave ${e.n + 1}\n${e.name}`, 1900);
    if (e.e === 'cleared') hud.banner('Wave cleared!', 1600);
    if (e.e === 'boss') hud.banner(FOES[e.k].title, 1900);
    if (e.e === 'over') { G.resultAt = performance.now() + 1900; audio.music.hush(0.35); }
  }
  for (let i = 0; i < view.w.length; i++) {
    const c = view.w[i].chan;
    if (c && !G.paused && !G.offering) audio.loop('ch' + i, c.s); else audio.stop('ch' + i);
  }
  hud.update(view, G.me);
  if (view.count > 0) {
    const n = Math.ceil(view.count);
    hud.banner(String(n));
    if (G.countShown !== n) { G.countShown = n; audio.play('count'); }
  }
  if (view.over && !G.resultShown && G.resultAt && performance.now() > G.resultAt) {
    G.resultShown = true;
    input.enabled = false; input.release();
    $('#resultTitle').textContent = view.winner === 2 ? 'Draw!' : view.winner === G.me ? 'Victory!' : 'Defeated';
    $('#rematch').disabled = false;
    $('#rematch').textContent = 'Rematch';
    showLadderResult(view.winner === G.me);
    if (G.mode === 'waves') showWaveResult(view.winner === G.me);
    screen('result');
  }
  const ping = G.mode === 'guest' && G.link ? Math.round(G.link.rtt) + ' ms' : '';
  if ($('#ping').textContent !== ping) $('#ping').textContent = ping;
}

// after a ladder fight: save the win, show what it unlocked and offer the next rival
function showLadderResult(won) {
  const ladderFight = G.mode === 'single' && G.rung !== null;
  let robe = null;
  if (ladderFight && won) { robe = recordWin(settings.ladder, G.rung); save(); }
  const more = ladderFight && won && G.rung + 1 < RIVALS.length;
  const note = $('#resultNote');
  note.textContent = !ladderFight ? '' : robe ? `${ROBES[robe].name} robe unlocked!${more ? '' : ' You beat the whole ladder!'}`
    : won ? '' : `${RIVALS[G.rung].name} holds the rung. Try again!`;
  note.classList.toggle('hidden', !note.textContent);
  $('#nextRival').classList.toggle('hidden', !more);
  if (more) $('#nextRival').textContent = `Next: ${RIVALS[G.rung + 1].name}`;
  const wear = $('#wearRobe');
  wear.classList.toggle('hidden', !robe);
  wear.disabled = false; wear.textContent = 'Wear it now'; wear.dataset.robe = robe || '';
}

function wearRobe(id) {
  settings.robe = id; save();
  if (G.mode !== 'guest' && G.mode !== 'host') scene.robes = [id, scene.robes[1]];
}

function showRobes() {
  renderRobes(settings.ladder, settings.robe, id => {
    audio.play('click'); wearRobe(id); showRobes();
    $('#robes .worn')?.focus({ preventScroll: true });
  });
}

function showControls(note = 'Pick one, then press the key or button you want. The left stick always moves.') {
  $('#bindNote').textContent = note;
  renderControls(settings.binds, input.padKind, (kind, action, button) => {
    audio.play('click');
    input.finishCapture(null);                    // a second pick cancels the first, which redraws the list
    showWaiting(kind, action, button.isConnected ? button : $(`#bindings [data-bind="${kind}:${action}"]`));
  });
}

function showWaiting(kind, action, button) {
  $$('#bindings .waiting').forEach(b => { b.classList.remove('waiting'); });
  button.classList.add('waiting');
  button.textContent = '…';
  button.blur();
  const label = ACTIONS.find(a => a[0] === action)[1];
  $('#bindNote').textContent = kind === 'keys' ? `Press a key for ${label}. Esc cancels.` : `Press a controller button for ${label}. Esc or a tap cancels.`;
  input.startCapture(kind, value => {
    if (value !== null) { rebind(settings.binds[kind], action, value); save(); labelButtons(); }
    showControls(value === null ? undefined : `${label} is now ${kind === 'keys' ? keyName(value) : padName(value, input.padKind)}.`);
    if (input.device === 'pad') $(`#bindings [data-bind="${kind}:${action}"]`)?.focus();
  });
}

// ------------------------------------------------------------------ wiring
function setPaused(on) {
  if (!['single', 'waves', 'practice', 'host', 'guest'].includes(G.mode) || G.resultShown || !on && !G.menuOpen) return;
  const freeze = ['single', 'waves', 'practice'].includes(G.mode);
  G.paused = on && freeze;
  input.enabled = !on; input.release();
  $('#pauseNote').textContent = freeze ? 'Paused' : 'The duel carries on while this is open';
  G.menuOpen = on;
  showOwned(on && G.mode === 'waves' ? G.sim.w[G.me].up : null);
  screen(on ? 'pause' : null);
  if (!on && G.sim?.offer) openOffer();           // back to the cards that were on offer
  if (on) audio.stopAll();
  audio.music.hush(on ? 0.35 : 1);
  G.last = performance.now();
}

function applySettings() {
  audio.setVolume(settings.volume);
  audio.music.setVolume(settings.music);
  if (scene) scene.opts = { shake: settings.shake, numbers: settings.numbers };
  document.body.classList.toggle('lefty', settings.lefty);
  $('#volume').value = Math.round(settings.volume * 100);
  $('#music').value = Math.round(settings.music * 100);
  $('#shake').checked = settings.shake;
  $('#numbers').checked = settings.numbers;
  $('#lefty').checked = settings.lefty;
  $('#quality').value = settings.quality;
}

function wire() {
  input = new Input({ zone: $('#joyzone'), base: $('#joybase'), knob: $('#joyknob'), buttons: $$('#pad button') }, settings.binds);
  input.onEscape = () => { if (!$('#s-tutdone').classList.contains('on')) setPaused(!G.menuOpen); };
  input.onMenu = what => { audio.unlock(); menuNav(what); };
  input.onDevice = () => { labelButtons(); if (input.device === 'pad' && !input.enabled) focusFirst(); };
  labelButtons();
  document.addEventListener('screenchange', e => {
    input.finishCapture(null);
    if (e.detail === 'ladder') renderLadder(settings.ladder, i => { audio.unlock(); audio.play('click'); fightRival(i); });
    if (e.detail === 'robes') showRobes();
    if (e.detail === 'controls') showControls();
    if (e.detail === 'single') $('#ladderAt').textContent = settings.ladder.beaten >= RIVALS.length ? 'complete' : `rival ${settings.ladder.beaten + 1} of ${RIVALS.length}`;
    if (e.detail === 'single') {
      const { best, wins } = settings.waves;
      $('#wavesAt').textContent = wins ? `won ${wins} ${wins === 1 ? 'time' : 'times'}` : best ? `best: wave ${best}` : `${WAVES.length} waves`;
    }
    if (e.detail && input.device === 'pad') focusFirst();
  });
  document.addEventListener('pointerdown', e => { if (input.capture && !e.target.closest('#bindings button')) input.finishCapture(null); });
  for (const ev of ['pointerdown', 'touchend', 'click']) addEventListener(ev, () => audio.unlock(), true);   // iOS wants a finished tap
  addEventListener('keydown', () => audio.unlock(), true);
  addEventListener('resize', resize);
  addEventListener('orientationchange', () => setTimeout(resize, 250));
  document.addEventListener('gesturestart', e => e.preventDefault());

  // keep hosting when the tab is in the background (timers in a worker are not throttled as hard)
  try {
    const url = URL.createObjectURL(new Blob(['setInterval(()=>postMessage(0),33)'], { type: 'text/javascript' }));
    new Worker(url).onmessage = () => { if (document.hidden && G.mode === 'host') tick(); };
  } catch { /* the game still works */ }
  document.addEventListener('visibilitychange', () => {
    if (document.hidden && ['single', 'waves', 'practice'].includes(G.mode) && input.enabled) setPaused(true);
    audio.music.hush(document.hidden ? 0 : G.menuOpen || G.resultShown ? 0.35 : 1);
    if (!document.hidden) { input.release(); if (G.link) G.link.last = performance.now(); }
  });

  const back = () => screen(G.menuOpen ? 'pause' : 'title');
  const on = (sel, fn) => $$(sel).forEach(el => el.addEventListener('click', e => { audio.unlock(); audio.play('click'); fn(el, e); }));
  on('[data-go]', el => screen(el.dataset.go));
  on('[data-back]', back);
  on('[data-level]', el => { settings.level = el.dataset.level; save(); G.rung = null; startSingle(); });
  on('#goPractice', startPractice);
  on('#goWaves', startWaves);
  on('#goTutorial, #welcomeYes', () => { save(); startTutorial(); });
  on('#welcomeNo', () => { save(); screen('title'); });
  on('#tutNext', () => G.tut?.next());
  on('#tutEnd', () => toMenu());
  on('#tutLadder', () => fightRival(Math.min(settings.ladder.beaten, RIVALS.length - 1)));
  on('#tutTrain', startPractice);
  on('#tutMenu', () => toMenu());
  on('#nextRival', () => fightRival(G.rung + 1));
  on('#wearRobe', el => { wearRobe(el.dataset.robe); el.disabled = true; el.textContent = 'Looking sharp!'; });
  on('#bindReset', () => { Object.assign(settings.binds, cleanBinds()); save(); labelButtons(); showControls('Back to the defaults.'); });
  on('#host', hostGame);
  on('#join', () => joinGame($('#codeInput').value));
  on('.cancel', () => toMenu());
  on('#menuBtn', () => setPaused(true));
  on('#resume', () => setPaused(false));
  on('#quit', () => { G.menuOpen = false; toMenu(); });
  on('#resultMenu', () => toMenu());
  on('#rematch', el => {
    if (G.mode === 'single') startSingle();
    else if (G.mode === 'waves') startWaves();
    else {
      el.disabled = true; el.textContent = 'Waiting for your rival…';
      if (G.mode === 'host') { G.rematch[0] = true; tryRematch(); } else G.link?.send({ t: 'rematch' });
    }
  });
  on('#pCooldown', () => {
    G.sim.noCooldowns = !G.sim.noCooldowns;
    if (G.sim.noCooldowns) for (const k in G.sim.w[0].cd) G.sim.w[0].cd[k] = 0;
    updatePracticeButtons();
  });
  on('#pDummy', () => { G.dummyMoves = !G.dummyMoves; updatePracticeButtons(); });
  on('#pBook', () => { setPaused(true); screen('book'); });
  on('#share', async el => {
    // itch.io shows the game in a frame that a link cannot reach into, so the invite carries the code to type in
    const text = `Duel me in Wizard Wrangle! ${ITCH_PAGE ? ITCH_PAGE + ' ' : ''}Choose Multiplayer, then Join with a code: ${G.code}`;
    if (navigator.share && matchMedia('(pointer: coarse)').matches) {
      try { await navigator.share({ text }); return; } catch (err) { if (err.name === 'AbortError') return; }      // closed by the player
    }
    try {
      await navigator.clipboard.writeText(text);
      el.textContent = 'Invite copied'; setTimeout(() => { el.textContent = 'Share invite'; }, 1800);
    } catch { $('#hostStatus').textContent = text; }             // the page around the game may forbid copying: show it to copy by hand
  });
  $('#codeInput').addEventListener('input', e => { e.target.value = cleanCode(e.target.value); });
  $('#codeInput').addEventListener('keydown', e => { if (e.key === 'Enter') joinGame(e.target.value); });

  const bind = (id, key, read) => $(id).addEventListener('input', e => { settings[key] = read(e.target); save(); applySettings(); });
  bind('#volume', 'volume', el => el.value / 100);
  bind('#music', 'music', el => el.value / 100);
  bind('#shake', 'shake', el => el.checked);
  bind('#numbers', 'numbers', el => el.checked);
  bind('#lefty', 'lefty', el => el.checked);
  bind('#quality', 'quality', el => el.value);
  if (matchMedia('(pointer: coarse)').matches) document.body.classList.add('touch');
}

async function boot() {
  window.__booted = true;
  wire();
  applySettings();
  screen('loading');
  try {
    const assets = await loadAssets();
    const low = settings.quality === 'low' || (settings.quality === 'auto' && (navigator.deviceMemory || 8) <= 3);
    scene = new Scene($('#gl'), $('#overlay'), assets, { lowRes: low });
    G.scene = scene;
    hud = new Hud();
    setPortraitSource(assets);
  } catch (err) {
    console.error(err);
    $('#loadText').textContent = location.protocol === 'file:'
      ? 'Open this through a web server (GitHub Pages, or “python3 -m http.server”), not as a file.'
      : 'Could not start: ' + err.message;
    return;
  }
  $('#gl').addEventListener('webglcontextlost', e => { e.preventDefault(); location.reload(); });
  applySettings();
  toMenu();
  if (newcomer) screen('welcome');
  requestAnimationFrame(frame);
}

boot();
