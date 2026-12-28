// The ladder, robe and controls screens, and getting around the menus with a controller.
import { $, $$ } from './ui.js';
import { ROBES, lookOf, recolorPixels } from './robes.js';
import { RIVALS, unlockedRobes, canFight } from './ladder.js';
import { ACTIONS, keyName, padName } from './input.js';

// a small picture of the wizard wearing a robe, cut from the game's own sprites
let portraitFrom = null;
export function setPortraitSource(assets) { portraitFrom = assets; }
function portrait(id, locked) {
  const { meta, images } = portraitFrom, s = meta.sprites.w_idle;
  const o = 4 * 7, [page, x, y, w, h] = s.f.slice(o, o + 5);          // first frame, facing the camera
  const c = document.createElement('canvas');
  c.width = w; c.height = h; c.className = 'portrait';
  const g = c.getContext('2d', { willReadFrequently: true });
  g.drawImage(images.pages[page], x, y, w, h, 0, 0, w, h);
  const d = g.getImageData(0, 0, w, h);
  // the robe that changes colour is shown with all its colours at once, in bands
  const band = ROBES[id].cycle ? 3 : h;
  for (let r = 0; r < h; r += band) recolorPixels(d.data.subarray(r * w * 4, (r + band) * w * 4), lookOf(id, false, r / h * 9));
  if (locked) for (let i = 0; i < d.data.length; i += 4) { d.data[i] = 38; d.data[i + 1] = 28; d.data[i + 2] = 68; }
  g.putImageData(d, 0, 0);
  return c;
}

export function renderLadder(ladder, fight) {
  const list = $('#ladder');
  list.replaceChildren(...RIVALS.map((r, i) => {
    const open = canFight(ladder, i), beaten = i < ladder.beaten;
    const b = document.createElement('button');
    b.className = 'rival' + (beaten ? ' beaten' : open ? ' next' : '');
    b.disabled = !open;
    b.append(portrait(r.robe, !open));
    const wins = ladder.wins[i], text = document.createElement('span');
    text.innerHTML = '<b></b><i></i><small></small>';
    text.children[0].textContent = `${i + 1}. ${open ? r.name : '???'}`;
    text.children[1].textContent = open ? r.line : 'Beat the rival before to meet this one.';
    text.children[2].textContent = beaten ? `✓ Beaten${wins > 1 ? ' ' + wins + ' times' : ''}` : open ? `Win to unlock the ${ROBES[r.robe].name} robe` : '';
    b.append(text);
    b.addEventListener('click', () => fight(i));
    return b;
  }));
  const total = ladder.wins.reduce((a, b) => a + b, 0);
  $('#ladderNote').textContent = ladder.beaten >= RIVALS.length
    ? `You’ve beaten everyone! ${total} wins so far.`
    : `${ladder.beaten} of ${RIVALS.length} beaten${total ? ` · ${total} ${total === 1 ? 'win' : 'wins'}` : ''}. Lose and you just try again.`;
}

export function renderRobes(ladder, worn, wear) {
  const have = new Set(unlockedRobes(ladder));
  $('#robes').replaceChildren(...Object.entries(ROBES).map(([id, r]) => {
    const b = document.createElement('button'), open = have.has(id), from = RIVALS.find(v => v.robe === id);
    b.className = 'robe' + (id === worn ? ' worn' : '');
    b.disabled = !open;
    b.setAttribute('aria-pressed', id === worn);
    const name = document.createElement('b'), note = document.createElement('small');
    name.textContent = r.name;
    note.textContent = id === worn ? 'Wearing' : open ? 'Wear' : `Ladder ${RIVALS.indexOf(from) + 1}`;
    b.append(portrait(id, !open), name, note);
    b.addEventListener('click', () => wear(id));
    return b;
  }));
}

// choose = (kind, action, button element)
export function renderControls(binds, padKind, choose) {
  $('#bindings').replaceChildren(...ACTIONS.map(([id, label]) => {
    const row = document.createElement('div');
    const name = document.createElement('span');
    name.textContent = label;
    row.append(name, ...['keys', 'pad'].map(kind => {
      const b = document.createElement('button');
      b.textContent = kind === 'keys' ? keyName(binds.keys[id]) : padName(binds.pad[id], padKind);
      b.dataset.bind = kind + ':' + id;
      b.setAttribute('aria-label', `${label}, ${kind === 'keys' ? 'keyboard' : 'controller'}: ${b.textContent}. Change`);
      b.addEventListener('click', () => choose(kind, id, b));
      return b;
    }));
    return row;
  }));
}

// ---------------------------------------------------------------- controller in the menus
const reachable = () => $$('.screen.on button, .screen.on input, .screen.on select').filter(el => !el.disabled && el.offsetParent);

export function focusFirst() {
  const all = reachable();
  const el = all.find(b => b.matches('.next')) || all.find(b => b.matches('.big')) || all[0];
  el?.focus();
  el?.scrollIntoView({ block: 'nearest' });
}

export function menuNav(what) {
  const all = reachable(), scr = $('.screen.on');
  if (!scr) return;
  if (what === 'back') {
    [...scr.querySelectorAll('[data-back], .cancel, .back, #resume')].find(b => b.offsetParent)?.click();
    return;
  }
  const at = all.includes(document.activeElement) ? document.activeElement : null;
  if (!at) { focusFirst(); return; }
  if (what === 'ok') { if (at.tagName !== 'SELECT' && at.type !== 'range') at.click(); return; }
  const side = what === 'left' ? -1 : what === 'right' ? 1 : 0;
  if (side && at.type === 'range') { at.value = Number(at.value) + side * 5; at.dispatchEvent(new Event('input')); return; }
  if (side && at.tagName === 'SELECT') {
    at.selectedIndex = Math.max(0, Math.min(at.options.length - 1, at.selectedIndex + side));
    at.dispatchEvent(new Event('input')); return;
  }
  // the closest control in that direction, preferring one straight ahead
  const [dx, dy] = { up: [0, -1], down: [0, 1], left: [-1, 0], right: [1, 0] }[what];
  const a = at.getBoundingClientRect(), mid = r => [r.left + r.width / 2, r.top + r.height / 2], [ax, ay] = mid(a);
  let best = null, score = Infinity;
  for (const el of all) {
    if (el === at) continue;
    const r = el.getBoundingClientRect(), [x, y] = mid(r), along = (x - ax) * dx + (y - ay) * dy;
    if (along < 4 || (dx && (r.bottom < a.top + 4 || r.top > a.bottom - 4))) continue;
    const s = along + Math.abs((x - ax) * dy + (y - ay) * dx) * (dy ? 0.3 : 2);
    if (s < score) { score = s; best = el; }
  }
  if (best) { best.focus(); best.scrollIntoView({ block: 'nearest' }); }
  else scr.scrollBy({ top: dy * 120, behavior: 'smooth' });
}
